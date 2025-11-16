# -*- coding: utf-8 -*-
"""
pdf_generator.py
Landscape Weekly Planner with gray dividers and header icons.
Author: Tehdead & Aurion
"""

from pathlib import Path
from reportlab.lib.pagesizes import landscape, letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import pathobject

_emoji_path = Path("assets/fonts/NotoEmoji-Regular.ttf")
if _emoji_path.exists():
    try:
        pdfmetrics.registerFont(TTFont("Emoji", str(_emoji_path)))
    except Exception:
        pass  # keep going without emoji

# --- Layout constants ---------------------------------------------------------
PAGE_SIZE = landscape(letter)
ROW_HEIGHT = 0.45 * inch
HEADER_HEIGHT = 0.8 * inch
LEFT_MARGIN = 0.5 * inch
RIGHT_MARGIN = 0.5 * inch
TOP_MARGIN = 0.5 * inch
BOTTOM_MARGIN = 0.5 * inch

DAY_COL_W  = 1.50 * inch
MAIN_COL_W = 3.90 * inch
SIDE_COL_W = 2.10 * inch
DES_COL_W  = 2.00 * inch

# --- Colors ------------------------------------------------------------------
CLR_BG = HexColor("#F7F9FB")
CLR_HEADER = HexColor("#5B88B4")
CLR_TEXT = HexColor("#000000")
CLR_LINE = HexColor("#A7BACC")
CLR_DIVIDER = HexColor("#C5D3E0")
CLR_DAYBOX = HexColor("#7FA3C6")
CLR_ROW_ALT = HexColor("#E8EEF3")

# --- Utility -----------------------------------------------------------------
def _baseline(y_center, font_size):
    return y_center - (font_size * 0.35)

def _center_from_baseline(baseline, font_size):
    """Given a text baseline and font size, return the vertical center (points)."""
    return baseline + (font_size * 0.35)

def _emoji_supported(ch: str, font_name: str) -> bool:
    try:
        f = pdfmetrics.getFont(font_name)
        face = getattr(f, "face", None)
        cw = getattr(face, "charWidths", None)
        return isinstance(ch, str) and len(ch) == 1 and cw is not None and ord(ch) in cw
    except Exception:
        return False

def _emoji_font_ready(name="Emoji"):
    try:
        pdfmetrics.getFont(name)
        return True
    except Exception:
        return False

def _draw_emoji_if_ready(c, x, y_baseline, ch, size=16, font_name="Emoji"):
    if ch and _emoji_font_ready(font_name):
        c.setFont(font_name, size)
        c.drawString(x, y_baseline, ch)
        return c.stringWidth(ch, font_name, size)
    return 0.0


def _pick_emoji(candidates, font_name):
    for ch in candidates:
        if _emoji_supported(ch, font_name):
            return ch
    return None

def _draw_emoji_label(c, x, y_baseline, emoji_char, label_text,
                      emoji_font="Emoji", text_font="Helvetica-Bold", size=16, gap=6):
    """Draw an emoji using emoji_font, then label_text using text_font, on one baseline."""
    # emoji
    if emoji_char:
        c.setFont(emoji_font, size)
        c.drawString(x, y_baseline, emoji_char)
        x += c.stringWidth(emoji_char, emoji_font, size) + gap
    # label
    c.setFont(text_font, size)
    c.drawString(x, y_baseline, label_text)

# --- Icon drawing (vector, filled, ReportLab-safe) ----------------------------

def _draw_main_icon(c, x_left, y_center, size=14):
    """
    True minimalist fork & knife icon centered on y_center.
    Simple, recognizable outline (no alien hieroglyphs this time).
    """
    h = float(size)
    x = float(x_left)
    y = float(y_center - h / 2.0)
    stroke = HexColor("#58799D")

    c.setStrokeColor(stroke)
    c.setFillColor(stroke)
    c.setLineWidth(1.4)

    # Fork dimensions
    fork_height = h
    fork_width = h * 0.10
    gap = fork_width * 2.5

    # Fork handle
    fork_x = x
    fork_y = y
    c.roundRect(fork_x, fork_y, fork_width, fork_height, 1.5, fill=1, stroke=0)

    # Fork prongs
    tine_count = 4
    tine_w = fork_width * 0.6
    tine_gap = tine_w * 0.3
    tine_y = fork_y + fork_height * 0.65
    for i in range(tine_count):
        tx = fork_x - ((tine_count - 1) * (tine_w + tine_gap)) / 2.0 + i * (tine_w + tine_gap)
        c.rect(tx, tine_y, tine_w, fork_height * 0.30, fill=1, stroke=0)

    # Knife dimensions
    knife_height = h
    knife_width = fork_width * 0.8
    knife_x = fork_x + gap
    knife_y = y

    # Knife handle
    c.roundRect(knife_x, knife_y, knife_width, knife_height * 0.65, 1.5, fill=1, stroke=0)

    # Knife blade (curved)
    p = c.beginPath()
    p.moveTo(knife_x + knife_width, knife_y + knife_height * 0.65)
    p.curveTo(
        knife_x + knife_width * 1.3, knife_y + knife_height * 0.70,
        knife_x + knife_width * 1.3, knife_y + knife_height * 0.95,
        knife_x + knife_width, knife_y + knife_height
    )
    p.close()
    c.drawPath(p, fill=1, stroke=0)


