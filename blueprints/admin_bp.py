# -*- coding: utf-8 -*-
"""Административные маршруты: скидки, сотрудники (RBAC), склад, аналитика, аудит-лог, автодожим/ТО и Push."""
import io as _io
import secrets
from flask import Blueprint, request, jsonify, send_file

from blueprints.shared import (
    IOS_USERS_DB,
    BUILTIN_STAFF_ACCOUNTS,
    load_ios_users,
    save_ios_users,
    check_admin_access,
    require_admin_user,
)
from admin_config import (
    USERS_DISCOUNTS,
    is_owner_admin,
    set_user_modifier,
    remove_user_modifier,
    save_config_locally,
    sync_config_to_cloud,
)
from ios_auth_helpers import (
    can_edit_catalog,
    issue_session_token,
    hash_password,
    staff_record_public,
    user_from_bearer,
    STAFF_ACCOUNT_ROLES,
)
from calc_module import ACTIVE_ORDERS
from audit_store import log_audit_event, get_audit_log
from excel_catalog import export_analytics_xlsx_bytes
from stock_service import list_stock_items, set_stock_levels, get_public_stock_map
from retention_worker import get_retention_stats, run_retention_cycle_now

admin_bp = Blueprint("admin_bp", __name__)


@admin_bp.route("/api/admin/user_discount", methods=["POST"])
def api_admin_user_discount():
    try:
        data = request.json or {}
        admin_id = data.get("user_id")
        init_data = data.get("init_data", "")
        staff_role = str(data.get("role", "")).strip().lower()
        if not (is_owner_admin(admin_id, init_data) or can_edit_catalog(staff_role, admin_id)):
            return jsonify({"status": "error", "message": "Доступ запрещён! Только для владельца / admin."}), 403

        action = data.get("action", "set")
        target_tg_id = str(data.get("target_telegram_id") or data.get("identifier") or "").strip()
        if not target_tg_id:
            return jsonify({"status": "error", "message": "Укажите Telegram ID, Email или телефон клиента!"}), 400

        if action == "delete":
            remove_user_modifier(target_tg_id)
            log_audit_event(str(admin_id), "discount_delete", target_tg_id, f"Удалены персональные условия для {target_tg_id}")
        else:
            percent = float(data.get("percent", 0.0))
            note = str(data.get("note", "")).strip()
            cat_modifiers = data.get("cat_modifiers") if isinstance(data.get("cat_modifiers"), dict) else {}
            set_user_modifier(target_tg_id, percent, note, cat_modifiers=cat_modifiers)
            log_audit_event(
                str(admin_id),
                "discount_set",
                target_tg_id,
                f"Установлена скидка/наценка {percent:+.1f}% для {target_tg_id} ({note})",
                {"percent": percent, "cat_modifiers": cat_modifiers},
            )

        saved_cfg = save_config_locally()
        sync_config_to_cloud(saved_cfg)
        margin_warnings = []
        try:
            from admin_config import get_full_config
            from margin_guard import evaluate_catalog_margins
            mg = evaluate_catalog_margins(get_full_config(include_all_discounts=False), users_discounts=USERS_DISCOUNTS)
            margin_warnings = [w for w in mg.get("warnings", []) if target_tg_id in w]
        except Exception:
            pass

        return jsonify({
            "status": "ok",
            "users_discounts": USERS_DISCOUNTS,
            "margin_warnings": margin_warnings,
        }), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


def _iter_staff_records():
    seen = set()
    for source in (list(BUILTIN_STAFF_ACCOUNTS.values()) + list(IOS_USERS_DB.values())):
        role = str(source.get("role", "client")).lower()
        if role not in STAFF_ACCOUNT_ROLES:
            continue
        rid = str(source.get("id", ""))
        if rid in seen:
            continue
        seen.add(rid)
        yield source


def _find_user_by_id(user_id: str):
    user_id = str(user_id or "").strip()
    for email, rec in IOS_USERS_DB.items():
        if str(rec.get("id")) == user_id:
            return dict(rec), email
    for email, rec in BUILTIN_STAFF_ACCOUNTS.items():
        if str(rec.get("id")) == user_id:
            return dict(rec), email
    return None, None


