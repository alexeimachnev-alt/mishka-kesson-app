# -*- coding: utf-8 -*-
"""Главная точка входа сервера ПК «МИШКА» (REST API для Android/iOS + опционально Telegram)."""
import os
import hmac
import time
import threading
import requests
from flask import Flask, request
from werkzeug.middleware.proxy_fix import ProxyFix
# Imports below may initialize SQLite. Verify the existing volume first.
_startup = None
if os.getenv("MISHKA_SHARED_DB") == "1":
    import fcntl
    from render_storage import check_paths, prepare
    _root, _database = check_paths()
    _writer = (_root / ".mishka-writer.lock").open("a")
    fcntl.flock(_writer, fcntl.LOCK_EX | fcntl.LOCK_NB)
    _startup = prepare()

from storage_utils import get_public_base_url

from db_layer import init_db_and_migrate
from admin_config import load_config_on_startup
from calc_module import ADMIN_CHAT_IDS
from blueprints import register_all_blueprints
from blueprints.shared import bot, BOT_TOKEN, TELEGRAM_ACTIVE, _env_flag, sync_builtin_staff_to_ios_db
from retention_worker import start_retention_background_worker
from db_backup import start_db_backup_worker

if TELEGRAM_ACTIVE:
    import telebot
    import bot_handlers  # noqa: F401

app = Flask(__name__, template_folder="templates", static_folder="static", static_url_path="/static")
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 86400
register_all_blueprints(app)


@app.after_request
def _add_mobile_cors_headers(resp):
    if request.path.startswith("/api/"):
        resp.headers.setdefault("Access-Control-Allow-Origin", "*")
        resp.headers.setdefault("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        resp.headers.setdefault(
            "Access-Control-Allow-Headers",
            "Authorization, Content-Type, Idempotency-Key, X-Telegram-Init-Data",
        )
    return resp

if TELEGRAM_ACTIVE and BOT_TOKEN:
    hook_secret = os.getenv("MISHKA_WEBHOOK_SECRET", "")
    hook_path = "/telegram/updates" if hook_secret else f"/webhook/{BOT_TOKEN}"

    @app.route(hook_path, methods=["POST"])
    def telegram_webhook():
        if hook_secret and not hmac.compare_digest(
                request.headers.get("X-Telegram-Bot-Api-Secret-Token", "").encode(), hook_secret.encode()):
            return "Forbidden", 403
        ct = (request.headers.get("content-type") or "").lower()
        if request.is_json or "application/json" in ct:
            try:
                update = telebot.types.Update.de_json(request.get_data().decode("utf-8"))
                bot.process_new_updates([update])
                return "OK", 200
            except Exception as e:
                print(f"[TG WEBHOOK ERR] {type(e).__name__}")
                return "OK", 200
        return "Forbidden", 403


def setup_bot_mode():
    if not TELEGRAM_ACTIVE:
        return
    render_url = get_public_base_url(default="")
    use_webhook = os.getenv("USE_WEBHOOK", "true").lower() == "true"
    if render_url and use_webhook:
        # Replace the webhook directly, keeping queued updates during cutover.
        while True:
            try:
                if bot.set_webhook(url=render_url + hook_path, secret_token=hook_secret or None,
                                   drop_pending_updates=False):
                    print("Webhook успешно установлен!")
                    return
            except Exception as exc:
                print(f"[TG] Не удалось установить вебхук ({type(exc).__name__})")
            time.sleep(30)
    print(f"Запуск Telegram Polling... Администраторы: {ADMIN_CHAT_IDS}")
    try:
        bot.remove_webhook()
        time.sleep(1)
    except Exception:
        pass
    while True:
        try:
            bot.polling(none_stop=True, interval=2, timeout=20)
        except Exception as e:
            print(f"Сбой polling: {e}. Перезапуск через 5 сек...")
            time.sleep(5)


def keep_alive_ping():
    time.sleep(30)
    ping_url = f"{get_public_base_url()}/health"
    while True:
        try:
            requests.get(ping_url, timeout=15)
        except Exception:
            pass
        time.sleep(420)


init_db_and_migrate()
load_config_on_startup()
sync_builtin_staff_to_ios_db()
if _startup:
    from calc_module import ACTIVE_ORDERS
    _startup.verify(ACTIVE_ORDERS)
    del _startup
start_retention_background_worker()
start_db_backup_worker()

if TELEGRAM_ACTIVE:
    if not _env_flag("MISHKA_MANUAL_WEBHOOK"):
        threading.Thread(target=setup_bot_mode, daemon=True).start()
else:
    print("[CORE] Telegram-адаптер отключён — сервер запущен в автономном режиме (Android / REST API).")

if not _env_flag("DISABLE_KEEPALIVE"):
    threading.Thread(target=keep_alive_ping, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
