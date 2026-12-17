# -*- coding: utf-8 -*-
"""Десктопная ПК-версия «МИШКА» (/desk) и агрегирующие B2B SaaS API для дашборда, таймлайна, клиентов и склада."""
import csv
import datetime
import io
import json
import os
import secrets
import urllib.parse
from flask import Blueprint, jsonify, make_response, render_template, request, send_file

from admin_config import USERS_DISCOUNTS, get_full_config
from audit_store import get_audit_log
from blueprints.orders_bp import (
    _order_belongs_to_any_linked_identity,
    _serialize_order_for_ios,
)
from blueprints.shared import (
    IOS_USERS_DB,
    load_ios_users,
    require_roles,
    resolve_authenticated_actor,
)
from calc_module import ACTIVE_ORDERS, get_active_order, refresh_active_orders_from_db
from constants import WAREHOUSE_BASELINE_REVISION
from db_layer import db_session, init_db_and_migrate
from ios_auth_helpers import (
    ROLE_ADMIN,
    ROLE_FOREMAN,
    ROLE_PARTNER,
    ROLE_WAREHOUSE,
    foreman_assigned_to_order,
    get_partner_approval_status,
    normalize_phone_digits,
    normalize_role,
)
from order_drafts import list_abandoned_order_drafts, order_draft_stats
from stock_service import list_stock_items
from storage_utils import get_public_base_url
from warehouse_items import is_delivery_fee_item, is_physical_goods_item, sync_delivery_collected_flags

desk_bp = Blueprint("desk_bp", __name__)

RU_MONTHS = ["Янв", "Фев", "Мар", "Апр", "Май", "Июн", "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек"]


def _parse_dt(val) -> datetime.datetime | None:
    if not val:
        return None
    s = str(val).strip()
    if not s:
        return None
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%d",
        "%d.%m.%Y %H:%M:%S",
        "%d.%m.%Y %H:%M",
        "%d.%m.%Y",
    ):
        try:
            return datetime.datetime.strptime(s[:19] if "T" in fmt or " " in fmt else s[:10], fmt)
        except Exception:
            pass
    try:
        return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).replace(tzinfo=None)
    except Exception:
        return None


def _load_order_timestamps() -> dict[str, tuple[str, str]]:
    init_db_and_migrate()
    out = {}
    try:
        with db_session() as conn:
            for r in conn.execute("SELECT order_id, created_at, updated_at FROM orders"):
                out[str(r["order_id"])] = (str(r["created_at"] or ""), str(r["updated_at"] or ""))
    except Exception:
        pass
    return out


def _order_dt(oid: str, order: dict, ts_map: dict) -> datetime.datetime:
    c_str = str(order.get("created_at") or (ts_map.get(str(oid)) or ("", ""))[0] or "")
    dt = _parse_dt(c_str)
    if dt:
        return dt
    u_str = str(order.get("updated_at") or (ts_map.get(str(oid)) or ("", ""))[1] or "")
    dt = _parse_dt(u_str)
    if dt:
        return dt
    return datetime.datetime.now()


def _order_created_str(oid: str, order: dict, ts_map: dict) -> str:
    c_str = str(order.get("created_at") or (ts_map.get(str(oid)) or ("", ""))[0] or "").strip()
    if c_str:
        return c_str
    u_str = str(order.get("updated_at") or (ts_map.get(str(oid)) or ("", ""))[1] or "").strip()
    return u_str or ""


def _classify_item_bucket(it: dict) -> str:
    if is_delivery_fee_item(it) or str(it.get("category") or "").lower() == "delivery":
        return "delivery"
    if it.get("is_work") or str(it.get("category") or "").lower() in ("works", "work"):
        return "works"
    key = str(it.get("item_key") or it.get("code") or "").lower()
    name = str(it.get("name") or "").lower()
    if any(k in key or k in name for k in ("kesson", "кессон", "adapter", "адаптер", "оголов")):
        return "caisson"
    if any(k in key or k in name for k in ("pump", "насос", "tank", "бак", "га ", "гидроакк", "vfd", "частот", "реле", "автоматик")):
        return "pumps_tanks"
    return "accessories"


def _compute_priority(order: dict, raw_status: str) -> str:
    total = float(order.get("total_sum") or 0)
    if raw_status == "active" and (not order.get("warehouse_confirmed") or total >= 150000):
        return "high"
    if raw_status in ("active", "completed") and total >= 60000:
        return "medium"
    return "low"


def _period_bounds(period: str, now: datetime.datetime):
    p = (period or "month").strip().lower()
    if p == "week":
        cur_start = now - datetime.timedelta(days=7)
        prev_start = now - datetime.timedelta(days=14)
    elif p == "quarter":
        cur_start = now - datetime.timedelta(days=90)
        prev_start = now - datetime.timedelta(days=180)
    elif p == "year":
        cur_start = datetime.datetime(now.year, 1, 1)
        prev_start = datetime.datetime(now.year - 1, 1, 1)
    elif p == "all":
        cur_start = datetime.datetime(2000, 1, 1)
        prev_start = datetime.datetime(1999, 1, 1)
    else:
        p = "month"
        cur_start = now - datetime.timedelta(days=30)
        prev_start = now - datetime.timedelta(days=60)
    return p, cur_start, prev_start


