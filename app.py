# -*- coding: utf-8 -*-
"""
Главная точка входа сервера ПК «МИШКА» (Telegram Bot + Mini App + REST API для iOS и Android).
Архитектура декомпозирована на модульные Flask Blueprints (blueprints/) и слой SQLite WAL (db_layer.py).
"""
import os
import time
import threading
import requests
from flask import Flask, request
import telebot

from db_layer import init_db_and_migrate
from admin_config import load_config_on_startup
from calc_module import ADMIN_CHAT_IDS
from blueprints import register_all_blueprints
from blueprints.shared import (
    bot,
    BOT_TOKEN,
    TELEGRAM_ACTIVE,
    _env_flag,
    sync_builtin_staff_to_ios_db,
)
import bot_handlers  # noqa: F401
from retention_worker import start_retention_background_worker
from db_backup import start_db_backup_worker

app = Flask(__name__, template_folder="templates", static_folder="static", static_url_path="/static")
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 86400
register_all_blueprints(app)


@app.route(f"/webhook/{BOT_TOKEN}", methods=["POST"])
def telegram_webhook():
    ct = (request.headers.get("content-type") or "").lower()
    if request.is_json or "application/json" in ct:
        try:
            json_string = request.get_data().decode("utf-8")
            update = telebot.types.Update.de_json(json_string)
            bot.process_new_updates([update])
            return "OK", 200
        except Exception as e:
            print(f"[TG WEBHOOK ERR] {e}")
            return "OK", 200
    return "Forbidden", 403


def setup_bot_mode():
    render_url = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")
    use_webhook = os.getenv("USE_WEBHOOK", "true").lower() == "true"

    if render_url and use_webhook:
        webhook_url = f"{render_url}/webhook/{BOT_TOKEN}"
        print(f"Установка Telegram Webhook: {render_url}/webhook/***")
        try:
            bot.remove_webhook()
            time.sleep(0.5)
            bot.set_webhook(url=webhook_url, drop_pending_updates=True)
            print("Webhook успешно установлен! Ошибка 409 Conflict полностью исключена.")
            return
        except Exception as e:
            print(f"Ошибка установки вебхука, переключаемся на polling: {e}")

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
    render_url = os.getenv("RENDER_EXTERNAL_URL", "https://mishka-kesson-app.onrender.com").rstrip("/")
    ping_url = f"{render_url}/health"
    while True:
        try:
            requests.get(ping_url, timeout=15)
        except Exception:
            pass
        time.sleep(420)


init_db_and_migrate()
load_config_on_startup()
sync_builtin_staff_to_ios_db()
start_retention_background_worker()
start_db_backup_worker()

if TELEGRAM_ACTIVE:
    threading.Thread(target=setup_bot_mode, daemon=True).start()
if not _env_flag("DISABLE_KEEPALIVE"):
    threading.Thread(target=keep_alive_ping, daemon=True).start()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
