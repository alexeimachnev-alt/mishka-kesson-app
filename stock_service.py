# -*- coding: utf-8 -*-
"""
Складской учёт, авторезерв позиций под заказы и уведомления о неснижаемом остатке.
"""
import datetime
import os
from db_layer import init_db_and_migrate, db_session
from warehouse_items import is_physical_goods_item


def _now_str() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def bootstrap_stock_from_catalog(cfg: dict):
    init_db_and_migrate()
    now = _now_str()
    entries = []
    for code, m in (cfg.get("kesson_models") or {}).items():
        if code == "kesson_long":
            continue
        entries.append((str(code), str(m.get("name", code)), "caisson"))
    for code, p in (cfg.get("pump_catalog") or {}).items():
        if code in ("pump_none", "pump_belamos_tf3_80"):
            continue
        entries.append((str(code), str(p.get("name", code)), "pump"))
    for code, t in (cfg.get("tank_catalog") or {}).items():
        entries.append((str(code), str(t.get("name", code)), "tank"))
    for it in (cfg.get("extra_catalog") or []):
        entries.append((str(it.get("code", "")), str(it.get("name", "")), "accessories"))

    with db_session() as conn:
        for sku, name, cat in entries:
            if not sku:
                continue
            row = conn.execute("SELECT sku, name FROM stock_items WHERE sku = ?", (sku,)).fetchone()
            if not row:
                conn.execute(
                    """INSERT INTO stock_items (sku, name, category, stock_qty, reserved_qty, min_stock, low_alert_sent, updated_at)
                       VALUES (?, ?, ?, 0, 0, 0, 0, ?)""",
                    (sku, name, cat, now),
                )
            elif name and row["name"] != name:
                conn.execute("UPDATE stock_items SET name = ?, category = ? WHERE sku = ?", (name, cat, sku))


def get_stock_item(sku: str) -> dict | None:
    init_db_and_migrate()
    with db_session() as conn:
        row = conn.execute("SELECT * FROM stock_items WHERE sku = ?", (str(sku),)).fetchone()
        if not row:
            return None
        d = dict(row)
        d["available_qty"] = round(float(d["stock_qty"] or 0) - float(d["reserved_qty"] or 0), 2)
        return d


