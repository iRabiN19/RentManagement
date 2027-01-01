"""Receipt PDF builder: A4, embedded Devanagari font, HarfBuzz shaping."""

from __future__ import annotations

from decimal import Decimal
from io import BytesIO
from typing import Any

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas

from app.pdf.fonts import FONT_NAME, register_font
from rentcore.money import format_money

NE: dict[str, str] = {
    "title": "भाडा रसिद",
    "receipt_no": "रसिद नम्बर",
    "date_line": "मिति: {bs} (वि.सं.) / {ad} (ई.सं.)",
    "landlord": "घरबेटी",
    "address": "ठेगाना",
    "phone": "फोन",
    "tenant": "भाडावाल",
    "property_unit": "सम्पत्ति / युनिट",
    "month": "महिना",
    "rent": "भाडा",
    "electricity": "बिजुली महसुल",
    "water": "पानी महसुल",
    "waste": "फोहोर महसुल",
    "opening": "सुरुको बाँकी",
    "advance": "अग्रिम जम्मा",
    "discount": "छुट",
    "paid_now": "यस रसिदमा तिरेको",
    "balance": "बाँकी रकम",
    "total": "जम्मा भुक्तानी",
    "method": "भुक्तानी विधि",
    "cash": "नगद",
    "received_by": "रकम बुझ्ने",
    "note": "टिप्पणी",
    "reading_pending": "मिटर रिडिङ बाँकी",
    "units": "युनिट",
    "duplicate": "प्रतिलिपि / DUPLICATE",
}

EN: dict[str, str] = {
    "title": "RENT RECEIPT",
    "receipt_no": "Receipt No",
    "date_line": "Date: {bs} (BS) / {ad} (AD)",
    "landlord": "Landlord",
    "address": "Address",
    "phone": "Phone",
    "tenant": "Tenant",
    "property_unit": "Property / Unit",
    "month": "Month",
    "rent": "Rent",
    "electricity": "Electricity",
    "water": "Water",
    "waste": "Waste",
    "opening": "Opening balance",
    "advance": "Advance credit applied",
    "discount": "Discount",
    "paid_now": "Paid now",
    "balance": "Balance",
    "total": "Total paid",
    "method": "Method",
    "cash": "Cash",
    "received_by": "Received by",
    "note": "Note",
    "reading_pending": "reading pending",
    "units": "units",
    "duplicate": "प्रतिलिपि / DUPLICATE",
}


def receipt_labels(lang: str = "ne") -> dict[str, str]:
    """Return the receipt text dictionary for the requested language."""
    return dict(NE if lang == "ne" else EN)


def _money(value: Any, lang: str) -> str:
    return format_money(Decimal(str(value)), lang)


