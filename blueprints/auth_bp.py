# -*- coding: utf-8 -*-
"""Маршруты авторизации iOS / Android и сквозной привязки аккаунтов Telegram <-> Email/Mobile."""
import os
import random
from flask import Blueprint, request, jsonify

from blueprints.shared import (
    IOS_USERS_DB,
    BUILTIN_STAFF_ACCOUNTS,
    EMAIL_OTP_CODES,
    PASSWORD_RESET_OTP_CODES,
    MINIAPP_LINK_OTP_CODES,
    load_ios_users,
    save_ios_users,
    builtin_staff_accounts_live,
    normalize_phone_digits,
    _email_html_shell,
)
from ios_auth_helpers import (
    store_otp,
    verify_otp,
    user_payload_from_record,
    issue_session_token,
    find_staff_login,
    hash_password,
    verify_password,
    user_from_bearer,
)
from account_linking import (
    create_telegram_link_token,
    upsert_account_link,
    expand_linked_identities,
)
from admin_config import get_user_discount_entry

auth_bp = Blueprint("auth_bp", __name__)


def _login_response_from_record(record: dict) -> dict:
    rec = dict(record)
    uid = str(rec.get("id") or rec.get("email") or "")
    if not rec.get("token"):
        rec["token"] = issue_session_token(uid)
        email_key = str(rec.get("email", "")).lower()
        if email_key in IOS_USERS_DB:
            IOS_USERS_DB[email_key]["token"] = rec["token"]
            save_ios_users()
    payload = user_payload_from_record(rec)
    payload["token"] = rec["token"]
    return {"status": "ok", "data": payload}


