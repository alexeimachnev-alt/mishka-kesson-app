# -*- coding: utf-8 -*-
"""Авторизация Android/iOS через Brevo Email (6-значный OTP в SQLite) + модерация B2B-партнёров."""
import datetime
import os
import random
from flask import Blueprint, request, jsonify

from blueprints.shared import (
    IOS_USERS_DB,
    EMAIL_OTP_CODES,
    PASSWORD_RESET_OTP_CODES,
    MINIAPP_LINK_OTP_CODES,
    load_ios_users,
    save_ios_users,
    builtin_staff_accounts_live,
    normalize_phone_digits,
    _email_html_shell,
    resolve_authenticated_actor,
)
from ios_auth_helpers import (
    ROLE_ADMIN,
    ROLE_WAREHOUSE,
    ROLE_PARTNER,
    STAFF_ACCOUNT_ROLES,
    normalize_role,
    store_otp,
    verify_otp_detailed,
    user_payload_from_record,
    issue_session_token,
    revoke_session_token,
    revoke_all_user_sessions,
    extract_bearer_token,
    find_staff_login,
    hash_password,
    verify_password,
    get_partner_approval_status,
)
from account_linking import create_telegram_link_token, upsert_account_link, expand_linked_identities
from admin_config import OWNER_ADMIN_ID, get_user_discount_entry
from audit_store import log_audit_event
from telegram_gateway import send_message as tg_send_message

auth_bp = Blueprint("auth_bp", __name__)


def _require_partner_approval() -> bool:
    return os.getenv("REQUIRE_PARTNER_APPROVAL", "1").strip().lower() not in ("0", "false", "no", "off")


def _login_response_from_record(record: dict) -> dict:
    rec = dict(record)
    uid = str(rec.get("id") or rec.get("email") or "")
    email_key = str(rec.get("email", "")).strip().lower()
    role = normalize_role(rec.get("role", ROLE_PARTNER))
    rec["role"] = role
    tok = issue_session_token(uid, email=email_key, role=role)
    rec["token"] = tok
    if email_key in IOS_USERS_DB:
        IOS_USERS_DB[email_key]["token"] = tok
        save_ios_users()
    payload = user_payload_from_record(rec)
    payload["token"] = tok
    return {"status": "ok", "data": payload}


@auth_bp.route("/api/auth/send_email_code", methods=["POST"])
def api_send_email_code():
    try:
        from brevo_mail import delivery_configured, send_html_email
        if not delivery_configured():
            return jsonify({"status": "error", "message": "На сервере не настроена почта (BREVO_API_KEY / BREVO_SENDER_EMAIL)."}), 503
        data = request.json or {}
        email = str(data.get("email", "")).strip().lower()
        if not email or "@" not in email:
            return jsonify({"status": "error", "message": "Укажите корректный Email"}), 400
        code = str(random.randint(100000, 999999))
        allowed, retry_after = store_otp(EMAIL_OTP_CODES, email, code, purpose="register")
        if not allowed:
            return jsonify({"status": "error", "message": f"Повторная отправка кода доступна через {retry_after} сек.", "retry_after": retry_after}), 429
        html = _email_html_shell(
            "Здравствуйте! Код для регистрации в приложении ПК «МИШКА»:",
            code,
            "Код действителен 10 минут. Если вы не запрашивали код, просто проигнорируйте это письмо.",
        )
        sent, user_msg = send_html_email(email, f"Код подтверждения ПК «МИШКА»: {code}", html)
        if not sent:
            return jsonify({"status": "error", "message": user_msg}), 503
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
        if not password or len(password) < 6:
            return jsonify({"status": "error", "message": "Придумайте пароль (минимум 6 символов)"}), 400
        ok_otp, otp_err = verify_otp_detailed(email, code, purpose="register")
        if not ok_otp:
            return jsonify({"status": "error", "message": otp_err}), 401
        if not raw_phone:
            return jsonify({"status": "error", "message": "Укажите телефон для связи"}), 400

        if email in builtin_staff_accounts_live():
            return jsonify({"status": "error", "message": "Этот Email зарезервирован для сотрудника компании"}), 400
        existing = IOS_USERS_DB.get(email)
        if existing and normalize_role(existing.get("role")) in STAFF_ACCOUNT_ROLES:
            return jsonify({"status": "error", "message": "Этот Email уже используется сотрудником"}), 400

        clean_digits = normalize_phone_digits(raw_phone)
        uid = (existing or {}).get("id") or clean_digits or email
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        approval_status = "approved" if (existing and existing.get("approval_status") == "approved") else ("pending" if _require_partner_approval() else "approved")

        # Саморегистрация ВСЕГДА выдаёт роль partner (назначить себе admin невозможно)
        record = {
            **(existing or {}),
            "id": uid, "email": email, "phone": raw_phone,
            "name": name or (existing or {}).get("name") or email.split("@")[0],
            "company": company or (existing or {}).get("company", ""),
            "role": ROLE_PARTNER, "approval_status": approval_status, "email_verified": True,
            "registered_at": (existing or {}).get("registered_at") or now_str,
            "password": hash_password(password), "blocked": False,
        }
        record["token"] = issue_session_token(uid, email=email, role=ROLE_PARTNER)
        IOS_USERS_DB[email] = record
        save_ios_users()
        upsert_account_link(email=email, phone=raw_phone, ios_user_id=uid)
        log_audit_event(
            email, "partner_registered", uid,
            f"Регистрация B2B-партнёра {record['name']} ({record['company'] or 'без компании'}), статус: {approval_status}",
            new_value={"email": email, "phone": raw_phone, "approval_status": approval_status},
        )
        if approval_status == "pending":
            tg_send_message(
                OWNER_ADMIN_ID,
                f"🆕 <b>Новая заявка B2B-партнёра на проверку</b>\n👤 {record['name']}\n🏢 {record['company'] or '—'}\n📧 <code>{email}</code>\n📞 {raw_phone}",
            )
        payload = user_payload_from_record(record)
        payload["token"] = record["token"]
        return jsonify({
            "status": "ok", "data": payload, "pending_approval": approval_status == "pending",
            "message": "Email подтверждён. Заявка отправлена на проверку администратору." if approval_status == "pending" else "Регистрация завершена.",
        }), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@auth_bp.route("/api/auth/staff_quick", methods=["POST"])
