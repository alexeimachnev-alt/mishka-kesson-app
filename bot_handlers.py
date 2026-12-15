# -*- coding: utf-8 -*-
"""Обработчики команд, inline-кнопок и загрузки документов Telegram-бота ПК «МИШКА»."""
import io as _io
import json
import os
from telebot import types as tele_types

from blueprints.shared import bot
from blueprints.core_bp import ASSET_VERSION
from constants import WAREHOUSE_BASELINE_REVISION
from storage_utils import get_public_base_url
from calc_module import (
    build_order_payload,
    confirm_warehouse_reservation,
    make_warehouse_keyboard,
    update_sheet_status,
    render_order_texts,
    get_admin_name,
    recompute_order_composition_flags,
    tag_item_category,
    ACTIVE_ORDERS,
    get_active_order,
    persist_active_orders,
    toggle_order_item_collected,
    get_order_lock,
    refresh_active_orders_from_db,
    ADMIN_CHAT_IDS,
    MESSAGES,
    ALL_CATALOG_ITEMS,
    YANDEX_MAPS_URL,
)
from admin_config import (
    CONFIG_FILE_PATH,
    is_owner_admin,
    is_telegram_bot_owner,
    get_full_config,
    apply_config_dict,
    save_config_locally,
    sync_config_to_cloud,
    get_user_discount_entry,
)
from audit_store import log_audit_event, create_catalog_snapshot
from excel_catalog import (
    export_catalog_xlsx_bytes,
    preview_excel_import,
    commit_excel_import,
    export_analytics_xlsx_bytes,
    PENDING_EXCEL_IMPORTS,
)
from stock_service import (
    commit_stock_on_paid,
    release_stock_on_cancel,
    sync_stock_on_order_items_changed,
    list_stock_items,
)
from retention_worker import schedule_maintenance_reminder
from account_linking import consume_telegram_link_token

WELCOME_BANNER_URL = "https://images.unsplash.com/photo-1581092160607-ee22621dd758?auto=format&fit=crop&w=1000&q=80"



import re as _re
import threading as _threading


def _recover_order_from_telegram_message(order_id: str, message) -> tuple[dict | None, str]:
    """
    Аварийное восстановление заказа из текста и кнопок самого сообщения Telegram.
    Срабатывает, если диск контейнера (Render) был сброшен после рестарта или заказ
    был отправлен с другого сервера. Гарантирует, что сборка в Telegram никогда не
    выдаст «Заказ не найден» на живом сообщении заказа.
    """
    oid = str(order_id or "").strip().lstrip("#").strip()
    if not oid or not message:
        return None, oid

    text = str(getattr(message, "text", "") or getattr(message, "caption", "") or "")
    markup = getattr(message, "reply_markup", None)
    keyboard = getattr(markup, "keyboard", None) if markup else None

    # 1. Извлекаем позиции из текста спецификации:
    #    • Название\n   └ 2 шт × 100.00 ₽ = 200.00 ₽
    items = []
    spec_pattern = _re.compile(
        r"•\s*(.+?)\n\s*└\s*([\d.,]+)\s+([^\s×x]+)\s*[×x]\s*([\d\s,]+(?:\.\d+)?)\s*₽",
        _re.MULTILINE,
    )
    works_section_pos = text.find("МОНТАЖНЫЕ И СКЛАДСКИЕ РАБОТЫ")
    for m in spec_pattern.finditer(text):
        name = m.group(1).strip()
        try:
            qty = float(m.group(2).replace(",", "."))
        except Exception:
            qty = 1.0
        unit = m.group(3).strip() or "шт"
        try:
            price = float(m.group(4).replace(" ", "").replace("\u00a0", "").replace(",", ""))
        except Exception:
            price = 0.0
        is_work = bool(works_section_pos != -1 and m.start() > works_section_pos)
        is_deliv = ("доставка" in name.lower() and "км" in name.lower())
        item_key = "delivery_truck_fee" if is_deliv else f"rec_{len(items)}"
        items.append({
            "item_key": item_key,
            "name": name,
            "qty": qty,
            "unit": unit,
            "price": price,
            "is_work": is_work,
            "category": "delivery" if is_deliv else ("works" if is_work else "goods"),
        })

    # 2. Считываем текущее состояние галочек 🟢 / ⬜ из кнопок chk_<oid>_<idx>
    btn_states = {}
    btn_labels = {}
    if keyboard:
        for row in keyboard:
            for btn in row:
                cb = str(getattr(btn, "callback_data", "") or "")
                btxt = str(getattr(btn, "text", "") or "")
                if cb.startswith("chk_"):
                    try:
                        _, idx_s = cb[4:].rsplit("_", 1)
                        idx_i = int(idx_s)
                        btn_states[idx_i] = ("🟢" in btxt) or ("✅" in btxt)
                        btn_labels[idx_i] = btxt.lstrip("🟢⬜✅ ").strip()
                    except Exception:
                        pass

    # Если текст не распарсился (или был сокращён), строим позиции прямо по кнопкам
    max_btn_idx = max(btn_states.keys()) if btn_states else -1
    if max_btn_idx >= len(items):
        while len(items) <= max_btn_idx:
            cur_i = len(items)
            lbl = btn_labels.get(cur_i) or f"Позиция {cur_i + 1}"
            lbl = _re.sub(r"^\d+\.\s*", "", lbl)
            items.append({
                "item_key": f"rec_{cur_i}",
                "name": lbl,
                "qty": 1.0,
                "unit": "шт",
                "price": 0.0,
                "is_work": False,
                "category": "goods",
            })

    if not items and not btn_states:
        return None, oid

    collected = []
    for idx, it in enumerate(items):
        if idx in btn_states:
            collected.append(bool(btn_states[idx]))
        else:
            collected.append(bool(it.get("is_work") or it.get("category") == "delivery"))

    # 3. Извлекаем метаданные заказчика из шапки текста
    m_name = _re.search(r"Заказчик:\s*(.+)", text)
    m_uid = _re.search(r"Telegram ID:\s*(\d+)", text)
    m_phone = _re.search(r"Телефон:\s*([^\n]+)", text)
    m_total = _re.search(r"ИТОГО К ОПЛАТЕ:\s*([\d\s,]+(?:\.\d+)?)", text)

    client_name = m_name.group(1).strip() if m_name else "Заказчик"
    client_id = int(m_uid.group(1)) if m_uid else 0
    phone = m_phone.group(1).strip() if m_phone else "Не указан"
    try:
        total_sum = float(m_total.group(1).replace(" ", "").replace("\u00a0", "").replace(",", "")) if m_total else round(sum(x["qty"] * x["price"] for x in items), 2)
    except Exception:
        total_sum = round(sum(x["qty"] * x["price"] for x in items), 2)

    is_delivery = ("ДОСТАВКА НА ОБЪЕКТ" in text) or ("Адрес доставки" in text)
    delivery_type = "Доставка на объект" if is_delivery else "Самовывоз со склада"
    m_addr = _re.search(r"(?:Адрес доставки|Адрес объекта|Детали|Время приезда):\s*([^\n]+)", text)
    delivery_info = m_addr.group(1).strip() if m_addr else "-"

    flags = recompute_order_composition_flags(items)
    goods_sub = round(sum(x["qty"] * x["price"] for x in items if not x.get("is_work")), 2)
    works_sub = round(sum(x["qty"] * x["price"] for x in items if x.get("is_work")), 2)

    recovered = {
        "client_id": client_id,
        "client_email": "",
        "client_name": client_name,
        "phone": phone,
        "delivery_type": delivery_type,
        "delivery_info": delivery_info,
        "is_delivery": is_delivery,
        "is_works": flags["has_works"],
        "has_goods": flags["has_goods"],
        "has_works": flags["has_works"],
        "is_combined": flags["is_combined"],
        "goods_subtotal": goods_sub,
        "works_subtotal": works_sub,
        "lang": "ru",
        "modifier_pct": 0.0,
        "raw_data": {
            "user_id": client_id,
            "client_name": client_name,
            "phone": phone,
            "delivery_type": delivery_type,
            "delivery_info": delivery_info,
            "lang": "ru",
        },
        "items": items,
        "collected": collected,
        "total_sum": total_sum,
        "status": "active",
        "payment_status": "unpaid",
        "works_agreed": False,
        "warehouse_confirmed": bool(btn_states),
        "admin_messages": [
            {"chat_id": message.chat.id, "message_id": message.message_id}
        ],
        "recovered_from_telegram": True,
    }
    ACTIVE_ORDERS[oid] = recovered
    persist_active_orders(oid)
    print(f"[TG RECOVER] Заказ #{oid} восстановлен из сообщения Telegram ({len(items)} поз.)")
    return recovered, oid