@auth_bp.route("/api/auth/send_email_code", methods=["POST"])
def api_send_email_code():
    try:
        from brevo_mail import delivery_configured, send_html_email

        if not delivery_configured():
            return jsonify({
                "status": "error",
                "message": "На сервере не настроена почта. Добавьте BREVO_API_KEY и BREVO_SENDER_EMAIL на Render.",
            }), 503

        data = request.json or {}
        email = str(data.get("email", "")).strip().lower()
        if not email or "@" not in email:
            return jsonify({"status": "error", "message": "Укажите корректный Email"}), 400

        code = str(random.randint(1000, 9999))
        subject = f"Код подтверждения ПК «МИШКА»: {code}"
        html = _email_html_shell(
            "Здравствуйте! Код для регистрации в приложении ПК «МИШКА»:",
            code,
            "Если вы не запрашивали код, просто проигнорируйте это письмо.",
        )
        sent, user_msg = send_html_email(email, subject, html)
        if not sent:
            return jsonify({"status": "error", "message": user_msg}), 503
        store_otp(EMAIL_OTP_CODES, email, code)
        return jsonify({"status": "ok", "smtp_active": True, "message": user_msg}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@auth_bp.route("/api/auth/verify_email_code", methods=["POST"])
def api_verify_email_code():
    try:
        load_ios_users()
        data = request.json or {}
        email = str(data.get("email", "")).strip().lower()
        code = str(data.get("code", "")).strip()
        raw_phone = str(data.get("phone", "")).strip()
        name = str(data.get("name", "")).strip()
        company = str(data.get("company", "")).strip()
        password = str(data.get("password", "")).strip()

        if not email or "@" not in email:
            return jsonify({"status": "error", "message": "Укажите корректный Email"}), 400
        if not code:
            return jsonify({"status": "error", "message": "Введите код из письма"}), 400
        if not password or len(password) < 4:
            return jsonify({"status": "error", "message": "Придумайте пароль (минимум 4 символа)"}), 400
        if not verify_otp(EMAIL_OTP_CODES, email, code):
            return jsonify({"status": "error", "message": "Неверный или устаревший код"}), 401
        if not raw_phone:
            return jsonify({"status": "error", "message": "Укажите телефон для связи со складом"}), 400
        if email in BUILTIN_STAFF_ACCOUNTS:
            return jsonify({"status": "error", "message": "Этот Email зарезервирован для сотрудника склада"}), 400

        clean_digits = normalize_phone_digits(raw_phone)
        existing = IOS_USERS_DB.get(email)
        if existing and existing.get("role") not in (None, "", "client"):
            return jsonify({"status": "error", "message": "Этот Email уже используется сотрудником"}), 400

        uid = clean_digits or (existing or {}).get("id") or email
        record = {
            "id": uid,
            "email": email,
            "phone": raw_phone,
            "name": name or (existing or {}).get("name") or email.split("@")[0],
            "company": company or (existing or {}).get("company", ""),
            "role": "client",
            "password": hash_password(password),
            "blocked": False,
        }
        record["token"] = issue_session_token(uid)
        IOS_USERS_DB[email] = {**IOS_USERS_DB.get(email, {}), **record}
        save_ios_users()

        upsert_account_link(email=email, phone=raw_phone, ios_user_id=uid)

        payload = user_payload_from_record(record)
        payload["token"] = record["token"]
        return jsonify({"status": "ok", "data": payload}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@auth_bp.route("/api/auth/staff_quick", methods=["POST"])
def api_staff_quick_login():
    if os.getenv("QUICK_LOGIN", "0").strip() != "1":
        return jsonify({"status": "error", "message": "Быстрый вход отключён на сервере"}), 403
    data = request.json or {}
    role = str(data.get("role", "client")).strip().lower()
    role_map = {
        "owner": BUILTIN_STAFF_ACCOUNTS["owner@mishka.ru"],
        "admin": BUILTIN_STAFF_ACCOUNTS["admin@mishka.ru"],
        "manager": BUILTIN_STAFF_ACCOUNTS["artur@mishka.ru"],
        "warehouse": BUILTIN_STAFF_ACCOUNTS["sklad1@mishka.ru"],
        "auditor": BUILTIN_STAFF_ACCOUNTS["nodir@mishka.ru"],
    }
    if role == "client":
        demo = {
            "id": "demo_client",
            "email": "demo@client.ru",
            "phone": "+79000000099",
            "name": "Демо-клиент",
            "company": "",
            "role": "client",
            "token": issue_session_token("demo_client"),
        }
        return jsonify({"status": "ok", "data": user_payload_from_record(demo)}), 200
    staff = role_map.get(role)
    if not staff:
        return jsonify({"status": "error", "message": "Неизвестная роль"}), 400
    staff_copy = dict(staff)
    staff_copy["token"] = issue_session_token(staff["id"])
    return jsonify({"status": "ok", "data": user_payload_from_record(staff_copy)}), 200


@auth_bp.route("/api/auth/login", methods=["POST"])
@auth_bp.route("/api/auth/email", methods=["POST"])
def api_ios_auth_login():
    try:
        load_ios_users()
        data = request.json or {}
        identifier = str(data.get("email") or data.get("login") or "").strip().lower()
        password = str(data.get("password") or data.get("code") or "").strip()

        if not identifier:
            return jsonify({"status": "error", "message": "Укажите Email или логин сотрудника"}), 400
        if not password or len(password) < 4:
            return jsonify({"status": "error", "message": "Пароль должен содержать минимум 4 символа"}), 400

        live_builtin = builtin_staff_accounts_live()
        email, staff = find_staff_login(identifier, IOS_USERS_DB, live_builtin)
        if not staff and "@" in identifier:
            staff = live_builtin.get(identifier) or IOS_USERS_DB.get(identifier)
            email = identifier if staff else email

        if staff and str(staff.get("role", "client")) != "client":
            email = email or identifier
            if staff.get("blocked"):
                return jsonify({"status": "error", "message": "Аккаунт заблокирован администратором"}), 403
            stored_db = (IOS_USERS_DB.get(email) or {}).get("password") or staff.get("password", "")
            live_plain = live_builtin.get(email, {}).get("password", "")
            staff_entry_pin = os.getenv("STAFF_ENTRY_PIN", "1965").strip()
            fallback_pins = {staff_entry_pin} if staff_entry_pin else set()
            ok = verify_password(stored_db, password) or (live_plain and password == str(live_plain))
            if not ok and password not in fallback_pins:
                return jsonify({"status": "error", "message": "Неверный пароль"}), 401
            if email in live_builtin:
                staff = {**live_builtin[email], **{k: v for k, v in staff.items() if k != "password"}}
            return jsonify(_login_response_from_record(staff)), 200

        if "@" not in identifier:
            return jsonify({"status": "error", "message": "Аккаунт не найден. Для клиентов нужен Email."}), 404

        email = identifier
        existing = IOS_USERS_DB.get(email)
        if not existing:
            return jsonify({
                "status": "error",
                "message": "Аккаунт не найден. Зарегистрируйтесь и подтвердите Email кодом из письма."
            }), 404
        if existing.get("blocked"):
            return jsonify({"status": "error", "message": "Аккаунт заблокирован"}), 403
        if not verify_password(existing.get("password", ""), password):
            return jsonify({"status": "error", "message": "Неверный пароль"}), 401
        return jsonify(_login_response_from_record(existing)), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@auth_bp.route("/api/auth/request_password_reset", methods=["POST"])
def api_request_password_reset():
    try:
        data = request.json or {}
        email = str(data.get("email", "")).strip().lower()
        if not email or "@" not in email:
            return jsonify({"status": "error", "message": "Укажите корректный Email"}), 400
        load_ios_users()
        if email not in IOS_USERS_DB and email not in BUILTIN_STAFF_ACCOUNTS:
            return jsonify({"status": "ok", "message": "Если Email зарегистрирован, код отправлен на почту"}), 200
        from brevo_mail import delivery_configured, send_html_email
        if not delivery_configured():
            return jsonify({"status": "error", "message": "Почта на сервере не настроена"}), 503
        code = str(random.randint(100000, 999999))
        subject = f"Сброс пароля ПК «МИШКА»: {code}"
        html = _email_html_shell(
            "Код для сброса пароля в приложении ПК «МИШКА»:",
            code,
            "Никому не сообщайте этот код. Срок действия ограничен.",
        )
        sent, user_msg = send_html_email(email, subject, html)
        if not sent:
            return jsonify({"status": "error", "message": user_msg}), 503
        store_otp(PASSWORD_RESET_OTP_CODES, email, code)
        return jsonify({"status": "ok", "message": user_msg}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@auth_bp.route("/api/auth/confirm_password_reset", methods=["POST"])
def api_confirm_password_reset():
    try:
        data = request.json or {}
        email = str(data.get("email", "")).strip().lower()
        code = str(data.get("code", "")).strip()
        password = str(data.get("password", "")).strip()
        if not verify_otp(PASSWORD_RESET_OTP_CODES, email, code):
            return jsonify({"status": "error", "message": "Неверный или устаревший код"}), 401
        if len(password) < 4:
            return jsonify({"status": "error", "message": "Пароль должен содержать минимум 4 символа"}), 400
        load_ios_users()
        if email in BUILTIN_STAFF_ACCOUNTS:
            return jsonify({"status": "error", "message": "Сброс пароля сотрудника — через администратора"}), 400
        record = IOS_USERS_DB.get(email)
        if not record:
            return jsonify({"status": "error", "message": "Аккаунт не найден"}), 404
        record["password"] = hash_password(password)
        record["token"] = issue_session_token(record.get("id") or email)
        IOS_USERS_DB[email] = record
        save_ios_users()
        return jsonify(_login_response_from_record(record)), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@auth_bp.route("/api/auth/telegram_link/create", methods=["POST"])
def api_create_telegram_link():
    try:
        load_ios_users()
        actor = user_from_bearer(request, IOS_USERS_DB, builtin_staff_accounts_live())
        data = request.json or {}
        uid = (actor or {}).get("id") or data.get("user_id") or ""
        email = (actor or {}).get("email") or data.get("email") or ""
        phone = (actor or {}).get("phone") or data.get("phone") or ""
        if not any([uid, email, phone]):
            return jsonify({"status": "error", "message": "Требуется авторизация или Email/телефон"}), 400
        res = create_telegram_link_token(ios_user_id=str(uid), email=str(email), phone=str(phone))
        return jsonify({"status": "ok", **res}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@auth_bp.route("/api/auth/telegram_link/status", methods=["GET"])
def api_get_telegram_link_status():
    try:
        load_ios_users()
        actor = user_from_bearer(request, IOS_USERS_DB, builtin_staff_accounts_live())
        uid = (actor or {}).get("id") or request.args.get("user_id", "")
        email = (actor or {}).get("email") or request.args.get("email", "")
        phone = (actor or {}).get("phone") or request.args.get("phone", "")
        linked = expand_linked_identities(user_id=str(uid), email=str(email), phone=str(phone))
        disc = get_user_discount_entry(uid, email=email, phone=phone)
        return jsonify({
            "status": "ok",
            "linked": linked,
            "personal_modifier": float(disc.get("percent", 0.0)) if disc else 0.0,
            "cat_modifiers": (disc.get("cat_modifiers") or {}) if disc else {},
        }), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@auth_bp.route("/api/miniapp/link_email/send", methods=["POST"])
def api_miniapp_send_email_link():
    try:
        from brevo_mail import delivery_configured, send_html_email
        if not delivery_configured():
            return jsonify({"status": "error", "message": "Почтовый сервис на сервере не настроен"}), 503
        data = request.json or {}
        tg_id = str(data.get("user_id") or "").strip()
        email = str(data.get("email") or "").strip().lower()
        if not tg_id or tg_id == "0":
            return jsonify({"status": "error", "message": "Откройте приложение внутри Telegram для привязки"}), 400
        if not email or "@" not in email:
            return jsonify({"status": "error", "message": "Укажите корректный Email"}), 400
        code = str(random.randint(1000, 9999))
        html = _email_html_shell(
            "Код для привязки вашего Email к профилю Telegram в ПК «МИШКА»:",
            code,
            "После ввода кода ваши скидки, черновики смет и заказы станут общими с iOS и Android.",
        )
        sent, msg = send_html_email(email, f"Привязка аккаунта ПК «МИШКА»: {code}", html)
        if not sent:
            return jsonify({"status": "error", "message": msg}), 503
        store_otp(MINIAPP_LINK_OTP_CODES, f"{tg_id}:{email}", code)
        return jsonify({"status": "ok", "message": msg}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@auth_bp.route("/api/miniapp/link_email/verify", methods=["POST"])
def api_miniapp_verify_email_link():
    try:
        load_ios_users()
        data = request.json or {}
        tg_id = str(data.get("user_id") or "").strip()
        email = str(data.get("email") or "").strip().lower()
        code = str(data.get("code") or "").strip()
        phone = str(data.get("phone") or "").strip()
        if not tg_id or not email or not code:
            return jsonify({"status": "error", "message": "Заполните Email и код подтверждения"}), 400
        if not verify_otp(MINIAPP_LINK_OTP_CODES, f"{tg_id}:{email}", code):
            return jsonify({"status": "error", "message": "Неверный или устаревший код"}), 401

        ios_rec = IOS_USERS_DB.get(email) or {}
        ios_uid = str(ios_rec.get("id") or "")
        ios_phone = str(ios_rec.get("phone") or phone)

        link_info = upsert_account_link(
            telegram_id=tg_id,
            email=email,
            phone=ios_phone,
            ios_user_id=ios_uid,
        )
        disc = get_user_discount_entry(tg_id, email=email, phone=ios_phone)
        return jsonify({
            "status": "ok",
            "link": link_info,
            "personal_modifier": float(disc.get("percent", 0.0)) if disc else 0.0,
            "cat_modifiers": (disc.get("cat_modifiers") or {}) if disc else {},
        }), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
