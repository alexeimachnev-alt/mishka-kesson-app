# -*- coding: utf-8 -*-
"""Состав и наименования позиций базовых сборок кессона (скважина)."""
from constants import PRICES

METER_KEYS = frozenset({
    "pipe_ppr_32", "pipe_pnd_32", "pipe_pnd_25", "pipe_pnd_20", "rope_3mm_304", "cable_pvs_3x2_5", "heat_cable",
})

ITEM_NAMES = {
    "pipe_pnd_25": "Труба ПНД 25",
    "pipe_ppr_32": "Труба полипропиленовая 32х5,4мм PN20 (цвет белый)",
    "ppr_elbow_90_32": "Отвод 90° PP-R Millennium 32мм (цвет белый)",
    "ppr_elbow_45_32": "Отвод 45° PP-R Millennium 32мм (цвет белый)",
    "ppr_plug_32": "Заглушка PP-R Millennium 32мм (цвет белый)",
    "valve_ppr_32": "Кран шаровой PP-R VALFEX OPTIMA 32мм (цвет белый)",
    "valve_watering_1_2": 'Кран шаровый VALFEX 1/2" водоразборный, ручка рычаг, с носиком под шланг',
    "ppr_trans_tee_32_1_hp": 'Тройник переходной комб. с наружной резьбой PP-R Millennium 32x1"x32 (цвет белый)',
    "ppr_trans_tee_32_1_bp": 'Тройник переходной комб. с внутренней резьбой PP-R Millennium 32x1"x32 (цвет белый)',
    "ppr_trans_tee_32_1_2_bp": 'Тройник переходной комб. с внутренней резьбой PP-R Millennium 32x1/2"x32 (цвет белый)',
    "ppr_tee_32": "Тройник PP-R Millennium 32мм (цвет белый)",
    "ppr_coupling_32": "Муфта PP-R Millennium 32мм (цвет белый)",
    "ppr_comb_elbow_32_1_2_bp": 'Отвод комб. с внутренней резьбой 90° PP-R Millennium 32-1/2" (цвет белый)',
    "ppr_comb_elbow_32_1_2_hp": 'Отвод комб. с наружной резьбой 90° PP-R Millennium 32-1/2" (цвет белый)',
    "hose_giant_1_80cm": 'Подводка для воды угловая 1" 80см г/г ГИГАНТ',
    "hose_straight_1_2_60cm": 'Подводка для воды прямая 1/2" 60см г/г',
    "pressure_switch": "Реле давления AQUARIO PS-5-2 (вращ.гайка) Акварио",
    "manometer": 'Манометр радиальный 0-10 бар Ø53мм (верт., корпус пластик, присоед. латунь 1/4")',
    "brass_tee_1_2_bbb": 'Тройник ВВВ 1/2" (латунь)',
    "brass_nipple_1_2_3_8": 'Ниппель переходной НН 1/2"x3/8" (латунь)',
    "brass_nipple_1_2_1_4": 'Ниппель перех. НН 1/2"x1/4" (латунь)',
    "brass_bushing_1_2_1_4": 'Футорка НВ 1/2"x1/4" (латунь)',
    "brass_nipple_1_2": 'Ниппель НН 1/2" (латунь)',
    "pipe_pnd_20": 'Труба ПНД 20х2,0 SDR 11 (PN 16) бух. 500 м (синяя)',
    "pnd_coupling_32_32": "Муфта ПНД 32x32 Unidelta",
    "pnd_reduct_32_20": "Муфта ПНД редукц. 32х20 Unidelta",
    "pnd_coupling_32_1_nr": 'Муфта ПНД 32x1" НР Unidelta',
    "valve_brass_1": 'Кран шаровой Вн/Нр (бабочка) 1"',
    "check_valve_1": 'Обратный клапан с металлическим седлом 1" г/ш Millennium',
    "well_head_osp": "Оголовок для скважины Джилекс ОСП 110-133/32",
    "pnd_elbow_32_32": "Угол ПНД 32x32 Unidelta",
    "cable_clamp_4mm": "Зажим для троса, AISI 316 (А4), 4мм",
    "rope_3mm_304": "Трос нержавеющая сталь 7х7 AISI 304, 3мм",
    "pipe_pnd_32": "Труба ПНД 32х3,0 SDR 11 (PN 16) бух. 250м (синяя)",
    "plug_16a": "Вилка электрическая прямая с заземлением белая 16А 250В",
    "vfd_fil10": "Частотный преобразователь FIL-10 2.2KW 220V",
    "tank_8bw": "Гидроаккумулятор для водоснабжения 8л BELAMOS 8BW синий, подвесной БЕЛАМОС",
    "tank_100vt": "Гидроаккумулятор 100VT BELAMOS",
}