def _get_or_recover_order(raw_order_id: str, message=None) -> tuple[dict | None, str]:
    order, oid = get_active_order(raw_order_id)
    if order:
        if message is not None:
            msgs = order.setdefault("admin_messages", [])
            pair = {"chat_id": message.chat.id, "message_id": message.message_id}
            if pair not in msgs:
                msgs.append(pair)
        return order, oid
    if message is not None:
        return _recover_order_from_telegram_message(raw_order_id, message)
    return None, oid


_MSG_EDIT_LOCKS = {}
_MSG_EDIT_LOCKS_GUARD = _threading.Lock()
_LAST_SENT_KB_REV = {}
_SEEN_CALLBACK_IDS = []
_SEEN_CALLBACK_SET = set()
_SEEN_CALLBACK_LOCK = _threading.Lock()


def _get_msg_edit_lock(chat_id, message_id) -> _threading.Lock:
    key = (int(chat_id), int(message_id))
    with _MSG_EDIT_LOCKS_GUARD:
        lk = _MSG_EDIT_LOCKS.get(key)
        if lk is None:
            lk = _threading.Lock()
            _MSG_EDIT_LOCKS[key] = lk
        return lk


def _mark_callback_seen(call_id: str) -> bool:
    cid = str(call_id or "").strip()
    if not cid:
        return False
    with _SEEN_CALLBACK_LOCK:
        if cid in _SEEN_CALLBACK_SET:
            return True
        _SEEN_CALLBACK_SET.add(cid)
        _SEEN_CALLBACK_IDS.append(cid)
        if len(_SEEN_CALLBACK_IDS) > 1000:
            old = _SEEN_CALLBACK_IDS.pop(0)
            _SEEN_CALLBACK_SET.discard(old)
    return False


def _refresh_telegram_message_keyboard(chat_id, message_id, order_id: str, min_rev: int = 0, *, force: bool = False) -> None:
    if not chat_id or not message_id:
        return
    key = (int(chat_id), int(message_id))
    lk = _get_msg_edit_lock(chat_id, message_id)
    with lk:
        order, oid = get_active_order(order_id)
        if not order:
            return
        cur_rev = int(order.get("_rev") or 0)
        last_rev = int(_LAST_SENT_KB_REV.get(key, -1))
        if not force and cur_rev > 0 and cur_rev <= last_rev and cur_rev >= min_rev:
            return
        new_kb = make_warehouse_keyboard(oid)
        if not new_kb:
            return
        try:
            bot.edit_message_reply_markup(chat_id=chat_id, message_id=message_id, reply_markup=new_kb)
            _LAST_SENT_KB_REV[key] = cur_rev
        except Exception as ed_err:
            if "message is not modified" in str(ed_err).lower():
                _LAST_SENT_KB_REV[key] = cur_rev
            else:
                print(f"[TG KB EDIT WARN] chat={chat_id} msg={message_id}: {ed_err}")


def sync_order_telegram_keyboards(order_id: str, exclude_chat_id=None, exclude_message_id=None):
    order, oid = get_active_order(order_id)
    if not order:
        return
    admin_msgs = list(order.get("admin_messages") or [])
    if not admin_msgs:
        return
    target_rev = int(order.get("_rev") or 0)

    def _sync():
        for entry in admin_msgs:
            cid = entry.get("chat_id")
            mid = entry.get("message_id")
            if not cid or not mid:
                continue
            if exclude_chat_id is not None and int(cid) == int(exclude_chat_id) and int(mid) == int(exclude_message_id):
                continue
            _refresh_telegram_message_keyboard(cid, mid, oid, min_rev=target_rev)

    _threading.Thread(target=_sync, daemon=True).start()


def _format_mounting_card_telegram_html(order_id: str, card: dict) -> str:
    materials = card.get("materials") or []
    works = card.get("works") or []
    mat_sum = sum(float(x.get("qty", 0)) * float(x.get("price", 0)) for x in materials)
    wrk_sum = sum(float(x.get("qty", 0)) * float(x.get("price", 0)) for x in works)
    total_sum = float(card.get("total_sum") or (mat_sum + wrk_sum))
    prepay = float(card.get("prepayment") or 0.0)
    pay_method = str(card.get("payment_method") or "Наличные")
    is_cashless = "безнал" in pay_method.lower() or "invoice" in pay_method.lower()
    to_collect = max(0.0, round(total_sum - prepay, 2))
    to_office_manual = card.get("to_office_manual")
    to_office = float(to_office_manual) if isinstance(to_office_manual, (int, float)) else to_collect

    collect_txt = "Оплата без нал" if is_cashless else f"{to_collect:,.0f} ₽".replace(",", " ")
    office_txt = "Оплата без нал" if is_cashless else f"{to_office:,.0f} ₽".replace(",", " ")
    sal = card.get("foreman_salary")
    sal_txt = f"{float(sal):,.0f} ₽".replace(",", " ") if isinstance(sal, (int, float)) else "не задана (вручную)"

    lines = [
        f"📋 <b>МОНТАЖНАЯ КАРТОЧКА ЗАКАЗА #{order_id}</b>",
        "━━━━━━━━━━━━━━━━━━━━",
        f"📍 <b>Адрес объекта:</b> <code>{card.get('address') or '—'}</code>",
        *(
            [
                f"📌 <b>Геоточка:</b> <code>{card.get('geopoint')}</code>"
                + (f" · <a href='{card.get('yandex_navi_url')}'>Навигатор</a>" if card.get('yandex_navi_url') else "")
                + (f" · <a href='{card.get('yandex_maps_url')}'>Карта</a>" if card.get('yandex_maps_url') else "")
            ]
            if card.get("geopoint") else []
        ),
        f"👤 <b>Клиент:</b> {card.get('client_name') or '—'}",
        f"📱 <b>Телефон клиента:</b> <code>{card.get('client_phone') or '—'}</code>",
        f"🏢 <b>B2B-партнёр:</b> {card.get('partner_name') or '—'}",
        f"📞 <b>Телефон партнёра:</b> <code>{card.get('partner_phone') or '—'}</code>",
        f"📅 <b>Дата монтажа:</b> {card.get('mounting_date') or '—'}",
        "━━━━━━━━━━━━━━━━━━━━",
        f"📦 <b>1. МАТЕРИАЛЫ ({len(materials)} поз.) — {mat_sum:,.0f} ₽</b>".replace(",", " "),
    ]
    for i, it in enumerate(materials[:18], 1):
        q = f"{float(it['qty']):g}"
        lines.append(f"  {i}. {str(it['name'])[:42]} — {q} {it['unit']} ({float(it['qty'])*float(it['price']):,.0f} ₽)".replace(",", " "))
    if len(materials) > 18:
        lines.append(f"  <i>...и ещё {len(materials) - 18} поз. (полностью в Excel)</i>")

    lines.append("")
    lines.append(f"🛠 <b>2. РАБОТЫ ({len(works)} поз.) — {wrk_sum:,.0f} ₽</b>".replace(",", " "))
    if works:
        for i, it in enumerate(works[:12], 1):
            q = f"{float(it['qty']):g}"
            lines.append(f"  {i}. {str(it['name'])[:42]} — {q} {it['unit']} ({float(it['qty'])*float(it['price']):,.0f} ₽)".replace(",", " "))
        if len(works) > 12:
            lines.append(f"  <i>...и ещё {len(works) - 12} поз. (полностью в Excel)</i>")
    else:
        lines.append("  <i>— работ нет —</i>")

    lines.extend([
        "━━━━━━━━━━━━━━━━━━━━",
        f"💳 <b>Способ оплаты:</b> <b>{pay_method}</b>",
        f"💰 <b>Итого по заказу:</b> {total_sum:,.0f} ₽".replace(",", " "),
        f"💵 <b>Предоплата:</b> {prepay:,.0f} ₽".replace(",", " "),
        f"👷 <b>Забрать бригадиру:</b> <b>{collect_txt}</b>",
        f"🏛 <b>Отдать в офис:</b> <b>{office_txt}</b>",
        f"🧾 <b>ЗП Бригадира:</b> {sal_txt}",
    ])
    return "\n".join(lines)