@admin_bp.route("/api/admin/staff", methods=["GET"])
def api_admin_staff_list():
    try:
        load_ios_users()
        _, err = require_admin_user()
        if err:
            return err
        data = [staff_record_public(r) for r in _iter_staff_records()]
        data.sort(key=lambda x: (x.get("role", ""), x.get("name", "")))
        return jsonify({"status": "ok", "data": data}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@admin_bp.route("/api/admin/staff", methods=["POST"])
def api_admin_staff_create():
    try:
        load_ios_users()
        _, err = require_admin_user()
        if err:
            return err
        data = request.json or {}
        email = str(data.get("email", "")).strip().lower()
        name = str(data.get("name", "")).strip()
        password = str(data.get("password", "")).strip()
        role = str(data.get("role", "manager")).strip().lower()
        phone = str(data.get("phone", "")).strip()
        if role not in ("manager", "warehouse", "admin"):
            return jsonify({"status": "error", "message": "Роль: manager, warehouse или admin"}), 400
        if not email or "@" not in email:
            return jsonify({"status": "error", "message": "Укажите Email"}), 400
        if len(password) < 4:
            return jsonify({"status": "error", "message": "Пароль минимум 4 символа"}), 400
        if email in IOS_USERS_DB or email in BUILTIN_STAFF_ACCOUNTS:
            return jsonify({"status": "error", "message": "Email уже занят"}), 400
        uid = str(data.get("id") or secrets.token_hex(4))
        record = {
            "id": uid,
            "email": email,
            "name": name or email.split("@")[0],
            "phone": phone,
            "company": "ООО ПК МИШКА",
            "role": role,
            "password": hash_password(password),
            "blocked": False,
            "token": issue_session_token(uid),
        }
        IOS_USERS_DB[email] = record
        save_ios_users()
        return jsonify({"status": "ok", "data": staff_record_public(record)}), 201
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@admin_bp.route("/api/admin/staff/<user_id>", methods=["PUT"])
def api_admin_staff_update(user_id):
    try:
        load_ios_users()
        _, err = require_admin_user()
        if err:
            return err
        data = request.json or {}
        record, email = _find_user_by_id(user_id)
        if not record:
            return jsonify({"status": "error", "message": "Сотрудник не найден"}), 404
        email = email or str(record.get("email", "")).lower()

        if str(data.get("name", "")).strip():
            record["name"] = str(data["name"]).strip()
        if str(data.get("phone", "")).strip():
            record["phone"] = str(data["phone"]).strip()
        if data.get("role"):
            role = str(data["role"]).strip().lower()
            if role in ("manager", "warehouse", "admin", "owner"):
                record["role"] = role
        if "blocked" in data:
            record["blocked"] = bool(data.get("blocked"))
        if data.get("isActive") is not None:
            record["blocked"] = not bool(data.get("isActive"))
        new_password = str(data.get("password", "")).strip()
        if new_password:
            if len(new_password) < 4:
                return jsonify({"status": "error", "message": "Пароль минимум 4 символа"}), 400
            record["password"] = hash_password(new_password)
        if email in BUILTIN_STAFF_ACCOUNTS and email not in IOS_USERS_DB:
            IOS_USERS_DB[email] = dict(record)
        elif email:
            IOS_USERS_DB[email] = record
        save_ios_users()
        return jsonify({"status": "ok", "data": staff_record_public(record)}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@admin_bp.route("/api/admin/staff/<user_id>", methods=["DELETE"])
def api_admin_staff_delete(user_id):
    try:
        load_ios_users()
        actor, err = require_admin_user()
        if err:
            return err
        target = None
        target_email = None
        for email, rec in list(IOS_USERS_DB.items()):
            if str(rec.get("id")) == str(user_id):
                target = rec
                target_email = email
                break
        if not target:
            for rec in BUILTIN_STAFF_ACCOUNTS.values():
                if str(rec.get("id")) == str(user_id):
                    return jsonify({"status": "error", "message": "Встроенный аккаунт нельзя удалить — только заблокировать"}), 400
            return jsonify({"status": "error", "message": "Сотрудник не найден"}), 404
        if str(target.get("id")) == str(actor.get("id")):
            return jsonify({"status": "error", "message": "Нельзя удалить свой аккаунт"}), 400
        IOS_USERS_DB.pop(target_email, None)
        save_ios_users()
        return jsonify({"status": "ok", "message": "Сотрудник удалён"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@admin_bp.route("/api/admin/stock", methods=["GET"])
def api_admin_get_stock():
    ok, _ = check_admin_access()
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    cat = request.args.get("category", "").strip()
    low_only = request.args.get("low_only", "0").strip() in ("1", "true")
    items = list_stock_items(category=cat, low_only=low_only)
    return jsonify({"status": "ok", "items": items}), 200


@admin_bp.route("/api/admin/stock/adjust", methods=["POST"])
def api_admin_adjust_stock():
    data = request.json or {}
    ok, actor_id = check_admin_access(data)
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    sku = str(data.get("sku") or "").strip()
    if not sku:
        return jsonify({"status": "error", "message": "Укажите артикул sku"}), 400
    stock_qty = float(data["stock_qty"]) if ("stock_qty" in data and data["stock_qty"] is not None and str(data["stock_qty"]) != "") else None
    min_stock = float(data["min_stock"]) if ("min_stock" in data and data["min_stock"] is not None and str(data["min_stock"]) != "") else None
    delta_qty = float(data["delta_qty"]) if ("delta_qty" in data and data["delta_qty"] is not None) else None

    updated = set_stock_levels(
        sku,
        name=str(data.get("name") or ""),
        category=str(data.get("category") or ""),
        stock_qty=stock_qty,
        min_stock=min_stock,
        delta_qty=delta_qty,
    )
    log_audit_event(
        actor_id,
        "stock_adjust",
        sku,
        f"Остаток {sku}: физ. {updated.get('stock_qty', 0):g}, мин. {updated.get('min_stock', 0):g}",
    )
    return jsonify({"status": "ok", "item": updated, "stock_map": get_public_stock_map()}), 200


@admin_bp.route("/api/admin/analytics/export.xlsx", methods=["GET"])
def api_admin_export_analytics():
    ok, _ = check_admin_access()
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    from calc_module import refresh_active_orders_from_db
    refresh_active_orders_from_db()
    xlsx_bytes = export_analytics_xlsx_bytes(ACTIVE_ORDERS)
    return send_file(
        _io.BytesIO(xlsx_bytes),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="mishka_analytics_report.xlsx",
    )


@admin_bp.route("/api/admin/audit_log", methods=["GET"])
def api_admin_audit_log():
    ok, _ = check_admin_access()
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    limit = int(request.args.get("limit", 80))
    return jsonify({"status": "ok", "entries": get_audit_log(limit=limit)}), 200


@admin_bp.route("/api/admin/retention/stats", methods=["GET"])
def api_admin_retention_stats():
    ok, _ = check_admin_access()
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    return jsonify({"status": "ok", "stats": get_retention_stats()}), 200


@admin_bp.route("/api/admin/retention/run_now", methods=["POST"])
def api_admin_retention_run():
    data = request.json or {}
    ok, actor_id = check_admin_access(data)
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    force_all = bool(data.get("force_all", False))
    res = run_retention_cycle_now(force_all=force_all)
    log_audit_event(actor_id, "retention_run", "worker", f"Запуск рассылки напоминаний: {res}")
    return jsonify({"status": "ok", "result": res, "stats": get_retention_stats()}), 200


@admin_bp.route("/api/ios/push_test", methods=["POST"])
def api_ios_push_test():
    try:
        from ios_push import apns_configured, fcm_configured, send_push_to_email, token_entries_for_email

        load_ios_users()
        actor = user_from_bearer(request, IOS_USERS_DB, BUILTIN_STAFF_ACCOUNTS)
        if not actor:
            return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
        email = str(actor.get("email") or "").strip().lower()
        if not email:
            return jsonify({"status": "error", "message": "Email не найден"}), 400
        entries = token_entries_for_email(email)
        if not entries:
            return jsonify({
                "status": "error",
                "message": "Нет device_token. Включите push в настройках приложения и войдите снова.",
            }), 400
        needs_ios = any(e.get("platform") != "android" for e in entries)
        needs_android = any(e.get("platform") == "android" for e in entries)
        if needs_ios and not apns_configured():
            return jsonify({
                "status": "error",
                "message": "На сервере не настроен APNs (см. docs/APNS_SETUP.md)",
            }), 503
        if needs_android and not fcm_configured():
            return jsonify({
                "status": "error",
                "message": "На сервере не настроен FCM (FCM_PROJECT_ID, FCM_SERVICE_ACCOUNT_PATH — docs/FCM_ANDROID.md)",
            }), 503
        data = request.json or {}
        title = str(data.get("title") or "МИШКА — тест").strip()[:120]
        body = str(data.get("body") or "Push с сервера работает ✅").strip()[:240]
        ok = send_push_to_email(email, title, body)
        return jsonify({
            "status": "ok" if ok else "error",
            "message": "Отправлено" if ok else "Push не доставлен — проверьте APNs/FCM и токены устройств",
            "devices": len(entries),
        }), 200 if ok else 502
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@admin_bp.route("/api/ios/register_device", methods=["POST"])
def api_ios_register_device():
    try:
        from ios_push import register_device_token

        load_ios_users()
        actor = user_from_bearer(request, IOS_USERS_DB, BUILTIN_STAFF_ACCOUNTS)
        if not actor:
            return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
        data = request.json or {}
        token = str(data.get("device_token") or data.get("deviceToken") or "").strip()
        if not token:
            return jsonify({"status": "error", "message": "device_token обязателен"}), 400
        email = str(actor.get("email") or "").strip().lower()
        if not email:
            return jsonify({"status": "error", "message": "Email не найден в профиле"}), 400
        register_device_token(email, token, platform=str(data.get("platform") or "ios"))
        return jsonify({"status": "ok", "message": "Токен сохранён"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


# ==============================================================================
# ГОРЯЧИЙ БЭКАП БАЗЫ ДАННЫХ SQLITE (mishka.db)
# ==============================================================================
@admin_bp.route("/api/admin/db/backups", methods=["GET"])
def api_admin_list_db_backups():
    ok, _ = check_admin_access()
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    from db_backup import list_db_backups
    return jsonify({"status": "ok", "backups": list_db_backups()}), 200


@admin_bp.route("/api/admin/db/backup_now", methods=["POST"])
def api_admin_run_db_backup():
    data = request.json or {}
    ok, actor_id = check_admin_access(data)
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    from db_backup import create_hot_db_backup
    send_tg = bool(data.get("send_to_telegram", True))
    res = create_hot_db_backup(reason=f"Ручной запуск ({actor_id})", send_to_telegram=send_tg)
    log_audit_event(actor_id, "db_hot_backup", res["filename"], f"Создан горячий бэкап БД: {res['filename']} ({res['size_kb']} КБ)")
    public_res = {k: v for k, v in res.items() if k != "path"}
    return jsonify({"status": "ok", "backup": public_res}), 200


# ==============================================================================
# УПРАВЛЕНИЕ РЕФЕРАЛЬНЫМИ ПАРТНЁРАМИ, ШАХМАТКОЙ РЕЙСОВ И КОНТРОЛЕМ МАРЖИ
# ==============================================================================
@admin_bp.route("/api/admin/referrals", methods=["GET"])
def api_admin_list_referrals():
    ok, _ = check_admin_access()
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    from referral_wallet import admin_list_partners
    return jsonify({"status": "ok", "partners": admin_list_partners()}), 200


@admin_bp.route("/api/admin/referrals/save", methods=["POST"])
def api_admin_save_referral():
    data = request.json or {}
    ok, actor_id = check_admin_access(data)
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    try:
        from referral_wallet import admin_upsert_partner, admin_list_partners
        partner = admin_upsert_partner(data)
        log_audit_event(
            actor_id,
            "referral_partner_save",
            partner["partner_id"],
            f"Партнёр {partner['partner_name']} ({partner['promo_code']}): кэшбэк {partner['cashback_pct']}%, баланс {partner['balance_rub']} ₽",
        )
        return jsonify({"status": "ok", "partner": partner, "partners": admin_list_partners()}), 200
    except ValueError as ve:
        return jsonify({"status": "error", "message": str(ve)}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@admin_bp.route("/api/admin/dispatch/board", methods=["GET"])
def api_admin_dispatch_board():
    ok, _ = check_admin_access()
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    date_from = request.args.get("date_from", "").strip()
    days = int(request.args.get("days", 7))
    from calc_module import refresh_active_orders_from_db
    refresh_active_orders_from_db()
    from dispatch_board import build_dispatch_board
    board = build_dispatch_board(ACTIVE_ORDERS, date_from=date_from, days=days)
    return jsonify({"status": "ok", **board}), 200


@admin_bp.route("/api/admin/dispatch/assign", methods=["POST"])
def api_admin_dispatch_assign():
    data = request.json or {}
    ok, actor_id = check_admin_access(data)
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    try:
        from dispatch_board import assign_dispatch_slot, build_dispatch_board
        oid = str(data.get("order_id") or "").strip()
        order_obj = ACTIVE_ORDERS.get(oid)
        slot = assign_dispatch_slot(
            oid,
            scheduled_date=str(data.get("scheduled_date") or ""),
            time_slot=str(data.get("time_slot") or "09:00-13:00"),
            highway_zone=str(data.get("highway_zone") or ""),
            vehicle_or_crew=str(data.get("vehicle_or_crew") or ""),
            trip_group=str(data.get("trip_group") or ""),
            dispatch_note=str(data.get("dispatch_note") or ""),
            order_obj=order_obj,
        )
        log_audit_event(
            actor_id,
            "dispatch_assign",
            oid,
            f"Рейс #{oid}: {slot['scheduled_date']} ({slot['time_slot']}) • {slot['highway_zone']} • {slot['vehicle_or_crew']}",
        )
        board = build_dispatch_board(ACTIVE_ORDERS, date_from=str(data.get("date_from") or ""), days=7)
        return jsonify({"status": "ok", "slot": slot, **board}), 200
    except ValueError as ve:
        return jsonify({"status": "error", "message": str(ve)}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@admin_bp.route("/api/admin/margins", methods=["GET"])
def api_admin_margins():
    ok, _ = check_admin_access()
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    from admin_config import get_full_config
    from margin_guard import evaluate_catalog_margins
    report = evaluate_catalog_margins(get_full_config(include_all_discounts=False), users_discounts=USERS_DISCOUNTS)
    return jsonify({"status": "ok", **report}), 200
