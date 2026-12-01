# -*- coding: utf-8 -*-
"""Базовые маршруты healthcheck и раздачи Telegram Mini App с версионированием статики для LTE."""
import hashlib
import os
from flask import Blueprint, jsonify, render_template, make_response
from calc_module import ADMIN_CHAT_IDS
from db_backup import get_db_health_metrics

core_bp = Blueprint("core_bp", __name__)


def _compute_asset_version() -> str:
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    h = hashlib.sha1()
    for rel in ("static/css/app.css", "static/js/app_bundle.js"):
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
    return jsonify(payload), 200


@core_bp.route("/app")
@core_bp.route("/webapp")
@core_bp.route("/app.html")
def serve_webapp():
    resp = make_response(render_template("app.html", asset_version=ASSET_VERSION))
    resp.headers["Cache-Control"] = "no-cache, must-revalidate"
    return resp