def _send_admin_mounting_card(chat_id: int, order_id: str, order: dict, *, send_files: bool = True):
    from mounting_card_excel import card_dict_from_order, build_mounting_card_xlsx_bytes
    from mounting_card_pdf import build_mounting_card_pdf_bytes
    card = card_dict_from_order(order_id, order)
    text_html = _format_mounting_card_telegram_html(order_id, card)
    kb = tele_types.InlineKeyboardMarkup(row_width=2)
    kb.row(
        tele_types.InlineKeyboardButton("💵 Наличные", callback_data=f"mcpay_{order_id}_cash"),
        tele_types.InlineKeyboardButton("📑 Оплата без нал", callback_data=f"mcpay_{order_id}_invoice"),
    )
    kb.row(
        tele_types.InlineKeyboardButton("📊 Excel (Админ)", callback_data=f"mcardxl_{order_id}"),
        tele_types.InlineKeyboardButton("📄 PDF (Админ)", callback_data=f"mcardpdf_{order_id}"),
    )
    kb.row(
        tele_types.InlineKeyboardButton("👷 Excel (Бригадир)", callback_data=f"mcardf_{order_id}"),
        tele_types.InlineKeyboardButton("👷 PDF (Бригадир)", callback_data=f"mcardfpdf_{order_id}"),
    )
    bot.send_message(chat_id, text_html, parse_mode="HTML", reply_markup=kb)
    if send_files:
        bio_xl = _io.BytesIO(build_mounting_card_xlsx_bytes(card, role="admin"))
        bio_xl.name = f"Карточка_монтажа_{order_id}.xlsx"
        bot.send_document(
            chat_id,
            bio_xl,
            caption=f"📊 <b>Монтажная карточка #{order_id} (Excel)</b>",
            parse_mode="HTML",
        )
        bio_pdf = _io.BytesIO(build_mounting_card_pdf_bytes(card, role="admin"))
        bio_pdf.name = f"Карточка_монтажа_{order_id}.pdf"
        bot.send_document(
            chat_id,
            bio_pdf,
            caption=f"📄 <b>Монтажная карточка #{order_id} (PDF)</b>",
            parse_mode="HTML",
        )


@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    if _mark_callback_seen(getattr(call, "id", "")):
        return
    try:
        _handle_callbacks_inner(call)
    except Exception as cb_err:
        print(f"[TG CALLBACK ERR] data={getattr(call, 'data', '')}: {cb_err}")
        try:
            bot.answer_callback_query(call.id, f"Ошибка обработки: {str(cb_err)[:140]}", show_alert=True)
        except Exception:
            pass


