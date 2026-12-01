# -*- coding: utf-8 -*-
"""Базовые маршруты healthcheck и раздачи Telegram Mini App."""
from flask import Blueprint, jsonify, render_template, make_response
from calc_module import ADMIN_CHAT_IDS

core_bp = Blueprint("core_bp", __name__)


@core_bp.route("/")
@core_bp.route("/health")
def health_check():
    from brevo_mail import brevo_auth_ok, brevo_configured, brevo_public_diagnostics, delivery_configured
    mode = "brevo" if brevo_configured() else ("smtp" if delivery_configured() else "off")
    brevo_ok = brevo_auth_ok(force=True) if brevo_configured() else None
    payload = {
        "status": "ok",
        "service": "Mishka Warehouse",
        "admins": ADMIN_CHAT_IDS,
        "email_delivery": mode,
        "brevo_auth_ok": brevo_ok,
        "ios_api_version": 2,
        "storage_engine": "sqlite_wal",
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
    resp = make_response(render_template("app.html"))
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    return resp
