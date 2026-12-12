# -*- coding: utf-8 -*-
"""Маршруты каталога, прайс-листа, импорта/экспорта Excel, снимков отката и Google Sheets."""
import io as _io
import threading
from flask import Blueprint, request, jsonify, send_file

from blueprints.shared import (
    bot,
    TELEGRAM_ACTIVE,
    check_admin_access,
)
from admin_config import (
    OWNER_ADMIN_ID,
    CONFIG_FILE_PATH,
    is_owner_admin,
    get_user_discount_entry,
    get_full_config,
    apply_config_dict,
    save_config_locally,
    sync_config_to_cloud,
    force_pull_config_from_cloud,
)
from ios_auth_helpers import can_edit_catalog
from audit_store import (
    log_audit_event,
    create_catalog_snapshot,
    list_catalog_snapshots,
    load_catalog_snapshot,
)
from excel_catalog import (
    export_catalog_xlsx_bytes,
    preview_excel_import,
    commit_excel_import,
)
from stock_service import get_public_stock_map, bootstrap_stock_from_catalog
from account_linking import expand_linked_identities

catalog_bp = Blueprint("catalog_bp", __name__)


@catalog_bp.route("/api/well_spec", methods=["POST"])
def api_well_spec():
    """Состав и цены сметы скважины/кессона с сервера (единый источник для Mini App)."""
    data = request.json or {}
    try:
        from calc_well import get_well_items

        items = get_well_items(data)
        out = []
        for it in items:
            if float(it.get("qty", 0)) <= 0:
                continue
            out.append({
                "item_key": it.get("item_key"),
                "name": it.get("name"),
                "price": float(it.get("price", 0)),
                "qty": float(it.get("qty", 0)),
                "unit": it.get("unit") or "шт",
            })
        total = round(sum(x["price"] * x["qty"] for x in out), 2)
        return jsonify({"status": "ok", "items": out, "total": total}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@catalog_bp.route("/api/config", methods=["GET"])
def api_get_config():
    user_id = request.args.get("user_id", "")
    email = request.args.get("email", "")
    phone = request.args.get("phone", "")
    client_ver_raw = request.args.get("version", "").strip()
    owner_flag = is_owner_admin(user_id)
    cfg = get_full_config(include_all_discounts=owner_flag)
    cur_ver = int(cfg.get("catalog_version", 1))
    disc_entry = get_user_discount_entry(user_id, email=email, phone=phone)
    personal_mod = float(disc_entry.get("percent", 0.0)) if disc_entry else 0.0
    cat_mods = (disc_entry.get("cat_modifiers") or {}) if disc_entry else {}
    linked = expand_linked_identities(user_id=str(user_id), email=str(email), phone=str(phone))
    stock_map = get_public_stock_map()

    # Экономия LTE-трафика: если клиент уже закэшировал текущую версию каталога и он не владелец
    try:
        if client_ver_raw and not owner_flag and int(client_ver_raw) == cur_ver:
            return jsonify({
                "status": "ok",
                "not_modified": True,
                "is_owner": False,
                "owner_id": OWNER_ADMIN_ID,
                "personal_modifier": personal_mod,
                "cat_modifiers": cat_mods,
                "catalog_version": cur_ver,
                "stock_map": stock_map,
                "linked": linked,
            }), 200
    except ValueError:
        pass

    return jsonify({
        "status": "ok",
        "not_modified": False,
        "is_owner": owner_flag,
        "owner_id": OWNER_ADMIN_ID,
        "personal_modifier": personal_mod,
        "cat_modifiers": cat_mods,
        "catalog_version": cur_ver,
        "stock_map": stock_map,
        "linked": linked,
        "config": cfg,
    }), 200


@catalog_bp.route("/api/admin/save_config", methods=["POST"])
def api_admin_save_config():
    try:
        data = request.json or {}
        user_id = data.get("user_id")
        init_data = data.get("init_data", "")
        staff_role = str(data.get("role", "")).strip().lower()
        if not (is_owner_admin(user_id, init_data) or can_edit_catalog(staff_role, user_id)):
            return jsonify({"status": "error", "message": "Доступ запрещён! Только для владельца / admin."}), 403

        new_cfg = data.get("config") or {}
        create_catalog_snapshot(get_full_config(include_all_discounts=True), reason="Ручное сохранение из веб-админки", actor=str(user_id))
        apply_config_dict(new_cfg)
        saved_cfg = save_config_locally()
        bootstrap_stock_from_catalog(saved_cfg)
        sync_config_to_cloud(saved_cfg)
        log_audit_event(str(user_id), "admin_save_config", "catalog", "Обновление конфигурации через веб-админку")

        if data.get("send_backup", True) and TELEGRAM_ACTIVE:
            def _send_backup():
                try:
                    with open(CONFIG_FILE_PATH, "rb") as doc_file:
                        bot.send_document(
                            OWNER_ADMIN_ID,
                            doc_file,
                            caption="💾 <b>Резервная копия базы цен и настроек бота (catalog_config.json)</b>\n"
                                    "<i>Изменения сохранены на сервере и синхронизированы. Вы можете в любой момент восстановить эту версию, просто отправив этот файл обратно боту.</i>",
                            parse_mode="HTML",
                        )
                except Exception as b_err:
                    print(f"[BACKUP SEND ERR] {b_err}")
            threading.Thread(target=_send_backup, daemon=True).start()

        return jsonify({"status": "ok", "config": saved_cfg}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@catalog_bp.route("/api/admin/catalog/export.xlsx", methods=["GET"])
def api_admin_export_excel():
    ok, _ = check_admin_access()
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    xlsx_bytes = export_catalog_xlsx_bytes()
    return send_file(
        _io.BytesIO(xlsx_bytes),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="mishka_price_template.xlsx",
    )


@catalog_bp.route("/api/admin/catalog/import/preview", methods=["POST"])
def api_admin_import_excel_preview():
    form_data = request.form.to_dict() if request.form else (request.json or {})
    ok, _ = check_admin_access(form_data)
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    f = request.files.get("file")
    if not f:
        return jsonify({"status": "error", "message": "Прикрепите .xlsx файл"}), 400
    res = preview_excel_import(f.read(), filename=f.filename or "price.xlsx")
    return jsonify(res), 200 if res.get("status") == "ok" else 400


@catalog_bp.route("/api/admin/catalog/import/commit", methods=["POST"])
def api_admin_import_excel_commit():
    data = request.json or {}
    ok, actor_id = check_admin_access(data)
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    token = str(data.get("preview_token") or "").strip()
    res = commit_excel_import(token, actor=actor_id)
    if res.get("status") != "ok":
        return jsonify(res), 400
    if TELEGRAM_ACTIVE:
        def _send_bkp():
            try:
                with open(CONFIG_FILE_PATH, "rb") as doc_f:
                    bot.send_document(
                        OWNER_ADMIN_ID,
                        doc_f,
                        caption=f"📊 <b>Прайс обновлён из Excel</b>\n{res['summary']}\nСнимок для отката: <code>{res['snapshot']['snapshot_id']}</code>",
                        parse_mode="HTML",
                    )
            except Exception as err:
                print(f"[EXCEL BACKUP TG ERR] {err}")
        threading.Thread(target=_send_bkp, daemon=True).start()
    return jsonify(res), 200


@catalog_bp.route("/api/admin/catalog/snapshots", methods=["GET"])
def api_admin_catalog_snapshots():
    ok, _ = check_admin_access()
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    return jsonify({"status": "ok", "snapshots": list_catalog_snapshots()}), 200


@catalog_bp.route("/api/admin/catalog/rollback", methods=["POST"])
def api_admin_catalog_rollback():
    data = request.json or {}
    ok, actor_id = check_admin_access(data)
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    snap_id = str(data.get("snapshot_id") or "").strip()
    snap = load_catalog_snapshot(snap_id)
    if not snap:
        return jsonify({"status": "error", "message": "Снимок каталога не найден"}), 404
    create_catalog_snapshot(get_full_config(include_all_discounts=True), reason=f"До отката на {snap_id}", actor=actor_id)
    apply_config_dict(snap["config"], prune_missing=True)
    saved_cfg = save_config_locally()
    sync_config_to_cloud(saved_cfg)
    log_audit_event(actor_id, "catalog_rollback", snap_id, f"Откат каталога на снимок {snap_id} ({snap.get('created_at', '')})")
    return jsonify({"status": "ok", "config": saved_cfg, "restored_from": snap_id}), 200


@catalog_bp.route("/api/admin/catalog/sync_cloud", methods=["POST"])
def api_admin_sync_cloud():
    data = request.json or {}
    ok, actor_id = check_admin_access(data)
    if not ok:
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    direction = str(data.get("direction") or "push").strip().lower()
    if direction == "pull":
        create_catalog_snapshot(get_full_config(include_all_discounts=True), reason="До загрузки из Google Sheets", actor=actor_id)
        pulled, msg = force_pull_config_from_cloud()
        if not pulled:
            return jsonify({"status": "error", "message": msg}), 400
        log_audit_event(actor_id, "cloud_pull", "google_sheets", msg)
        return jsonify({"status": "ok", "message": msg, "config": get_full_config(include_all_discounts=True)}), 200
    saved_cfg = save_config_locally()
    sync_config_to_cloud(saved_cfg)
    log_audit_event(actor_id, "cloud_push", "google_sheets", "Принудительная выгрузка конфигурации в Google Таблицу")
    return jsonify({"status": "ok", "message": "Конфигурация отправлена в Google Таблицу"}), 200