def _handle_callbacks_inner(call):
    data = str(call.data or "")
    if data == "none":
        bot.answer_callback_query(call.id)
        return

    if data == "admin_db_backup_now":
        if not is_telegram_bot_owner(call.from_user.id):
            bot.answer_callback_query(call.id, "Доступ запрещён")
            return
        try:
            from db_backup import create_hot_db_backup
            bot.answer_callback_query(call.id, "Создаю горячий бэкап БД...")
            create_hot_db_backup(reason="Запрос из меню /admin", send_to_telegram=True)
        except Exception as e:
            bot.send_message(call.message.chat.id, f"⚠️ Ошибка создания бэкапа БД: {e}")
        return

    if data == "admin_export_cfg":
        if not is_telegram_bot_owner(call.from_user.id):
            bot.answer_callback_query(call.id, "Доступ запрещён")
            return
        save_config_locally()
        try:
            with open(CONFIG_FILE_PATH, "rb") as f_doc:
                bot.send_document(call.message.chat.id, f_doc, caption="📥 Актуальный файл конфигурации catalog_config.json")
            bot.answer_callback_query(call.id, "Файл отправлен ✅")
        except Exception as e:
            bot.answer_callback_query(call.id, f"Ошибка: {e}")
        return

    if data == "admin_export_xlsx":
        if not is_telegram_bot_owner(call.from_user.id):
            bot.answer_callback_query(call.id, "Доступ запрещён")
            return
        try:
            xlsx_bytes = export_catalog_xlsx_bytes()
            bio = _io.BytesIO(xlsx_bytes)
            bio.name = "mishka_price_template.xlsx"
            bot.send_document(
                call.message.chat.id,
                bio,
                caption="📊 <b>Актуальный прайс-шаблон и остатки Excel (.xlsx)</b>\nОтредактируйте цены, остатки или добавьте новые позиции и отправьте файл обратно в этот чат.",
                parse_mode="HTML",
            )
            bot.answer_callback_query(call.id, "Excel-шаблон отправлен ✅")
        except Exception as e:
            bot.answer_callback_query(call.id, f"Ошибка: {e}")
        return

    if data == "admin_export_analytics":
        if not is_telegram_bot_owner(call.from_user.id):
            bot.answer_callback_query(call.id, "Доступ запрещён")
            return
        try:
            xlsx_bytes = export_analytics_xlsx_bytes(ACTIVE_ORDERS)
            bio = _io.BytesIO(xlsx_bytes)
            bio.name = "mishka_analytics_report.xlsx"
            bot.send_document(
                call.message.chat.id,
                bio,
                caption="📈 <b>Управленческий отчёт по заказам, остаткам и выручке (.xlsx)</b>",
                parse_mode="HTML",
            )
            bot.answer_callback_query(call.id, "Отчёт отправлен ✅")
        except Exception as e:
            bot.answer_callback_query(call.id, f"Ошибка: {e}")
        return

    if data in ("admin_desk_open", "admin_desk_refresh"):
        role, rname = _resolve_bot_user_role(call.from_user.id)
        if not (role == "admin" or is_telegram_bot_owner(call.from_user.id)):
            bot.answer_callback_query(call.id, "Доступно только владельцам и администраторам", show_alert=True)
            return
        try:
            text_desk, kb_desk = _build_admin_desk_payload(call.from_user, rname)
            if data == "admin_desk_refresh":
                try:
                    bot.edit_message_text(
                        text_desk,
                        call.message.chat.id,
                        call.message.message_id,
                        parse_mode="HTML",
                        reply_markup=kb_desk,
                    )
                except Exception:
                    bot.send_message(call.message.chat.id, text_desk, parse_mode="HTML", reply_markup=kb_desk)
                bot.answer_callback_query(call.id, "Ссылка обновлена (действует 5 мин) ✅")
            else:
                bot.answer_callback_query(call.id)
                bot.send_message(call.message.chat.id, text_desk, parse_mode="HTML", reply_markup=kb_desk)
        except Exception as e:
            bot.answer_callback_query(call.id, f"Ошибка генерации ссылки: {e}", show_alert=True)
        return

    if data == "admin_mounting_cards":
        if not is_telegram_bot_owner(call.from_user.id):
            bot.answer_callback_query(call.id, "Доступно только администратору", show_alert=True)
            return
        refresh_active_orders_from_db()
        if not ACTIVE_ORDERS:
            bot.answer_callback_query(call.id, "Заказов пока нет")
            return
        kb_list = tele_types.InlineKeyboardMarkup(row_width=1)
        for oid, ord_obj in list(ACTIVE_ORDERS.items())[-15:][::-1]:
            cname = str(ord_obj.get("client_name") or "Заказчик")[:20]
            tot = float(ord_obj.get("total_sum") or 0)
            st_icon = {"active": "🟡", "completed": "🟢", "paid": "✅", "cancelled": "❌"}.get(str(ord_obj.get("status", "active")), "📦")
            kb_list.add(tele_types.InlineKeyboardButton(f"{st_icon} #{oid} • {cname} ({tot:,.0f} ₽)".replace(",", " "), callback_data=f"mcard_{oid}"))
        bot.answer_callback_query(call.id)
        bot.send_message(call.message.chat.id, "📋 <b>Выберите заказ для открытия монтажной карточки:</b>", parse_mode="HTML", reply_markup=kb_list)
        return

    if data.startswith("mcard_"):
        if not is_telegram_bot_owner(call.from_user.id):
            bot.answer_callback_query(call.id, "Карточка администратора доступна только владельцу", show_alert=True)
            return
        raw_oid = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(raw_oid, call.message)
        if not order:
            bot.answer_callback_query(call.id, f"Заказ #{raw_oid} не найден", show_alert=True)
            return
        bot.answer_callback_query(call.id, f"Открываю карточку #{order_id} 📋")
        _send_admin_mounting_card(call.message.chat.id, order_id, order, send_files=True)
        return

    if data.startswith("mcardxl_"):
        if not is_telegram_bot_owner(call.from_user.id):
            bot.answer_callback_query(call.id, "Доступ запрещён", show_alert=True)
            return
        raw_oid = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(raw_oid, call.message)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return
        from mounting_card_excel import card_dict_from_order, build_mounting_card_xlsx_bytes
        bio = _io.BytesIO(build_mounting_card_xlsx_bytes(card_dict_from_order(order_id, order), role="admin"))
        bio.name = f"Карточка_монтажа_{order_id}.xlsx"
        bot.answer_callback_query(call.id, "Отправляю Excel 📊")
        bot.send_document(call.message.chat.id, bio, caption=f"📊 Монтажная карточка #{order_id} (Excel)")
        return

    if data.startswith("mcardpdf_"):
        if not is_telegram_bot_owner(call.from_user.id):
            bot.answer_callback_query(call.id, "Доступ запрещён", show_alert=True)
            return
        raw_oid = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(raw_oid, call.message)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return
        from mounting_card_excel import card_dict_from_order
        from mounting_card_pdf import build_mounting_card_pdf_bytes
        bio = _io.BytesIO(build_mounting_card_pdf_bytes(card_dict_from_order(order_id, order), role="admin"))
        bio.name = f"Карточка_монтажа_{order_id}.pdf"
        bot.answer_callback_query(call.id, "Отправляю PDF 📄")
        bot.send_document(call.message.chat.id, bio, caption=f"📄 Монтажная карточка #{order_id} (PDF)")
        return

    if data.startswith("mcardf_"):
        if not is_telegram_bot_owner(call.from_user.id):
            bot.answer_callback_query(call.id, "Доступ запрещён", show_alert=True)
            return
        raw_oid = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(raw_oid, call.message)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return
        from mounting_card_excel import card_dict_from_order, build_mounting_card_xlsx_bytes
        bio = _io.BytesIO(build_mounting_card_xlsx_bytes(card_dict_from_order(order_id, order), role="foreman"))
        bio.name = f"Карточка_бригадира_{order_id}.xlsx"
        bot.answer_callback_query(call.id, "Отправляю карточку бригадира (Excel) 👷")
        bot.send_document(call.message.chat.id, bio, caption=f"👷 <b>Монтажная карточка #{order_id} (для бригадира, Excel)</b>", parse_mode="HTML")
        return

    if data.startswith("mcardfpdf_"):
        if not is_telegram_bot_owner(call.from_user.id):
            bot.answer_callback_query(call.id, "Доступ запрещён", show_alert=True)
            return
        raw_oid = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(raw_oid, call.message)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return
        from mounting_card_excel import card_dict_from_order
        from mounting_card_pdf import build_mounting_card_pdf_bytes
        bio = _io.BytesIO(build_mounting_card_pdf_bytes(card_dict_from_order(order_id, order), role="foreman"))
        bio.name = f"Карточка_бригадира_{order_id}.pdf"
        bot.answer_callback_query(call.id, "Отправляю карточку бригадира (PDF) 👷")
        bot.send_document(call.message.chat.id, bio, caption=f"👷 <b>Монтажная карточка #{order_id} (для бригадира, PDF)</b>", parse_mode="HTML")
        return

    if data.startswith("mcpay_"):
        if not is_telegram_bot_owner(call.from_user.id):
            bot.answer_callback_query(call.id, "Доступ запрещён", show_alert=True)
            return
        raw_oid, pm_code = data[len("mcpay_"):].rsplit("_", 1)
        with get_order_lock(raw_oid):
            order, order_id = _get_or_recover_order(raw_oid, call.message)
            if not order:
                bot.answer_callback_query(call.id, "Заказ не найден")
                return
            order["payment_method"] = "invoice" if pm_code == "invoice" else "cash"
            ACTIVE_ORDERS[order_id] = order
            persist_active_orders(order_id)
        bot.answer_callback_query(call.id, "Способ оплаты: " + ("Оплата без нал 📑" if pm_code == "invoice" else "Наличные 💵"))
        from mounting_card_excel import card_dict_from_order
        new_html = _format_mounting_card_telegram_html(order_id, card_dict_from_order(order_id, order))
        try:
            bot.edit_message_text(new_html, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML", reply_markup=call.message.reply_markup)
        except Exception:
            pass
        return

    if data.startswith("xlcommit_"):
        if not is_telegram_bot_owner(call.from_user.id):
            bot.answer_callback_query(call.id, "Доступ запрещён")
            return
        token = data.split("_", 1)[1]
        res = commit_excel_import(token, actor=f"tg:{call.from_user.id}")
        if res.get("status") != "ok":
            bot.answer_callback_query(call.id, res.get("message", "Ошибка"), show_alert=True)
            return
        bot.answer_callback_query(call.id, "Прайс применён ✅")
        try:
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)
        except Exception:
            pass
        bot.send_message(
            call.message.chat.id,
            f"✅ <b>Изменения из Excel успешно применены!</b>\n{res['summary']}\n💾 Снимок для отката: <code>{res['snapshot']['snapshot_id']}</code>",
            parse_mode="HTML",
        )
        return

    if data.startswith("xlcancel_"):
        token = data.split("_", 1)[1]
        PENDING_EXCEL_IMPORTS.pop(token, None)
        bot.answer_callback_query(call.id, "Импорт отменён")
        try:
            bot.edit_message_text("❌ Импорт Excel-прайса отменён администратором.", call.message.chat.id, call.message.message_id)
        except Exception:
            pass
        return

    if data.startswith("whconfirm_"):
        raw_oid = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(raw_oid, call.message)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return
        manager_name = get_admin_name(call.from_user.id)
        confirm_warehouse_reservation(order_id, manager_name)
        order = get_active_order(order_id)[0]
        _refresh_telegram_message_keyboard(call.message.chat.id, call.message.message_id, order_id, force=True)
        sync_order_telegram_keyboards(
            order_id,
            exclude_chat_id=call.message.chat.id,
            exclude_message_id=call.message.message_id,
        )
        bot.answer_callback_query(call.id, f"Заказ #{order_id} принят на склад ✅")
        client_id = order.get("client_id") if order else None
        if client_id:
            try:
                bot.send_message(
                    client_id,
                    f"📦 <b>Заказ #{order_id}</b> подтверждён складом «МИШКА». Начинаем комплектацию.",
                    parse_mode="HTML",
                )
            except Exception as e:
                print(f"[ERR whconfirm client] {e}")
        return

    if data.startswith("chk_"):
        try:
            rest = data[4:]
            raw_oid, idx_str = rest.rsplit("_", 1)
            item_idx = int(idx_str)
        except Exception:
            bot.answer_callback_query(call.id, "Некорректный формат кнопки")
            return

        order, order_id = _get_or_recover_order(raw_oid, call.message)
        if not order:
            bot.answer_callback_query(
                call.id,
                f"Заказ #{raw_oid} не найден в БД (возможно, создан до сброса диска).",
                show_alert=True,
            )
            return

        items = order.get("items") or []
        if item_idx < 0 or item_idx >= len(items):
            bot.answer_callback_query(call.id, "Позиция не найдена в заказе")
            return
        if order.get("has_goods", True) and not order.get("warehouse_confirmed"):
            from staff_env_roles import resolve_env_role_for_tg_id
            _env_r = resolve_env_role_for_tg_id(call.from_user.id)
            if is_telegram_bot_owner(call.from_user.id) or call.from_user.id in ADMIN_CHAT_IDS or (_env_r and _env_r['role'] in ('admin', 'warehouse')):
                confirm_warehouse_reservation(order_id, get_admin_name(call.from_user.id))
            else:
                bot.answer_callback_query(call.id, "Сначала подтвердите заказ на складе")
                return

        order, order_id, new_state, rev = toggle_order_item_collected(order_id, item_idx)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return
        st = "взят со склада ✅" if new_state else "снят с отметки ❌"
        item_label = str(order["items"][item_idx].get("name") or "Позиция")[:140]
        try:
            bot.answer_callback_query(call.id, f"{item_label}: {st}")
        except Exception:
            pass
        _refresh_telegram_message_keyboard(call.message.chat.id, call.message.message_id, order_id, min_rev=rev)
        sync_order_telegram_keyboards(order_id, exclude_chat_id=call.message.chat.id, exclude_message_id=call.message.message_id)

    elif data.startswith("agree_"):
        order_id = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(order_id, call.message if 'call' in locals() else None)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return

        manager_name = get_admin_name(call.from_user.id)
        order["works_agreed"] = True
        has_goods = bool(order.get("has_goods", True))
        if not has_goods:
            order["status"] = "completed"
            order["agreed_by"] = manager_name
            order["collected_by"] = manager_name
        else:
            order["agreed_by"] = manager_name

        persist_active_orders(order_id)
        _refresh_telegram_message_keyboard(call.message.chat.id, call.message.message_id, order_id, force=True)
        sync_order_telegram_keyboards(order_id, exclude_chat_id=call.message.chat.id, exclude_message_id=call.message.message_id)

        update_sheet_status(order_id, "Согласован", assembler=manager_name, manager=manager_name)
        bot.answer_callback_query(call.id, f"Заказ #{order_id} согласован: {manager_name} 🤝")

        client_id = order.get("client_id")
        if client_id:
            try:
                lang = order.get("lang", "ru")
                t_client = MESSAGES.get(lang, MESSAGES["ru"])
                sum_formatted = f"{order['total_sum']:,.2f} ₽"
                clean_addr = order.get("delivery_info", "-")
                agree_title = t_client.get("agree_title", f"🤝 <b>ВАШ ЗАКАЗ НА РАБОТЫ #{order_id} СОГЛАСОВАН!</b>").format(order_id=order_id)
                agree_body = t_client.get("agree_body", "👷 Бригада назначена. Менеджер свяжется для подтверждения даты выезда.\n💰 Сумма: <b>{sum} ₽</b>\n📍 Адрес: <b>{addr}</b>").format(sum=sum_formatted, addr=clean_addr)
                bot.send_message(client_id, f"{agree_title}\n━━━━━━━━━━━━━━━━━━━━\n{agree_body}", parse_mode="HTML")
            except Exception as e:
                print(f"[ERR NOTIFY CLIENT AGREE] {client_id}: {e}")

    elif data.startswith("fin_"):
        order_id = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(order_id, call.message if 'call' in locals() else None)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return

        from warehouse_items import goods_collection_complete, sync_delivery_collected_flags

        has_goods = bool(order.get("has_goods", True))
        has_works = bool(order.get("has_works", order.get("is_works")))
        if has_goods:
            sync_delivery_collected_flags(order)
            if not goods_collection_complete(order):
                bot.answer_callback_query(call.id, "Сначала соберите все позиции оборудования на складе")
                return
        if has_works and has_goods and not order.get("works_agreed"):
            bot.answer_callback_query(call.id, "Сначала согласуйте монтажные работы (кнопка 🔨)")
            return

        manager_name = get_admin_name(call.from_user.id)
        order["status"] = "completed"
        order["collected_by"] = manager_name
        if has_works:
            order["works_agreed"] = True

        persist_active_orders(order_id)
        _refresh_telegram_message_keyboard(call.message.chat.id, call.message.message_id, order_id, force=True)
        sync_order_telegram_keyboards(order_id, exclude_chat_id=call.message.chat.id, exclude_message_id=call.message.message_id)

        update_sheet_status(order_id, "Собран на складе", assembler=manager_name, manager=manager_name)
        bot.answer_callback_query(call.id, f"Заказ #{order_id} собрал: {manager_name} ✅")

        client_id = order.get("client_id")
        if client_id:
            try:
                lang = order.get("lang", "ru")
                t_client = MESSAGES.get(lang, MESSAGES["ru"])
                sum_formatted = f"{order['total_sum']:,.2f} ₽"
                alert_text = (
                    f"{t_client['collected_title'].format(order_id=order_id)}\n"
                    f"━━━━━━━━━━━━━━━━━━━━\n"
                    f"{t_client['collected_body'].format(sum=sum_formatted, delivery=order.get('delivery_type'))}"
                )
                kb_nav = tele_types.InlineKeyboardMarkup()
                if not order.get("is_delivery"):
                    kb_nav.add(tele_types.InlineKeyboardButton(t_client["btn_nav_sklad"], url=YANDEX_MAPS_URL))
                bot.send_message(client_id, alert_text, parse_mode="HTML", reply_markup=kb_nav)
            except Exception as e:
                print(f"[ERR NOTIFY CLIENT] {client_id}: {e}")

    elif data.startswith("paymenu_"):
        order_id = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(order_id, call.message if 'call' in locals() else None)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return

        kb_pay = tele_types.InlineKeyboardMarkup(row_width=1)
        kb_pay.add(
            tele_types.InlineKeyboardButton("💵 Наличные", callback_data=f"setpay_{order_id}_cash"),
            tele_types.InlineKeyboardButton("📑 По счёту (Безнал)", callback_data=f"setpay_{order_id}_invoice"),
            tele_types.InlineKeyboardButton("🔙 Назад", callback_data=f"backorder_{order_id}"),
        )
        bot.send_message(
            call.message.chat.id,
            f"💳 <b>Оплата заказа #{order_id}</b>\n"
            f"Сумма к получению: <b>{order['total_sum']:,.2f} ₽</b>\n\n"
            f"Укажите способ расчёта с клиентом:",
            parse_mode="HTML",
            reply_markup=kb_pay,
        )

    elif data.startswith("setpay_"):
        rest_pay = data[len("setpay_"):]
        order_id, pay_type = rest_pay.rsplit("_", 1)

        order, order_id = _get_or_recover_order(order_id, call.message if 'call' in locals() else None)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return

        manager_name = get_admin_name(call.from_user.id)
        pay_title = "Наличные" if pay_type == "cash" else "По счёту (Безнал)"

        order["status"] = "paid"
        order["payment_method"] = pay_title
        order["paid_by"] = manager_name

        commit_stock_on_paid(order_id)
        schedule_maintenance_reminder(order_id, order)
        try:
            from referral_wallet import credit_cashback_on_order_paid
            credit_cashback_on_order_paid(order_id, order)
        except Exception:
            pass
        persist_active_orders(order_id)

        _refresh_telegram_message_keyboard(call.message.chat.id, call.message.message_id, order_id, force=True)
        sync_order_telegram_keyboards(order_id, exclude_chat_id=call.message.chat.id, exclude_message_id=call.message.message_id)

        update_sheet_status(order_id, "Оплачен и выдан", payment_type=pay_title, payment_method=pay_title, manager=manager_name)
        bot.answer_callback_query(call.id, f"Оплачено: {pay_title} ✅")

        bot.send_message(
            call.message.chat.id,
            f"🎉 <b>Заказ #{order_id} успешно выдан и оплачен!</b>\n"
            f"Способ: <b>{pay_title}</b>\n"
            f"Сумма: <b>{order['total_sum']:,.2f} ₽</b>\n"
            f"Менеджер: <b>{manager_name}</b>",
            parse_mode="HTML",
        )

        client_id = order.get("client_id")
        if client_id:
            try:
                lang = order.get("lang", "ru")
                t_client = MESSAGES.get(lang, MESSAGES["ru"])
                client_sum_str = f"{order['total_sum']:,.2f}"
                client_alert = (
                    f"{t_client['paid_title'].format(order_id=order_id)}\n"
                    f"━━━━━━━━━━━━━━━━━━━━\n"
                    f"{t_client['paid_body'].format(sum=client_sum_str, method=pay_title)}"
                )
                bot.send_message(client_id, client_alert, parse_mode="HTML")
            except Exception as e:
                print(f"[ERR CLIENT PAID NOTIFY] {e}")

    elif data.startswith("cancel_"):
        order_id = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(order_id, call.message if 'call' in locals() else None)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return

        bot.answer_callback_query(call.id, "Укажите причину отмены")
        msg = bot.send_message(
            call.message.chat.id,
            f"✍️ <b>Напишите причину отмены заказа #{order_id}</b>\n"
            f"<i>(Например: клиент не приехал / отказ на месте / ошибка):</i>",
            parse_mode="HTML",
        )
        bot.register_next_step_handler(msg, process_cancel_reason, order_id, call.message.message_id)

    elif data.startswith("editmenu_"):
        order_id = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(order_id, call.message if 'call' in locals() else None)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return

        kb_edit = tele_types.InlineKeyboardMarkup(row_width=1)
        kb_edit.add(
            tele_types.InlineKeyboardButton("➕ Добавить товар / расходник", callback_data=f"addmenu_{order_id}"),
            tele_types.InlineKeyboardButton("❌ Убрать позицию из сметы", callback_data=f"delmenu_{order_id}"),
            tele_types.InlineKeyboardButton("🔙 Вернуться к заказу", callback_data=f"backorder_{order_id}"),
        )
        bot.send_message(
            call.message.chat.id,
            f"⚙️ <b>Редактирование заказа #{order_id}</b>\n"
            f"Текущая сумма: <b>{order['total_sum']:,.2f} ₽</b>\n\n"
            f"Выберите необходимое действие:",
            parse_mode="HTML",
            reply_markup=kb_edit,
        )

    elif data.startswith("addmenu_"):
        order_id = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(order_id, call.message if 'call' in locals() else None)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return

        kb_add = tele_types.InlineKeyboardMarkup(row_width=1)
        for idx, it in enumerate(ALL_CATALOG_ITEMS):
            btn_txt = f"{it['name']} ({it['price']:,.2f} ₽/{it['unit']})"
            kb_add.add(tele_types.InlineKeyboardButton(btn_txt, callback_data=f"pickitem_{order_id}_{idx}"))
        kb_add.add(tele_types.InlineKeyboardButton("🔙 Назад", callback_data=f"editmenu_{order_id}"))

        bot.send_message(call.message.chat.id, "📦 <b>Выберите позицию для добавления в заказ:</b>", parse_mode="HTML", reply_markup=kb_add)

    elif data.startswith("pickitem_"):
        rest_pi = data[len("pickitem_"):]
        order_id, idx_s = rest_pi.rsplit("_", 1)
        item_idx = int(idx_s)

        order, order_id = _get_or_recover_order(order_id, call.message if 'call' in locals() else None)
        if not order or item_idx >= len(ALL_CATALOG_ITEMS):
            bot.answer_callback_query(call.id, "Товар не найден")
            return

        picked = ALL_CATALOG_ITEMS[item_idx]
        msg = bot.send_message(
            call.message.chat.id,
            f"✍️ Вы выбрали: <b>{picked['name']}</b> ({picked['price']:,.2f} ₽/{picked['unit']})\n\n"
            f"<b>Введите количество ({picked['unit']}):</b>",
            parse_mode="HTML",
        )
        bot.register_next_step_handler(msg, process_add_item_qty, order_id, item_idx)

    elif data.startswith("delmenu_"):
        order_id = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(order_id, call.message if 'call' in locals() else None)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return

        kb_del = tele_types.InlineKeyboardMarkup(row_width=1)
        for idx, it in enumerate(order["items"]):
            kb_del.add(tele_types.InlineKeyboardButton(f"❌ {it['name'][:28]}", callback_data=f"delitem_{order_id}_{idx}"))
        kb_del.add(tele_types.InlineKeyboardButton("🔙 Назад", callback_data=f"editmenu_{order_id}"))

        bot.send_message(call.message.chat.id, f"❌ <b>Выберите позицию для удаления из #{order_id}:</b>", parse_mode="HTML", reply_markup=kb_del)

    elif data.startswith("delitem_"):
        rest_di = data[len("delitem_"):]
        order_id, idx_s = rest_di.rsplit("_", 1)
        idx = int(idx_s)

        order, order_id = _get_or_recover_order(order_id, call.message if 'call' in locals() else None)
        if not order or idx >= len(order["items"]):
            bot.answer_callback_query(call.id, "Позиция не найдена")
            return

        removed_name = order["items"][idx]["name"]
        del order["items"][idx]
        del order["collected"][idx]

        flags = recompute_order_composition_flags(order["items"])
        order.update(flags)
        order["goods_subtotal"] = round(
            sum(it["qty"] * it["price"] for it in order["items"] if not it.get("is_work")), 2
        )
        order["works_subtotal"] = round(
            sum(it["qty"] * it["price"] for it in order["items"] if it.get("is_work")), 2
        )
        order["total_sum"] = round(sum(it["qty"] * it["price"] for it in order["items"]), 2)
        persist_active_orders(order_id)
        sync_stock_on_order_items_changed(order_id, order["items"])
        admin_text, client_text = render_order_texts(order_id, order["raw_data"], order["items"], order["total_sum"], order.get("lang", "ru"), modifier_pct=order.get("modifier_pct", 0.0))

        bot.answer_callback_query(call.id, f"Удалено: {removed_name}")
        bot.send_message(call.message.chat.id, f"✅ Позиция <b>{removed_name}</b> убрана!\nНовая сумма: <b>{order['total_sum']:,.2f} ₽</b>", parse_mode="HTML")

        client_id = order.get("client_id")
        if client_id:
            try:
                bot.send_message(client_id, f"ℹ️ <b>Ваш заказ #{order_id} скорректирован менеджером:</b>\n\n{client_text}", parse_mode="HTML")
            except Exception:
                pass

    elif data.startswith("backorder_"):
        order_id = data.split("_", 1)[1]
        order, order_id = _get_or_recover_order(order_id, call.message if 'call' in locals() else None)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return
        admin_text, _ = render_order_texts(order_id, order["raw_data"], order["items"], order["total_sum"], order.get("lang", "ru"), modifier_pct=order.get("modifier_pct", 0.0))
        kb = make_warehouse_keyboard(order_id)
        bot.send_message(call.message.chat.id, admin_text, parse_mode="HTML", reply_markup=kb)

    elif data.startswith("repeat_"):
        old_order_id = data.split("_", 1)[1]
        old_order, old_order_id = get_active_order(old_order_id)
        if not old_order:
            bot.answer_callback_query(call.id, "Предыдущий заказ не найден в текущей сессии")
            return

        new_data = dict(old_order["raw_data"])
        new_order_id, admin_text, client_text, _ = build_order_payload(new_data)
        new_kb = make_warehouse_keyboard(new_order_id)

        for a_id in ADMIN_CHAT_IDS:
            try:
                bot.send_message(a_id, f"🔄 <b>ПОВТОР ЗАКАЗА #{old_order_id} ➔ #{new_order_id}</b>\n\n" + admin_text, parse_mode="HTML", reply_markup=new_kb)
            except Exception:
                pass

        try:
            bot.send_message(call.message.chat.id, f"✅ <b>Заказ успешно повторен! Новый номер: #{new_order_id}</b>\nСклад уже комплектует заказ.", parse_mode="HTML")
        except Exception:
            pass


