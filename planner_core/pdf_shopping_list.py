# -*- coding: utf-8 -*-
"""
pdf_shopping_list.py
Polished shopping list PDF:
- Header band
- Two-column flow when long
- Checkbox boxes
- Page numbers and wrapping
"""

from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth

HEADER_BAND_H = 0.45 * inch
ROW_H = 0.28 * inch
COL_GAP = 0.35 * inch

def _inches(theme):
    m = theme.get("page", {}).get("margins_in", {})
    return (
        float(m.get("left", 0.75)) * inch,
        float(m.get("right", 0.75)) * inch,
        float(m.get("top", 0.75)) * inch,
        float(m.get("bottom", 0.75)) * inch,
    )

def _wrap(text, font, size, max_w):
    words = (text or "").split()
    if not words:
        return [""]
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if stringWidth(t, font, size) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def _header_band(c, x_left, page_w, y, theme, title):
    c.setFillColor(HexColor(theme["colors"]["accent"]))
    c.rect(0, y - (HEADER_BAND_H - 0.10 * inch), page_w, HEADER_BAND_H, fill=1, stroke=0)
    tf = theme["fonts"]["title"]
    c.setFont(tf["family"], float(tf.get("size", 20)))
    c.setFillColor(HexColor(theme["colors"]["background"]))
    c.drawString(x_left, y, title)
    return y - (HEADER_BAND_H + 0.15 * inch)

def _page_footer(c, page_w, bottom_in, theme, page_num):
    c.setFont(theme["fonts"]["header"]["family"], float(theme["fonts"]["header"].get("size", 12)) - 2)
    c.setFillColor(HexColor(theme["colors"]["accent"]))
    c.drawRightString(page_w - 0.60 * inch, bottom_in - 0.30 * inch, f"Page {page_num}")

def export_shopping_list_pdf(week_id: str, items: list, output_dir: Path, theme: dict) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / f"shopping_list_{week_id}.pdf"

    page_w, page_h = letter
    left_in, right_in, top_in, bottom_in = _inches(theme)
    x_left = left_in
    usable_w = page_w - left_in - right_in

    # Two columns when enough room
    col_w = (usable_w - COL_GAP) / 2.0
    checkbox_size = 0.14 * inch

    c = canvas.Canvas(str(out_path), pagesize=letter)

    # background
    c.setFillColor(HexColor(theme["colors"]["background"]))
    c.rect(0, 0, page_w, page_h, fill=1, stroke=0)

    # header
    y = page_h - top_in
    y = _header_band(c, x_left, page_w, y, theme, f"Shopping List - {week_id}")

    # fonts
    body_f = theme["fonts"]["body"]["family"]
    body_sz = float(theme["fonts"]["body"].get("size", 11))
    hdr_f = theme["fonts"]["header"]["family"]
    hdr_sz = float(theme["fonts"]["header"].get("size", 12))
    text_color = HexColor(theme["colors"]["text"])
    alt = HexColor(theme["colors"]["row_alt"])

    # simple column state
    page_num = 1
    col = 0  # 0 = left, 1 = right
    col_x = [x_left, x_left + col_w + COL_GAP]
    y_cursor = y

    # section header
    c.setFont(hdr_f, hdr_sz)
    c.setFillColor(HexColor(theme["colors"]["accent"]))
    c.drawString(col_x[col], y_cursor, "Items")
    y_cursor -= 0.22 * inch

    c.setFont(body_f, body_sz)
    c.setFillColor(text_color)

    shade = False
    for entry in items:
        name = str(entry.get("name") or "").strip()
        cnt = int(entry.get("count") or 1)

        # New column or page as needed
        if y_cursor - ROW_H < bottom_in:
            if col == 0:
                # move to right column
                col = 1
                y_cursor = y
                c.setFont(hdr_f, hdr_sz)
                c.setFillColor(HexColor(theme["colors"]["accent"]))
                c.drawString(col_x[col], y_cursor, "Items")
                y_cursor -= 0.22 * inch
                c.setFont(body_f, body_sz)
                c.setFillColor(text_color)
            else:
                # new page
                _page_footer(c, page_w, bottom_in, theme, page_num)
                c.showPage()
                page_num += 1

                # repaint bg
                c.setFillColor(HexColor(theme["colors"]["background"]))
                c.rect(0, 0, page_w, page_h, fill=1, stroke=0)

                # reset to left column on new page
                col = 0
                y = page_h - top_in
                y = _header_band(c, x_left, page_w, y, theme, f"Shopping List - {week_id}")
                y_cursor = y

                c.setFont(hdr_f, hdr_sz)
                c.setFillColor(HexColor(theme["colors"]["accent"]))
                c.drawString(col_x[col], y_cursor, "Items")
                y_cursor -= 0.22 * inch
                c.setFont(body_f, body_sz)
                c.setFillColor(text_color)
                shade = False

        # band
        if shade:
            c.setFillColor(alt)
            c.rect(col_x[col] - 0.06 * inch, y_cursor - ROW_H + 0.04 * inch, col_w, ROW_H, fill=1, stroke=0)
        c.setFillColor(text_color)

        # checkbox
        c.rect(col_x[col], y_cursor - checkbox_size + 0.02 * inch, checkbox_size, checkbox_size, fill=0, stroke=1)

        # line content
        name_w = col_w - checkbox_size - 0.40 * inch
        line = f"{name}  x{cnt}" if cnt > 1 else name
        # single-line wrap to avoid overflow
        lines = _wrap(line, body_f, body_sz, name_w)
        c.drawString(col_x[col] + checkbox_size + 0.10 * inch, y_cursor - 0.10 * inch, lines[0])

        y_cursor -= ROW_H
        shade = not shade

    _page_footer(c, page_w, bottom_in, theme, page_num)
    c.showPage()
    c.save()
    return out_path
