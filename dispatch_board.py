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
        (["новориж", "волоколам", "ленинград", "истр", "красногорск", "солнечногорск", "клин", "химк", "зеленоград"], "Новорижское / Волоколамское / Ленинградское ш. (СЗ)" if False else "Новорижское / Ленинградское ш. (СЗ)"),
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

        slot = slots_by_oid.get(str(oid))
        auto_zone = detect_highway_zone(order)
        card = {
            "order_id": str(oid),
            "client_name": str(order.get("client_name", "Заказчик")),
            "phone": str(order.get("phone", "")),
            "status": st,
            "total_sum": float(order.get("total_sum", 0) or 0),
            "delivery_type": str(order.get("delivery_type", "")),
            "delivery_info": str(order.get("delivery_info", "")),
            "has_works": bool(order.get("has_works", order.get("is_works", False))),
            "distance_km": order.get("delivery_distance_km") or (order.get("raw_data") or {}).get("delivery_distance_km"),
            "highway_zone": (slot or {}).get("highway_zone") or auto_zone,
            "scheduled_date": (slot or {}).get("scheduled_date") or "",
            "time_slot": (slot or {}).get("time_slot") or "09:00-13:00",
            "vehicle_or_crew": (slot or {}).get("vehicle_or_crew") or "",
            "trip_group": (slot or {}).get("trip_group") or "",
            "dispatch_note": (slot or {}).get("dispatch_note") or "",
        }

        if slot and slot.get("scheduled_date") in days_data:
            days_data[slot["scheduled_date"]]["slots"].append(card)
        elif not slot and st in ("active", "in_assembly", "completed", "assembled"):
            unscheduled.append(card)

    # Анализируем совпадения по направлениям в один день (подсказка логисту объединить рейс)
    for d, day_obj in days_data.items():
        day_obj["slots"].sort(key=lambda x: (x["highway_zone"], x["time_slot"]))
        zone_counts = {}
        for c in day_obj["slots"]:
            z = c["highway_zone"]
            if z != "Самовывоз со склада":
                zone_counts[z] = zone_counts.get(z, 0) + 1
        for z, cnt in zone_counts.items():
            if cnt >= 2:
                day_obj["consolidation_hints"].append(
                    f"🚚 {z}: {cnt} заказа в один день — можно объединить в один рейс!"
                )

    return {
        "date_from": day_keys[0],
        "days": [days_data[d] for d in day_keys],
        "unscheduled": unscheduled,
        "highway_zones": HIGHWAY_ZONES,
    }
