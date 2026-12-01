# -*- coding: utf-8 -*-
"""
Автоконтроль маржинальности ПК «МИШКА» при изменении закупочных цен и скидок.
- Хранит себестоимость (cost_price) в SQLite (cost_prices) и в закрытой секции catalog_config.json.
- Вычисляет маржу (₽ и %) по каждой позиции с учётом дилерской/розничной цены и персональных скидок.
- Сигнализирует администратору при импорте прайса из Excel или назначении скидки клиенту,
  если итоговая цена продажи опускается ниже минимального порога маржи (по умолчанию 12%).
"""
import datetime
from db_layer import init_db_and_migrate, db_session

DEFAULT_MIN_MARGIN_PCT = 12.0


def _now_str() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_cost_prices_map() -> dict[str, float]:
    init_db_and_migrate()
    with db_session() as conn:
        rows = conn.execute("SELECT sku, cost_price FROM cost_prices").fetchall()
        return {str(r["sku"]): float(r["cost_price"] or 0.0) for r in rows}


def set_cost_prices_bulk(cost_map: dict[str, float]):
    if not isinstance(cost_map, dict):
        return
    init_db_and_migrate()
    now = _now_str()
    with db_session() as conn:
        for sku, val in cost_map.items():
            s = str(sku or "").strip()
            if not s:
                continue
            try:
                c = max(0.0, float(val))
            except (TypeError, ValueError):
                continue
            conn.execute(
                "INSERT OR REPLACE INTO cost_prices (sku, cost_price, updated_at) VALUES (?, ?, ?)",
                (s, c, now),
            )


def get_min_margin_threshold(cfg: dict = None) -> float:
    if isinstance(cfg, dict):
        prices = cfg.get("prices") or {}
        if "min_margin_pct" in prices:
            try:
                return float(prices["min_margin_pct"])
            except (TypeError, ValueError):
                pass
    try:
        from constants import PRICES
        if "min_margin_pct" in PRICES:
            return float(PRICES["min_margin_pct"])
    except Exception:
        pass
    return DEFAULT_MIN_MARGIN_PCT


def evaluate_catalog_margins(
    cfg: dict,
    *,
    cost_override: dict = None,
    users_discounts: dict = None,
) -> dict:
    """
    Проверяет маржинальность всех позиций каталога с себестоимостью > 0,
    а также проверяет, не уходит ли маржа ниже порога при персональных скидках клиентов.
    """
    cost_map = get_cost_prices_map()
    if isinstance(cost_override, dict):
        for k, v in cost_override.items():
            try:
                cost_map[str(k)] = float(v)
            except (TypeError, ValueError):
                pass

    min_pct = get_min_margin_threshold(cfg)
    rows = []
    warnings = []

    def _inspect_item(sku: str, category: str, name: str, sell_price: float, retail_price: float = 0.0):
        cost = float(cost_map.get(sku, 0.0))
        if cost <= 0 or sell_price <= 0:
            return
        margin_rub = round(sell_price - cost, 2)
        margin_pct = round(((sell_price - cost) / sell_price) * 100.0, 2)
        is_low = margin_pct < min_pct
        rows.append({
            "sku": sku,
            "category": category,
            "name": name,
            "cost_price": cost,
            "sell_price": sell_price,
            "retail_price": retail_price or sell_price,
            "margin_rub": margin_rub,
            "margin_pct": margin_pct,
            "min_margin_pct": min_pct,
            "is_low": is_low,
        })
        if is_low:
            warnings.append(
                f"📉 Низкая маржа [{category}] {name}: продажа {sell_price:,.0f} ₽, себест. {cost:,.0f} ₽ → маржа {margin_pct:.1f}% (порог {min_pct:.0f}%)"
            )

    for code, m in (cfg.get("kesson_models") or {}).items():
        if code == "kesson_long":
            continue
        dp = float(m.get("dealer_price", m.get("price", 0)) or 0)
        rp = float(m.get("retail_price", 0) or 0)
        _inspect_item(code, "Кессоны", m.get("name", code), dp, rp)

    for code, p in (cfg.get("pump_catalog") or {}).items():
        if code in ("pump_none", "pump_belamos_tf3_80"):
            continue
        _inspect_item(code, "Насосы", p.get("name", code), float(p.get("price", 0) or 0))

    for code, t in (cfg.get("tank_catalog") or {}).items():
        _inspect_item(code, "Гидробаки", t.get("name", code), float(t.get("price", 0) or 0))

    for it in (cfg.get("extra_catalog") or []):
        code = str(it.get("code") or "")
        _inspect_item(code, "Комплектующие", it.get("name", code), float(it.get("price", 0) or 0), float(it.get("retail_price", 0) or 0))

    # Проверяем персональные скидки клиентов на просадку маржи
    disc_map = users_discounts if isinstance(users_discounts, dict) else {}
    for ident, entry in disc_map.items():
        if not isinstance(entry, dict):
            continue
        pct = float(entry.get("percent", 0.0) or 0.0)
        if pct >= 0:
            continue
        factor = max(0.0, 1.0 + pct / 100.0)
        risky_items = []
        for r in rows:
            eff_price = r["sell_price"] * factor
            if eff_price > 0:
                eff_margin = ((eff_price - r["cost_price"]) / eff_price) * 100.0
                if eff_margin < min_pct:
                    risky_items.append(f"{r['name'][:26]} ({eff_margin:.1f}%)")
        if risky_items:
            warnings.append(
                f"⚠️ Клиент {ident} (скидка {pct:g}%): маржа ниже {min_pct:.0f}% на {len(risky_items)} поз. ({', '.join(risky_items[:3])})"
            )

    rows.sort(key=lambda x: x["margin_pct"])
    return {
        "min_margin_pct": min_pct,
        "tracked_count": len(rows),
        "low_margin_count": sum(1 for r in rows if r["is_low"]),
        "items": rows,
        "warnings": warnings[:25],
    }
