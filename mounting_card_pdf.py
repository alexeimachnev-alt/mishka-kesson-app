# -*- coding: utf-8 -*-
"""
Генератор PDF-карточки монтажа ПК «МИШКА» (формат A4, кириллица DejaVuSans).
  - Отдельно таблица «1. Материалы и оборудование» и отдельно «2. Монтажные и земляные работы».
  - Шапка: № заказа, дата монтажа, адрес объекта, клиент + телефон, B2B-партнёр + телефон.
  - Финансовый блок: Итого, Предоплата, Забрать бригадиру, Отдать в офис (при безнале — «Оплата без нал»).
  - Версия для бригадира содержит только комплектацию и общую сумму расчёта,
    без упоминаний об отсутствии цен в заголовках и описаниях.
"""
from __future__ import annotations

import io
import os
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

_FONT_REG = "Helvetica"
_FONT_BOLD = "Helvetica-Bold"


def _ensure_cyrillic_fonts():
    global _FONT_REG, _FONT_BOLD
    if _FONT_REG != "Helvetica":
        return
    candidates = [
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    ]
    for reg_p, bold_p in candidates:
        if os.path.isfile(reg_p):
            try:
                pdfmetrics.registerFont(TTFont("MishkaCardReg", reg_p))
                _FONT_REG = "MishkaCardReg"
                if os.path.isfile(bold_p):
                    pdfmetrics.registerFont(TTFont("MishkaCardBold", bold_p))
                    _FONT_BOLD = "MishkaCardBold"
                else:
                    _FONT_BOLD = "MishkaCardReg"
                return
            except Exception:
                pass


def _fmt_rub(val) -> str:
    try:
        num = float(val or 0)
    except (TypeError, ValueError):
        num = 0.0
    return f"{num:,.2f} ₽".replace(",", " ")


def _fmt_qty(val) -> str:
    try:
        num = float(val or 0)
    except (TypeError, ValueError):
        return str(val or "0")
    return f"{num:g}"


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(text or "")).replace("\n", "<br/>"), style)


