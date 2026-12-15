# -*- coding: utf-8 -*-
"""
Журнал аудита действий, снимки каталога для отката в 1 клик и облачные черновики смет клиентов.
Хранит данные в SQLite (db_layer.py) с резервным зеркалированием в JSON.
"""
import datetime
import json
import os
import uuid
from storage_utils import get_data_dir, resolve_data_file, atomic_write_json
from db_layer import init_db_and_migrate, db_session

AUDIT_LOG_PATH = resolve_data_file("audit_log.json")
DRAFTS_PATH = resolve_data_file("client_drafts.json")
SNAPSHOTS_DIR = os.path.join(get_data_dir(), "catalog_backups")
MAX_AUDIT_ENTRIES = 500
MAX_SNAPSHOTS = 20


def log_audit_event(
    actor: str,
    action: str,
    entity_id: str = "",
    summary: str = "",
    details: dict = None,
    *,
    old_value=None,
    new_value=None,
    reason: str = "",
):
    init_db_and_migrate()
    entry = {
        "id": str(uuid.uuid4())[:8],
        "ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "actor": str(actor or "system"),
        "action": str(action),
        "entity_id": str(entity_id or ""),
        "summary": str(summary or ""),
        "details": details or {},
        "old_value": old_value,
        "new_value": new_value,
        "reason": str(reason or ""),
    }
    with db_session() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO audit_log
               (id, ts, actor, action, entity_id, summary, details_json, old_value_json, new_value_json, reason)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                entry["id"], entry["ts"], entry["actor"], entry["action"], entry["entity_id"], entry["summary"],
                json.dumps(entry["details"], ensure_ascii=False),
                json.dumps(old_value, ensure_ascii=False) if old_value is not None else None,
                json.dumps(new_value, ensure_ascii=False) if new_value is not None else None,
                entry["reason"],
            ),
        )
        conn.execute(
            """DELETE FROM audit_log WHERE id NOT IN (
                   SELECT id FROM audit_log ORDER BY ts DESC LIMIT ?
               )""",
            (MAX_AUDIT_ENTRIES,),
        )
    return entry


def get_audit_log(limit: int = 100) -> list:
    init_db_and_migrate()
    lim = max(1, min(int(limit), MAX_AUDIT_ENTRIES))
    out = []
    with db_session() as conn:
        for r in conn.execute("SELECT * FROM audit_log ORDER BY ts DESC LIMIT ?", (lim,)):
            cols = set(r.keys())
            try:
                det = json.loads(r["details_json"] or "{}")
            except Exception:
                det = {}
            old_v = new_v = None
            if "old_value_json" in cols and r["old_value_json"]:
                try:
                    old_v = json.loads(r["old_value_json"])
                except Exception:
                    old_v = r["old_value_json"]
            if "new_value_json" in cols and r["new_value_json"]:
                try:
                    new_v = json.loads(r["new_value_json"])
                except Exception:
                    new_v = r["new_value_json"]
            out.append({
                "id": str(r["id"]), "ts": str(r["ts"]), "actor": str(r["actor"]),
                "action": str(r["action"]), "entity_id": str(r["entity_id"]),
                "summary": str(r["summary"]), "details": det,
                "old_value": old_v, "new_value": new_v,
                "reason": str(r["reason"] or "") if "reason" in cols else "",
            })
    return out


