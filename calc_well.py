# -*- coding: utf-8 -*-
from constants import PRICES, KESSON_MODELS, TANK_CATALOG, PUMP_CATALOG, VFD_TANK_KEYS, BASELINE_KESSON_MODELS, BASELINE_TANK_CATALOG, round_length_custom
from well_bundle_items import (
    well_line,
    kesson_ga_ppr_after_tank_lines,
    kesson_vfd_ppr_interior_lines,
    kesson_vfd_closing_lines,
    extend_kesson_trench_pdf_order,
)


def _extend_spec(items, spec):
    for key, qty, unit in spec:
        items.append(well_line(key, qty, unit))

def get_well_items(data):
    raw_depth = float(data.get("depth", 40))
    from order_lines import routes
    distances = routes(data)
    houses_count = len(distances)

    bundle_reference = bool(data.get("bundle_reference"))
    # 1. Длины: в режиме эталонной сборки — 1 м (сверка с таблицей); иначе правило округления
    if bundle_reference:
        pump_h = 1
        route_lengths = [1] * len(distances)
        total_dist_m = 1 if len(distances) == 1 else len(distances)
        total_pipe_pnd_32 = 1
    else:
        pump_h = round_length_custom(raw_depth)
        route_lengths = distances
        total_dist_m = round(sum(route_lengths), 3)
        total_pipe_pnd_32 = None

    selected_kesson_key = data.get("chosen_kesson", "kesson_m1")
    price_tier = data.get("price_tier", "dealer")  # 'dealer' (скидка 40%) или 'retail' (розница)
    equip_type = data.get("equip_type", "kesson_vfd")
    chosen_tank_key = str(data.get("chosen_tank") or ("tank_8bw" if equip_type == "kesson_vfd" else "tank_100vt"))
    if equip_type == "kesson_vfd" and chosen_tank_key not in VFD_TANK_KEYS:
        chosen_tank_key = "tank_8bw"
    elif equip_type in ("kesson_ga", "adapter") and chosen_tank_key in VFD_TANK_KEYS:
        chosen_tank_key = "tank_100vt"
    chosen_pump_key = str(data.get("chosen_pump", "pump_none"))
    heat_houses = selected_heat_houses(data, houses_count)
    heat_cable_len = float(data.get("heat_cable_length", 3 * len(heat_houses)))
    include_adapter_hydrants = bool(data.get("include_adapter_hydrants", False))
    sgon_32_qty = int(data.get("sgon_32_qty", 0))

    base_kesson_obj = (
        KESSON_MODELS.get(selected_kesson_key)
        or KESSON_MODELS.get("kesson_m1")
        or BASELINE_KESSON_MODELS.get(selected_kesson_key)
        or BASELINE_KESSON_MODELS["kesson_m1"]
    )
    kesson_price = base_kesson_obj.get("retail_price", base_kesson_obj["price"]) if price_tier == "retail" else base_kesson_obj.get("dealer_price", base_kesson_obj["price"])
    tier_label = "Розн." if price_tier == "retail" else "Дилер -40%"
    kesson_obj = {"name": f"{base_kesson_obj['name']} [{tier_label}]", "price": kesson_price}
    default_tank_key = "tank_8bw" if equip_type == "kesson_vfd" else "tank_100vt"
    tank_obj = (
        TANK_CATALOG.get(chosen_tank_key)
        or BASELINE_TANK_CATALOG.get(chosen_tank_key)
        or TANK_CATALOG.get(default_tank_key)
        or BASELINE_TANK_CATALOG[default_tank_key]
    )
    pump_obj = PUMP_CATALOG.get(chosen_pump_key, PUMP_CATALOG["pump_none"])

    items = []

    if pump_obj["price"] > 0:
        items.append({
            "item_key": chosen_pump_key, "name": pump_obj["name"], "qty": 1, 
            "unit": "шт", "unit_key": "unit_pcs", "price": pump_obj["price"]
        })

    if equip_type == "adapter":
        items.extend([
            {"item_key": "adapter_tim_1", "name": "Адаптер скважинный со сливным клапаном 1' TIM", "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["adapter_tim_1"]},
            {"item_key": "cover_adapter", "name": "Крышка скважины Джилекс КС 110-133", "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["cover_adapter"]},
            {"item_key": "pnd_coupling_32_1_hp", "name": "Муфта ПНД 32x1' HP Unidelta", "qty": 4 + (houses_count - 1), "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["pnd_coupling_32_1_hp"]},
            {"item_key": chosen_tank_key, "name": f"{tank_obj['name']} (в дом)", "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": tank_obj["price"]},
            {"item_key": "pressure_switch", "name": "Реле давления AQUARIO PS-5-2 (вращ. гайка) Акварио", "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["pressure_switch"]},
            {"item_key": "manometer", "name": "Манометр радиальный 0-10 бар D53мм 1/4", "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["manometer"]},
            {"item_key": "hose_giant_1_80cm", "name": "Подводка для воды угловая 1' 80см г/г ГИГАНТ", "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["hose_giant_1_80cm"]},
            {"item_key": "valve_brass_1", "name": "Кран шаровой Вн/Нр (бабочка) 1'", "qty": houses_count, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["valve_brass_1"]},
            {"item_key": "brass_tee_1_bbb", "name": "Тройник для труб с внутренней резьбой ВВВ 1' латунь Millenium", "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["brass_tee_1_bbb"]},
            {"item_key": "brass_tee_1_2_bbb", "name": "Тройник ВВВ 1/2' (латунь)", "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["brass_tee_1_2_bbb"]},
            {"item_key": "brass_nipple_1", "name": "Ниппель НН 1' (латунь)", "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["brass_nipple_1"]},
            {"item_key": "brass_bushing_1_2_1_4", "name": "Футорка НВ 1/2'x1/4' (латунь)", "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["brass_bushing_1_2_1_4"]},
            {"item_key": "brass_nipple_1_2", "name": "Ниппель НН 1/2' (латунь)", "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["brass_nipple_1_2"]},
            {"item_key": "brass_nipple_1_2_1_4", "name": "Ниппель перех. НН 1/2'x1/4' (латунь)", "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["brass_nipple_1_2_1_4"]},
        ])

        # 4. Дополнительные опции для набора со скважинным адаптером (незамерзающие гидранты/краны)
        if include_adapter_hydrants:
            items.extend([
                {"item_key": "hydrant_gdr_1900", "name": 'Гидрант незамерзающий GDR " 1900 мм Беламос', "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["hydrant_gdr_1900"]},
                {"item_key": "tap_non_freezing_tim", "name": "Кран незамерзающий, 2.2м Гидрант W-HF0122 TIM", "qty": 1, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["tap_non_freezing_tim"]},
            ])

    elif equip_type == "kesson_vfd":
        items.append({
            "item_key": selected_kesson_key, "name": kesson_obj["name"], "qty": 1,
            "unit": "шт", "unit_key": "unit_pcs", "price": kesson_obj["price"],
        })
        _extend_spec(items, kesson_vfd_ppr_interior_lines())

    elif equip_type == "kesson_ga":
        items.append({
            "item_key": selected_kesson_key, "name": kesson_obj["name"], "qty": 1,
            "unit": "шт", "unit_key": "unit_pcs", "price": kesson_obj["price"],
        })
        _extend_spec(items, [("pipe_ppr_32", 4, "м")])
        items.append(well_line(chosen_tank_key, 1, name=tank_obj["name"], price=tank_obj["price"]))
        _extend_spec(items, kesson_ga_ppr_after_tank_lines())

    else:
        pass  # adapter — см. блок выше

    if total_pipe_pnd_32 is None:
        total_pipe_pnd_32 = round(raw_depth + total_dist_m, 3)
    if equip_type == "kesson_vfd":
        extend_kesson_trench_pdf_order(
            items,
            total_dist_m=total_dist_m,
            total_pipe_pnd_32=total_pipe_pnd_32,
            pump_h=pump_h,
            inlet_count=len(route_lengths),
        )
        _extend_spec(items, kesson_vfd_closing_lines())
        items.append(well_line(chosen_tank_key, 1, name=tank_obj["name"], price=tank_obj["price"]))
    elif equip_type == "kesson_ga":
        extend_kesson_trench_pdf_order(
            items,
            total_dist_m=total_dist_m,
            total_pipe_pnd_32=total_pipe_pnd_32,
            pump_h=pump_h,
            inlet_count=len(route_lengths),
        )
    elif equip_type == "adapter":
        items.extend([
            well_line("check_valve_1", 1),
            well_line("cable_clamp_4mm", 4),
            well_line("rope_3mm_304", pump_h),
            well_line("pipe_pnd_32", total_pipe_pnd_32),
        ])
        reduct_32_20_qty = 2 if houses_count >= 2 else 1
        # Муфты HP 4+(n-1) и краны уже в шапке адаптера — здесь только трасса
        trench_adapter = [
            well_line("pnd_coupling_32_32", 1),
            well_line("pnd_reduct_32_20", reduct_32_20_qty),
            well_line("pipe_pnd_20", total_dist_m),
            well_line("cable_pvs_3x2_5", total_dist_m),
        ]
        items.extend(trench_adapter)

    # 2. Если выбрано 2 дома: добавляем Тройник компрессионный ПНД 32х32х32
    if houses_count >= 2:
        items.append({
            "item_key": "pnd_tee_32",
            "name": "Тройник компрессионный ПНД 32х32х32 Unidelta (разветвитель на 2 дома)",
            "qty": 1,
            "unit": "шт",
            "unit_key": "unit_pcs",
            "price": PRICES["pnd_tee_32"]
        })

    # 3. Если включен греющий кабель -> обязательно добавляем Монтажный набор (1400 руб. за каждый ввод/дом)
    if heat_houses and heat_cable_len > 0:
        items.extend([
            {"item_key": "heat_cable", "name": "Кабель греющий саморегулирующийся (защита от замерзания)", "qty": heat_cable_len, "unit": "м", "unit_key": "unit_m", "price": PRICES["heat_cable"]},
            {"item_key": "heat_cable_kit", "name": "Монтажный набор для греющего кабеля", "qty": len(heat_houses), "heat_houses": heat_houses, "unit": "шт", "unit_key": "unit_pcs", "price": PRICES["heat_cable_kit"]},
        ])

    if equip_type != "adapter" and sgon_32_qty > 0:
        items.insert(1 if pump_obj["price"] == 0 else 2, {
            "item_key": "sgon_32_extruder",
            "name": "Сгон 32 мм (экструдерная пайка) [Дилер: По согласованию / Розн. 380 ₽]",
            "qty": sgon_32_qty,
            "unit": "шт",
            "unit_key": "unit_pcs",
            "price": PRICES["sgon_32_extruder"]
        })

    # Подключаем пользовательские позиции из админ-панели (если добавлены в базовый комплект)
    try:
        from admin_config import CUSTOM_BUNDLE_ITEMS
        for cb in CUSTOM_BUNDLE_ITEMS:
            t = cb.get("target", "all_well")
            if t == "all_well" or t == equip_type:
                items.append({
                    "item_key": cb["code"],
                    "name": cb["name"],
                    "qty": cb.get("qty", 1),
                    "unit": cb.get("unit", "шт"),
                    "unit_key": "unit_m" if cb.get("unit") == "м" else "unit_pcs",
                    "price": cb["price"]
                })
    except Exception:
        pass

    return items if bundle_reference else price_heat_set(group_pipes(items))


def selected_heat_houses(data, count):
    from calc_module import OrderValidationError
    selected = data.get("heat_houses")
    if selected is None:
        selected = next((x["heat_houses"] for x in data.get("items") or []
                         if x.get("item_key") == "heat_cable_kit" and "heat_houses" in x), None)
    if selected is None:
        return [1] if data.get("include_heat_cable") else []
    if (not isinstance(selected, list)
            or any(type(n) is not int or not 1 <= n <= count for n in selected)
            or len(set(selected)) != len(selected)):
        raise OrderValidationError("Проверьте выбор домов для греющего кабеля")
    return sorted(selected)


HEAT_SET_PRICE = 5500.0
HEAT_KEYS = frozenset(("heat_cable", "heat_cable_kit"))


def price_heat_set(items):
    """Сохраняем оба складских артикула. Оплата за ввод, длина нужна для сборки."""
    paired = HEAT_KEYS <= {it["item_key"] for it in items if it.get("qty", 0) > 0}
    result = []
    for item in items:
        key = item["item_key"]
        if key in HEAT_KEYS:
            item = dict(item)
            if paired:
                cable = key == "heat_cable"
                item.update(price=0.0 if cable else HEAT_SET_PRICE,
                            name="Греющий кабель (входит в комплект)" if cable else
                                 "Греющий кабель + монтажный комплект")
                if not cable and item.get("heat_houses"):
                    item["name"] += " · " + ", ".join(f"дом №{n}" for n in item["heat_houses"])
            else:
                item.update(price=PRICES[key], name="Греющий кабель" if key == "heat_cable"
                            else "Монтажный набор для греющего кабеля")
        result.append(item)
    return result


def group_pipes(items, *, keep_single=False):
    """Одна строка на артикул трубы. Считаем в миллиметрах до округления."""
    result, groups = [], {}
    for item in items:
        key = item.get("item_key", "")
        if not key.startswith("pipe_") or item.get("is_work") or item.get("unit") not in ("м", "м.п.", "м.п", "m"):
            result.append(item)
            continue
        if key not in groups:
            groups[key] = (dict(item), [])
            result.append(groups[key][0])
        groups[key][1].append(round(float(item["qty"]) * 1000))
    for row, lengths in groups.values():
        if keep_single and len(lengths) == 1:
            continue  # Одна итоговая строка при оформлении может быть исправлена вручную.
        mm = sum(lengths)
        row["pipe_length"] = mm / 1000
        row["qty"] = ((mm + 4999) // 5000) * 5
    return result
