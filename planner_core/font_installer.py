# -*- coding: utf-8 -*-
"""
font_installer.py
ReportLab font registration from TTF files, with safe fallbacks.
"""

from pathlib import Path
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

def try_register_ttf(name: str, ttf_path: Path) -> bool:
    try:
        if ttf_path and ttf_path.exists():
            pdfmetrics.registerFont(TTFont(name, str(ttf_path)))
            return True
    except Exception:
        pass
    return False

def ensure_theme_fonts(theme: dict, assets_font_dir: Path) -> dict:
    """
    Attempt to register theme fonts from assets/fonts. If missing, keep Helvetica variants.
    Theme may optionally include:
      fonts:
        title:  {family: "DejaVuSans-Bold", file: "DejaVuSans-Bold.ttf", size: 20}
        header: {family: "DejaVuSans-Bold", file: "DejaVuSans-Bold.ttf", size: 12}
        body:   {family: "DejaVuSans",      file: "DejaVuSans.ttf",       size: 11}
    """
    fonts = theme.get("fonts", {})
    for key in ("title", "header", "body"):
        spec = fonts.get(key, {})
        fam = spec.get("family") or ("Helvetica-Bold" if key != "body" else "Helvetica")
        file = spec.get("file")  # optional
        if file:
            ttf = assets_font_dir / file
            ok = try_register_ttf(fam, ttf)
            if not ok:
                # fallback remains Helvetica variants
                fam = "Helvetica-Bold" if key != "body" else "Helvetica"
        spec["family"] = fam
        fonts[key] = spec
    theme["fonts"] = fonts
    return theme

