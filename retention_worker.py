# -*- coding: utf-8 -*-
"""
Фоновый сервис автоматических напоминаний ПК «МИШКА»:
1. Автодожим незавершённых расчётов (через 2 часа после расчёта, если заказ не оформлен).
2. Напоминание о плановом ТО гидробака и скважины (через 11 месяцев после выдачи заказа).
"""
import os
import json
import threading
import time
import requests
from db_layer import init_db_and_migrate, db_session
from order_drafts import due_order_drafts, mark_order_draft_reminded, defer_order_draft_reminder

ABANDONED_DELAY_SECONDS = int(os.getenv("ABANDONED_CART_DELAY_SEC", "7200"))
MAINTENANCE_DELAY_SECONDS = int(os.getenv("MAINTENANCE_REMINDER_DAYS", "330")) * 86400
WORKER_INTERVAL_SECONDS = 300


def _cart_key(user_id: str = "", email: str = "", phone: str = "") -> str:
    uid = str(user_id or "").strip()
    if uid and uid != "0":
        return f"uid:{uid}"
    em = str(email or "").strip().lower()
    if em and "@" in em:
        return f"email:{em}"
    digits = "".join(ch for ch in str(phone or "") if ch.isdigit())
    if len(digits) >= 10:
        return f"phone:{digits[-10:]}"
    return ""


