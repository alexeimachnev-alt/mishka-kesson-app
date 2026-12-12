# -*- coding: utf-8 -*-
"""Маршруты расчёта смет, доставки, PDF-КП, облачных черновиков, истории заказов и сборки на складе."""
import io as _io
from flask import Blueprint, request, jsonify, send_file
from telebot import types as tele_types

from blueprints.shared import (
    IOS_USERS_DB,
    BUILTIN_STAFF_ACCOUNTS,
    bot,
    load_ios_users,
    builtin_staff_accounts_live,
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
    ADMIN_CHAT_IDS,
    MESSAGES,
    YANDEX_MAPS_URL,
    apply_personal_modifier_to_items,
)
from admin_config import get_user_discount_entry
from ios_auth_helpers import (
    can_manage_orders,
    can_modify_orders,
    map_order_status_for_ios,
    map_payment_type_ios,
    user_from_bearer,
    client_owns_order,
)
from audit_store import list_client_drafts, save_client_draft, delete_client_draft
from kp_pdf import generate_commercial_proposal_pdf
from account_linking import expand_linked_identities
from stock_service import (
    commit_stock_on_paid,
    release_stock_on_cancel,
    sync_stock_on_order_items_changed,
)
from retention_worker import record_abandoned_cart, schedule_maintenance_reminder

orders_bp = Blueprint("orders_bp", __name__)


def _well_spec_items_from_data(data: dict):
    from calc_well import get_well_items

    items = get_well_items(data)
    out = []
    for it in items:
        if float(it.get("qty", 0)) <= 0:
            continue
        out.append({
            "item_key": it.get("item_key"),
            "name": it.get("name"),
            "price": float(it.get("price", 0)),
            "qty": float(it.get("qty", 0)),
            "unit": it.get("unit") or "шт",
        })
    total = round(sum(x["price"] * x["qty"] for x in out), 2)
    return out, total


