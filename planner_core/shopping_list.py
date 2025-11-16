# -*- coding: utf-8 -*-
"""
shopping_list.py
Builds a deduplicated, merged shopping list from a week's recipes.
"""

from pathlib import Path
import yaml

def _load_yaml(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data if isinstance(data, dict) else {}

def _norm(s: str) -> str:
    return " ".join(str(s).strip().lower().split())

def build_shopping_list(week_data: dict, recipes_dir: Path) -> dict:
    """
    Returns a dict like:
      {
        "items": [{"name":"honey","count":2}, {"name":"soy sauce","count":1}, ...],
        "missing_recipes": ["chili", "tacos"]
      }
    Rules (MVP):
      - If a recipe is missing, record it in missing_recipes and skip.
      - If ingredients have qty/item, we only merge by 'item' (name); count++ on duplicates.
      - If ingredients are free-text strings, treat as the item name.
    """
    items = {}
    missing = []

    # find all recipe ids referenced in the week
    for day, info in week_data.items():
        if str(day).lower() == "week":
            continue
        if not isinstance(info, dict):
            continue
        recipe_id = (info.get("main") or "").strip()
        if not recipe_id:
            continue

        recipe_path = recipes_dir / f"{recipe_id}.yaml"
        if not recipe_path.exists():
            missing.append(recipe_id)
            continue

        recipe = _load_yaml(recipe_path)
        ing_list = recipe.get("ingredients", []) or []

        for ing in ing_list:
            # support both mapping and string forms
            if isinstance(ing, dict):
                name = _norm(ing.get("item") or "")
            else:
                name = _norm(str(ing))

            if not name:
                continue
            items[name] = items.get(name, 0) + 1

    # shape result
    result_items = [{"name": k, "count": v} for k, v in sorted(items.items())]
    return {"items": result_items, "missing_recipes": sorted(set(missing))}

