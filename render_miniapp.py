"""Telegram menu migration and public SDK delivery for the Render frontend."""
import os
from functools import lru_cache
from threading import Thread
from time import sleep

import requests
from flask import Response, redirect

ORIGIN = "https://mishka-kesson-app.onrender.com"
OLD = "https://rkbperovo.duckdns.org/app"
RENDER_MENU = ORIGIN + "/app?v=menu2"
TARGET = "https://mishka.alexeimachnev.workers.dev/app?v=menu2"
SDK = "https://telegram.org/js/telegram-web-app.js"


@lru_cache(maxsize=1)
def sdk_bytes():
    response = requests.get(SDK, timeout=(2, 4), allow_redirects=False)
    if (response.status_code != 200 or "javascript" not in response.headers.get("Content-Type", "").lower()
            or b"web_app_ready" not in response.content or b"Telegram.WebApp" not in response.content):
        raise ValueError("Invalid Telegram SDK response")
    return response.content


def sdk():
    try:
        return Response(sdk_bytes(), mimetype="application/javascript")
    except (ValueError, requests.RequestException):
        return redirect(SDK, 302)


def migrate_menu(token):
    def call(method, **data):
        result = requests.post("https://api.telegram.org/bot" + token + "/" + method,
                               json=data, timeout=(4, 8), allow_redirects=False).json()
        if not result.get("ok"):
            raise ValueError(method)
        return result["result"]

    def current():
        return call("getChatMenuButton").get("web_app", {}).get("url")

    try:
        if call("getMe").get("username") != "mishka_kesson_bot":
            print("[menu] wrong bot, skipped", flush=True)
            return
        before = current()
        if before == TARGET:
            print("[menu] verified Cloudflare menu2", flush=True)
            return
        if before not in (OLD, ORIGIN + "/app", RENDER_MENU):
            print("[menu] custom button unchanged", flush=True)
            return
        print("[menu] previous", "Timeweb" if before == OLD else "Render", flush=True)
        call("setChatMenuButton", menu_button={"type": "web_app", "text": "Оформить заказ",
                                               "web_app": {"url": TARGET}})
        print("[menu] update accepted", flush=True)
        for delay in (2, 20, 90, 210, 300):
            sleep(delay)
            if current() == TARGET:
                print("[menu] verified Cloudflare menu2", flush=True)
                return
        print("[menu] update not yet verified", flush=True)
    except Exception:
        # HTTP exceptions can contain the credential in the request URL.
        print("[menu] Telegram API unavailable", flush=True)


def install(app):
    app.add_url_rule("/telegram-web-app.js", "telegram_sdk", sdk)
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if token and os.getenv("RENDER_SERVICE_ID") == "srv-dbnmp3c9v7es73d6tkjg":
        Thread(target=migrate_menu, args=(token,), daemon=True).start()
