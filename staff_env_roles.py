# -*- coding: utf-8 -*-
"""
Управление ролевыми доступами сотрудников через Telegram ID из переменных окружения (Render / .env).

Поддерживаемые переменные окружения:
  - ADMIN_CHAT_ID / ADMIN_TG_IDS
      ID владельца (администратора), например: 551209811
  - WAREHOUSE_TG_IDS  (или WAREHOUSE_1_TG_ID, WAREHOUSE_2_TG_ID)
      Telegram ID складских сотрудников через запятую.
      Можно указывать с именем через двоеточие:
      "840231919:Кладовщик 1,840231920:Кладовщик 2" или просто "840231919,840231920".
  - FOREMAN_TG_IDS    (или FOREMAN_1_TG_ID .. FOREMAN_10_TG_ID)
      Telegram ID бригадиров через запятую (опционально с именем):
      "111222333:Иван,444555666:Сергей" или просто "111222333,444555666".
"""
from __future__ import annotations

import os
import re
from typing import Optional


def _parse_id_list(raw: str, default_prefix: str) -> list[dict]:
    """Парсит строку вида '12345:Иван, 67890' в список [{'id': '12345', 'name': 'Иван'}, ...]."""
    out = []
    seen = set()
    if not raw:
        return out
    parts = re.split(r"[,;\n]+", str(raw))
    idx = 0
    for part in parts:
        token = part.strip()
        if not token:
            continue
        if ":" in token:
            raw_id, raw_name = token.split(":", 1)
            tg_id = "".join(ch for ch in raw_id if ch.isdigit())
            name = raw_name.strip()
        else:
            tg_id = "".join(ch for ch in token if ch.isdigit())
            name = ""
        if not tg_id or tg_id in seen:
            continue
        seen.add(tg_id)
        idx += 1
        out.append({
            "id": tg_id,
            "name": name or f"{default_prefix} {idx}",
            "source": "env",
        })
    return out


def _collect_indexed_env_ids(prefix: str, default_label: str, max_slots: int = 10) -> list[dict]:
    out = []
    for i in range(1, max_slots + 1):
        raw_id = (os.getenv(f"{prefix}_{i}_TG_ID") or "").strip()
        if not raw_id:
            continue
        tg_id = "".join(ch for ch in raw_id if ch.isdigit())
        if not tg_id:
            continue
        name = (os.getenv(f"{prefix}_{i}_NAME") or "").strip() or f"{default_label} {i}"
        out.append({"id": tg_id, "name": name, "source": "env"})
    return out


def _merge_unique(entries: list[dict], role: str) -> list[dict]:
    merged = []
    seen = set()
    for e in entries:
        tid = str(e.get("id") or "").strip()
        if not tid or tid in seen:
            continue
        seen.add(tid)
        merged.append({
            "id": tid,
            "name": str(e.get("name") or tid),
            "role": role,
            "source": str(e.get("source") or "env"),
        })
    return merged