def _pct_delta(cur: float, prev: float) -> float:
    if prev <= 0:
        return 100.0 if cur > 0 else 0.0
    return round(((cur - prev) / prev) * 100.0, 1)


@desk_bp.route("/desk")
@desk_bp.route("/desktop")
@desk_bp.route("/pc")
def serve_desktop_cabinet():
    from blueprints.core_bp import ASSET_VERSION

    resp = make_response(
        render_template(
            "desktop.html",
            asset_version=ASSET_VERSION,
            bundle_spec_revision=WAREHOUSE_BASELINE_REVISION,
        )
    )
    resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    resp.headers["Pragma"] = "no-cache"
    return resp


@desk_bp.route("/api/desk/dashboard", methods=["GET"])
def api_desk_dashboard():
    actor, err = require_roles(ROLE_ADMIN)
    if err:
        return err

    refresh_active_orders_from_db()
    ts_map = _load_order_timestamps()
    now = datetime.datetime.now()
    period, cur_start, prev_start = _period_bounds(request.args.get("period", "month"), now)

    cur_rev = prev_rev = 0.0
    cur_paid_rev = prev_paid_rev = 0.0
    cur_orders_cnt = prev_orders_cnt = 0
    active_count = 0
    pipeline_value = 0.0
    prev_pipeline_value = 0.0

    spark_rev = [0.0, 0.0, 0.0, 0.0]
    spark_orders = [0, 0, 0, 0]
    spark_paid = [0, 0, 0, 0]
    spark_pipe = [0.0, 0.0, 0.0, 0.0]

    buckets = {"caisson": 0.0, "pumps_tanks": 0.0, "works": 0.0, "delivery": 0.0, "accessories": 0.0}
    monthly = [
        {"month": i + 1, "label": RU_MONTHS[i], "revenue": 0.0, "paid_revenue": 0.0, "orders": 0, "works": 0.0}
        for i in range(12)
    ]

    active_deals = []
    all_non_cancelled = 0

    for oid, order in ACTIVE_ORDERS.items():
        if not isinstance(order, dict):
            continue
        raw_status = str(order.get("status") or "active").lower()
        total = float(order.get("total_sum") or 0.0)
        dt = _order_dt(oid, order, ts_map)
        created_str = _order_created_str(oid, order, ts_map)

        if dt.year == now.year and raw_status != "cancelled":
            m_idx = dt.month - 1
            monthly[m_idx]["revenue"] = round(monthly[m_idx]["revenue"] + total, 2)
            monthly[m_idx]["orders"] += 1
            monthly[m_idx]["works"] = round(monthly[m_idx]["works"] + float(order.get("works_subtotal") or 0.0), 2)
            if raw_status == "paid":
                monthly[m_idx]["paid_revenue"] = round(monthly[m_idx]["paid_revenue"] + total, 2)

        days_ago = (now - dt).days
        if 0 <= days_ago < 28 and raw_status != "cancelled":
            w_idx = 3 - min(3, days_ago // 7)
            spark_rev[w_idx] += total
            spark_orders[w_idx] += 1
            if raw_status == "paid":
                spark_paid[w_idx] += 1
            if raw_status in ("active", "completed"):
                spark_pipe[w_idx] += total

        if raw_status in ("active", "completed"):
            active_count += 1
            pipeline_value += total

        if raw_status != "cancelled":
            all_non_cancelled += 1
            if dt >= cur_start:
                cur_rev += total
                cur_orders_cnt += 1
                if raw_status == "paid":
                    cur_paid_rev += total
                items = order.get("items") or []
                if items:
                    for it in items:
                        b = _classify_item_bucket(it)
                        buckets[b] += float(it.get("price") or 0.0) * float(it.get("qty") or 1.0)
                else:
                    buckets["caisson"] += total
            elif prev_start <= dt < cur_start:
                prev_rev += total
                prev_orders_cnt += 1
                if raw_status == "paid":
                    prev_paid_rev += total
                if raw_status in ("active", "completed"):
                    prev_pipeline_value += total

        sync_delivery_collected_flags(order)
        raw_items = order.get("items") or []
        col_flags = order.get("collected") or []
        goods_cnt = 0
        col_cnt = 0
        for idx, it in enumerate(raw_items):
            if is_physical_goods_item(it):
                goods_cnt += 1
                if idx < len(col_flags) and col_flags[idx]:
                    col_cnt += 1

        active_deals.append({
            "id": str(oid),
            "clientName": str(order.get("client_name") or "Заказчик"),
            "phone": str(order.get("phone") or ""),
            "email": str(order.get("client_email") or (order.get("raw_data") or {}).get("email") or ""),
            "totalSum": round(total, 2),
            "internalStatus": raw_status,
            "warehouseConfirmed": bool(order.get("warehouse_confirmed")),
            "deliveryType": str(order.get("delivery_type") or "Самовывоз со склада"),
            "deliveryAddress": str(order.get("delivery_address") or order.get("delivery_info") or ""),
            "assignedForemanName": str(order.get("assigned_foreman_name") or ""),
            "createdAt": created_str,
            "priority": _compute_priority(order, raw_status),
            "goodsCount": goods_cnt,
            "collectedCount": col_cnt,
            "itemsCount": len(raw_items),
            "_sortId": int(oid) if str(oid).isdigit() else 0,
        })

    status_rank = {"active": 0, "completed": 1, "paid": 2, "cancelled": 3}
    active_deals.sort(key=lambda x: (status_rank.get(x["internalStatus"], 9), -x["_sortId"]))
    for d in active_deals:
        d.pop("_sortId", None)

    draft_stats = order_draft_stats()
    open_drafts = int(draft_stats.get("total") or 0)
    converted_drafts = int(draft_stats.get("converted") or 0)
    denom = max(1, all_non_cancelled + open_drafts)
    conversion_rate = round((all_non_cancelled / denom) * 100.0, 1)

    low_stock_items = list_stock_items(low_only=True)
    load_ios_users()
    pending_partners_count = sum(
        1 for _rec in IOS_USERS_DB.values()
        if isinstance(_rec, dict)
        and normalize_role(_rec.get("role")) == ROLE_PARTNER
        and get_partner_approval_status(_rec) == "pending"
    )

    margin_summary = None
    try:
        from margin_guard import evaluate_catalog_margins
        m_rep = evaluate_catalog_margins(get_full_config(include_all_discounts=False), users_discounts=USERS_DISCOUNTS)
        margin_summary = {
            "alerts_count": int(m_rep.get("alerts_count") or len(m_rep.get("alerts") or [])),
            "avg_margin_pct": m_rep.get("avg_margin_pct"),
            "min_margin_pct": m_rep.get("min_margin_pct"),
        }
    except Exception:
        margin_summary = None

    breakdown_total = sum(buckets.values()) or 1.0
    breakdown_list = [
        {"key": "caisson", "label": "Кессоны и адаптеры", "amount": round(buckets["caisson"], 2), "pct": round(buckets["caisson"] / breakdown_total * 100, 1), "color": "#2563EB"},
        {"key": "pumps_tanks", "label": "Насосы, баки и автоматика", "amount": round(buckets["pumps_tanks"], 2), "pct": round(buckets["pumps_tanks"] / breakdown_total * 100, 1), "color": "#10B981"},
        {"key": "works", "label": "Монтажные работы", "amount": round(buckets["works"], 2), "pct": round(buckets["works"] / breakdown_total * 100, 1), "color": "#84CC16"},
        {"key": "delivery", "label": "Доставка и комплектующие", "amount": round(buckets["delivery"] + buckets["accessories"], 2), "pct": round((buckets["delivery"] + buckets["accessories"]) / breakdown_total * 100, 1), "color": "#F59E0B"},
    ]

    spark_conv = [
        round((spark_paid[i] / max(1, spark_orders[i])) * 100, 1) if spark_orders[i] else 0
        for i in range(4)
    ]

    return jsonify({
        "status": "ok",
        "period": period,
        "year": now.year,
        "kpi": {
            "revenue": {
                "value": round(cur_rev, 2),
                "paid": round(cur_paid_rev, 2),
                "deltaPct": _pct_delta(cur_rev, prev_rev),
                "spark": [round(v, 0) for v in spark_rev],
            },
            "activeOrders": {
                "value": active_count,
                "periodTotal": cur_orders_cnt,
                "deltaPct": _pct_delta(cur_orders_cnt, prev_orders_cnt),
                "spark": spark_orders,
            },
            "conversionRate": {
                "value": conversion_rate,
                "openDrafts": open_drafts,
                "convertedDrafts": converted_drafts,
                "deltaPct": 0.0,
                "spark": spark_conv,
            },
            "pipelineValue": {
                "value": round(pipeline_value, 2),
                "deltaPct": _pct_delta(pipeline_value, prev_pipeline_value) if prev_pipeline_value > 0 else 0.0,
                "spark": [round(v, 0) for v in spark_pipe],
            },
        },
        "breakdown": {
            "total": round(cur_rev, 2),
            "segments": breakdown_list,
        },
        "monthly": monthly,
        "activeDeals": active_deals[:25],
        "draftStats": draft_stats,
        "lowStockCount": len(low_stock_items),
        "pendingPartnersCount": pending_partners_count,
        "marginSummary": margin_summary,
    }), 200


@desk_bp.route("/api/desk/orders/<order_id>/timeline", methods=["GET"])
def api_desk_order_timeline(order_id):
    actor = resolve_authenticated_actor()
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
    if actor.get("blocked"):
        return jsonify({"status": "error", "message": "Аккаунт заблокирован"}), 403

    role = normalize_role(actor.get("role"))
    refresh_active_orders_from_db()
    order, real_oid = get_active_order(order_id)
    if not order:
        return jsonify({"status": "error", "message": "Заказ не найден"}), 404

    if role == ROLE_FOREMAN and not foreman_assigned_to_order(order, actor):
        return jsonify({"status": "error", "message": "Нет доступа к этому заказу"}), 403
    if role == ROLE_PARTNER:
        if not _order_belongs_to_any_linked_identity(
            order,
            email=str(actor.get("email") or "").strip().lower(),
            phone=str(actor.get("phone") or "").strip(),
            user_id=str(actor.get("id") or "").strip(),
        ):
            return jsonify({"status": "error", "message": "Нет доступа к чужому заказу"}), 403

    ts_map = _load_order_timestamps()
    created_at, updated_at = ts_map.get(str(real_oid), ("", ""))
    created_at = str(order.get("created_at") or created_at or "")
    updated_at = str(order.get("updated_at") or updated_at or "")

    raw_status = str(order.get("status") or "active").lower()
    sync_delivery_collected_flags(order)
    items = order.get("items") or []
    col_flags = order.get("collected") or []
    goods_total = 0
    goods_collected = 0
    for idx, it in enumerate(items):
        if is_physical_goods_item(it):
            goods_total += 1
            if idx < len(col_flags) and col_flags[idx]:
                goods_collected += 1

    wh_confirmed = bool(order.get("warehouse_confirmed"))
    foreman_name = str(order.get("assigned_foreman_name") or "").strip()

    reservations = []
    photos_count = 0
    dispatch_slot = None
    audit_events = []
    init_db_and_migrate()
    with db_session() as conn:
        for r in conn.execute(
            """SELECT r.sku, r.qty, r.state, r.updated_at, s.name
               FROM order_reservations r
               LEFT JOIN stock_items s ON s.sku = r.sku
               WHERE r.order_id = ?""",
            (str(real_oid),),
        ):
            reservations.append({
                "sku": str(r["sku"]),
                "name": str(r["name"] or r["sku"]),
                "qty": float(r["qty"] or 0),
                "state": str(r["state"] or "reserved"),
                "updatedAt": str(r["updated_at"] or ""),
            })
        try:
            row_p = conn.execute("SELECT COUNT(*) AS c FROM media_files WHERE order_id = ?", (str(real_oid),)).fetchone()
            photos_count = int(row_p["c"] or 0) if row_p else 0
        except Exception:
            photos_count = 0
        try:
            row_d = conn.execute("SELECT * FROM dispatch_slots WHERE order_id = ?", (str(real_oid),)).fetchone()
            if row_d:
                dispatch_slot = dict(row_d)
        except Exception:
            dispatch_slot = None

    if role == ROLE_ADMIN:
        for ev in get_audit_log(limit=250):
            if str(ev.get("entity_id") or "") == str(real_oid):
                audit_events.append(ev)

    is_cancelled = raw_status == "cancelled"
    is_completed = raw_status in ("completed", "paid")
    is_paid = raw_status == "paid"
    all_goods_done = goods_total == 0 or goods_collected >= goods_total

    steps = [
        {
            "key": "placed",
            "title": "Заказ оформлен",
            "state": "done",
            "time": created_at or "Создан",
            "subtitle": f"{order.get('delivery_type') or 'Самовывоз'} · позиций: {len(items)}",
        },
        {
            "key": "confirmed",
            "title": "Подтверждён складом (резерв)",
            "state": "cancelled" if (is_cancelled and not wh_confirmed) else ("done" if (wh_confirmed or is_completed) else "current"),
            "time": (reservations[0]["updatedAt"] if reservations else ("Подтверждён" if wh_confirmed else "Ожидает")),
            "subtitle": f"В резерве позиций: {len(reservations)}" if reservations else ("Ожидает подтверждения кладовщика" if not wh_confirmed else "Резерв подтверждён"),
        },
        {
            "key": "packing",
            "title": "Комплектация на складе",
            "state": (
                "cancelled" if (is_cancelled and not is_completed)
                else ("done" if (is_completed or (wh_confirmed and all_goods_done))
                      else ("current" if wh_confirmed else "pending"))
            ),
            "time": "Собрано" if (is_completed or (wh_confirmed and all_goods_done)) else ("В процессе" if wh_confirmed else "Ожидает"),
            "subtitle": f"Собрано оборудования: {goods_collected} из {goods_total}",
        },
        {
            "key": "ready",
            "title": "Собран / Диспетчеризация",
            "state": (
                "cancelled" if is_cancelled
                else ("done" if is_completed else ("current" if (wh_confirmed and all_goods_done) else "pending"))
            ),
            "time": (dispatch_slot.get("scheduled_date") + " " + dispatch_slot.get("time_slot", "") if dispatch_slot else ("Готов к выдаче" if is_completed else "Ожидает")),
            "subtitle": (
                f"Рейс: {dispatch_slot.get('highway_zone') or ''} · {dispatch_slot.get('vehicle_or_crew') or foreman_name}"
                if dispatch_slot
                else (f"Бригадир: {foreman_name}" if foreman_name else (order.get("delivery_address") or order.get("delivery_info") or "Склад ПК «МИШКА»"))
            ),
        },
        {
            "key": "delivery",
            "title": "Доставка / Монтаж",
            "state": "cancelled" if is_cancelled else ("done" if is_paid else ("current" if raw_status == "completed" else "pending")),
            "time": "Выполнено" if is_paid else ("В пути / на объекте" if raw_status == "completed" else "Ожидает"),
            "subtitle": f"Фотоотчёт: {photos_count} фото" if photos_count else ("Ожидает фотоотчёт / выдачу" if order.get("has_works") else "Выдача клиенту"),
        },
        {
            "key": "paid",
            "title": "Заказ отменён" if is_cancelled else "Оплата и закрытие",
            "state": "cancelled" if is_cancelled else ("done" if is_paid else "pending"),
            "time": updated_at if (is_paid or is_cancelled) else "Ожидает",
            "subtitle": (
                f"Причина: {order.get('cancel_reason') or 'Не указана'}"
                if is_cancelled
                else (
                    "Статус оплаты скрыт для роли склада"
                    if role == ROLE_WAREHOUSE
                    else (
                        f"Оплачено ({order.get('payment_method') or 'Оплата подтверждена'})"
                        if is_paid
                        else f"К оплате: {float(order.get('total_sum') or 0):,.0f} ₽".replace(",", " ")
                    )
                )
            ),
        },
    ]

    order_dto = _serialize_order_for_ios(real_oid, order, viewer_role=role)
    order_dto["createdAt"] = created_at
    order_dto["updatedAt"] = updated_at
    order_dto["photosCount"] = photos_count

    return jsonify({
        "status": "ok",
        "order": order_dto,
        "steps": steps,
        "reservations": reservations,
        "dispatch": dispatch_slot,
        "audit": audit_events[:20],
    }), 200


def _build_clients_index():
    load_ios_users()
    refresh_active_orders_from_db()
    ts_map = _load_order_timestamps()
    drafts = list_abandoned_order_drafts(limit=500)

    clients = {}
    lookup_email = {}
    lookup_phone = {}
    lookup_uid = {}

    def _find_or_create(*, uid="", email="", phone="", name="", company="", role="partner", approval="approved", registered_at="", blocked=False):
        uid_s = str(uid or "").strip()
        if uid_s == "0":
            uid_s = ""
        em_s = str(email or "").strip().lower()
        ph_norm = normalize_phone_digits(phone or "")
        ph_key = ph_norm[-10:] if len(ph_norm) >= 10 else ""

        key = None
        if em_s and em_s in lookup_email:
            key = lookup_email[em_s]
        elif uid_s and uid_s in lookup_uid:
            key = lookup_uid[uid_s]
        elif ph_key and ph_key in lookup_phone:
            key = lookup_phone[ph_key]

        if not key:
            key = em_s or (f"tg_{uid_s}" if uid_s else (f"ph_{ph_key}" if ph_key else f"nm_{(name or 'client').strip().lower()}"))
            clients[key] = {
                "key": key,
                "id": uid_s,
                "email": em_s,
                "phone": str(phone or "").strip(),
                "name": str(name or "").strip() or (em_s.split("@")[0] if em_s else "Клиент"),
                "company": str(company or "").strip(),
                "role": role,
                "approvalStatus": approval,
                "registeredAt": str(registered_at or ""),
                "blocked": bool(blocked),
                "discountPct": 0.0,
                "discountNote": "",
                "orders": [],
                "drafts": [],
                "addresses": [],
                "totalRevenue": 0.0,
                "paidRevenue": 0.0,
                "activeOrdersCount": 0,
                "lastOrderAt": "",
            }
        rec = clients[key]
        if uid_s and not rec["id"]:
            rec["id"] = uid_s
        if em_s and not rec["email"]:
            rec["email"] = em_s
        if phone and (not rec["phone"] or rec["phone"] == "Не указан"):
            rec["phone"] = str(phone).strip()
        if name and (not rec["name"] or rec["name"] in ("Клиент", "Заказчик", "Партнёр")):
            rec["name"] = str(name).strip()
        if company and not rec["company"]:
            rec["company"] = str(company).strip()

        if em_s:
            lookup_email[em_s] = key
        if uid_s:
            lookup_uid[uid_s] = key
        if ph_key:
            lookup_phone[ph_key] = key
        return rec

    for email, u in IOS_USERS_DB.items():
        if not isinstance(u, dict):
            continue
        r = normalize_role(u.get("role"))
        if r in (ROLE_ADMIN, ROLE_WAREHOUSE, ROLE_FOREMAN):
            continue
        _find_or_create(
            uid=u.get("id"),
            email=u.get("email") or email,
            phone=u.get("phone"),
            name=u.get("name"),
            company=u.get("company"),
            role=r,
            approval=get_partner_approval_status(u),
            registered_at=u.get("registered_at") or "",
            blocked=bool(u.get("blocked")),
        )

    for oid, order in ACTIVE_ORDERS.items():
        if not isinstance(order, dict):
            continue
        raw = order.get("raw_data") or {}
        rec = _find_or_create(
            uid=order.get("client_id"),
            email=order.get("client_email") or raw.get("email"),
            phone=order.get("phone"),
            name=order.get("client_name"),
            company=raw.get("company") or "",
        )
        created_str = _order_created_str(oid, order, ts_map)
        st = str(order.get("status") or "active").lower()
        total = float(order.get("total_sum") or 0.0)
        rec["orders"].append({
            "id": str(oid),
            "createdAt": created_str,
            "status": st,
            "totalSum": round(total, 2),
            "goodsSubtotal": round(float(order.get("goods_subtotal") or 0.0), 2),
            "worksSubtotal": round(float(order.get("works_subtotal") or 0.0), 2),
            "deliveryType": str(order.get("delivery_type") or ""),
            "deliveryAddress": str(order.get("delivery_address") or order.get("delivery_info") or ""),
            "yandexNavURL": str(order.get("yandex_navi_url") or raw.get("yandex_navi_url") or ""),
            "paymentMethod": str(order.get("payment_method") or ""),
            "itemsCount": len(order.get("items") or []),
            "hasWorks": bool(order.get("has_works") or order.get("is_works")),
        })
        if st != "cancelled":
            rec["totalRevenue"] = round(rec["totalRevenue"] + total, 2)
        if st == "paid":
            rec["paidRevenue"] = round(rec["paidRevenue"] + total, 2)
        if st in ("active", "completed"):
            rec["activeOrdersCount"] += 1
        if created_str and created_str > rec["lastOrderAt"]:
            rec["lastOrderAt"] = created_str
        addr = str(order.get("delivery_address") or "").strip()
        if addr and not any(a["address"] == addr for a in rec["addresses"]):
            rec["addresses"].append({
                "address": addr,
                "yandexNavURL": str(order.get("yandex_navi_url") or raw.get("yandex_navi_url") or ""),
            })

    for dr in drafts:
        rec = _find_or_create(
            uid=dr.get("user_id"),
            email=dr.get("email"),
            phone=dr.get("phone"),
            name=dr.get("client_name"),
        )
        rec["drafts"].append({
            "draftId": str(dr.get("draft_id") or ""),
            "title": str(dr.get("title") or "Черновик"),
            "totalSum": round(float(dr.get("total_sum") or 0.0), 2),
            "updatedTs": float(dr.get("updated_ts") or 0.0),
            "reminderStage": int(dr.get("reminder_stage") or 0),
            "itemsCount": len((dr.get("state") or {}).get("items") or []),
        })

    for rec in clients.values():
        keys_to_try = [rec["id"], rec["email"], normalize_phone_digits(rec["phone"])]
        for k in keys_to_try:
            if not k:
                continue
            d_ent = USERS_DISCOUNTS.get(str(k)) or USERS_DISCOUNTS.get(str(k).lower())
            if isinstance(d_ent, dict):
                rec["discountPct"] = float(d_ent.get("percent") or 0.0)
                rec["discountNote"] = str(d_ent.get("note") or "")
                break
        rec["orders"].sort(key=lambda o: int(o["id"]) if str(o["id"]).isdigit() else 0, reverse=True)

    return clients


@desk_bp.route("/api/desk/clients", methods=["GET"])
def api_desk_clients_list():
    actor, err = require_roles(ROLE_ADMIN)
    if err:
        return err
    q = str(request.args.get("q") or "").strip().lower()
    clients = _build_clients_index()
    rows = []
    for c in clients.values():
        if q:
            hay = f"{c['name']} {c['company']} {c['email']} {c['phone']} {c['id']}".lower()
            if q not in hay:
                continue
        rows.append({
            "key": c["key"],
            "id": c["id"],
            "name": c["name"],
            "company": c["company"],
            "email": c["email"],
            "phone": c["phone"],
            "role": c["role"],
            "approvalStatus": c["approvalStatus"],
            "blocked": c["blocked"],
            "discountPct": c["discountPct"],
            "discountNote": c["discountNote"],
            "ordersCount": len(c["orders"]),
            "activeOrdersCount": c["activeOrdersCount"],
            "draftsCount": len(c["drafts"]),
            "totalRevenue": c["totalRevenue"],
            "paidRevenue": c["paidRevenue"],
            "lastOrderAt": c["lastOrderAt"],
            "primaryAddress": c["addresses"][0]["address"] if c["addresses"] else "",
        })
    rows.sort(key=lambda x: (x["totalRevenue"], x["ordersCount"], x["lastOrderAt"]), reverse=True)
    return jsonify({"status": "ok", "data": rows}), 200


@desk_bp.route("/api/desk/clients/<path:client_key>", methods=["GET"])
def api_desk_client_detail(client_key):
    actor, err = require_roles(ROLE_ADMIN)
    if err:
        return err
    decoded_key = urllib.parse.unquote(client_key)
    clients = _build_clients_index()
    rec = clients.get(decoded_key) or clients.get(client_key)
    if not rec:
        return jsonify({"status": "error", "message": "Контрагент не найден"}), 404

    files = []
    for o in rec["orders"]:
        oid = o["id"]
        files.append({
            "orderId": oid,
            "type": "mounting_pdf",
            "title": f"Монтажная карточка #{oid} (PDF)",
            "url": f"/api/v2/orders/{oid}/mounting_card.pdf",
            "date": o["createdAt"],
        })
        files.append({
            "orderId": oid,
            "type": "mounting_xlsx",
            "title": f"Монтажная карточка #{oid} (Excel)",
            "url": f"/api/v2/orders/{oid}/mounting_card.xlsx",
            "date": o["createdAt"],
        })

    totals = {
        "ordersCount": len(rec["orders"]),
        "totalRevenue": rec["totalRevenue"],
        "paidRevenue": rec["paidRevenue"],
        "unpaidRevenue": round(max(0.0, rec["totalRevenue"] - rec["paidRevenue"]), 2),
        "draftsCount": len(rec["drafts"]),
    }
    return jsonify({
        "status": "ok",
        "client": {
            "key": rec["key"],
            "id": rec["id"],
            "name": rec["name"],
            "company": rec["company"],
            "email": rec["email"],
            "phone": rec["phone"],
            "role": rec["role"],
            "approvalStatus": rec["approvalStatus"],
            "registeredAt": rec["registeredAt"],
            "blocked": rec["blocked"],
            "discountPct": rec["discountPct"],
            "discountNote": rec["discountNote"],
            "addresses": rec["addresses"],
        },
        "orders": rec["orders"],
        "drafts": rec["drafts"],
        "files": files,
        "totals": totals,
    }), 200


@desk_bp.route("/api/desk/stock/summary", methods=["GET"])
def api_desk_stock_summary():
    actor, err = require_roles(ROLE_ADMIN, ROLE_WAREHOUSE)
    if err:
        return err

    init_db_and_migrate()
    refresh_active_orders_from_db()
    items = list_stock_items()

    reservations = []
    active_res = 0
    committed_res = 0
    released_res = 0
    active_units = 0.0

    with db_session() as conn:
        rows = conn.execute(
            """SELECT r.order_id, r.sku, r.qty, r.state, r.updated_at,
                      s.name AS item_name, s.category, s.stock_qty, s.reserved_qty
               FROM order_reservations r
               LEFT JOIN stock_items s ON s.sku = r.sku
               ORDER BY r.updated_at DESC
               LIMIT 300"""
        ).fetchall()
        for r in rows:
            st = str(r["state"] or "reserved").lower()
            qty = float(r["qty"] or 0)
            if st == "reserved":
                active_res += 1
                active_units += qty
            elif st == "committed":
                committed_res += 1
            else:
                released_res += 1

            oid = str(r["order_id"] or "")
            ord_obj = ACTIVE_ORDERS.get(oid) or {}
            reservations.append({
                "orderId": oid,
                "clientName": str(ord_obj.get("client_name") or f"Заказ #{oid}"),
                "orderStatus": str(ord_obj.get("status") or ""),
                "sku": str(r["sku"]),
                "name": str(r["item_name"] or r["sku"]),
                "category": str(r["category"] or "accessories"),
                "qty": qty,
                "state": st,
                "stockQty": float(r["stock_qty"] or 0),
                "reservedQty": float(r["reserved_qty"] or 0),
                "updatedAt": str(r["updated_at"] or ""),
            })

    total_res = active_res + committed_res + released_res
    low_count = sum(1 for x in items if x.get("is_low"))
    tracked_count = sum(
        1 for x in items
        if float(x.get("stock_qty") or 0) > 0 or float(x.get("reserved_qty") or 0) > 0 or float(x.get("min_stock") or 0) > 0
    )

    return jsonify({
        "status": "ok",
        "kpi": {
            "totalReservations": total_res,
            "activeReservations": active_res,
            "committedReservations": committed_res,
            "releasedReservations": released_res,
            "activeUnits": round(active_units, 2),
            "totalSkus": len(items),
            "trackedSkus": tracked_count,
            "lowStockCount": low_count,
        },
        "donut": [
            {"key": "reserved", "label": "Активные резервы", "value": active_res, "color": "#10B981"},
            {"key": "committed", "label": "Отгружено / списано", "value": committed_res, "color": "#2563EB"},
            {"key": "released", "label": "Снято / отменено", "value": released_res, "color": "#CBD5E1"},
        ],
        "reservations": reservations,
        "items": items,
    }), 200


@desk_bp.route("/api/desk/export/orders.csv", methods=["GET"])
def api_desk_export_orders_csv():
    actor, err = require_roles(ROLE_ADMIN)
    if err:
        return err

    refresh_active_orders_from_db()
    ts_map = _load_order_timestamps()
    status_filter = str(request.args.get("status") or "").strip().lower()
    q = str(request.args.get("q") or "").strip().lower()

    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow([
        "ID заказа",
        "Дата создания",
        "Статус",
        "Клиент",
        "Телефон",
        "Email",
        "Сумма (₽)",
        "Товары (₽)",
        "Работы (₽)",
        "Доставка",
        "Адрес",
        "Бригадир",
        "Способ оплаты",
        "Подтверждён складом",
    ])

    oids = sorted(ACTIVE_ORDERS.keys(), key=lambda x: int(x) if str(x).isdigit() else 0, reverse=True)
    for oid in oids:
        o = ACTIVE_ORDERS.get(oid)
        if not isinstance(o, dict):
            continue
        st = str(o.get("status") or "active").lower()
        if status_filter and st != status_filter:
            continue
        raw = o.get("raw_data") or {}
        if q:
            hay = f"{oid} {o.get('client_name','')} {o.get('phone','')} {o.get('delivery_address','')} {o.get('assigned_foreman_name','')}".lower()
            if q not in hay:
                continue
        writer.writerow([
            str(oid),
            _order_created_str(oid, o, ts_map),
            st,
            str(o.get("client_name") or ""),
            str(o.get("phone") or ""),
            str(o.get("client_email") or raw.get("email") or ""),
            f"{float(o.get('total_sum') or 0):.2f}",
            f"{float(o.get('goods_subtotal') or 0):.2f}",
            f"{float(o.get('works_subtotal') or 0):.2f}",
            str(o.get("delivery_type") or ""),
            str(o.get("delivery_address") or o.get("delivery_info") or ""),
            str(o.get("assigned_foreman_name") or ""),
            str(o.get("payment_method") or ""),
            "Да" if o.get("warehouse_confirmed") else "Нет",
        ])

    csv_bytes = buf.getvalue().encode("utf-8-sig")
    return send_file(
        io.BytesIO(csv_bytes),
        mimetype="text/csv; charset=utf-8",
        as_attachment=True,
        download_name=f"mishka_orders_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.csv",
    )


def create_browser_handoff_url(
    user_id: str,
    *,
    email: str = "",
    name: str = "",
    role: str = ROLE_ADMIN,
    base_url: str = "",
    ttl_seconds: int = 300,
) -> tuple[str, str]:
    """Создаёт одноразовый handoff-токен в SQLite и возвращает (full_url, raw_code)."""
    from db_layer import db_store_session
    from ios_auth_helpers import hash_token

    uid = str(user_id or "").strip()
    em = str(email or "").strip().lower()
    clean_name = str(name or "").replace("|", " ").strip()[:80]
    norm_role = normalize_role(role)

    code = f"mkh_{secrets.token_urlsafe(32)}"
    db_store_session(
        hash_token(code),
        user_email=f"handoff:{em}|{clean_name}",
        user_id=uid,
        role=norm_role,
        ttl_seconds=max(60, int(ttl_seconds or 300)),
    )

    base = (str(base_url or "").strip().rstrip("/") or get_public_base_url())
    if base.startswith("http://") and "onrender.com" in base:
        base = "https://" + base[len("http://"):]
    from desk_links import desktop_url
    return desktop_url(base, code), code


@desk_bp.route("/api/desk/browser_handoff", methods=["POST"])
def api_desk_browser_handoff():
    """Создаёт одноразовую ссылку (TTL 180 сек) для бесшовного открытия /desk во внешнем браузере на весь экран."""
    data = request.json if request.is_json else {}
    actor = resolve_authenticated_actor(data or {})
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
    if actor.get("blocked"):
        return jsonify({"status": "error", "message": "Аккаунт заблокирован"}), 403

    base = get_public_base_url(request_url_root=request.url_root)
    fwd_proto = str(request.headers.get("X-Forwarded-Proto") or "").split(",")[0].strip().lower()
    if base.startswith("http://") and (fwd_proto == "https" or "onrender.com" in base):
        base = "https://" + base[len("http://"):]

    url, _ = create_browser_handoff_url(
        str(actor.get("id") or ""),
        email=str(actor.get("email") or ""),
        name=str(actor.get("name") or ""),
        role=normalize_role(actor.get("role")),
        base_url=base,
        ttl_seconds=180,
    )
    return jsonify({
        "status": "ok",
        "url": url,
        "expires_in": 180,
    }), 200


@desk_bp.route("/api/desk/browser_handoff/exchange", methods=["POST"])
def api_desk_browser_handoff_exchange():
    """Обменивает одноразовый код перехода на постоянный Bearer-токен для браузера."""
    from blueprints.shared import builtin_staff_accounts_live
    from db_layer import db_lookup_session, db_revoke_session
    from ios_auth_helpers import hash_token, issue_session_token, user_payload_from_record

    data = request.json if request.is_json else {}
    code = str((data or {}).get("handoff") or "").strip()
    if not code or len(code) < 16:
        return jsonify({"status": "error", "message": "Некорректный код перехода"}), 400

    th = hash_token(code)
    sess = db_lookup_session(th)
    if not sess:
        return jsonify({"status": "error", "message": "Ссылка для входа устарела или уже использована"}), 401

    raw_em_field = str(sess.get("user_email") or "")
    if not raw_em_field.startswith("handoff:"):
        return jsonify({"status": "error", "message": "Некорректный тип токена"}), 401

    # Немедленно гасим одноразовый код
    db_revoke_session(th)

    tail = raw_em_field[len("handoff:"):]
    em_part, name_part = (tail.split("|", 1) + [""])[:2]
    em_norm = em_part.strip().lower()
    uid = str(sess.get("user_id") or "").strip()

    load_ios_users()
    merged = {**builtin_staff_accounts_live(), **IOS_USERS_DB}

    actor = None
    if em_norm and em_norm in merged and not merged[em_norm].get("blocked"):
        actor = dict(merged[em_norm])
        actor["role"] = normalize_role(actor.get("role"))

    if not actor and uid:
        try:
            from staff_env_roles import resolve_env_role_for_tg_id
            env_actor = resolve_env_role_for_tg_id(uid)
            if env_actor:
                actor = dict(env_actor)
        except Exception:
            pass

    if not actor and uid:
        for rec in merged.values():
            if str(rec.get("id") or "").strip() == uid and not rec.get("blocked"):
                actor = dict(rec)
                actor["role"] = normalize_role(actor.get("role"))
                break

    if not actor:
        actor = {
            "id": uid or em_norm,
            "email": em_norm,
            "name": name_part or "Пользователь",
            "role": normalize_role(sess.get("role", ROLE_PARTNER)),
            "approval_status": "approved",
        }

    if actor.get("blocked"):
        return jsonify({"status": "error", "message": "Аккаунт заблокирован"}), 403

    sess_email_key = str(actor.get("email") or "").strip().lower() or f"tg_session:{actor.get('id') or uid}"
    session_token = issue_session_token(
        str(actor.get("id") or uid or sess_email_key),
        email=sess_email_key,
        role=normalize_role(actor.get("role")),
    )
    actor_with_tok = dict(actor)
    actor_with_tok["token"] = session_token
    payload = user_payload_from_record(actor_with_tok)
    payload["token"] = session_token
    return jsonify({"status": "ok", "data": payload}), 200
