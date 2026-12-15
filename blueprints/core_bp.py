# -*- coding: utf-8 -*-
"""Базовые маршруты healthcheck и раздачи Telegram Mini App с версионированием статики для LTE."""
import hashlib
import os
from flask import Blueprint, jsonify, render_template, make_response
from calc_module import ADMIN_CHAT_IDS
from constants import WAREHOUSE_BASELINE_REVISION
from db_backup import get_db_health_metrics
from storage_utils import get_public_base_url

core_bp = Blueprint("core_bp", __name__)


def _compute_asset_version() -> str:
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    h = hashlib.sha1()
    for rel in ("static/css/app.css", "static/js/app_bundle.js", "templates/app.html", "templates/staff.html", "templates/desktop.html", "static/css/desktop.css", "static/js/desk/desktop.js"):
        p = os.path.join(root_dir, rel)
        if os.path.isfile(p):
            with open(p, "rb") as f:
                h.update(f.read())
    return h.hexdigest()[:10] or "v4"


ASSET_VERSION = _compute_asset_version()


@core_bp.route("/")
@core_bp.route("/health")
def health_check():
    from brevo_mail import brevo_auth_ok, brevo_configured, brevo_public_diagnostics, delivery_configured
    mode = "brevo" if brevo_configured() else ("smtp" if delivery_configured() else "off")
    brevo_ok = brevo_auth_ok(force=True) if brevo_configured() else None
    db_metrics = get_db_health_metrics()
    payload = {
        "status": "ok" if db_metrics.get("db_ok", True) else "degraded",
        "service": "Mishka Warehouse",
        "admins": ADMIN_CHAT_IDS,
        "email_delivery": mode,
        "brevo_auth_ok": brevo_ok,
        "ios_api_version": 2,
        "storage_engine": "sqlite_wal",
        "asset_version": ASSET_VERSION,
        "public_base_url": get_public_base_url(),
        "desktop_url": "/desk",
        **db_metrics,
    }
    if brevo_configured() and brevo_ok is False:
        payload["brevo_setup_hint"] = brevo_public_diagnostics()
    try:
        from ios_push import apns_configured, fcm_configured
        payload["apns_configured"] = apns_configured()
        payload["fcm_configured"] = fcm_configured()
    except Exception:
        payload["apns_configured"] = False
        payload["fcm_configured"] = False
    try:
        from blueprints.shared import bot, TELEGRAM_ACTIVE, IOS_API_ONLY
        payload["telegram_active"] = TELEGRAM_ACTIVE
        payload["ios_api_only"] = IOS_API_ONLY
        if TELEGRAM_ACTIVE:
            wh = bot.get_webhook_info()
            payload["telegram_webhook"] = {
                "url_set": bool(getattr(wh, "url", "")),
                "url_host": (getattr(wh, "url", "") or "").split("/webhook/")[0],
                "pending_update_count": getattr(wh, "pending_update_count", 0),
                "last_error_message": getattr(wh, "last_error_message", None),
            }
    except Exception as tg_diag_err:
        payload["telegram_webhook_error"] = str(tg_diag_err)
    return jsonify(payload), 200


@core_bp.route("/app")
@core_bp.route("/webapp")
@core_bp.route("/app.html")
def serve_webapp():
    resp = make_response(render_template(
        "app.html",
        asset_version=ASSET_VERSION,
        bundle_spec_revision=WAREHOUSE_BASELINE_REVISION,
    ))
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    resp.headers["Pragma"] = "no-cache"
    return resp


@core_bp.route("/staff")
@core_bp.route("/staff.html")
def serve_staff_cabinet():
    resp = make_response(render_template(
        "staff.html",
        asset_version=ASSET_VERSION,
        bundle_spec_revision=WAREHOUSE_BASELINE_REVISION,
    ))
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    resp.headers["Pragma"] = "no-cache"
    return resp


@core_bp.route("/manifest.json")
def serve_pwa_manifest():
    from flask import send_from_directory
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    resp = make_response(send_from_directory(os.path.join(root_dir, "static"), "manifest.json"))
    resp.headers["Content-Type"] = "application/manifest+json; charset=utf-8"
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@core_bp.route("/sw.js")
def serve_pwa_sw():
    from flask import send_from_directory
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    resp = make_response(send_from_directory(os.path.join(root_dir, "static"), "sw.js"))
    resp.headers["Content-Type"] = "application/javascript; charset=utf-8"
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@core_bp.route("/api/v2/bootstrap", methods=["GET"])
@core_bp.route("/api/mobile/bootstrap", methods=["GET"])
@core_bp.route("/api/android/bootstrap", methods=["GET"])
def api_v2_mobile_bootstrap():
    """Единая точка старта для Android (Kotlin) / iOS / PWA: профиль, права, версии и фичи."""
    from blueprints.shared import resolve_authenticated_actor, TELEGRAM_ACTIVE
    from ios_auth_helpers import user_payload_from_record
    from admin_config import CATALOG_VERSION
    try:
        from ios_push import apns_configured, fcm_configured
        push_info = {"apns": apns_configured(), "fcm": fcm_configured()}
    except Exception:
        push_info = {"apns": False, "fcm": False}

    actor = resolve_authenticated_actor()
    actor_dto = None
    if actor and not actor.get("blocked"):
        actor_dto = user_payload_from_record(actor)
        actor_dto.pop("token", None)

    return jsonify({
        "status": "ok",
        "api_version": 5,
        "asset_version": ASSET_VERSION,
        "bundle_spec_revision": WAREHOUSE_BASELINE_REVISION,
        "catalog_version": CATALOG_VERSION,
        "telegram_active": TELEGRAM_ACTIVE,
        "push": push_info,
        "actor": actor_dto,
        "features": {
            "roles": ["admin", "warehouse", "foreman", "partner"],
            "admin_can_order_as_client": True,
            "mounting_card_excel": True,
            "mounting_card_pdf": True,
            "photo_report_stages": 5,
            "cash_report_flow": True,
            "idempotency_key": True,
            "brevo_email_otp_digits": 6,
            "theme": "apple_tesla_dark",
        },
        "endpoints": {
            "auth_me": "/api/auth/me",
            "auth_login": "/api/auth/login",
            "auth_send_otp": "/api/auth/send_email_code",
            "auth_verify_otp": "/api/auth/verify_email_code",
            "orders": "/api/android/orders",
            "create_order": "/api/android/create_order",
            "mounting_card": "/api/v2/orders/{order_id}/mounting_card",
            "mounting_card_xlsx": "/api/v2/orders/{order_id}/mounting_card.xlsx",
            "mounting_card_pdf": "/api/v2/orders/{order_id}/mounting_card.pdf",
            "mounting_card_download_link": "/api/v2/orders/{order_id}/mounting_card/download_link",
            "assign_foreman": "/api/v2/orders/{order_id}/assign_foreman",
            "order_photos": "/api/v2/orders/{order_id}/photos",
            "cash_report": "/api/v2/orders/{order_id}/cash_report",
            "media_upload": "/api/v2/media/upload",
            "register_device": "/api/android/register_device",
            "desktop": "/desk",
        },
    }), 200
