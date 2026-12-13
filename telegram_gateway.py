# -*- coding: utf-8 -*-
"""
Опциональный шлюз Telegram для ПК «МИШКА».
Бизнес-ядро (заказы, авторизация, склад, монтажи, медиа) НЕ зависит от Telegram:
при отсутствии TELEGRAM_BOT_TOKEN или при TELEGRAM_DISABLED=1 все вызовы
безопасно возвращают (False, None) без падения сервера.
"""
from __future__ import annotations

import io
import os
from typing import Any, Optional

import requests


def _env_flag(name: str) -> bool:
    return os.getenv(name, "0").strip().lower() in ("1", "true", "yes", "on")


def get_bot_token() -> str:
    if _env_flag("TELEGRAM_DISABLED") or _env_flag("IOS_API_ONLY"):
        return ""
    return (os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("BOT_TOKEN") or "").strip().strip("'\"")


def is_telegram_enabled() -> bool:
    return bool(get_bot_token())


def _get_bot():
    if not is_telegram_enabled():
        return None
    try:
        from blueprints.shared import bot, TELEGRAM_ACTIVE
        return bot if TELEGRAM_ACTIVE else None
    except Exception:
        return None


def send_message(chat_id: Any, text: str, *, parse_mode: str = "HTML", reply_markup: Any = None) -> Optional[Any]:
    bot = _get_bot()
    if not bot or not chat_id:
        return None
    try:
        cid = int(str(chat_id).strip())
        if cid == 0:
            return None
        return bot.send_message(cid, text, parse_mode=parse_mode, reply_markup=reply_markup)
    except Exception as e:
        print(f"[TG GATEWAY send_message WARN] chat={chat_id}: {e}")
        return None


def send_document(chat_id: Any, file_obj: Any, *, caption: str = "", parse_mode: str = "HTML") -> Optional[Any]:
    bot = _get_bot()
    if not bot or not chat_id:
        return None
    try:
        cid = int(str(chat_id).strip())
        if cid == 0:
            return None
        return bot.send_document(cid, file_obj, caption=caption, parse_mode=parse_mode)
    except Exception as e:
        print(f"[TG GATEWAY send_document WARN] chat={chat_id}: {e}")
        return None


def upload_file_to_telegram(data: bytes, filename: str, *, caption: str = "", chat_id: Any = None) -> tuple[bool, str]:
    bot = _get_bot()
    if not bot:
        return False, "Telegram-бот отключён или не настроен"
    target_chat = chat_id or os.getenv("TELEGRAM_MEDIA_CHAT_ID") or os.getenv("ADMIN_CHAT_ID") or "551209811"
    try:
        cid = int(str(target_chat).strip())
        buf = io.BytesIO(data)
        buf.name = filename or "upload.bin"
        msg = bot.send_document(cid, buf, caption=caption[:1000] if caption else None)
        doc = getattr(msg, "document", None)
        if doc and getattr(doc, "file_id", None):
            return True, str(doc.file_id)
        photos = getattr(msg, "photo", None)
        if photos:
            return True, str(photos[-1].file_id)
        return False, "Telegram не вернул file_id"
    except Exception as e:
        return False, f"Ошибка загрузки в Telegram: {e}"


def download_file_from_telegram(file_id: str) -> tuple[bool, bytes | str]:
    token = get_bot_token()
    if not token:
        return False, "Telegram-бот не настроен на сервере"
    try:
        r1 = requests.get(
            f"https://api.telegram.org/bot{token}/getFile",
            params={"file_id": file_id},
            timeout=15,
        )
        r1.raise_for_status()
        payload = r1.json()
        file_path = (payload.get("result") or {}).get("file_path")
        if not file_path:
            return False, "Файл не найден в Telegram"
        r2 = requests.get(f"https://api.telegram.org/file/bot{token}/{file_path}", timeout=25)
        r2.raise_for_status()
        return True, r2.content
    except Exception as e:
        return False, f"Ошибка скачивания из Telegram: {e}"
