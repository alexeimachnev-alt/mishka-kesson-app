# -*- coding: utf-8 -*-
"""Общее состояние, опциональная инициализация Telegram и серверные хелперы RBAC."""
import os
import secrets
from flask import request, jsonify

from admin_config import OWNER_ADMIN_ID, is_owner_admin
from storage_utils import resolve_data_file, read_json_safe, atomic_write_json
from db_layer import db_load_all_users, db_save_all_users
from telegram_gateway import get_bot_token
from ios_auth_helpers import (
    ROLE_ADMIN,
    ROLE_WAREHOUSE,
    ROLE_FOREMAN,
    ROLE_PARTNER,
    normalize_role,
    hash_password,
    can_edit_catalog,
    user_from_bearer,
    verify_telegram_init_data,
    normalize_phone_digits,
)


def _env_flag(name: str) -> bool:
    return os.getenv(name, "0").strip().lower() in ("1", "true", "yes", "on")


IOS_API_ONLY = _env_flag("IOS_API_ONLY") or _env_flag("TELEGRAM_DISABLED")
BOT_TOKEN = get_bot_token()
TELEGRAM_ACTIVE = bool(BOT_TOKEN) and not IOS_API_ONLY


class _NullTelegramBot:
    def send_message(self, *args, **kwargs): return None
    def send_document(self, *args, **kwargs): return None
    def remove_webhook(self, *args, **kwargs): return None
    def set_webhook(self, *args, **kwargs): return None
    def get_webhook_info(self, *args, **kwargs):
        return type("WebhookInfo", (), {"url": "", "pending_update_count": 0, "last_error_message": None})()
    def process_new_updates(self, *args, **kwargs): return None


if TELEGRAM_ACTIVE:
    import telebot
    bot = telebot.TeleBot(BOT_TOKEN)
else:
    bot = _NullTelegramBot()