def process_add_item_qty(message, order_id, catalog_idx):
    try:
        qty = float(message.text.strip().replace(",", "."))
        if qty <= 0:
            raise ValueError()
    except Exception:
        bot.reply_to(message, "⚠️ Введите корректное положительное число.")
        return

    order, order_id = _get_or_recover_order(order_id, call.message if 'call' in locals() else None)
    if not order or catalog_idx >= len(ALL_CATALOG_ITEMS):
        bot.reply_to(message, "Заказ не найден.")
        return

    item_template = ALL_CATALOG_ITEMS[catalog_idx]
    new_line = tag_item_category({
        "item_key": item_template.get("code", ""),
        "name": f"[Добавлен] {item_template['name']}",
        "qty": qty,
        "unit": item_template["unit"],
        "price": item_template["price"],
    })
    order["items"].append(new_line)
    order["collected"].append(False)
    flags = recompute_order_composition_flags(order["items"])
    order.update(flags)
    order["goods_subtotal"] = round(
        sum(it["qty"] * it["price"] for it in order["items"] if not it.get("is_work")), 2
    )
    order["works_subtotal"] = round(
        sum(it["qty"] * it["price"] for it in order["items"] if it.get("is_work")), 2
    )
    order["total_sum"] = round(sum(it["qty"] * it["price"] for it in order["items"]), 2)
    persist_active_orders(order_id)
    sync_stock_on_order_items_changed(order_id, order["items"])

    admin_text, client_text = render_order_texts(order_id, order["raw_data"], order["items"], order["total_sum"], order.get("lang", "ru"), modifier_pct=order.get("modifier_pct", 0.0))
    kb = make_warehouse_keyboard(order_id)

    bot.send_message(
        message.chat.id,
        f"✅ <b>Позиция добавлена!</b>\n• {item_template['name']}: {qty:g} {item_template['unit']}\n💰 Новая сумма: <b>{order['total_sum']:,.2f} ₽</b>",
        parse_mode="HTML",
    )
    bot.send_message(message.chat.id, admin_text, parse_mode="HTML", reply_markup=kb)

    client_id = order.get("client_id")
    if client_id:
        try:
            bot.send_message(client_id, f"ℹ️ <b>Менеджер добавил позицию в ваш заказ #{order_id}:</b>\n\n{client_text}", parse_mode="HTML")
        except Exception:
            pass