def well_line(item_key, qty, unit=None, name=None, price=None):
    if unit is None:
        unit = "м" if item_key in METER_KEYS else "шт"
    unit_key = "unit_m" if unit == "м" else "unit_pcs"
    pr = price if price is not None else PRICES[item_key]
    return {
        "item_key": item_key,
        "name": name or ITEM_NAMES.get(item_key, item_key),
        "qty": qty,
        "unit": unit,
        "unit_key": unit_key,
        "price": pr,
    }


def kesson_ppr_core_lines():
    """Общий полипропилен для сборки кессона с ЧП (бак после блока PPR)."""
    return [
        ("pipe_ppr_32", 4, "м"),
        ("ppr_elbow_90_32", 4, "шт"),
        ("ppr_elbow_45_32", 4, "шт"),
        ("ppr_plug_32", 3, "шт"),
        ("valve_ppr_32", 4, "шт"),
        ("valve_watering_1_2", 1, "шт"),
        ("ppr_tee_32", 3, "шт"),
        ("ppr_coupling_32", 1, "шт"),
        ("ppr_comb_elbow_32_1_2_bp", 1, "шт"),
        ("ppr_comb_elbow_32_1_2_hp", 1, "шт"),
    ]


def kesson_ga_ppr_after_tank_lines():
    """ППР и автоматика внутри кессона — порядок как в УТ-435 «Кессон с гидробаком»."""
    return [
        ("ppr_elbow_90_32", 4, "шт"),
        ("ppr_elbow_45_32", 4, "шт"),
        ("ppr_plug_32", 3, "шт"),
        ("valve_ppr_32", 4, "шт"),
        ("valve_watering_1_2", 1, "шт"),
        ("ppr_trans_tee_32_1_hp", 1, "шт"),
        ("ppr_tee_32", 3, "шт"),
        ("ppr_coupling_32", 1, "шт"),
        ("ppr_comb_elbow_32_1_2_bp", 1, "шт"),
        ("ppr_comb_elbow_32_1_2_hp", 1, "шт"),
        ("hose_giant_1_80cm", 1, "шт"),
        ("hose_straight_1_2_60cm", 1, "шт"),
        ("pressure_switch", 1, "шт"),
        ("manometer", 1, "шт"),
        ("brass_tee_1_2_bbb", 1, "шт"),
        ("brass_nipple_1_2_3_8", 1, "шт"),
        ("brass_nipple_1_2_1_4", 1, "шт"),
        ("brass_bushing_1_2_1_4", 1, "шт"),
        ("brass_nipple_1_2", 1, "шт"),
    ]


def kesson_ga_specific_lines():
    """Совместимость: весь блок после трубы ППР (без трубы и без бака)."""
    return list(kesson_ga_ppr_after_tank_lines())


def extend_kesson_trench_pdf_order(items, *, total_dist_m, total_pipe_pnd_32, pump_h, inlet_count):
    """Хвост сборки (трасса/скважина) — порядок строк 23–35 в УТ-435 «Кессон с гидробаком» (14–26 в ЧП)."""
    reduct_32_20_qty = 2 if inlet_count >= 2 else 1
    items.append(well_line("pipe_pnd_20", total_dist_m))
    items.append(well_line("pnd_coupling_32_32", 1))
    items.append(well_line("pnd_reduct_32_20", reduct_32_20_qty))
    items.append(well_line("pnd_coupling_32_1_nr", inlet_count))
    items.append(well_line("valve_brass_1", inlet_count))
    items.append(well_line("check_valve_1", 1))
    items.append(well_line("pnd_coupling_32_1_nr", inlet_count))
    items.append(well_line("well_head_osp", 1))
    items.append(well_line("pnd_elbow_32_32", 1))
    items.append(well_line("cable_clamp_4mm", 4))
    items.append(well_line("rope_3mm_304", pump_h))
    items.append(well_line("pipe_pnd_32", total_pipe_pnd_32))
    items.append(well_line("plug_16a", 1))


def kesson_vfd_ppr_interior_lines():
    """ППР в кессоне (строки 2–13 УТ-435 «Кессон с ЧП»)."""
    lines = list(kesson_ppr_core_lines())
    lines.extend([
        ("hose_straight_1_2_60cm", 1, "шт"),
        ("brass_bushing_1_2_1_4", 1, "шт"),
    ])
    return lines


def kesson_vfd_closing_lines():
    """После трассы: тройники, ЧП (строки 27–29 PDF; бак — отдельной строкой)."""
    return [
        ("ppr_trans_tee_32_1_2_bp", 1, "шт"),
        ("ppr_trans_tee_32_1_bp", 1, "шт"),
        ("vfd_fil10", 1, "шт"),
    ]


def kesson_vfd_specific_lines():
    """Совместимость: блок до трассы + закрывающие позиции (без бака)."""
    return list(kesson_vfd_ppr_interior_lines()) + list(kesson_vfd_closing_lines())