def build_mounting_card_pdf_bytes(card: dict, *, role: str = "admin") -> bytes:
    """
    Генерирует PDF-файл монтажной карточки (A4):
      - role == 'admin'  : полная карточка с ценами позиций, ЗП бригадира и разбивкой;
      - role == 'foreman': карточка для бригадира (комплектация материалов и работ, адрес, контакты,
                           сумма к получению / «Оплата без нал», без отдельных цен позиций и без лишних пометок).
    """
    _ensure_cyrillic_fonts()
    is_foreman = str(role or "").strip().lower() == "foreman"

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
        title=f"Монтажная карточка #{card.get('order_number') or ''}",
    )

    c_dark = colors.HexColor("#1E3A5F")
    c_slate = colors.HexColor("#334155")
    c_light = colors.HexColor("#F1F5F9")
    c_zebra = colors.HexColor("#F8FAFC")
    c_border = colors.HexColor("#CBD5E1")
    c_green_bg = colors.HexColor("#DCFCE7")
    c_green_txt = colors.HexColor("#14532D")
    c_amber_bg = colors.HexColor("#FEF3C7")
    c_amber_txt = colors.HexColor("#92400E")

    st_banner = ParagraphStyle("Banner", fontName=_FONT_BOLD, fontSize=12.5, leading=16, textColor=colors.white)
    st_sec = ParagraphStyle("Sec", fontName=_FONT_BOLD, fontSize=10, leading=13, textColor=colors.white)
    st_th = ParagraphStyle("Th", fontName=_FONT_BOLD, fontSize=8.3, leading=10.5, textColor=colors.HexColor("#0F172A"))
    st_th_c = ParagraphStyle("ThC", parent=st_th, alignment=1)
    st_th_r = ParagraphStyle("ThR", parent=st_th, alignment=2)
    st_cell = ParagraphStyle("Cell", fontName=_FONT_REG, fontSize=8.3, leading=10.8, textColor=colors.HexColor("#0F172A"))
    st_cell_b = ParagraphStyle("CellB", fontName=_FONT_BOLD, fontSize=8.3, leading=10.8, textColor=colors.HexColor("#0F172A"))
    st_cell_c = ParagraphStyle("CellC", parent=st_cell, alignment=1)
    st_cell_r = ParagraphStyle("CellR", parent=st_cell, alignment=2)
    st_cell_rb = ParagraphStyle("CellRB", parent=st_cell_b, alignment=2)
    st_lbl = ParagraphStyle("Lbl", fontName=_FONT_BOLD, fontSize=8.2, leading=10.5, textColor=c_slate)
    st_cash = ParagraphStyle("Cash", fontName=_FONT_BOLD, fontSize=9.5, leading=12, textColor=c_amber_txt, alignment=1)
    st_tot_g = ParagraphStyle("TotG", fontName=_FONT_BOLD, fontSize=9, leading=11.5, textColor=c_green_txt, alignment=2)

    materials = card.get("materials") or []
    works = card.get("works") or []
    mat_sum = round(sum(float(x.get("qty", 0)) * float(x.get("price", 0)) for x in materials), 2)
    wrk_sum = round(sum(float(x.get("qty", 0)) * float(x.get("price", 0)) for x in works), 2)
    total_sum = float(card.get("total_sum") or (mat_sum + wrk_sum))
    prepay = float(card.get("prepayment") or 0.0)
    pay_method = str(card.get("payment_method") or "Наличные").strip()
    is_cashless = "безнал" in pay_method.lower() or "invoice" in pay_method.lower()
    to_collect = max(0.0, round(total_sum - prepay, 2))
    to_office_manual = card.get("to_office_manual")
    to_office = float(to_office_manual) if isinstance(to_office_manual, (int, float)) else to_collect

    collect_str = "Оплата без нал" if is_cashless else _fmt_rub(to_collect)
    office_str = "Оплата без нал" if is_cashless else _fmt_rub(to_office)
    sal_val = card.get("foreman_salary")
    sal_str = _fmt_rub(sal_val) if isinstance(sal_val, (int, float)) else "—"

    order_no = str(card.get("order_number") or "—")
    title_text = (
        f"МОНТАЖНАЯ КАРТОЧКА БРИГАДИРА — ЗАКАЗ № {order_no} (ПК «МИШКА»)"
        if is_foreman
        else f"МОНТАЖНАЯ КАРТОЧКА ЗАКАЗА № {order_no} — ПК «МИШКА»"
    )

    story = []

    # 1. Top Title Banner
    banner_tbl = Table([[_p(title_text, st_banner)]], colWidths=[186 * mm])
    banner_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), c_dark),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(banner_tbl)
    story.append(Spacer(1, 4 * mm))

    # 2. Header Info + Financial Summary (side by side)
    geo_txt = str(card.get("geopoint") or "").strip()
    geo_maps = str(card.get("yandex_maps_url") or card.get("yandex_navi_url") or "").strip()
    km_raw = card.get("delivery_distance_km")
    km_str = f"{int(round(float(km_raw)))} км" if km_raw else "—"
    if geo_txt and geo_maps:
        geo_markup = (
            f"<b>{escape(geo_txt)}</b> "
            + f'<link href="{escape(geo_maps)}" color="#1D4ED8"><u>[Карта]</u></link>'
        )
        geo_para = Paragraph(geo_markup, st_cell)
    else:
        geo_para = _p(geo_txt or "—", st_cell)

    left_info = [
        [_p("Номер заказа", st_lbl), _p(order_no, st_cell_b)],
        [_p("Дата монтажа", st_lbl), _p(card.get("mounting_date") or "—", st_cell)],
        [_p("Адрес объекта", st_lbl), _p(card.get("address") or "—", st_cell)],
        [_p("Геоточка", st_lbl), geo_para],
        [_p("Клиент", st_lbl), _p(card.get("client_name") or "—", st_cell_b)],
        [_p("Телефон клиента", st_lbl), _p(card.get("client_phone") or "—", st_cell_b)],
        [_p("B2B-партнёр", st_lbl), _p(card.get("partner_name") or "—", st_cell)],
        [_p("Телефон партнёра", st_lbl), _p(card.get("partner_phone") or "—", st_cell)],
        [_p("Бригадир / прим.", st_lbl), _p(card.get("foreman_note") or "—", st_cell)],
    ]
    if is_foreman:
        right_fin = [
            [_p("Способ оплаты", st_lbl), _p("Безнал" if is_cashless else pay_method, st_cell_rb)],
            [_p("Стоимость заказа", st_lbl), _p(_fmt_rub(total_sum), st_tot_g)],
            [_p("Предоплата", st_lbl), _p(_fmt_rub(prepay), st_cell_rb)],
            [_p("Забрать бригадиру", st_lbl), _p(collect_str, st_cell_rb)],
            [_p("Отдать в офис", st_lbl), _p(office_str, st_cell_rb)],
            [_p("Расстояние", st_lbl), _p(km_str, st_cell_rb)],
            [_p("Комментарий", st_lbl), _p("Оплата без нал — уточнить у администратора" if is_cashless else "Передать наличные в офис", st_cell)],
            [_p("", st_lbl), _p("", st_cell)],
            [_p("", st_lbl), _p("", st_cell)],
        ]
    else:
        right_fin = [
            [_p("Способ оплаты", st_lbl), _p("Безнал" if is_cashless else pay_method, st_cell_rb)],
            [_p("За материалы", st_lbl), _p(_fmt_rub(mat_sum), st_cell_r)],
            [_p("За работы", st_lbl), _p(_fmt_rub(wrk_sum), st_cell_r)],
            [_p("Итого по заказу", st_lbl), _p(_fmt_rub(total_sum), st_tot_g)],
            [_p("Предоплата", st_lbl), _p(_fmt_rub(prepay), st_cell_r)],
            [_p("Забрать бригадиру", st_lbl), _p(collect_str, st_cell_rb)],
            [_p("ЗП Бригадира", st_lbl), _p(sal_str, st_cell_r)],
            [_p("Отдать в офис", st_lbl), _p(office_str, st_cell_rb)],
            [_p("Расстояние", st_lbl), _p(km_str, st_cell_r)],
        ]

    combined_header_rows = []
    for l_row, r_row in zip(left_info, right_fin):
        combined_header_rows.append([l_row[0], l_row[1], "", r_row[0], r_row[1]])

    hdr_tbl = Table(combined_header_rows, colWidths=[31 * mm, 76 * mm, 3 * mm, 38 * mm, 38 * mm])
    hdr_style = [
        ("GRID", (0, 0), (1, -1), 0.5, c_border),
        ("GRID", (3, 0), (4, 6 if is_foreman else 8), 0.5, c_border),
        ("BACKGROUND", (0, 0), (0, -1), c_light),
        ("BACKGROUND", (3, 0), (3, 6 if is_foreman else 8), c_light),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    if is_foreman:
        hdr_style.extend([
            ("BACKGROUND", (4, 1), (4, 1), c_green_bg),
            ("BACKGROUND", (4, 3), (4, 4), c_amber_bg),
        ])
    else:
        hdr_style.extend([
            ("BACKGROUND", (4, 3), (4, 3), c_green_bg),
            ("BACKGROUND", (4, 5), (4, 5), c_amber_bg),
            ("BACKGROUND", (4, 7), (4, 7), c_amber_bg),
        ])
    hdr_tbl.setStyle(TableStyle(hdr_style))
    story.append(hdr_tbl)
    story.append(Spacer(1, 5 * mm))

    # 3. Section 1: Materials
    sec1_tbl = Table([[_p("1. МАТЕРИАЛЫ И ОБОРУДОВАНИЕ", st_sec)]], colWidths=[186 * mm])
    sec1_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#1F4E78")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(sec1_tbl)

    if is_foreman:
        mat_rows = [[_p("№", st_th_c), _p("Наименование материала / оборудования", st_th), _p("Ед.", st_th_c), _p("Кол-во", st_th_r), _p("Источник", st_th_c)]]
        for idx, it in enumerate(materials, 1):
            mat_rows.append([
                _p(str(idx), st_cell_c),
                _p(it.get("name", ""), st_cell),
                _p(it.get("unit", "шт."), st_cell_c),
                _p(_fmt_qty(it.get("qty", 0)), st_cell_r),
                _p(it.get("provided_by", "Склад «МИШКА»"), st_cell_c),
            ])
        if not materials:
            mat_rows.append([_p("—", st_cell_c), _p("Материалы не указаны", st_cell), _p("", st_cell_c), _p("", st_cell_r), _p("", st_cell_c)])
        mat_tbl = Table(mat_rows, colWidths=[10 * mm, 114 * mm, 14 * mm, 18 * mm, 30 * mm], repeatRows=1)
    else:
        mat_rows = [[_p("№", st_th_c), _p("Наименование материала / оборудования", st_th), _p("Ед.", st_th_c), _p("Кол-во", st_th_r), _p("Цена, ₽", st_th_r), _p("Сумма, ₽", st_th_r), _p("Источник", st_th_c)]]
        for idx, it in enumerate(materials, 1):
            q = float(it.get("qty", 0))
            pr = float(it.get("price", 0))
            mat_rows.append([
                _p(str(idx), st_cell_c),
                _p(it.get("name", ""), st_cell),
                _p(it.get("unit", "шт."), st_cell_c),
                _p(_fmt_qty(q), st_cell_r),
                _p(_fmt_rub(pr), st_cell_r),
                _p(_fmt_rub(q * pr), st_cell_rb),
                _p(it.get("provided_by", "Склад «МИШКА»"), st_cell_c),
            ])
        if not materials:
            mat_rows.append([_p("—", st_cell_c), _p("Материалы не указаны", st_cell), _p("", st_cell_c), _p("0", st_cell_r), _p("0", st_cell_r), _p("0", st_cell_r), _p("", st_cell_c)])
        mat_rows.append(["", _p("ИТОГО МАТЕРИАЛЫ И ОБОРУДОВАНИЕ:", st_cell_rb), "", "", "", _p(_fmt_rub(mat_sum), st_tot_g), ""])
        mat_tbl = Table(mat_rows, colWidths=[9 * mm, 82 * mm, 12 * mm, 14 * mm, 21 * mm, 24 * mm, 24 * mm], repeatRows=1)

    m_style = [
        ("GRID", (0, 0), (-1, -1), 0.5, c_border),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    for r_i in range(2, len(mat_rows), 2):
        m_style.append(("BACKGROUND", (0, r_i), (-1, r_i), c_zebra))
    if not is_foreman:
        last_r = len(mat_rows) - 1
        m_style.append(("SPAN", (0, last_r), (4, last_r)))
        m_style.append(("BACKGROUND", (0, last_r), (-1, last_r), c_green_bg))
    mat_tbl.setStyle(TableStyle(m_style))
    story.append(mat_tbl)
    story.append(Spacer(1, 5 * mm))

    # 4. Section 2: Works
    sec2_tbl = Table([[_p("2. МОНТАЖНЫЕ, ЗЕМЛЯНЫЕ И СОПУТСТВУЮЩИЕ РАБОТЫ", st_sec)]], colWidths=[186 * mm])
    sec2_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#374151")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(sec2_tbl)

    if is_foreman:
        wrk_rows = [[_p("№", st_th_c), _p("Наименование работы / услуги", st_th), _p("Ед.", st_th_c), _p("Кол-во", st_th_r), _p("Примечание", st_th)]]
        for idx, it in enumerate(works, 1):
            wrk_rows.append([
                _p(str(idx), st_cell_c),
                _p(it.get("name", ""), st_cell),
                _p(it.get("unit", "усл."), st_cell_c),
                _p(_fmt_qty(it.get("qty", 0)), st_cell_r),
                _p(it.get("note", ""), st_cell),
            ])
        if not works:
            wrk_rows.append([_p("—", st_cell_c), _p("Работы не указаны", st_cell), _p("", st_cell_c), _p("", st_cell_r), _p("", st_cell)])
        wrk_tbl = Table(wrk_rows, colWidths=[10 * mm, 114 * mm, 14 * mm, 18 * mm, 30 * mm], repeatRows=1)
    else:
        wrk_rows = [[_p("№", st_th_c), _p("Наименование работы / услуги", st_th), _p("Ед.", st_th_c), _p("Кол-во", st_th_r), _p("Цена, ₽", st_th_r), _p("Сумма, ₽", st_th_r), _p("Примечание", st_th)]]
        for idx, it in enumerate(works, 1):
            q = float(it.get("qty", 0))
            pr = float(it.get("price", 0))
            wrk_rows.append([
                _p(str(idx), st_cell_c),
                _p(it.get("name", ""), st_cell),
                _p(it.get("unit", "усл."), st_cell_c),
                _p(_fmt_qty(q), st_cell_r),
                _p(_fmt_rub(pr), st_cell_r),
                _p(_fmt_rub(q * pr), st_cell_rb),
                _p(it.get("note", ""), st_cell),
            ])
        if not works:
            wrk_rows.append([_p("—", st_cell_c), _p("Работы не указаны", st_cell), _p("", st_cell_c), _p("0", st_cell_r), _p("0", st_cell_r), _p("0", st_cell_r), _p("", st_cell)])
        wrk_rows.append(["", _p("ИТОГО РАБОТЫ:", st_cell_rb), "", "", "", _p(_fmt_rub(wrk_sum), st_tot_g), ""])
        wrk_tbl = Table(wrk_rows, colWidths=[9 * mm, 82 * mm, 12 * mm, 14 * mm, 21 * mm, 24 * mm, 24 * mm], repeatRows=1)

    w_style = [
        ("GRID", (0, 0), (-1, -1), 0.5, c_border),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    for r_i in range(2, len(wrk_rows), 2):
        w_style.append(("BACKGROUND", (0, r_i), (-1, r_i), c_zebra))
    if not is_foreman:
        last_w = len(wrk_rows) - 1
        w_style.append(("SPAN", (0, last_w), (4, last_w)))
        w_style.append(("BACKGROUND", (0, last_w), (-1, last_w), c_green_bg))
    wrk_tbl.setStyle(TableStyle(w_style))
    story.append(wrk_tbl)
    story.append(Spacer(1, 5 * mm))

    # 5. Final Cash / Cashless Summary Banner
    summary_text = (
        "ОПЛАТА БЕЗ НАЛ — уточнить у администратора"
        if is_cashless
        else f"ИТОГО ПО ЗАКАЗУ: {_fmt_rub(total_sum)}   |   ЗАБРАТЬ БРИГАДИРУ: {collect_str}   |   ОТДАТЬ В ОФИС: {office_str}"
    )
    sum_tbl = Table([[_p(summary_text, st_cash)]], colWidths=[186 * mm])
    sum_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), c_amber_bg),
        ("BOX", (0, 0), (-1, -1), 1.0, colors.HexColor("#D97706")),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(sum_tbl)

    doc.build(story)
    return buf.getvalue()
