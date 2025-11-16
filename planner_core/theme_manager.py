# -*- coding: utf-8 -*-
"""
theme_manager.py
Loads a theme (YAML) and resolves fonts/colors with safe fallbacks.
"""

from pathlib import Path
import yaml

DEFAULT_THEME = {
    "name": "Classic",
    "fonts": {
        # Logical names the app uses; actual font names will be resolved/registered
        "title": {"family": "Helvetica-Bold", "size": 20},
        "header": {"family": "Helvetica-Bold", "size": 12},
        "body": {"family": "Helvetica", "size": 11},
    },
    "colors": {
        "background": "#FFFFFF",
        "text": "#000000",
        "accent": "#1F4B99",
        "row_alt": "#F3F6FC"
    },
    "page": {
        "margins_in": {"top": 0.75, "right": 0.75, "bottom": 0.75, "left": 0.75}
    }
}

def _load_yaml(path: Path) -> dict:
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data if isinstance(data, dict) else {}

def _merge(a: dict, b: dict) -> dict:
    # shallow-deep merge for 2 levels (enough for our theme structure)
    out = {**a}
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = {**out[k], **v}
        else:
            out[k] = v
    return out

def load_theme(theme_name: str, theme_dir: Path) -> dict:
    """
    Loads themes/<name>.yaml if present, merges with defaults.
    """
    theme_path = theme_dir / f"{theme_name}.yaml"
    file_theme = _load_yaml(theme_path)
    theme = _merge(DEFAULT_THEME, file_theme)
    theme["__path"] = str(theme_path)
    return theme

