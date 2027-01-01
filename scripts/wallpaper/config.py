"""Single source of truth for wallpaper paths and constants."""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

WALLPAPER_DIR = Path(
    os.environ.get("WALLPAPER_DIR") or "~/Pictures/Wallpapers"
).expanduser()
SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
THUMB_WIDTH = 480

STATE_DIR = (
    Path(os.environ.get("XDG_STATE_HOME") or "~/.local/state").expanduser()
    / "wallpaper"
)
CURRENT_FILE = STATE_DIR / "current"

CACHE_DIR = (
    Path(os.environ.get("XDG_CACHE_HOME") or "~/.cache").expanduser()
    / "wallpaper"
)
THUMBS_DIR = CACHE_DIR / "thumbs"
PALETTE_FILE = CACHE_DIR / "palette.json"
HYPR_COLORS_FILE = CACHE_DIR / "colors.lua"
HYPRLOCK_COLORS_FILE = CACHE_DIR / "hyprlock-colors.conf"

WAYBAR_COLORS_FILE = Path.home() / ".config/waybar/colors.css"
KITTY_COLORS_FILE = Path.home() / ".config/kitty/colors.conf"
PRESETS_FILE = Path(__file__).resolve().parent / "presets.json"


def list_wallpapers() -> list[Path]:
    """Return sorted regular image files directly inside WALLPAPER_DIR (flat)."""
    if not WALLPAPER_DIR.is_dir():
        return []
    walls: list[Path] = []
    with os.scandir(WALLPAPER_DIR) as it:
        for entry in it:
            try:
                if not entry.is_file():
                    continue
            except OSError:
                continue
            p = Path(entry.path)
            if p.suffix.lower() in SUPPORTED_EXTS:
                walls.append(p)
    walls.sort(key=lambda p: p.name.lower())
    return walls


def read_current() -> str:
    """Return the active wallpaper path from state, or empty string."""
    try:
        return CURRENT_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def write_current(path: Path) -> None:
    """Atomically persist the resolved active wallpaper path."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    target = str(path.resolve()) + "\n"
    fd, tmp_name = tempfile.mkstemp(dir=STATE_DIR, prefix=".current.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(target)
        os.replace(tmp_name, CURRENT_FILE)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
