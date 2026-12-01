# -*- coding: utf-8 -*-
"""
Управление прайс-листом, складскими остатками и выгрузка аналитики в Excel (.xlsx).
"""
import datetime
import io
import re
import time
import uuid
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.chart import BarChart, Reference

from admin_config import (
    get_full_config,
    apply_config_dict,
    save_config_locally,
    sync_config_to_cloud,
    USERS_DISCOUNTS,
)
from audit_store import create_catalog_snapshot, log_audit_event
from stock_service import get_public_stock_map, set_stock_levels, bootstrap_stock_from_catalog, list_stock_items
from margin_guard import get_cost_prices_map, set_cost_prices_bulk, evaluate_catalog_margins

PENDING_EXCEL_IMPORTS = {}
PENDING_TTL_SECONDS = 1800

HEADER_FILL = PatternFill("solid", fgColor="1E293B")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
ZEBRA_FILL = PatternFill("solid", fgColor="F8FAFC")
TITLE_FONT = Font(name="Calibri", size=14, bold=True, color="0F172A")
BODY_FONT = Font(name="Calibri", size=10, color="0F172A")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="0F172A")
THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)

PRICES_COMMENTS = {
    "delivery_base_rub": "Подача машины доставки / выезда бригады (руб., по умолчанию 3000)",
    "delivery_per_km_rub": "Тариф доставки за 1 км по дорогам от склада (руб., по умолчанию 55)",
    "min_margin_pct": "Минимальный порог маржинальности для автоконтроля (%, по умолчанию 12)",
    "adapter_tim_1": "Адаптер скважинный со сливным клапаном 1 TIM",
    "cover_adapter": "Крышка скважины под адаптер",
    "well_head_osp": "Оголовок для скважины ОСП 110-133/32",
    "vfd_fil10": "Частотный преобразователь FIL-10 2.2KW 220V",
    "pressure_switch": "Реле давления AQUARIO PS-5-2",
    "manometer": "Манометр радиальный 0-10 бар",
    "pipe_ppr_32": "Труба полипропиленовая 32мм (за 1 м)",
    "pipe_pnd_32": "Труба ПНД 32х3,0 SDR 11 (за 1 м)",
    "pipe_pnd_20": "Труба ПНД 20x2,0 SDR 11 (за 1 м)",
    "pipe_pnd_25": "Труба ПНД 25 (за 1 м)",
    "cable_pvs_3x2_5": "Кабель ПВС 3х2,5 (за 1 м)",
    "rope_3mm_304": "Трос нержавеющий 3мм AISI 304 (за 1 м)",
    "heat_cable": "Кабель греющий саморегулирующийся (за 1 м)",
    "heat_cable_kit": "Монтажный набор для греющего кабеля (за 1 ввод)",
    "sgon_32_extruder": "Сгон 32 мм (экструдерная пайка)",
}


