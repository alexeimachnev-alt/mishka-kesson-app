# -*- coding: utf-8 -*-
"""
Диспетчерская «шахматка» рейсов доставки и выезда монтажных бригад ПК «МИШКА».
- Автоматически классифицирует заказы по направлениям/шоссе от склада (п. Некрасовский).
- Формирует календарную сетку на 7 дней с разбивкой по дням, направлениям и машинам/бригадам.
- Подсвечивает заказы на одном шоссе в один день для объединения в общий рейс.
"""
import datetime
import math
from db_layer import init_db_and_migrate, db_session

WAREHOUSE_LAT = 56.047416
WAREHOUSE_LON = 37.538633

HIGHWAY_ZONES = [
    "Дмитровское / Рогачёвское ш. (Север)",
    "Ярославское / Щёлковское ш. (СВ)",
    "Горьковское / Носовихинское ш. (Восток)",
    "Новорязанское / Егорьевское ш. (ЮВ)",
    "Симферопольское / Каширское ш. (Юг)",
    "Киевское / Минское ш. (ЮЗ / Запад)",
    "Новорижское / Ленинградское ш. (СЗ)",
    "Самовывоз со склада",
]


def detect_highway_zone(order: dict) -> str:
    """Определяет направление (шоссе) от склада в п. Некрасовский по координатам или адресу."""
    if not isinstance(order, dict):
        return HIGHWAY_ZONES[0]
    raw = order.get("raw_data") or {}
    deliv_type = str(order.get("delivery_type") or "")
    if not order.get("is_delivery") and "Самовывоз" in deliv_type:
        return "Самовывоз со склада"

    addr = (
        str(order.get("delivery_address") or "")
        + " "
        + str(order.get("delivery_info") or "")
        + " "
        + str(raw.get("delivery_address") or "")
    ).lower()

    keyword_rules = [
        (["дмитров", "яхром", "дубн", "талдом", "лобн", "долгопруд", "рогачев"], "Дмитровское / Рогачёвское ш. (Север)"),
        (["ярослав", "пушкин", "королев", "королёв", "мытищ", "сергиев", "щелков", "щёлков", "фрязин", "ивантеев"], "Ярославское / Щёлковское ш. (СВ)"),
        (["горьков", "балаших", "ногинск", "электростал", "орехово", "павловск", "носових", "железнодорож", "купавн"], "Горьковское / Носовихинское ш. (Восток)"),
        (["новорязан", "раменск", "жуковск", "люберц", "бронниц", "воскресенск", "коломн", "егорьев"], "Новорязанское / Егорьевское ш. (ЮВ)"),
        (["симферопол", "кашир", "подольск", "домодедов", "чехов", "серпухов", "видн", "ступин"], "Симферопольское / Каширское ш. (Юг)"),
        (["киевск", "минск", "можайск", "одинцов", "наро-фоминск", "апрелев", "троицк", "коммунарк"], "Киевское / Минское ш. (ЮЗ / Запад)"),
        (["новориж", "волоколам", "ленинград", "истр", "красногорск", "солнечногорск", "клин", "химк", "зеленоград"], "Новорижское / Ленинградское ш. (СЗ)"),
    ]
    for kws, zone in keyword_rules:
        if any(kw in addr for kw in kws):
            return zone

    lat = order.get("delivery_lat") or raw.get("delivery_lat")
    lon = order.get("delivery_lon") or raw.get("delivery_lon")
    try:
        if lat is not None and lon is not None:
            dlat = float(lat) - WAREHOUSE_LAT
            dlon = (float(lon) - WAREHOUSE_LON) * math.cos(math.radians(WAREHOUSE_LAT))
            # Азимут в градусах (0 = Север, 90 = Восток, 180 = Юг, 270 = Запад)
            bearing = (math.degrees(math.atan2(dlon, dlat)) + 360.0) % 360.0
            if bearing < 25 or bearing >= 335:
                return "Дмитровское / Рогачёвское ш. (Север)"
            elif bearing < 70:
                return "Ярославское / Щёлковское ш. (СВ)"
            elif bearing < 115:
                return "Горьковское / Носовихинское ш. (Восток)"
            elif bearing < 155:
                return "Новорязанское / Егорьевское ш. (ЮВ)"
            elif bearing < 205:
                return "Симферопольское / Каширское ш. (Юг)"
            elif bearing < 265:
                return "Киевское / Минское ш. (ЮЗ / Запад)"
            else:
                return "Новорижское / Ленинградское ш. (СЗ)"
    except (TypeError, ValueError):
        pass

    return "Дмитровское / Рогачёвское ш. (Север)"


