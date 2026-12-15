# -*- coding: utf-8 -*-
"""Административные маршруты: скидки, сотрудники (RBAC), склад, аналитика, аудит-лог, автодожим/ТО и Push."""
import io as _io
import secrets
from flask import Blueprint, request, jsonify, send_file

from blueprints.shared import (
    IOS_USERS_DB,
    BUILTIN_STAFF_ACCOUNTS,
    builtin_staff_accounts_live,
    load_ios_users,
    save_ios_users,
    check_admin_access,
    require_admin_user,
    require_roles,
    resolve_authenticated_actor,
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
    ROLE_ADMIN,
    ROLE_WAREHOUSE,
    ROLE_FOREMAN,
    ROLE_PARTNER,
    normalize_role,
    can_edit_catalog,
    issue_session_token,
    revoke_all_user_sessions,
    hash_password,
    staff_record_public,
    user_from_bearer,
    get_partner_approval_status,
    STAFF_ACCOUNT_ROLES,
)
from calc_module import ACTIVE_ORDERS
from audit_store import log_audit_event, get_audit_log
from excel_catalog import export_analytics_xlsx_bytes
from stock_service import list_stock_items, set_stock_levels, get_public_stock_map
from retention_worker import get_retention_stats, run_retention_cycle_now
from order_drafts import list_abandoned_order_drafts, order_draft_stats

admin_bp = Blueprint("admin_bp", __name__)


@admin_bp.route("/api/admin/user_discount", methods=["POST"])
def api_admin_user_discount():
    try:
        data = request.json or {}
        ok, admin_id = check_admin_access(data)
        if not ok:
            return jsonify({"status": "error", "message": "Доступ запрещён! Только для администратора."}), 403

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
        role = str(data.get("role", ROLE_WAREHOUSE)).strip().lower()
        phone = str(data.get("phone", "")).strip()
        if role not in (ROLE_WAREHOUSE, ROLE_FOREMAN, ROLE_ADMIN):
            return jsonify({"status": "error", "message": "Допустимые роли сотрудников: warehouse, foreman или admin"}), 400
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
            "token": issue_session_token(uid, email=email, role=role),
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
            if role in (ROLE_WAREHOUSE, ROLE_FOREMAN, ROLE_ADMIN):
                record["role"] = role
        if "blocked" in data:
            record["blocked"] = bool(data.get("blocked"))
        if data.get("isActive") is not None:
            record["blocked"] = not bool(data.get("isActive"))
        if record.get("blocked") and email:
            revoke_all_user_sessions(email)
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
    actor, err = require_roles(ROLE_ADMIN, ROLE_WAREHOUSE)
    if err:
        return err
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


@admin_bp.route("/api/admin/order-drafts", methods=["GET"])
def api_admin_order_drafts():
    ok, _ = check_admin_access()
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    return jsonify({"status": "ok", "stats": order_draft_stats(), "drafts": list_abandoned_order_drafts()}), 200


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
@admin_bp.route("/api/mobile/push_test", methods=["POST"])
@admin_bp.route("/api/android/push_test", methods=["POST"])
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
@admin_bp.route("/api/mobile/register_device", methods=["POST"])
@admin_bp.route("/api/android/register_device", methods=["POST"])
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


