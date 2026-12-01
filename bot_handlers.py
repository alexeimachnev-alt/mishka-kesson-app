# -*- coding: utf-8 -*-
"""Обработчики команд, inline-кнопок и загрузки документов Telegram-бота ПК «МИШКА»."""
import io as _io
import json
import os
from telebot import types as tele_types

from blueprints.shared import bot
from calc_module import (
    build_order_payload,
    make_warehouse_keyboard,
    update_sheet_status,
    render_order_texts,
    get_admin_name,
    recompute_order_composition_flags,
    tag_item_category,
    ACTIVE_ORDERS,
    get_active_order,
    persist_active_orders,
    ADMIN_CHAT_IDS,
    MESSAGES,
    ALL_CATALOG_ITEMS,
    YANDEX_MAPS_URL,
)
from admin_config import (
    CONFIG_FILE_PATH,
    is_owner_admin,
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


@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    data = call.data

    if data == "admin_db_backup_now":
        if not is_owner_admin(call.from_user.id):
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
        if not is_owner_admin(call.from_user.id):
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
        if not is_owner_admin(call.from_user.id):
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
        if not is_owner_admin(call.from_user.id):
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

    if data.startswith("xlcommit_"):
        if not is_owner_admin(call.from_user.id):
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

    if data.startswith("chk_"):
        try:
            rest = data[4:]
            raw_oid, idx_str = rest.rsplit("_", 1)
            item_idx = int(idx_str)
        except Exception:
            bot.answer_callback_query(call.id, "Некорректный формат кнопки")
            return

        order, order_id = get_active_order(raw_oid)
        if not order:
            bot.answer_callback_query(call.id, "Заказ не найден")
            return

        items = order.get("items") or []
        if item_idx < 0 or item_idx >= len(items):
            bot.answer_callback_query(call.id, "Позиция не найдена в заказе")
            return

        order["collected"][item_idx] = not order["collected"][item_idx]
        persist_active_orders(order_id)
        new_kb = make_warehouse_keyboard(order_id)
        try:
            bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=new_kb)
        except Exception:
            pass

        st = "взят со склада ✅" if order["collected"][item_idx] else "снят с отметки ❌"
        bot.answer_callback_query(call.id, f"{order['items'][item_idx]['name']}: {st}")

    elif data.startswith("agree_"):
        order_id = data.split("_", 1)[1]
        order, order_id = get_active_order(order_id)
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

        persist_active_orders()
        new_kb = make_warehouse_keyboard(order_id)
        try:
            bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=new_kb)
        except Exception:
            pass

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
        order, order_id = get_active_order(order_id)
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

        persist_active_orders()
        new_kb = make_warehouse_keyboard(order_id)
        try:
            bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=new_kb)
        except Exception:
            pass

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
        order, order_id = get_active_order(order_id)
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

        order, order_id = get_active_order(order_id)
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
        persist_active_orders()

        new_kb = make_warehouse_keyboard(order_id)
        try:
            bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=new_kb)
        except Exception:
            pass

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
        order, order_id = get_active_order(order_id)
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
        order, order_id = get_active_order(order_id)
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
        order, order_id = get_active_order(order_id)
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

        order, order_id = get_active_order(order_id)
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
        order, order_id = get_active_order(order_id)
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

        order, order_id = get_active_order(order_id)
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
        persist_active_orders()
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
        order, order_id = get_active_order(order_id)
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

    order, order_id = get_active_order(order_id)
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
    persist_active_orders()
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
    order, order_id = get_active_order(order_id)
    if not order:
        bot.reply_to(message, "Заказ не найден.")
        return

    manager_name = get_admin_name(message.from_user.id)
    order["status"] = "cancelled"
    order["cancel_reason"] = reason
    release_stock_on_cancel(order_id)
    persist_active_orders()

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
    if not is_owner_admin(message.from_user.id):
        return
    render_url = os.getenv("RENDER_EXTERNAL_URL", "https://mishka-kesson-app.onrender.com").rstrip("/")
    admin_app_url = f"{render_url}/app?admin=1"
    low_items = list_stock_items(low_only=True)
    low_note = f"\n⚠️ <b>Низкий остаток на складе:</b> {len(low_items)} поз." if low_items else "\n✅ Остатки склада в норме."
    kb = tele_types.InlineKeyboardMarkup(row_width=1)
    kb.add(
        tele_types.InlineKeyboardButton("👑 ОТКРЫТЬ АДМИН-ПАНЕЛЬ УПРАВЛЕНИЯ", web_app=tele_types.WebAppInfo(url=admin_app_url)),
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
    if not is_owner_admin(message.from_user.id):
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

    render_url = os.getenv("RENDER_EXTERNAL_URL", "https://mishka-kesson-app.onrender.com").rstrip("/")
    ref_param = ""
    if len(text_parts) > 1 and text_parts[1].lower().startswith("ref_"):
        raw_ref = text_parts[1].strip()[4:].upper()
        if raw_ref:
            ref_param = f"?ref={raw_ref}"
    web_app_url = f"{render_url}/app{ref_param}"

    inline_kb = tele_types.InlineKeyboardMarkup(row_width=1)
    inline_kb.add(
        tele_types.InlineKeyboardButton("🚀 НАЖМИТЕ СЮДА — ОТКРЫТЬ СКЛАД 📦", web_app=tele_types.WebAppInfo(url=web_app_url)),
        tele_types.InlineKeyboardButton("📍 Где наш склад? (Маршрут Яндекс)", url=YANDEX_MAPS_URL),
    )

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
