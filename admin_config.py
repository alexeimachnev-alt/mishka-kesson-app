# -*- coding: utf-8 -*-
"""
Модуль динамической конфигурации прайс-листа, каталога, базовых комплектов и описаний схем.
Поддерживает:
1. Атомарное сохранение в постоянный каталог (/app/data / MISHKA_DATA_DIR) с миграцией старых файлов.
2. Версионирование каталога (CATALOG_VERSION) для мгновенной синхронизации Mini App, iOS и Android.
3. Персональные скидки/наценки по Telegram ID, Email или номеру телефона + по категориям товаров.
4. Облачное сохранение/восстановление через GOOGLE_SHEET_WEBHOOK.
"""
import os
import json
import copy
import threading
import requests
from constants import (
    PRICES,
    KESSON_MODELS,
    TANK_CATALOG,
    PUMP_CATALOG,
    WAREHOUSE_BASELINE_REVISION,
)
from calc_module import ALL_CATALOG_ITEMS, SERVICES_CATALOG, ITEM_TRANSLATIONS
from storage_utils import resolve_data_file, read_json_safe, atomic_write_json
from db_layer import db_load_all_discounts, db_save_all_discounts

_BASE_TANK_REFERENCE_PRICES = {k: float(v.get("price", 0)) for k, v in TANK_CATALOG.items()}

OWNER_ADMIN_ID = int(os.getenv("ADMIN_CHAT_ID", "551209811"))
CONFIG_FILE_PATH = resolve_data_file("catalog_config.json", os.path.dirname(os.path.abspath(__file__)))
USERS_DISCOUNTS_FILE_PATH = resolve_data_file("users_discounts.json", os.path.dirname(os.path.abspath(__file__)))
GOOGLE_SHEET_WEBHOOK = os.getenv("GOOGLE_SHEET_WEBHOOK", "").strip()

CATALOG_VERSION = 1

DEFAULT_SCHEMES = {
    "kesson_ga": {
        "badge": "Вариант 1 • Классическая система",
        "title": "Кессон с гидробаком (реле давления)",
        "essence": "Все ключевое оборудование (гидроаккумулятор, реле давления, манометры) находится в подземном герметичном кессоне. Насос работает по принципу «вкл/выкл» по достижении давления в баке.",
        "visual": "На разрезе грунта показана скважина глубиной 60 м и пластиковый кессон с утепленной крышкой. Погружный насос подает воду из скважины через трубу в кессон. Внутри кессона установлен большой гидробак (расширительный бак) и блок автоматики с манометрами.",
        "animText": "При открытии крана в доме вода сначала расходуется из гидробака. Когда давление падает до минимума, стрелка на реле давления смещается, и насос в скважине включается на полную мощность, наполняя бак заново. Вода поступает в дом (на кухню и в ванную)."
    },
    "kesson_vfd": {
        "badge": "Вариант 2 • Современная система",
        "title": "Кессон с частотным преобразователем (ЧРП)",
        "essence": "Похожа на первый вариант (оборудование в кессоне или доме), но вместо стандартного реле давления используется частотный преобразователь. Насос плавно регулирует обороты в зависимости от того, сколько кранов открыто в доме.",
        "visual": "На схеме показан кессон, скважина и дом, но ключевой элемент — блок Частотного преобразователя (ЧРП) с цифровым дисплеем (частота тока плавно меняется от 35 до 50 Гц). Гидробак при этом используется компактный.",
        "animText": "Когда вы открываете один кран, насос в скважине крутится на малых оборотах, поддерживая идеальное постоянное давление без скачков. Если открыть второй кран (душ + кухня), частотный преобразователь автоматически увеличивает обороты насоса, обеспечивая стабильный напор воды без просадок."
    },
    "adapter": {
        "badge": "Вариант 3 • Бюджетная и скрытая схема",
        "title": "Скважинный адаптер (оборудование в доме)",
        "essence": "На поверхности нет громоздкого кессона — только аккуратный люк или оголовок. Соединение трубы со скважиной происходит под землей ниже глубины промерзания через специальный адаптер, а вся автоматика и гидробак выносятся в теплое помещение (в подвал или котельную дома).",
        "visual": "На поверхности земли видна лишь небольшая крышка скважины. Ниже уровня промерзания грунта на обсадной трубе смонтирован скважинный адаптер, от которого отходит подземная труба прямо в дом.",
        "animText": "Внутри отапливаемого помещения дома аккуратно размещены: большой гидробак, коллектор, фильтры и блок управления. При расходе воды сигнал поступает на погружный насос в скважине, вода по подземной трубе поступает в домовой узел и распределяется по точкам водоразбора (кухня, ванная). Это решение экономит место на участке и защищает оборудование от сырости."
    }
}