def build_receipt_pdf(context: dict[str, Any], duplicate: bool = False) -> bytes:
    """Build receipt PDF bytes from the context returned by receipt_context()."""
    lang = context.get("lang", "ne")
    labels = receipt_labels(lang)
    register_font()

    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    left = 18 * mm
    right = width - 18 * mm
    max_width = right - left
    y = height - 20 * mm
    text_color = HexColor("#111111")
    muted = HexColor("#555555")

    def draw(value: Any, x: float, y_pos: float, size: float = 10, align: str = "left", color=text_color) -> None:
        c.setFillColor(color)
        c.setFont(FONT_NAME, size)
        text = str(value)
        if align == "center":
            c.drawCentredString(x, y_pos, text, shaping=True)
        elif align == "right":
            c.drawRightString(x, y_pos, text, shaping=True)
        else:
            c.drawString(x, y_pos, text, shaping=True)

    def wrap(value: Any, size: float, width_limit: float) -> list[str]:
        words = str(value).split()
        if not words:
            return [""]
        lines: list[str] = []
        current = words[0]
        for word in words[1:]:
            candidate = f"{current} {word}"
            if pdfmetrics.stringWidth(candidate, FONT_NAME, size) <= width_limit:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
        return lines

    def draw_wrapped(value: Any, size: float = 10, indent: float = 0) -> None:
        nonlocal y
        for line in wrap(value, size, max_width - indent):
            ensure(size + 4)
            draw(line, left + indent, y, size=size)
            y -= size + 4

    def ensure(space: float) -> None:
        nonlocal y
        if y - space < 15 * mm:
            c.showPage()
            y = height - 20 * mm
            draw(f"{labels['receipt_no']}: {context.get('receipt_no') or '-'}", left, y)
            y -= 18

    draw(labels["title"], width / 2, y, size=20, align="center")
    y -= 20
    if duplicate:
        draw(labels["duplicate"], width / 2, y, size=11, align="center", color=muted)
        y -= 15
    if context.get("is_void"):
        draw("VOID (अमान्य)", width / 2, y, size=12, align="center", color=HexColor("#b00020"))
        y -= 15
    draw(f"{labels['receipt_no']}: {context.get('receipt_no') or '-'}", width / 2, y, size=11, align="center")
    y -= 16
    draw(
        labels["date_line"].format(
            bs=context.get("date_bs") or "-",
            ad=context.get("date_ad") or "-",
        ),
        width / 2,
        y,
        size=10,
        align="center",
    )
    y -= 12
    c.setStrokeColor(HexColor("#cccccc"))
    c.line(left, y, right, y)
    y -= 18

    landlord = context.get("landlord") or {}
    if landlord.get("name"):
        draw_wrapped(f"{labels['landlord']}: {landlord['name']}")
    if landlord.get("address"):
        draw_wrapped(f"{labels['address']}: {landlord['address']}")
    if landlord.get("phone"):
        draw_wrapped(f"{labels['phone']}: {landlord['phone']}")
    y -= 2
    draw_wrapped(f"{labels['tenant']}: {context.get('tenant_name') or '-'}")
    draw_wrapped(
        f"{labels['property_unit']}: {context.get('property_name') or '-'} / "
        f"{context.get('unit_label') or '-'}"
    )
    y -= 4
    c.setStrokeColor(HexColor("#cccccc"))
    c.line(left, y, right, y)
    y -= 18

    def detail_row(label: str, amount: str, indent: float = 12) -> None:
        nonlocal y
        ensure(15)
        draw(f"{label}: {amount}", left + indent, y, size=9.5)
        y -= 13

    for line in context.get("lines", []):
        ensure(110)
        draw(f"{labels['month']}: {line['month_label']}", left, y, size=11)
        y -= 15
        detail_row(labels["rent"], _money(line["rent_amount"], lang))
        electricity_amount = Decimal(str(line.get("electricity_amount") or "0"))
        if line.get("electricity_enabled") or electricity_amount != 0:
            if line.get("reading_pending"):
                label_text = f"{labels['electricity']} ({labels['reading_pending']})"
            elif line.get("units_used") is not None and line.get("rate_per_unit") is not None:
                label_text = (
                    f"{labels['electricity']} ({line['units_used']} {labels['units']} × "
                    f"{_money(line['rate_per_unit'], lang)})"
                )
            else:
                label_text = labels["electricity"]
            detail_row(label_text, _money(electricity_amount, lang))
        water_amount = Decimal(str(line.get("water_amount") or "0"))
        if line.get("water_enabled") or water_amount != 0:
            detail_row(labels["water"], _money(water_amount, lang))
        waste_amount = Decimal(str(line.get("waste_amount") or "0"))
        if line.get("waste_enabled") or waste_amount != 0:
            detail_row(labels["waste"], _money(waste_amount, lang))
        opening = Decimal(str(line.get("opening_applied") or "0"))
        if opening != 0:
            if opening < 0:
                detail_row(labels["advance"], _money(abs(opening), lang))
            else:
                detail_row(labels["opening"], _money(opening, lang))
        discounts = Decimal(str(line.get("discounts_total") or "0"))
        if discounts > 0:
            detail_row(labels["discount"], _money(discounts, lang))
        detail_row(labels["paid_now"], _money(line["paid_on_this_receipt"], lang))
        detail_row(labels["balance"], _money(line["balance_after"], lang))
        y -= 6

    ensure(80)
    c.setStrokeColor(HexColor("#cccccc"))
    c.line(left, y, right, y)
    y -= 18
    draw(f"{labels['total']}: {_money(context.get('total_amount') or '0', lang)}", left, y, size=13)
    y -= 18
    draw(f"{labels['method']}: {labels['cash']}", left, y)
    y -= 14
    draw(f"{labels['received_by']}: {context.get('received_by_name') or '-'}", left, y)
    y -= 14
    if context.get("note"):
        draw_wrapped(f"{labels['note']}: {context['note']}", size=9.5)

    if context.get("is_void"):
        c.saveState()
        c.translate(width / 2, height / 2)
        c.rotate(35)
        c.setFillColor(HexColor("#e3b5b5"))
        c.setFont(FONT_NAME, 64)
        c.drawCentredString(0, -20, "VOID (अमान्य)", shaping=True)
        c.restoreState()

    c.showPage()
    c.save()
    return buffer.getvalue()
