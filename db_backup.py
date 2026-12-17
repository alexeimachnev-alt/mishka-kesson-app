# -*- coding: utf-8 -*-
"""
Горячий онлайн-бэкап SQLite (mishka.db) через sqlite3.Connection.backup().
- Не блокирует работу сервера и не повреждает транзакции в WAL-режиме.
- Автоматический бэкап запускается СТРОГО 1 раз в сутки в 23:00 по Москве (UTC+3), не более.
- Защищён от повторной отправки при рестартах контейнера (фиксирует дату последнего бэкапа по МСК).
- Упаковывает снимок БД и catalog_config.json в .zip архив в /app/data/db_backups/ и хранит последние 14 копий.
"""
import datetime
import json
import os
import sqlite3
import tempfile
import threading
import time
import zipfile
import requests

from storage_utils import get_data_dir, atomic_write_json, read_json_safe
from db_layer import DB_PATH, init_db_and_migrate

MSK_TZ = datetime.timezone(datetime.timedelta(hours=3))
BACKUPS_DIR = os.path.join(get_data_dir(), "db_backups")
STATE_FILE_PATH = os.path.join(BACKUPS_DIR, "backup_schedule_state.json")
MAX_DB_BACKUPS = int(os.getenv("MAX_DB_BACKUPS", "14"))
BACKUP_HOUR_MSK = int(os.getenv("DB_BACKUP_HOUR_MSK", "23"))
BACKUP_MINUTE_MSK = int(os.getenv("DB_BACKUP_MINUTE_MSK", "0"))

LAST_BACKUP_AT = ""
_BACKUP_LOCK = threading.RLock()
_WORKER_STARTED = False


def now_msk() -> datetime.datetime:
    return datetime.datetime.now(MSK_TZ)


def _today_msk_str(dt: datetime.datetime = None) -> str:
    cur = dt or now_msk()
    return cur.strftime("%Y-%m-%d")


def _get_last_scheduled_date_msk() -> str:
    state = read_json_safe(STATE_FILE_PATH, {})
    if isinstance(state, dict):
        saved = str(state.get("last_scheduled_date_msk") or "").strip()
        if saved:
            return saved
    # Фоллбэк: проверяем, есть ли уже сегодняшний плановый архив на диске
    today_compact = now_msk().strftime("%Y%m%d")
    if os.path.isdir(BACKUPS_DIR):
        for fn in os.listdir(BACKUPS_DIR):
            if fn.startswith(f"mishka_db_backup_{today_compact}_23") and fn.endswith(".zip"):
                return _today_msk_str()
    return ""


def _mark_scheduled_date_msk(date_str: str):
    os.makedirs(BACKUPS_DIR, exist_ok=True)
    atomic_write_json(
        STATE_FILE_PATH,
        {
            "last_scheduled_date_msk": date_str,
            "updated_at_msk": now_msk().strftime("%Y-%m-%d %H:%M:%S МСК"),
        },
    )


def compute_next_backup_msk(ref_dt: datetime.datetime = None, last_done_date: str = None) -> datetime.datetime:
    """
    Вычисляет точную следующую дату и время автобэкапа (23:00:00 МСК).
    Если сегодня в 23:00 уже прошло или сегодняшний бэкап уже сделан — переносит на завтра 23:00 МСК.
    """
    cur = ref_dt or now_msk()
    if cur.tzinfo is None:
        cur = cur.replace(tzinfo=MSK_TZ)
    else:
        cur = cur.astimezone(MSK_TZ)

    today_str = cur.strftime("%Y-%m-%d")
    done_date = last_done_date if last_done_date is not None else _get_last_scheduled_date_msk()

    target_today = cur.replace(hour=BACKUP_HOUR_MSK, minute=BACKUP_MINUTE_MSK, second=0, microsecond=0)
    if done_date == today_str:
        return target_today + datetime.timedelta(days=1)
    # Если уже наступило 23:00..23:04 МСК и сегодня ещё не делали — выполним сейчас
    if target_today <= cur <= target_today + datetime.timedelta(minutes=5):
        return cur
    if cur > target_today + datetime.timedelta(minutes=5):
        return target_today + datetime.timedelta(days=1)
    return target_today