CUSTOM_BUNDLE_ITEMS = []
SCHEME_DESCRIPTIONS = json.loads(json.dumps(DEFAULT_SCHEMES))
USERS_DISCOUNTS = {}


def _normalize_discount_key(raw_key: str) -> str:
    s = str(raw_key or "").strip()
    if not s or s == "0":
        return ""
    if "@" in s:
        return s.lower()
    digits = "".join(ch for ch in s if ch.isdigit())
    if len(digits) == 11 and digits.startswith("8") and len(s) >= 11 and not s.isdigit():
        return "7" + digits[1:]
    if len(digits) == 10 and (s.startswith("+") or s.startswith("(") or "-" in s or " " in s):
        return "7" + digits
    return s


def _normalize_tank_price(key: str, price: float) -> float:
    try:
        price = float(price)
    except (ValueError, TypeError):
        return 0.0
    ref = _BASE_TANK_REFERENCE_PRICES.get(key)
    if ref and ref > 0:
        ratio = price / float(ref)
        if 99.5 <= ratio <= 100.5:
            return float(ref)
    return price


def get_user_discount_entry(user_id=None, *, email: str = "", phone: str = "") -> dict | None:
    candidates = []
    try:
        from account_linking import expand_linked_identities
        linked = expand_linked_identities(user_id=str(user_id or ""), email=email, phone=phone)
        for uid_item in linked.get("user_ids", []):
            k1 = _normalize_discount_key(uid_item)
            if k1 and k1 not in candidates:
                candidates.append(k1)
        for em_item in linked.get("emails", []):
            if em_item and em_item not in candidates:
                candidates.append(em_item)
        for ph_item in linked.get("phones", []):
            if ph_item and ph_item not in candidates:
                candidates.append(ph_item)
    except Exception:
        if user_id:
            k1 = _normalize_discount_key(str(user_id))
            if k1:
                candidates.append(k1)
        if email:
            em = str(email).strip().lower()
            if em:
                candidates.append(em)
        if phone:
            digits = "".join(ch for ch in str(phone) if ch.isdigit())
            if len(digits) == 11 and digits.startswith("8"):
                digits = "7" + digits[1:]
            elif len(digits) == 10:
                digits = "7" + digits
            if digits:
                candidates.append(digits)

    for c in candidates:
        entry = USERS_DISCOUNTS.get(c)
        if entry is not None:
            if isinstance(entry, dict):
                return entry
            if isinstance(entry, (int, float)):
                return {"identifier": c, "telegram_id": c, "percent": float(entry), "note": "", "cat_modifiers": {}}
    return None


def get_user_modifier(user_id=None, *, email: str = "", phone: str = "", category: str = "") -> float:
    """Возвращает процент скидки (<0) или наценки (>0) для клиента (по TG ID, Email или телефону)."""
    entry = get_user_discount_entry(user_id, email=email, phone=phone)
    if not entry:
        return 0.0
    if category:
        cat_mods = entry.get("cat_modifiers") or {}
        if isinstance(cat_mods, dict) and category in cat_mods and cat_mods[category] is not None:
            try:
                return float(cat_mods[category])
            except (ValueError, TypeError):
                pass
    try:
        return float(entry.get("percent", 0.0))
    except (ValueError, TypeError):
        return 0.0


