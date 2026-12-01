# -*- coding: utf-8 -*-
"""
Реферальный кэшбэк-кошелёк для монтажников и дилеров ПК «МИШКА».
- У каждого партнёра-монтажника есть персональный промокод (например, MK-4821) и ссылка.
- Когда розничный клиент оформляет заказ по промокоду, клиент получает скидку (по умолчанию 3%),
  а монтажнику после оплаты заказа ('paid') начисляется кэшбэк (по умолчанию 5%) на бонусный счёт.
- Накопленные бонусы монтажник может списывать на оплату следующих заказов в ПК «МИШКА».
"""
import datetime
import os
import re
import secrets
import uuid
import requests

from db_layer import init_db_and_migrate, db_session
from account_linking import expand_linked_identities


def _now_str() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _clean_promo(code: str) -> str:
    raw = re.sub(r"[^A-Z0-9_-]+", "", str(code or "").strip().upper())
    return raw[:24]


def _generate_unique_promo(conn, hint_name: str = "") -> str:
    translit = {
        "а": "A", "б": "B", "в": "V", "г": "G", "д": "D", "е": "E", "ё": "E",
        "ж": "ZH", "з": "Z", "и": "I", "й": "Y", "к": "K", "л": "L", "м": "M",
        "н": "N", "о": "O", "п": "P", "р": "R", "с": "S", "т": "T", "у": "U",
        "ф": "F", "х": "H", "ц": "TS", "ч": "CH", "ш": "SH", "щ": "SCH",
        "ы": "Y", "э": "E", "ю": "YU", "я": "YA",
    }
    letters = "".join(translit.get(ch.lower(), ch.upper()) for ch in str(hint_name or "") if ch.isalpha())
    prefix = re.sub(r"[^A-Z]", "", letters)[:4] or "MK"
    for _ in range(30):
        candidate = f"{prefix}-{secrets.randbelow(9000) + 1000}"
        row = conn.execute("SELECT partner_id FROM referral_partners WHERE promo_code = ?", (candidate,)).fetchone()
        if not row:
            return candidate
    return f"MK-{secrets.token_hex(3).upper()}"


def _resolve_partner_by_identities(conn, *, user_id: str = "", email: str = "", phone: str = "") -> dict | None:
    linked = expand_linked_identities(user_id=str(user_id or ""), email=email, phone=phone)
    candidates = []
    for u in linked.get("user_ids", []):
        if u and u != "0":
            candidates.append(str(u))
    for em in linked.get("emails", []):
        if em:
            candidates.append(str(em).lower())
    for ph in linked.get("phones", []):
        if ph:
            candidates.append(str(ph))

    for cid in candidates:
        row = conn.execute(
            "SELECT * FROM referral_partners WHERE partner_id = ? OR LOWER(partner_email) = ? OR partner_phone = ?",
            (cid, cid.lower(), cid),
        ).fetchone()
        if row:
            return dict(row)
    return None


def get_or_create_partner_profile(
    *,
    user_id: str = "",
    email: str = "",
    phone: str = "",
    name: str = "",
    auto_create: bool = False,
) -> dict | None:
    init_db_and_migrate()
    uid = str(user_id or "").strip()
    if uid == "0":
        uid = ""
    em = str(email or "").strip().lower()
    ph = str(phone or "").strip()

    with db_session() as conn:
        existing = _resolve_partner_by_identities(conn, user_id=uid, email=em, phone=ph)
        if existing:
            return existing
        if not auto_create:
            return None

        primary_id = uid or em or "".join(ch for ch in ph if ch.isdigit())
        if not primary_id:
            return None

        promo = _generate_unique_promo(conn, hint_name=name)
        now = _now_str()
        conn.execute(
            """INSERT INTO referral_partners
               (partner_id, promo_code, partner_name, partner_phone, partner_email,
                client_discount_pct, cashback_pct, balance_rub, total_earned_rub, total_spent_rub, is_active, created_at)
               VALUES (?, ?, ?, ?, ?, 3.0, 5.0, 0.0, 0.0, 0.0, 1, ?)""",
            (primary_id, promo, name or f"Партнёр {primary_id}", ph, em, now),
        )
        row = conn.execute("SELECT * FROM referral_partners WHERE partner_id = ?", (primary_id,)).fetchone()
        return dict(row) if row else None