def assign_dispatch_slot(
    order_id: str,
    *,
    scheduled_date: str,
    time_slot: str = "09:00-13:00",
    highway_zone: str = "",
    vehicle_or_crew: str = "",
    trip_group: str = "",
    dispatch_note: str = "",
    order_obj: dict = None,
) -> dict:
    init_db_and_migrate()
    oid = str(order_id or "").strip()
    if not oid:
        raise ValueError("Укажите номер заказа")
    s_date = str(scheduled_date or "").strip() or datetime.date.today().isoformat()
    try:
        datetime.date.fromisoformat(s_date)
    except ValueError:
        raise ValueError("Некорректный формат даты (ожидается ГГГГ-ММ-ДД)")
    zone = str(highway_zone or "").strip() or (detect_highway_zone(order_obj) if order_obj else HIGHWAY_ZONES[0])
    now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with db_session() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO dispatch_slots
               (order_id, scheduled_date, time_slot, highway_zone, vehicle_or_crew, trip_group, dispatch_note, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                oid,
                s_date,
                str(time_slot or "09:00-13:00").strip(),
                zone,
                str(vehicle_or_crew or "").strip(),
                str(trip_group or "").strip(),
                str(dispatch_note or "").strip(),
                now_str,
            ),
        )
        row = conn.execute("SELECT * FROM dispatch_slots WHERE order_id = ?", (oid,)).fetchone()
        return dict(row)


def unassign_dispatch_slot(order_id: str) -> bool:
    init_db_and_migrate()
    oid = str(order_id or "").strip()
    if not oid:
        return False
    with db_session() as conn:
        cur = conn.execute("DELETE FROM dispatch_slots WHERE order_id = ?", (oid,))
        return cur.rowcount > 0