def _draw_dessert_icon(c, x_left, y_center, size=14):
    """
    Cupcake icon centered on y_center.
    Base: trapezoid; Frosting: dome; Cherry: circle.
    """
    h = float(size)
    w = h * 0.95
    x = float(x_left)
    y = float(y_center - h / 2.0)

    stroke = HexColor("#58799D")
    fill = HexColor("#6C8BAF")
    c.setLineWidth(1.2)

    # Base (trapezoid)
    p = c.beginPath()
    p.moveTo(x + w * 0.05, y + h * 0.40)
    p.lineTo(x + w * 0.95, y + h * 0.40)
    p.lineTo(x + w * 0.80, y)
    p.lineTo(x + w * 0.20, y)
    p.close()
    c.setStrokeColor(stroke)
    c.setFillColor(fill)
    c.drawPath(p, fill=1, stroke=1)

    # Frosting dome
    p2 = c.beginPath()
    p2.moveTo(x + w * 0.10, y + h * 0.40)
    p2.curveTo(
        x + w * 0.10, y + h * 0.75,
        x + w * 0.90, y + h * 0.75,
        x + w * 0.90, y + h * 0.40,
    )
    p2.close()
    c.setFillColor(HexColor("#8FA8C4"))
    c.drawPath(p2, fill=1, stroke=0)

    # Cherry
    c.setFillColor(stroke)
    r = h * 0.08
    cx = x + w * 0.52
    cy = y + h * 0.78
    c.circle(cx, cy, r, fill=1, stroke=0)

# --- Header ------------------------------------------------------------------
def _draw_header(c, title, page_w, y_top):
    c.setFillColor(CLR_HEADER)
    c.rect(0, y_top - HEADER_HEIGHT, page_w, HEADER_HEIGHT, fill=1, stroke=0)
    f_size = 22
    y_center = y_top - HEADER_HEIGHT / 2.0
    y_base = _baseline(y_center, f_size)
    c.setFont("Helvetica-Bold", f_size)
    c.setFillColor(HexColor("#FFFFFF"))
    text_w = c.stringWidth(title, "Helvetica-Bold", f_size)
    c.drawString((page_w - text_w) / 2.0, y_base, title)
    return y_top - HEADER_HEIGHT - 0.2 * inch

# --- Table header -------------------------------------------------------------
def _draw_table_header(c, x_left, y_baseline, page_w):
    """
    Centered column headers with emoji (if font ready) and text labels.
    Columns: Day | Main | Sides | Dessert
    """
    label_size = 16
    gap = 6  # space between emoji and word

    # Column center anchors (slight left nudge for optical balance)
    center_day  = x_left + (DAY_COL_W / 2.0) - 6
    center_main = x_left + DAY_COL_W + (MAIN_COL_W / 2.0) - 6
    center_side = x_left + DAY_COL_W + MAIN_COL_W + (SIDE_COL_W / 2.0) - 6
    center_des  = x_left + DAY_COL_W + MAIN_COL_W + SIDE_COL_W + (DES_COL_W / 2.0) - 6

    c.setFillColor(CLR_TEXT)
    c.setFont("Helvetica-Bold", label_size)

    def draw_centered_label(center_x, y, emoji_char, text):
        ew = c.stringWidth(emoji_char, "Emoji", label_size) if emoji_char and _emoji_font_ready() else 0
        tw = c.stringWidth(text, "Helvetica-Bold", label_size)
        total = ew + (gap if ew else 0) + tw
        start_x = center_x - (total / 2.0)

        if emoji_char and _emoji_font_ready():
            c.setFont("Emoji", label_size)
            c.drawString(start_x, y, emoji_char)
            c.setFont("Helvetica-Bold", label_size)
            c.drawString(start_x + ew + gap, y, text)
        else:
            c.setFont("Helvetica-Bold", label_size)
            c.drawString(start_x, y, text)

    # Day (📅), Main (🍴), Sides (🥗/🍚 fallback), Dessert (🍰/🥧/🍮 fallback)
    draw_centered_label(center_day,  y_baseline, "📅", "Day")
    draw_centered_label(center_main, y_baseline, "🍴", "Main")

    side_emoji = None
    if _emoji_font_ready():
        for cand in ("🍚", "🥔", "🍞"):
            if c.stringWidth(cand, "Emoji", label_size) > 0:
                side_emoji = cand
                break
    draw_centered_label(center_side, y_baseline, side_emoji, "Sides")

    des_emoji = None
    if _emoji_font_ready():
        for cand in ("🍰", "🥧", "🍮"):
            if c.stringWidth(cand, "Emoji", label_size) > 0:
                des_emoji = cand
                break
    draw_centered_label(center_des, y_baseline, des_emoji, "Dessert")

    # Divider lines
    c.setStrokeColor(CLR_LINE)
    c.setLineWidth(1)
    c.line(x_left, y_baseline - 0.10 * inch, page_w - RIGHT_MARGIN, y_baseline - 0.10 * inch)

    c.setStrokeColor(CLR_DIVIDER)
    c.setLineWidth(0.8)
    c.line(x_left + DAY_COL_W,                          y_baseline - 0.10 * inch, x_left + DAY_COL_W,                          y_baseline - 6.5 * inch)
    c.line(x_left + DAY_COL_W + MAIN_COL_W,             y_baseline - 0.10 * inch, x_left + DAY_COL_W + MAIN_COL_W,             y_baseline - 6.5 * inch)
    c.line(x_left + DAY_COL_W + MAIN_COL_W + SIDE_COL_W,y_baseline - 0.10 * inch, x_left + DAY_COL_W + MAIN_COL_W + SIDE_COL_W,y_baseline - 6.5 * inch)

    return y_baseline - 0.35 * inch