def api_staff_quick_login():
    if os.getenv("QUICK_LOGIN", "0").strip() != "1":
        return jsonify({"status": "error", "message": "Быстрый вход отключён на сервере"}), 403
    data = request.json or {}
    role = normalize_role(data.get("role", ROLE_PARTNER))
    live_builtin = builtin_staff_accounts_live()
    role_map = {ROLE_ADMIN: live_builtin["admin@mishka.ru"], ROLE_WAREHOUSE: live_builtin["sklad1@mishka.ru"]}
    if role == ROLE_PARTNER:
        demo = {"id": "demo_partner", "email": "demo@partner.ru", "phone": "+79000000099", "name": "Демо-партнёр", "company": "ООО ТестМонтаж", "role": ROLE_PARTNER, "approval_status": "approved"}
        return jsonify(_login_response_from_record(demo)), 200
    staff = role_map.get(role)
    if not staff:
        return jsonify({"status": "error", "message": "Неизвестная роль для быстрого входа"}), 400
    return jsonify(_login_response_from_record(staff)), 200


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
            return jsonify({"status": "error", "message": "Введите пароль"}), 400

        live_builtin = builtin_staff_accounts_live()
        email, staff = find_staff_login(identifier, IOS_USERS_DB, live_builtin)
        if not staff and "@" in identifier:
            staff = IOS_USERS_DB.get(identifier) or live_builtin.get(identifier)
            email = identifier if staff else email

        if staff and normalize_role(staff.get("role")) in STAFF_ACCOUNT_ROLES:
            email = email or identifier
            db_rec = IOS_USERS_DB.get(email) or {}
            if db_rec.get("blocked") or staff.get("blocked"):
                return jsonify({"status": "error", "message": "Аккаунт заблокирован администратором"}), 403
            stored_db = db_rec.get("password") or staff.get("password", "")
            live_plain = (live_builtin.get(email) or {}).get("password", "")
            ok = verify_password(stored_db, password) or (bool(live_plain) and verify_password(live_plain, password))
            if not ok:
                return jsonify({"status": "error", "message": "Неверный пароль"}), 401
            merged_staff = {**live_builtin.get(email, {}), **db_rec}
            merged_staff["role"] = normalize_role(merged_staff.get("role"))
            return jsonify(_login_response_from_record(merged_staff)), 200

        if "@" not in identifier:
            return jsonify({"status": "error", "message": "Аккаунт не найден. Для входа используйте Email."}), 404
        existing = IOS_USERS_DB.get(identifier)
        if not existing:
            return jsonify({"status": "error", "message": "Аккаунт не найден. Зарегистрируйтесь и подтвердите Email кодом из письма."}), 404
        if existing.get("blocked"):
            return jsonify({"status": "error", "message": "Аккаунт заблокирован"}), 403
        if not verify_password(existing.get("password", ""), password):
            return jsonify({"status": "error", "message": "Неверный пароль"}), 401
        approval = get_partner_approval_status(existing)
        if approval == "rejected":
            return jsonify({"status": "error", "code": "partner_rejected", "message": f"Заявка отклонена администратором. {existing.get('rejection_reason', '')}".strip()}), 403
        resp_body = _login_response_from_record(existing)
        if approval == "pending":
            resp_body["pending_approval"] = True
            resp_body["message"] = "Аккаунт ожидает подтверждения администратором."
        return jsonify(resp_body), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@auth_bp.route("/api/auth/me", methods=["GET"])
def api_auth_me():
    actor = resolve_authenticated_actor()
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
    if actor.get("blocked"):
        return jsonify({"status": "error", "message": "Аккаунт заблокирован"}), 403
    payload = user_payload_from_record(actor)
    payload.pop("token", None)
    return jsonify({"status": "ok", "data": payload}), 200


