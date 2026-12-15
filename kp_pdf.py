# -*- coding: utf-8 -*-
"""
Генератор брендированного Коммерческого Предложения (КП) в PDF для конечного заказчика.
Поддерживает «режим монтажника/дилера»: накидывает маржу (% или фиксированную сумму ₽)
и скрывает дилерские/закупочные скидки от конечного клиента.
"""
import datetime
import io
import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

_FONT_REG = "Helvetica"
_FONT_BOLD = "Helvetica-Bold"


def _ensure_cyrillic_fonts():
    global _FONT_REG, _FONT_BOLD
    if _FONT_REG != "Helvetica":
        return
    candidates = [
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
    ]
    for reg_p, bold_p in candidates:
        if os.path.isfile(reg_p):
            try:
                pdfmetrics.registerFont(TTFont("MishkaSans", reg_p))
                _FONT_REG = "MishkaSans"
                if os.path.isfile(bold_p):
                    pdfmetrics.registerFont(TTFont("MishkaSans-Bold", bold_p))
                    _FONT_BOLD = "MishkaSans-Bold"
                else:
                    _FONT_BOLD = "MishkaSans"
                return
            except Exception:
                pass


def _clean_item_name_for_client(name: str) -> str:
    txt = str(name or "")
    for tag in ("[Дилер -40%]", "[Розн.]", "[Добавлен]"):
        txt = txt.replace(tag, "")
    if "(Розн." in txt and "Дилер" in txt:
        txt = txt.split("(Розн.")[0]
    return " ".join(txt.split()).strip()


def apply_installer_margin(items: list, margin_mode: str = "none", margin_value: float = 0.0) -> list:
    mode = str(margin_mode or "none").strip().lower()
    val = float(margin_value or 0.0)
    clean_items = []
    for it in items:
        copy_it = dict(it)
        copy_it["name"] = _clean_item_name_for_client(copy_it.get("name", ""))
        copy_it["price"] = float(copy_it.get("price", 0.0))
        copy_it["qty"] = float(copy_it.get("qty", 1.0))
        clean_items.append(copy_it)

    if mode == "percent" and val != 0.0:
        factor = max(0.0, 1.0 + val / 100.0)
        for it in clean_items:
            it["price"] = round(it["price"] * factor, 2)
    elif mode == "fixed" and val != 0.0:
        base_total = sum(it["price"] * it["qty"] for it in clean_items if it["price"] > 0 and it["qty"] > 0)
        if base_total > 0:
            factor = max(0.0, (base_total + val) / base_total)
            for it in clean_items:
                it["price"] = round(it["price"] * factor, 2)
    return clean_items