def get_partner_dashboard(*, user_id: str = "", email: str = "", phone: str = "") -> dict:
    init_db_and_migrate()
    bot_username = (os.getenv("TELEGRAM_BOT_USERNAME") or "mishka_kesson_bot").strip().lstrip("@")
    with db_session() as conn:
        partner = _resolve_partner_by_identities(conn, user_id=user_id, email=email, phone=phone)
        if not partner:
            return {"activated": False}
        tx_rows = conn.execute(
            "SELECT * FROM referral_transactions WHERE partner_id = ? ORDER BY created_at DESC LIMIT 25",
            (partner["partner_id"],),
        ).fetchall()
        txs = [dict(r) for r in tx_rows]
        referred_orders_cnt = conn.execute(
            "SELECT COUNT(*) FROM referral_transactions WHERE partner_id = ? AND tx_type = 'earn'",
            (partner["partner_id"],),
        ).fetchone()[0]
        partner["referral_link"] = f"https://t.me/{bot_username}?start=ref_{partner['promo_code']}"
        partner["referred_orders_count"] = referred_orders_cnt
        return {
            "activated": True,
            "partner": partner,
            "transactions": txs,
        }


def validate_promo_code(
    promo_code: str,
    *,
    buyer_user_id: str = "",
    buyer_email: str = "",
    buyer_phone: str = "",
) -> dict:
    """Проверяет промокод монтажника и возвращает скидку клиента и параметры партнёра."""
    init_db_and_migrate()
    clean = _clean_promo(promo_code)
    if not clean:
        return {"valid": False, "message": "Введите промокод монтажника"}

    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM referral_partners WHERE promo_code = ? AND is_active = 1",
            (clean,),
        ).fetchone()
        if not row:
            return {"valid": False, "message": f"Промокод «{clean}» не найден или неактивен"}
        partner = dict(row)

        # Защита от самореферала (монтажник не может применить свой же промокод на свой заказ)
        buyer_partner = _resolve_partner_by_identities(
            conn, user_id=buyer_user_id, email=buyer_email, phone=buyer_phone
        )
        if buyer_partner and buyer_partner["partner_id"] == partner["partner_id"]:
            return {"valid": False, "message": "Нельзя применить собственный реферальный промокод"}

        return {
            "valid": True,
            "promo_code": partner["promo_code"],
            "partner_id": partner["partner_id"],
            "partner_name": partner.get("partner_name") or "Монтажник-партнёр",
            "client_discount_pct": float(partner.get("client_discount_pct", 3.0) or 0.0),
            "cashback_pct": float(partner.get("cashback_pct", 5.0) or 0.0),
        }


def spend_wallet_bonus_for_order(
    *,
    order_id: str,
    user_id: str = "",
    email: str = "",
    phone: str = "",
    requested_rub: float = 0.0,
    order_total_rub: float = 0.0,
) -> float:
    """Резервирует/списывает бонусные рубли с кошелька монтажника в счёт оплаты заказа."""
    req_amt = max(0.0, float(requested_rub or 0.0))
    if req_amt <= 0 or order_total_rub <= 0:
        return 0.0
    init_db_and_migrate()
    with db_session() as conn:
        partner = _resolve_partner_by_identities(conn, user_id=user_id, email=email, phone=phone)
        if not partner or not partner.get("is_active"):
            return 0.0
        avail = float(partner.get("balance_rub") or 0.0)
        # Разрешаем оплатить бонусами до 50% стоимости заказа (но не больше доступного баланса)
        max_allowed = min(avail, round(float(order_total_rub) * 0.50, 2))
        spent = round(min(req_amt, max_allowed), 2)
        if spent <= 0:
            return 0.0

        new_bal = round(avail - spent, 2)
        new_spent_total = round(float(partner.get("total_spent_rub") or 0.0) + spent, 2)
        conn.execute(
            "UPDATE referral_partners SET balance_rub = ?, total_spent_rub = ? WHERE partner_id = ?",
            (new_bal, new_spent_total, partner["partner_id"]),
        )
        tx_id = f"tx_{str(uuid.uuid4())[:8]}"
        conn.execute(
            """INSERT INTO referral_transactions (tx_id, partner_id, order_id, tx_type, amount_rub, note, created_at)
               VALUES (?, ?, ?, 'spend', ?, ?, ?)""",
            (tx_id, partner["partner_id"], str(order_id), -spent, f"Списание бонусов на заказ #{order_id}", _now_str()),
        )
        return spent