def process_cancel_reason(message, order_id, original_msg_id):
    reason = message.text.strip()
    order, order_id = _get_or_recover_order(order_id, call.message if 'call' in locals() else None)
    if not order:
        bot.reply_to(message, "Заказ не найден.")
        return

    manager_name = get_admin_name(message.from_user.id)
    order["status"] = "cancelled"
    order["cancel_reason"] = reason
    release_stock_on_cancel(order_id)
    persist_active_orders(order_id)

    new_kb = make_warehouse_keyboard(order_id)
    try:
        bot.edit_message_reply_markup(chat_id=message.chat.id, message_id=original_msg_id, reply_markup=new_kb)
    except Exception:
        pass

    update_sheet_status(order_id, "Отменён", cancel_reason=reason, comment=reason, manager=manager_name)
    bot.reply_to(message, f"✅ Заказ #{order_id} отменён ({manager_name}).\nПричина «{reason}» записана в Google Таблицу.", parse_mode="HTML")

    client_id = order.get("client_id")
    if client_id:
        try:
            bot.send_message(client_id, f"❌ <b>Ваш заказ #{order_id} отменён складом.</b>\nПричина: {reason}", parse_mode="HTML")
        except Exception:
            pass


@bot.message_handler(commands=['admin'])
def handle_admin_cmd(message):
    if not is_telegram_bot_owner(message.from_user.id):
        return
    render_url = get_public_base_url()
    admin_app_url = f"{render_url}/app?v={ASSET_VERSION}&spec={WAREHOUSE_BASELINE_REVISION}&admin=1"
    low_items = list_stock_items(low_only=True)
    low_note = f"\n⚠️ <b>Низкий остаток на складе:</b> {len(low_items)} поз." if low_items else "\n✅ Остатки склада в норме."
    kb = tele_types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        tele_types.InlineKeyboardButton("🖥 ПК-ВЕРСИЯ (В БРАУЗЕРЕ НА ВЕСЬ ЭКРАН)", callback_data="admin_desk_open"),
        tele_types.InlineKeyboardButton("👑 КАБИНЕТ АДМИНИСТРАТОРА (/staff)", web_app=tele_types.WebAppInfo(url=f"{render_url}/staff?v={ASSET_VERSION}")),
        tele_types.InlineKeyboardButton("🚀 СОЗДАТЬ ЗАКАЗ (КАК КЛИЕНТ)", web_app=tele_types.WebAppInfo(url=f"{render_url}/app?v={ASSET_VERSION}&spec={WAREHOUSE_BASELINE_REVISION}")),
        tele_types.InlineKeyboardButton("⚙️ Редактор прайса и смет", web_app=tele_types.WebAppInfo(url=admin_app_url)),
        tele_types.InlineKeyboardButton("📋 Монтажные карточки заказов (Админ / Бригадир)", callback_data="admin_mounting_cards"),
        tele_types.InlineKeyboardButton("📊 Скачать прайс и остатки Excel (.xlsx)", callback_data="admin_export_xlsx"),
        tele_types.InlineKeyboardButton("📈 Выгрузить аналитику заказов (.xlsx)", callback_data="admin_export_analytics"),
        tele_types.InlineKeyboardButton("🗄 Горячий бэкап базы данных (.zip)", callback_data="admin_db_backup_now"),
        tele_types.InlineKeyboardButton("📥 Скачать резервный JSON (catalog_config.json)", callback_data="admin_export_cfg"),
    )
    bot.send_message(
        message.chat.id,
        "👑 <b>Панель управления ботом «МИШКА» (только для владельца)</b>\n\n"
        "• <b>Excel-управление:</b> скачайте шаблон <code>.xlsx</code>, отредактируйте цены, остатки склада или добавьте позиции и отправьте файл обратно сюда — бот покажет сводку изменений перед применением.\n"
        "• <b>Восстановление:</b> отправьте файл <code>catalog_config.json</code> сюда в чат для полного восстановления."
        f"{low_note}",
        parse_mode="HTML",
        reply_markup=kb,
    )


