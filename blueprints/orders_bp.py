# -*- coding: utf-8 -*-
"""Маршруты расчёта смет, доставки, PDF-КП, облачных черновиков, истории заказов и сборки на складе."""
import io as _io
from flask import Blueprint, request, jsonify, send_file
try:
    from telebot import types as tele_types
except Exception:
    tele_types = None

from blueprints.shared import (
    IOS_USERS_DB,
    BUILTIN_STAFF_ACCOUNTS,
    TELEGRAM_ACTIVE,
    bot,
    load_ios_users,
    builtin_staff_accounts_live,
    resolve_authenticated_actor,
)
from calc_module import (
    build_order_payload,
    make_warehouse_keyboard,
    update_sheet_status,
    get_items_for_order,
    OrderValidationError,
    recompute_order_composition_flags,
    ACTIVE_ORDERS,
    get_active_order,
    persist_active_orders,
    toggle_order_item_collected,
    get_order_lock,
    confirm_warehouse_reservation,
    ADMIN_CHAT_IDS,
    MESSAGES,
    YANDEX_MAPS_URL,
    apply_personal_modifier_to_items,
)
from admin_config import get_user_discount_entry
from ios_auth_helpers import (
    ROLE_ADMIN,
    ROLE_WAREHOUSE,
    ROLE_FOREMAN,
    ROLE_PARTNER,
    normalize_role,
    can_manage_orders,
    can_modify_orders,
    can_manage_finances,
    can_view_item_prices,
    map_order_status_for_ios,
    map_payment_type_ios,
    user_from_bearer,
    client_owns_order,
    foreman_assigned_to_order,
    get_partner_approval_status,
)
from db_layer import db_get_idempotency, db_save_idempotency
from audit_store import log_audit_event
from audit_store import list_client_drafts, save_client_draft, delete_client_draft
from kp_pdf import generate_commercial_proposal_pdf
from account_linking import expand_linked_identities
from stock_service import (
    commit_stock_on_paid,
    release_stock_on_cancel,
    sync_stock_on_order_items_changed,
)
from retention_worker import record_abandoned_cart, schedule_maintenance_reminder
from order_drafts import save_order_draft, list_my_order_drafts, delete_my_order_draft, convert_order_draft, convert_latest_order_draft

orders_bp = Blueprint("orders_bp", __name__)


@orders_bp.route("/api/calc_well", methods=["POST"])
@orders_bp.route("/api/calculate", methods=["POST"])
def api_calculate():
    data = request.json or {}
    try:
        from delivery_module import ensure_delivery_pricing_in_data
        data = ensure_delivery_pricing_in_data(data)
    except Exception:
        pass
    raw_items = get_items_for_order(data)
    uid = data.get("user_id") or data.get("chat_id") or 0
    email = str(data.get("email") or "").strip().lower()
    phone = str(data.get("phone") or "").strip()
    disc_entry = get_user_discount_entry(uid, email=email, phone=phone)
    mod_pct = float(disc_entry.get("percent", 0.0)) if disc_entry else 0.0
    cat_mods = (disc_entry.get("cat_modifiers") or {}) if disc_entry else {}

    promo_info = None
    promo_code = str(data.get("promo_code") or "").strip()
    if promo_code and mod_pct == 0.0:
        try:
            from referral_wallet import validate_promo_code
            v_res = validate_promo_code(promo_code, buyer_user_id=str(uid), buyer_email=email, buyer_phone=phone)
            if v_res.get("valid"):
                mod_pct = -abs(float(v_res.get("client_discount_pct", 0.0)))
                promo_info = v_res
        except Exception:
            pass

    items = apply_personal_modifier_to_items(raw_items, mod_pct, cat_modifiers=cat_mods)
    total = sum(x["price"] * x["qty"] for x in items)
    try:
        from delivery_module import apply_delivery_to_order_items, apply_works_distance_surcharge_to_items
        items, _ = apply_delivery_to_order_items(items, data)
        items, _ = apply_works_distance_surcharge_to_items(items, data)
        total = sum(x["price"] * x["qty"] for x in items)
    except Exception:
        pass

    draft_id = ""
    if total > 0:
        try:
            actor = resolve_authenticated_actor(data)
            if actor:
                draft = save_order_draft(actor, {
                    "draft_id": data.get("draft_id"),
                    "title": data.get("draft_title") or "Незавершённый заказ",
                    "client_name": data.get("client_name") or actor.get("name"),
                    "total_sum": round(total, 2),
                    "state": {"form": {k: v for k, v in data.items() if str(k).lower() not in ("init_data", "access_token", "token", "password")}, "items": items, "total_sum": round(total, 2)},
                })
                draft_id = draft.get("draft_id", "")
        except Exception as draft_err:
            print(f"[ORDER DRAFT SAVE WARN] {draft_err}")
        if data.get("track_abandoned"):
            try:
                record_abandoned_cart(user_id=str(uid or ""), email=email, phone=phone,
                    client_name=str(data.get("client_name") or ""), total_sum=round(total, 2), items=items, state=data)
            except Exception:
                pass

    return jsonify({"items": items, "total": round(total, 2), "personal_modifier": mod_pct, "promo_applied": promo_info, "draft_id": draft_id, "status": "success"})


