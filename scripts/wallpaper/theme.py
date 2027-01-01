#!/usr/bin/env python3
"""Dynamic theme generator — Material tonal-spot dark palette from wallpaper.

Outputs: hyprland, hyprlock, waybar, kitty, and cache palette.json.
Usage: theme.py /path/to/wallpaper.jpg
       theme.py image /path/to/wallpaper.jpg  (matugen compat)
"""
from __future__ import annotations

import colorsys
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from PIL import Image

import config

REQUIRED_KEYS = (
    "primary",
    "primary_container",
    "secondary",
    "tertiary",
    "surface",
    "surface_container",
    "background",
    "on_surface",
    "surface_variant",
    "outline",
    "error",
)


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return f"#{r:02x}{g:02x}{b:02x}"


def hls_to_hex(h: float, l: float, s: float) -> str:
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return rgb_to_hex(int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))


def hex_to_hls(h: str) -> tuple[float, float, float]:
    r, g, b = hex_to_rgb(h)
    return colorsys.rgb_to_hls(r / 255, g / 255, b / 255)


def hex_stripped(h: str) -> str:
    return h.lstrip("#")


def load_presets() -> dict:
    try:
        return json.loads(config.PRESETS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def extract_dominant(image_path: str | Path, num_colors: int = 6):
    """Return dominant hex and sorted palette list [(count, hex), ...]."""
    try:
        with Image.open(image_path) as src:
            im = src.convert("RGB")
            small = im.resize((200, 200), Image.Resampling.LANCZOS)
            q = small.quantize(colors=num_colors, method=Image.Quantize.MEDIANCUT)
            qrgb = q.convert("RGB")
            colors = qrgb.getcolors(200 * 200)
            if not colors:
                avg = im.resize((1, 1)).getpixel((0, 0))
                return rgb_to_hex(*avg[:3]), []
            colors_sorted = sorted(colors, reverse=True)
            palette = []
            for cnt, col in colors_sorted:
                if isinstance(col, int):
                    r, g, b = q.getpalette()[col * 3 : col * 3 + 3]
                    hexc = rgb_to_hex(r, g, b)
                else:
                    hexc = rgb_to_hex(*col)
                palette.append((cnt, hexc))
            return palette[0][1], palette
    except Exception as e:
        print(f"Invalid image {image_path}: {e}", file=sys.stderr)
        return "#7b68ee", []


def is_grayscale(hexc: str, thresh: float = 0.12) -> bool:
    _, _, s = hex_to_hls(hexc)
    return s < thresh


def relative_luminance(r: int, g: int, b: int) -> float:
    """WCAG relative luminance 0..1."""
    def f(c: int) -> float:
        x = c / 255
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4

    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def top_strip_luminance(image_path: str | Path, strip_frac: float = 0.06) -> float:
    """Average luminance of the top strip where waybar sits (~0 dark, ~1 white)."""
    try:
        with Image.open(image_path) as src:
            im = src.convert("RGB")
            w, h = im.size
            strip = im.crop((0, 0, w, max(1, int(h * strip_frac))))
            strip = strip.resize((64, 4), Image.Resampling.BILINEAR)
            get_data = getattr(strip, "get_flattened_data", None) or strip.getdata
            px = list(get_data())
    except Exception:
        return 0.0
    n = len(px) or 1
    avg = tuple(sum(c[i] for c in px) // n for i in range(3))
    return relative_luminance(*avg)


def pick_bar_fg(image_path: str | Path, pal: dict, thresh: float = 0.5) -> tuple[str, float]:
    """Light wallpaper top -> dark bar text; dark top -> on_surface (light)."""
    try:
        lum = top_strip_luminance(image_path)
    except Exception:
        lum = 0.0
    if lum > thresh:
        return pal.get("background", "#1a1614"), round(lum, 3)
    return pal.get("on_surface", "#e5e0dc"), round(lum, 3)


def generate_palette(dominant_hex: str, palette_list=None) -> dict:
    """Generate full dark tonal-spot palette from dominant hex."""
    h, _, s = hex_to_hls(dominant_hex)
    if is_grayscale(dominant_hex):
        return {
            "primary": "#d0d0d0",
            "primary_container": "#3a3a3a",
            "on_primary": "#0f0f0f",
            "secondary": "#b8b8b8",
            "tertiary": "#a8a8a8",
            "surface": "#161616",
            "surface_container": "#1e1e1e",
            "background": "#0f0f0f",
            "on_surface": "#ececec",
            "surface_variant": "#2c2c2c",
            "outline": "#6e6e6e",
            "error": "#9e9e9e",
            "dominant": dominant_hex,
        }

    s_primary = min(max(s * 1.15, 0.65), 0.85)
    l_primary = 0.75
    hue_deg = h * 360
    if 50 < hue_deg < 150:
        l_primary = 0.72
        s_primary = min(s_primary, 0.70)
    primary = hls_to_hex(h, l_primary, s_primary)
    primary_container = hls_to_hex(h, 0.30, s_primary * 0.52)
    on_primary = hls_to_hex(h, 0.15, 0.30)

    secondary = hls_to_hex((h + 18 / 360) % 1.0, 0.74, s_primary * 0.75)
    tertiary = hls_to_hex((h + 50 / 360) % 1.0, 0.72, s_primary * 0.68)

    surface = hls_to_hex(h, 0.12, 0.14)
    surface_container = hls_to_hex(h, 0.15, 0.13)
    background = hls_to_hex(h, 0.09, 0.13)
    on_surface = hls_to_hex(h, 0.88, 0.15)
    surface_variant = hls_to_hex(h, 0.20, 0.10)
    outline = hls_to_hex(h, 0.45, 0.08)
    error = "#f38ba8"

    if palette_list and len(palette_list) >= 2:
        second_hex = palette_list[1][1]
        h2, _, s2 = hex_to_hls(second_hex)
        hue_diff = min(abs(h - h2), 1 - abs(h - h2)) * 360
        if hue_diff > 22 and s2 > 0.25:
            s2b = min(max(s2 * 1.1, 0.60), 0.82)
            secondary = hls_to_hex(h2, 0.74, s2b * 0.75)
            if len(palette_list) >= 3:
                third_hex = palette_list[2][1]
                h3, _, s3 = hex_to_hls(third_hex)
                if s3 > 0.25:
                    tertiary = hls_to_hex(h3, 0.72, min(max(s3 * 1.0, 0.55), 0.75))

    return {
        "primary": primary,
        "primary_container": primary_container,
        "on_primary": on_primary,
        "secondary": secondary,
        "tertiary": tertiary,
        "surface": surface,
        "surface_container": surface_container,
        "background": background,
        "on_surface": on_surface,
        "surface_variant": surface_variant,
        "outline": outline,
        "error": error,
        "dominant": dominant_hex,
    }


def finalize_palette(image_path: str | Path) -> dict:
    """Return final palette dict, using presets.json if available else algorithmic."""
    base = os.path.basename(str(image_path))
    presets = load_presets()
    if base in presets:
        pal = dict(presets[base])
        pal.setdefault("on_primary", "#1e1e2e")
        if "dominant" not in pal:
            dom, _ = extract_dominant(image_path)
            pal["dominant"] = dom
        missing = [k for k in REQUIRED_KEYS if k not in pal]
        if missing:
            dom, plist = extract_dominant(image_path)
            algo = generate_palette(dom, plist)
            for k in missing:
                pal[k] = algo[k]
    else:
        dom, plist = extract_dominant(image_path)
        pal = generate_palette(dom, plist)

    bar_fg, top_lum = pick_bar_fg(image_path, pal)
    pal["bar_fg"] = bar_fg
    pal["bar_top_lum"] = top_lum
    return pal


def write_hyprland(pal: dict, out_path: Path) -> None:
    content = f"""-- Generated by theme-generator — wall: {pal.get('dominant', '?')} primary {pal['primary']}
hl.config({{
    general = {{
        col = {{
            active_border = {{ colors = {{"rgba({hex_stripped(pal['primary'])}ff)", "rgba({hex_stripped(pal['primary_container'])}ff)"}}, angle = 45 }},
            inactive_border = "rgba({hex_stripped(pal['surface_variant'])}aa)",
        }},
    }},
}})
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")


def write_hyprlock(pal: dict, out_path: Path) -> None:
    r, g, b = hex_to_rgb(pal["primary"])
    rs, gs, bs = hex_to_rgb(pal["surface"])
    ron, gon, bon = hex_to_rgb(pal["on_surface"])
    re, ge, be = hex_to_rgb(pal["error"])
    rt, gt, bt = hex_to_rgb(pal.get("tertiary", pal["primary"]))
    ro, go, bo = hex_to_rgb(pal["outline"])
    content = f"""# Generated by theme-generator — wall {pal.get('dominant', '?')}
# Hyprlock dynamic colors — sourced by hyprlock.conf
# Primary: {pal['primary']}  Surface: {pal['surface']}  OnSurface: {pal['on_surface']}

$primary = rgba({r}, {g}, {b}, 1.0)
$primary30 = rgba({r}, {g}, {b}, 0.30)
$primary90 = rgba({r}, {g}, {b}, 0.90)
$surface = rgba({rs}, {gs}, {bs}, 1.0)
$surface55 = rgba({rs}, {gs}, {bs}, 0.55)
$surface75 = rgba({rs}, {gs}, {bs}, 0.75)
$on_surface = rgba({ron}, {gon}, {bon}, 0.95)
$on_surface70 = rgba({ron}, {gon}, {bon}, 0.70)
$on_surface85 = rgba({ron}, {gon}, {bon}, 0.85)
$error = rgba({re}, {ge}, {be}, 1.0)
$error90 = rgba({re}, {ge}, {be}, 0.90)
$tertiary90 = rgba({rt}, {gt}, {bt}, 0.90)
$outline = rgba({ro}, {go}, {bo}, 1.0)
# also hex for Hyprland rgba(hex) compat
$primary_hex = rgba({hex_stripped(pal['primary'])}ff)
$surface_hex = rgba({hex_stripped(pal['surface'])}ff)
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")


def write_waybar(pal: dict, out_path: Path) -> None:
    content = f"""/* Generated by theme-generator — dominant {pal.get('dominant', '?')} top_lum {pal.get('bar_top_lum', '?')} */
@define-color primary {pal['primary']};
@define-color primary_container {pal['primary_container']};
@define-color on_primary {pal['on_primary']};
@define-color secondary {pal['secondary']};
@define-color tertiary {pal['tertiary']};
@define-color surface {pal['surface']};
@define-color surface_container {pal['surface_container']};
@define-color background {pal['background']};
@define-color on_surface {pal['on_surface']};
@define-color bar_fg {pal.get('bar_fg', pal['on_surface'])};
@define-color surface_variant {pal['surface_variant']};
@define-color outline {pal['outline']};
@define-color error {pal['error']};
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")


def write_kitty(pal: dict, out_path: Path) -> None:
    content = f"""# Generated by theme-generator — primary {pal['primary']} surface {pal['surface']}
foreground {pal['on_surface']}
background {pal['surface']}
cursor {pal['primary']}
cursor_text_color {pal['on_primary']}
selection_foreground {pal['on_primary']}
selection_background {pal['primary']}

# Normal
color0 {pal['surface']}
color1 {pal['error']}
color2 {pal['tertiary']}
color3 {pal['secondary']}
color4 {pal['primary']}
color5 {pal['primary']}
color6 {pal['secondary']}
color7 {pal['on_surface']}
# Bright
color8 {pal['outline']}
color9 {pal['error']}
color10 {pal['tertiary']}
color11 {pal['secondary']}
color12 {pal['primary']}
color13 {pal['primary_container']}
color14 {pal['secondary']}
color15 {pal['surface_variant']}

# Tabs — dynamic (overrides kitty.conf fallback)
active_tab_foreground {pal['on_primary']}
active_tab_background {pal['primary']}
inactive_tab_foreground {pal['on_surface']}
inactive_tab_background {pal['surface_variant']}
tab_bar_background {pal['surface']}
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")


def apply_theme(image_path: str | Path) -> dict:
    """Generate palette and write active theme outputs + debug palette.json."""
    pal = finalize_palette(image_path)
    write_hyprland(pal, config.HYPR_COLORS_FILE)
    write_hyprlock(pal, config.HYPRLOCK_COLORS_FILE)
    write_waybar(pal, config.WAYBAR_COLORS_FILE)
    write_kitty(pal, config.KITTY_COLORS_FILE)
    config.PALETTE_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.PALETTE_FILE.write_text(json.dumps(pal, indent=2) + "\n", encoding="utf-8")
    return pal


def reload_targets() -> None:
    """Best-effort reload of active themed applications."""
    if shutil.which("pkill"):
        subprocess.run(
            ["pkill", "-SIGUSR2", "waybar"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    waybar_style = Path.home() / ".config/waybar/style.css"
    if waybar_style.exists():
        try:
            waybar_style.touch()
        except OSError:
            pass
    if shutil.which("pkill"):
        subprocess.run(
            ["pkill", "-SIGUSR1", "kitty"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    if shutil.which("hyprctl"):
        subprocess.run(
            ["hyprctl", "reload"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print(
            "Usage: theme.py <wallpaper>  OR  theme.py image <wallpaper>",
            file=sys.stderr,
        )
        return 1
    if args[0] == "image":
        args = args[1:]

    wall: str | None = None
    for a in args:
        if a.startswith("-"):
            continue
        cand = os.path.expanduser(a)
        if os.path.isfile(cand):
            wall = cand
            break
        if a.lower().endswith(tuple(config.SUPPORTED_EXTS)):
            wall = cand
            break
    if wall is None:
        for a in reversed(args):
            if not a.startswith("-"):
                wall = os.path.expanduser(a)
                break
    if wall is None or not os.path.isfile(wall):
        print(f"Wallpaper not found: {wall}", file=sys.stderr)
        return 1

    pal = apply_theme(wall)
    print(
        f"Theme generated for {os.path.basename(wall)}: "
        f"primary {pal['primary']} surface {pal['surface']} dominant {pal.get('dominant')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