@bot.message_handler(content_types=['document'])
def handle_admin_document_restore(message):
    if not is_telegram_bot_owner(message.from_user.id):
        return
    doc = message.document
    if not doc or not doc.file_name:
        return
    fname = doc.file_name.lower()
    if fname.endswith(".xlsx"):
        try:
            file_info = bot.get_file(doc.file_id)
            downloaded = bot.download_file(file_info.file_path)
            res = preview_excel_import(downloaded, filename=doc.file_name)
            if res.get("status") != "ok":
                errs = "\n".join(f"• {e}" for e in res.get("errors", []))
                bot.reply_to(message, f"⚠️ <b>{res.get('message', 'Ошибка проверки Excel')}</b>\n{errs}", parse_mode="HTML")
                return
            st = res["stats"]
            token = res["preview_token"]
            lines = [
                f"📊 <b>Предпросмотр импорта: {doc.file_name}</b>",
                f"• Обновлено цен: <b>{st['updated_prices']}</b>",
                f"• Обновлено остатков склада: <b>{st.get('updated_stock', 0)}</b>",
                f"• Добавлено позиций: <b>{st['added']}</b>",
                f"• Удалено позиций: <b>{st['deleted']}</b>",
            ]
            if res.get("warnings"):
                lines.append("\n⚠️ <b>Предупреждения (проверьте скачки цен):</b>")
                for w in res["warnings"][:8]:
                    lines.append(f"• {w}")
            if res.get("changes_preview"):
                lines.append("\n📝 <b>Примеры изменений:</b>")
                for ch in res["changes_preview"][:8]:
                    if ch["action"] == "Цена":
                        lines.append(f"• [{ch['sheet']}] {ch['name'][:32]}: {ch['old_price']:,.0f} → <b>{ch['new_price']:,.0f} ₽</b>")
                    else:
                        lines.append(f"• [{ch['sheet']}] {ch['action']}: {ch['name'][:36]}")
            kb = tele_types.InlineKeyboardMarkup(row_width=2)
            kb.add(
                tele_types.InlineKeyboardButton("✅ Применить прайс", callback_data=f"xlcommit_{token}"),
                tele_types.InlineKeyboardButton("❌ Отмена", callback_data=f"xlcancel_{token}"),
            )
            bot.reply_to(message, "\n".join(lines), parse_mode="HTML", reply_markup=kb)
        except Exception as e:
            bot.reply_to(message, f"⚠️ Ошибка обработки Excel-файла: {e}")
        return

    if not fname.endswith(".json"):
        return
    try:
        file_info = bot.get_file(doc.file_id)
        downloaded = bot.download_file(file_info.file_path)
        restored_cfg = json.loads(downloaded.decode("utf-8"))
        create_catalog_snapshot(get_full_config(include_all_discounts=True), reason="До восстановления JSON в ТГ", actor=f"tg:{message.from_user.id}")
        apply_config_dict(restored_cfg, prune_missing=True)
        saved_cfg = save_config_locally()
        sync_config_to_cloud(saved_cfg)
        log_audit_event(f"tg:{message.from_user.id}", "json_restore", "catalog", f"Восстановление из {doc.file_name}")
        bot.reply_to(message, "✅ <b>Конфигурация и прайс-лист успешно восстановлены из файла!</b> Все цены, товары и описания обновлены.", parse_mode="HTML")
    except Exception as e:
        bot.reply_to(message, f"⚠️ Ошибка чтения JSON-файла: {e}")


def _resolve_bot_user_role(tg_user_id) -> tuple[str, str]:
    """Возвращает (role, display_name) для пользователя Telegram (ENV -> БД сотрудников -> partner)."""
    from staff_env_roles import resolve_env_role_for_tg_id
    env_rec = resolve_env_role_for_tg_id(tg_user_id)
    if env_rec:
        return env_rec["role"], env_rec["name"]
    try:
        from blueprints.shared import IOS_USERS_DB, load_ios_users, builtin_staff_accounts_live
        from ios_auth_helpers import normalize_role
        load_ios_users()
        tid = str(tg_user_id)
        for rec in list(builtin_staff_accounts_live().values()) + list(IOS_USERS_DB.values()):
            if str(rec.get("id") or "").strip() == tid and not rec.get("blocked"):
                r = normalize_role(rec.get("role"))
                if r in ("admin", "warehouse", "foreman"):
                    return r, str(rec.get("name") or r)
    except Exception:
        pass
    return "partner", ""


@bot.message_handler(commands=['myid', 'id'])
def handle_myid_cmd(message):
    tid = message.from_user.id
    role, rname = _resolve_bot_user_role(tid)
    role_labels = {
        "admin": "👑 Администратор (владелец)",
        "warehouse": "📦 Складской сотрудник",
        "foreman": "👷 Бригадир",
        "partner": "🤝 Клиент / B2B-партнёр",
    }
    if role == "admin":
        extra = "\n\nДоступные кабинеты: /staff (мобильный) и /desk (ПК-версия в браузере на весь экран)"
    elif role in ("warehouse", "foreman"):
        extra = "\n\nОткройте рабочий кабинет командой /staff"
    else:
        extra = "\n\nПередайте этот Telegram ID администратору, чтобы он добавил вас в кабинет склада или бригадира."
    bot.send_message(
        message.chat.id,
        f"🆔 <b>Ваш Telegram ID:</b> <code>{tid}</code>\n"
        f"👤 <b>Текущая роль:</b> {role_labels.get(role, role)}{extra}",
        parse_mode="HTML",
    )


def _lookup_admin_email_by_tg_id(tg_user_id) -> str:
    try:
        from blueprints.shared import IOS_USERS_DB, load_ios_users, builtin_staff_accounts_live
        load_ios_users()
        tid = str(tg_user_id).strip()
        for rec in list(builtin_staff_accounts_live().values()) + list(IOS_USERS_DB.values()):
            if str(rec.get("id") or "").strip() == tid and not rec.get("blocked"):
                em = str(rec.get("email") or "").strip().lower()
                if em:
                    return em
    except Exception:
        pass
    return ""


def _build_admin_desk_payload(tg_user, resolved_name: str = "") -> tuple[str, tele_types.InlineKeyboardMarkup]:
    import datetime as _dt
    from blueprints.desk_bp import create_browser_handoff_url

    tid = str(getattr(tg_user, "id", "") or "").strip()
    tg_first = str(getattr(tg_user, "first_name", "") or "").strip()
    tg_last = str(getattr(tg_user, "last_name", "") or "").strip()
    tg_full = f"{tg_first} {tg_last}".strip()
    display_name = resolved_name or tg_full or "Владелец"
    email = _lookup_admin_email_by_tg_id(tid)

    handoff_url, _ = create_browser_handoff_url(
        tid,
        email=email,
        name=display_name,
        role="admin",
        ttl_seconds=300,
    )
    now_hhmm = _dt.datetime.now().strftime("%H:%M:%S")
    kb = tele_types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        tele_types.InlineKeyboardButton("🖥 Открыть ПК-версию в браузере (на весь экран)", url=handoff_url),
        tele_types.InlineKeyboardButton("🔄 Обновить ссылку для входа", callback_data="admin_desk_refresh"),
    )
    text = (
        "🖥 <b>ПК-версия «МИШКА» (/desk)</b>\n"
        f"👤 {display_name} (<code>{tid}</code>)\n\n"
        "Нажмите кнопку ниже — кабинет откроется в системном браузере <b>на весь экран</b> с автоматическим входом без пароля.\n"
        f"<i>Одноразовая ссылка создана в {now_hhmm} и действует 5 минут. Если она устареет, нажмите «Обновить ссылку».</i>"
    )
    return text, kb