def set_user_modifier(user_id, percent: float, note: str = "", cat_modifiers: dict = None):
    key = _normalize_discount_key(str(user_id))
    if not key:
        return
    pct = round(float(percent), 2)
    clean_cats = {}
    if isinstance(cat_modifiers, dict):
        for ck, cv in cat_modifiers.items():
            if cv is not None and str(cv).strip() != "":
                try:
                    clean_cats[str(ck).strip()] = round(float(cv), 2)
                except (ValueError, TypeError):
                    pass

    if pct == 0.0 and not note and not clean_cats:
        USERS_DISCOUNTS.pop(key, None)
    else:
        USERS_DISCOUNTS[key] = {
            "identifier": key,
            "telegram_id": key,
            "percent": pct,
            "note": str(note or "").strip(),
            "cat_modifiers": clean_cats,
        }
    save_discounts_locally()


def remove_user_modifier(user_id):
    raw = str(user_id or "").strip()
    key = _normalize_discount_key(raw)
    USERS_DISCOUNTS.pop(raw, None)
    if key:
        USERS_DISCOUNTS.pop(key, None)
    save_discounts_locally()


def save_discounts_locally():
    try:
        db_save_all_discounts(USERS_DISCOUNTS)
    except Exception as e:
        print(f"[DB DISCOUNTS SAVE ERR] {e}")
    atomic_write_json(USERS_DISCOUNTS_FILE_PATH, USERS_DISCOUNTS)
    return USERS_DISCOUNTS


def load_discounts_locally():
    try:
        db_data = db_load_all_discounts()
        if isinstance(db_data, dict) and db_data:
            USERS_DISCOUNTS.clear()
            USERS_DISCOUNTS.update(db_data)
            return
    except Exception as e:
        print(f"[DB DISCOUNTS LOAD ERR] {e}")
    data = read_json_safe(USERS_DISCOUNTS_FILE_PATH, None)
    if isinstance(data, dict):
        USERS_DISCOUNTS.clear()
        for k, v in data.items():
            ks = _normalize_discount_key(k)
            if not ks:
                continue
            if isinstance(v, dict):
                USERS_DISCOUNTS[ks] = {
                    "identifier": str(v.get("identifier") or ks),
                    "telegram_id": ks,
                    "percent": float(v.get("percent", 0.0)),
                    "note": str(v.get("note", "")),
                    "cat_modifiers": v.get("cat_modifiers") if isinstance(v.get("cat_modifiers"), dict) else {},
                }
            else:
                USERS_DISCOUNTS[ks] = {
                    "identifier": ks,
                    "telegram_id": ks,
                    "percent": float(v),
                    "note": "",
                    "cat_modifiers": {},
                }
    elif not os.path.exists(USERS_DISCOUNTS_FILE_PATH):
        save_discounts_locally()


def is_telegram_bot_owner(tg_user_id) -> bool:
    """Проверка владельца строго внутри обработчиков Telegram Bot API (доверенный webhook)."""
    try:
        return bool(tg_user_id) and int(str(tg_user_id).strip()) == OWNER_ADMIN_ID
    except (ValueError, TypeError):
        return False


def is_owner_admin(user_id, init_data: str = "") -> bool:
    if init_data:
        try:
            from ios_auth_helpers import verify_telegram_init_data
            tg_user = verify_telegram_init_data(init_data)
            if tg_user and int(tg_user.get("id", 0)) == OWNER_ADMIN_ID:
                return True
        except Exception:
            return False
        return False
    if os.getenv("ALLOW_UNSIGNED_LOCAL_ADMIN", "0").strip().lower() in ("1", "true", "yes"):
        try:
            if user_id and int(str(user_id).strip()) == OWNER_ADMIN_ID:
                return True
        except (ValueError, TypeError):
            pass
    return False


def get_full_config(include_all_discounts: bool = False) -> dict:
    res = {
        "catalog_version": CATALOG_VERSION,
        "prices": PRICES,
        "kesson_models": KESSON_MODELS,
        "tank_catalog": TANK_CATALOG,
        "pump_catalog": PUMP_CATALOG,
        "extra_catalog": ALL_CATALOG_ITEMS,
        "services_catalog": SERVICES_CATALOG,
        "custom_bundle_items": CUSTOM_BUNDLE_ITEMS,
        "schemes": SCHEME_DESCRIPTIONS,
    }
    if include_all_discounts:
        res["users_discounts"] = USERS_DISCOUNTS
    return res