def build_dispatch_board(orders_map: dict, *, date_from: str = "", days: int = 7) -> dict:
    """Строит 7-дневную диспетчерскую шахматку рейсов и бригад."""
    init_db_and_migrate()
    try:
        start_dt = datetime.date.fromisoformat(date_from) if date_from else datetime.date.today()
    except ValueError:
        start_dt = datetime.date.today()
    num_days = max(1, min(int(days or 7), 14))
    day_keys = [(start_dt + datetime.timedelta(days=i)).isoformat() for i in range(num_days)]

    with db_session() as conn:
        slots_by_oid = {
            str(r["order_id"]): dict(r)
            for r in conn.execute("SELECT * FROM dispatch_slots").fetchall()
        }

    days_data = {
        d: {
            "date": d,
            "weekday": ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"][datetime.date.fromisoformat(d).weekday()],
            "slots": [],
            "consolidation_hints": [],
            "consolidated_zones": [],
        }
        for d in day_keys
    }
    unscheduled = []

    for oid, order in (orders_map or {}).items():
        if not isinstance(order, dict):
            continue
        st = str(order.get("status", "active")).lower()
        if st == "cancelled":
            continue

        raw = order.get("raw_data") or {}
        slot = slots_by_oid.get(str(oid))
        auto_zone = detect_highway_zone(order)
        lat = order.get("delivery_lat") if order.get("delivery_lat") is not None else raw.get("delivery_lat")
        lon = order.get("delivery_lon") if order.get("delivery_lon") is not None else raw.get("delivery_lon")
        geopoint = ""
        nav_url = str(order.get("yandex_navi_url") or raw.get("yandex_navi_url") or "").strip()
        try:
            if lat is not None and lon is not None and str(lat).strip() != "" and str(lon).strip() != "":
                lf, lof = float(lat), float(lon)
                geopoint = f"{lf:.6f}, {lof:.6f}"
                if not nav_url:
                    nav_url = f"https://yandex.ru/navi?whatshere%5Bpoint%5D={lof},{lf}&whatshere%5Bzoom%5D=16"
        except (TypeError, ValueError):
            pass

        end_client = str(order.get("end_client_name") or raw.get("end_client_name") or raw.get("customer_name") or "").strip()
        card = {
            "order_id": str(oid),
            "client_name": str(order.get("client_name", "Заказчик")),
            "end_client_name": end_client,
            "phone": str(order.get("phone", "")),
            "customer_phone": str(order.get("customer_phone") or raw.get("customer_phone") or ""),
            "status": st,
            "total_sum": float(order.get("total_sum", 0) or 0),
            "delivery_type": str(order.get("delivery_type", "")),
            "delivery_address": str(order.get("delivery_address") or raw.get("delivery_address") or ""),
            "delivery_info": str(order.get("delivery_info", "")),
            "geopoint": geopoint,
            "yandex_navi_url": nav_url,
            "has_goods": bool(order.get("has_goods", True)),
            "has_works": bool(order.get("has_works", order.get("is_works", False))),
            "warehouse_confirmed": bool(order.get("warehouse_confirmed", False)),
            "assigned_foreman_id": str(order.get("assigned_foreman_id") or ""),
            "assigned_foreman_name": str(order.get("assigned_foreman_name") or ""),
            "distance_km": order.get("delivery_distance_km") or raw.get("delivery_distance_km"),
            "highway_zone": (slot or {}).get("highway_zone") or auto_zone,
            "scheduled_date": (slot or {}).get("scheduled_date") or "",
            "time_slot": (slot or {}).get("time_slot") or "09:00-13:00",
            "vehicle_or_crew": (slot or {}).get("vehicle_or_crew") or str(order.get("assigned_foreman_name") or ""),
            "trip_group": (slot or {}).get("trip_group") or "",
            "dispatch_note": (slot or {}).get("dispatch_note") or "",
        }

        if slot and slot.get("scheduled_date") in days_data:
            days_data[slot["scheduled_date"]]["slots"].append(card)
        elif not slot and st in ("active", "in_assembly", "completed", "assembled"):
            unscheduled.append(card)

    # Сортируем нераспределённые: сначала собранные/готовые к выезду, затем по ID убыв.
    unscheduled.sort(
        key=lambda x: (
            0 if x["status"] in ("completed", "assembled") else 1,
            -(int(x["order_id"]) if x["order_id"].isdigit() else 0),
        )
    )

    # Анализируем совпадения по направлениям в один день (подсказка логисту объединить рейс)
    zone_opportunities = {}
    for d, day_obj in days_data.items():
        day_obj["slots"].sort(key=lambda x: (x["highway_zone"], x["time_slot"]))
        zone_groups = {}
        for c in day_obj["slots"]:
            z = c["highway_zone"]
            if z != "Самовывоз со склада":
                zone_groups.setdefault(z, []).append(c)
        for z, grp in zone_groups.items():
            for c in grp:
                c["same_zone_day_count"] = len(grp)
            # Записываем активный рейс по шоссе для подсказок нераспределённым заказам
            zone_opportunities.setdefault(z, []).append({
                "scheduled_date": d,
                "weekday": day_obj["weekday"],
                "time_slot": grp[0]["time_slot"],
                "vehicle_or_crew": grp[0]["vehicle_or_crew"],
                "trip_group": grp[0]["trip_group"] or f"Рейс {d[5:]} · {z.split('(')[0].strip()}",
                "orders_count": len(grp),
                "order_ids": [x["order_id"] for x in grp],
            })
            if len(grp) >= 2:
                day_obj["consolidated_zones"].append(z)
                day_obj["consolidation_hints"].append(
                    f"🚚 {z}: {len(grp)} заказа в один день — можно объединить в общий рейс!"
                )

    return {
        "date_from": day_keys[0],
        "days": [days_data[d] for d in day_keys],
        "unscheduled": unscheduled,
        "highway_zones": HIGHWAY_ZONES,
        "zone_opportunities": zone_opportunities,
    }