@orders_bp.route("/api/well_spec", methods=["POST"])
def api_well_spec():
    """Состав и цены сметы кессона с сервера (Mini App)."""
    data = request.json or {}
    try:
        items, total = _well_spec_items_from_data(data)
        return jsonify({"status": "ok", "items": items, "total": total}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/calc_well", methods=["POST"])
@orders_bp.route("/api/calculate", methods=["POST"])
def api_calculate():
    data = request.json or {}
    try:
        from delivery_module import ensure_delivery_pricing_in_data
        data = ensure_delivery_pricing_in_data(data)
    except Exception:
        pass
    try:
        raw_items = get_items_for_order(data)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e), "items": []}), 500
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
        from delivery_module import apply_delivery_to_order_items
        items, _ = apply_delivery_to_order_items(items, data)
        total = sum(x["price"] * x["qty"] for x in items)
    except Exception:
        pass

    if data.get("track_abandoned") and (uid or email or phone) and total > 0:
        try:
            record_abandoned_cart(
                user_id=str(uid or ""),
                email=email,
                phone=phone,
                client_name=str(data.get("client_name") or ""),
                total_sum=round(total, 2),
                items=items,
                state=data,
            )
        except Exception:
            pass

    return jsonify({"items": items, "total": round(total, 2), "personal_modifier": mod_pct, "promo_applied": promo_info, "status": "success"})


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
                from delivery_module import ensure_delivery_pricing_in_data, apply_delivery_to_order_items
                data2 = ensure_delivery_pricing_in_data(dict(data))
                items, _ = apply_delivery_to_order_items(items, data2)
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
    try:
        load_ios_users()
        actor = user_from_bearer(request, IOS_USERS_DB, builtin_staff_accounts_live())
        if request.method == "GET":
            uid = (actor or {}).get("id") or request.args.get("user_id", "")
            email = (actor or {}).get("email") or request.args.get("email", "")
            phone = (actor or {}).get("phone") or request.args.get("phone", "")
            drafts = list_client_drafts(user_id=str(uid), email=str(email), phone=str(phone))
            return jsonify({"status": "ok", "drafts": drafts}), 200

        data = request.json or {}
        if actor:
            data.setdefault("user_id", actor.get("id"))
            data.setdefault("email", actor.get("email"))
            data.setdefault("phone", actor.get("phone"))
        saved = save_client_draft(data)
        return jsonify({"status": "ok", "draft": saved}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/drafts/<draft_id>", methods=["DELETE"])
def api_delete_client_draft(draft_id):
    try:
        ok = delete_client_draft(draft_id)
        return jsonify({"status": "ok" if ok else "not_found"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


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


def _serialize_order_for_ios(oid: str, order: dict) -> dict:
    from warehouse_items import is_delivery_fee_item, sync_delivery_collected_flags

    sync_delivery_collected_flags(order)
    raw_items = order.get("items", [])
    collected_flags = order.get("collected", [False] * len(raw_items))
    ios_items = []
    for idx, it in enumerate(raw_items):
        is_col = collected_flags[idx] if idx < len(collected_flags) else False
        if is_delivery_fee_item(it):
            is_col = True
        ios_items.append({
            "itemKey": str(it.get("item_key") or it.get("code") or f"item_{idx}"),
            "name": str(it.get("name", "Позиция")),
            "qty": float(it.get("qty", 1)),
            "unit": str(it.get("unit", "шт")),
            "price": float(it.get("price", 0)),
            "isCollected": bool(is_col),
            "isWork": bool(it.get("is_work")),
            "category": str(it.get("category") or ("works" if it.get("is_work") else "goods")),
        })
    raw_status = str(order.get("status", "active"))
    return {
        "id": str(oid),
        "clientName": str(order.get("client_name", "Заказчик")),
        "email": str(order.get("raw_data", {}).get("email", "")),
        "phone": str(order.get("phone", "Не указан")),
        "deliveryType": str(order.get("delivery_type", "Самовывоз со склада")),
        "deliveryInfo": str(order.get("delivery_info", "-")),
        "totalSum": float(order.get("total_sum", 0)),
        "status": map_order_status_for_ios(raw_status),
        "internalStatus": raw_status,
        "paymentMethod": order.get("payment_method"),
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
        "deliveryPrice": order.get("delivery_price") or order.get("raw_data", {}).get("delivery_price"),
        "items": ios_items,
        "hasGoods": bool(order.get("has_goods", True)),
        "hasWorks": bool(order.get("has_works", order.get("is_works", False))),
        "isCombined": bool(order.get("is_combined", False)),
        "goodsSubtotal": float(order.get("goods_subtotal", 0)),
        "worksSubtotal": float(order.get("works_subtotal", 0)),
        "pickupQrURL": f"/api/orders/{oid}/qr.svg",
        "pickupPayload": f"MISHKA_ORDER:{oid}",
        "repeatParams": _repeat_params_for_ios(order),
    }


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
def api_ios_get_orders():
    try:
        load_ios_users()
        live_builtin = builtin_staff_accounts_live()
        actor = user_from_bearer(request, IOS_USERS_DB, live_builtin)

        role = str(request.args.get("role", "client")).lower()
        email = request.args.get("email", "").strip().lower()
        phone = request.args.get("phone", "").strip()
        user_id = request.args.get("user_id", "").strip()

        if actor:
            role = str(actor.get("role", role)).lower()
            email = str(actor.get("email") or email).strip().lower()
            phone = str(actor.get("phone") or phone).strip()
            user_id = str(actor.get("id") or user_id).strip()

        from calc_module import refresh_active_orders_from_db
        refresh_active_orders_from_db()
        results = []
        for oid, order in ACTIVE_ORDERS.items():
            if can_manage_orders(role):
                results.append(_serialize_order_for_ios(oid, order))
            elif _order_belongs_to_any_linked_identity(order, email=email, phone=phone, user_id=user_id):
                results.append(_serialize_order_for_ios(oid, order))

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
        import json as _json
        import urllib.parse as _up
        parsed = _up.parse_qs(str(init_data), keep_blank_values=False)
        user_raw = (parsed.get("user") or [""])[0]
        if user_raw:
            uobj = _json.loads(user_raw)
            uid_val = str(uobj.get("id") or "").strip()
            if uid_val and uid_val != "0":
                return uid_val
    except Exception:
        pass
    return ""


def _resolve_order_staff_actor(req_data: dict = None) -> dict | None:
    """
    Определяет сотрудника склада/менеджера по:
    1) Заголовку Authorization: Bearer <token> (iOS / Android / веб-вход сотрудника)
    2) Telegram user_id или init_data (для владельца, менеджеров и кладовщиков в Mini App)
    """
    load_ios_users()
    live_builtin = builtin_staff_accounts_live()
    actor = user_from_bearer(request, IOS_USERS_DB, live_builtin)
    if actor and not actor.get("blocked") and can_modify_orders(actor.get("role")):
        return actor

    req_data = req_data or {}
    raw_uid = str(
        req_data.get("user_id")
        or request.args.get("user_id")
        or ""
    ).strip()
    if not raw_uid or raw_uid == "0":
        init_d = str(
            req_data.get("init_data")
            or request.args.get("init_data")
            or request.headers.get("X-Telegram-Init-Data")
            or ""
        ).strip()
        raw_uid = _extract_tg_uid_from_init_data(init_d)

    if not raw_uid or raw_uid == "0":
        return None

    # Поиск среди встроенных и зарегистрированных сотрудников по id
    for rec in list(live_builtin.values()) + list(IOS_USERS_DB.values()):
        if str(rec.get("id") or "").strip() == raw_uid and not rec.get("blocked"):
            if can_modify_orders(rec.get("role")):
                return dict(rec)

    # Фоллбэк по ADMIN_CHAT_IDS из calc_module
    try:
        uid_int = int(raw_uid)
        if uid_int in ADMIN_CHAT_IDS:
            from calc_module import get_admin_name
            return {
                "id": raw_uid,
                "name": get_admin_name(uid_int),
                "role": "warehouse" if uid_int in (840231919, 840231920) else "manager",
            }
    except ValueError:
        pass
    return None


def _notify_client_telegram_status(order_id: str, order: dict, new_status: str, payment_type: str = "", cancel_reason: str = ""):
    """Отправляет клиенту уведомление в Telegram при смене статуса через QR-карточку или API."""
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

        if item_index is not None and str(item_index).strip() != "":
            idx = int(item_index)
            if idx < 0 or idx >= len(items):
                return jsonify({"status": "error", "message": "Позиция не найдена в заказе"}), 404
            if is_non_physical_service_item(items[idx]):
                order["collected"][idx] = True
            else:
                order["collected"][idx] = _resolve_target_bool(collected[idx])
        elif item_key:
            matched = False
            for idx, it in enumerate(items):
                k = str(it.get("item_key") or it.get("code") or f"item_{idx}")
                if k == item_key or str(it.get("name", "")) == item_key:
                    if is_non_physical_service_item(it):
                        order["collected"][idx] = True
                    else:
                        order["collected"][idx] = _resolve_target_bool(collected[idx])
                    matched = True
                    break
            if not matched:
                return jsonify({"status": "error", "message": "Позиция не найдена в заказе"}), 404
        else:
            return jsonify({"status": "error", "message": "Укажите item_index или item_key"}), 400

        persist_active_orders(order_id)
        try:
            from bot_handlers import sync_order_telegram_keyboards
            sync_order_telegram_keyboards(order_id)
        except Exception:
            pass
        return jsonify({"status": "ok", "data": _serialize_order_for_ios(order_id, order)}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@orders_bp.route("/api/admin/remove_item", methods=["POST"])
def api_ios_remove_item():
    try:
        from warehouse_items import is_delivery_fee_item

        data = request.json or {}
        actor = _resolve_order_staff_actor(data)
        if not actor:
            return jsonify({"status": "error", "message": "Нет прав на изменение заказа"}), 403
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
        return jsonify({"status": "ok", "data": _serialize_order_for_ios(order_id, order)}), 200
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
        return jsonify({"status": "ok", "data": _serialize_order_for_ios(order_id, order)}), 200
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
@orders_bp.route("/api/miniapp_order", methods=["POST"])
def handle_miniapp_order():
    try:
        load_ios_users()
        data = dict(request.json or {})
        actor = user_from_bearer(request, IOS_USERS_DB, builtin_staff_accounts_live())
        if actor and str(actor.get("role", "client")).lower() == "client":
            data["user_id"] = actor.get("id") or data.get("user_id") or data.get("chat_id")
            data["email"] = str(actor.get("email") or data.get("email") or "").strip().lower()
            if not data.get("phone"):
                data["phone"] = actor.get("phone") or data.get("client_phone")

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

        if user_id:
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

        return jsonify({
            "status": "ok",
            "order_id": order_id,
            "total": total_sum,
            "items": ACTIVE_ORDERS[order_id]["items"],
        }), 200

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


def _build_pickup_card_payload(oid: str, order: dict, staff_actor: dict = None) -> dict:
    from warehouse_items import is_physical_goods_item, is_delivery_fee_item, sync_delivery_collected_flags
    sync_delivery_collected_flags(order)
    items = order.get("items") or []
    collected = order.get("collected") or []

    status_labels = {
        "active": "В сборке на складе",
        "in_assembly": "В сборке на складе",
        "completed": "Собран и готов к выдаче",
        "assembled": "Собран и готов к выдаче",
        "paid": "Оплачен и выдан",
        "cancelled": "Отменён",
    }
    raw_st = str(order.get("status", "active")).lower()

    card_items = []
    total_goods = 0
    collected_goods = 0
    for idx, it in enumerate(items):
        is_col = bool(collected[idx]) if idx < len(collected) else False
        is_phys = is_physical_goods_item(it)
        is_deliv = is_delivery_fee_item(it)
        if is_phys:
            total_goods += 1
            if is_col:
                collected_goods += 1
        card_items.append({
            "index": idx,
            "item_key": str(it.get("item_key") or it.get("code") or f"item_{idx}"),
            "name": str(it.get("name", "Позиция")),
            "qty": float(it.get("qty", 1)),
            "unit": str(it.get("unit", "шт")),
            "price": float(it.get("price", 0)),
            "is_collected": is_col,
            "is_physical": is_phys,
            "is_delivery": is_deliv,
            "is_work": bool(it.get("is_work")),
        })

    return {
        "status": "ok",
        "can_manage": bool(staff_actor),
        "staff_name": str(staff_actor.get("name") or "") if staff_actor else "",
        "staff_role": str(staff_actor.get("role") or "") if staff_actor else "",
        "order": {
            "order_id": oid,
            "client_name": str(order.get("client_name", "Заказчик")),
            "phone": str(order.get("phone", "")),
            "status": raw_st,
            "status_label": status_labels.get(raw_st, raw_st),
            "payment_method": order.get("payment_method") or "",
            "cancel_reason": order.get("cancel_reason") or "",
            "delivery_type": str(order.get("delivery_type", "Самовывоз со склада")),
            "delivery_info": str(order.get("delivery_info", "-")),
            "total_sum": float(order.get("total_sum", 0)),
            "total_goods": total_goods,
            "collected_goods": collected_goods,
            "items": card_items,
        },
    }


@orders_bp.route("/api/orders/<order_id>/pickup_card", methods=["GET"])
def api_order_pickup_card(order_id):
    """Возвращает карточку заказа при сканировании QR-кода на складе или клиентом."""
    order, oid = get_active_order(order_id)
    if not order:
        return jsonify({"status": "error", "message": f"Заказ #{order_id} не найден"}), 404
    staff_actor = _resolve_order_staff_actor()
    return jsonify(_build_pickup_card_payload(oid, order, staff_actor=staff_actor)), 200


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
    return jsonify(_build_pickup_card_payload(oid, order, staff_actor=staff_actor)), 200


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