def apply_config_dict(cfg: dict, prune_missing: bool = False):
    global CATALOG_VERSION
    if not isinstance(cfg, dict):
        return

    if "prices" in cfg and isinstance(cfg["prices"], dict):
        for k, v in cfg["prices"].items():
            try:
                val = float(v)
                if k in _BASE_TANK_REFERENCE_PRICES:
                    val = _normalize_tank_price(k, val)
                PRICES[k] = val
            except (ValueError, TypeError):
                pass

    if "kesson_models" in cfg and isinstance(cfg["kesson_models"], dict):
        if prune_missing:
            KESSON_MODELS.clear()
        for k, v in cfg["kesson_models"].items():
            if isinstance(v, dict) and "name" in v:
                dp = float(v.get("dealer_price", v.get("price", 0)))
                rp = float(v.get("retail_price", round(dp / 0.6, 2) if dp else 0))
                KESSON_MODELS[k] = {
                    "name": str(v["name"]),
                    "price": dp,
                    "dealer_price": dp,
                    "retail_price": rp,
                }
                PRICES[k] = dp
                ITEM_TRANSLATIONS.setdefault(k, {"ru": str(v["name"])})["ru"] = str(v["name"])

    if "tank_catalog" in cfg and isinstance(cfg["tank_catalog"], dict):
        if prune_missing:
            TANK_CATALOG.clear()
        for k, v in cfg["tank_catalog"].items():
            if isinstance(v, dict) and "name" in v:
                p = _normalize_tank_price(k, float(v.get("price", 0)))
                TANK_CATALOG[k] = {"name": str(v["name"]), "price": p}
                PRICES[k] = p
                ITEM_TRANSLATIONS.setdefault(k, {"ru": str(v["name"])})["ru"] = str(v["name"])

    if "pump_catalog" in cfg and isinstance(cfg["pump_catalog"], dict):
        if prune_missing:
            none_entry = PUMP_CATALOG.get("pump_none", {"name": "Без насоса (свой или приобретается отдельно)", "price": 0.0})
            PUMP_CATALOG.clear()
            PUMP_CATALOG["pump_none"] = none_entry
        for k, v in cfg["pump_catalog"].items():
            if isinstance(v, dict) and "name" in v:
                p = float(v.get("price", 0))
                PUMP_CATALOG[k] = {"name": str(v["name"]), "price": p}
                PRICES[k] = p
                ITEM_TRANSLATIONS.setdefault(k, {"ru": str(v["name"])})["ru"] = str(v["name"])

    if "extra_catalog" in cfg and isinstance(cfg["extra_catalog"], list):
        ALL_CATALOG_ITEMS.clear()
        for it in cfg["extra_catalog"]:
            if isinstance(it, dict) and "code" in it and "name" in it:
                p = float(it.get("price", 0))
                u = str(it.get("unit", "шт."))
                ALL_CATALOG_ITEMS.append({
                    "code": str(it["code"]),
                    "name": str(it["name"]),
                    "price": p,
                    "retail_price": float(it.get("retail_price", p)),
                    "unit": u,
                    "unit_key": "unit_m" if u in ["м", "м.п."] else "unit_pcs",
                })
                PRICES[str(it["code"])] = p

    if "services_catalog" in cfg and isinstance(cfg["services_catalog"], list):
        SERVICES_CATALOG.clear()
        for w in cfg["services_catalog"]:
            if isinstance(w, dict) and "code" in w and "name" in w:
                SERVICES_CATALOG.append({
                    "code": str(w["code"]),
                    "cat": str(w.get("cat", "kesson")),
                    "name": str(w["name"]),
                    "price": float(w.get("price", 0)),
                    "unit": str(w.get("unit", "усл.")),
                })
                ITEM_TRANSLATIONS.setdefault(str(w["code"]), {"ru": str(w["name"])})["ru"] = str(w["name"])

    if "custom_bundle_items" in cfg and isinstance(cfg["custom_bundle_items"], list):
        CUSTOM_BUNDLE_ITEMS.clear()
        for b in cfg["custom_bundle_items"]:
            if isinstance(b, dict) and "name" in b:
                code = str(b.get("code") or f"custom_{len(CUSTOM_BUNDLE_ITEMS)+1}")
                p = float(b.get("price", 0))
                CUSTOM_BUNDLE_ITEMS.append({
                    "code": code,
                    "target": str(b.get("target", "all_well")),
                    "name": str(b["name"]),
                    "price": p,
                    "qty": float(b.get("qty", 1)),
                    "unit": str(b.get("unit", "шт")),
                })
                PRICES[code] = p

    if "schemes" in cfg and isinstance(cfg["schemes"], dict):
        for sk, sv in cfg["schemes"].items():
            if sk in SCHEME_DESCRIPTIONS and isinstance(sv, dict):
                for field in ["badge", "title", "essence", "visual", "animText"]:
                    if field in sv:
                        SCHEME_DESCRIPTIONS[sk][field] = str(sv[field])

    if "users_discounts" in cfg and isinstance(cfg["users_discounts"], dict):
        USERS_DISCOUNTS.clear()
        for k, v in cfg["users_discounts"].items():
            ks = _normalize_discount_key(k)
            if not ks:
                continue
            if isinstance(v, dict):
                pct = float(v.get("percent", 0.0))
                note = str(v.get("note", ""))
                cats = v.get("cat_modifiers") if isinstance(v.get("cat_modifiers"), dict) else {}
            else:
                pct = float(v)
                note = ""
                cats = {}
            if pct != 0.0 or note or cats:
                USERS_DISCOUNTS[ks] = {
                    "identifier": ks,
                    "telegram_id": ks,
                    "percent": pct,
                    "note": note,
                    "cat_modifiers": cats,
                }
        save_discounts_locally()

    _ensure_catalogs_integrity()
    CATALOG_VERSION += 1


