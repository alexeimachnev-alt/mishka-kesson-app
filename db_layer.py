# -*- coding: utf-8 -*-
"""
Надёжный слой хранения данных на SQLite (WAL-режим) для ПК «МИШКА».
- Хранит базу в /app/data/mishka.db (подключён к Docker volume mishka-data).
- Использует PRAGMA journal_mode=WAL, synchronous=NORMAL и busy_timeout=10000.
- При первом старте автоматически переносит данные из legacy JSON-файлов.
"""
import datetime
import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from storage_utils import get_data_dir, resolve_data_file, read_json_safe

DB_PATH = os.getenv("MISHKA_DB_PATH", os.path.join(get_data_dir(), "mishka.db"))
_DB_LOCK = threading.RLock()
_INITIALIZED = False


def get_connection() -> sqlite3.Connection:
    parent = os.path.dirname(DB_PATH)
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    conn.execute("PRAGMA busy_timeout=10000;")
    return conn


@contextmanager
def db_session():
    with _DB_LOCK:
        conn = get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def init_db_and_migrate():
    global _INITIALIZED
    with _DB_LOCK:
        if _INITIALIZED:
            return
        with db_session() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS orders (
                    order_id TEXT PRIMARY KEY,
                    client_id TEXT,
                    client_email TEXT,
                    phone TEXT,
                    status TEXT,
                    total_sum REAL DEFAULT 0,
                    created_at TEXT,
                    updated_at TEXT,
                    payload_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_orders_client_id ON orders(client_id);
                CREATE INDEX IF NOT EXISTS idx_orders_email ON orders(client_email);
                CREATE INDEX IF NOT EXISTS idx_orders_phone ON orders(phone);
                CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);

                CREATE TABLE IF NOT EXISTS users (
                    email TEXT PRIMARY KEY,
                    user_id TEXT,
                    phone TEXT,
                    name TEXT,
                    role TEXT,
                    blocked INTEGER DEFAULT 0,
                    payload_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_users_id ON users(user_id);

                CREATE TABLE IF NOT EXISTS discounts (
                    identifier TEXT PRIMARY KEY,
                    percent REAL DEFAULT 0,
                    note TEXT,
                    cat_modifiers_json TEXT,
                    updated_at TEXT
                );

                CREATE TABLE IF NOT EXISTS drafts (
                    draft_id TEXT PRIMARY KEY,
                    title TEXT,
                    updated_at TEXT,
                    total_sum REAL DEFAULT 0,
                    items_count INTEGER DEFAULT 0,
                    owner_keys_json TEXT,
                    state_json TEXT
                );

                CREATE TABLE IF NOT EXISTS audit_log (
                    id TEXT PRIMARY KEY,
                    ts TEXT,
                    actor TEXT,
                    action TEXT,
                    entity_id TEXT,
                    summary TEXT,
                    details_json TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_log(ts DESC);

                CREATE TABLE IF NOT EXISTS catalog_snapshots (
                    snapshot_id TEXT PRIMARY KEY,
                    created_at TEXT,
                    reason TEXT,
                    actor TEXT,
                    config_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS account_links (
                    link_id TEXT PRIMARY KEY,
                    telegram_id TEXT,
                    email TEXT,
                    phone TEXT,
                    ios_user_id TEXT,
                    linked_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_links_tg ON account_links(telegram_id);
                CREATE INDEX IF NOT EXISTS idx_links_email ON account_links(email);
                CREATE INDEX IF NOT EXISTS idx_links_phone ON account_links(phone);
                CREATE INDEX IF NOT EXISTS idx_links_uid ON account_links(ios_user_id);

                CREATE TABLE IF NOT EXISTS stock_items (
                    sku TEXT PRIMARY KEY,
                    name TEXT,
                    category TEXT,
                    stock_qty REAL DEFAULT 0,
                    reserved_qty REAL DEFAULT 0,
                    min_stock REAL DEFAULT 0,
                    low_alert_sent INTEGER DEFAULT 0,
                    updated_at TEXT
                );

                CREATE TABLE IF NOT EXISTS order_reservations (
                    order_id TEXT NOT NULL,
                    sku TEXT NOT NULL,
                    qty REAL DEFAULT 0,
                    state TEXT DEFAULT 'reserved',
                    updated_at TEXT,
                    PRIMARY KEY (order_id, sku)
                );

                CREATE TABLE IF NOT EXISTS abandoned_carts (
                    cart_key TEXT PRIMARY KEY,
                    user_id TEXT,
                    email TEXT,
                    phone TEXT,
                    client_name TEXT,
                    total_sum REAL DEFAULT 0,
                    items_json TEXT,
                    state_json TEXT,
                    updated_ts REAL DEFAULT 0,
                    notified_ts REAL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS maintenance_reminders (
                    order_id TEXT PRIMARY KEY,
                    user_id TEXT,
                    email TEXT,
                    phone TEXT,
                    client_name TEXT,
                    completed_ts REAL DEFAULT 0,
                    due_ts REAL DEFAULT 0,
                    notified_ts REAL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS order_drafts (
                    draft_id TEXT PRIMARY KEY,
                    owner_key TEXT NOT NULL,
                    user_id TEXT DEFAULT '',
                    email TEXT DEFAULT '',
                    phone TEXT DEFAULT '',
                    client_name TEXT DEFAULT '',
                    actor_role TEXT DEFAULT 'client',
                    order_kind TEXT DEFAULT 'client',
                    title TEXT DEFAULT '',
                    state_json TEXT NOT NULL,
                    total_sum REAL DEFAULT 0,
                    status TEXT DEFAULT 'open',
                    started_ts REAL NOT NULL,
                    updated_ts REAL NOT NULL,
                    next_reminder_ts REAL DEFAULT 0,
                    reminder_stage INTEGER DEFAULT 0,
                    last_reminder_ts REAL DEFAULT 0,
                    converted_order_id TEXT DEFAULT '',
                    closed_ts REAL DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS idx_order_drafts_status_due ON order_drafts(status, next_reminder_ts);
                CREATE INDEX IF NOT EXISTS idx_order_drafts_owner ON order_drafts(owner_key, status);

                CREATE TABLE IF NOT EXISTS referral_partners (
                    partner_id TEXT PRIMARY KEY,
                    promo_code TEXT UNIQUE NOT NULL,
                    partner_name TEXT,
                    partner_phone TEXT,
                    partner_email TEXT,
                    client_discount_pct REAL DEFAULT 3.0,
                    cashback_pct REAL DEFAULT 5.0,
                    balance_rub REAL DEFAULT 0,
                    total_earned_rub REAL DEFAULT 0,
                    total_spent_rub REAL DEFAULT 0,
                    is_active INTEGER DEFAULT 1,
                    created_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_ref_promo ON referral_partners(promo_code);

                CREATE TABLE IF NOT EXISTS referral_transactions (
                    tx_id TEXT PRIMARY KEY,
                    partner_id TEXT NOT NULL,
                    order_id TEXT,
                    tx_type TEXT NOT NULL,
                    amount_rub REAL NOT NULL,
                    note TEXT,
                    created_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_reftx_partner ON referral_transactions(partner_id);

                CREATE TABLE IF NOT EXISTS dispatch_slots (
                    order_id TEXT PRIMARY KEY,
                    scheduled_date TEXT NOT NULL,
                    time_slot TEXT DEFAULT '09:00-13:00',
                    highway_zone TEXT,
                    vehicle_or_crew TEXT,
                    trip_group TEXT,
                    dispatch_note TEXT,
                    updated_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_dispatch_date ON dispatch_slots(scheduled_date);

                CREATE TABLE IF NOT EXISTS cost_prices (
                    sku TEXT PRIMARY KEY,
                    cost_price REAL DEFAULT 0,
                    updated_at TEXT
                );

                CREATE TABLE IF NOT EXISTS auth_sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_email TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    created_ts REAL NOT NULL,
                    expires_ts REAL NOT NULL,
                    revoked INTEGER DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS idx_sessions_email ON auth_sessions(user_email);

                CREATE TABLE IF NOT EXISTS auth_otp_codes (
                    otp_key TEXT NOT NULL,
                    purpose TEXT NOT NULL,
                    code_hash TEXT NOT NULL,
                    attempts INTEGER DEFAULT 0,
                    max_attempts INTEGER DEFAULT 5,
                    created_ts REAL NOT NULL,
                    expires_ts REAL NOT NULL,
                    PRIMARY KEY (otp_key, purpose)
                );

                CREATE TABLE IF NOT EXISTS media_files (
                    media_id TEXT PRIMARY KEY,
                    storage_backend TEXT NOT NULL,
                    storage_ref TEXT NOT NULL,
                    filename TEXT,
                    mime_type TEXT,
                    size_bytes INTEGER DEFAULT 0,
                    sha256 TEXT,
                    uploaded_by TEXT,
                    order_id TEXT,
                    mounting_job_id TEXT,
                    stage TEXT,
                    comment TEXT,
                    created_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_media_order ON media_files(order_id);
                CREATE INDEX IF NOT EXISTS idx_media_job ON media_files(mounting_job_id);

                CREATE TABLE IF NOT EXISTS idempotency_keys (
                    idem_key TEXT PRIMARY KEY,
                    actor_id TEXT,
                    endpoint TEXT,
                    status_code INTEGER DEFAULT 200,
                    response_json TEXT,
                    created_ts REAL NOT NULL,
                    expires_ts REAL NOT NULL
                );
                """
            )
            _ensure_audit_log_columns(conn)
            _migrate_legacy_json_if_needed(conn)
        _INITIALIZED = True
        print(f"[DB] SQLite (WAL) инициализирован: {DB_PATH}")


def _migrate_legacy_json_if_needed(conn: sqlite3.Connection):
    project_dir = os.path.dirname(os.path.abspath(__file__))
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cnt_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    if cnt_orders == 0:
        ao_path = os.getenv("ACTIVE_ORDERS_PATH", resolve_data_file("active_orders.json", project_dir))
        ao_data = read_json_safe(ao_path, {})
        if isinstance(ao_data, dict) and ao_data:
            for oid, order in ao_data.items():
                if not isinstance(order, dict):
                    continue
                raw = order.get("raw_data") or {}
                conn.execute(
                    """INSERT OR REPLACE INTO orders
                       (order_id, client_id, client_email, phone, status, total_sum, created_at, updated_at, payload_json)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        str(oid),
                        str(order.get("client_id", "")),
                        str(order.get("client_email") or raw.get("email") or "").strip().lower(),
                        str(order.get("phone", "")),
                        str(order.get("status", "active")),
                        float(order.get("total_sum", 0) or 0),
                        str(order.get("created_at", now_str)),
                        now_str,
                        json.dumps(order, ensure_ascii=False),
                    ),
                )

    cnt_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if cnt_users == 0:
        u_path = resolve_data_file("ios_users.json", project_dir)
        u_data = read_json_safe(u_path, {})
        if isinstance(u_data, dict) and u_data:
            for email, rec in u_data.items():
                if not isinstance(rec, dict):
                    continue
                conn.execute(
                    """INSERT OR REPLACE INTO users
                       (email, user_id, phone, name, role, blocked, payload_json)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        str(email).strip().lower(),
                        str(rec.get("id", "")),
                        str(rec.get("phone", "")),
                        str(rec.get("name", "")),
                        str(rec.get("role", "client")),
                        1 if rec.get("blocked") else 0,
                        json.dumps(rec, ensure_ascii=False),
                    ),
                )

    cnt_disc = conn.execute("SELECT COUNT(*) FROM discounts").fetchone()[0]
    if cnt_disc == 0:
        d_path = resolve_data_file("users_discounts.json", project_dir)
        d_data = read_json_safe(d_path, {})
        if isinstance(d_data, dict) and d_data:
            for k, v in d_data.items():
                if isinstance(v, dict):
                    pct = float(v.get("percent", 0.0))
                    note = str(v.get("note", ""))
                    cats = v.get("cat_modifiers") or {}
                else:
                    pct = float(v)
                    note = ""
                    cats = {}
                conn.execute(
                    """INSERT OR REPLACE INTO discounts
                       (identifier, percent, note, cat_modifiers_json, updated_at)
                       VALUES (?, ?, ?, ?, ?)""",
                    (str(k), pct, note, json.dumps(cats, ensure_ascii=False), now_str),
                )

    cnt_dr = conn.execute("SELECT COUNT(*) FROM drafts").fetchone()[0]
    if cnt_dr == 0:
        dr_path = resolve_data_file("client_drafts.json")
        dr_data = read_json_safe(dr_path, [])
        if isinstance(dr_data, list) and dr_data:
            for d in dr_data:
                if not isinstance(d, dict) or not d.get("draft_id"):
                    continue
                conn.execute(
                    """INSERT OR REPLACE INTO drafts
                       (draft_id, title, updated_at, total_sum, items_count, owner_keys_json, state_json)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        str(d["draft_id"]),
                        str(d.get("title", "")),
                        str(d.get("updated_at", "")),
                        float(d.get("total_sum", 0) or 0),
                        int(d.get("items_count", 0) or 0),
                        json.dumps(d.get("owner_keys") or [], ensure_ascii=False),
                        json.dumps(d.get("state") or {}, ensure_ascii=False),
                    ),
                )

    cnt_aud = conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
    if cnt_aud == 0:
        aud_path = resolve_data_file("audit_log.json")
        aud_data = read_json_safe(aud_path, [])
        if isinstance(aud_data, list) and aud_data:
            for a in aud_data[:500]:
                if not isinstance(a, dict) or not a.get("id"):
                    continue
                conn.execute(
                    """INSERT OR REPLACE INTO audit_log
                       (id, ts, actor, action, entity_id, summary, details_json)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        str(a["id"]),
                        str(a.get("ts", "")),
                        str(a.get("actor", "")),
                        str(a.get("action", "")),
                        str(a.get("entity_id", "")),
                        str(a.get("summary", "")),
                        json.dumps(a.get("details") or {}, ensure_ascii=False),
                    ),
                )


def db_load_all_orders() -> dict:
    init_db_and_migrate()
    out = {}
    with db_session() as conn:
        for row in conn.execute("SELECT order_id, payload_json FROM orders"):
            try:
                out[str(row["order_id"])] = json.loads(row["payload_json"])
            except Exception:
                pass
    return out


def db_load_single_order(order_id: str) -> tuple[dict | None, str]:
    init_db_and_migrate()
    oid = str(order_id or "").strip().lstrip("#").strip()
    if not oid:
        return None, oid
    with db_session() as conn:
        row = conn.execute(
            "SELECT order_id, payload_json FROM orders WHERE LOWER(order_id) = LOWER(?)",
            (oid,),
        ).fetchone()
        if row:
            try:
                return json.loads(row["payload_json"]), str(row["order_id"])
            except Exception:
                pass
    return None, oid


def db_save_single_order(order_id: str, order: dict):
    if not isinstance(order, dict):
        return
    init_db_and_migrate()
    oid = str(order_id or "").strip().lstrip("#").strip()
    if not oid:
        return
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    raw = order.get("raw_data") or {}
    with db_session() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO orders
               (order_id, client_id, client_email, phone, status, total_sum, created_at, updated_at, payload_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                oid,
                str(order.get("client_id", "")),
                str(order.get("client_email") or raw.get("email") or "").strip().lower(),
                str(order.get("phone", "")),
                str(order.get("status", "active")),
                float(order.get("total_sum", 0) or 0),
                str(order.get("created_at", now_str)),
                now_str,
                json.dumps(order, ensure_ascii=False),
            ),
        )


def db_save_all_orders(orders_map: dict):
    init_db_and_migrate()
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with db_session() as conn:
        for oid, order in orders_map.items():
            if not isinstance(order, dict):
                continue
            raw = order.get("raw_data") or {}
            conn.execute(
                """INSERT OR REPLACE INTO orders
                   (order_id, client_id, client_email, phone, status, total_sum, created_at, updated_at, payload_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    str(oid),
                    str(order.get("client_id", "")),
                    str(order.get("client_email") or raw.get("email") or "").strip().lower(),
                    str(order.get("phone", "")),
                    str(order.get("status", "active")),
                    float(order.get("total_sum", 0) or 0),
                    str(order.get("created_at", now_str)),
                    now_str,
                    json.dumps(order, ensure_ascii=False),
                ),
            )


def db_load_all_users() -> dict:
    init_db_and_migrate()
    out = {}
    with db_session() as conn:
        for row in conn.execute("SELECT email, payload_json FROM users"):
            try:
                out[str(row["email"])] = json.loads(row["payload_json"])
            except Exception:
                pass
    return out


def db_save_all_users(users_map: dict):
    init_db_and_migrate()
    with db_session() as conn:
        existing = {r[0] for r in conn.execute("SELECT email FROM users")}
        current = {str(k).strip().lower() for k in users_map.keys()}
        for stale in existing - current:
            conn.execute("DELETE FROM users WHERE email = ?", (stale,))
        for email, rec in users_map.items():
            if not isinstance(rec, dict):
                continue
            em = str(email).strip().lower()
            conn.execute(
                """INSERT OR REPLACE INTO users
                   (email, user_id, phone, name, role, blocked, payload_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    em,
                    str(rec.get("id", "")),
                    str(rec.get("phone", "")),
                    str(rec.get("name", "")),
                    str(rec.get("role", "client")),
                    1 if rec.get("blocked") else 0,
                    json.dumps(rec, ensure_ascii=False),
                ),
            )


def db_load_all_discounts() -> dict:
    init_db_and_migrate()
    out = {}
    with db_session() as conn:
        for row in conn.execute("SELECT identifier, percent, note, cat_modifiers_json FROM discounts"):
            ident = str(row["identifier"])
            try:
                cats = json.loads(row["cat_modifiers_json"] or "{}")
            except Exception:
                cats = {}
            out[ident] = {
                "identifier": ident,
                "telegram_id": ident,
                "percent": float(row["percent"] or 0.0),
                "note": str(row["note"] or ""),
                "cat_modifiers": cats if isinstance(cats, dict) else {},
            }
    return out


def db_save_all_discounts(discounts_map: dict):
    init_db_and_migrate()
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with db_session() as conn:
        conn.execute("DELETE FROM discounts")
        for ident, entry in discounts_map.items():
            if not isinstance(entry, dict):
                continue
            conn.execute(
                """INSERT OR REPLACE INTO discounts
                   (identifier, percent, note, cat_modifiers_json, updated_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    str(ident),
                    float(entry.get("percent", 0.0)),
                    str(entry.get("note", "")),
                    json.dumps(entry.get("cat_modifiers") or {}, ensure_ascii=False),
                    now_str,
                ),
            )


def _ensure_audit_log_columns(conn: sqlite3.Connection):
    existing = {row[1] for row in conn.execute("PRAGMA table_info(audit_log)").fetchall()}
    for col, col_def in (("old_value_json", "TEXT"), ("new_value_json", "TEXT"), ("reason", "TEXT")):
        if col not in existing:
            conn.execute(f"ALTER TABLE audit_log ADD COLUMN {col} {col_def}")


def db_store_session(token_hash: str, user_email: str, user_id: str, role: str, *, ttl_seconds: int = 30 * 86400):
    import time as _t
    init_db_and_migrate()
    now = _t.time()
    with db_session() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO auth_sessions
               (token_hash, user_email, user_id, role, created_ts, expires_ts, revoked)
               VALUES (?, ?, ?, ?, ?, ?, 0)""",
            (token_hash, str(user_email or "").lower(), str(user_id or ""), str(role or "partner"), now, now + ttl_seconds),
        )
        conn.execute("DELETE FROM auth_sessions WHERE expires_ts < ? OR revoked = 1", (now - 86400,))


def db_lookup_session(token_hash: str) -> dict | None:
    import time as _t
    init_db_and_migrate()
    now = _t.time()
    with db_session() as conn:
        r = conn.execute(
            "SELECT * FROM auth_sessions WHERE token_hash = ? AND revoked = 0 AND expires_ts > ?",
            (token_hash, now),
        ).fetchone()
        return dict(r) if r else None


def db_revoke_session(token_hash: str) -> None:
    init_db_and_migrate()
    with db_session() as conn:
        conn.execute("UPDATE auth_sessions SET revoked = 1 WHERE token_hash = ?", (token_hash,))


def db_revoke_user_sessions(user_email: str) -> None:
    init_db_and_migrate()
    with db_session() as conn:
        conn.execute("UPDATE auth_sessions SET revoked = 1 WHERE user_email = ?", (str(user_email or "").lower(),))


def db_store_otp(otp_key: str, purpose: str, code_hash: str, *, ttl_seconds: int = 600, max_attempts: int = 5, cooldown_seconds: int = 45) -> tuple[bool, int]:
    import time as _t
    init_db_and_migrate()
    now = _t.time()
    key_norm = str(otp_key or "").strip().lower()
    with db_session() as conn:
        row = conn.execute(
            "SELECT created_ts FROM auth_otp_codes WHERE otp_key = ? AND purpose = ?",
            (key_norm, purpose),
        ).fetchone()
        if row and cooldown_seconds > 0:
            elapsed = now - float(row["created_ts"] or 0)
            if elapsed < cooldown_seconds:
                return False, max(1, int(cooldown_seconds - elapsed))
        conn.execute(
            """INSERT OR REPLACE INTO auth_otp_codes
               (otp_key, purpose, code_hash, attempts, max_attempts, created_ts, expires_ts)
               VALUES (?, ?, ?, 0, ?, ?, ?)""",
            (key_norm, purpose, code_hash, max_attempts, now, now + ttl_seconds),
        )
        conn.execute("DELETE FROM auth_otp_codes WHERE expires_ts < ?", (now - 3600,))
    return True, 0


def db_verify_otp(otp_key: str, purpose: str, code_hash: str) -> tuple[bool, str]:
    import hmac as _hmac
    import time as _t
    init_db_and_migrate()
    now = _t.time()
    key_norm = str(otp_key or "").strip().lower()
    with db_session() as conn:
        row = conn.execute(
            "SELECT * FROM auth_otp_codes WHERE otp_key = ? AND purpose = ?",
            (key_norm, purpose),
        ).fetchone()
        if not row:
            return False, "Код не найден или устарел. Запросите новый код."
        if now > float(row["expires_ts"] or 0):
            conn.execute("DELETE FROM auth_otp_codes WHERE otp_key = ? AND purpose = ?", (key_norm, purpose))
            return False, "Срок действия кода истёк. Запросите новый код."
        attempts = int(row["attempts"] or 0)
        max_att = int(row["max_attempts"] or 5)
        if attempts >= max_att:
            conn.execute("DELETE FROM auth_otp_codes WHERE otp_key = ? AND purpose = ?", (key_norm, purpose))
            return False, "Превышено число попыток. Запросите новый код."
        if _hmac.compare_digest(str(row["code_hash"]), str(code_hash)):
            conn.execute("DELETE FROM auth_otp_codes WHERE otp_key = ? AND purpose = ?", (key_norm, purpose))
            return True, ""
        conn.execute(
            "UPDATE auth_otp_codes SET attempts = attempts + 1 WHERE otp_key = ? AND purpose = ?",
            (key_norm, purpose),
        )
        left = max(0, max_att - attempts - 1)
        return False, f"Неверный код (осталось попыток: {left})"


def db_get_idempotency(idem_key: str, endpoint: str) -> dict | None:
    import time as _t
    if not idem_key:
        return None
    init_db_and_migrate()
    now = _t.time()
    with db_session() as conn:
        r = conn.execute(
            "SELECT * FROM idempotency_keys WHERE idem_key = ? AND endpoint = ? AND expires_ts > ?",
            (idem_key, endpoint, now),
        ).fetchone()
        if not r:
            return None
        try:
            body = json.loads(r["response_json"] or "{}")
        except Exception:
            body = {}
        return {"status_code": int(r["status_code"] or 200), "body": body}


def db_save_idempotency(idem_key: str, actor_id: str, endpoint: str, status_code: int, body: dict, ttl_seconds: int = 86400):
    import time as _t
    if not idem_key:
        return
    init_db_and_migrate()
    now = _t.time()
    with db_session() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO idempotency_keys
               (idem_key, actor_id, endpoint, status_code, response_json, created_ts, expires_ts)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (idem_key, str(actor_id or ""), endpoint, int(status_code), json.dumps(body, ensure_ascii=False), now, now + ttl_seconds),
        )
        conn.execute("DELETE FROM idempotency_keys WHERE expires_ts < ?", (now,))
