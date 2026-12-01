# -*- coding: utf-8 -*-
"""
Журнал аудита действий, снимки каталога для отката в 1 клик и облачные черновики смет клиентов.
"""
import datetime
import os
import uuid
from storage_utils import get_data_dir, resolve_data_file, read_json_safe, atomic_write_json

AUDIT_LOG_PATH = resolve_data_file("audit_log.json")
DRAFTS_PATH = resolve_data_file("client_drafts.json")
SNAPSHOTS_DIR = os.path.join(get_data_dir(), "catalog_backups")
MAX_AUDIT_ENTRIES = 500
MAX_SNAPSHOTS = 20


def log_audit_event(actor: str, action: str, entity_id: str = "", summary: str = "", details: dict = None):
    entries = read_json_safe(AUDIT_LOG_PATH, [])
    if not isinstance(entries, list):
        entries = []
    entry = {
        "id": str(uuid.uuid4())[:8],
        "ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "actor": str(actor or "system"),
        "action": str(action),
        "entity_id": str(entity_id or ""),
        "summary": str(summary or ""),
        "details": details or {},
    }
    entries.insert(0, entry)
    if len(entries) > MAX_AUDIT_ENTRIES:
        entries = entries[:MAX_AUDIT_ENTRIES]
    atomic_write_json(AUDIT_LOG_PATH, entries)
    return entry


def get_audit_log(limit: int = 100) -> list:
    entries = read_json_safe(AUDIT_LOG_PATH, [])
    if not isinstance(entries, list):
        return []
    return entries[:max(1, min(int(limit), MAX_AUDIT_ENTRIES))]


def create_catalog_snapshot(cfg: dict, reason: str = "manual", actor: str = "admin") -> dict:
    os.makedirs(SNAPSHOTS_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    snap_id = f"snap_{stamp}_{str(uuid.uuid4())[:4]}"
    snap_path = os.path.join(SNAPSHOTS_DIR, f"{snap_id}.json")
    payload = {
        "snapshot_id": snap_id,
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "reason": reason,
        "actor": actor,
        "config": cfg,
    }
    atomic_write_json(snap_path, payload)

    try:
        files = sorted(
            [os.path.join(SNAPSHOTS_DIR, fn) for fn in os.listdir(SNAPSHOTS_DIR) if fn.endswith(".json")],
            key=lambda p: os.path.getmtime(p),
            reverse=True,
        )
        for old_p in files[MAX_SNAPSHOTS:]:
            try:
                os.remove(old_p)
            except Exception:
                pass
    except Exception:
        pass

    return {
        "snapshot_id": snap_id,
        "created_at": payload["created_at"],
        "reason": reason,
        "actor": actor,
    }


def list_catalog_snapshots() -> list:
    if not os.path.isdir(SNAPSHOTS_DIR):
        return []
    out = []
    try:
        files = sorted(
            [os.path.join(SNAPSHOTS_DIR, fn) for fn in os.listdir(SNAPSHOTS_DIR) if fn.endswith(".json")],
            key=lambda p: os.path.getmtime(p),
            reverse=True,
        )
        for p in files[:MAX_SNAPSHOTS]:
            data = read_json_safe(p, None)
            if isinstance(data, dict) and "snapshot_id" in data:
                out.append({
                    "snapshot_id": data["snapshot_id"],
                    "created_at": data.get("created_at", ""),
                    "reason": data.get("reason", ""),
                    "actor": data.get("actor", ""),
                })
    except Exception:
        pass
    return out


def load_catalog_snapshot(snapshot_id: str) -> dict | None:
    safe_id = "".join(ch for ch in str(snapshot_id or "") if ch.isalnum() or ch in ("_", "-"))
    if not safe_id:
        return None
    p = os.path.join(SNAPSHOTS_DIR, f"{safe_id}.json")
    data = read_json_safe(p, None)
    if isinstance(data, dict) and isinstance(data.get("config"), dict):
        return data
    return None


def _draft_owner_keys(user_id: str = "", email: str = "", phone: str = "") -> list:
    keys = []
    uid = str(user_id or "").strip()
    if uid and uid != "0":
        keys.append(f"uid:{uid}")
    em = str(email or "").strip().lower()
    if em and "@" in em:
        keys.append(f"email:{em}")
    digits = "".join(ch for ch in str(phone or "") if ch.isdigit())
    if len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    elif len(digits) == 10:
        digits = "7" + digits
    if len(digits) >= 10:
        keys.append(f"phone:{digits}")
    return keys


def list_client_drafts(user_id: str = "", email: str = "", phone: str = "") -> list:
    keys = set(_draft_owner_keys(user_id, email, phone))
    if not keys:
        return []
    all_drafts = read_json_safe(DRAFTS_PATH, [])
    if not isinstance(all_drafts, list):
        return []
    matched = [d for d in all_drafts if set(d.get("owner_keys") or []) & keys]
    return matched[:50]


def save_client_draft(payload: dict) -> dict:
    all_drafts = read_json_safe(DRAFTS_PATH, [])
    if not isinstance(all_drafts, list):
        all_drafts = []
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
    all_drafts = [d for d in all_drafts if d.get("draft_id") != draft_id]
    all_drafts.insert(0, record)
    if len(all_drafts) > 1000:
        all_drafts = all_drafts[:1000]
    atomic_write_json(DRAFTS_PATH, all_drafts)
    return record


def delete_client_draft(draft_id: str) -> bool:
    all_drafts = read_json_safe(DRAFTS_PATH, [])
    if not isinstance(all_drafts, list):
        return False
    new_list = [d for d in all_drafts if d.get("draft_id") != draft_id]
    if len(new_list) == len(all_drafts):
        return False
    atomic_write_json(DRAFTS_PATH, new_list)
    return True