def record_abandoned_cart(*, user_id: str = "", email: str = "", phone: str = "", client_name: str = "", total_sum: float = 0.0, items: list = None, state: dict = None):
    key = _cart_key(user_id, email, phone)
    if not key or float(total_sum or 0) <= 0:
        return
    init_db_and_migrate()
    now = time.time()
    with db_session() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO abandoned_carts
               (cart_key, user_id, email, phone, client_name, total_sum, items_json, state_json, updated_ts, notified_ts)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)""",
            (
                key,
                str(user_id or ""),
                str(email or "").strip().lower(),
                str(phone or "").strip(),
                str(client_name or "").strip(),
                float(total_sum or 0),
                json.dumps(items or [], ensure_ascii=False),
                json.dumps(state or {}, ensure_ascii=False),
                now,
            ),
        )


def clear_abandoned_cart(*, user_id: str = "", email: str = "", phone: str = ""):
    init_db_and_migrate()
    keys = {
        _cart_key(user_id=user_id),
        _cart_key(email=email),
        _cart_key(phone=phone),
    }
    keys.discard("")
    if not keys:
        return
    with db_session() as conn:
        for k in keys:
            conn.execute("DELETE FROM abandoned_carts WHERE cart_key = ?", (k,))


def schedule_maintenance_reminder(order_id: str, order: dict):
    init_db_and_migrate()
    oid = str(order_id or "").strip()
    if not oid or not isinstance(order, dict):
        return
    raw = order.get("raw_data") or {}
    now = time.time()
    due = now + MAINTENANCE_DELAY_SECONDS
    with db_session() as conn:
        existing = conn.execute("SELECT order_id FROM maintenance_reminders WHERE order_id = ?", (oid,)).fetchone()
        if existing:
            return
        conn.execute(
            """INSERT INTO maintenance_reminders
               (order_id, user_id, email, phone, client_name, completed_ts, due_ts, notified_ts)
               VALUES (?, ?, ?, ?, ?, ?, ?, 0)""",
            (
                oid,
                str(order.get("client_id") or ""),
                str(order.get("client_email") or raw.get("email") or "").strip().lower(),
                str(order.get("phone") or ""),
                str(order.get("client_name") or "Заказчик"),
                now,
                due,
            ),
        )


def _send_tg_message(chat_id: str, text: str, webapp_url: str = "") -> bool:
    bot_token = (os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("BOT_TOKEN") or "").strip()
    if not bot_token or bot_token.startswith("0:"):
        return False
    cid = str(chat_id or "").strip()
    if not cid or not cid.isdigit():
        return False
    payload = {"chat_id": int(cid), "text": text, "parse_mode": "HTML"}
    if webapp_url:
        payload["reply_markup"] = {
            "inline_keyboard": [[{"text": "🚀 Открыть расчёт в приложении", "web_app": {"url": webapp_url}}]]
        }
    try:
        r = requests.post(f"https://api.telegram.org/bot{bot_token}/sendMessage", json=payload, timeout=10)
        return r.status_code == 200
    except Exception:
        return False


def run_retention_cycle_now(force_all: bool = False) -> dict:
    init_db_and_migrate()
    now = time.time()
    render_url = os.getenv("RENDER_EXTERNAL_URL", "https://mishka-kesson-app.onrender.com").rstrip("/")
    try:
        from blueprints.core_bp import ASSET_VERSION
        webapp_url = f"{render_url}/app?v={ASSET_VERSION}"
    except Exception:
        webapp_url = f"{render_url}/app"

    sent_abandoned = 0
    sent_maintenance = 0
    sent_order_draft_reminders = 0

    # Три напоминания о незавершённом заказе: через 1, 3 и 6 часов от начала.
    # Состояние каждого шага хранится в SQLite и переживает перезапуск процесса.
    for draft in due_order_drafts(now=now, limit=100):
        stage = int(draft.get("reminder_stage") or 0) + 1
        if stage > 3:
            continue
        total_s = f"{float(draft.get('total_sum') or 0):,.0f}".replace(",", " ")
        title = str(draft.get("title") or "Ваш заказ")
        msg = (
            f"👋 <b>Вы не завершили оформление заказа в ПК «МИШКА»</b>\n\n"
            f"{title}\n"
            f"Предварительная сумма: <b>{total_s} ₽</b>\n\n"
            f"Ваш черновик сохранён. Вернитесь в приложение и продолжите оформление."
        )
        delivered = False
        uid = str(draft.get("user_id") or "")
        if uid.isdigit():
            delivered = _send_tg_message(uid, msg, webapp_url=webapp_url)
        email = str(draft.get("email") or "").strip().lower()
        if email:
            try:
                from ios_push import send_push_to_email
                if send_push_to_email(email, "Вы не завершили оформление заказа", f"Черновик сохранён. Сумма: {total_s} ₽. Вернитесь в приложение."):
                    delivered = True
            except Exception:
                pass
        # Не теряем задачу при временной недоступности канала: повторим на следующем цикле.
        if delivered:
            mark_order_draft_reminded(str(draft["draft_id"]), stage, now=now)
            sent_order_draft_reminders += 1
        else:
            defer_order_draft_reminder(str(draft["draft_id"]), now=now)

    with db_session() as conn:
        cutoff = now if force_all else (now - ABANDONED_DELAY_SECONDS)
        carts = conn.execute(
            "SELECT * FROM abandoned_carts WHERE notified_ts = 0 AND updated_ts <= ?",
            (cutoff,),
        ).fetchall()

        for c in carts:
            total_s = f"{float(c['total_sum'] or 0):,.0f}".replace(",", " ")
            try:
                items = json.loads(c["items_json"] or "[]")
            except Exception:
                items = []
            preview_lines = "\n".join(f"• {it.get('name', 'Позиция')} — {it.get('qty', 1):g} {it.get('unit', 'шт')}" for it in items[:4])
            msg = (
                f"👋 <b>Вы собирали смету на складе ПК «МИШКА»</b>\n\n"
                f"{preview_lines}\n"
                f"💰 Расчётная сумма: <b>{total_s} ₽</b>\n\n"
                f"<i>Если остались вопросы по подбору насоса, кессона или доставке — нажмите кнопку ниже, чтобы вернуться к расчёту и оформить заказ.</i>"
            )
            delivered = False
            if c["user_id"] and str(c["user_id"]).isdigit():
                delivered = _send_tg_message(str(c["user_id"]), msg, webapp_url=webapp_url)
            if c["email"]:
                try:
                    from ios_push import send_push_to_email
                    if send_push_to_email(str(c["email"]), "Ваша смета ПК «МИШКА» ждёт оформления", f"Расчёт на сумму {total_s} ₽ сохранён в приложении"):
                        delivered = True
                except Exception:
                    pass
            if delivered or not force_all:
                conn.execute("UPDATE abandoned_carts SET notified_ts = ? WHERE cart_key = ?", (now, c["cart_key"]))
                if delivered:
                    sent_abandoned += 1

        due_cutoff = (now + 365 * 86400) if force_all else now
        rems = conn.execute(
            "SELECT * FROM maintenance_reminders WHERE notified_ts = 0 AND due_ts <= ?",
            (due_cutoff,),
        ).fetchall()

        for r in rems:
            oid = str(r["order_id"])
            msg = (
                f"🛠 <b>Плановое напоминание о ТО от ПК «МИШКА»</b>\n\n"
                f"Прошло 11 месяцев с момента отгрузки вашего заказа <b>#{oid}</b>.\n"
                f"Рекомендуем провести плановую профилактику системы водоснабжения:\n"
                f"• Проверить давление воздуха в гидроаккумуляторе (должно быть на 10% ниже порога включения насоса)\n"
                f"• Промыть фильтр грубой очистки\n"
                f"• Проверить герметичность оголовка / кессона\n\n"
                f"<i>При необходимости расходников или выезда мастера — оформите заявку в приложении «МИШКА».</i>"
            )
            delivered = False
            if r["user_id"] and str(r["user_id"]).isdigit():
                delivered = _send_tg_message(str(r["user_id"]), msg, webapp_url=webapp_url)
            if r["email"]:
                try:
                    from ios_push import send_push_to_email
                    if send_push_to_email(str(r["email"]), "Плановое ТО системы водоснабжения", f"Прошло 11 месяцев с заказа #{oid} — проверьте давление в гидробаке"):
                        delivered = True
                except Exception:
                    pass
            if delivered or not force_all:
                conn.execute("UPDATE maintenance_reminders SET notified_ts = ? WHERE order_id = ?", (now, oid))
                if delivered:
                    sent_maintenance += 1

    return {
        "sent_abandoned": sent_abandoned,
        "sent_maintenance": sent_maintenance,
        "sent_order_draft_reminders": sent_order_draft_reminders,
    }


def get_retention_stats() -> dict:
    init_db_and_migrate()
    with db_session() as conn:
        pending_order_drafts = conn.execute("SELECT COUNT(*) FROM order_drafts WHERE status='open'").fetchone()[0]
        pending_carts = conn.execute("SELECT COUNT(*) FROM abandoned_carts WHERE notified_ts = 0").fetchone()[0]
        notified_carts = conn.execute("SELECT COUNT(*) FROM abandoned_carts WHERE notified_ts > 0").fetchone()[0]
        pending_to = conn.execute("SELECT COUNT(*) FROM maintenance_reminders WHERE notified_ts = 0").fetchone()[0]
        notified_to = conn.execute("SELECT COUNT(*) FROM maintenance_reminders WHERE notified_ts > 0").fetchone()[0]
    return {
        "order_drafts_open": pending_order_drafts,
        "abandoned_pending": pending_carts,
        "abandoned_notified": notified_carts,
        "maintenance_pending": pending_to,
        "maintenance_notified": notified_to,
    }


def start_retention_background_worker():
    if os.getenv("DISABLE_RETENTION_WORKER", "0").strip() in ("1", "true", "yes"):
        return

    def _loop():
        time.sleep(25)
        while True:
            try:
                run_retention_cycle_now(force_all=False)
            except Exception as e:
                print(f"[RETENTION WORKER ERR] {e}")
            time.sleep(WORKER_INTERVAL_SECONDS)

    threading.Thread(target=_loop, daemon=True).start()
