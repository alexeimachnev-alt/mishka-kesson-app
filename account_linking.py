# -*- coding: utf-8 -*-
"""
Сквозная привязка аккаунтов между Telegram Mini App и мобильными приложениями iOS / Android.
"""
import datetime
import os
import secrets
import time
import uuid
from db_layer import init_db_and_migrate, db_session

LINK_TOKENS = {}
LINK_TOKEN_TTL = 900


def _norm_phone(p: str) -> str:
    digits = "".join(ch for ch in str(p or "") if ch.isdigit())
    if len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    elif len(digits) == 10:
        digits = "7" + digits
    return digits


def _cleanup_tokens():
    now = time.time()
    for k in list(LINK_TOKENS.keys()):
        if now > LINK_TOKENS[k].get("expires_at", 0):
            LINK_TOKENS.pop(k, None)


def create_telegram_link_token(*, ios_user_id: str = "", email: str = "", phone: str = "") -> dict:
    _cleanup_tokens()
    code = "LNK" + secrets.token_hex(4).upper()
    LINK_TOKENS[code] = {
        "ios_user_id": str(ios_user_id or "").strip(),
        "email": str(email or "").strip().lower(),
        "phone": _norm_phone(phone),
        "expires_at": time.time() + LINK_TOKEN_TTL,
    }
    bot_username = (os.getenv("TELEGRAM_BOT_USERNAME") or "mishka_kesson_bot").strip().lstrip("@")
    return {
        "code": code,
        "deep_link": f"https://t.me/{bot_username}?start=link_{code}",
        "expires_in": LINK_TOKEN_TTL,
    }


def upsert_account_link(*, telegram_id: str = "", email: str = "", phone: str = "", ios_user_id: str = "") -> dict:
    init_db_and_migrate()
    tg = str(telegram_id or "").strip()
    if tg == "0":
        tg = ""
    em = str(email or "").strip().lower()
    ph = _norm_phone(phone)
    uid = str(ios_user_id or "").strip()
    if uid == "0":
        uid = ""

    if not any([tg, em, ph, uid]):
        return {}

    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with db_session() as conn:
        clauses = []
        params = []
        if tg:
            clauses.append("telegram_id = ?")
            params.append(tg)
        if em:
            clauses.append("email = ?")
            params.append(em)
        if ph:
            clauses.append("phone = ?")
            params.append(ph)
        if uid:
            clauses.append("ios_user_id = ?")
            params.append(uid)

        rows = conn.execute(
            f"SELECT * FROM account_links WHERE {' OR '.join(clauses)}",
            params,
        ).fetchall()

        merged_tg = tg
        merged_em = em
        merged_ph = ph
        merged_uid = uid
        for r in rows:
            merged_tg = merged_tg or str(r["telegram_id"] or "")
            merged_em = merged_em or str(r["email"] or "")
            merged_ph = merged_ph or str(r["phone"] or "")
            merged_uid = merged_uid or str(r["ios_user_id"] or "")
            conn.execute("DELETE FROM account_links WHERE link_id = ?", (r["link_id"],))

        link_id = f"lnk_{str(uuid.uuid4())[:8]}"
        conn.execute(
            """INSERT INTO account_links (link_id, telegram_id, email, phone, ios_user_id, linked_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (link_id, merged_tg, merged_em, merged_ph, merged_uid, now_str),
        )
        return {
            "link_id": link_id,
            "telegram_id": merged_tg,
            "email": merged_em,
            "phone": merged_ph,
            "ios_user_id": merged_uid,
            "linked_at": now_str,
        }


def consume_telegram_link_token(raw_code: str, telegram_id: str) -> dict | None:
    _cleanup_tokens()
    code = str(raw_code or "").strip().upper()
    if code.startswith("LINK_"):
        code = code[5:]
    entry = LINK_TOKENS.pop(code, None)
    if not entry:
        return None
    return upsert_account_link(
        telegram_id=str(telegram_id),
        email=entry.get("email", ""),
        phone=entry.get("phone", ""),
        ios_user_id=entry.get("ios_user_id", ""),
    )


def expand_linked_identities(*, user_id: str = "", email: str = "", phone: str = "") -> dict:
    init_db_and_migrate()
    uid = str(user_id or "").strip()
    if uid == "0":
        uid = ""
    em = str(email or "").strip().lower()
    ph = _norm_phone(phone)

    tg_ids = {uid} if uid else set()
    user_ids = {uid} if uid else set()
    emails = {em} if em else set()
    phones = {ph} if ph else set()

    clauses = []
    params = []
    if uid:
        clauses.append("telegram_id = ? OR ios_user_id = ?")
        params.extend([uid, uid])
    if em:
        clauses.append("email = ?")
        params.append(em)
    if ph:
        clauses.append("phone = ?")
        params.append(ph)

    if clauses:
        with db_session() as conn:
            rows = conn.execute(
                f"SELECT * FROM account_links WHERE {' OR '.join(clauses)}",
                params,
            ).fetchall()
            for r in rows:
                if r["telegram_id"]:
                    tg_ids.add(str(r["telegram_id"]))
                    user_ids.add(str(r["telegram_id"]))
                if r["ios_user_id"]:
                    user_ids.add(str(r["ios_user_id"]))
                if r["email"]:
                    emails.add(str(r["email"]).lower())
                if r["phone"]:
                    phones.add(str(r["phone"]))

    return {
        "telegram_ids": sorted(tg_ids),
        "user_ids": sorted(user_ids),
        "emails": sorted(emails),
        "phones": sorted(phones),
    }