# --- Row drawing --------------------------------------------------------------
def _draw_day_badge(c, x_left, y_top, text):
    badge_w = DAY_COL_W - 0.25 * inch
    badge_h = 0.30 * inch
    y_center = y_top - (ROW_HEIGHT / 2.0)
    y_bottom = y_center - badge_h / 2.0
    c.setFillColor(CLR_DAYBOX)
    c.roundRect(x_left + 0.1 * inch, y_bottom, badge_w, badge_h, 6, fill=1, stroke=0)
    c.setFont("Helvetica-Bold", 12)
    c.setFillColor(HexColor("#FFFFFF"))
    base = _baseline(y_center, 12)
    c.drawString(x_left + 0.20 * inch, base, text.capitalize())

def _draw_row(c, x_left, y_top, day, main, side, dessert, shade):
    if shade:
        c.setFillColor(CLR_ROW_ALT)
        c.rect(x_left, y_top - ROW_HEIGHT,
               DAY_COL_W + MAIN_COL_W + SIDE_COL_W + DES_COL_W,
               ROW_HEIGHT, fill=1, stroke=0)

    _draw_day_badge(c, x_left, y_top, day)

    c.setFont("Helvetica", 12)
    c.setFillColor(CLR_TEXT)
    y_center = y_top - (ROW_HEIGHT / 2.0)
    base = _baseline(y_center, 12)

    # Main text
    c.drawString(x_left + DAY_COL_W + 0.20 * inch, base, (main or "-"))

    # Sides text
    c.drawString(x_left + DAY_COL_W + MAIN_COL_W + 0.20 * inch, base, (side or "-"))

    # Dessert text
    c.drawString(x_left + DAY_COL_W + MAIN_COL_W + SIDE_COL_W + 0.20 * inch, base, (dessert or "-"))


# --- Footer -------------------------------------------------------------------
def _footer(c, page_w, bottom_y, page_num):
    c.setFont("Helvetica", 10)
    c.setFillColor(CLR_LINE)
    c.drawRightString(page_w - RIGHT_MARGIN, bottom_y - 0.25 * inch, f"Page {page_num}")

# --- Export -------------------------------------------------------------------
def export_week_plan_pdf(week_id: str, week_data: dict, output_dir: Path, theme: dict) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / f"week_{week_id}.pdf"
    page_w, page_h = PAGE_SIZE
    c = canvas.Canvas(str(out_path), pagesize=PAGE_SIZE)

    c.setFillColor(CLR_BG)
    c.rect(0, 0, page_w, page_h, fill=1, stroke=0)
    y = page_h - TOP_MARGIN
    y = _draw_header(c, f"Weekly Plan – {week_id}", page_w, y)
    y -= 0.05 * inch        # shift table header down ≈11 pt
    y = _draw_table_header(c, LEFT_MARGIN, y, page_w)
    y += 0.25 * inch

    page_num = 1
    shade = False

    for day, info in week_data.items():
        if str(day).lower() == "week":
            continue
        if not isinstance(info, dict) or not any(info.values()):
            continue
        if y - ROW_HEIGHT < BOTTOM_MARGIN:
            _footer(c, page_w, BOTTOM_MARGIN, page_num)
            c.showPage()
            page_num += 1
            c.setFillColor(CLR_BG)
            c.rect(0, 0, page_w, page_h, fill=1, stroke=0)
            y = page_h - TOP_MARGIN
            y = _draw_header(c, f"Weekly Plan – {week_id}", page_w, y)
            y = _draw_table_header(c, LEFT_MARGIN, y, page_w)
            shade = False
        main = (info.get("main") or "").strip()
        side = (info.get("side") or info.get("sides") or "").strip()  # supports 'side' or 'sides'
        dessert = (info.get("dessert") or "").strip()
        _draw_row(c, LEFT_MARGIN, y, str(day), main, side, dessert, shade)
        shade = not shade
        y -= ROW_HEIGHT

    _footer(c, page_w, BOTTOM_MARGIN, page_num)
    c.showPage()
    c.save()
    return out_path
