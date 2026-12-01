# -*- coding: utf-8 -*-
"""
Горячий онлайн-бэкап SQLite (mishka.db) через sqlite3.Connection.backup().
- Не блокирует работу сервера и не повреждает транзакции в WAL-режиме.
- Упаковывает снимок БД и catalog_config.json в .zip архив в /app/data/db_backups/.
- Хранит последние 14 копий (авторотация) и отправляет суточный бэкап владельцу в Telegram.
"""
import datetime
import os
import sqlite3
import tempfile
import threading
import time
import zipfile
import requests

from storage_utils import get_data_dir
from db_layer import DB_PATH, init_db_and_migrate

BACKUPS_DIR = os.path.join(get_data_dir(), "db_backups")
MAX_DB_BACKUPS = int(os.getenv("MAX_DB_BACKUPS", "14"))
BACKUP_INTERVAL_SECONDS = int(os.getenv("DB_BACKUP_INTERVAL_HOURS", "24")) * 3600
LAST_BACKUP_AT = ""


def create_hot_db_backup(*, reason: str = "scheduled", send_to_telegram: bool = True) -> dict:
    """Создаёт горячий онлайн-бэкап SQLite БД, сжимает в ZIP и при необходимости отправляет в Telegram."""
    global LAST_BACKUP_AT
    init_db_and_migrate()
    os.makedirs(BACKUPS_DIR, exist_ok=True)

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_filename = f"mishka_db_backup_{stamp}.zip"
    zip_path = os.path.join(BACKUPS_DIR, zip_filename)

    tmp_db_fd, tmp_db_path = tempfile.mkstemp(prefix="mishka_snap_", suffix=".db")
    os.close(tmp_db_fd)

    orders_cnt = 0
    users_cnt = 0
    stock_cnt = 0
    try:
        src_conn = sqlite3.connect(DB_PATH, timeout=20.0)
        dst_conn = sqlite3.connect(tmp_db_path)
        try:
            src_conn.backup(dst_conn)
            dst_conn.commit()
            try:
                orders_cnt = src_conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
                users_cnt = src_conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
                stock_cnt = src_conn.execute("SELECT COUNT(*) FROM stock_items").fetchone()[0]
            except Exception:
                pass
        finally:
            dst_conn.close()
            src_conn.close()

        cfg_path = os.path.join(get_data_dir(), "catalog_config.json")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.write(tmp_db_path, "mishka.db")
            if os.path.isfile(cfg_path):
                zf.write(cfg_path, "catalog_config.json")
    finally:
        if os.path.exists(tmp_db_path):
            try:
                os.remove(tmp_db_path)
            except Exception:
                pass

    # Ротация старых архивов
    try:
        files = sorted(
            [os.path.join(BACKUPS_DIR, fn) for fn in os.listdir(BACKUPS_DIR) if fn.endswith(".zip")],
            key=lambda p: os.path.getmtime(p),
            reverse=True,
        )
        for old_p in files[MAX_DB_BACKUPS:]:
            try:
                os.remove(old_p)
            except Exception:
                pass
    except Exception:
        pass

    size_kb = round(os.path.getsize(zip_path) / 1024.0, 1)
    created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    LAST_BACKUP_AT = created_at

    tg_sent = False
    if send_to_telegram:
        bot_token = (os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("BOT_TOKEN") or "").strip()
        owner_id = (os.getenv("ADMIN_CHAT_ID") or "551209811").strip()
        if bot_token and not bot_token.startswith("0:") and owner_id.isdigit():
            caption = (
                f"🗄 <b>Горячий бэкап базы данных ПК «МИШКА»</b>\n"
                f"• Причина: <i>{reason}</i>\n"
                f"• Заказов в БД: <b>{orders_cnt}</b> | Пользователей: <b>{users_cnt}</b> | Позиций склада: <b>{stock_cnt}</b>\n"
                f"• Размер архива: <b>{size_kb} КБ</b>"
            )
            try:
                with open(zip_path, "rb") as f_doc:
                    resp = requests.post(
                        f"https://api.telegram.org/bot{bot_token}/sendDocument",
                        data={"chat_id": int(owner_id), "caption": caption, "parse_mode": "HTML"},
                        files={"document": (zip_filename, f_doc, "application/zip")},
                        timeout=20,
                    )
                    tg_sent = resp.status_code == 200
            except Exception as e:
                print(f"[DB BACKUP TG SEND ERR] {e}")

    return {
        "filename": zip_filename,
        "path": zip_path,
        "size_kb": size_kb,
        "created_at": created_at,
        "orders_count": orders_cnt,
        "users_count": users_cnt,
        "stock_count": stock_cnt,
        "telegram_sent": tg_sent,
    }


def list_db_backups() -> list:
    if not os.path.isdir(BACKUPS_DIR):
        return []
    out = []
    try:
        files = sorted(
            [os.path.join(BACKUPS_DIR, fn) for fn in os.listdir(BACKUPS_DIR) if fn.endswith(".zip")],
            key=lambda p: os.path.getmtime(p),
            reverse=True,
        )
        for p in files[:MAX_DB_BACKUPS]:
            st = os.stat(p)
            out.append({
                "filename": os.path.basename(p),
                "size_kb": round(st.st_size / 1024.0, 1),
                "created_at": datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            })
    except Exception:
        pass
    return out


def get_db_health_metrics() -> dict:
    init_db_and_migrate()
    metrics = {
        "db_ok": False,
        "db_size_kb": 0.0,
        "orders_count": 0,
        "users_count": 0,
        "last_backup_at": LAST_BACKUP_AT or None,
    }
    try:
        if os.path.isfile(DB_PATH):
            metrics["db_size_kb"] = round(os.path.getsize(DB_PATH) / 1024.0, 1)
        conn = sqlite3.connect(DB_PATH, timeout=5.0)
        try:
            conn.execute("SELECT 1").fetchone()
            metrics["db_ok"] = True
            metrics["orders_count"] = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
            metrics["users_count"] = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        finally:
            conn.close()
        if not metrics["last_backup_at"]:
            bkps = list_db_backups()
            if bkps:
                metrics["last_backup_at"] = bkps[0]["created_at"]
    except Exception as e:
        metrics["db_error"] = str(e)
    return metrics


def start_db_backup_worker():
    if os.getenv("DISABLE_DB_BACKUP", "0").strip().lower() in ("1", "true", "yes"):
        return

    def _loop():
        # Первый бэкап через 10 минут после старта, если свежих бэкапов (< 12 ч) ещё нет
        time.sleep(600)
        while True:
            try:
                should_run = True
                if os.path.isdir(BACKUPS_DIR):
                    zips = [os.path.join(BACKUPS_DIR, fn) for fn in os.listdir(BACKUPS_DIR) if fn.endswith(".zip")]
                    if zips:
                        newest_age = time.time() - max(os.path.getmtime(p) for p in zips)
                        if newest_age < max(3600, BACKUP_INTERVAL_SECONDS - 1800):
                            should_run = False
                if should_run:
                    create_hot_db_backup(reason="Ежедневный автобэкап", send_to_telegram=True)
            except Exception as e:
                print(f"[DB BACKUP WORKER ERR] {e}")
            time.sleep(3600)

    threading.Thread(target=_loop, daemon=True).start()