def list_stock_items(category: str = "", low_only: bool = False) -> list:
    init_db_and_migrate()
    with db_session() as conn:
        if category:
            rows = conn.execute("SELECT * FROM stock_items WHERE category = ? ORDER BY name", (category,)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM stock_items ORDER BY category, name").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            avail = round(float(d["stock_qty"] or 0) - float(d["reserved_qty"] or 0), 2)
            d["available_qty"] = avail
            d["is_low"] = bool(float(d["min_stock"] or 0) > 0 and avail <= float(d["min_stock"] or 0))
            if low_only and not d["is_low"]:
                continue
            out.append(d)
        return out


def get_public_stock_map() -> dict:
    init_db_and_migrate()
    out = {}
    with db_session() as conn:
        for r in conn.execute("SELECT sku, stock_qty, reserved_qty, min_stock FROM stock_items"):
            stock_q = float(r["stock_qty"] or 0)
            res_q = float(r["reserved_qty"] or 0)
            avail = round(stock_q - res_q, 2)
            out[str(r["sku"])] = {
                "stock_qty": stock_q,
                "reserved_qty": res_q,
                "available_qty": avail,
                "min_stock": float(r["min_stock"] or 0),
                "tracked": stock_q > 0 or res_q > 0 or float(r["min_stock"] or 0) > 0,
            }
    return out


def set_stock_levels(sku: str, *, name: str = "", category: str = "", stock_qty: float = None, min_stock: float = None, delta_qty: float = None) -> dict:
    init_db_and_migrate()
    sku_s = str(sku or "").strip()
    now = _now_str()
    with db_session() as conn:
        row = conn.execute("SELECT * FROM stock_items WHERE sku = ?", (sku_s,)).fetchone()
        if not row:
            cur_stock = 0.0
            cur_res = 0.0
            cur_min = 0.0
            cur_name = name or sku_s
            cur_cat = category or "accessories"
            alert_sent = 0
        else:
            cur_stock = float(row["stock_qty"] or 0)
            cur_res = float(row["reserved_qty"] or 0)
            cur_min = float(row["min_stock"] or 0)
            cur_name = name or str(row["name"] or sku_s)
            cur_cat = category or str(row["category"] or "accessories")
            alert_sent = int(row["low_alert_sent"] or 0)

        if delta_qty is not None:
            cur_stock = max(0.0, round(cur_stock + float(delta_qty), 2))
        elif stock_qty is not None:
            cur_stock = max(0.0, round(float(stock_qty), 2))

        if min_stock is not None:
            cur_min = max(0.0, round(float(min_stock), 2))

        avail = round(cur_stock - cur_res, 2)
        if avail > cur_min:
            alert_sent = 0

        conn.execute(
            """INSERT OR REPLACE INTO stock_items
               (sku, name, category, stock_qty, reserved_qty, min_stock, low_alert_sent, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (sku_s, cur_name, cur_cat, cur_stock, cur_res, cur_min, alert_sent, now),
        )

    _check_and_alert_low_stock([sku_s])
    return get_stock_item(sku_s)


def _aggregate_physical_items(items: list) -> dict[str, tuple[float, str]]:
    agg = {}
    for it in items or []:
        if not is_physical_goods_item(it):
            continue
        sku = str(it.get("item_key") or it.get("code") or "").strip()
        if not sku or sku == "pump_none":
            continue
        qty = float(it.get("qty", 0) or 0)
        if qty <= 0:
            continue
        prev_q, prev_name = agg.get(sku, (0.0, str(it.get("name", sku))))
        agg[sku] = (round(prev_q + qty, 3), prev_name)
    return agg


def reserve_stock_for_order(order_id: str, items: list):
    init_db_and_migrate()
    oid = str(order_id or "").strip()
    if not oid:
        return
    agg = _aggregate_physical_items(items)
    if not agg:
        return
    now = _now_str()
    touched = []
    with db_session() as conn:
        for sku, (qty, name) in agg.items():
            existing_res = conn.execute(
                "SELECT qty, state FROM order_reservations WHERE order_id = ? AND sku = ?",
                (oid, sku),
            ).fetchone()
            if existing_res and existing_res["state"] == "reserved":
                continue
            row = conn.execute("SELECT * FROM stock_items WHERE sku = ?", (sku,)).fetchone()
            if not row:
                conn.execute(
                    """INSERT INTO stock_items (sku, name, category, stock_qty, reserved_qty, min_stock, low_alert_sent, updated_at)
                       VALUES (?, ?, 'accessories', 0, ?, 0, 0, ?)""",
                    (sku, name, qty, now),
                )
            else:
                stock_qty = float(row["stock_qty"] or 0)
                reserved_qty = float(row["reserved_qty"] or 0)
                available = round(stock_qty - reserved_qty, 3)
                tracked = stock_qty > 0 or reserved_qty > 0 or float(row["min_stock"] or 0) > 0
                if tracked and available < qty:
                    raise ValueError(f"Недостаточно остатка по позиции «{name}» ({sku}): доступно {available:g}, требуется {qty:g}")
                new_res = round(float(row["reserved_qty"] or 0) + qty, 3)
                conn.execute(
                    "UPDATE stock_items SET reserved_qty = ?, updated_at = ? WHERE sku = ?",
                    (new_res, now, sku),
                )
            conn.execute(
                """INSERT OR REPLACE INTO order_reservations (order_id, sku, qty, state, updated_at)
                   VALUES (?, ?, ?, 'reserved', ?)""",
                (oid, sku, qty, now),
            )
            touched.append(sku)
    _check_and_alert_low_stock(touched)


def commit_stock_on_paid(order_id: str):
    init_db_and_migrate()
    oid = str(order_id or "").strip()
    if not oid:
        return
    now = _now_str()
    with db_session() as conn:
        rows = conn.execute(
            "SELECT sku, qty FROM order_reservations WHERE order_id = ? AND state = 'reserved'",
            (oid,),
        ).fetchall()
        for r in rows:
            sku = str(r["sku"])
            qty = float(r["qty"] or 0)
            st_row = conn.execute("SELECT stock_qty, reserved_qty FROM stock_items WHERE sku = ?", (sku,)).fetchone()
            if st_row:
                new_stock = max(0.0, round(float(st_row["stock_qty"] or 0) - qty, 3))
                new_res = max(0.0, round(float(st_row["reserved_qty"] or 0) - qty, 3))
                conn.execute(
                    "UPDATE stock_items SET stock_qty = ?, reserved_qty = ?, updated_at = ? WHERE sku = ?",
                    (new_stock, new_res, now, sku),
                )
            conn.execute(
                "UPDATE order_reservations SET state = 'committed', updated_at = ? WHERE order_id = ? AND sku = ?",
                (now, oid, sku),
            )


def release_stock_on_cancel(order_id: str):
    init_db_and_migrate()
    oid = str(order_id or "").strip()
    if not oid:
        return
    now = _now_str()
    with db_session() as conn:
        rows = conn.execute(
            "SELECT sku, qty FROM order_reservations WHERE order_id = ? AND state = 'reserved'",
            (oid,),
        ).fetchall()
        for r in rows:
            sku = str(r["sku"])
            qty = float(r["qty"] or 0)
            st_row = conn.execute("SELECT reserved_qty, stock_qty, min_stock FROM stock_items WHERE sku = ?", (sku,)).fetchone()
            if st_row:
                new_res = max(0.0, round(float(st_row["reserved_qty"] or 0) - qty, 3))
                avail = round(float(st_row["stock_qty"] or 0) - new_res, 3)
                if avail > float(st_row["min_stock"] or 0):
                    conn.execute(
                        "UPDATE stock_items SET reserved_qty = ?, low_alert_sent = 0, updated_at = ? WHERE sku = ?",
                        (new_res, now, sku),
                    )
                else:
                    conn.execute(
                        "UPDATE stock_items SET reserved_qty = ?, updated_at = ? WHERE sku = ?",
                        (new_res, now, sku),
                    )
            conn.execute(
                "UPDATE order_reservations SET state = 'released', updated_at = ? WHERE order_id = ? AND sku = ?",
                (now, oid, sku),
            )


def sync_stock_on_order_items_changed(order_id: str, new_items: list):
    release_stock_on_cancel(order_id)
    reserve_stock_for_order(order_id, new_items)


def _check_and_alert_low_stock(skus: list):
    if not skus:
        return
    alerts = []
    with db_session() as conn:
        for sku in set(skus):
            row = conn.execute("SELECT * FROM stock_items WHERE sku = ?", (sku,)).fetchone()
            if not row:
                continue
            min_s = float(row["min_stock"] or 0)
            stock_q = float(row["stock_qty"] or 0)
            res_q = float(row["reserved_qty"] or 0)
            avail = round(stock_q - res_q, 2)
            if min_s > 0 and avail <= min_s and int(row["low_alert_sent"] or 0) == 0:
                conn.execute("UPDATE stock_items SET low_alert_sent = 1 WHERE sku = ?", (sku,))
                alerts.append((str(row["name"] or sku), sku, avail, min_s, res_q))

    if not alerts:
        return

    lines = ["⚠️ <b>Склад «МИШКА»: достигнут неснижаемый остаток!</b>\n"]
    for name, sku, avail, min_s, res_q in alerts:
        lines.append(
            f"• <b>{name}</b> (<code>{sku}</code>)\n"
            f"   └ Свободно: <b>{avail:g}</b> (в резерве: {res_q:g}, минимум: {min_s:g})"
        )
    msg_text = "\n".join(lines)

    try:
        import requests
        bot_token = (os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("BOT_TOKEN") or "").strip()
        if bot_token and not bot_token.startswith("0:"):
            admin_ids = [
                int(os.getenv("ADMIN_CHAT_ID", "551209811")),
                int(os.getenv("SECOND_ADMIN_CHAT_ID", "840231919")),
                int(os.getenv("THIRD_ADMIN_CHAT_ID", "447208738")),
            ]
            for aid in set(admin_ids):
                try:
                    requests.post(
                        f"https://api.telegram.org/bot{bot_token}/sendMessage",
                        json={"chat_id": aid, "text": msg_text, "parse_mode": "HTML"},
                        timeout=8,
                    )
                except Exception:
                    pass
    except Exception:
        pass
