# -*- coding: utf-8 -*-
"""Базовые маршруты healthcheck и раздачи Telegram Mini App с версионированием статики для LTE."""
import hashlib
import os
from flask import Blueprint, jsonify, render_template, make_response
from calc_module import ADMIN_CHAT_IDS
from constants import WAREHOUSE_BASELINE_REVISION
from db_backup import get_db_health_metrics

core_bp = Blueprint("core_bp", __name__)


def _compute_asset_version() -> str:
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    h = hashlib.sha1()
    for rel in ("static/css/app.css", "static/js/app_bundle.js", "templates/app.html"):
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
        "warehouse_baseline_revision": WAREHOUSE_BASELINE_REVISION,
        "well_spec_api": True,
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