def get_env_staff_directory() -> dict[str, list[dict]]:
    """Читает актуальные списки Telegram ID ролей из переменных окружения."""
    admin_entries = []
    main_owner = (os.getenv("ADMIN_CHAT_ID") or "551209811").strip()
    owner_digits = "".join(ch for ch in main_owner if ch.isdigit())
    if owner_digits:
        admin_entries.append({"id": owner_digits, "name": "Владелец (Администратор)", "source": "env"})
    admin_entries.extend(_parse_id_list(os.getenv("ADMIN_TG_IDS", ""), "Владелец"))
    # Совместимость с уже используемыми проектом переменными уведомлений владельцев.
    # Читаем только явно заданные значения: не превращаем старые fallback-ID в владельцев.
    for env_name, label in (("SECOND_ADMIN_CHAT_ID", "Владелец 2"), ("THIRD_ADMIN_CHAT_ID", "Владелец 3")):
        raw_id = (os.getenv(env_name) or "").strip()
        digits = "".join(ch for ch in raw_id if ch.isdigit())
        if digits:
            admin_entries.append({"id": digits, "name": label, "source": "env"})

    warehouse_entries = _parse_id_list(os.getenv("WAREHOUSE_TG_IDS", ""), "Склад")
    warehouse_entries.extend(_collect_indexed_env_ids("WAREHOUSE", "Склад", max_slots=5))

    foreman_entries = _parse_id_list(os.getenv("FOREMAN_TG_IDS", ""), "Бригадир")
    foreman_entries.extend(_collect_indexed_env_ids("FOREMAN", "Бригадир", max_slots=10))

    admins = _merge_unique(admin_entries, "admin")
    admin_ids = {x["id"] for x in admins}

    warehouses = [x for x in _merge_unique(warehouse_entries, "warehouse") if x["id"] not in admin_ids]
    warehouse_ids = {x["id"] for x in warehouses}

    foremen = [
        x for x in _merge_unique(foreman_entries, "foreman")
        if x["id"] not in admin_ids and x["id"] not in warehouse_ids
    ]
    return {
        "admin": admins,
        "warehouse": warehouses,
        "foreman": foremen,
    }


def resolve_env_role_for_tg_id(tg_id) -> Optional[dict]:
    """
    Определяет роль пользователя по его Telegram ID из переменных окружения.
    Приоритет: admin -> warehouse -> foreman.
    """
    tid = "".join(ch for ch in str(tg_id or "") if ch.isdigit())
    if not tid:
        return None
    directory = get_env_staff_directory()
    for role_key in ("admin", "warehouse", "foreman"):
        for entry in directory[role_key]:
            if entry["id"] == tid:
                return {
                    "id": tid,
                    "email": "alexeimachnev@icloud.com" if role_key == "admin" else f"tg_{role_key}_{tid}@mishka.local",
                    "name": entry["name"],
                    "role": role_key,
                    "approval_status": "approved",
                    "blocked": False,
                    "source": "env",
                }
    return None


def get_staff_tg_chat_ids(role: str) -> list[int]:
    directory = get_env_staff_directory()
    out = []
    for entry in directory.get(role, []):
        if entry["id"].isdigit():
            out.append(int(entry["id"]))
    return out


def list_all_foremen(users_db: dict = None) -> list[dict]:
    """Возвращает объединённый список бригадиров (из ENV + из базы сотрудников)."""
    directory = get_env_staff_directory()
    result = []
    seen = set()
    for entry in directory["foreman"]:
        seen.add(entry["id"])
        result.append({
            "id": entry["id"],
            "name": entry["name"],
            "email": f"tg_foreman_{entry['id']}@mishka.local",
            "phone": "",
            "source": "env",
        })
    for email, rec in (users_db or {}).items():
        if not isinstance(rec, dict) or rec.get("blocked"):
            continue
        if str(rec.get("role") or "").strip().lower() != "foreman":
            continue
        rid = str(rec.get("id") or email).strip()
        if rid in seen:
            continue
        seen.add(rid)
        result.append({
            "id": rid,
            "name": str(rec.get("name") or email),
            "email": str(rec.get("email") or email),
            "phone": str(rec.get("phone") or ""),
            "source": "db",
        })
    return result


def get_env_roles_summary() -> dict:
    """Публичная сводка для админ-панели (без секретов) — какие TG ID активны из Render Environment."""
    directory = get_env_staff_directory()
    return {
        "admin": directory["admin"],
        "warehouse": directory["warehouse"],
        "foreman": directory["foreman"],
        "env_vars_guide": {
            "admin": ["ADMIN_CHAT_ID", "ADMIN_TG_IDS", "SECOND_ADMIN_CHAT_ID", "THIRD_ADMIN_CHAT_ID"],
            "warehouse": ["WAREHOUSE_TG_IDS", "WAREHOUSE_1_TG_ID", "WAREHOUSE_2_TG_ID"],
            "foreman": ["FOREMAN_TG_IDS", "FOREMAN_1_TG_ID", "FOREMAN_2_TG_ID"],
        },
    }
