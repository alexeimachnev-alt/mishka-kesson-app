# -*- coding: utf-8 -*-
"""
Генератор Excel-карточки монтажа ПК «МИШКА» (по мотивам «Карточка Романов КМ.xlsx» и ТЗ §8, §15).
Особенности:
  - Отдельно блок «Материалы и оборудование» и отдельно блок «Монтажные и земляные работы».
  - Шапка содержит: № заказа, дату монтажа, адрес объекта, клиента, телефон клиента,
    B2B-партнёра (заказчика), телефон B2B-партнёра, способ оплаты.
  - Финансовый блок: сумма, которую должен забрать бригадир, и сумма к сдаче в офис.
    При способе оплаты «Безнал» автоматически выводится «Оплата без нал».
  - Лист «Карточка (Администратор)» — полная с ценами, ручными полями ЗП бригадира и «В офис».
  - Лист «Карточка (Бригадир)» — БЕЗ цен отдельных позиций (строго по ТЗ §8.1 и §8.2).
"""
from __future__ import annotations

import io
from typing import Any

import openpyxl
from openpyxl.chart import PieChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation


def _styles():
    thin = Side(style="thin", color="CBD5E1")
    med_dark = Side(style="medium", color="1E3A5F")
    border_thin = Border(left=thin, right=thin, top=thin, bottom=thin)
    border_total = Border(left=thin, right=thin, top=med_dark, bottom=med_dark)
    return {
        "thin": border_thin,
        "total": border_total,
        "title_fill": PatternFill("solid", fgColor="1E3A5F"),
        "sec_mat_fill": PatternFill("solid", fgColor="1F4E78"),
        "sec_wrk_fill": PatternFill("solid", fgColor="374151"),
        "th_fill": PatternFill("solid", fgColor="E2E8F0"),
        "zebra_fill": PatternFill("solid", fgColor="F8FAFC"),
        "label_fill": PatternFill("solid", fgColor="F1F5F9"),
        "total_fill": PatternFill("solid", fgColor="DCFCE7"),
        "cash_fill": PatternFill("solid", fgColor="FEF3C7"),
        "manual_fill": PatternFill("solid", fgColor="EFF6FF"),
        "f_title": Font(name="Calibri", size=13, bold=True, color="FFFFFF"),
        "f_sec": Font(name="Calibri", size=11, bold=True, color="FFFFFF"),
        "f_th": Font(name="Calibri", size=10, bold=True, color="0F172A"),
        "f_lbl": Font(name="Calibri", size=10, bold=True, color="334155"),
        "f_val": Font(name="Calibri", size=10, bold=False, color="0F172A"),
        "f_bold": Font(name="Calibri", size=10, bold=True, color="0F172A"),
        "f_money_big": Font(name="Calibri", size=11, bold=True, color="14532D"),
        "f_cash": Font(name="Calibri", size=11, bold=True, color="92400E"),
        "f_hint": Font(name="Calibri", size=9, italic=True, color="64748B"),
    }


def _apply_row_border(ws, row: int, c1: int, c2: int, border):
    for c in range(c1, c2 + 1):
        ws.cell(row, c).border = border