def create_catalog_snapshot(cfg: dict, reason: str = "manual", actor: str = "admin") -> dict:
    init_db_and_migrate()
    os.makedirs(SNAPSHOTS_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    snap_id = f"snap_{stamp}_{str(uuid.uuid4())[:4]}"
    created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    payload = {
        "snapshot_id": snap_id,
        "created_at": created_at,
        "reason": reason,
        "actor": actor,
        "config": cfg,
    }
    atomic_write_json(os.path.join(SNAPSHOTS_DIR, f"{snap_id}.json"), payload)
    with db_session() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO catalog_snapshots (snapshot_id, created_at, reason, actor, config_json)
               VALUES (?, ?, ?, ?, ?)""",
            (snap_id, created_at, reason, actor, json.dumps(cfg, ensure_ascii=False)),
        )
        conn.execute(
            """DELETE FROM catalog_snapshots WHERE snapshot_id NOT IN (
                   SELECT snapshot_id FROM catalog_snapshots ORDER BY created_at DESC LIMIT ?
               )""",
            (MAX_SNAPSHOTS,),
        )
    return {
        "snapshot_id": snap_id,
        "created_at": created_at,
        "reason": reason,
        "actor": actor,
    }


def list_catalog_snapshots() -> list:
    init_db_and_migrate()
    out = []
    with db_session() as conn:
        for r in conn.execute("SELECT snapshot_id, created_at, reason, actor FROM catalog_snapshots ORDER BY created_at DESC LIMIT ?", (MAX_SNAPSHOTS,)):
            out.append({
                "snapshot_id": str(r["snapshot_id"]),
                "created_at": str(r["created_at"]),
                "reason": str(r["reason"]),
                "actor": str(r["actor"]),
            })
    return out


def load_catalog_snapshot(snapshot_id: str) -> dict | None:
    init_db_and_migrate()
    safe_id = "".join(ch for ch in str(snapshot_id or "") if ch.isalnum() or ch in ("_", "-"))
    if not safe_id:
        return None
    with db_session() as conn:
        r = conn.execute("SELECT * FROM catalog_snapshots WHERE snapshot_id = ?", (safe_id,)).fetchone()
        if r:
            try:
                return {
                    "snapshot_id": str(r["snapshot_id"]),
                    "created_at": str(r["created_at"]),
                    "reason": str(r["reason"]),
                    "actor": str(r["actor"]),
                    "config": json.loads(r["config_json"]),
                }
            except Exception:
                pass
    return None


def _draft_owner_keys(user_id: str = "", email: str = "", phone: str = "") -> list:
    keys = set()
    try:
        from account_linking import expand_linked_identities
        linked = expand_linked_identities(user_id=str(user_id or ""), email=email, phone=phone)
        for u in linked.get("user_ids", []):
            if u and u != "0":
                keys.add(f"uid:{u}")
        for em in linked.get("emails", []):
            if em and "@" in em:
                keys.add(f"email:{em}")
        for ph in linked.get("phones", []):
            if len(ph) >= 10:
                keys.add(f"phone:{ph}")
    except Exception:
        uid = str(user_id or "").strip()
        if uid and uid != "0":
            keys.add(f"uid:{uid}")
        em = str(email or "").strip().lower()
        if em and "@" in em:
            keys.add(f"email:{em}")
    return sorted(keys)


def list_client_drafts(user_id: str = "", email: str = "", phone: str = "") -> list:
    init_db_and_migrate()
    keys = set(_draft_owner_keys(user_id, email, phone))
    if not keys:
        return []
    matched = []
    with db_session() as conn:
        for r in conn.execute("SELECT * FROM drafts ORDER BY rowid DESC LIMIT 200"):
            try:
                okeys = set(json.loads(r["owner_keys_json"] or "[]"))
                if okeys & keys:
                    matched.append({
                        "draft_id": str(r["draft_id"]),
                        "title": str(r["title"]),
                        "updated_at": str(r["updated_at"]),
                        "owner_keys": sorted(okeys),
                        "total_sum": float(r["total_sum"] or 0),
                        "items_count": int(r["items_count"] or 0),
                        "state": json.loads(r["state_json"] or "{}"),
                    })
            except Exception:
                pass
    return matched[:50]


def save_client_draft(payload: dict) -> dict:
    init_db_and_migrate()
    owner_keys = _draft_owner_keys(
        payload.get("user_id", ""),
        payload.get("email", ""),
        payload.get("phone", ""),
    )
    draft_id = str(payload.get("draft_id") or "").strip() or f"dr_{str(uuid.uuid4())[:8]}"
    now_str = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
    record = {
        "draft_id": draft_id,
        "title": str(payload.get("title") or f"Смета от {now_str}").strip()[:120],
        "updated_at": now_str,
        "owner_keys": owner_keys,
        "total_sum": float(payload.get("total_sum", 0) or 0),
        "items_count": int(payload.get("items_count", 0) or 0),
        "state": payload.get("state") or {},
    }
    with db_session() as conn:
        existing = conn.execute("SELECT owner_keys_json FROM drafts WHERE draft_id = ?", (draft_id,)).fetchone()
        if existing:
            try:
                existing_keys = set(json.loads(existing["owner_keys_json"] or "[]"))
            except Exception:
                existing_keys = set()
            if not existing_keys.intersection(set(owner_keys)):
                raise PermissionError("Черновик принадлежит другому пользователю")
        conn.execute(
            """INSERT OR REPLACE INTO drafts
               (draft_id, title, updated_at, total_sum, items_count, owner_keys_json, state_json)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                record["draft_id"],
                record["title"],
                record["updated_at"],
                record["total_sum"],
                record["items_count"],
                json.dumps(record["owner_keys"], ensure_ascii=False),
                json.dumps(record["state"], ensure_ascii=False),
            ),
        )
    return record


def delete_client_draft(draft_id: str, user_id: str = "", email: str = "", phone: str = "") -> bool:
    init_db_and_migrate()
    keys = _draft_owner_keys(user_id, email, phone)
    if not keys:
        return False
    with db_session() as conn:
        row = conn.execute("SELECT owner_keys_json FROM drafts WHERE draft_id = ?", (str(draft_id or ""),)).fetchone()
        if not row:
            return False
        try:
            owners = set(json.loads(row["owner_keys_json"] or "[]"))
        except Exception:
            owners = set()
        if not owners.intersection(set(keys)):
            return False
        cur = conn.execute("DELETE FROM drafts WHERE draft_id = ?", (str(draft_id or ""),))
        return cur.rowcount > 0