@admin_bp.route("/api/admin/db/backups/<filename>", methods=["GET"])
def api_admin_download_db_backup(filename):
    import os as _os
    ok, _ = check_admin_access()
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    from db_backup import BACKUPS_DIR
    safe_name = _os.path.basename(str(filename or "").strip())
    if not safe_name or not safe_name.endswith(".zip") or "/" in safe_name or "\\" in safe_name:
        return jsonify({"status": "error", "message": "Некорректное имя файла бэкапа"}), 400
    full_path = _os.path.join(BACKUPS_DIR, safe_name)
    if not _os.path.isfile(full_path):
        return jsonify({"status": "error", "message": "Файл бэкапа не найден"}), 404
    return send_file(
        full_path,
        mimetype="application/zip",
        as_attachment=True,
        download_name=safe_name,
    )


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
        from calc_module import get_active_order, persist_active_orders

        oid = str(data.get("order_id") or "").strip()
        order_obj, real_oid = get_active_order(oid)
        oid = real_oid or oid

        foreman_id = str(data.get("foreman_id") or "").strip()
        foreman_name = str(data.get("foreman_name") or "").strip()
        if foreman_id and not foreman_name:
            load_ios_users()
            from staff_env_roles import list_all_foremen
            for fm in list_all_foremen(IOS_USERS_DB):
                if str(fm.get("id")) == foreman_id:
                    foreman_name = str(fm.get("name") or "")
                    break

        vehicle_or_crew = str(data.get("vehicle_or_crew") or "").strip() or foreman_name

        slot = assign_dispatch_slot(
            oid,
            scheduled_date=str(data.get("scheduled_date") or ""),
            time_slot=str(data.get("time_slot") or "09:00-13:00"),
            highway_zone=str(data.get("highway_zone") or ""),
            vehicle_or_crew=vehicle_or_crew,
            trip_group=str(data.get("trip_group") or ""),
            dispatch_note=str(data.get("dispatch_note") or ""),
            order_obj=order_obj,
        )

        # Если при назначении рейса выбран бригадир — синхронизируем его и в самом заказе
        if order_obj and foreman_id:
            order_obj["assigned_foreman_id"] = foreman_id
            if foreman_name:
                order_obj["assigned_foreman_name"] = foreman_name
            ACTIVE_ORDERS[oid] = order_obj
            persist_active_orders(oid)

        log_audit_event(
            actor_id,
            "dispatch_assign",
            oid,
            f"Рейс #{oid}: {slot['scheduled_date']} ({slot['time_slot']}) • {slot['highway_zone']} • {slot['vehicle_or_crew']}",
        )
        board = build_dispatch_board(ACTIVE_ORDERS, date_from=str(data.get("date_from") or ""), days=int(data.get("days") or 7))
        return jsonify({"status": "ok", "slot": slot, **board}), 200
    except ValueError as ve:
        return jsonify({"status": "error", "message": str(ve)}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@admin_bp.route("/api/admin/dispatch/unassign", methods=["POST"])
def api_admin_dispatch_unassign():
    data = request.json or {}
    ok, actor_id = check_admin_access(data)
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    try:
        from dispatch_board import unassign_dispatch_slot, build_dispatch_board
        oid = str(data.get("order_id") or "").strip()
        if not oid:
            return jsonify({"status": "error", "message": "Укажите order_id"}), 400
        removed = unassign_dispatch_slot(oid)
        if removed:
            log_audit_event(actor_id, "dispatch_unassign", oid, f"Заказ #{oid} снят с рейса (возвращён в нераспределённые)")
        board = build_dispatch_board(ACTIVE_ORDERS, date_from=str(data.get("date_from") or ""), days=int(data.get("days") or 7))
        return jsonify({"status": "ok", "removed": removed, **board}), 200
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


# ==============================================================================
# МОДЕРАЦИЯ B2B-ПАРТНЁРОВ (ТЗ §4) И ЗАЩИЩЁННОЕ ХРАНИЛИЩЕ МЕДИА (ТЗ §10, §12)
# ==============================================================================
@admin_bp.route("/api/v2/admin/partners", methods=["GET"])
def api_v2_admin_partners_list():
    actor, err = require_admin_user()
    if err:
        return err
    load_ios_users()
    status_filter = str(request.args.get("status") or "").strip().lower()
    partners = []
    for email, rec in IOS_USERS_DB.items():
        if normalize_role(rec.get("role")) != ROLE_PARTNER:
            continue
        appr = get_partner_approval_status(rec)
        if status_filter and appr != status_filter:
            continue
        partners.append({
            "id": str(rec.get("id") or ""), "email": str(rec.get("email") or email),
            "name": str(rec.get("name") or ""), "company": str(rec.get("company") or ""),
            "phone": str(rec.get("phone") or ""), "approvalStatus": appr,
            "registeredAt": str(rec.get("registered_at") or ""),
            "isActive": not bool(rec.get("blocked", False)),
            "rejectionReason": str(rec.get("rejection_reason") or ""),
        })
    partners.sort(key=lambda x: (0 if x["approvalStatus"] == "pending" else 1, x.get("registeredAt", "")))
    return jsonify({"status": "ok", "data": partners}), 200


@admin_bp.route("/api/v2/admin/partners/<user_id>/approve", methods=["POST"])
def api_v2_admin_partner_approve(user_id):
    actor, err = require_admin_user()
    if err:
        return err
    load_ios_users()
    rec, email = _find_user_by_id(user_id)
    if not rec or normalize_role(rec.get("role")) != ROLE_PARTNER:
        return jsonify({"status": "error", "message": "Партнёр не найден"}), 404
    old_status = get_partner_approval_status(rec)
    rec["approval_status"] = "approved"
    rec["blocked"] = False
    rec.pop("rejection_reason", None)
    IOS_USERS_DB[email] = rec
    save_ios_users()
    log_audit_event(str(actor.get("email") or actor.get("id")), "partner_approve", str(user_id), f"Партнёр {rec.get('name')} ({email}) активирован", old_value={"approval_status": old_status}, new_value={"approval_status": "approved"})
    return jsonify({"status": "ok", "data": staff_record_public(rec)}), 200


@admin_bp.route("/api/v2/admin/partners/<user_id>/reject", methods=["POST"])
def api_v2_admin_partner_reject(user_id):
    actor, err = require_admin_user()
    if err:
        return err
    load_ios_users()
    data = request.json or {}
    reason = str(data.get("reason") or "").strip()
    rec, email = _find_user_by_id(user_id)
    if not rec or normalize_role(rec.get("role")) != ROLE_PARTNER:
        return jsonify({"status": "error", "message": "Партнёр не найден"}), 404
    old_status = get_partner_approval_status(rec)
    rec["approval_status"] = "rejected"
    rec["rejection_reason"] = reason
    IOS_USERS_DB[email] = rec
    save_ios_users()
    revoke_all_user_sessions(email)
    log_audit_event(str(actor.get("email") or actor.get("id")), "partner_reject", str(user_id), f"Заявка партнёра {rec.get('name')} ({email}) отклонена", old_value={"approval_status": old_status}, new_value={"approval_status": "rejected"}, reason=reason)
    return jsonify({"status": "ok", "data": staff_record_public(rec)}), 200


@admin_bp.route("/api/v2/media/upload", methods=["POST"])
def api_v2_media_upload():
    actor, err = require_roles(ROLE_ADMIN, ROLE_FOREMAN, ROLE_WAREHOUSE)
    if err:
        return err
    f = request.files.get("file")
    if not f:
        return jsonify({"status": "error", "message": "Прикрепите файл (поле file)"}), 400
    try:
        from media_storage import save_media_file
        meta = save_media_file(
            f.read(), f.filename or "photo.jpg", mime_type=f.mimetype or "",
            uploaded_by=str(actor.get("email") or actor.get("id")),
            order_id=str(request.form.get("order_id") or "").strip(),
            mounting_job_id=str(request.form.get("mounting_job_id") or "").strip(),
            stage=str(request.form.get("stage") or "").strip(),
            comment=str(request.form.get("comment") or "").strip(),
        )
        return jsonify({"status": "ok", "data": meta}), 201
    except ValueError as ve:
        return jsonify({"status": "error", "message": str(ve)}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@admin_bp.route("/api/v2/media/<media_id>", methods=["GET"])
def api_v2_media_download(media_id):
    actor = resolve_authenticated_actor()
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
    from media_storage import read_media_bytes
    ok, meta, data_or_err = read_media_bytes(media_id)
    if not ok:
        return jsonify({"status": "error", "message": str(data_or_err)}), (404 if meta is None else 502)
    role = normalize_role(actor.get("role"))
    if role == ROLE_PARTNER:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    if role == ROLE_FOREMAN:
        actor_ident = str(actor.get("email") or actor.get("id") or "").strip().lower()
        uploaded_by = str(meta.get("uploaded_by") or "").strip().lower()
        ord_id = str(meta.get("order_id") or "").strip()
        allowed_fm = (uploaded_by and uploaded_by == actor_ident)
        if not allowed_fm and ord_id:
            from calc_module import get_active_order
            from ios_auth_helpers import foreman_assigned_to_order
            ord_obj, _ = get_active_order(ord_id)
            if ord_obj and foreman_assigned_to_order(ord_obj, actor):
                allowed_fm = True
        if not allowed_fm:
            return jsonify({"status": "error", "message": "Нет доступа к чужому фотоотчёту"}), 403
    return send_file(_io.BytesIO(data_or_err), mimetype=meta.get("mime_type") or "application/octet-stream", as_attachment=False, download_name=meta.get("filename") or f"{media_id}.bin")


@admin_bp.route("/api/v2/admin/env_roles", methods=["GET"])
def api_v2_admin_env_roles():
    actor, err = require_admin_user()
    if err:
        return err
    from staff_env_roles import get_env_roles_summary
    return jsonify({"status": "ok", "data": get_env_roles_summary()}), 200


@admin_bp.route("/api/v2/admin/foremen", methods=["GET"])
def api_v2_admin_foremen():
    actor, err = require_admin_user()
    if err:
        return err
    load_ios_users()
    from staff_env_roles import list_all_foremen
    return jsonify({"status": "ok", "data": list_all_foremen(IOS_USERS_DB)}), 200