def credit_cashback_on_order_paid(order_id: str, order: dict) -> float:
    """Начисляет кэшбэк монтажнику после фактической оплаты заказа ('paid') по его промокоду."""
    if not isinstance(order, dict):
        return 0.0
    raw = order.get("raw_data") or {}
    partner_id = str(order.get("referral_partner_id") or raw.get("referral_partner_id") or "").strip()
    cashback_pct = float(order.get("referral_cashback_pct") or raw.get("referral_cashback_pct") or 0.0)
    total_sum = float(order.get("total_sum") or 0.0)
    if not partner_id or cashback_pct <= 0 or total_sum <= 0:
        return 0.0

    init_db_and_migrate()
    oid = str(order_id).strip()
    reward = round(total_sum * (cashback_pct / 100.0), 2)
    if reward <= 0:
        return 0.0

    notify_partner = None
    with db_session() as conn:
        # Идемпотентность: не начисляем дважды за один заказ
        already = conn.execute(
            "SELECT tx_id FROM referral_transactions WHERE order_id = ? AND tx_type = 'earn'",
            (oid,),
        ).fetchone()
        if already:
            return 0.0

        row = conn.execute("SELECT * FROM referral_partners WHERE partner_id = ?", (partner_id,)).fetchone()
        if not row:
            return 0.0
        partner = dict(row)
        new_bal = round(float(partner.get("balance_rub") or 0.0) + reward, 2)
        new_earned = round(float(partner.get("total_earned_rub") or 0.0) + reward, 2)
        conn.execute(
            "UPDATE referral_partners SET balance_rub = ?, total_earned_rub = ? WHERE partner_id = ?",
            (new_bal, new_earned, partner_id),
        )
        tx_id = f"tx_{str(uuid.uuid4())[:8]}"
        conn.execute(
            """INSERT INTO referral_transactions (tx_id, partner_id, order_id, tx_type, amount_rub, note, created_at)
               VALUES (?, ?, ?, 'earn', ?, ?, ?)""",
            (tx_id, partner_id, oid, reward, f"Кэшбэк {cashback_pct:g}% за оплаченный заказ #{oid}", _now_str()),
        )
        partner["balance_rub"] = new_bal
        notify_partner = partner

    # Уведомляем партнёра в Telegram / Push
    if notify_partner:
        _notify_partner_cashback(notify_partner, oid, reward)
    return reward


def _notify_partner_cashback(partner: dict, order_id: str, reward: float):
    pid = str(partner.get("partner_id") or "")
    bal = float(partner.get("balance_rub") or 0.0)
    msg = (
        f"💰 <b>Начислен реферальный кэшбэк ПК «МИШКА»!</b>\n\n"
        f"• Заказ по вашему промокоду <code>{partner.get('promo_code')}</code> оплачен: <b>#{order_id}</b>\n"
        f"• Начислено: <b>+{reward:,.2f} ₽</b>\n"
        f"• Доступный баланс кошелька: <b>{bal:,.2f} ₽</b>\n\n"
        f"<i>Вы можете использовать бонусы при оформлении следующих заказов на складе «МИШКА».</i>"
    )
    try:
        bot_token = (os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("BOT_TOKEN") or "").strip()
        if bot_token and not bot_token.startswith("0:") and pid.isdigit():
            requests.post(
                f"https://api.telegram.org/bot{bot_token}/sendMessage",
                json={"chat_id": int(pid), "text": msg, "parse_mode": "HTML"},
                timeout=8,
            )
    except Exception:
        pass
    try:
        em = str(partner.get("partner_email") or "").strip().lower()
        if em:
            from ios_push import send_push_to_email
            send_push_to_email(em, f"Кэшбэк +{reward:,.0f} ₽ начислен", f"Заказ #{order_id} оплачен. Баланс: {bal:,.0f} ₽")
    except Exception:
        pass