@bot.message_handler(commands=['desk', 'pc', 'desktop'])
def handle_desk_cmd(message):
    tid = message.from_user.id
    role, rname = _resolve_bot_user_role(tid)
    if not (role == "admin" or is_telegram_bot_owner(tid)):
        bot.send_message(
            message.chat.id,
            "🔒 <b>ПК-версия «МИШКА» доступна только владельцам и администраторам.</b>",
            parse_mode="HTML",
        )
        return
    try:
        text_desk, kb_desk = _build_admin_desk_payload(message.from_user, rname)
        bot.send_message(message.chat.id, text_desk, parse_mode="HTML", reply_markup=kb_desk)
    except Exception as e:
        bot.send_message(message.chat.id, f"⚠️ Не удалось сформировать ссылку для входа в ПК-версию: {e}")


@bot.message_handler(commands=['staff', 'cabinet', 'work'])
def handle_staff_cmd(message):
    tid = message.from_user.id
    role, rname = _resolve_bot_user_role(tid)
    render_url = get_public_base_url()
    staff_url = f"{render_url}/staff?v={ASSET_VERSION}"

    if role not in ("admin", "warehouse", "foreman"):
        bot.send_message(
            message.chat.id,
            f"🔐 <b>Рабочий кабинет сотрудников «МИШКА»</b>\n\n"
            f"Ваш Telegram ID: <code>{tid}</code>\n"
            f"Доступ к кабинету склада или бригадира выдаётся администратором. "
            f"Перешлите этот ID руководителю для подключения учётной записи.",
            parse_mode="HTML",
        )
        return

    btn_titles = {
        "admin": "👑 ОТКРЫТЬ КАБИНЕТ АДМИНИСТРАТОРА",
        "warehouse": "📦 ОТКРЫТЬ КАБИНЕТ СКЛАДА",
        "foreman": "👷 ОТКРЫТЬ КАБИНЕТ БРИГАДИРА",
    }
    role_desc = {
        "admin": "Полное управление заказами, монтажными карточками, бригадирами, партнёрами и доступами.",
        "warehouse": "Заказы на комплектацию, отметка собранных позиций и просмотр остатков склада.",
        "foreman": "Назначенные монтажные карточки, маршруты, фиксация наличных и 5-этапный фотоотчёт.",
    }
    kb = tele_types.InlineKeyboardMarkup(row_width=1)
    kb.add(tele_types.InlineKeyboardButton(btn_titles[role], web_app=tele_types.WebAppInfo(url=staff_url)))
    if role == "admin":
        kb.add(tele_types.InlineKeyboardButton("🖥 ПК-ВЕРСИЯ (В БРАУЗЕРЕ НА ВЕСЬ ЭКРАН)", callback_data="admin_desk_open"))
    bot.send_message(
        message.chat.id,
        f"<b>{btn_titles[role]}</b>\n"
        f"👤 {rname or 'Сотрудник'} (<code>{tid}</code>)\n\n"
        f"{role_desc[role]}",
        parse_mode="HTML",
        reply_markup=kb,
    )


@bot.message_handler(commands=['start'])
def handle_start(message):
    text_parts = (message.text or "").strip().split(maxsplit=1)
    if len(text_parts) > 1 and text_parts[1].lower().startswith("link_"):
        raw_code = text_parts[1].strip()
        tg_id = str(message.from_user.id)
        linked = consume_telegram_link_token(raw_code, tg_id)
        if linked:
            disc = get_user_discount_entry(tg_id, email=linked.get("email", ""), phone=linked.get("phone", ""))
            disc_note = f"\n🏷 Ваша персональная скидка/наценка: <b>{disc['percent']:+.1f}%</b>" if disc else ""
            bot.send_message(
                message.chat.id,
                f"🔗 <b>Аккаунты успешно объединены!</b>\n"
                f"• Telegram ID: <code>{tg_id}</code>\n"
                f"• Email (iOS/Android): <code>{linked.get('email') or '—'}</code>\n"
                f"• Телефон: <code>{linked.get('phone') or '—'}</code>{disc_note}\n\n"
                f"Теперь ваши персональные скидки, черновики смет и история заказов синхронизируются между Telegram и мобильным приложением!",
                parse_mode="HTML",
            )
        else:
            bot.send_message(
                message.chat.id,
                "⚠️ Код привязки недействителен или истёк (срок действия 15 минут). Запросите новую ссылку в приложении.",
            )

    render_url = get_public_base_url()
    ref_q = ""
    if len(text_parts) > 1 and text_parts[1].lower().startswith("ref_"):
        raw_ref = text_parts[1].strip()[4:].upper()
        if raw_ref:
            ref_q = f"&ref={raw_ref}"
    web_app_url = f"{render_url}/app?v={ASSET_VERSION}&spec={WAREHOUSE_BASELINE_REVISION}{ref_q}"
    staff_url = f"{render_url}/staff?v={ASSET_VERSION}"

    role, _ = _resolve_bot_user_role(message.from_user.id)
    inline_kb = tele_types.InlineKeyboardMarkup(row_width=1)

    if role == "admin":
        inline_kb.add(
            tele_types.InlineKeyboardButton("🚀 СОЗДАТЬ ЗАКАЗ (КАК КЛИЕНТ) 📦", web_app=tele_types.WebAppInfo(url=web_app_url)),
            tele_types.InlineKeyboardButton("👑 КАБИНЕТ АДМИНИСТРАТОРА (КАРТОЧКИ / ДОСТУПЫ)", web_app=tele_types.WebAppInfo(url=staff_url)),
            tele_types.InlineKeyboardButton("🖥 ПК-ВЕРСИЯ (В БРАУЗЕРЕ НА ВЕСЬ ЭКРАН)", callback_data="admin_desk_open"),
            tele_types.InlineKeyboardButton("📍 Где наш склад? (Маршрут Яндекс)", url=YANDEX_MAPS_URL),
        )
    elif role == "warehouse":
        inline_kb.add(
            tele_types.InlineKeyboardButton("📦 ОТКРЫТЬ КАБИНЕТ СКЛАДА", web_app=tele_types.WebAppInfo(url=staff_url)),
            tele_types.InlineKeyboardButton("📍 Склад на карте (Яндекс)", url=YANDEX_MAPS_URL),
        )
    elif role == "foreman":
        inline_kb.add(
            tele_types.InlineKeyboardButton("👷 ОТКРЫТЬ КАБИНЕТ БРИГАДИРА", web_app=tele_types.WebAppInfo(url=staff_url)),
            tele_types.InlineKeyboardButton("📍 Склад на карте (Яндекс)", url=YANDEX_MAPS_URL),
        )
    else:
        inline_kb.add(
            tele_types.InlineKeyboardButton("🚀 НАЖМИТЕ СЮДА — ОТКРЫТЬ СКЛАД 📦", web_app=tele_types.WebAppInfo(url=web_app_url)),
            tele_types.InlineKeyboardButton("📍 Где наш склад? (Маршрут Яндекс)", url=YANDEX_MAPS_URL),
        )

    if role == "warehouse":
        caption_text = (
            "📦 <b>Рабочее место склада «МИШКА»</b>\n\n"
            "Нажмите кнопку ниже, чтобы открыть очередь заказов на комплектацию, "
            "отмечать собранные позиции и проверять складские остатки."
        )
    elif role == "foreman":
        caption_text = (
            "👷 <b>Рабочее место бригадира «МИШКА»</b>\n\n"
            "Нажмите кнопку ниже, чтобы открыть назначенные монтажные карточки, "
            "посмотреть комплектацию, зафиксировать наличные и загрузить фотоотчёт."
        )
    else:
        caption_text = (
            "👋 <b>Добро пожаловать на склад завода «МИШКА»!</b>\n\n"
            "Здесь вы можете за 1 минуту собрать полную смету по обустройству скважины с актуальными ценами:\n"
            "• <b>Кессоны «МИШКА»</b> (с частотным преобразователем или гидробаком Belamos)\n"
            "• <b>Обустройство со скважинным адаптером</b>\n"
            "• <b>Скважинные насосы и комплектующие</b>\n\n"
            "🚚 <i>Доступен самовывоз со склада или доставка на объект!</i>\n\n"
            "👇 <b>НАЖМИТЕ КНОПКУ НИЖЕ ДЛЯ ВХОДА В ПРИЛОЖЕНИЕ:</b>"
        )
    try:
        bot.send_photo(message.chat.id, photo=WELCOME_BANNER_URL, caption=caption_text, reply_markup=inline_kb, parse_mode="HTML")
    except Exception:
        bot.send_message(message.chat.id, caption_text, reply_markup=inline_kb, parse_mode="HTML")
