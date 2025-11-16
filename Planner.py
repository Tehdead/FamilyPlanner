# -*- coding: utf-8 -*-
#!/usr/bin/env python3
"""
FamilyPlanner v2 - Core CLI
Author: Tehdead & Aurion
"""

import sys, os, yaml, logging
from datetime import datetime
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.traceback import install
from planner_core.pdf_generator import export_week_plan_pdf
from planner_core.shopping_list import build_shopping_list
from planner_core.pdf_shopping_list import export_shopping_list_pdf
from planner_core.theme_manager import load_theme
from planner_core.font_installer import ensure_theme_fonts

install(show_locals=True)
console = Console()

ROOT_DIR = Path(__file__).parent.resolve()
CONFIG_FILE = ROOT_DIR / "config.yaml"
VERSION = "2.0.0"

# defaults (ASCII only)
DEFAULTS = {
    "logging": {"level": "INFO", "timestamped": True, "retention": 10},
    "paths": {"data_dir": "data", "themes_dir": "themes", "output_dir": "output"},
}
CFG = {}

def load_config():
    """Load config.yaml if present; otherwise use DEFAULTS."""
    CFG.clear()
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
            if isinstance(data, dict):
                CFG.update(data)
            else:
                console.print("[yellow]config.yaml must be a mapping; using defaults.[/yellow]")
                CFG.update(DEFAULTS)
        except Exception as e:
            console.print(f"[red]Bad config.yaml:[/red] {e}")
            CFG.update(DEFAULTS)
    else:
        CFG.update(DEFAULTS)

def get_cfg(section, key, fallback=None):
    """Get CFG[section][key] with DEFAULTS fallback."""
    return (
        (CFG.get(section) or {}).get(key) or
        (DEFAULTS.get(section) or {}).get(key) or
        fallback
    )

def setup_logging():
    """Create timestamped or static log file and attach console logging."""
    level = str(get_cfg("logging", "level", "INFO")).upper()
    timestamped = bool(get_cfg("logging", "timestamped", True))
    retention = int(get_cfg("logging", "retention", 10))

    out_dir = Path(get_cfg("paths", "output_dir", "output")).resolve()
    log_dir = out_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    if timestamped:
        ts = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        log_file = log_dir / f"FamilyPlanner_{ts}.log"
    else:
        log_file = log_dir / "FamilyPlanner.log"

    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%Y-%m-%d %H:%M:%S")
    logger = logging.getLogger("FamilyPlanner")
    logger.setLevel(getattr(logging, level, logging.INFO))
    logger.handlers.clear()

    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setFormatter(fmt)
    fh.setLevel(logging.DEBUG)
    logger.addHandler(fh)

    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(fmt)
    ch.setLevel(logging.INFO)
    logger.addHandler(ch)

    logger.info("=== FamilyPlanner %s start ===", VERSION)
    rotate_logs(log_dir, retention, logger)
    return logger

def rotate_logs(log_dir: Path, keep: int, logger):
    """Keep only most recent N timestamped logs."""
    try:
        logs = sorted(log_dir.glob("FamilyPlanner_*.log"), key=os.path.getmtime, reverse=True)
        for old in logs[keep:]:
            try:
                old.unlink()
                logger.debug("Deleted old log %s", old.name)
            except Exception as e:
                logger.warning("Cannot delete %s: %s", old.name, e)
    except Exception as e:
        logger.warning("Log rotation problem: %s", e)

def safe_exit(msg, code=1):
    logger.error(msg)
    console.print(f"[bold red]ERROR:[/bold red] {msg}")
    sys.exit(code)

