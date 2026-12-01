# -*- coding: utf-8 -*-
"""Общее состояние, инициализация Telegram-бота и общие хелперы авторизации для Blueprints."""
import os
import telebot
from flask import request, jsonify

from admin_config import OWNER_ADMIN_ID, is_owner_admin
from storage_utils import resolve_data_file, read_json_safe, atomic_write_json
from db_layer import db_load_all_users, db_save_all_users
from ios_auth_helpers import (
    hash_password,
    can_edit_catalog,
    can_manage_staff,
    user_from_bearer,
)


def _env_flag(name: str) -> bool:
    return os.getenv(name, "0").strip().lower() in ("1", "true", "yes", "on")


IOS_API_ONLY = _env_flag("IOS_API_ONLY")
BOT_TOKEN = (os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("BOT_TOKEN") or "").strip().strip("'\"")
TELEGRAM_ACTIVE = bool(BOT_TOKEN)
if not BOT_TOKEN:
    if IOS_API_ONLY:
        BOT_TOKEN = "0:ios-api-only"
        TELEGRAM_ACTIVE = False
    else:
        raise ValueError(
            "TELEGRAM_BOT_TOKEN не задан. Для только iOS укажите IOS_API_ONLY=1 "
            "или добавьте TELEGRAM_BOT_TOKEN."
        )

bot = telebot.TeleBot(BOT_TOKEN)

USERS_DB_FILE = resolve_data_file("ios_users.json", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IOS_USERS_DB = {}
EMAIL_OTP_CODES = {}
PASSWORD_RESET_OTP_CODES = {}
MINIAPP_LINK_OTP_CODES = {}


def normalize_phone_digits(p: str) -> str:
    digits = "".join(ch for ch in str(p or "") if ch.isdigit())
    if len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    elif len(digits) == 10:
        digits = "7" + digits
    return digits


def builtin_staff_accounts_live():
    owner_pw = os.getenv("OWNER_PASSWORD", "551209")
    alexei_pw = os.getenv("ALEXEI_ICLOUD_PASSWORD") or owner_pw or "19652200"
    return {
        "alexeimachnev@icloud.com": {
            "id": "551209811",
            "email": "alexeimachnev@icloud.com",
            "phone": "+79060400043",
            "name": "Алексей (Владелец)",
            "company": "ООО ПК МИШКА",
            "role": "owner",
            "password": alexei_pw,
        },
        "owner@mishka.ru": {
            "id": "551209811",
            "email": "owner@mishka.ru",
            "phone": "+79060400043",
            "name": "Алексей (Владелец)",
            "company": "ООО ПК МИШКА",
            "role": "owner",
            "password": owner_pw,
        },
        "artur@mishka.ru": {
            "id": "447208738",
            "email": "artur@mishka.ru",
            "login": "19652200",
            "phone": "+79000000001",
            "name": "Артур (Склад МИШКА)",
            "company": "Склад ПК МИШКА",
            "role": "manager",
            "password": os.getenv("ARTUR_PASSWORD", "19652200"),
        },
        "sklad1@mishka.ru": {
            "id": "840231919",
            "email": "sklad1@mishka.ru",
            "login": "sklad1",
            "phone": "+79000000002",
            "name": "Кладовщик 1",
            "company": "Склад ПК МИШКА",
            "role": "warehouse",
            "password": os.getenv("SKLAD1_PASSWORD", "939393"),
        },
        "sklad2@mishka.ru": {
            "id": "840231920",
            "email": "sklad2@mishka.ru",
            "login": "sklad2",
            "phone": "+79000000003",
            "name": "Кладовщик 2",
            "company": "Склад ПК МИШКА",
            "role": "warehouse",
            "password": os.getenv("SKLAD2_PASSWORD", "737373"),
        },
        "nodir@mishka.ru": {
            "id": "nodir_auditor",
            "email": "nodir@mishka.ru",
            "login": "nodir",
            "phone": "+79000000004",
            "name": "Nodir (старший менеджер)",
            "company": "ООО ПК МИШКА",
            "role": "auditor",
            "password": os.getenv("NODIR_PASSWORD", "Nodir1234"),
        },
        "admin@mishka.ru": {
            "id": "551209811",
            "email": "admin@mishka.ru",
            "phone": "+79060400043",
            "name": "Администратор ПК МИШКА",
            "company": "ООО ПК МИШКА",
            "role": "admin",
            "password": owner_pw,
        },
    }


BUILTIN_STAFF_ACCOUNTS = builtin_staff_accounts_live()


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

    for k, v in BUILTIN_STAFF_ACCOUNTS.items():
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
    for email, acc in builtin_staff_accounts_live().items():
        plain = str(acc.get("password", ""))
        merged = dict(acc)
        if plain and not plain.startswith(("pbkdf2:", "scrypt:")):
            merged["password"] = hash_password(plain)
        prev = IOS_USERS_DB.get(email, {})
        if prev.get("token"):
            merged["token"] = prev["token"]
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


def check_admin_access(req_data: dict = None) -> tuple[bool, str]:
    req_data = req_data or {}
    actor = user_from_bearer(request, IOS_USERS_DB, builtin_staff_accounts_live())
    if actor and can_edit_catalog(actor.get("role"), actor.get("id")):
        return True, str(actor.get("email") or actor.get("id") or "admin")
    uid = req_data.get("user_id") or request.args.get("user_id") or ""
    init_data = req_data.get("init_data") or request.args.get("init_data") or ""
    role = str(req_data.get("role") or request.args.get("role") or "").strip().lower()
    if is_owner_admin(uid, init_data) or can_edit_catalog(role, uid):
        return True, str(uid or OWNER_ADMIN_ID)
    return False, ""


def require_admin_user():
    actor = user_from_bearer(request, IOS_USERS_DB, BUILTIN_STAFF_ACCOUNTS)
    if not actor or not can_manage_staff(actor.get("role")):
        return None, (jsonify({"status": "error", "message": "Доступ только для администратора"}), 403)
    return actor, None