def admin_list_partners() -> list:
    init_db_and_migrate()
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM referral_partners ORDER BY balance_rub DESC, created_at DESC").fetchall()
        return [dict(r) for r in rows]


def admin_upsert_partner(payload: dict) -> dict:
    init_db_and_migrate()
    pid = str(payload.get("partner_id") or "").strip()
    if not pid:
        raise ValueError("Укажите ID партнёра (Telegram ID, Email или телефон)")
    now = _now_str()
    with db_session() as conn:
        existing = conn.execute("SELECT * FROM referral_partners WHERE partner_id = ?", (pid,)).fetchone()
        promo = _clean_promo(payload.get("promo_code") or "")
        if not promo:
            promo = dict(existing)["promo_code"] if existing else _generate_unique_promo(conn, hint_name=str(payload.get("partner_name") or ""))

        conflict = conn.execute(
            "SELECT partner_id FROM referral_partners WHERE promo_code = ? AND partner_id != ?",
            (promo, pid),
        ).fetchone()
        if conflict:
            raise ValueError(f"Промокод «{promo}» уже занят другим партнёром")

        name = str(payload.get("partner_name") or (dict(existing)["partner_name"] if existing else f"Партнёр {pid}")).strip()
        phone = str(payload.get("partner_phone") or (dict(existing)["partner_phone"] if existing else "")).strip()
        email = str(payload.get("partner_email") or (dict(existing)["partner_email"] if existing else "")).strip().lower()
        disc_pct = float(payload.get("client_discount_pct") if payload.get("client_discount_pct") is not None else (dict(existing)["client_discount_pct"] if existing else 3.0))
        cb_pct = float(payload.get("cashback_pct") if payload.get("cashback_pct") is not None else (dict(existing)["cashback_pct"] if existing else 5.0))
        is_act = 1 if payload.get("is_active", True) else 0

        if existing:
            bal = float(dict(existing)["balance_rub"] or 0.0)
            earned = float(dict(existing)["total_earned_rub"] or 0.0)
            spent = float(dict(existing)["total_spent_rub"] or 0.0)
            created = dict(existing)["created_at"] or now
        else:
            bal = 0.0
            earned = 0.0
            spent = 0.0
            created = now

        delta_rub = float(payload.get("adjust_balance_rub") or 0.0)
        if delta_rub != 0.0:
            bal = max(0.0, round(bal + delta_rub, 2))
            if delta_rub > 0:
                earned = round(earned + delta_rub, 2)
            else:
                spent = round(spent + abs(delta_rub), 2)
            conn.execute(
                """INSERT INTO referral_transactions (tx_id, partner_id, order_id, tx_type, amount_rub, note, created_at)
                   VALUES (?, ?, '', 'manual_adjust', ?, ?, ?)""",
                (f"tx_{str(uuid.uuid4())[:8]}", pid, delta_rub, str(payload.get("note") or "Корректировка администратором"), now),
            )

        conn.execute(
            """INSERT OR REPLACE INTO referral_partners
               (partner_id, promo_code, partner_name, partner_phone, partner_email,
                client_discount_pct, cashback_pct, balance_rub, total_earned_rub, total_spent_rub, is_active, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (pid, promo, name, phone, email, disc_pct, cb_pct, bal, earned, spent, is_act, created),
        )
        row = conn.execute("SELECT * FROM referral_partners WHERE partner_id = ?", (pid,)).fetchone()
        return dict(row)
