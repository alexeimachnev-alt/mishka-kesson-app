# -*- coding: utf-8 -*-
"""
Генератор QR-кодов заказов для самовывоза и мгновенной проверки на складе ПК «МИШКА».
Использует встроенный в ReportLab QrCodeWidget + renderSVG (без внешних C-зависимостей).
"""
import os
from storage_utils import get_public_base_url
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderSVG


def build_order_pickup_url(order_id: str, base_url: str = "") -> str:
    oid = str(order_id or "").strip()
    root = (str(base_url or "").strip().rstrip("/") or get_public_base_url())
    return f"{root}/app?pickup_order={oid}"


def generate_order_qr_svg(order_id: str, base_url: str = "", size: int = 220) -> str:
    """Возвращает SVG-разметку QR-кода для быстрого открытия карточки заказа на складе."""
    target_url = build_order_pickup_url(order_id, base_url=base_url)
    widget = qr.QrCodeWidget(target_url)
    bounds = widget.getBounds()
    w = max(1.0, float(bounds[2] - bounds[0]))
    h = max(1.0, float(bounds[3] - bounds[1]))
    d = Drawing(size, size, transform=[size / w, 0, 0, size / h, 0, 0])
    d.add(widget)
    raw_svg = renderSVG.drawToString(d)
    # Убираем лишние пробелы/переносы для экономии мобильного LTE-трафика
    compact = " ".join(raw_svg.split())
    return compact