def create_hot_db_backup(*, reason: str = "scheduled", send_to_telegram: bool = True, is_scheduled: bool = False) -> dict:
    """Создаёт горячий онлайн-бэкап SQLite БД, сжимает в ZIP и при необходимости отправляет в Telegram."""
    global LAST_BACKUP_AT
    with _BACKUP_LOCK:
        init_db_and_migrate()
        os.makedirs(BACKUPS_DIR, exist_ok=True)

        cur_msk = now_msk()
        today_str = cur_msk.strftime("%Y-%m-%d")

        # Строгий лимит для автобэкапа: не более 1 раза в календарные сутки по МСК
        if is_scheduled and _get_last_scheduled_date_msk() == today_str:
            return {
                "skipped": True,
                "reason": "already_done_today_msk",
                "date_msk": today_str,
            }

        stamp = cur_msk.strftime("%Y%m%d_%H%M%S")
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

        # Ротация старых архивов (оставляем последние MAX_DB_BACKUPS)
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
        created_at = cur_msk.strftime("%Y-%m-%d %H:%M:%S МСК")
        LAST_BACKUP_AT = created_at

        if is_scheduled:
            _mark_scheduled_date_msk(today_str)

        tg_sent = False
        if send_to_telegram and os.getenv("MISHKA_LOCAL_BACKUPS_ONLY") != "1":
            bot_token = (os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("BOT_TOKEN") or "").strip()
            owner_id = (os.getenv("ADMIN_CHAT_ID") or "551209811").strip()
            if bot_token and not bot_token.startswith("0:") and owner_id.isdigit():
                caption = (
                    f"🗄 <b>Горячий бэкап базы данных ПК «МИШКА»</b>\n"
                    f"• Время: <code>{created_at}</code>\n"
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
            dt_msk = datetime.datetime.fromtimestamp(st.st_mtime, tz=MSK_TZ)
            out.append({
                "filename": os.path.basename(p),
                "size_kb": round(st.st_size / 1024.0, 1),
                "created_at": dt_msk.strftime("%Y-%m-%d %H:%M:%S МСК"),
            })
    except Exception:
        pass
    return out


def get_db_health_metrics() -> dict:
    init_db_and_migrate()
    next_run = compute_next_backup_msk()
    metrics = {
        "db_ok": False,
        "db_size_kb": 0.0,
        "orders_count": 0,
        "users_count": 0,
        "last_backup_at": LAST_BACKUP_AT or None,
        "backup_schedule": f"Ежедневно в {BACKUP_HOUR_MSK:02d}:{BACKUP_MINUTE_MSK:02d} МСК (1 раз в сутки)",
        "next_backup_msk": next_run.strftime("%Y-%m-%d %H:%M МСК"),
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
    """Запускает фоновый планировщик: строго 1 бэкап в сутки в 23:00 по МСК."""
    global _WORKER_STARTED
    if os.getenv("DISABLE_DB_BACKUP", "0").strip().lower() in ("1", "true", "yes"):
        return
    with _BACKUP_LOCK:
        if _WORKER_STARTED:
            return
        _WORKER_STARTED = True

    def _loop():
        while True:
            try:
                cur = now_msk()
                target = compute_next_backup_msk(cur)
                wait_sec = (target - cur).total_seconds()
                if wait_sec > 0:
                    # Спим порциями до 5 минут, чтобы точно попасть в 23:00 МСК без дрейфа часов
                    time.sleep(min(wait_sec, 300.0))
                    continue

                today_str = now_msk().strftime("%Y-%m-%d")
                if _get_last_scheduled_date_msk() != today_str:
                    create_hot_db_backup(
                        reason=f"Ежедневный автобэкап ({BACKUP_HOUR_MSK:02d}:{BACKUP_MINUTE_MSK:02d} МСК)",
                        send_to_telegram=True,
                        is_scheduled=True,
                    )
                # После выполнения гарантированно ждём минимум 10 минут, чтобы не сработать повторно
                time.sleep(600)
            except Exception as e:
                print(f"[DB BACKUP WORKER ERR] {e}")
                time.sleep(60)

    threading.Thread(target=_loop, daemon=True).start()