def generate_commercial_proposal_pdf(payload: dict) -> bytes:
    _ensure_cyrillic_fonts()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )

    style_title = ParagraphStyle("Title", fontName=_FONT_BOLD, fontSize=16, leading=20, textColor=colors.HexColor("#0F172A"))
    style_sub = ParagraphStyle("Sub", fontName=_FONT_REG, fontSize=9.5, leading=13, textColor=colors.HexColor("#475569"))
    style_h2 = ParagraphStyle("H2", fontName=_FONT_BOLD, fontSize=11, leading=14, textColor=colors.HexColor("#1E293B"))
    style_cell = ParagraphStyle("Cell", fontName=_FONT_REG, fontSize=8.5, leading=11, textColor=colors.HexColor("#0F172A"))
    style_cell_b = ParagraphStyle("CellB", fontName=_FONT_BOLD, fontSize=8.5, leading=11, textColor=colors.HexColor("#0F172A"))

    installer_company = str(payload.get("installer_company") or "ПК «МИШКА» — Инженерные системы").strip()
    installer_name = str(payload.get("installer_name") or "").strip()
    installer_phone = str(payload.get("installer_phone") or "+7 (906) 040-00-43").strip()
    client_name = str(payload.get("client_name") or "Заказчик").strip()
    project_title = str(payload.get("project_title") or "Обустройство автономного водоснабжения из скважины").strip()
    validity_days = int(payload.get("validity_days") or 7)
    date_str = datetime.datetime.now().strftime("%d.%m.%Y")

    raw_items = payload.get("items") or []
    margin_mode = str(payload.get("margin_mode") or "none")
    margin_value = float(payload.get("margin_value") or 0.0)
    items = apply_installer_margin(raw_items, margin_mode=margin_mode, margin_value=margin_value)

    story = []
    header_data = [[
        Paragraph(f"<b>{installer_company}</b><br/><font size='8.5' color='#475569'>Коммерческое предложение № КП-{datetime.datetime.now().strftime('%d%m-%H%M')} от {date_str}</font>", style_title),
        Paragraph(
            f"<b>Исполнитель:</b> {installer_name or installer_company}<br/>"
            f"<b>Телефон:</b> {installer_phone}<br/>"
            f"<b>Срок действия КП:</b> {validity_days} дн.",
            style_sub,
        ),
    ]]
    t_head = Table(header_data, colWidths=[112 * mm, 70 * mm])
    t_head.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F1F5F9")),
        ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#CBD5E1")),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(t_head)
    story.append(Spacer(1, 5 * mm))

    story.append(Paragraph(f"Объект / проект: {project_title}", style_h2))
    story.append(Paragraph(f"Заказчик: <b>{client_name}</b>", style_sub))
    story.append(Spacer(1, 4 * mm))

    table_rows = [[
        Paragraph("<font color='#FFFFFF'><b>№</b></font>", style_cell_b),
        Paragraph("<font color='#FFFFFF'><b>Наименование оборудования / работ</b></font>", style_cell_b),
        Paragraph("<font color='#FFFFFF'><b>Ед.</b></font>", style_cell_b),
        Paragraph("<font color='#FFFFFF'><b>Кол-во</b></font>", style_cell_b),
        Paragraph("<font color='#FFFFFF'><b>Цена, ₽</b></font>", style_cell_b),
        Paragraph("<font color='#FFFFFF'><b>Сумма, ₽</b></font>", style_cell_b),
    ]]

    grand_total = 0.0
    for idx, it in enumerate(items, start=1):
        qty = float(it.get("qty", 1))
        price = float(it.get("price", 0))
        subtotal = round(qty * price, 2)
        grand_total += subtotal
        qty_s = f"{qty:g}"
        table_rows.append([
            Paragraph(str(idx), style_cell),
            Paragraph(str(it.get("name", "Позиция")), style_cell),
            Paragraph(str(it.get("unit", "шт")), style_cell),
            Paragraph(qty_s, style_cell),
            Paragraph(f"{price:,.2f}".replace(",", " "), style_cell),
            Paragraph(f"<b>{subtotal:,.2f}</b>".replace(",", " "), style_cell_b),
        ])

    table_rows.append([
        "",
        Paragraph("<b>ИТОГО ПО СМЕТЕ:</b>", style_cell_b),
        "",
        "",
        "",
        Paragraph(f"<b>{grand_total:,.2f} ₽</b>".replace(",", " "), style_cell_b),
    ])

    t_spec = Table(table_rows, colWidths=[10 * mm, 92 * mm, 14 * mm, 16 * mm, 24 * mm, 26 * mm], repeatRows=1)
    ts = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (2, 1), (3, -1), "CENTER"),
        ("ALIGN", (4, 1), (5, -1), "RIGHT"),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#E2E8F0")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    for r_i in range(2, len(table_rows) - 1, 2):
        ts.append(("BACKGROUND", (0, r_i), (-1, r_i), colors.HexColor("#F8FAFC")))
    t_spec.setStyle(TableStyle(ts))
    story.append(t_spec)
    story.append(Spacer(1, 5 * mm))

    note_txt = str(payload.get("notes") or "В стоимость включена полная комплектация согласно спецификации. Указанные цены на монтажные работы входят в 150 км от склада, далее — 20 ₽ за 1 км. Гарантия на оборудование и монтажные работы предоставляется по акту сдачи-приёмки.").strip()
    story.append(Paragraph(f"<i>Примечание: {note_txt}</i>", style_sub))

    doc.build(story)
    return buf.getvalue()