def save_config_locally():
    cfg = get_full_config(include_all_discounts=True)
    cfg["warehouse_baseline_revision"] = WAREHOUSE_BASELINE_REVISION
    save_discounts_locally()
    atomic_write_json(CONFIG_FILE_PATH, cfg)
    return cfg


def sync_config_to_cloud(cfg: dict):
    if not GOOGLE_SHEET_WEBHOOK:
        return

    def _send():
        try:
            requests.post(
                GOOGLE_SHEET_WEBHOOK,
                json={"action": "save_bot_config", "config_json": json.dumps(cfg, ensure_ascii=False)},
                timeout=12,
            )
        except Exception as e:
            print(f"[CLOUD CONFIG SYNC ERR] {e}")

    threading.Thread(target=_send, daemon=True).start()


def force_pull_config_from_cloud() -> tuple[bool, str]:
    if not GOOGLE_SHEET_WEBHOOK:
        return False, "GOOGLE_SHEET_WEBHOOK не задан в переменных окружения сервера."
    try:
        resp = requests.post(GOOGLE_SHEET_WEBHOOK, json={"action": "get_bot_config"}, timeout=12)
        if resp.status_code != 200:
            return False, f"Google Webhook вернул код {resp.status_code}"
        data = resp.json()
        cloud_cfg = data.get("config") or data.get("config_json")
        if isinstance(cloud_cfg, str):
            cloud_cfg = json.loads(cloud_cfg)
        if isinstance(cloud_cfg, dict) and "prices" in cloud_cfg:
            apply_config_dict(cloud_cfg)
            upgraded = _apply_baseline_if_outdated(cloud_cfg, sync_cloud=True)
            if not upgraded:
                _ensure_catalogs_integrity()
                save_config_locally()
            return True, "Конфигурация успешно загружена из Google Таблицы."
        return False, "В ответе Google Таблицы не найдена сохранённая конфигурация."
    except Exception as e:
        return False, f"Ошибка связи с Google Таблицей: {e}"


