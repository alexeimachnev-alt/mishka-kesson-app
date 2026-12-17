# -*- coding: utf-8 -*-
"""
Единая серверная система авторизации, сессий и ролевого доступа (RBAC) ПК «МИШКА».
Поддерживает также роли manager и auditor из мобильного API Timeweb.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time
import urllib.parse
from typing import Optional

from werkzeug.security import check_password_hash, generate_password_hash

from admin_config import OWNER_ADMIN_ID, get_user_modifier
from db_layer import (
    db_store_session,
    db_lookup_session,
    db_revoke_session,
    db_revoke_user_sessions,
    db_store_otp,
    db_verify_otp,
)

OTP_TTL_SECONDS = int(os.getenv("EMAIL_OTP_TTL", "600"))
SESSION_TTL_SECONDS = int(os.getenv("AUTH_SESSION_TTL", str(30 * 86400)))
TELEGRAM_INITDATA_MAX_AGE = int(os.getenv("TELEGRAM_INITDATA_MAX_AGE", str(7 * 86400)))

ROLE_MANAGER = "manager"
ROLE_AUDITOR = "auditor"
ROLE_ADMIN = "admin"
ROLE_WAREHOUSE = "warehouse"
ROLE_FOREMAN = "foreman"
ROLE_PARTNER = "partner"

VALID_ROLES = frozenset({ROLE_ADMIN, ROLE_WAREHOUSE, ROLE_FOREMAN, ROLE_PARTNER, ROLE_MANAGER, ROLE_AUDITOR})
STAFF_ACCOUNT_ROLES = VALID_ROLES - {ROLE_PARTNER}
STAFF_PRIVILEGED_ROLES = frozenset({ROLE_ADMIN, ROLE_WAREHOUSE})
STAFF_MANAGE_ROLES = frozenset({ROLE_ADMIN})
STAFF_MODIFY_ORDER_ROLES = frozenset({ROLE_ADMIN, ROLE_WAREHOUSE, ROLE_MANAGER})


def normalize_role(raw_role: str) -> str:
    r = str(raw_role or "").strip().lower()
    if r in ("admin", "owner"):
        return ROLE_ADMIN
    if r in (ROLE_MANAGER, ROLE_AUDITOR):
        return r
    if r == "warehouse":
        return ROLE_WAREHOUSE
    if r == "foreman":
        return ROLE_FOREMAN
    return ROLE_PARTNER


def is_admin(role: str) -> bool:
    return normalize_role(role) == ROLE_ADMIN


def is_warehouse(role: str) -> bool:
    return normalize_role(role) == ROLE_WAREHOUSE


def is_foreman(role: str) -> bool:
    return normalize_role(role) == ROLE_FOREMAN


def is_partner(role: str) -> bool:
    return normalize_role(role) == ROLE_PARTNER


def is_privileged_role(role: str) -> bool:
    return normalize_role(role) in STAFF_PRIVILEGED_ROLES


def can_manage_orders(role: str) -> bool:
    return normalize_role(role) in (STAFF_MODIFY_ORDER_ROLES | {ROLE_AUDITOR})


def can_modify_orders(role: str) -> bool:
    return normalize_role(role) in STAFF_MODIFY_ORDER_ROLES


def can_manage_finances(role: str) -> bool:
    return normalize_role(role) == ROLE_ADMIN


def can_view_item_prices(role: str) -> bool:
    return normalize_role(role) in {ROLE_ADMIN, ROLE_PARTNER, ROLE_MANAGER, ROLE_AUDITOR}


def can_view_order_totals(role: str) -> bool:
    return normalize_role(role) in {ROLE_ADMIN, ROLE_PARTNER, ROLE_FOREMAN, ROLE_MANAGER, ROLE_AUDITOR}


def can_view_internal_margins(role: str) -> bool:
    return normalize_role(role) == ROLE_ADMIN


def can_edit_catalog(role: str, user_id: str = "") -> bool:
    return normalize_role(role) == ROLE_ADMIN


def can_manage_staff(role: str) -> bool:
    return normalize_role(role) == ROLE_ADMIN


def can_approve_partners(role: str) -> bool:
    return normalize_role(role) == ROLE_ADMIN


def normalize_phone_digits(p: str) -> str:
    digits = "".join(ch for ch in str(p or "") if ch.isdigit())
    if len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    elif len(digits) == 10:
        digits = "7" + digits
    return digits


def hash_token(token: str) -> str:
    return hashlib.sha256(str(token or "").encode("utf-8")).hexdigest()


def hash_otp_code(otp_key: str, purpose: str, code: str) -> str:
    salt = os.getenv("AUTH_OTP_SECRET") or os.getenv("TELEGRAM_BOT_TOKEN") or "mishka_otp_v2"
    msg = f"{otp_key.strip().lower()}|{purpose}|{str(code).strip()}".encode("utf-8")
    return hmac.new(salt.encode("utf-8"), msg, hashlib.sha256).hexdigest()


def issue_session_token(user_id: str, *, email: str = "", role: str = ROLE_PARTNER) -> str:
    raw = f"mk2_{secrets.token_urlsafe(32)}"
    if email:
        db_store_session(
            hash_token(raw),
            user_email=email,
            user_id=str(user_id or email),
            role=normalize_role(role),
            ttl_seconds=SESSION_TTL_SECONDS,
        )
    return raw


def revoke_session_token(token: str) -> None:
    if token:
        db_revoke_session(hash_token(token))


def revoke_all_user_sessions(email: str) -> None:
    if email:
        db_revoke_user_sessions(email)


def store_otp(otp_store: dict, email: str, code: str, *, purpose: str = "register", cooldown_seconds: int = 45) -> tuple[bool, int]:
    key = str(email or "").strip().lower()
    ch = hash_otp_code(key, purpose, code)
    return db_store_otp(key, purpose, ch, ttl_seconds=OTP_TTL_SECONDS, max_attempts=5, cooldown_seconds=cooldown_seconds)


def verify_otp(otp_store: dict, email: str, code: str, *, purpose: str = "register") -> bool:
    ok, _ = verify_otp_detailed(email, code, purpose=purpose)
    return ok


def verify_otp_detailed(email: str, code: str, *, purpose: str = "register") -> tuple[bool, str]:
    key = str(email or "").strip().lower()
    ch = hash_otp_code(key, purpose, code)
    return db_verify_otp(key, purpose, ch)


def verify_telegram_init_data(init_data: str, bot_token: str = "") -> Optional[dict]:
    raw = str(init_data or "").strip()
    if not raw:
        return None
    token = (bot_token or os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("BOT_TOKEN") or "").strip().strip("'\"")
    if not token or token == "0:ios-api-only":
        return None
    try:
        parsed = urllib.parse.parse_qs(raw, keep_blank_values=True, strict_parsing=False)
        received_hash = (parsed.get("hash") or [""])[0].strip()
        if not received_hash:
            return None
        auth_date_s = (parsed.get("auth_date") or ["0"])[0].strip()
        if auth_date_s.isdigit() and TELEGRAM_INITDATA_MAX_AGE > 0:
            age = time.time() - int(auth_date_s)
            if age > TELEGRAM_INITDATA_MAX_AGE or age < -300:
                return None
        pairs = [f"{k}={parsed[k][0]}" for k in sorted(parsed.keys()) if k != "hash"]
        data_check_string = "\n".join(pairs)
        secret_key = hmac.new(b"WebAppData", token.encode("utf-8"), hashlib.sha256).digest()
        expected_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected_hash, received_hash):
            return None
        user_raw = (parsed.get("user") or [""])[0]
        if not user_raw:
            return None
        user_obj = json.loads(user_raw)
        if not isinstance(user_obj, dict) or not user_obj.get("id"):
            return None
        return user_obj
    except Exception:
        return None


def get_partner_approval_status(record: dict) -> str:
    if normalize_role(record.get("role", ROLE_PARTNER)) != ROLE_PARTNER:
        return "approved"
    st = str(record.get("approval_status") or "").strip().lower()
    return st if st in ("pending", "approved", "rejected") else "approved"


def user_payload_from_record(record: dict) -> dict:
    uid = str(record.get("id") or record.get("user_id") or "")
    email = str(record.get("email") or "").strip().lower()
    role = normalize_role(record.get("role", ROLE_PARTNER))
    discount = get_user_modifier(uid, email=email, phone=str(record.get("phone") or ""))
    token = record.get("token") or issue_session_token(uid, email=email, role=role)
    approval = get_partner_approval_status(record)
    can_create_client_order = (role in (ROLE_ADMIN, ROLE_MANAGER)) or (role == ROLE_PARTNER and approval == "approved")
    return {
        "id": uid,
        "email": email,
        "phone": record.get("phone", ""),
        "name": record.get("name", "Партнёр"),
        "company": record.get("company", ""),
        "role": role,
        "approvalStatus": approval,
        "isApproved": approval == "approved",
        "token": token,
        "personalDiscount": discount,
        "canCreateClientOrder": can_create_client_order,
        "canManageOrders": can_modify_orders(role),
        "canManageFinances": role == ROLE_ADMIN,
        "canViewMountingCards": role in (ROLE_ADMIN, ROLE_FOREMAN),
        "canManageAdmin": role == ROLE_ADMIN,
    }


def client_owns_order(order: dict, *, email: str = "", phone: str = "", user_id: str = "") -> bool:
    raw = order.get("raw_data") or {}
    em = str(email or "").strip().lower()
    uid = str(user_id or "").strip()
    req_phone = normalize_phone_digits(phone)
    ord_email = str(order.get("client_email") or raw.get("email") or "").strip().lower()
    ord_uid = str(order.get("client_id", "")).strip()
    ord_phone = normalize_phone_digits(order.get("phone", ""))
    uid_digits = normalize_phone_digits(uid)

    if em and ord_email and em == ord_email:
        return True
    if uid and ord_uid and ord_uid not in ("0", "", "Не определен") and uid == ord_uid:
        return True
    if uid_digits and ord_phone and uid_digits == ord_phone:
        return True
    if req_phone and ord_phone and req_phone == ord_phone:
        return True
    return False


def foreman_assigned_to_order(order: dict, actor: dict) -> bool:
    if not order or not actor:
        return False
    aid = str(actor.get("id") or "").strip()
    aemail = str(actor.get("email") or "").strip().lower()
    assigned_id = str(order.get("assigned_foreman_id") or "").strip()
    assigned_email = str(order.get("assigned_foreman_email") or "").strip().lower()
    if aid and assigned_id and aid == assigned_id:
        return True
    if aemail and assigned_email and aemail == assigned_email:
        return True
    return False


def find_staff_login(identifier: str, users_db: dict, builtin: dict):
    key = str(identifier or "").strip().lower()
    if not key:
        return None, None
    merged = {**builtin, **users_db}
    if key in merged and normalize_role(merged[key].get("role")) in STAFF_ACCOUNT_ROLES:
        return key, merged[key]
    for email, rec in merged.items():
        if normalize_role(rec.get("role")) not in STAFF_ACCOUNT_ROLES:
            continue
        if str(rec.get("login", "")).strip().lower() == key:
            return email, rec
    return None, None


def map_order_status_for_ios(internal: str) -> str:
    s = str(internal or "active").lower()
    return {
        "active": "in_assembly",
        "in_assembly": "in_assembly",
        "completed": "assembled",
        "assembled": "assembled",
        "paid": "paid_issued",
        "cancelled": "cancelled",
    }.get(s, s)


def hash_password(plain: str) -> str:
    return generate_password_hash(str(plain or ""), method="pbkdf2:sha256")


def verify_password(stored: str, provided: str) -> bool:
    if not stored or not provided:
        return False
    stored_s = str(stored)
    if stored_s.startswith("pbkdf2:") or stored_s.startswith("scrypt:"):
        return check_password_hash(stored_s, provided)
    return hmac.compare_digest(stored_s, str(provided))


def staff_record_public(record: dict) -> dict:
    return {
        "id": str(record.get("id") or ""),
        "email": str(record.get("email") or ""),
        "name": str(record.get("name") or ""),
        "phone": str(record.get("phone") or ""),
        "company": str(record.get("company") or ""),
        "role": normalize_role(record.get("role", ROLE_WAREHOUSE)),
        "approvalStatus": get_partner_approval_status(record),
        "isActive": not bool(record.get("blocked", False)),
    }


def resolve_user_by_token(token: str, users_db: dict, builtin: dict) -> Optional[dict]:
    token = str(token or "").strip()
    if not token or len(token) < 12:
        return None
    merged = {**builtin, **users_db}
    sess = db_lookup_session(hash_token(token))
    if sess:
        em = str(sess.get("user_email") or "").strip().lower()
        if em.startswith("handoff:"):
            return None
        rec = merged.get(em)
        if rec and not rec.get("blocked"):
            out = dict(rec)
            out["role"] = normalize_role(out.get("role"))
            return out
        uid = str(sess.get("user_id") or "").strip()
        if uid:
            try:
                from staff_env_roles import resolve_env_role_for_tg_id
                env_actor = resolve_env_role_for_tg_id(uid)
                if env_actor:
                    return env_actor
            except Exception:
                pass
            for rec_item in merged.values():
                if str(rec_item.get("id") or "").strip() == uid and not rec_item.get("blocked"):
                    out = dict(rec_item)
                    out["role"] = normalize_role(out.get("role"))
                    return out
            if em.startswith("tg_session:"):
                return {
                    "id": uid,
                    "email": "",
                    "name": "Партнёр",
                    "role": normalize_role(sess.get("role", ROLE_PARTNER)),
                    "approval_status": "approved",
                }
        return None
    for rec in merged.values():
        stored_tok = str(rec.get("token") or "")
        if stored_tok and hmac.compare_digest(stored_tok, token):
            if rec.get("blocked"):
                return None
            out = dict(rec)
            out["role"] = normalize_role(out.get("role"))
            return out
    return None


def extract_bearer_token(request) -> str:
    auth = request.headers.get("Authorization", "") or ""
    return auth[7:].strip() if auth.lower().startswith("bearer ") else ""


def user_from_bearer(request, users_db: dict, builtin: dict) -> Optional[dict]:
    tok = extract_bearer_token(request)
    return resolve_user_by_token(tok, users_db, builtin) if tok else None


def map_payment_type_ios(payment_type: str) -> str:
    p = str(payment_type or "").lower()
    if "cash" in p or "налич" in p:
        return "cash"
    if "invoice" in p or "безнал" in p or "счёт" in p or "счет" in p:
        return "invoice"
    if "перевод" in p or "bank" in p:
        return "bank_transfer"
    return payment_type or ""