def load_yaml(path: Path):
    """Load YAML safely and report errors with file context."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        return data if isinstance(data, dict) else {}
    except yaml.YAMLError as e:
        safe_exit(f"YAML error in {path}: {e}")
    except Exception as e:
        safe_exit(f"Failed reading {path}: {e}")

def _load_and_prepare_theme(theme_name: str) -> dict:
    theme_dir = Path(get_cfg("paths", "themes_dir", "themes"))
    assets_font_dir = Path("assets") / "fonts"
    theme = load_theme(theme_name, theme_dir)
    theme = ensure_theme_fonts(theme, assets_font_dir)
    return theme

def generate_shopping_list(week_id: str):
    """
    Build a deduped shopping list from the week's recipes and optionally render a PDF.
    Usage:
      python planner.py list week 2025-W45 --pdf --theme Classic
    """
    data_dir = Path(get_cfg("paths", "data_dir", "data"))
    output_dir = Path(get_cfg("paths", "output_dir", "output"))
    recipes_dir = data_dir / "recipes"
    week_file = data_dir / "weeks" / f"{week_id}.yaml"

    make_pdf = "--pdf" in sys.argv
    # Optional: --theme Classic
    if "--theme" in sys.argv:
        try:
            t_idx = sys.argv.index("--theme")
            theme_name = sys.argv[t_idx + 1]
        except Exception:
            theme_name = "Classic"
    else:
        theme_name = "Classic"

    if not week_file.exists():
        safe_exit(f"Week file not found: {week_file}")

    week = load_yaml(week_file)
    result = build_shopping_list(week, recipes_dir)

    # Console output
    console.print(Panel.fit(f"[bold cyan]Shopping List - {week_id}[/bold cyan]", border_style="blue"))
    if result["missing_recipes"]:
        console.print(f"[yellow]Missing recipes (skipped):[/yellow] {', '.join(result['missing_recipes'])}")

    from rich.table import Table
    t = Table(title=None)
    t.add_column("Item", style="white")
    t.add_column("Count", justify="right")
    for row in result["items"]:
        t.add_row(row["name"], str(row["count"]))
    console.print(t)

    logger.info("Built shopping list for %s. Items=%d MissingRecipes=%d",
                week_id, len(result["items"]), len(result["missing_recipes"]))

    # PDF
    if make_pdf:
        try:
            theme = _load_and_prepare_theme(theme_name)
            out_pdf = export_shopping_list_pdf(week_id, result["items"], output_dir, theme)
            console.print(f"[green]✓ Shopping list PDF saved:[/green] {out_pdf}")
            logger.info("Shopping list PDF written to %s", out_pdf)
        except Exception as e:
            logger.exception("Failed to create shopping list PDF")
            safe_exit(f"Shopping list PDF generation failed: {e}")


def generate_week(week_id):
    """Print weekly plan table; when --pdf flag is present, also write a themed PDF."""
    make_pdf = "--pdf" in sys.argv
    # Optional theme flag: --theme Classic
    if "--theme" in sys.argv:
        try:
            t_idx = sys.argv.index("--theme")
            theme_name = sys.argv[t_idx + 1]
        except Exception:
            theme_name = "Classic"
    else:
        theme_name = "Classic"

    data_dir = Path(get_cfg("paths", "data_dir", "data"))
    output_dir = Path(get_cfg("paths", "output_dir", "output"))
    week_file = data_dir / "weeks" / f"{week_id}.yaml"

    if not week_file.exists():
        safe_exit(f"Week file not found: {week_file}")
    week = load_yaml(week_file)

    # Console view (unchanged)
    table = Table(title=f"Weekly Plan - {week_id}")
    table.add_column("Day", style="yellow", no_wrap=True)
    table.add_column("Main")
    table.add_column("Dessert", style="magenta")
    for day, info in week.items():
        if str(day).lower() == "week":
            continue
        if isinstance(info, dict):
            main = info.get("main", "") or "-"
            dessert = info.get("dessert", "") or "-"
            table.add_row(str(day).capitalize(), main, dessert)

    console.print(Panel.fit(f"[bold cyan]Family Plan - {week_id}[/bold cyan]", border_style="blue"))
    console.print(table)
    logger.info("Generated week %s (console)", week_id)

    # Themed PDF
    if make_pdf:
        try:
            theme = _load_and_prepare_theme(theme_name)
            out_pdf = export_week_plan_pdf(week_id, week, output_dir, theme)
            console.print(f"[green]✓ PDF saved:[/green] {out_pdf}")
            logger.info("PDF written to %s", out_pdf)
        except Exception as e:
            logger.exception("Failed to create PDF")
            safe_exit(f"PDF generation failed: {e}")

def validate_week(week_id):
    """Ensure referenced recipes exist for the given week."""
    data_dir = Path(get_cfg("paths", "data_dir", "data"))
    week_file = data_dir / "weeks" / f"{week_id}.yaml"
    if not week_file.exists():
        safe_exit(f"Week file not found: {week_file}")

    week = load_yaml(week_file)
    missing = []
    for day, info in week.items():
        if str(day).lower() == "week":
            continue
        if isinstance(info, dict) and info.get("main"):
            r = data_dir / "recipes" / f"{info['main']}.yaml"
            if not r.exists():
                missing.append(info["main"])
    if missing:
        console.print(f"[red]Missing recipes:[/red] {', '.join(sorted(set(missing)))}")
        safe_exit("Validation failed.")
    console.print("[green]All recipe references found.[/green]")
    logger.info("Validated week %s", week_id)

def main():
    global logger
    load_config()
    logger = setup_logging()

    if len(sys.argv) < 3:
        console.print(Panel.fit(
            "Usage:\n  python planner.py generate week <id>\n  python planner.py validate week <id>",
            border_style="bright_blue"
        ))
        sys.exit(0)

    cmd = sys.argv[1].lower()
    target = sys.argv[2].lower()
    week_id = sys.argv[3] if len(sys.argv) > 3 else None
    if not week_id:
        safe_exit("Missing week id (e.g. 2025-W45)")

    if cmd == "generate" and target == "week":
        generate_week(week_id)
    elif cmd == "validate" and target == "week":
        validate_week(week_id)
    elif cmd == "list" and target == "week":
        generate_shopping_list(week_id)
    else:
        safe_exit("Invalid command.")


if __name__ == "__main__":
    main()