@orders_bp.route("/api/calculate_delivery", methods=["POST"])
def api_calculate_delivery():
    try:
        from delivery_module import (
            calculate_delivery_quote,
            geocode_forward,
            parse_coordinates,
        )

        data = request.json or {}
        lat = data.get("delivery_lat") if data.get("delivery_lat") is not None else data.get("lat")
        lon = data.get("delivery_lon") if data.get("delivery_lon") is not None else data.get("lon")
        if lat is None or lon is None:
            addr = (data.get("delivery_address") or data.get("address") or "").strip()
            coords = parse_coordinates(addr) if addr else None
            if coords:
                lat, lon = coords
            elif addr:
                g = geocode_forward(addr)
                if g.get("status") != "ok":
                    return jsonify(g), 400
                lat, lon = g["lat"], g["lon"]
            else:
                return jsonify({"status": "error", "message": "Укажите координаты или адрес"}), 400
        lat = float(lat)
        lon = float(lon)
        result = calculate_delivery_quote(lat, lon)
        return jsonify(result), 200
    except ValueError as e:
        return jsonify({"status": "error", "message": str(e)}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/geocode/suggest", methods=["POST"])
def api_geocode_suggest():
    try:
        from delivery_module import geocode_suggest
        payload = request.json or {}
        q = payload.get("query") or payload.get("q") or ""
        return jsonify(geocode_suggest(q)), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/geocode/forward", methods=["POST"])
def api_geocode_forward():
    try:
        from delivery_module import geocode_forward
        addr = (request.json or {}).get("address") or ""
        out = geocode_forward(addr)
        code = 200 if out.get("status") == "ok" else 400
        return jsonify(out), code
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/geocode/reverse", methods=["POST"])
def api_geocode_reverse():
    try:
        from delivery_module import geocode_reverse
        body = request.json or {}
        lat = float(body.get("lat"))
        lon = float(body.get("lon"))
        out = geocode_reverse(lat, lon)
        code = 200 if out.get("status") == "ok" else 400
        return jsonify(out), code
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/quote/pdf", methods=["POST"])
def api_generate_quote_pdf():
    try:
        data = request.json or {}
        items = data.get("items") or []
        if not items:
            raw_items = get_items_for_order(data)
            uid = data.get("user_id") or 0
            disc_entry = get_user_discount_entry(uid, email=data.get("email", ""), phone=data.get("phone", ""))
            mod_pct = float(disc_entry.get("percent", 0.0)) if disc_entry else 0.0
            items = apply_personal_modifier_to_items(raw_items, mod_pct)
            try:
                from delivery_module import (
                    ensure_delivery_pricing_in_data,
                    apply_delivery_to_order_items,
                    apply_works_distance_surcharge_to_items,
                )
                data2 = ensure_delivery_pricing_in_data(dict(data))
                items, _ = apply_delivery_to_order_items(items, data2)
                items, _ = apply_works_distance_surcharge_to_items(items, data2)
            except Exception:
                pass
        if not items:
            return jsonify({"status": "error", "message": "Смета пуста — выберите оборудование или работы"}), 400

        payload = dict(data)
        payload["items"] = items
        pdf_bytes = generate_commercial_proposal_pdf(payload)
        return send_file(
            _io.BytesIO(pdf_bytes),
            mimetype="application/pdf",
            as_attachment=True,
            download_name="KP_Mishka.pdf",
        )
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/drafts", methods=["GET", "POST"])
def api_client_drafts():
    """Совместимый API облачных черновиков смет; доступ строго по владельцу."""
    try:
        load_ios_users()
        data = (request.json or {}) if request.method == "POST" else {}
        actor = resolve_authenticated_actor(data)
        if not actor:
            return jsonify({"status": "error", "message": "Требуется авторизация для работы с черновиками"}), 401
        uid, email, phone = str(actor.get("id") or ""), str(actor.get("email") or ""), str(actor.get("phone") or "")
        if request.method == "GET":
            return jsonify({"status": "ok", "drafts": list_client_drafts(user_id=uid, email=email, phone=phone)}), 200
        data.update({"user_id": uid, "email": email, "phone": phone})
        saved = save_client_draft(data)
        return jsonify({"status": "ok", "draft": saved}), 200
    except PermissionError as e:
        return jsonify({"status": "error", "message": str(e)}), 403
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/drafts/<draft_id>", methods=["DELETE"])
def api_delete_client_draft(draft_id):
    try:
        actor = resolve_authenticated_actor(request.json or {})
        if not actor:
            return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
        ok = delete_client_draft(draft_id, user_id=str(actor.get("id") or ""), email=str(actor.get("email") or ""), phone=str(actor.get("phone") or ""))
        return jsonify({"status": "ok" if ok else "not_found"}), 200 if ok else 404
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/order-drafts", methods=["GET", "POST"])
def api_order_drafts():
    try:
        data = (request.json or {}) if request.method == "POST" else {}
        actor = resolve_authenticated_actor(data)
        if not actor:
            return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
        if request.method == "GET":
            return jsonify({"status": "ok", "drafts": list_my_order_drafts(actor)}), 200
        return jsonify({"status": "ok", "draft": save_order_draft(actor, data)}), 200
    except PermissionError as e:
        return jsonify({"status": "error", "message": str(e)}), 403
    except ValueError as e:
        return jsonify({"status": "error", "message": str(e)}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/order-drafts/<draft_id>", methods=["DELETE"])
def api_delete_order_draft(draft_id):
    actor = resolve_authenticated_actor(request.json or {})
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
    ok = delete_my_order_draft(actor, draft_id)
    return jsonify({"status": "ok" if ok else "not_found"}), 200 if ok else 404


def _repeat_params_for_ios(order: dict) -> dict:
    r = order.get("raw_data") or {}
    distances = r.get("distances")
    dist_main = r.get("distance")
    if dist_main is None and isinstance(distances, list) and distances:
        try:
            dist_main = float(distances[0])
        except (TypeError, ValueError):
            dist_main = None
    dist2 = r.get("distance_2")
    if dist2 is None and isinstance(distances, list) and len(distances) > 1:
        try:
            dist2 = float(distances[1])
        except (TypeError, ValueError):
            dist2 = None
    return {
        "orderMode": str(r.get("mode") or ("combined" if order.get("is_combined") else "well")),
        "depth": r.get("depth"),
        "distance": dist_main,
        "distance2": dist2,
        "housesCount": r.get("houses_count"),
        "equipType": r.get("equip_type"),
        "chosenKesson": r.get("chosen_kesson"),
        "chosenTank": r.get("chosen_tank"),
        "chosenPump": r.get("chosen_pump"),
        "priceTier": r.get("price_tier"),
        "includeHeatCable": r.get("include_heat_cable"),
        "heatCableLength": r.get("heat_cable_length"),
        "includeAdapterHydrants": r.get("include_adapter_hydrants"),
        "pickupDateTime": r.get("pickup_date_time") or r.get("delivery_info"),
        "deliveryTime": r.get("delivery_time"),
        "lang": r.get("lang"),
    }


def _serialize_order_for_ios(oid: str, order: dict, *, viewer_role: str = ROLE_ADMIN) -> dict:
    """
    Ролевой сериализатор заказа (ТЗ §5, §8.1, §8.2, §19):
      - admin     : все поля, цены позиций, суммы, платежи;
      - partner   : только свои заказы (без закупки/маржи);
      - warehouse : БЕЗ цен позиций и БЕЗ финансовых сумм (§5.2);
      - foreman   : СТРОГО БЕЗ цен отдельных позиций; только итог, предоплата,
                    остаток к получению и при безнале «Оплата без нал» (§5.3, §8.1, §8.2).
    """
    from warehouse_items import is_delivery_fee_item, sync_delivery_collected_flags

    role = normalize_role(viewer_role)
    show_item_prices = can_view_item_prices(role)
    show_totals = role in (ROLE_ADMIN, ROLE_PARTNER, ROLE_FOREMAN)

    sync_delivery_collected_flags(order)
    raw_items = order.get("items", [])
    collected_flags = order.get("collected", [False] * len(raw_items))
    ios_items = []
    for idx, it in enumerate(raw_items):
        is_col = collected_flags[idx] if idx < len(collected_flags) else False
        if is_delivery_fee_item(it):
            is_col = True
        item_dto = {
            "itemKey": str(it.get("item_key") or it.get("code") or f"item_{idx}"),
            "name": str(it.get("name", "Позиция")),
            "qty": float(it.get("qty", 1)),
            "unit": str(it.get("unit", "шт")),
            "isCollected": bool(is_col),
            "isWork": bool(it.get("is_work")),
            "category": str(it.get("category") or ("works" if it.get("is_work") else "goods")),
            "providedBy": str(it.get("provided_by") or "warehouse"),
        }
        if show_item_prices:
            item_dto["price"] = float(it.get("price", 0))
        ios_items.append(item_dto)

    raw_status = str(order.get("status", "active"))
    total_sum = float(order.get("total_sum", 0))
    paid_confirmed = float(order.get("paid_confirmed", total_sum if raw_status == "paid" else 0.0))
    remaining_to_collect = max(0.0, round(total_sum - paid_confirmed, 2))
    payment_method = order.get("payment_method") or ""
    is_cashless = str(payment_method).lower() in ("invoice", "безнал", "счёт", "счет")

    dto = {
        "id": str(oid),
        "clientName": str(order.get("client_name", "Заказчик")),
        "partnerName": str(order.get("partner_name") or order.get("client_name") or "Заказчик"),
        "partnerCompany": str(order.get("raw_data", {}).get("company") or ""),
        "endClientName": str(order.get("end_client_name") or order.get("raw_data", {}).get("end_client_name") or order.get("raw_data", {}).get("customer_name") or ""),
        "email": str(order.get("raw_data", {}).get("email", "")) if role in (ROLE_ADMIN, ROLE_PARTNER) else "",
        "phone": str(order.get("phone", "Не указан")),
        "customerPhone": str(order.get("customer_phone") or order.get("raw_data", {}).get("customer_phone") or ""),
        "deliveryType": str(order.get("delivery_type", "Самовывоз со склада")),
        "deliveryInfo": str(order.get("delivery_info", "-")),
        "status": map_order_status_for_ios(raw_status),
        "internalStatus": raw_status,
        "cancelReason": order.get("cancel_reason"),
        "yandexNavURL": str(
            order.get("yandex_navi_url")
            or order.get("raw_data", {}).get("yandex_navi_url")
            or YANDEX_MAPS_URL
        ),
        "deliveryAddress": order.get("delivery_address") or order.get("raw_data", {}).get("delivery_address"),
        "deliveryLat": order.get("delivery_lat") or order.get("raw_data", {}).get("delivery_lat"),
        "deliveryLon": order.get("delivery_lon") or order.get("raw_data", {}).get("delivery_lon"),
        "deliveryDistanceKm": order.get("delivery_distance_km") or order.get("raw_data", {}).get("delivery_distance_km"),
        "items": ios_items,
        "hasGoods": bool(order.get("has_goods", True)),
        "hasWorks": bool(order.get("has_works", order.get("is_works", False))),
        "isCombined": bool(order.get("is_combined", False)),
        "warehouseConfirmed": bool(order.get("warehouse_confirmed", False)),
        "assignedForemanId": str(order.get("assigned_foreman_id") or ""),
        "assignedForemanName": str(order.get("assigned_foreman_name") or ""),
        "pickupQrURL": f"/api/orders/{oid}/qr.svg",
        "pickupPayload": f"MISHKA_ORDER:{oid}",
    }

    if show_totals:
        dto["totalSum"] = total_sum
        dto["paidConfirmed"] = paid_confirmed
        dto["remainingToCollect"] = 0.0 if is_cashless else remaining_to_collect
        dto["paymentMethod"] = payment_method
        dto["isCashless"] = is_cashless
        if role == ROLE_FOREMAN:
            if is_cashless:
                dto["amountToCollectText"] = "Оплата без нал"
                dto["amountToOfficeText"] = "Оплата без нал"
                dto["paymentInstruction"] = "Безналичная оплата. Уточнить у администратора"
            else:
                amt_str = f"{remaining_to_collect:,.0f} ₽".replace(",", " ")
                dto["amountToCollectText"] = amt_str
                to_off = order.get("to_office_manual")
                dto["amountToOfficeText"] = f"{float(to_off):,.0f} ₽".replace(",", " ") if isinstance(to_off, (int, float)) else amt_str
                dto["paymentInstruction"] = f"Осталось получить: {amt_str}"

    if show_item_prices:
        dto["deliveryPrice"] = order.get("delivery_price") or order.get("raw_data", {}).get("delivery_price")
        dto["goodsSubtotal"] = float(order.get("goods_subtotal", 0))
        dto["worksSubtotal"] = float(order.get("works_subtotal", 0))
        dto["repeatParams"] = _repeat_params_for_ios(order)

    return dto


def _order_belongs_to_any_linked_identity(order: dict, *, user_id: str = "", email: str = "", phone: str = "") -> bool:
    if client_owns_order(order, email=email, phone=phone, user_id=user_id):
        return True
    linked = expand_linked_identities(user_id=user_id, email=email, phone=phone)
    for uid in linked.get("user_ids", []):
        if client_owns_order(order, user_id=uid):
            return True
    for em in linked.get("emails", []):
        if client_owns_order(order, email=em):
            return True
    for ph in linked.get("phones", []):
        if client_owns_order(order, phone=ph):
            return True
    return False


@orders_bp.route("/api/ios/orders", methods=["GET"])
@orders_bp.route("/api/mobile/orders", methods=["GET"])
@orders_bp.route("/api/android/orders", methods=["GET"])
def api_ios_get_orders():
    try:
        actor = resolve_authenticated_actor()
        if not actor:
            return jsonify({"status": "error", "message": "Требуется авторизация (Authorization: Bearer <token>)"}), 401
        if actor.get("blocked"):
            return jsonify({"status": "error", "message": "Аккаунт заблокирован"}), 403

        role = normalize_role(actor.get("role"))
        if role == ROLE_PARTNER and get_partner_approval_status(actor) != "approved":
            return jsonify({"status": "error", "code": "partner_pending_approval", "message": "Аккаунт партнёра ожидает подтверждения администратором"}), 403

        email = str(actor.get("email") or "").strip().lower()
        phone = str(actor.get("phone") or "").strip()
        user_id = str(actor.get("id") or "").strip()

        from calc_module import refresh_active_orders_from_db
        refresh_active_orders_from_db()
        results = []
        for oid, order in ACTIVE_ORDERS.items():
            if role in (ROLE_ADMIN, ROLE_WAREHOUSE):
                results.append(_serialize_order_for_ios(oid, order, viewer_role=role))
            elif role == ROLE_FOREMAN:
                if foreman_assigned_to_order(order, actor):
                    results.append(_serialize_order_for_ios(oid, order, viewer_role=ROLE_FOREMAN))
            elif _order_belongs_to_any_linked_identity(order, email=email, phone=phone, user_id=user_id):
                results.append(_serialize_order_for_ios(oid, order, viewer_role=ROLE_PARTNER))

        def _sort_key(item):
            try:
                return int(str(item.get("id", "0")))
            except (TypeError, ValueError):
                return 0

        results.sort(key=_sort_key, reverse=True)
        return jsonify({"status": "ok", "data": results}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


def _extract_tg_uid_from_init_data(init_data: str) -> str:
    if not init_data:
        return ""
    try:
        from ios_auth_helpers import verify_telegram_init_data
        tg_user = verify_telegram_init_data(init_data)
        if tg_user and tg_user.get("id"):
            return str(tg_user["id"]).strip()
    except Exception:
        pass
    return ""


def _resolve_order_staff_actor(req_data: dict = None) -> dict | None:
    actor = resolve_authenticated_actor(req_data)
    if actor and not actor.get("blocked") and can_modify_orders(actor.get("role")):
        actor["role"] = normalize_role(actor.get("role"))
        return actor
    return None


def _notify_client_telegram_status(order_id: str, order: dict, new_status: str, payment_type: str = "", cancel_reason: str = ""):
    """Отправляет клиенту уведомление в Telegram при смене статуса через QR-карточку или API."""
    if not TELEGRAM_ACTIVE or tele_types is None:
        return
    client_id = order.get("client_id")
    if not client_id:
        return
    try:
        cid_str = str(client_id).strip()
        if not cid_str.isdigit() or cid_str == "0":
            return
        lang = order.get("lang", "ru")
        t_client = MESSAGES.get(lang, MESSAGES["ru"])
        sum_formatted = f"{float(order.get('total_sum', 0)):,.2f}"
        if new_status == "completed":
            alert_text = (
                f"{t_client['collected_title'].format(order_id=order_id)}\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"{t_client['collected_body'].format(sum=sum_formatted, delivery=order.get('delivery_type'))}"
            )
            kb_nav = tele_types.InlineKeyboardMarkup()
            if not order.get("is_delivery"):
                kb_nav.add(tele_types.InlineKeyboardButton(t_client["btn_nav_sklad"], url=YANDEX_MAPS_URL))
            bot.send_message(int(cid_str), alert_text, parse_mode="HTML", reply_markup=kb_nav)
        elif new_status == "paid":
            pay_label = payment_type or order.get("payment_method") or "Оплачено"
            client_alert = (
                f"{t_client['paid_title'].format(order_id=order_id)}\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"{t_client['paid_body'].format(sum=sum_formatted, method=pay_label)}"
            )
            bot.send_message(int(cid_str), client_alert, parse_mode="HTML")
        elif new_status == "cancelled":
            reason = cancel_reason or order.get("cancel_reason") or "Отменён складом"
            bot.send_message(
                int(cid_str),
                f"❌ <b>Ваш заказ #{order_id} отменён складом.</b>\nПричина: {reason}",
                parse_mode="HTML",
            )
    except Exception as e:
        print(f"[QR/API TG NOTIFY WARN] {order_id}: {e}")


@orders_bp.route("/api/admin/toggle_item", methods=["POST"])
def api_ios_toggle_item():
    try:
        data = request.json or {}
        actor = _resolve_order_staff_actor(data)
        if not actor:
            return jsonify({"status": "error", "message": "Нет прав на изменение заказа"}), 403

        order_id = str(data.get("order_id") or data.get("orderId") or "").strip()
        item_index = data.get("item_index") if data.get("item_index") is not None else data.get("itemIndex")
        item_key = str(data.get("item_key") or data.get("itemKey") or "").strip()
        raw_col = data.get("is_collected") if "is_collected" in data else data.get("isCollected")

        order, order_id = get_active_order(order_id)
        if not order:
            return jsonify({"status": "error", "message": f"Заказ #{order_id} не найден"}), 404

        from warehouse_items import is_non_physical_service_item, sync_delivery_collected_flags
        sync_delivery_collected_flags(order)
        items = order.get("items") or []
        collected = order.get("collected") or []

        def _resolve_target_bool(cur_val: bool) -> bool:
            if raw_col is None:
                return not bool(cur_val)
            if isinstance(raw_col, str):
                return raw_col.strip().lower() in ("1", "true", "yes", "on")
            return bool(raw_col)

        target_idx = None
        if item_index is not None and str(item_index).strip() != "":
            target_idx = int(item_index)
        elif item_key:
            for idx, it in enumerate(items):
                k = str(it.get("item_key") or it.get("code") or f"item_{idx}")
                if k == item_key or str(it.get("name", "")) == item_key:
                    target_idx = idx
                    break
        else:
            return jsonify({"status": "error", "message": "Укажите item_index или item_key"}), 400

        if target_idx is None or target_idx < 0 or target_idx >= len(items):
            return jsonify({"status": "error", "message": "Позиция не найдена в заказе"}), 404

        target_bool = None if raw_col is None else _resolve_target_bool(collected[target_idx])
        order, order_id, _, _ = toggle_order_item_collected(order_id, target_idx, target_state=target_bool)
        try:
            from bot_handlers import sync_order_telegram_keyboards
            sync_order_telegram_keyboards(order_id)
        except Exception:
            pass
        return jsonify({"status": "ok", "data": _serialize_order_for_ios(order_id, order, viewer_role=actor.get("role", ROLE_ADMIN))}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/admin/remove_item", methods=["POST"])
def api_ios_remove_item():
    try:
        from warehouse_items import is_delivery_fee_item

        data = request.json or {}
        actor = _resolve_order_staff_actor(data)
        if not actor or not can_manage_finances(actor.get("role")):
            return jsonify({"status": "error", "message": "Удалять позиции и менять стоимость заказа может только администратор"}), 403
        order_id = str(data.get("order_id") or data.get("orderId") or "").strip()
        item_index = data.get("item_index") if data.get("item_index") is not None else data.get("itemIndex")
        if item_index is None:
            return jsonify({"status": "error", "message": "item_index обязателен"}), 400
        idx = int(item_index)

        order, order_id = get_active_order(order_id)
        if not order:
            return jsonify({"status": "error", "message": "Заказ не найден"}), 404

        raw_status = str(order.get("status", "active")).lower()
        if raw_status in ("paid", "cancelled"):
            return jsonify({"status": "error", "message": "Нельзя менять завершённый или отменённый заказ"}), 400

        items = order.get("items") or []
        collected = order.get("collected") or []
        if idx < 0 or idx >= len(items):
            return jsonify({"status": "error", "message": "Позиция не найдена"}), 404

        it = items[idx]
        if is_delivery_fee_item(it):
            return jsonify({"status": "error", "message": "Строку доставки нельзя убрать"}), 400
        if it.get("is_work"):
            return jsonify({"status": "error", "message": "Работы убирают через согласование с клиентом, не со склада"}), 400

        if len(collected) < len(items):
            collected = list(collected) + [False] * (len(items) - len(collected))

        del items[idx]
        if idx < len(collected):
            del collected[idx]
        order["items"] = items
        order["collected"] = collected

        flags = recompute_order_composition_flags(items)
        order.update(flags)
        order["goods_subtotal"] = round(
            sum(x["qty"] * x["price"] for x in items if not x.get("is_work")), 2
        )
        order["works_subtotal"] = round(
            sum(x["qty"] * x["price"] for x in items if x.get("is_work")), 2
        )
        order["total_sum"] = round(sum(x["qty"] * x["price"] for x in items), 2)
        persist_active_orders(order_id)
        sync_stock_on_order_items_changed(order_id, items)
        return jsonify({"status": "ok", "data": _serialize_order_for_ios(order_id, order, viewer_role=actor.get("role", ROLE_ADMIN))}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/admin/update_item_qty", methods=["POST"])
def api_admin_update_item_qty():
    """Изменение количества позиции в активном заказе администратором с пересчётом итогов и резерва склада."""
    try:
        from warehouse_items import is_delivery_fee_item

        data = request.json or {}
        actor = _resolve_order_staff_actor(data)
        if not actor or not can_manage_finances(actor.get("role")):
            return jsonify({"status": "error", "message": "Менять состав и стоимость заказа может только администратор"}), 403

        order_id = str(data.get("order_id") or data.get("orderId") or "").strip()
        item_index = data.get("item_index") if data.get("item_index") is not None else data.get("itemIndex")
        if item_index is None:
            return jsonify({"status": "error", "message": "item_index обязателен"}), 400
        idx = int(item_index)

        try:
            new_qty = round(float(data.get("qty")), 3)
        except (TypeError, ValueError):
            return jsonify({"status": "error", "message": "Укажите корректное количество qty"}), 400

        with get_order_lock(order_id):
            order, oid = get_active_order(order_id)
            if not order:
                return jsonify({"status": "error", "message": "Заказ не найден"}), 404

            raw_status = str(order.get("status", "active")).lower()
            if raw_status in ("paid", "cancelled"):
                return jsonify({"status": "error", "message": "Нельзя менять оплаченный или отменённый заказ"}), 400

            items = order.get("items") or []
            collected = order.get("collected") or []
            if idx < 0 or idx >= len(items):
                return jsonify({"status": "error", "message": "Позиция не найдена"}), 404

            it = items[idx]
            if is_delivery_fee_item(it):
                return jsonify({"status": "error", "message": "Строку доставки нельзя редактировать здесь"}), 400

            old_qty = float(it.get("qty", 1))
            item_name = str(it.get("name", "Позиция"))

            if len(collected) < len(items):
                collected = list(collected) + [False] * (len(items) - len(collected))

            if new_qty <= 0:
                if len(items) <= 1:
                    return jsonify({"status": "error", "message": "Нельзя удалить единственную позицию заказа"}), 400
                del items[idx]
                if idx < len(collected):
                    del collected[idx]
                summary_txt = f"Удалена позиция «{item_name}» из заказа #{oid}"
            else:
                it["qty"] = new_qty
                summary_txt = f"Изменено кол-во «{item_name}» в #{oid}: {old_qty:g} → {new_qty:g}"

            order["items"] = items
            order["collected"] = collected
            flags = recompute_order_composition_flags(items)
            order.update(flags)
            order["goods_subtotal"] = round(
                sum(x["qty"] * x["price"] for x in items if not x.get("is_work") and not is_delivery_fee_item(x) and str(x.get("category") or "").lower() != "bonus"),
                2,
            )
            order["works_subtotal"] = round(
                sum(x["qty"] * x["price"] for x in items if x.get("is_work")),
                2,
            )
            order["total_sum"] = round(sum(x["qty"] * x["price"] for x in items), 2)
            ACTIVE_ORDERS[oid] = order
            persist_active_orders(oid)

        sync_stock_on_order_items_changed(oid, items)
        log_audit_event(
            str(actor.get("email") or actor.get("id")),
            "order_item_qty",
            oid,
            summary_txt,
            old_value={"index": idx, "qty": old_qty},
            new_value={"index": idx, "qty": new_qty, "total_sum": order["total_sum"]},
        )
        return jsonify({"status": "ok", "data": _serialize_order_for_ios(oid, order, viewer_role=actor.get("role", ROLE_ADMIN))}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/admin/update_order", methods=["POST"])
def api_ios_update_order():
    try:
        data = request.json or {}
        actor = _resolve_order_staff_actor(data)
        if not actor:
            return jsonify({"status": "error", "message": "Нет прав на изменение заказа"}), 403

        order_id = str(data.get("order_id") or data.get("orderId") or "").strip()
        new_status = str(data.get("status", "completed")).strip()
        payment_type = str(data.get("payment_type") or data.get("paymentType") or data.get("payment_method") or data.get("paymentMethod") or "").strip()
        payment_type_ios = map_payment_type_ios(payment_type) or payment_type
        cancel_reason = str(data.get("cancel_reason") or data.get("cancelReason") or "").strip()
        manager_name = str(data.get("manager_name") or data.get("managerName") or actor.get("name") or "Склад МИШКА").strip()

        order, order_id = get_active_order(order_id)
        if not order:
            return jsonify({"status": "error", "message": "Заказ не найден"}), 404

        if new_status in ("paid", "cancelled") and not can_manage_finances(actor.get("role")):
            return jsonify({"status": "error", "message": "Финансовые статусы (оплата и отмена заказа) доступны только администратору"}), 403
        if new_status == "cancelled" and not cancel_reason:
            return jsonify({
                "status": "error",
                "message": "Укажите причину отмены (обязательно)",
            }), 400

        if new_status == "completed":
            from warehouse_items import goods_collection_complete, sync_delivery_collected_flags
            sync_delivery_collected_flags(order)
            if not goods_collection_complete(order):
                return jsonify({
                    "status": "error",
                    "message": "Сначала отметьте все позиции оборудования на складе (доставка не требует галочки)",
                }), 400

        order["status"] = new_status
        if payment_type_ios:
            order["payment_method"] = payment_type_ios
        if cancel_reason:
            order["cancel_reason"] = cancel_reason

        if new_status == "completed":
            update_sheet_status(order_id, "Собран на складе", assembler=manager_name, manager=manager_name)
        elif new_status == "paid":
            commit_stock_on_paid(order_id)
            schedule_maintenance_reminder(order_id, order)
            try:
                from referral_wallet import credit_cashback_on_order_paid
                credit_cashback_on_order_paid(order_id, order)
            except Exception as cb_err:
                print(f"[REFERRAL CASHBACK WARN] {cb_err}")
            pay_display = payment_type or payment_type_ios or "Оплачено"
            update_sheet_status(order_id, "Оплачен и выдан", payment_type=pay_display, payment_method=pay_display, manager=manager_name)
        elif new_status == "cancelled":
            release_stock_on_cancel(order_id)
            update_sheet_status(order_id, "Отменён", cancel_reason=cancel_reason, comment=cancel_reason, manager=manager_name)

        persist_active_orders(order_id)

        client_email = str(order.get("raw_data", {}).get("email", "")).strip().lower()
        if client_email:
            from ios_push import send_push_to_email
            if new_status == "completed":
                send_push_to_email(client_email, "Заказ собран", f"Заказ #{order_id} собран на складе МИШКА")
            elif new_status == "paid":
                send_push_to_email(client_email, "Заказ выдан", f"Заказ #{order_id} оплачен и выдан")
            elif new_status == "cancelled":
                reason = cancel_reason or order.get("cancel_reason") or ""
                body = f"Заказ #{order_id} отменён"
                if reason:
                    body += f": {reason}"
                send_push_to_email(client_email, "Заказ отменён", body)

        try:
            from bot_handlers import sync_order_telegram_keyboards
            sync_order_telegram_keyboards(order_id)
        except Exception:
            pass
        _notify_client_telegram_status(
            order_id,
            order,
            new_status,
            payment_type=payment_type or payment_type_ios,
            cancel_reason=cancel_reason,
        )
        return jsonify({"status": "ok", "data": _serialize_order_for_ios(order_id, order, viewer_role=actor.get("role", ROLE_ADMIN))}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500





@orders_bp.route("/api/user_orders", methods=["GET", "POST"])
def get_user_orders():
    try:
        req_body = (request.json or {}) if request.is_json else {}
        user_id = str(request.args.get("user_id") or req_body.get("user_id") or "").strip()
        init_data = str(request.args.get("init_data") or req_body.get("init_data") or request.headers.get("X-Telegram-Init-Data") or "").strip()
        if (not user_id or user_id == "0") and init_data:
            extracted = _extract_tg_uid_from_init_data(init_data)
            if extracted:
                user_id = extracted
        if user_id == "0":
            user_id = ""

        phone = str(request.args.get("phone") or req_body.get("phone") or "").strip()
        email = str(request.args.get("email") or req_body.get("email") or "").strip().lower()

        if not any([user_id, phone, email]):
            return jsonify({"status": "ok", "orders": [], "resolved_user_id": ""}), 200

        from calc_module import refresh_active_orders_from_db
        refresh_active_orders_from_db()

        results = []
        for oid, order in ACTIVE_ORDERS.items():
            if _order_belongs_to_any_linked_identity(order, user_id=user_id, email=email, phone=phone):
                results.append({
                    "order_id": oid,
                    "date": order.get("created_at", "Сегодня"),
                    "total": order.get("total_sum", 0),
                    "status": order.get("status", "active"),
                    "is_works": order.get("is_works", False),
                    "has_goods": order.get("has_goods", not order.get("is_works")),
                    "has_works": order.get("has_works", order.get("is_works", False)),
                    "is_combined": order.get("is_combined", False),
                    "delivery_type": order.get("delivery_type", ""),
                    "delivery_info": order.get("delivery_info", ""),
                    "pickup_qr_url": f"/api/orders/{oid}/qr.svg",
                    "items": order.get("items", []),
                })

        results.reverse()
        return jsonify({"status": "ok", "orders": results, "resolved_user_id": user_id}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/ios/create_order", methods=["POST"])
@orders_bp.route("/api/mobile/create_order", methods=["POST"])
@orders_bp.route("/api/android/create_order", methods=["POST"])
@orders_bp.route("/api/miniapp_order", methods=["POST"])
def handle_miniapp_order():
    try:
        load_ios_users()
        data = dict(request.json or {})
        idem_key = str(request.headers.get("Idempotency-Key") or data.get("idempotency_key") or "").strip()
        if idem_key:
            cached = db_get_idempotency(idem_key, request.path)
            if cached:
                return jsonify(cached["body"]), cached["status_code"]

        actor = resolve_authenticated_actor(data)
        if actor:
            actor_role = normalize_role(actor.get("role"))
            if actor_role == ROLE_PARTNER and get_partner_approval_status(actor) != "approved":
                return jsonify({"status": "error", "code": "partner_pending_approval", "message": "Ваш аккаунт B2B-партнёра ожидает подтверждения администратором"}), 403
            if actor_role == ROLE_PARTNER:
                data["user_id"] = actor.get("id") or data.get("user_id") or data.get("chat_id")
                data["email"] = str(actor.get("email") or data.get("email") or "").strip().lower()
                if not data.get("phone"):
                    data["phone"] = actor.get("phone") or data.get("client_phone")
            elif actor_role == ROLE_ADMIN:
                # Администратор может свободно оформлять заказ как клиент (для себя или от имени клиента)
                data["created_by_role"] = ROLE_ADMIN
                if not data.get("user_id") or str(data.get("user_id")).strip() in ("", "0"):
                    data["user_id"] = actor.get("id") or data.get("chat_id") or 0
                if not data.get("email"):
                    data["email"] = str(actor.get("email") or "").strip().lower()
                if not data.get("phone") and not data.get("client_phone"):
                    data["phone"] = actor.get("phone") or ""

        if not data.get("user_id") or str(data.get("user_id")).strip() in ("", "0"):
            extracted_uid = _extract_tg_uid_from_init_data(
                data.get("init_data") or request.headers.get("X-Telegram-Init-Data") or ""
            )
            if extracted_uid:
                data["user_id"] = int(extracted_uid) if extracted_uid.isdigit() else extracted_uid
        user_id = data.get("user_id") or data.get("chat_id") or 0

        # Проверяем реферальный промокод монтажника (если передан и у покупателя нет своей дилерской скидки)
        promo_code = str(data.get("promo_code") or "").strip()
        promo_meta = None
        if promo_code:
            try:
                from referral_wallet import validate_promo_code
                v_res = validate_promo_code(
                    promo_code,
                    buyer_user_id=str(user_id or ""),
                    buyer_email=str(data.get("email") or ""),
                    buyer_phone=str(data.get("phone") or ""),
                )
                if v_res.get("valid"):
                    promo_meta = v_res
                    data["referral_partner_id"] = v_res["partner_id"]
                    data["referral_promo_code"] = v_res["promo_code"]
                    data["referral_cashback_pct"] = v_res["cashback_pct"]
                    # Применяем скидку клиента по промокоду, если у него нет более выгодной персональной скидки
                    existing_disc = get_user_discount_entry(user_id, email=str(data.get("email") or ""), phone=str(data.get("phone") or ""))
                    if not existing_disc or float(existing_disc.get("percent", 0.0)) >= 0.0:
                        promo_factor = max(0.0, 1.0 - abs(float(v_res.get("client_discount_pct", 0.0))) / 100.0)
                        if isinstance(data.get("items"), list):
                            for it in data["items"]:
                                if not it.get("is_work") and str(it.get("item_key") or "") != "delivery_truck_fee":
                                    it["price"] = round(float(it.get("price", 0)) * promo_factor, 2)
            except Exception as pr_err:
                print(f"[PROMO APPLY WARN] {pr_err}")

        order_id, admin_text, client_text, total_sum = build_order_payload(data)
        if actor:
            try:
                if data.get("draft_id"):
                    convert_order_draft(actor, str(data.get("draft_id")), str(order_id))
                else:
                    convert_latest_order_draft(actor, str(order_id))
            except Exception as draft_err:
                print(f"[ORDER DRAFT CONVERT WARN] {draft_err}")

        if promo_meta and order_id in ACTIVE_ORDERS:
            ACTIVE_ORDERS[order_id]["referral_partner_id"] = promo_meta["partner_id"]
            ACTIVE_ORDERS[order_id]["referral_promo_code"] = promo_meta["promo_code"]
            ACTIVE_ORDERS[order_id]["referral_cashback_pct"] = promo_meta["cashback_pct"]
            admin_text += f"\n🎟 <b>Промокод монтажника:</b> <code>{promo_meta['promo_code']}</code> ({promo_meta['partner_name']}, кэшбэк {promo_meta['cashback_pct']:g}%)"

        # Списание накопленных бонусов из кэшбэк-кошелька монтажника
        req_wallet_rub = float(data.get("use_wallet_rub") or 0.0)
        if req_wallet_rub > 0 and order_id in ACTIVE_ORDERS:
            try:
                from referral_wallet import spend_wallet_bonus_for_order
                spent_rub = spend_wallet_bonus_for_order(
                    order_id=order_id,
                    user_id=str(user_id or ""),
                    email=str(data.get("email") or ""),
                    phone=str(data.get("phone") or ""),
                    requested_rub=req_wallet_rub,
                    order_total_rub=total_sum,
                )
                if spent_rub > 0:
                    ACTIVE_ORDERS[order_id]["items"].append({
                        "item_key": "referral_wallet_bonus",
                        "name": "Списание бонусов кэшбэк-кошелька «МИШКА»",
                        "qty": 1,
                        "unit": "усл.",
                        "price": -spent_rub,
                        "is_work": False,
                        "category": "bonus",
                    })
                    ACTIVE_ORDERS[order_id]["collected"].append(True)
                    total_sum = round(max(0.0, total_sum - spent_rub), 2)
                    ACTIVE_ORDERS[order_id]["total_sum"] = total_sum
                    ACTIVE_ORDERS[order_id]["wallet_bonus_spent"] = spent_rub
                    admin_text += f"\n💰 <b>Оплачено бонусами кошелька:</b> -{spent_rub:,.2f} ₽\n💵 <b>Итого с учётом бонусов: {total_sum:,.2f} ₽</b>"
                    client_text += f"\n💰 <b>Списано бонусов кэшбэк-кошелька:</b> -{spent_rub:,.2f} ₽\n💵 <b>К оплате: {total_sum:,.2f} ₽</b>"
            except Exception as w_err:
                print(f"[WALLET SPEND WARN] {w_err}")

        persist_active_orders()
        if TELEGRAM_ACTIVE and tele_types is not None:
            kb_admin = make_warehouse_keyboard(order_id)
            sent_admin_msgs = []
            for a_id in ADMIN_CHAT_IDS:
                try:
                    sent_msg = bot.send_message(a_id, admin_text, parse_mode="HTML", reply_markup=kb_admin)
                    if sent_msg and getattr(sent_msg, "message_id", None):
                        sent_admin_msgs.append({"chat_id": a_id, "message_id": sent_msg.message_id})
                except Exception as e:
                    print(f"[ERR ADMIN SEND] {a_id}: {e}")
            if sent_admin_msgs and order_id in ACTIVE_ORDERS:
                ACTIVE_ORDERS[order_id]["admin_messages"] = sent_admin_msgs
                persist_active_orders(order_id)

        if TELEGRAM_ACTIVE and tele_types is not None and user_id and str(user_id).strip().isdigit():
            try:
                lang = data.get("lang", "ru")
                t_client = MESSAGES.get(lang, MESSAGES["ru"])

                kb_client = tele_types.InlineKeyboardMarkup(row_width=1)
                is_deliv = "Доставка" in data.get("delivery_type", "")
                nav_url = data.get("yandex_navi_url") or (
                    YANDEX_MAPS_URL if not is_deliv else None
                )
                if is_deliv and data.get("delivery_lat") and data.get("delivery_lon"):
                    try:
                        from delivery_module import yandex_navi_url
                        nav_url = yandex_navi_url(
                            float(data["delivery_lat"]), float(data["delivery_lon"])
                        )
                    except Exception:
                        pass
                if nav_url:
                    label = t_client["btn_nav_sklad"] if not is_deliv else "🚗 Маршрут доставки (Яндекс)"
                    kb_client.add(tele_types.InlineKeyboardButton(label, url=nav_url))
                kb_client.add(tele_types.InlineKeyboardButton(t_client["btn_repeat"], callback_data=f"repeat_{order_id}"))

                client_msg = t_client["accepted"].format(order_id=order_id, body=client_text)
                bot.send_message(user_id, client_msg, parse_mode="HTML", reply_markup=kb_client)
            except Exception as client_err:
                print(f"[ERR CLIENT SEND] {user_id}: {client_err}")

        try:
            from ios_push import send_push_to_email, send_push_to_emails, STAFF_PUSH_ROLES

            client_email = str(data.get("email") or "").strip().lower()
            sum_txt = f"{total_sum:,.0f} ₽".replace(",", " ")
            if client_email:
                send_push_to_email(
                    client_email,
                    "Заказ принят",
                    f"Заказ #{order_id} на сумму {sum_txt} принят складом МИШКА",
                )
            load_ios_users()
            staff_emails = []
            for rec in list(IOS_USERS_DB.values()) + list(BUILTIN_STAFF_ACCOUNTS.values()):
                if str(rec.get("role", "")).lower() in STAFF_PUSH_ROLES:
                    staff_emails.append(rec.get("email"))
            send_push_to_emails(
                staff_emails,
                "Новый заказ на сборке",
                f"#{order_id} · {sum_txt} · {data.get('client_name', 'Клиент')}",
            )
        except Exception as push_err:
            print(f"[IOS_PUSH] new order notify: {push_err}")

        resp_payload = {
            "status": "ok",
            "order_id": order_id,
            "total": total_sum,
            "items": ACTIVE_ORDERS[order_id]["items"],
        }
        if idem_key:
            db_save_idempotency(idem_key, str(user_id or ""), request.path, 200, resp_payload)
        return jsonify(resp_payload), 200

    except OrderValidationError as e:
        return jsonify({"status": "error", "message": str(e)}), 400
    except Exception as e:
        print(f"[ERROR API] {e}")
        return jsonify({"error": str(e)}), 500


@orders_bp.route("/api/orders/<order_id>/qr.svg", methods=["GET"])
def api_order_qr_svg(order_id):
    """Возвращает векторный QR-код заказа (SVG) для самовывоза и сканирования на складе."""
    from flask import Response
    from qr_utils import generate_order_qr_svg

    oid = "".join(ch for ch in str(order_id or "") if ch.isalnum() or ch in ("_", "-"))
    if not oid:
        return jsonify({"status": "error", "message": "Некорректный номер заказа"}), 400
    base_url = request.host_url.rstrip("/") if request.host_url else ""
    svg_str = generate_order_qr_svg(oid, base_url=base_url, size=220)
    resp = Response(svg_str, mimetype="image/svg+xml")
    resp.headers["Cache-Control"] = "public, max-age=86400"
    return resp


def _build_pickup_card_payload(oid: str, order: dict, staff_actor: dict = None, viewer_role: str = ROLE_WAREHOUSE) -> dict:
    from warehouse_items import is_physical_goods_item, is_delivery_fee_item, sync_delivery_collected_flags
    sync_delivery_collected_flags(order)
    role = normalize_role(viewer_role or (staff_actor.get("role") if staff_actor else ROLE_PARTNER))
    show_prices = can_view_item_prices(role)
    items = order.get("items") or []
    collected = order.get("collected") or []
    status_labels = {
        "active": "В сборке на складе", "in_assembly": "В сборке на складе",
        "completed": "Собран и готов к выдаче", "assembled": "Собран и готов к выдаче",
        "paid": "Оплачен и выдан", "cancelled": "Отменён",
    }
    raw_st = str(order.get("status", "active")).lower()
    card_items = []
    total_goods = collected_goods = 0
    for idx, it in enumerate(items):
        is_col = bool(collected[idx]) if idx < len(collected) else False
        is_phys = is_physical_goods_item(it)
        is_deliv = is_delivery_fee_item(it)
        if is_phys:
            total_goods += 1
            if is_col:
                collected_goods += 1
        row = {
            "index": idx, "item_key": str(it.get("item_key") or it.get("code") or f"item_{idx}"),
            "name": str(it.get("name", "Позиция")), "qty": float(it.get("qty", 1)),
            "unit": str(it.get("unit", "шт")), "is_collected": is_col,
            "is_physical": is_phys, "is_delivery": is_deliv, "is_work": bool(it.get("is_work")),
        }
        if show_prices:
            row["price"] = float(it.get("price", 0))
        card_items.append(row)

    order_dto = {
        "order_id": oid, "client_name": str(order.get("client_name", "Заказчик")),
        "phone": str(order.get("phone", "")), "status": raw_st,
        "status_label": status_labels.get(raw_st, raw_st),
        "cancel_reason": order.get("cancel_reason") or "",
        "delivery_type": str(order.get("delivery_type", "Самовывоз со склада")),
        "delivery_info": str(order.get("delivery_info", "-")),
        "total_goods": total_goods, "collected_goods": collected_goods, "items": card_items,
    }
    if show_prices:
        order_dto["payment_method"] = order.get("payment_method") or ""
        order_dto["total_sum"] = float(order.get("total_sum", 0))
    return {
        "status": "ok", "can_manage": bool(staff_actor),
        "staff_name": str(staff_actor.get("name") or "") if staff_actor else "",
        "staff_role": str(staff_actor.get("role") or "") if staff_actor else "",
        "order": order_dto,
    }


@orders_bp.route("/api/orders/<order_id>/pickup_card", methods=["GET"])
def api_order_pickup_card(order_id):
    actor = resolve_authenticated_actor()
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация для просмотра карточки заказа"}), 401
    order, oid = get_active_order(order_id)
    if not order:
        return jsonify({"status": "error", "message": f"Заказ #{order_id} не найден"}), 404
    role = normalize_role(actor.get("role"))
    staff_actor = actor if role in (ROLE_ADMIN, ROLE_WAREHOUSE) else None
    if not staff_actor:
        if role == ROLE_FOREMAN and foreman_assigned_to_order(order, actor):
            pass
        elif role == ROLE_PARTNER and _order_belongs_to_any_linked_identity(
            order, user_id=str(actor.get("id") or ""), email=str(actor.get("email") or ""), phone=str(actor.get("phone") or ""),
        ):
            pass
        else:
            return jsonify({"status": "error", "message": "Нет доступа к этому заказу"}), 403
    return jsonify(_build_pickup_card_payload(oid, order, staff_actor=staff_actor, viewer_role=role)), 200


@orders_bp.route("/api/orders/<order_id>/pickup_collect_all", methods=["POST"])
def api_order_pickup_collect_all(order_id):
    """Отмечает все товарные позиции заказа как собранные на складе в 1 нажатие."""
    data = request.json or {}
    staff_actor = _resolve_order_staff_actor(data)
    if not staff_actor:
        return jsonify({"status": "error", "message": "Доступ только для сотрудников склада"}), 403

    order, oid = get_active_order(order_id)
    if not order:
        return jsonify({"status": "error", "message": f"Заказ #{order_id} не найден"}), 404

    items = order.get("items") or []
    order["collected"] = [True] * len(items)
    persist_active_orders(oid)
    try:
        from bot_handlers import sync_order_telegram_keyboards
        sync_order_telegram_keyboards(oid)
    except Exception:
        pass
    return jsonify(_build_pickup_card_payload(oid, order, staff_actor=staff_actor, viewer_role=staff_actor.get("role", ROLE_WAREHOUSE))), 200


# ==============================================================================
# РЕФЕРАЛЬНЫЙ КЭШБЭК-КОШЕЛЁК МОНТАЖНИКОВ И ДИЛЕРОВ
# ==============================================================================
@orders_bp.route("/api/referral/profile", methods=["GET"])
def api_referral_profile():
    try:
        load_ios_users()
        actor = user_from_bearer(request, IOS_USERS_DB, builtin_staff_accounts_live())
        uid = (actor or {}).get("id") or request.args.get("user_id", "")
        email = (actor or {}).get("email") or request.args.get("email", "")
        phone = (actor or {}).get("phone") or request.args.get("phone", "")
        if not uid or str(uid) == "0":
            uid = _extract_tg_uid_from_init_data(
                request.args.get("init_data") or request.headers.get("X-Telegram-Init-Data") or ""
            )
        from referral_wallet import get_partner_dashboard
        dash = get_partner_dashboard(user_id=str(uid), email=str(email), phone=str(phone))
        return jsonify({"status": "ok", **dash}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/referral/activate", methods=["POST"])
def api_referral_activate():
    try:
        load_ios_users()
        actor = user_from_bearer(request, IOS_USERS_DB, builtin_staff_accounts_live())
        data = request.json or {}
        uid = (actor or {}).get("id") or data.get("user_id") or ""
        if not uid or str(uid) == "0":
            uid = _extract_tg_uid_from_init_data(
                data.get("init_data") or request.headers.get("X-Telegram-Init-Data") or ""
            )
        email = (actor or {}).get("email") or data.get("email") or ""
        phone = (actor or {}).get("phone") or data.get("phone") or ""
        name = (actor or {}).get("name") or data.get("name") or ""
        from referral_wallet import get_or_create_partner_profile, get_partner_dashboard
        partner = get_or_create_partner_profile(
            user_id=str(uid),
            email=str(email),
            phone=str(phone),
            name=str(name),
            auto_create=True,
        )
        if not partner:
            return jsonify({"status": "error", "message": "Укажите телефон или откройте приложение в Telegram для активации кошелька"}), 400
        dash = get_partner_dashboard(user_id=str(uid), email=str(email), phone=str(phone))
        return jsonify({"status": "ok", **dash}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/referral/validate_promo", methods=["POST"])
def api_referral_validate_promo():
    try:
        data = request.json or {}
        code = str(data.get("promo_code") or "").strip()
        uid = str(data.get("user_id") or "").strip()
        if not uid or uid == "0":
            uid = _extract_tg_uid_from_init_data(
                data.get("init_data") or request.headers.get("X-Telegram-Init-Data") or ""
            )
        from referral_wallet import validate_promo_code
        res = validate_promo_code(
            code,
            buyer_user_id=uid,
            buyer_email=str(data.get("email") or ""),
            buyer_phone=str(data.get("phone") or ""),
        )
        return jsonify({"status": "ok" if res.get("valid") else "error", **res}), 200 if res.get("valid") else 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/v2/orders/<order_id>/mounting_card.xlsx", methods=["GET"])
def api_v2_order_mounting_card_xlsx(order_id):
    """Экспорт Excel-карточки монтажа: для admin — полная (2 листа), для foreman — строго без цен позиций."""
    actor = resolve_authenticated_actor()
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
    role = normalize_role(actor.get("role"))
    if role not in (ROLE_ADMIN, ROLE_FOREMAN):
        return jsonify({"status": "error", "message": "Карточка монтажа доступна только администратору и назначенному бригадиру"}), 403
    order, oid = get_active_order(order_id)
    if not order:
        return jsonify({"status": "error", "message": f"Заказ #{order_id} не найден"}), 404
    if role == ROLE_FOREMAN and not foreman_assigned_to_order(order, actor):
        return jsonify({"status": "error", "message": "Нет доступа к чужому монтажному заданию"}), 403
    from mounting_card_excel import card_dict_from_order, build_mounting_card_xlsx_bytes
    card = card_dict_from_order(oid, order)
    export_role = "foreman" if (role == ROLE_FOREMAN or str(request.args.get("view") or "").lower() == "foreman") else "admin"
    xlsx_bytes = build_mounting_card_xlsx_bytes(card, role=export_role)
    return send_file(
        _io.BytesIO(xlsx_bytes),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=f"mishka_mounting_card_{oid}.xlsx",
    )


@orders_bp.route("/api/v2/orders/<order_id>/mounting_card", methods=["GET", "POST"])
def api_v2_order_mounting_card(order_id):
    data = (request.json or {}) if request.method == "POST" else {}
    actor = resolve_authenticated_actor(data)
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
    role = normalize_role(actor.get("role"))
    if role not in (ROLE_ADMIN, ROLE_FOREMAN):
        return jsonify({"status": "error", "message": "Монтажная карточка доступна только администратору и бригадиру"}), 403

    if request.method == "POST":
        if role != ROLE_ADMIN:
            return jsonify({"status": "error", "message": "Редактировать финансовые поля карточки может только администратор"}), 403
        with get_order_lock(order_id):
            order, oid = get_active_order(order_id)
            if not order:
                return jsonify({"status": "error", "message": f"Заказ #{order_id} не найден"}), 404
            old_snap = {
                "payment_method": order.get("payment_method"),
                "paid_confirmed": order.get("paid_confirmed"),
                "foreman_salary": order.get("foreman_salary"),
                "to_office_manual": order.get("to_office_manual"),
            }
            raw = order.setdefault("raw_data", {})
            if "payment_method" in data:
                pm = str(data.get("payment_method") or "").strip().lower()
                if pm in ("безнал", "invoice", "счёт", "счет"):
                    order["payment_method"] = "invoice"
                elif pm in ("перевод", "bank_transfer"):
                    order["payment_method"] = "bank_transfer"
                else:
                    order["payment_method"] = "cash"
            if "prepayment" in data or "paid_confirmed" in data:
                order["paid_confirmed"] = max(0.0, float(data.get("paid_confirmed", data.get("prepayment")) or 0.0))
            if "foreman_salary" in data:
                v = data.get("foreman_salary")
                order["foreman_salary"] = None if (v is None or str(v).strip() == "") else float(v)
            if "to_office_manual" in data:
                v = data.get("to_office_manual")
                order["to_office_manual"] = None if (v is None or str(v).strip() == "") else float(v)
            if "client_name" in data or "end_client_name" in data:
                cn_val = str(data.get("end_client_name") if "end_client_name" in data else data.get("client_name") or "").strip()
                order["end_client_name"] = cn_val
                raw["end_client_name"] = cn_val
            if "partner_name" in data:
                pn_val = str(data.get("partner_name") or "").strip()
                order["partner_name"] = pn_val
                raw["partner_name"] = pn_val
            if "partner_phone" in data:
                pp_val = str(data.get("partner_phone") or "").strip()
                if pp_val:
                    order["phone"] = pp_val
                    raw["phone"] = pp_val
            if "client_phone" in data:
                cp = str(data.get("client_phone") or "").strip()
                order["customer_phone"] = cp
                raw["customer_phone"] = cp
            if "address" in data:
                import re as _re
                addr = _re.sub(r"\s*\(Геоточка:[^)]*\)\s*$", "", str(data.get("address") or "").strip()).strip()
                order["delivery_address"] = addr
                raw["delivery_address"] = addr
            if "geopoint" in data or "delivery_lat" in data or "delivery_lon" in data:
                lat_v = data.get("delivery_lat")
                lon_v = data.get("delivery_lon")
                if (lat_v is None or lon_v is None) and data.get("geopoint"):
                    try:
                        from delivery_module import parse_coordinates
                        parsed_pt = parse_coordinates(str(data.get("geopoint") or ""))
                        if parsed_pt:
                            lat_v, lon_v = parsed_pt
                    except Exception:
                        pass
                if lat_v is not None and lon_v is not None and str(lat_v).strip() != "" and str(lon_v).strip() != "":
                    try:
                        lat_f, lon_f = float(lat_v), float(lon_v)
                        from delivery_module import yandex_navi_url, yandex_maps_url
                        order["delivery_lat"] = lat_f
                        order["delivery_lon"] = lon_f
                        raw["delivery_lat"] = lat_f
                        raw["delivery_lon"] = lon_f
                        order["yandex_navi_url"] = yandex_navi_url(lat_f, lon_f)
                        raw["yandex_navi_url"] = order["yandex_navi_url"]
                        order["yandex_maps_url"] = yandex_maps_url(lat_f, lon_f)
                        raw["yandex_maps_url"] = order["yandex_maps_url"]
                    except (TypeError, ValueError):
                        pass
            if "mounting_date" in data:
                raw["delivery_time"] = str(data.get("mounting_date") or "").strip()
            if "foreman_note" in data:
                order["assigned_foreman_name"] = str(data.get("foreman_note") or "").strip()
            ACTIVE_ORDERS[oid] = order
            persist_active_orders(oid)
            log_audit_event(
                str(actor.get("email") or actor.get("id")),
                "mounting_card_update",
                oid,
                f"Обновлена монтажная карточка #{oid}",
                old_value=old_snap,
                new_value={
                    "payment_method": order.get("payment_method"),
                    "paid_confirmed": order.get("paid_confirmed"),
                    "foreman_salary": order.get("foreman_salary"),
                    "to_office_manual": order.get("to_office_manual"),
                },
            )

    order, oid = get_active_order(order_id)
    if not order:
        return jsonify({"status": "error", "message": f"Заказ #{order_id} не найден"}), 404
    if role == ROLE_FOREMAN and not foreman_assigned_to_order(order, actor):
        return jsonify({"status": "error", "message": "Нет доступа к чужому монтажному заданию"}), 403

    from mounting_card_excel import card_dict_from_order
    card = card_dict_from_order(oid, order)
    mat_sum = round(sum(x["qty"] * x["price"] for x in card["materials"]), 2)
    wrk_sum = round(sum(x["qty"] * x["price"] for x in card["works"]), 2)
    total_sum = float(card.get("total_sum") or (mat_sum + wrk_sum))
    prepay = float(card.get("prepayment") or 0.0)
    is_cashless = "безнал" in str(card.get("payment_method") or "").lower()
    to_collect = max(0.0, round(total_sum - prepay, 2))
    to_office_manual = card.get("to_office_manual")
    to_office = float(to_office_manual) if isinstance(to_office_manual, (int, float)) else to_collect

    if role == ROLE_FOREMAN:
        safe_card = {
            "order_number": card["order_number"],
            "mounting_date": card["mounting_date"],
            "address": card["address"],
            "geopoint": card.get("geopoint", ""),
            "delivery_lat": card.get("delivery_lat"),
            "delivery_lon": card.get("delivery_lon"),
            "yandex_navi_url": card.get("yandex_navi_url", ""),
            "yandex_maps_url": card.get("yandex_maps_url", ""),
            "delivery_distance_km": card.get("delivery_distance_km"),
            "client_name": card["client_name"],
            "client_phone": card["client_phone"],
            "partner_name": card["partner_name"],
            "partner_phone": card["partner_phone"],
            "foreman_note": card["foreman_note"],
            "assigned_foreman_id": str(order.get("assigned_foreman_id") or ""),
            "assigned_foreman_name": str(order.get("assigned_foreman_name") or ""),
            "cash_reports": list(order.get("cash_reports") or []),
            "payment_method": card["payment_method"],
            "is_cashless": is_cashless,
            "total_sum": total_sum,
            "prepayment": prepay,
            "to_collect": 0.0 if is_cashless else to_collect,
            "to_collect_text": "Оплата без нал" if is_cashless else f"{to_collect:,.0f} ₽".replace(",", " "),
            "to_office_text": "Оплата без нал" if is_cashless else f"{to_office:,.0f} ₽".replace(",", " "),
            "materials": [{"name": m["name"], "unit": m["unit"], "qty": m["qty"], "provided_by": m["provided_by"]} for m in card["materials"]],
            "works": [{"name": w["name"], "unit": w["unit"], "qty": w["qty"], "note": w["note"]} for w in card["works"]],
        }
        return jsonify({"status": "ok", "data": safe_card}), 200

    card["materials_sum"] = mat_sum
    card["works_sum"] = wrk_sum
    card["is_cashless"] = is_cashless
    card["to_collect"] = 0.0 if is_cashless else to_collect
    card["to_collect_text"] = "Оплата без нал" if is_cashless else f"{to_collect:,.0f} ₽".replace(",", " ")
    card["to_office"] = 0.0 if is_cashless else to_office
    card["to_office_text"] = "Оплата без нал" if is_cashless else f"{to_office:,.0f} ₽".replace(",", " ")
    card["warehouse_confirmed"] = bool(order.get("warehouse_confirmed", False))
    card["order_status"] = str(order.get("status") or "active")
    card["assigned_foreman_id"] = str(order.get("assigned_foreman_id") or "")
    card["assigned_foreman_name"] = str(order.get("assigned_foreman_name") or "")
    card["cash_reports"] = list(order.get("cash_reports") or [])
    from warehouse_items import is_physical_goods_item, sync_delivery_collected_flags
    sync_delivery_collected_flags(order)
    raw_items = order.get("items") or []
    col_flags = order.get("collected") or []
    card["assembly_items"] = [
        {
            "index": idx,
            "item_key": str(it.get("item_key") or it.get("code") or f"item_{idx}"),
            "name": str(it.get("name", "")),
            "qty": float(it.get("qty", 1)),
            "unit": str(it.get("unit", "шт")),
            "is_collected": bool(col_flags[idx]) if idx < len(col_flags) else False,
        }
        for idx, it in enumerate(raw_items)
        if is_physical_goods_item(it)
    ]
    return jsonify({"status": "ok", "data": card}), 200


_DOWNLOAD_TOKENS = {}
_DOWNLOAD_TOKENS_LOCK = __import__("threading").Lock()


def _create_download_token(order_id: str, fmt: str, export_role: str) -> str:
    import secrets as _sec
    import time as _t
    tok = _sec.token_urlsafe(24)
    now = _t.time()
    with _DOWNLOAD_TOKENS_LOCK:
        # Очистка просроченных токенов (> 10 минут)
        expired = [k for k, v in _DOWNLOAD_TOKENS.items() if now > v["expires_ts"]]
        for k in expired:
            _DOWNLOAD_TOKENS.pop(k, None)
        _DOWNLOAD_TOKENS[tok] = {
            "order_id": str(order_id),
            "fmt": str(fmt),
            "export_role": str(export_role),
            "expires_ts": now + 600,
        }
    return tok


@orders_bp.route("/api/admin/confirm_warehouse", methods=["POST"])
def api_admin_confirm_warehouse():
    """Подтверждает заказ на складе (резерв) из Mini App / мобильного приложения."""
    data = request.json or {}
    actor = _resolve_order_staff_actor(data)
    if not actor:
        return jsonify({"status": "error", "message": "Нет прав для подтверждения на складе"}), 403
    order_id = str(data.get("order_id") or data.get("orderId") or "").strip()
    if not order_id:
        return jsonify({"status": "error", "message": "Укажите order_id"}), 400
    ok = confirm_warehouse_reservation(order_id, str(actor.get("name") or "Склад МИШКА"))
    if not ok:
        return jsonify({"status": "error", "message": f"Заказ #{order_id} не найден"}), 404
    order, oid = get_active_order(order_id)
    try:
        from bot_handlers import sync_order_telegram_keyboards
        sync_order_telegram_keyboards(oid)
    except Exception:
        pass
    return jsonify({"status": "ok", "data": _serialize_order_for_ios(oid, order, viewer_role=actor.get("role", ROLE_ADMIN))}), 200


@orders_bp.route("/api/v2/orders/<order_id>/mounting_card.pdf", methods=["GET"])
def api_v2_order_mounting_card_pdf(order_id):
    """Экспорт PDF-карточки монтажа: admin — полная (или ?view=foreman), foreman — карточка бригадира."""
    actor = resolve_authenticated_actor()
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
    role = normalize_role(actor.get("role"))
    if role not in (ROLE_ADMIN, ROLE_FOREMAN):
        return jsonify({"status": "error", "message": "Карточка монтажа доступна только администратору и назначенному бригадиру"}), 403
    order, oid = get_active_order(order_id)
    if not order:
        return jsonify({"status": "error", "message": f"Заказ #{order_id} не найден"}), 404
    if role == ROLE_FOREMAN and not foreman_assigned_to_order(order, actor):
        return jsonify({"status": "error", "message": "Нет доступа к чужому монтажному заданию"}), 403
    from mounting_card_excel import card_dict_from_order
    from mounting_card_pdf import build_mounting_card_pdf_bytes
    card = card_dict_from_order(oid, order)
    export_role = "foreman" if (role == ROLE_FOREMAN or str(request.args.get("view") or "").lower() == "foreman") else "admin"
    pdf_bytes = build_mounting_card_pdf_bytes(card, role=export_role)
    fname = f"mishka_foreman_card_{oid}.pdf" if export_role == "foreman" else f"mishka_mounting_card_{oid}.pdf"
    return send_file(
        _io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=fname,
    )


@orders_bp.route("/api/v2/orders/<order_id>/mounting_card/download_link", methods=["POST"])
def api_v2_mounting_card_download_link(order_id):
    """Выдаёт временную (10 мин.) ссылку на скачивание Excel или PDF на компьютер (работает даже из Telegram WebView)."""
    data = request.json or {}
    actor = resolve_authenticated_actor(data)
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
    role = normalize_role(actor.get("role"))
    if role not in (ROLE_ADMIN, ROLE_FOREMAN):
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    order, oid = get_active_order(order_id)
    if not order:
        return jsonify({"status": "error", "message": f"Заказ #{order_id} не найден"}), 404
    if role == ROLE_FOREMAN and not foreman_assigned_to_order(order, actor):
        return jsonify({"status": "error", "message": "Нет доступа к чужому монтажному заданию"}), 403

    fmt = str(data.get("format") or "xlsx").strip().lower()
    if fmt not in ("xlsx", "pdf"):
        return jsonify({"status": "error", "message": "Формат: xlsx или pdf"}), 400
    view = str(data.get("view") or "admin").strip().lower()
    export_role = "foreman" if (role == ROLE_FOREMAN or view == "foreman") else "admin"
    tok = _create_download_token(oid, fmt, export_role)
    base_url = request.host_url.rstrip("/") if request.host_url else ""
    prefix = "Карточка_бригадира" if export_role == "foreman" else "Карточка_монтажа"
    return jsonify({
        "status": "ok",
        "token": tok,
        "path": f"/api/v2/downloads/{tok}",
        "url": f"{base_url}/api/v2/downloads/{tok}",
        "filename": f"{prefix}_{oid}.{fmt}",
    }), 200


@orders_bp.route("/api/v2/downloads/<token>", methods=["GET"])
def api_v2_download_by_token(token):
    """Скачивает Excel или PDF монтажной карточки по временному токену с заголовком Content-Disposition: attachment."""
    import time as _t
    with _DOWNLOAD_TOKENS_LOCK:
        entry = _DOWNLOAD_TOKENS.get(str(token or "").strip())
    if not entry or _t.time() > entry["expires_ts"]:
        return jsonify({"status": "error", "message": "Ссылка на скачивание истекла — нажмите кнопку скачивания ещё раз"}), 410
    order, oid = get_active_order(entry["order_id"])
    if not order:
        return jsonify({"status": "error", "message": "Заказ не найден"}), 404
    from mounting_card_excel import card_dict_from_order, build_mounting_card_xlsx_bytes
    card = card_dict_from_order(oid, order)
    export_role = entry["export_role"]
    fmt = entry["fmt"]
    prefix = "Kartochka_brigadira" if export_role == "foreman" else "Kartochka_montazha"
    if fmt == "pdf":
        from mounting_card_pdf import build_mounting_card_pdf_bytes
        raw = build_mounting_card_pdf_bytes(card, role=export_role)
        mime = "application/pdf"
    else:
        raw = build_mounting_card_xlsx_bytes(card, role=export_role)
        mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return send_file(
        _io.BytesIO(raw),
        mimetype=mime,
        as_attachment=True,
        download_name=f"{prefix}_{oid}.{fmt}",
    )


@orders_bp.route("/api/v2/orders/<order_id>/assign_foreman", methods=["POST"])
def api_v2_assign_foreman(order_id):
    """Назначает бригадира на заказ (только администратор). Отправляет уведомление бригадиру в Telegram."""
    data = request.json or {}
    actor = resolve_authenticated_actor(data)
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
    if normalize_role(actor.get("role")) != ROLE_ADMIN:
        return jsonify({"status": "error", "message": "Назначать бригадира может только администратор"}), 403

    foreman_id = str(data.get("foreman_id") or "").strip()
    foreman_name = str(data.get("foreman_name") or "").strip()
    foreman_email = str(data.get("foreman_email") or "").strip().lower()

    if foreman_id:
        load_ios_users()
        from staff_env_roles import list_all_foremen
        for fm in list_all_foremen(IOS_USERS_DB):
            if str(fm["id"]) == foreman_id:
                foreman_name = foreman_name or fm["name"]
                foreman_email = foreman_email or fm.get("email", "")
                break

    with get_order_lock(order_id):
        order, oid = get_active_order(order_id)
        if not order:
            return jsonify({"status": "error", "message": f"Заказ #{order_id} не найден"}), 404
        old_fm = {"id": order.get("assigned_foreman_id") or "", "name": order.get("assigned_foreman_name") or ""}
        order["assigned_foreman_id"] = foreman_id
        order["assigned_foreman_name"] = foreman_name
        order["assigned_foreman_email"] = foreman_email
        ACTIVE_ORDERS[oid] = order
        persist_active_orders(oid)

    log_audit_event(
        str(actor.get("email") or actor.get("id")),
        "foreman_assign",
        oid,
        f"Назначен бригадир на #{oid}: {foreman_name or foreman_id or 'снят'}",
        old_value=old_fm,
        new_value={"id": foreman_id, "name": foreman_name},
    )

    # Уведомляем бригадира в Telegram с кнопкой прямого открытия его кабинета /staff
    if foreman_id and foreman_id.isdigit() and TELEGRAM_ACTIVE and tele_types is not None:
        try:
            import os as _os
            from blueprints.core_bp import ASSET_VERSION
            from storage_utils import get_public_base_url
            render_url = get_public_base_url()
            staff_url = f"{render_url}/staff?v={ASSET_VERSION}&order={oid}"
            kb_fm = tele_types.InlineKeyboardMarkup(row_width=1)
            kb_fm.add(tele_types.InlineKeyboardButton("👷 Открыть монтажную карточку", web_app=tele_types.WebAppInfo(url=staff_url)))
            addr = order.get("delivery_address") or order.get("delivery_info") or "—"
            bot.send_message(
                int(foreman_id),
                f"👷 <b>Вам назначен монтаж по заказу #{oid}</b>\n"
                f"📍 <b>Объект:</b> {addr}\n"
                f"👤 <b>Клиент:</b> {order.get('client_name') or '—'}\n\n"
                f"Откройте карточку в кабинете бригадира, чтобы посмотреть комплектацию и загрузить фотоотчёт.",
                parse_mode="HTML",
                reply_markup=kb_fm,
            )
        except Exception as fm_err:
            print(f"[TG FOREMAN ASSIGN NOTIFY WARN] {foreman_id}: {fm_err}")

    return jsonify({
        "status": "ok",
        "data": {
            "order_id": oid,
            "assigned_foreman_id": foreman_id,
            "assigned_foreman_name": foreman_name,
        },
    }), 200


@orders_bp.route("/api/v2/orders/<order_id>/photos", methods=["GET"])
def api_v2_order_photos(order_id):
    """Список фотографий фотоотчёта по заказу (доступ: admin или назначенный foreman)."""
    actor = resolve_authenticated_actor()
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
    role = normalize_role(actor.get("role"))
    if role not in (ROLE_ADMIN, ROLE_FOREMAN):
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403
    order, oid = get_active_order(order_id)
    if not order:
        return jsonify({"status": "error", "message": "Заказ не найден"}), 404
    if role == ROLE_FOREMAN and not foreman_assigned_to_order(order, actor):
        return jsonify({"status": "error", "message": "Нет доступа к чужому монтажному заданию"}), 403

    from db_layer import init_db_and_migrate, db_session
    init_db_and_migrate()
    photos = []
    with db_session() as conn:
        rows = conn.execute(
            "SELECT media_id, filename, mime_type, size_bytes, uploaded_by, stage, comment, created_at "
            "FROM media_files WHERE order_id = ? ORDER BY created_at DESC",
            (oid,),
        ).fetchall()
        for r in rows:
            d = dict(r)
            d["url"] = f"/api/v2/media/{d['media_id']}"
            photos.append(d)
    return jsonify({"status": "ok", "data": photos}), 200


@orders_bp.route("/api/v2/orders/<order_id>/cash_report", methods=["POST"])
def api_v2_order_cash_report(order_id):
    """
    Фиксация получения наличных бригадиром (ТЗ §8.3):
    создаёт запись со статусом pending_confirmation и уведомляет администратора.
    Не засчитывается автоматически в paid_confirmed до подтверждения администратором.
    """
    import datetime as _dt
    import secrets as _sec
    data = request.json or {}
    actor = resolve_authenticated_actor(data)
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
    role = normalize_role(actor.get("role"))
    if role not in (ROLE_ADMIN, ROLE_FOREMAN):
        return jsonify({"status": "error", "message": "Доступ запрещён"}), 403

    try:
        amount = float(data.get("amount") or 0)
    except (TypeError, ValueError):
        amount = 0.0
    if amount <= 0:
        return jsonify({"status": "error", "message": "Укажите сумму наличных больше 0"}), 400
    comment = str(data.get("comment") or "").strip()[:300]

    with get_order_lock(order_id):
        order, oid = get_active_order(order_id)
        if not order:
            return jsonify({"status": "error", "message": "Заказ не найден"}), 404
        if role == ROLE_FOREMAN and not foreman_assigned_to_order(order, actor):
            return jsonify({"status": "error", "message": "Нет доступа к чужому монтажному заданию"}), 403

        entry = {
            "report_id": f"cr_{_sec.token_hex(4)}",
            "amount": round(amount, 2),
            "comment": comment,
            "reported_by": str(actor.get("name") or actor.get("email") or actor.get("id")),
            "reported_by_id": str(actor.get("id") or ""),
            "created_at": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "status": "pending_confirmation",
        }
        reports = list(order.get("cash_reports") or [])
        reports.insert(0, entry)
        order["cash_reports"] = reports
        ACTIVE_ORDERS[oid] = order
        persist_active_orders(oid)

    log_audit_event(
        str(actor.get("email") or actor.get("id")),
        "cash_report_created",
        oid,
        f"Зафиксированы наличные по #{oid}: {amount:,.0f} ₽ ({entry['reported_by']})",
        new_value=entry,
    )

    from telegram_gateway import send_message as tg_send_message
    from admin_config import OWNER_ADMIN_ID
    tg_send_message(
        OWNER_ADMIN_ID,
        f"💵 <b>Бригадир зафиксировал получение наличных</b>\n"
        f"Заказ: <b>#{oid}</b>\n"
        f"Сумма: <b>{amount:,.0f} ₽</b>\n"
        f"Сотрудник: {entry['reported_by']}\n"
        f"Комментарий: {comment or '—'}\n"
        f"<i>Подтвердите поступление в кабинете администратора (/staff).</i>".replace(",", " "),
    )
    return jsonify({"status": "ok", "data": entry}), 201


@orders_bp.route("/api/v2/orders/<order_id>/cash_report/<report_id>/confirm", methods=["POST"])
def api_v2_order_cash_report_confirm(order_id, report_id):
    """Подтверждение получения наличных администратором -> увеличивает paid_confirmed."""
    import datetime as _dt
    data = request.json or {}
    actor = resolve_authenticated_actor(data)
    if not actor:
        return jsonify({"status": "error", "message": "Требуется авторизация"}), 401
    if normalize_role(actor.get("role")) != ROLE_ADMIN:
        return jsonify({"status": "error", "message": "Подтверждать поступление денег может только администратор"}), 403

    with get_order_lock(order_id):
        order, oid = get_active_order(order_id)
        if not order:
            return jsonify({"status": "error", "message": "Заказ не найден"}), 404
        reports = list(order.get("cash_reports") or [])
        target = None
        for r in reports:
            if str(r.get("report_id")) == str(report_id):
                target = r
                break
        if not target:
            return jsonify({"status": "error", "message": "Запись о наличных не найдена"}), 404
        if target.get("status") == "confirmed":
            return jsonify({"status": "ok", "data": target, "paid_confirmed": float(order.get("paid_confirmed") or 0)}), 200
        old_paid = float(order.get("paid_confirmed") or 0.0)
        new_paid = round(old_paid + float(target.get("amount") or 0.0), 2)
        target["status"] = "confirmed"
        target["confirmed_at"] = _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        target["confirmed_by"] = str(actor.get("name") or actor.get("email") or "admin")
        order["cash_reports"] = reports
        order["paid_confirmed"] = new_paid
        ACTIVE_ORDERS[oid] = order
        persist_active_orders(oid)

    log_audit_event(
        str(actor.get("email") or actor.get("id")),
        "cash_report_confirmed",
        oid,
        f"Подтверждены наличные по #{oid}: +{target['amount']:,.0f} ₽ (итого оплачено: {new_paid:,.0f} ₽)",
        old_value={"paid_confirmed": old_paid},
        new_value={"paid_confirmed": new_paid, "report_id": report_id},
    )
    return jsonify({"status": "ok", "data": target, "paid_confirmed": new_paid}), 200