def _ensure_catalogs_integrity():
    """Гарантирует, что каталоги кессонов и баков (ЧП 8/24л и ГА >24л) никогда не остаются пустыми."""
    import constants as cmod

    if not KESSON_MODELS:
        KESSON_MODELS.update(copy.deepcopy(cmod.BASELINE_KESSON_MODELS))
    has_vfd = any(k in cmod.VFD_TANK_KEYS for k in TANK_CATALOG)
    has_ga = any(k not in cmod.VFD_TANK_KEYS for k in TANK_CATALOG)
    if not TANK_CATALOG or not has_vfd or not has_ga:
        for k, v in cmod.BASELINE_TANK_CATALOG.items():
            TANK_CATALOG.setdefault(k, copy.deepcopy(v))
            PRICES.setdefault(k, float(v.get("price", 0)))


def apply_warehouse_baseline_from_constants():
    """Прайс и каталоги кессонов/баков из неизменяемого эталона constants.py."""
    import constants as cmod

    for k, v in cmod.BASELINE_PRICES.items():
        try:
            PRICES[k] = float(v)
        except (TypeError, ValueError):
            pass
    fresh_kessons = copy.deepcopy(cmod.BASELINE_KESSON_MODELS)
    fresh_tanks = copy.deepcopy(cmod.BASELINE_TANK_CATALOG)
    KESSON_MODELS.clear()
    KESSON_MODELS.update(fresh_kessons)
    TANK_CATALOG.clear()
    TANK_CATALOG.update(fresh_tanks)
    for code, m in KESSON_MODELS.items():
        if isinstance(m, dict) and "name" in m:
            ITEM_TRANSLATIONS.setdefault(code, {"ru": str(m["name"])})["ru"] = str(m["name"])
    for code, t in TANK_CATALOG.items():
        if isinstance(t, dict) and "name" in t:
            ITEM_TRANSLATIONS.setdefault(code, {"ru": str(t["name"])})["ru"] = str(t["name"])


def _stored_baseline_revision(local_cfg: dict | None) -> int:
    if not isinstance(local_cfg, dict):
        return 0
    try:
        return int(local_cfg.get("warehouse_baseline_revision", 0) or 0)
    except (TypeError, ValueError):
        return 0


def _apply_baseline_if_outdated(local_cfg: dict | None, sync_cloud: bool = False) -> bool:
    global CATALOG_VERSION
    import constants as cmod

    stored = _stored_baseline_revision(local_cfg)
    corrupted = (
        not KESSON_MODELS
        or not any(k in cmod.VFD_TANK_KEYS for k in TANK_CATALOG)
        or not any(k not in cmod.VFD_TANK_KEYS for k in TANK_CATALOG)
    )
    if stored >= WAREHOUSE_BASELINE_REVISION and not corrupted:
        return False
    apply_warehouse_baseline_from_constants()
    CATALOG_VERSION += 1
    saved_cfg = save_config_locally()
    if sync_cloud:
        sync_config_to_cloud(saved_cfg)
    print(
        f"[CONFIG] Warehouse baseline v{WAREHOUSE_BASELINE_REVISION} "
        f"(было v{stored}, corrupted={corrupted}) — прайс и каталоги восстановлены из constants.py"
    )
    return True


def load_config_on_startup():
    load_discounts_locally()
    local_cfg = read_json_safe(CONFIG_FILE_PATH, None)
    if isinstance(local_cfg, dict) and "prices" in local_cfg:
        apply_config_dict(local_cfg)
        print("[CONFIG] Локальный catalog_config.json успешно загружен.")
    else:
        apply_warehouse_baseline_from_constants()
    if not _apply_baseline_if_outdated(local_cfg) and (
        not isinstance(local_cfg, dict) or "prices" not in local_cfg
    ):
        save_config_locally()

    try:
        from stock_service import bootstrap_stock_from_catalog
        bootstrap_stock_from_catalog(get_full_config(include_all_discounts=False))
    except Exception as e:
        print(f"[STOCK BOOTSTRAP WARN] {e}")

    if GOOGLE_SHEET_WEBHOOK:
        def _fetch_cloud():
            ok, msg = force_pull_config_from_cloud()
            if ok:
                print(f"[CONFIG] {msg}")
        threading.Thread(target=_fetch_cloud, daemon=True).start()