USERS_DB_FILE = resolve_data_file("ios_users.json", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IOS_USERS_DB = {}
EMAIL_OTP_CODES = {}
PASSWORD_RESET_OTP_CODES = {}
MINIAPP_LINK_OTP_CODES = {}


def builtin_staff_accounts_live() -> dict:
    owner_pw = (os.getenv("OWNER_PASSWORD") or os.getenv("ALEXEI_ICLOUD_PASSWORD") or "").strip()
    alexei_pw = (os.getenv("ALEXEI_ICLOUD_PASSWORD") or owner_pw).strip()
    sklad1_pw = (os.getenv("SKLAD1_PASSWORD") or "").strip()
    sklad2_pw = (os.getenv("SKLAD2_PASSWORD") or "").strip()
    return {
        "alexeimachnev@icloud.com": {
            "id": "551209811", "email": "alexeimachnev@icloud.com", "phone": "+79060400043",
            "name": "Алексей (Владелец)", "company": "ООО ПК МИШКА", "role": ROLE_ADMIN, "password": alexei_pw,
        },
        "owner@mishka.ru": {
            "id": "551209811", "email": "owner@mishka.ru", "phone": "+79060400043",
            "name": "Алексей (Владелец)", "company": "ООО ПК МИШКА", "role": ROLE_ADMIN, "password": owner_pw,
        },
        "admin@mishka.ru": {
            "id": "551209811", "email": "admin@mishka.ru", "phone": "+79060400043",
            "name": "Администратор ПК МИШКА", "company": "ООО ПК МИШКА", "role": ROLE_ADMIN, "password": owner_pw,
        },
        "sklad1@mishka.ru": {
            "id": "840231919", "email": "sklad1@mishka.ru", "login": "sklad1", "phone": "+79000000002",
            "name": "Кладовщик 1", "company": "Склад ПК МИШКА", "role": ROLE_WAREHOUSE, "password": sklad1_pw,
        },
        "sklad2@mishka.ru": {
            "id": "840231920", "email": "sklad2@mishka.ru", "login": "sklad2", "phone": "+79000000003",
            "name": "Кладовщик 2", "company": "Склад ПК МИШКА", "role": ROLE_WAREHOUSE, "password": sklad2_pw,
        },
    }


BUILTIN_STAFF_ACCOUNTS = builtin_staff_accounts_live()
DEPRECATED_STAFF_EMAILS = frozenset({"artur@mishka.ru", "nodir@mishka.ru"})


def load_ios_users():
    global IOS_USERS_DB
    loaded = False
    try:
        db_users = db_load_all_users()
        if isinstance(db_users, dict) and db_users:
            IOS_USERS_DB.clear()
            IOS_USERS_DB.update(db_users)
            loaded = True
    except Exception as e:
        print(f"[DB USERS LOAD ERR] {e}")

    if not loaded:
        disk_users = read_json_safe(USERS_DB_FILE, {})
        if isinstance(disk_users, dict):
            IOS_USERS_DB.clear()
            IOS_USERS_DB.update(disk_users)

    for rec in IOS_USERS_DB.values():
        if isinstance(rec, dict) and "role" in rec:
            rec["role"] = normalize_role(rec.get("role"))

    for k, v in builtin_staff_accounts_live().items():
        if k not in IOS_USERS_DB:
            IOS_USERS_DB[k] = dict(v)


def save_ios_users():
    try:
        db_save_all_users(IOS_USERS_DB)
    except Exception as e:
        print(f"[DB USERS SAVE ERR] {e}")
    atomic_write_json(USERS_DB_FILE, IOS_USERS_DB)


def sync_builtin_staff_to_ios_db():
    load_ios_users()
    for dep_email in DEPRECATED_STAFF_EMAILS:
        if dep_email in IOS_USERS_DB:
            # Existing Android staff keep their previous role and blocked flag.
            if _env_flag("MISHKA_IMPORT_ANDROID") and IOS_USERS_DB[dep_email].get("role") in ("manager", "auditor"):
                continue
            IOS_USERS_DB[dep_email]["blocked"] = True
            IOS_USERS_DB[dep_email]["role"] = ROLE_PARTNER

    for email, acc in builtin_staff_accounts_live().items():
        env_plain = str(acc.get("password", "")).strip()
        prev = IOS_USERS_DB.get(email, {})
        merged = dict(acc)
        if env_plain:
            merged["password"] = env_plain if env_plain.startswith(("pbkdf2:", "scrypt:")) else hash_password(env_plain)
        elif prev.get("password"):
            merged["password"] = prev["password"]
        else:
            merged["password"] = hash_password(secrets.token_urlsafe(12))
            print(f"[SECURITY WARN] Для {email} не задан пароль в env (OWNER_PASSWORD / ALEXEI_ICLOUD_PASSWORD / SKLAD1_PASSWORD / SKLAD2_PASSWORD).")
        if prev.get("token"):
            merged["token"] = prev["token"]
        if prev.get("blocked") is not None and email not in ("alexeimachnev@icloud.com", "owner@mishka.ru", "admin@mishka.ru"):
            merged["blocked"] = bool(prev.get("blocked"))
        IOS_USERS_DB[email] = merged
    save_ios_users()


def _email_html_shell(title: str, code: str, footer: str) -> str:
    return f"""
    <div style="font-family: Arial, sans-serif; padding: 20px; background: #17212b; color: #ffffff; border-radius: 12px;">
        <h2 style="color: #2ea6ff; margin-top: 0;">📦 ПК «МИШКА»</h2>
        <p>{title}</p>
        <div style="font-size: 28px; font-weight: bold; letter-spacing: 4px; color: #4ade80; padding: 12px 20px; background: #232e3c; display: inline-block; border-radius: 8px;">
            {code}
        </div>
        <p style="color: #94a3b8; font-size: 12px; margin-top: 16px;">{footer}</p>
    </div>
    """


def resolve_authenticated_actor(req_data: dict = None) -> dict | None:
    load_ios_users()
    live_builtin = builtin_staff_accounts_live()
    actor = user_from_bearer(request, IOS_USERS_DB, live_builtin)
    if actor:
        return actor

    req_data = req_data or {}
    init_data = str(
        req_data.get("init_data")
        or request.args.get("init_data")
        or request.headers.get("X-Telegram-Init-Data")
        or ""
    ).strip()
    if init_data:
        tg_user = verify_telegram_init_data(init_data)
        if tg_user:
            tg_uid = str(tg_user.get("id") or "").strip()
            tg_first = str(tg_user.get("first_name") or "").strip()
            tg_last = str(tg_user.get("last_name") or "").strip()
            tg_full = f"{tg_first} {tg_last}".strip()

            # 1. Приоритет №1: Telegram ID из переменных окружения Render (ADMIN_CHAT_ID / WAREHOUSE_TG_IDS / FOREMAN_TG_IDS)
            from staff_env_roles import resolve_env_role_for_tg_id
            env_actor = resolve_env_role_for_tg_id(tg_uid)
            if env_actor:
                if tg_full and env_actor["role"] != ROLE_ADMIN and env_actor["name"].startswith(("Склад ", "Бригадир ")):
                    env_actor["name"] = f"{env_actor['name']} ({tg_full})"
                return env_actor

            # 2. Приоритет №2: встроенные сотрудники и БД пользователей
            for rec in list(live_builtin.values()) + list(IOS_USERS_DB.values()):
                if str(rec.get("id") or "").strip() == tg_uid and not rec.get("blocked"):
                    out = dict(rec)
                    out["role"] = normalize_role(out.get("role"))
                    return out

            # 3. Обычный пользователь Telegram -> B2B-партнёр
            return {
                "id": tg_uid,
                "email": "",
                "name": tg_full or "Партнёр",
                "role": ROLE_PARTNER,
                "approval_status": "approved",
            }
    return None


def check_admin_access(req_data: dict = None) -> tuple[bool, str]:
    req_data = req_data or {}
    actor = resolve_authenticated_actor(req_data)
    if actor and can_edit_catalog(actor.get("role"), actor.get("id")):
        return True, str(actor.get("email") or actor.get("id") or "admin")
    init_data = str(
        req_data.get("init_data")
        or request.args.get("init_data")
        or request.headers.get("X-Telegram-Init-Data")
        or ""
    ).strip()
    uid = req_data.get("user_id") or request.args.get("user_id") or ""
    if is_owner_admin(uid, init_data):
        return True, str(uid or OWNER_ADMIN_ID)
    return False, ""


def require_roles(*allowed_roles: str, req_data: dict = None):
    actor = resolve_authenticated_actor(req_data)
    if not actor:
        return None, (jsonify({"status": "error", "message": "Требуется авторизация"}), 401)
    if actor.get("blocked"):
        return None, (jsonify({"status": "error", "message": "Аккаунт заблокирован администратором"}), 403)
    role = normalize_role(actor.get("role"))
    actor["role"] = role
    allowed = {normalize_role(r) for r in allowed_roles}
    if role not in allowed:
        return None, (jsonify({"status": "error", "message": "Недостаточно прав для этой операции"}), 403)
    return actor, None


def require_admin_user():
    return require_roles(ROLE_ADMIN)