def _slugify_code(prefix: str, text: str, existing: set) -> str:
    translit = {
        "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
        "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
        "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
        "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch",
        "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    }
    raw = "".join(translit.get(ch, ch) for ch in str(text or "").lower())
    clean = re.sub(r"[^a-z0-9]+", "_", raw).strip("_")[:28] or "item"
    base = f"{prefix}_{clean}" if not clean.startswith(prefix) else clean
    candidate = base
    idx = 2
    while candidate in existing:
        candidate = f"{base}_{idx}"
        idx += 1
    existing.add(candidate)
    return candidate


def _style_sheet_table(ws, headers: list, rows: list, col_widths: list, currency_cols: list = None):
    currency_cols = set(currency_cols or [])
    ws.append(headers)
    for c_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=c_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[1].height = 26
    ws.freeze_panes = "A2"

    for r_idx, row_vals in enumerate(rows, start=2):
        ws.append(row_vals)
        fill = ZEBRA_FILL if r_idx % 2 == 0 else PatternFill(fill_type=None)
        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            if fill.fill_type:
                cell.fill = fill
            if c_idx in currency_cols:
                cell.number_format = "#,##0.00"
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

    for idx, w in enumerate(col_widths, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = w

    if rows:
        ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(rows) + 1}"


def _add_dropdown(ws, formula_list: str, col_letter: str, max_row: int = 500):
    dv = DataValidation(type="list", formula1=f'"{formula_list}"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"{col_letter}2:{col_letter}{max_row}")


def export_catalog_xlsx_bytes() -> bytes:
    cfg = get_full_config(include_all_discounts=False)
    bootstrap_stock_from_catalog(cfg)
    stock_map = get_public_stock_map()
    cost_map = get_cost_prices_map()
    wb = openpyxl.Workbook()

    ws_k = wb.active
    ws_k.title = "Кессоны"
    k_rows = []
    for code, item in cfg.get("kesson_models", {}).items():
        if code == "kesson_long":
            continue
        dp = float(item.get("dealer_price", item.get("price", 0)))
        rp = float(item.get("retail_price", round(dp / 0.6, 2) if dp else 0))
        st = stock_map.get(code, {})
        k_rows.append([
            code,
            item.get("name", ""),
            dp,
            rp,
            "НЕТ",
            float(st.get("stock_qty", 0)),
            float(st.get("min_stock", 0)),
            float(cost_map.get(code, 0)),
        ])
    _style_sheet_table(
        ws_k,
        [
            "code (артикул)",
            "name (название)",
            "dealer_price (Дилер ₽)",
            "retail_price (Розница ₽)",
            "delete_flag (Удалить: ДА/НЕТ)",
            "stock_qty (Остаток на складе)",
            "min_stock (Несниж. минимум)",
            "cost_price (Себестоимость ₽)",
        ],
        k_rows,
        [26, 46, 20, 20, 20, 20, 20, 22],
        currency_cols=[3, 4, 8],
    )
    _add_dropdown(ws_k, "НЕТ,ДА", "E")

    ws_p = wb.create_sheet("Насосы")
    p_rows = []
    for code, item in cfg.get("pump_catalog", {}).items():
        if code in ("pump_none", "pump_belamos_tf3_80"):
            continue
        st = stock_map.get(code, {})
        p_rows.append([
            code,
            item.get("name", ""),
            float(item.get("price", 0)),
            "НЕТ",
            float(st.get("stock_qty", 0)),
            float(st.get("min_stock", 0)),
            float(cost_map.get(code, 0)),
        ])
    _style_sheet_table(
        ws_p,
        [
            "code (артикул)",
            "name (наименование и характеристики)",
            "price (Цена ₽)",
            "delete_flag (Удалить: ДА/НЕТ)",
            "stock_qty (Остаток на складе)",
            "min_stock (Несниж. минимум)",
            "cost_price (Себестоимость ₽)",
        ],
        p_rows,
        [28, 64, 18, 20, 20, 20, 22],
        currency_cols=[3, 7],
    )
    _add_dropdown(ws_p, "НЕТ,ДА", "D")

    ws_t = wb.create_sheet("Гидробаки")
    t_rows = []
    for code, item in cfg.get("tank_catalog", {}).items():
        st = stock_map.get(code, {})
        t_rows.append([
            code,
            item.get("name", ""),
            float(item.get("price", 0)),
            "НЕТ",
            float(st.get("stock_qty", 0)),
            float(st.get("min_stock", 0)),
            float(cost_map.get(code, 0)),
        ])
    _style_sheet_table(
        ws_t,
        [
            "code (артикул)",
            "name (наименование)",
            "price (Цена ₽)",
            "delete_flag (Удалить: ДА/НЕТ)",
            "stock_qty (Остаток на складе)",
            "min_stock (Несниж. минимум)",
            "cost_price (Себестоимость ₽)",
        ],
        t_rows,
        [24, 48, 18, 20, 20, 20, 22],
        currency_cols=[3, 7],
    )
    _add_dropdown(ws_t, "НЕТ,ДА", "D")

    ws_e = wb.create_sheet("Комплектующие_и_Кабель")
    e_rows = []
    for item in cfg.get("extra_catalog", []):
        code = item.get("code", "")
        p = float(item.get("price", 0))
        rp = float(item.get("retail_price", p))
        st = stock_map.get(code, {})
        e_rows.append([
            code,
            item.get("name", ""),
            p,
            rp,
            item.get("unit", "шт."),
            "НЕТ",
            float(st.get("stock_qty", 0)),
            float(st.get("min_stock", 0)),
            float(cost_map.get(code, 0)),
        ])
    _style_sheet_table(
        ws_e,
        [
            "code (артикул)",
            "name (наименование)",
            "price (Дилер/База ₽)",
            "retail_price (Розница ₽)",
            "unit (ед.)",
            "delete_flag (Удалить: ДА/НЕТ)",
            "stock_qty (Остаток на складе)",
            "min_stock (Несниж. минимум)",
            "cost_price (Себестоимость ₽)",
        ],
        e_rows,
        [26, 52, 20, 20, 12, 20, 20, 20, 22],
        currency_cols=[3, 4, 9],
    )
    _add_dropdown(ws_e, "шт.,м,компл.,рул.", "E")
    _add_dropdown(ws_e, "НЕТ,ДА", "F")

    ws_w = wb.create_sheet("Монтажные_работы")
    w_rows = []
    for item in cfg.get("services_catalog", []):
        w_rows.append([
            item.get("code", ""),
            item.get("cat", "kesson"),
            item.get("name", ""),
            float(item.get("price", 0)),
            item.get("unit", "усл."),
            "НЕТ",
        ])
    _style_sheet_table(
        ws_w,
        ["code (артикул)", "cat (раздел)", "name (наименование работы)", "price (Цена ₽)", "unit (ед.)", "delete_flag (Удалить: ДА/НЕТ)"],
        w_rows,
        [26, 16, 56, 18, 12, 22],
        currency_cols=[4],
    )
    _add_dropdown(ws_w, "kesson,trench,adapter,extra", "B")
    _add_dropdown(ws_w, "усл.,м,шт.,компл.", "E")
    _add_dropdown(ws_w, "НЕТ,ДА", "F")

    ws_b = wb.create_sheet("Доп_в_комплекты")
    b_rows = []
    for item in cfg.get("custom_bundle_items", []):
        b_rows.append([
            item.get("code", ""),
            item.get("target", "all_well"),
            item.get("name", ""),
            float(item.get("price", 0)),
            float(item.get("qty", 1)),
            item.get("unit", "шт"),
            "НЕТ",
        ])
    _style_sheet_table(
        ws_b,
        ["code (артикул)", "target (схема)", "name (наименование)", "price (Цена ₽)", "qty (кол-во)", "unit (ед.)", "delete_flag (Удалить: ДА/НЕТ)"],
        b_rows,
        [22, 18, 48, 16, 14, 12, 22],
        currency_cols=[4],
    )
    _add_dropdown(ws_b, "all_well,kesson_vfd,kesson_ga,adapter", "B")
    _add_dropdown(ws_b, "шт,м,компл.", "F")
    _add_dropdown(ws_b, "НЕТ,ДА", "G")

    ws_pr = wb.create_sheet("Справочник_PRICES")
    pr_rows = []
    prices_map = dict(cfg.get("prices", {}))
    prices_map.setdefault("delivery_base_rub", 3000.0)
    prices_map.setdefault("delivery_per_km_rub", 55.0)
    prices_map.setdefault("min_margin_pct", 12.0)
    skip_prefixes = ("kesson_", "pump_", "tank_")
    for code, val in sorted(prices_map.items()):
        if code.startswith(skip_prefixes):
            continue
        pr_rows.append([code, float(val), PRICES_COMMENTS.get(code, "")])
    _style_sheet_table(
        ws_pr,
        ["code (системный ключ)", "price (Цена/тариф ₽)", "comment (назначение в расчётах)"],
        pr_rows,
        [28, 20, 56],
        currency_cols=[2],
    )

    ws_info = wb.create_sheet("Инструкция")
    ws_info.append(["Памятка по обновлению прайс-листа и остатков склада ПК «МИШКА»"])
    ws_info["A1"].font = TITLE_FONT
    notes = [
        "1. Не переименовывайте названия листов (Кессоны, Насосы, Гидробаки, Комплектующие_и_Кабель, Монтажные_работы, Доп_в_комплекты, Справочник_PRICES).",
        "2. Чтобы изменить цену, название или остаток на складе (stock_qty / min_stock) — отредактируйте нужную ячейку.",
        "3. Чтобы добавить новый товар или работу — добавьте строку снизу. Столбец code можно оставить пустым — артикул сгенерируется автоматически.",
        "4. Чтобы убрать позицию из каталога — выберите 'ДА' в столбце delete_flag.",
        "5. Колонка min_stock задаёт порог неснижаемого остатка: при снижении свободного остатка до этого числа бот отправит уведомление владельцу и на склад.",
        "6. Отправьте заполненный файл боту в Telegram или загрузите в админ-панель Mini App — система покажет сводку изменений перед применением.",
    ]
    for idx, line in enumerate(notes, start=3):
        ws_info.cell(row=idx, column=1, value=line).font = BODY_FONT
    ws_info.column_dimensions["A"].width = 115

    # Лист 6: Контроль маржинальности
    ws_mg = wb.create_sheet("Контроль_маржи")
    mg_rep = evaluate_catalog_margins(get_full_config(include_all_discounts=False), users_discounts=USERS_DISCOUNTS)
    mg_rows = []
    for r in mg_rep.get("items", []):
        mg_rows.append([
            r["sku"],
            r["category"],
            r["name"],
            r["cost_price"],
            r["sell_price"],
            r["margin_rub"],
            r["margin_pct"],
            "НИЗКАЯ МАРЖА" if r["is_low"] else "НОРМА",
        ])
    _style_sheet_table(
        ws_mg,
        ["Артикул", "Категория", "Наименование", "Себестоимость ₽", "Цена продажи ₽", "Маржа ₽", "Маржа %", "Статус"],
        mg_rows,
        [24, 16, 48, 18, 18, 16, 12, 16],
        currency_cols=[4, 5, 6],
    )

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _parse_float(val, default=0.0) -> float:
    if val is None or str(val).strip() == "":
        return default
    if isinstance(val, (int, float)):
        return float(val)
    cleaned = str(val).replace(" ", "").replace("\u00a0", "").replace("₽", "").replace(",", ".").strip()
    return float(cleaned)


def _is_deleted_flag(val) -> bool:
    s = str(val or "").strip().lower()
    return s in ("да", "yes", "true", "1", "del", "delete", "удалить")


def _cleanup_expired_previews():
    now = time.time()
    for k in list(PENDING_EXCEL_IMPORTS.keys()):
        if now - PENDING_EXCEL_IMPORTS[k].get("created_ts", 0) > PENDING_TTL_SECONDS:
            PENDING_EXCEL_IMPORTS.pop(k, None)


def preview_excel_import(file_bytes: bytes, filename: str = "price.xlsx") -> dict:
    _cleanup_expired_previews()
    try:
        wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
    except Exception as e:
        return {"status": "error", "message": f"Не удалось открыть Excel-файл: {e}"}

    cur_cfg = get_full_config(include_all_discounts=False)
    new_cfg = {
        "prices": dict(cur_cfg.get("prices", {})),
        "kesson_models": {},
        "tank_catalog": {},
        "pump_catalog": {"pump_none": cur_cfg.get("pump_catalog", {}).get("pump_none", {"name": "Без насоса (свой или приобретается отдельно)", "price": 0.0})},
        "extra_catalog": [],
        "services_catalog": [],
        "custom_bundle_items": [],
    }
    stock_updates = []
    cost_updates = {}

    errors = []
    warnings = []
    changes_preview = []
    stats = {"updated_prices": 0, "updated_names": 0, "updated_stock": 0, "added": 0, "deleted": 0}

    def _check_price_anomaly(sheet_name: str, code: str, name: str, old_p: float, new_p: float):
        if old_p > 0 and new_p == 0:
            warnings.append(f"[{sheet_name}] {name} ({code}): цена обнулена (было {old_p:,.0f} ₽)")
        elif old_p > 0 and abs(new_p - old_p) / old_p >= 0.30:
            pct = ((new_p - old_p) / old_p) * 100.0
            warnings.append(f"[{sheet_name}] {name}: скачок цены {pct:+.1f}% ({old_p:,.0f} ₽ → {new_p:,.0f} ₽)")

    if "Кессоны" in wb.sheetnames:
        ws = wb["Кессоны"]
        old_map = cur_cfg.get("kesson_models", {})
        seen = set()
        for r_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row or all(x is None or str(x).strip() == "" for x in row):
                continue
            code = str(row[0] or "").strip()
            name = str(row[1] or "").strip()
            if _is_deleted_flag(row[4] if len(row) > 4 else ""):
                if code in old_map:
                    stats["deleted"] += 1
                    changes_preview.append({"sheet": "Кессоны", "code": code, "name": name or old_map[code]["name"], "action": "Удалено", "old_price": old_map[code]["price"], "new_price": 0})
                continue
            if not name:
                errors.append(f"Лист «Кессоны», строка {r_idx}: не заполнено название.")
                continue
            if not code:
                code = _slugify_code("kesson", name, seen | set(old_map.keys()))
            if code in seen:
                errors.append(f"Лист «Кессоны», строка {r_idx}: дублирующийся артикул {code}.")
                continue
            seen.add(code)
            try:
                dp = _parse_float(row[2], 0.0)
                rp = _parse_float(row[3], round(dp / 0.6, 2) if dp else 0.0)
                if dp < 0 or rp < 0:
                    raise ValueError("Отрицательная цена")
            except Exception:
                errors.append(f"Лист «Кессоны», строка {r_idx}: некорректная цена.")
                continue
            if dp > rp and rp > 0:
                warnings.append(f"[Кессоны] {name}: дилерская цена ({dp:,.0f} ₽) выше розничной ({rp:,.0f} ₽)")

            new_cfg["kesson_models"][code] = {"name": name, "price": dp, "dealer_price": dp, "retail_price": rp}
            new_cfg["prices"][code] = dp
            if len(row) > 5 and row[5] is not None and str(row[5]).strip() != "":
                sq = max(0.0, _parse_float(row[5], 0.0))
                ms = max(0.0, _parse_float(row[6], 0.0)) if (len(row) > 6 and row[6] is not None) else None
                stock_updates.append({"sku": code, "name": name, "category": "caisson", "stock_qty": sq, "min_stock": ms})
                stats["updated_stock"] += 1
            if len(row) > 7 and row[7] is not None and str(row[7]).strip() != "":
                cost_updates[code] = max(0.0, _parse_float(row[7], 0.0))

            if code not in old_map:
                stats["added"] += 1
                changes_preview.append({"sheet": "Кессоны", "code": code, "name": name, "action": "Добавлено", "old_price": 0, "new_price": dp})
            else:
                old_dp = float(old_map[code].get("dealer_price", old_map[code].get("price", 0)))
                if abs(dp - old_dp) >= 0.01:
                    stats["updated_prices"] += 1
                    _check_price_anomaly("Кессоны", code, name, old_dp, dp)
                    changes_preview.append({"sheet": "Кессоны", "code": code, "name": name, "action": "Цена", "old_price": old_dp, "new_price": dp})
                elif name != old_map[code].get("name"):
                    stats["updated_names"] += 1
        if "kesson_m1_long" in new_cfg["kesson_models"]:
            new_cfg["kesson_models"]["kesson_long"] = dict(new_cfg["kesson_models"]["kesson_m1_long"])
    else:
        new_cfg["kesson_models"] = dict(cur_cfg.get("kesson_models", {}))

    if "Насосы" in wb.sheetnames:
        ws = wb["Насосы"]
        old_map = cur_cfg.get("pump_catalog", {})
        seen = {"pump_none"}
        for r_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row or all(x is None or str(x).strip() == "" for x in row):
                continue
            code = str(row[0] or "").strip()
            name = str(row[1] or "").strip()
            if _is_deleted_flag(row[3] if len(row) > 3 else ""):
                if code in old_map:
                    stats["deleted"] += 1
                    changes_preview.append({"sheet": "Насосы", "code": code, "name": name or old_map[code]["name"], "action": "Удалено", "old_price": old_map[code]["price"], "new_price": 0})
                continue
            if not name:
                errors.append(f"Лист «Насосы», строка {r_idx}: не заполнено наименование.")
                continue
            if not code:
                code = _slugify_code("pump", name, seen | set(old_map.keys()))
            if code in seen:
                errors.append(f"Лист «Насосы», строка {r_idx}: дублирующийся артикул {code}.")
                continue
            seen.add(code)
            try:
                p = _parse_float(row[2], 0.0)
                if p < 0:
                    raise ValueError()
            except Exception:
                errors.append(f"Лист «Насосы», строка {r_idx}: некорректная цена.")
                continue
            new_cfg["pump_catalog"][code] = {"name": name, "price": p}
            new_cfg["prices"][code] = p
            if len(row) > 4 and row[4] is not None and str(row[4]).strip() != "":
                sq = max(0.0, _parse_float(row[4], 0.0))
                ms = max(0.0, _parse_float(row[5], 0.0)) if (len(row) > 5 and row[5] is not None) else None
                stock_updates.append({"sku": code, "name": name, "category": "pump", "stock_qty": sq, "min_stock": ms})
                stats["updated_stock"] += 1
            if len(row) > 6 and row[6] is not None and str(row[6]).strip() != "":
                cost_updates[code] = max(0.0, _parse_float(row[6], 0.0))

            if code not in old_map:
                stats["added"] += 1
                changes_preview.append({"sheet": "Насосы", "code": code, "name": name, "action": "Добавлено", "old_price": 0, "new_price": p})
            else:
                old_p = float(old_map[code].get("price", 0))
                if abs(p - old_p) >= 0.01:
                    stats["updated_prices"] += 1
                    _check_price_anomaly("Насосы", code, name, old_p, p)
                    changes_preview.append({"sheet": "Насосы", "code": code, "name": name, "action": "Цена", "old_price": old_p, "new_price": p})
                elif name != old_map[code].get("name"):
                    stats["updated_names"] += 1
    else:
        new_cfg["pump_catalog"] = dict(cur_cfg.get("pump_catalog", {}))

    if "Гидробаки" in wb.sheetnames:
        ws = wb["Гидробаки"]
        old_map = cur_cfg.get("tank_catalog", {})
        seen = set()
        for r_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row or all(x is None or str(x).strip() == "" for x in row):
                continue
            code = str(row[0] or "").strip()
            name = str(row[1] or "").strip()
            if _is_deleted_flag(row[3] if len(row) > 3 else ""):
                if code in old_map:
                    stats["deleted"] += 1
                    changes_preview.append({"sheet": "Гидробаки", "code": code, "name": name or old_map[code]["name"], "action": "Удалено", "old_price": old_map[code]["price"], "new_price": 0})
                continue
            if not name:
                errors.append(f"Лист «Гидробаки», строка {r_idx}: не заполнено наименование.")
                continue
            if not code:
                code = _slugify_code("tank", name, seen | set(old_map.keys()))
            if code in seen:
                errors.append(f"Лист «Гидробаки», строка {r_idx}: дублирующийся артикул {code}.")
                continue
            seen.add(code)
            try:
                p = _parse_float(row[2], 0.0)
                if p < 0:
                    raise ValueError()
            except Exception:
                errors.append(f"Лист «Гидробаки», строка {r_idx}: некорректная цена.")
                continue
            new_cfg["tank_catalog"][code] = {"name": name, "price": p}
            new_cfg["prices"][code] = p
            if len(row) > 4 and row[4] is not None and str(row[4]).strip() != "":
                sq = max(0.0, _parse_float(row[4], 0.0))
                ms = max(0.0, _parse_float(row[5], 0.0)) if (len(row) > 5 and row[5] is not None) else None
                stock_updates.append({"sku": code, "name": name, "category": "tank", "stock_qty": sq, "min_stock": ms})
                stats["updated_stock"] += 1
            if len(row) > 6 and row[6] is not None and str(row[6]).strip() != "":
                cost_updates[code] = max(0.0, _parse_float(row[6], 0.0))

            if code not in old_map:
                stats["added"] += 1
                changes_preview.append({"sheet": "Гидробаки", "code": code, "name": name, "action": "Добавлено", "old_price": 0, "new_price": p})
            else:
                old_p = float(old_map[code].get("price", 0))
                if abs(p - old_p) >= 0.01:
                    stats["updated_prices"] += 1
                    _check_price_anomaly("Гидробаки", code, name, old_p, p)
                    changes_preview.append({"sheet": "Гидробаки", "code": code, "name": name, "action": "Цена", "old_price": old_p, "new_price": p})
                elif name != old_map[code].get("name"):
                    stats["updated_names"] += 1
    else:
        new_cfg["tank_catalog"] = dict(cur_cfg.get("tank_catalog", {}))

    if "Комплектующие_и_Кабель" in wb.sheetnames:
        ws = wb["Комплектующие_и_Кабель"]
        old_map = {x["code"]: x for x in cur_cfg.get("extra_catalog", [])}
        seen = set()
        for r_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row or all(x is None or str(x).strip() == "" for x in row):
                continue
            code = str(row[0] or "").strip()
            name = str(row[1] or "").strip()
            if _is_deleted_flag(row[5] if len(row) > 5 else ""):
                if code in old_map:
                    stats["deleted"] += 1
                    changes_preview.append({"sheet": "Комплектующие", "code": code, "name": name or old_map[code]["name"], "action": "Удалено", "old_price": old_map[code]["price"], "new_price": 0})
                continue
            if not name:
                errors.append(f"Лист «Комплектующие_и_Кабель», строка {r_idx}: не заполнено наименование.")
                continue
            if not code:
                code = _slugify_code("ext", name, seen | set(old_map.keys()))
            if code in seen:
                errors.append(f"Лист «Комплектующие_и_Кабель», строка {r_idx}: дублирующийся артикул {code}.")
                continue
            seen.add(code)
            try:
                p = _parse_float(row[2], 0.0)
                rp = _parse_float(row[3], p)
                if p < 0 or rp < 0:
                    raise ValueError()
            except Exception:
                errors.append(f"Лист «Комплектующие_и_Кабель», строка {r_idx}: некорректная цена.")
                continue
            unit = str(row[4] or "шт.").strip() or "шт."
            new_cfg["extra_catalog"].append({
                "code": code,
                "name": name,
                "price": p,
                "retail_price": rp,
                "unit": unit,
                "unit_key": "unit_m" if unit in ("м", "м.п.") else "unit_pcs",
            })
            new_cfg["prices"][code] = p
            if len(row) > 6 and row[6] is not None and str(row[6]).strip() != "":
                sq = max(0.0, _parse_float(row[6], 0.0))
                ms = max(0.0, _parse_float(row[7], 0.0)) if (len(row) > 7 and row[7] is not None) else None
                stock_updates.append({"sku": code, "name": name, "category": "accessories", "stock_qty": sq, "min_stock": ms})
                stats["updated_stock"] += 1
            if len(row) > 8 and row[8] is not None and str(row[8]).strip() != "":
                cost_updates[code] = max(0.0, _parse_float(row[8], 0.0))

            if code not in old_map:
                stats["added"] += 1
                changes_preview.append({"sheet": "Комплектующие", "code": code, "name": name, "action": "Добавлено", "old_price": 0, "new_price": p})
            else:
                old_p = float(old_map[code].get("price", 0))
                if abs(p - old_p) >= 0.01:
                    stats["updated_prices"] += 1
                    _check_price_anomaly("Комплектующие", code, name, old_p, p)
                    changes_preview.append({"sheet": "Комплектующие", "code": code, "name": name, "action": "Цена", "old_price": old_p, "new_price": p})
                elif name != old_map[code].get("name"):
                    stats["updated_names"] += 1
    else:
        new_cfg["extra_catalog"] = list(cur_cfg.get("extra_catalog", []))

    if "Монтажные_работы" in wb.sheetnames:
        ws = wb["Монтажные_работы"]
        old_map = {x["code"]: x for x in cur_cfg.get("services_catalog", [])}
        seen = set()
        for r_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row or all(x is None or str(x).strip() == "" for x in row):
                continue
            code = str(row[0] or "").strip()
            cat = str(row[1] or "kesson").strip() or "kesson"
            name = str(row[2] or "").strip()
            if _is_deleted_flag(row[5] if len(row) > 5 else ""):
                if code in old_map:
                    stats["deleted"] += 1
                    changes_preview.append({"sheet": "Работы", "code": code, "name": name or old_map[code]["name"], "action": "Удалено", "old_price": old_map[code]["price"], "new_price": 0})
                continue
            if not name:
                errors.append(f"Лист «Монтажные_работы», строка {r_idx}: не заполнено наименование.")
                continue
            if not code:
                code = _slugify_code("work", name, seen | set(old_map.keys()))
            if code in seen:
                errors.append(f"Лист «Монтажные_работы», строка {r_idx}: дублирующийся артикул {code}.")
                continue
            seen.add(code)
            try:
                p = _parse_float(row[3], 0.0)
                if p < 0:
                    raise ValueError()
            except Exception:
                errors.append(f"Лист «Монтажные_работы», строка {r_idx}: некорректная цена.")
                continue
            unit = str(row[4] or "усл.").strip() or "усл."
            new_cfg["services_catalog"].append({
                "code": code,
                "cat": cat,
                "name": name,
                "price": p,
                "unit": unit,
            })
            if code not in old_map:
                stats["added"] += 1
                changes_preview.append({"sheet": "Работы", "code": code, "name": name, "action": "Добавлено", "old_price": 0, "new_price": p})
            else:
                old_p = float(old_map[code].get("price", 0))
                if abs(p - old_p) >= 0.01:
                    stats["updated_prices"] += 1
                    _check_price_anomaly("Работы", code, name, old_p, p)
                    changes_preview.append({"sheet": "Работы", "code": code, "name": name, "action": "Цена", "old_price": old_p, "new_price": p})
    else:
        new_cfg["services_catalog"] = list(cur_cfg.get("services_catalog", []))

    if "Доп_в_комплекты" in wb.sheetnames:
        ws = wb["Доп_в_комплекты"]
        old_map = {x["code"]: x for x in cur_cfg.get("custom_bundle_items", [])}
        seen = set()
        for r_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row or all(x is None or str(x).strip() == "" for x in row):
                continue
            code = str(row[0] or "").strip()
            target = str(row[1] or "all_well").strip() or "all_well"
            name = str(row[2] or "").strip()
            if _is_deleted_flag(row[6] if len(row) > 6 else ""):
                if code in old_map:
                    stats["deleted"] += 1
                continue
            if not name:
                continue
            if not code:
                code = _slugify_code("custom", name, seen | set(old_map.keys()))
            seen.add(code)
            p = _parse_float(row[3], 0.0)
            qty = max(0.01, _parse_float(row[4], 1.0))
            unit = str(row[5] or "шт").strip() or "шт"
            new_cfg["custom_bundle_items"].append({
                "code": code,
                "target": target,
                "name": name,
                "price": p,
                "qty": qty,
                "unit": unit,
            })
            new_cfg["prices"][code] = p
            if code not in old_map:
                stats["added"] += 1
                changes_preview.append({"sheet": "Комплекты", "code": code, "name": name, "action": "Добавлено", "old_price": 0, "new_price": p})
    else:
        new_cfg["custom_bundle_items"] = list(cur_cfg.get("custom_bundle_items", []))

    if "Справочник_PRICES" in wb.sheetnames:
        ws = wb["Справочник_PRICES"]
        old_prices = cur_cfg.get("prices", {})
        for r_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row or all(x is None or str(x).strip() == "" for x in row):
                continue
            code = str(row[0] or "").strip()
            if not code:
                continue
            try:
                p = _parse_float(row[1], 0.0)
                if p < 0:
                    raise ValueError()
            except Exception:
                errors.append(f"Лист «Справочник_PRICES», строка {r_idx}: некорректное значение для {code}.")
                continue
            old_p = float(old_prices.get(code, 0))
            new_cfg["prices"][code] = p
            if code in old_prices and abs(p - old_p) >= 0.01:
                stats["updated_prices"] += 1
                _check_price_anomaly("PRICES", code, code, old_p, p)
                changes_preview.append({"sheet": "PRICES", "code": code, "name": PRICES_COMMENTS.get(code, code), "action": "Цена", "old_price": old_p, "new_price": p})

    if errors:
        return {
            "status": "error",
            "message": "В файле обнаружены ошибки, исправьте их перед загрузкой:",
            "errors": errors[:25],
            "warnings": warnings[:25],
        }

    # Автоконтроль маржинальности по новым ценам и себестоимости
    margin_report = evaluate_catalog_margins(new_cfg, cost_override=cost_updates, users_discounts=USERS_DISCOUNTS)
    if margin_report.get("warnings"):
        warnings.extend(margin_report["warnings"])

    token = str(uuid.uuid4())[:10]
    PENDING_EXCEL_IMPORTS[token] = {
        "created_ts": time.time(),
        "filename": filename,
        "new_cfg": new_cfg,
        "stock_updates": stock_updates,
        "cost_updates": cost_updates,
        "stats": stats,
        "warnings": warnings,
        "changes_preview": changes_preview[:40],
    }
    return {
        "status": "ok",
        "preview_token": token,
        "filename": filename,
        "stats": stats,
        "warnings": warnings[:25],
        "changes_preview": changes_preview[:40],
    }


def commit_excel_import(preview_token: str, actor: str = "admin") -> dict:
    _cleanup_expired_previews()
    entry = PENDING_EXCEL_IMPORTS.pop(str(preview_token or "").strip(), None)
    if not entry:
        return {"status": "error", "message": "Сессия предпросмотра истекла или уже применена. Загрузите файл заново."}

    before_cfg = get_full_config(include_all_discounts=True)
    snap = create_catalog_snapshot(before_cfg, reason=f"До импорта {entry['filename']}", actor=actor)

    if entry.get("cost_updates"):
        set_cost_prices_bulk(entry["cost_updates"])
    apply_config_dict(entry["new_cfg"], prune_missing=True)
    saved_cfg = save_config_locally()
    bootstrap_stock_from_catalog(saved_cfg)
    for su in entry.get("stock_updates") or []:
        set_stock_levels(
            su["sku"],
            name=su.get("name", ""),
            category=su.get("category", "accessories"),
            stock_qty=su.get("stock_qty"),
            min_stock=su.get("min_stock"),
        )
    sync_config_to_cloud(saved_cfg)

    st = entry["stats"]
    summary = (
        f"Импорт Excel ({entry['filename']}): обновлено цен {st['updated_prices']}, "
        f"добавлено {st['added']}, удалено {st['deleted']}, остатков {st.get('updated_stock', 0)}"
    )
    log_audit_event(actor=actor, action="excel_price_import", entity_id=snap["snapshot_id"], summary=summary, details=st)
    return {
        "status": "ok",
        "summary": summary,
        "stats": st,
        "snapshot": snap,
        "config": saved_cfg,
    }


def export_analytics_xlsx_bytes(orders_map: dict) -> bytes:
    wb = openpyxl.Workbook()
    orders = list((orders_map or {}).items())

    total_orders = len(orders)
    active_cnt = sum(1 for _, o in orders if str(o.get("status")) in ("active", "in_assembly"))
    assembled_cnt = sum(1 for _, o in orders if str(o.get("status")) in ("completed", "assembled"))
    paid_cnt = sum(1 for _, o in orders if str(o.get("status")) in ("paid", "paid_issued"))
    cancelled_cnt = sum(1 for _, o in orders if str(o.get("status")) == "cancelled")

    valid_orders = [o for _, o in orders if str(o.get("status")) != "cancelled"]
    total_revenue = sum(float(o.get("total_sum", 0) or 0) for o in valid_orders)
    paid_revenue = sum(float(o.get("total_sum", 0) or 0) for _, o in orders if str(o.get("status")) in ("paid", "paid_issued"))
    avg_check = (total_revenue / len(valid_orders)) if valid_orders else 0.0

    ws_sum = wb.active
    ws_sum.title = "Сводка"
    ws_sum["A1"] = f"Аналитика продаж ПК «МИШКА» (на {datetime.datetime.now().strftime('%d.%m.%Y %H:%M')})"
    ws_sum["A1"].font = TITLE_FONT

    kpi_rows = [
        ["Всего заказов в системе", total_orders],
        ["В работе / на сборке", active_cnt],
        ["Собрано на складе", assembled_cnt],
        ["Оплачено и выдано", paid_cnt],
        ["Отменено", cancelled_cnt],
        ["Общая сумма активных/выполненных заказов (₽)", round(total_revenue, 2)],
        ["Фактически оплаченная выручка (₽)", round(paid_revenue, 2)],
        ["Средний чек (₽)", round(avg_check, 2)],
    ]
    ws_sum.append([])
    ws_sum.append(["Показатель", "Значение"])
    for c_idx in (1, 2):
        cell = ws_sum.cell(row=3, column=c_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.border = THIN_BORDER
    for idx, r in enumerate(kpi_rows, start=4):
        ws_sum.append(r)
        ws_sum.cell(row=idx, column=1).font = BODY_FONT
        ws_sum.cell(row=idx, column=2).font = BOLD_FONT
        ws_sum.cell(row=idx, column=1).border = THIN_BORDER
        ws_sum.cell(row=idx, column=2).border = THIN_BORDER
        if "₽" in r[0]:
            ws_sum.cell(row=idx, column=2).number_format = "#,##0.00"

    ws_sum.column_dimensions["A"].width = 48
    ws_sum.column_dimensions["B"].width = 22

    chart = BarChart()
    chart.type = "col"
    chart.title = "Распределение заказов по статусам"
    chart.y_axis.title = "Кол-во"
    data_ref = Reference(ws_sum, min_col=2, min_row=3, max_row=8)
    cats_ref = Reference(ws_sum, min_col=1, min_row=4, max_row=8)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    chart.legend = None
    chart.width = 16
    chart.height = 9
    ws_sum.add_chart(chart, "D3")

    ws_ord = wb.create_sheet("Реестр_заказов")
    ord_rows = []
    for oid, o in reversed(orders):
        ord_rows.append([
            str(oid),
            str(o.get("created_at", "")),
            str(o.get("status", "")),
            str(o.get("client_name", "")),
            str(o.get("phone", "")),
            str(o.get("delivery_type", "")),
            float(o.get("goods_subtotal", 0) or 0),
            float(o.get("works_subtotal", 0) or 0),
            float(o.get("total_sum", 0) or 0),
            str(o.get("payment_method", "")),
        ])
    _style_sheet_table(
        ws_ord,
        ["№ Заказа", "Дата", "Статус", "Клиент", "Телефон", "Доставка / Выезд", "Товары ₽", "Работы ₽", "Итого ₽", "Оплата"],
        ord_rows,
        [14, 18, 16, 26, 18, 30, 16, 16, 18, 20],
        currency_cols=[7, 8, 9],
    )

    ws_top = wb.create_sheet("Топ_позиций")
    agg = {}
    for o in valid_orders:
        for it in o.get("items", []):
            key = str(it.get("name", "Позиция"))
            rec = agg.setdefault(key, {"unit": it.get("unit", "шт"), "qty": 0.0, "sum": 0.0, "orders": 0})
            rec["qty"] += float(it.get("qty", 0) or 0)
            rec["sum"] += float(it.get("qty", 0) or 0) * float(it.get("price", 0) or 0)
            rec["orders"] += 1
    top_rows = [
        [name, d["unit"], round(d["qty"], 2), d["orders"], round(d["sum"], 2)]
        for name, d in sorted(agg.items(), key=lambda x: x[1]["sum"], reverse=True)
    ]
    _style_sheet_table(
        ws_top,
        ["Наименование позиции", "Ед.", "Суммарное кол-во", "Встречается в заказах", "Выручка по позиции ₽"],
        top_rows,
        [56, 10, 20, 22, 24],
        currency_cols=[5],
    )

    ws_st = wb.create_sheet("Остатки_склада")
    st_rows = []
    for s in list_stock_items():
        st_rows.append([
            s.get("sku", ""),
            s.get("category", ""),
            s.get("name", ""),
            float(s.get("stock_qty", 0)),
            float(s.get("reserved_qty", 0)),
            float(s.get("available_qty", 0)),
            float(s.get("min_stock", 0)),
            "НИЗКИЙ ОСТАТОК" if s.get("is_low") else "ОК",
        ])
    _style_sheet_table(
        ws_st,
        ["Артикул", "Категория", "Наименование", "Физический остаток", "В резерве", "Доступно", "Минимум", "Статус"],
        st_rows,
        [24, 16, 48, 18, 14, 14, 14, 18],
    )

    ws_disc = wb.create_sheet("Клиенты_и_скидки")
    disc_rows = []
    for key, entry in USERS_DISCOUNTS.items():
        if isinstance(entry, dict):
            disc_rows.append([
                str(entry.get("identifier") or key),
                float(entry.get("percent", 0)),
                str(entry.get("note", "")),
            ])
    _style_sheet_table(
        ws_disc,
        ["Идентификатор (TG ID / Email / Телефон)", "Скидка(-) / Наценка(+) %", "Примечание"],
        disc_rows,
        [36, 24, 44],
    )

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