def _build_admin_sheet(wb: openpyxl.Workbook, card: dict, st: dict) -> dict:
    ws = wb.active
    ws.title = "Карточка (Администратор)"
    ws.views.sheetView[0].showGridLines = True

    ws.merge_cells("A1:G1")
    ws["A1"] = f"МОНТАЖНАЯ КАРТОЧКА ЗАКАЗА № {card.get('order_number') or '—'} — ПК «МИШКА» (АДМИНИСТРАТОР)"
    ws["A1"].font = st["f_title"]
    ws["A1"].fill = st["title_fill"]
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28

    geo_val = str(card.get("geopoint") or "").strip()
    km_val = card.get("delivery_distance_km")
    geo_display = geo_val
    if geo_display and km_val:
        try:
            geo_display = f"{geo_display} ({int(round(float(km_val)))} км)"
        except (TypeError, ValueError):
            pass
    geo_url = str(card.get("yandex_maps_url") or card.get("yandex_navi_url") or "").strip()

    left_rows = [
        ("Номер заказа", card.get("order_number", "")),
        ("Дата монтажа", card.get("mounting_date", "")),
        ("Адрес объекта", card.get("address", "")),
        ("Геоточка (координаты)", geo_display or "—"),
        ("Клиент (заказчик)", card.get("client_name", "")),
        ("Телефон клиента", card.get("client_phone", "")),
        ("B2B-партнёр (заказчик)", card.get("partner_name", "")),
        ("Телефон B2B-партнёра", card.get("partner_phone", "")),
        ("Бригадир / комментарий", card.get("foreman_note", "")),
    ]
    for idx, (lbl, val) in enumerate(left_rows, start=3):
        ws.merge_cells(start_row=idx, start_column=1, end_row=idx, end_column=2)
        ws.merge_cells(start_row=idx, start_column=3, end_row=idx, end_column=4)
        c_lbl = ws.cell(idx, 1, lbl)
        c_val = ws.cell(idx, 3, val)
        c_lbl.font = st["f_lbl"]
        c_lbl.fill = st["label_fill"]
        c_lbl.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        if idx == 6 and geo_val and geo_url:
            c_val.hyperlink = geo_url
            c_val.font = Font(name="Calibri", size=10, bold=True, color="1D4ED8", underline="single")
        else:
            c_val.font = st["f_bold"] if idx in (3, 7, 9) else st["f_val"]
        c_val.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        _apply_row_border(ws, idx, 1, 4, st["thin"])
        ws.row_dimensions[idx].height = 36 if idx == 5 else 22

    # Section 1: Materials (row 13; row 12 — подсказка по оплате)
    mat_start_header = 13
    ws.merge_cells(f"A{mat_start_header}:G{mat_start_header}")
    ws[f"A{mat_start_header}"] = "1. МАТЕРИАЛЫ И ОБОРУДОВАНИЕ"
    ws[f"A{mat_start_header}"].font = st["f_sec"]
    ws[f"A{mat_start_header}"].fill = st["sec_mat_fill"]
    ws[f"A{mat_start_header}"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[mat_start_header].height = 24

    th_row_m = mat_start_header + 1
    mat_headers = ["№", "Наименование материала / оборудования", "Ед. изм.", "Кол-во", "Цена за ед., ₽", "Сумма, ₽", "Кто предоставляет"]
    for ci, h in enumerate(mat_headers, start=1):
        cell = ws.cell(th_row_m, ci, h)
        cell.font = st["f_th"]
        cell.fill = st["th_fill"]
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = st["thin"]
    ws.row_dimensions[th_row_m].height = 24

    materials = card.get("materials") or []
    cur_r = th_row_m + 1
    mat_first_row = cur_r
    for idx, it in enumerate(materials, start=1):
        ws.cell(cur_r, 1, idx).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(cur_r, 2, str(it.get("name", ""))).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        ws.cell(cur_r, 3, str(it.get("unit", "шт."))).alignment = Alignment(horizontal="center", vertical="center")
        c_qty = ws.cell(cur_r, 4, float(it.get("qty", 0)))
        c_qty.number_format = "#,##0.##"
        c_qty.alignment = Alignment(horizontal="right", vertical="center")
        c_pr = ws.cell(cur_r, 5, float(it.get("price", 0)))
        c_pr.number_format = "#,##0.00"
        c_pr.alignment = Alignment(horizontal="right", vertical="center")
        c_sum = ws.cell(cur_r, 6, f"=D{cur_r}*E{cur_r}")
        c_sum.number_format = "#,##0.00"
        c_sum.alignment = Alignment(horizontal="right", vertical="center")
        c_prov = ws.cell(cur_r, 7, str(it.get("provided_by", "Склад «МИШКА»")))
        c_prov.alignment = Alignment(horizontal="center", vertical="center")
        for c in range(1, 8):
            ws.cell(cur_r, c).font = st["f_val"]
            ws.cell(cur_r, c).border = st["thin"]
            if idx % 2 == 0:
                ws.cell(cur_r, c).fill = st["zebra_fill"]
        ws.row_dimensions[cur_r].height = 24 if len(str(it.get("name", ""))) < 60 else 36
        cur_r += 1
    if not materials:
        ws.cell(cur_r, 1, 1)
        ws.cell(cur_r, 2, "—")
        ws.cell(cur_r, 4, 0)
        ws.cell(cur_r, 5, 0)
        ws.cell(cur_r, 6, f"=D{cur_r}*E{cur_r}")
        _apply_row_border(ws, cur_r, 1, 7, st["thin"])
        cur_r += 1
    mat_last_row = cur_r - 1

    mat_total_row = cur_r
    ws.merge_cells(f"A{mat_total_row}:E{mat_total_row}")
    ws[f"A{mat_total_row}"] = "ИТОГО МАТЕРИАЛЫ И ОБОРУДОВАНИЕ:"
    ws[f"A{mat_total_row}"].font = st["f_bold"]
    ws[f"A{mat_total_row}"].alignment = Alignment(horizontal="right", vertical="center")
    c_mt = ws.cell(mat_total_row, 6, f"=SUM(F{mat_first_row}:F{mat_last_row})")
    c_mt.font = st["f_money_big"]
    c_mt.number_format = "#,##0.00"
    c_mt.alignment = Alignment(horizontal="right", vertical="center")
    for c in range(1, 8):
        ws.cell(mat_total_row, c).fill = st["total_fill"]
        ws.cell(mat_total_row, c).border = st["total"]
    ws.row_dimensions[mat_total_row].height = 23

    # Section 2: Works
    wrk_start_header = mat_total_row + 2
    ws.merge_cells(f"A{wrk_start_header}:G{wrk_start_header}")
    ws[f"A{wrk_start_header}"] = "2. МОНТАЖНЫЕ, ЗЕМЛЯНЫЕ И СОПУТСТВУЮЩИЕ РАБОТЫ"
    ws[f"A{wrk_start_header}"].font = st["f_sec"]
    ws[f"A{wrk_start_header}"].fill = st["sec_wrk_fill"]
    ws[f"A{wrk_start_header}"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[wrk_start_header].height = 24

    th_row_w = wrk_start_header + 1
    wrk_headers = ["№", "Наименование работы / услуги", "Ед. изм.", "Кол-во", "Цена за ед., ₽", "Сумма, ₽", "Примечание"]
    for ci, h in enumerate(wrk_headers, start=1):
        cell = ws.cell(th_row_w, ci, h)
        cell.font = st["f_th"]
        cell.fill = st["th_fill"]
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = st["thin"]
    ws.row_dimensions[th_row_w].height = 24

    works = card.get("works") or []
    cur_r = th_row_w + 1
    wrk_first_row = cur_r
    for idx, it in enumerate(works, start=1):
        ws.cell(cur_r, 1, idx).alignment = Alignment(horizontal="center", vertical="center")
        nm = str(it.get("name", ""))
        ws.cell(cur_r, 2, nm).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        ws.cell(cur_r, 3, str(it.get("unit", "усл."))).alignment = Alignment(horizontal="center", vertical="center")
        c_qty = ws.cell(cur_r, 4, float(it.get("qty", 0)))
        c_qty.number_format = "#,##0.##"
        c_qty.alignment = Alignment(horizontal="right", vertical="center")
        c_pr = ws.cell(cur_r, 5, float(it.get("price", 0)))
        c_pr.number_format = "#,##0.00"
        c_pr.alignment = Alignment(horizontal="right", vertical="center")
        c_sum = ws.cell(cur_r, 6, f"=D{cur_r}*E{cur_r}")
        c_sum.number_format = "#,##0.00"
        c_sum.alignment = Alignment(horizontal="right", vertical="center")
        ws.cell(cur_r, 7, str(it.get("note", ""))).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        for c in range(1, 8):
            ws.cell(cur_r, c).font = st["f_val"]
            ws.cell(cur_r, c).border = st["thin"]
            if idx % 2 == 0:
                ws.cell(cur_r, c).fill = st["zebra_fill"]
        ws.row_dimensions[cur_r].height = 22 if len(nm) < 60 else (42 if len(nm) < 160 else 64)
        cur_r += 1
    if not works:
        ws.cell(cur_r, 1, 1)
        ws.cell(cur_r, 2, "—")
        ws.cell(cur_r, 4, 0)
        ws.cell(cur_r, 5, 0)
        ws.cell(cur_r, 6, f"=D{cur_r}*E{cur_r}")
        _apply_row_border(ws, cur_r, 1, 7, st["thin"])
        cur_r += 1
    wrk_last_row = cur_r - 1

    wrk_total_row = cur_r
    ws.merge_cells(f"A{wrk_total_row}:E{wrk_total_row}")
    ws[f"A{wrk_total_row}"] = "ИТОГО РАБОТЫ:"
    ws[f"A{wrk_total_row}"].font = st["f_bold"]
    ws[f"A{wrk_total_row}"].alignment = Alignment(horizontal="right", vertical="center")
    c_wt = ws.cell(wrk_total_row, 6, f"=SUM(F{wrk_first_row}:F{wrk_last_row})")
    c_wt.font = st["f_money_big"]
    c_wt.number_format = "#,##0.00"
    c_wt.alignment = Alignment(horizontal="right", vertical="center")
    for c in range(1, 8):
        ws.cell(wrk_total_row, c).fill = st["total_fill"]
        ws.cell(wrk_total_row, c).border = st["total"]
    ws.row_dimensions[wrk_total_row].height = 23

    grand_row = wrk_total_row + 1
    ws.merge_cells(f"A{grand_row}:E{grand_row}")
    ws[f"A{grand_row}"] = "ИТОГО ПО ЗАКАЗУ (МАТЕРИАЛЫ + РАБОТЫ):"
    ws[f"A{grand_row}"].font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    ws[f"A{grand_row}"].alignment = Alignment(horizontal="right", vertical="center")
    c_gt = ws.cell(grand_row, 6, f"=F{mat_total_row}+F{wrk_total_row}")
    c_gt.font = Font(name="Calibri", size=12, bold=True, color="FFFFFF")
    c_gt.number_format = "#,##0.00"
    c_gt.alignment = Alignment(horizontal="right", vertical="center")
    for c in range(1, 8):
        ws.cell(grand_row, c).fill = st["title_fill"]
        ws.cell(grand_row, c).border = st["total"]
    ws.row_dimensions[grand_row].height = 26

    payment_method = str(card.get("payment_method") or "Наличные").strip()
    if payment_method not in ("Наличные", "Безнал", "Перевод"):
        payment_method = "Безнал" if ("безнал" in payment_method.lower() or "invoice" in payment_method.lower()) else "Наличные"

    fin_rows = [
        (3, "Способ оплаты", payment_method, "@", st["manual_fill"], st["f_bold"]),
        (4, "За материалы (в заказе)", f"=F{mat_total_row}", "#,##0.00", st["label_fill"], st["f_val"]),
        (5, "За работы (в заказе)", f"=F{wrk_total_row}", "#,##0.00", st["label_fill"], st["f_val"]),
        (6, "Итого по заказу", f"=F{grand_row}", "#,##0.00", st["total_fill"], st["f_money_big"]),
        (7, "Предоплата (подтверждена)", float(card.get("prepayment", 0) or 0), "#,##0.00", st["manual_fill"], st["f_bold"]),
        (8, "Забрать бригадиру", '=IF(G3="Безнал","Оплата без нал",MAX(0,G6-G7))', "#,##0.00", st["cash_fill"], st["f_cash"]),
        (9, "ЗП Бригадира (ручной ввод)", card.get("foreman_salary", None), "#,##0.00", st["manual_fill"], st["f_bold"]),
        (10, "Отдать в офис", '=IF(G3="Безнал","Оплата без нал",IF(ISNUMBER(G11),G11,G8))', "#,##0.00", st["cash_fill"], st["f_cash"]),
        (11, "В офис (ручн. сумма админа)", card.get("to_office_manual", None), "#,##0.00", st["manual_fill"], st["f_hint"]),
    ]
    for r_i, lbl, val, num_fmt, fill_v, font_v in fin_rows:
        ws.merge_cells(start_row=r_i, start_column=5, end_row=r_i, end_column=6)
        c_l = ws.cell(r_i, 5, lbl)
        c_l.font = st["f_lbl"]
        c_l.fill = st["label_fill"]
        c_l.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        c_v = ws.cell(r_i, 7, val)
        c_v.font = font_v
        c_v.fill = fill_v
        c_v.number_format = num_fmt
        c_v.alignment = Alignment(horizontal="right" if r_i != 3 else "center", vertical="center")
        _apply_row_border(ws, r_i, 5, 7, st["thin"])
    ws.row_dimensions[11].height = 20

    ws.merge_cells("A12:G12")
    ws["A12"] = "Подсказка: выберите в G3 «Безнал» — в полях «Забрать бригадиру» и «Отдать в офис» автоматически появится «Оплата без нал». Геоточка кликабельна."
    ws["A12"].font = st["f_hint"]
    ws["A12"].alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[12].height = 18

    dv = DataValidation(type="list", formula1='"Наличные,Безнал,Перевод"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add("G3")

    note_row = grand_row + 2
    ws.merge_cells(f"A{note_row}:G{note_row}")
    ws[f"A{note_row}"] = '=IF(G3="Безнал","ОПЛАТА БЕЗ НАЛ — уточнить у администратора","ЗАБРАТЬ БРИГАДИРУ: "&TEXT(G8,"#,##0")&" ₽   |   ОТДАТЬ В ОФИС: "&TEXT(G10,"#,##0")&" ₽")'
    ws[f"A{note_row}"].font = st["f_cash"]
    ws[f"A{note_row}"].fill = st["cash_fill"]
    ws[f"A{note_row}"].alignment = Alignment(horizontal="center", vertical="center")
    _apply_row_border(ws, note_row, 1, 7, st["total"])
    ws.row_dimensions[note_row].height = 28

    chart_data_row = note_row + 2
    ws.cell(chart_data_row, 1, "Структура заказа").font = st["f_th"]
    ws.cell(chart_data_row, 2, "Сумма, ₽").font = st["f_th"]
    ws.cell(chart_data_row + 1, 1, "Материалы и оборудование")
    ws.cell(chart_data_row + 1, 2, f"=F{mat_total_row}").number_format = "#,##0.00"
    ws.cell(chart_data_row + 2, 1, "Монтажные и земляные работы")
    ws.cell(chart_data_row + 2, 2, f"=F{wrk_total_row}").number_format = "#,##0.00"
    for r_c in range(chart_data_row, chart_data_row + 3):
        _apply_row_border(ws, r_c, 1, 2, st["thin"])

    pie = PieChart()
    pie.title = "Структура заказа: Материалы vs Работы"
    labels = Reference(ws, min_col=1, min_row=chart_data_row + 1, max_row=chart_data_row + 2)
    data = Reference(ws, min_col=2, min_row=chart_data_row, max_row=chart_data_row + 2)
    pie.add_data(data, titles_from_data=True)
    pie.set_categories(labels)
    pie.width = 13
    pie.height = 7.5
    ws.add_chart(pie, f"D{chart_data_row}")

    widths = {1: 6, 2: 52, 3: 11, 4: 11, 5: 16, 6: 16, 7: 24}
    for ci, w in widths.items():
        ws.column_dimensions[get_column_letter(ci)].width = w
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    return {
        "mat_total_row": mat_total_row,
        "wrk_total_row": wrk_total_row,
        "grand_row": grand_row,
    }


def _build_foreman_sheet(wb: openpyxl.Workbook, card: dict, st: dict, *, standalone: bool = False):
    """
    Лист для бригадира (ТЗ §5.3, §8.1, §8.2):
    СТРОГО БЕЗ цен отдельных позиций, закупочных цен, себестоимости и маржи!
    """
    ws = wb.active if standalone else wb.create_sheet("Карточка (Бригадир)")
    if standalone:
        ws.title = "Карточка (Бригадир)"
    ws.views.sheetView[0].showGridLines = True

    ws.merge_cells("A1:E1")
    ws["A1"] = f"МОНТАЖНАЯ КАРТОЧКА БРИГАДИРА — ЗАКАЗ № {card.get('order_number') or '—'}"
    ws["A1"].font = st["f_title"]
    ws["A1"].fill = st["title_fill"]
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28

    payment_method = str(card.get("payment_method") or "Наличные").strip()
    is_cashless = "безнал" in payment_method.lower() or "invoice" in payment_method.lower()
    total_order = float(card.get("total_sum") or 0)
    prepayment = float(card.get("prepayment") or 0)
    to_collect = max(0.0, round(total_order - prepayment, 2))
    to_office_manual = card.get("to_office_manual")
    to_office_val = to_office_manual if isinstance(to_office_manual, (int, float)) else to_collect

    if standalone:
        total_display: Any = total_order
        prepay_display: Any = prepayment
        collect_display: Any = "Оплата без нал" if is_cashless else to_collect
        office_display: Any = "Оплата без нал" if is_cashless else to_office_val
        pay_display: Any = "Безнал" if is_cashless else payment_method
        pay_note_display: Any = "Оплата без нал — уточнить у администратора" if is_cashless else "Зафиксировать получение наличных"
    else:
        admin_sh = "'Карточка (Администратор)'"
        pay_display = f"={admin_sh}!G3"
        total_display = f"={admin_sh}!G6"
        prepay_display = f"={admin_sh}!G7"
        collect_display = f"={admin_sh}!G8"
        office_display = f"={admin_sh}!G10"
        pay_note_display = '=IF(E3="Безнал","Оплата без нал — уточнить у администратора","Зафиксировать получение наличных")'

    geo_val = str(card.get("geopoint") or "").strip()
    geo_url = str(card.get("yandex_maps_url") or card.get("yandex_navi_url") or "").strip()
    km_val = card.get("delivery_distance_km")
    km_display = f"{int(round(float(km_val)))} км от склада" if km_val else "—"

    header_pairs = [
        ("Номер заказа", card.get("order_number", ""), "Способ оплаты", pay_display, "@"),
        ("Дата монтажа", card.get("mounting_date", ""), "Общая стоимость заказа", total_display, "#,##0.00"),
        ("Адрес объекта", card.get("address", ""), "Получено ранее (предоплата)", prepay_display, "#,##0.00"),
        ("Геоточка (координаты)", geo_val or "—", "Забрать бригадиру", collect_display, "#,##0.00"),
        ("Клиент (заказчик)", card.get("client_name", ""), "Отдать в офис", office_display, "#,##0.00"),
        ("Телефон клиента", card.get("client_phone", ""), "Примечание по оплате", pay_note_display, "@"),
        ("B2B-партнёр (заказчик)", card.get("partner_name", ""), "Бригадир / комментарий", card.get("foreman_note", ""), "@"),
        ("Телефон B2B-партнёра", card.get("partner_phone", ""), "Расстояние до объекта", km_display, "@"),
    ]
    for offset, (l1, v1, l2, v2, fmt2) in enumerate(header_pairs):
        r = 3 + offset
        c_l1 = ws.cell(r, 1, l1)
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=3)
        c_v1 = ws.cell(r, 2, v1)
        c_l2 = ws.cell(r, 4, l2)
        c_v2 = ws.cell(r, 5, v2)
        c_l1.font = st["f_lbl"]
        c_l1.fill = st["label_fill"]
        c_l1.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        if offset == 3 and geo_val and geo_url:
            c_v1.hyperlink = geo_url
            c_v1.font = Font(name="Calibri", size=10, bold=True, color="1D4ED8", underline="single")
        else:
            c_v1.font = st["f_bold"] if offset in (0, 4, 6) else st["f_val"]
        c_v1.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        c_l2.font = st["f_lbl"]
        c_l2.fill = st["label_fill"]
        c_l2.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        c_v2.font = st["f_cash"] if offset in (3, 4) else st["f_bold"]
        c_v2.fill = st["cash_fill"] if offset in (3, 4) else (st["total_fill"] if offset == 1 else st["zebra_fill"])
        c_v2.number_format = fmt2
        c_v2.alignment = Alignment(horizontal="right" if fmt2 != "@" else "center", vertical="center", wrap_text=True)
        _apply_row_border(ws, r, 1, 5, st["thin"])
        ws.row_dimensions[r].height = 36 if offset == 2 else 22

    # Section 1: Materials (NO PRICES)
    r_m = 12
    ws.merge_cells(f"A{r_m}:E{r_m}")
    ws[f"A{r_m}"] = "1. МАТЕРИАЛЫ И ОБОРУДОВАНИЕ (КОМПЛЕКТАЦИЯ)"
    ws[f"A{r_m}"].font = st["f_sec"]
    ws[f"A{r_m}"].fill = st["sec_mat_fill"]
    ws[f"A{r_m}"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[r_m].height = 24

    r_m += 1
    for ci, h in enumerate(["№", "Наименование материала / оборудования", "Ед. изм.", "Кол-во", "Кто предоставляет"], start=1):
        c = ws.cell(r_m, ci, h)
        c.font = st["f_th"]
        c.fill = st["th_fill"]
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = st["thin"]
    ws.row_dimensions[r_m].height = 23

    r_m += 1
    for idx, it in enumerate(card.get("materials") or [], start=1):
        ws.cell(r_m, 1, idx).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(r_m, 2, str(it.get("name", ""))).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        ws.cell(r_m, 3, str(it.get("unit", "шт."))).alignment = Alignment(horizontal="center", vertical="center")
        cq = ws.cell(r_m, 4, float(it.get("qty", 0)))
        cq.number_format = "#,##0.##"
        cq.alignment = Alignment(horizontal="right", vertical="center")
        ws.cell(r_m, 5, str(it.get("provided_by", "Склад «МИШКА»"))).alignment = Alignment(horizontal="center", vertical="center")
        for c in range(1, 6):
            ws.cell(r_m, c).font = st["f_val"]
            ws.cell(r_m, c).border = st["thin"]
            if idx % 2 == 0:
                ws.cell(r_m, c).fill = st["zebra_fill"]
        ws.row_dimensions[r_m].height = 24
        r_m += 1

    # Section 2: Works (NO PRICES)
    r_w = r_m + 1
    ws.merge_cells(f"A{r_w}:E{r_w}")
    ws[f"A{r_w}"] = "2. СОГЛАСОВАННЫЕ МОНТАЖНЫЕ И ЗЕМЛЯНЫЕ РАБОТЫ"
    ws[f"A{r_w}"].font = st["f_sec"]
    ws[f"A{r_w}"].fill = st["sec_wrk_fill"]
    ws[f"A{r_w}"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[r_w].height = 24

    r_w += 1
    for ci, h in enumerate(["№", "Наименование работы / услуги", "Ед. изм.", "Кол-во", "Примечание"], start=1):
        c = ws.cell(r_w, ci, h)
        c.font = st["f_th"]
        c.fill = st["th_fill"]
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = st["thin"]
    ws.row_dimensions[r_w].height = 23

    r_w += 1
    for idx, it in enumerate(card.get("works") or [], start=1):
        nm = str(it.get("name", ""))
        ws.cell(r_w, 1, idx).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(r_w, 2, nm).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        ws.cell(r_w, 3, str(it.get("unit", "усл."))).alignment = Alignment(horizontal="center", vertical="center")
        cq = ws.cell(r_w, 4, float(it.get("qty", 0)))
        cq.number_format = "#,##0.##"
        cq.alignment = Alignment(horizontal="right", vertical="center")
        ws.cell(r_w, 5, str(it.get("note", ""))).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        for c in range(1, 6):
            ws.cell(r_w, c).font = st["f_val"]
            ws.cell(r_w, c).border = st["thin"]
            if idx % 2 == 0:
                ws.cell(r_w, c).fill = st["zebra_fill"]
        ws.row_dimensions[r_w].height = 22 if len(nm) < 60 else (42 if len(nm) < 160 else 64)
        r_w += 1

    for ci, w in {1: 24, 2: 44, 3: 11, 4: 28, 5: 24}.items():
        ws.column_dimensions[get_column_letter(ci)].width = w
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def build_mounting_card_xlsx_bytes(card: dict, *, role: str = "admin") -> bytes:
    """
    Генерирует Excel-карточку монтажа:
      - role == 'admin': 2 листа («Карточка (Администратор)» + «Карточка (Бригадир)»).
      - role == 'foreman': ТОЛЬКО 1 лист («Карточка (Бригадир)») без цен позиций и без листа администратора!
    """
    wb = openpyxl.Workbook()
    st = _styles()
    if str(role or "").strip().lower() == "foreman":
        _build_foreman_sheet(wb, card, st, standalone=True)
    else:
        _build_admin_sheet(wb, card, st)
        _build_foreman_sheet(wb, card, st, standalone=False)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def card_dict_from_order(order_id: str, order: dict) -> dict:
    """Конвертирует запись заказа из ACTIVE_ORDERS в структуру карточки монтажа (отдельно материалы / отдельно работы)."""
    raw = order.get("raw_data") or {}
    materials = []
    works = []
    for it in (order.get("items") or []):
        key = str(it.get("item_key") or it.get("code") or "")
        cat = str(it.get("category") or "").lower()
        row = {
            "name": str(it.get("name", "")).replace("[Работа] ", ""),
            "unit": str(it.get("unit", "шт.")),
            "qty": float(it.get("qty", 1)),
            "price": float(it.get("price", 0)),
            "provided_by": str(it.get("provided_by") or "Склад «МИШКА»"),
            "note": "",
        }
        if it.get("is_work") or key == "delivery_truck_fee" or cat == "delivery":
            works.append(row)
        elif cat != "bonus":
            materials.append(row)

    pay_raw = str(order.get("payment_method") or raw.get("payment_method") or "").strip().lower()
    if pay_raw in ("invoice", "безнал", "счёт", "счет"):
        pay_label = "Безнал"
    elif pay_raw in ("bank_transfer", "перевод"):
        pay_label = "Перевод"
    else:
        pay_label = "Наличные"

    lat_raw = order.get("delivery_lat") if order.get("delivery_lat") is not None else raw.get("delivery_lat")
    lon_raw = order.get("delivery_lon") if order.get("delivery_lon") is not None else raw.get("delivery_lon")
    lat_f = lon_f = None
    try:
        if lat_raw is not None and lon_raw is not None and str(lat_raw).strip() != "" and str(lon_raw).strip() != "":
            lat_f = float(lat_raw)
            lon_f = float(lon_raw)
    except (TypeError, ValueError):
        lat_f = lon_f = None

    addr_clean = str(order.get("delivery_address") or order.get("delivery_info") or "").strip()
    if lat_f is None or lon_f is None:
        try:
            from delivery_module import parse_coordinates
            parsed_pt = parse_coordinates(addr_clean)
            if parsed_pt:
                lat_f, lon_f = parsed_pt
        except Exception:
            pass

    geopoint_str = f"{lat_f:.6f}, {lon_f:.6f}" if (lat_f is not None and lon_f is not None) else ""
    nav_url = str(order.get("yandex_navi_url") or raw.get("yandex_navi_url") or "").strip()
    maps_url = str(order.get("yandex_maps_url") or raw.get("yandex_maps_url") or "").strip()
    if lat_f is not None and lon_f is not None:
        try:
            from delivery_module import yandex_navi_url, yandex_maps_url
            if not nav_url:
                nav_url = yandex_navi_url(lat_f, lon_f)
            if not maps_url:
                maps_url = yandex_maps_url(lat_f, lon_f)
        except Exception:
            if not nav_url:
                nav_url = f"https://yandex.ru/navi?whatshere%5Bpoint%5D={lon_f},{lat_f}&whatshere%5Bzoom%5D=16"
            if not maps_url:
                maps_url = f"https://yandex.ru/maps/?pt={lon_f:.6f},{lat_f:.6f}&z=16&l=map"

    # В самой карточке монтажа адрес всегда выгружается сразу вместе с геоточкой (если координаты есть)
    if geopoint_str:
        lat_prefix = f"{lat_f:.4f}"
        if addr_clean and lat_prefix not in addr_clean:
            addr_with_geo = f"{addr_clean} (Геоточка: {geopoint_str})"
        elif not addr_clean:
            addr_with_geo = geopoint_str
        else:
            addr_with_geo = addr_clean
    else:
        addr_with_geo = addr_clean

    dist_km = order.get("delivery_distance_km")
    if dist_km is None:
        dist_km = raw.get("delivery_distance_km_billed") or raw.get("delivery_distance_km")

    # Чёткое разграничение: Конечный клиент (на объекте) vs B2B-партнёр (кто оформил заказ)
    end_client_name = str(
        order.get("end_client_name")
        or raw.get("end_client_name")
        or raw.get("customer_name")
        or ""
    ).strip()
    partner_person = str(
        order.get("partner_name")
        or raw.get("partner_name")
        or order.get("client_name")
        or raw.get("client_name")
        or raw.get("worker_name")
        or ""
    ).strip()
    company_str = str(raw.get("company") or "").strip()
    if company_str and partner_person and company_str.lower() not in partner_person.lower():
        partner_display = f"{partner_person} ({company_str})"
    else:
        partner_display = company_str or partner_person

    end_client_phone = str(order.get("customer_phone") or raw.get("customer_phone") or "").strip()
    partner_phone = str(order.get("phone") or raw.get("phone") or "").strip()

    if end_client_name:
        final_client_name = end_client_name
        final_client_phone = end_client_phone or "—"
    else:
        final_client_name = partner_person
        final_client_phone = end_client_phone or partner_phone

    return {
        "order_number": str(order_id),
        "mounting_date": str(raw.get("delivery_time") or order.get("created_at") or ""),
        "address": addr_with_geo,
        "address_clean": addr_clean,
        "geopoint": geopoint_str,
        "delivery_lat": lat_f,
        "delivery_lon": lon_f,
        "yandex_navi_url": nav_url,
        "yandex_maps_url": maps_url,
        "delivery_distance_km": dist_km,
        "client_name": final_client_name,
        "end_client_name": end_client_name,
        "client_phone": final_client_phone,
        "partner_name": partner_display,
        "partner_phone": partner_phone,
        "foreman_note": str(order.get("assigned_foreman_name") or ""),
        "payment_method": pay_label,
        "prepayment": float(order.get("paid_confirmed") or 0.0),
        "total_sum": float(order.get("total_sum") or 0.0),
        "foreman_salary": order.get("foreman_salary"),
        "to_office_manual": order.get("to_office_manual"),
        "materials": materials,
        "works": works,
    }