@auth_bp.route("/api/auth/logout", methods=["POST"])
def api_auth_logout():
    tok = extract_bearer_token(request)
    if tok:
        revoke_session_token(tok)
    return jsonify({"status": "ok", "message": "Сессия завершена"}), 200


@auth_bp.route("/api/auth/request_password_reset", methods=["POST"])
def api_request_password_reset():
    try:
        data = request.json or {}
        email = str(data.get("email", "")).strip().lower()
        if not email or "@" not in email:
            return jsonify({"status": "error", "message": "Укажите корректный Email"}), 400
        load_ios_users()
        if email not in IOS_USERS_DB and email not in builtin_staff_accounts_live():
            return jsonify({"status": "ok", "message": "Если Email зарегистрирован, код отправлен на почту"}), 200
        from brevo_mail import delivery_configured, send_html_email
        if not delivery_configured():
            return jsonify({"status": "error", "message": "Почта на сервере не настроена"}), 503
        code = str(random.randint(100000, 999999))
        allowed, retry_after = store_otp(PASSWORD_RESET_OTP_CODES, email, code, purpose="reset_password")
        if not allowed:
            return jsonify({"status": "error", "message": f"Повторная отправка доступна через {retry_after} сек.", "retry_after": retry_after}), 429
        html = _email_html_shell("Код для сброса пароля в приложении ПК «МИШКА»:", code, "Никому не сообщайте этот код. Срок действия 10 минут.")
        sent, user_msg = send_html_email(email, f"Сброс пароля ПК «МИШКА»: {code}", html)
        if not sent:
            return jsonify({"status": "error", "message": user_msg}), 503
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
        ok_otp, otp_err = verify_otp_detailed(email, code, purpose="reset_password")
        if not ok_otp:
            return jsonify({"status": "error", "message": otp_err}), 401
        if len(password) < 6:
            return jsonify({"status": "error", "message": "Пароль должен содержать минимум 6 символов"}), 400
        load_ios_users()
        if email in builtin_staff_accounts_live():
            return jsonify({"status": "error", "message": "Сброс пароля сотрудника — через администратора"}), 400
        record = IOS_USERS_DB.get(email)
        if not record:
            return jsonify({"status": "error", "message": "Аккаунт не найден"}), 404
        revoke_all_user_sessions(email)
        record["password"] = hash_password(password)
        IOS_USERS_DB[email] = record
        save_ios_users()
        return jsonify(_login_response_from_record(record)), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@auth_bp.route("/api/auth/telegram_link/create", methods=["POST"])
def api_create_telegram_link():
    try:
        actor = resolve_authenticated_actor(request.json or {})
        if not actor:
            return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
        res = create_telegram_link_token(ios_user_id=str(actor.get("id") or ""), email=str(actor.get("email") or ""), phone=str(actor.get("phone") or ""))
        return jsonify({"status": "ok", **res}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@auth_bp.route("/api/auth/telegram_link/status", methods=["GET"])
def api_get_telegram_link_status():
    try:
        actor = resolve_authenticated_actor()
        if not actor:
            return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
        uid, email, phone = str(actor.get("id") or ""), str(actor.get("email") or ""), str(actor.get("phone") or "")
        linked = expand_linked_identities(user_id=uid, email=email, phone=phone)
        disc = get_user_discount_entry(uid, email=email, phone=phone)
        return jsonify({"status": "ok", "linked": linked, "personal_modifier": float(disc.get("percent", 0.0)) if disc else 0.0, "cat_modifiers": (disc.get("cat_modifiers") or {}) if disc else {}}), 200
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
        code = str(random.randint(100000, 999999))
        allowed, retry_after = store_otp(MINIAPP_LINK_OTP_CODES, f"{tg_id}:{email}", code, purpose="miniapp_link")
        if not allowed:
            return jsonify({"status": "error", "message": f"Повторите через {retry_after} сек."}), 429
        html = _email_html_shell("Код для привязки вашего Email к профилю Telegram в ПК «МИШКА»:", code, "После ввода кода ваши скидки и заказы станут общими с Android.")
        sent, msg = send_html_email(email, f"Привязка аккаунта ПК «МИШКА»: {code}", html)
        if not sent:
            return jsonify({"status": "error", "message": msg}), 503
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
        ok_otp, otp_err = verify_otp_detailed(f"{tg_id}:{email}", code, purpose="miniapp_link")
        if not ok_otp:
            return jsonify({"status": "error", "message": otp_err}), 401
        ios_rec = IOS_USERS_DB.get(email) or {}
        ios_uid = str(ios_rec.get("id") or "")
        ios_phone = str(ios_rec.get("phone") or phone)
        link_info = upsert_account_link(telegram_id=tg_id, email=email, phone=ios_phone, ios_user_id=ios_uid)
        disc = get_user_discount_entry(tg_id, email=email, phone=ios_phone)
        return jsonify({"status": "ok", "link": link_info, "personal_modifier": float(disc.get("percent", 0.0)) if disc else 0.0, "cat_modifiers": (disc.get("cat_modifiers") or {}) if disc else {}}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
