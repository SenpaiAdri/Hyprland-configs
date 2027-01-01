"""Wallpaper daemon backend (awww -> swww -> hyprpaper) and apply pipeline."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import config
import theme


def _daemon_running(name: str) -> bool:
    return (
        subprocess.run(
            ["pgrep", "-x", name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        ).returncode
        == 0
    )


def _spawn_daemon(cmd: list[str]) -> None:
    subprocess.Popen(
        cmd,
        start_new_session=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def get_monitors() -> list[str]:
    """Query active Hyprland monitor names dynamically."""
    if not shutil.which("hyprctl"):
        return []
    try:
        res = subprocess.run(
            ["hyprctl", "-j", "monitors"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            return []
        data = json.loads(res.stdout)
        return [
            m["name"]
            for m in data
            if isinstance(m, dict) and isinstance(m.get("name"), str) and m["name"]
        ]
    except (OSError, json.JSONDecodeError):
        return []


def _apply_hyprpaper(img: Path) -> bool:
    if not _daemon_running("hyprpaper"):
        _spawn_daemon(["hyprpaper"])

    # Wait up to 15 * 0.15s for hyprpaper IPC to respond (avoids login init race).
    for _ in range(15):
        probe = subprocess.run(
            ["hyprctl", "hyprpaper", "listactive"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if probe.returncode == 0:
            break
        time.sleep(0.15)

    for mon in get_monitors():
        subprocess.run(
            ["hyprctl", "hyprpaper", "wallpaper", f"{mon},{img}"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    subprocess.run(
        ["hyprctl", "hyprpaper", "wallpaper", f",{img}"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return True


def set_wallpaper_daemon(img: Path) -> bool:
    """Apply wallpaper via awww -> swww -> hyprpaper fallback order."""
    if shutil.which("awww"):
        if not _daemon_running("awww-daemon"):
            _spawn_daemon(["awww-daemon"])
            time.sleep(0.2)
        res = subprocess.run(
            [
                "awww",
                "img",
                str(img),
                "--transition-type",
                "wipe",
                "--transition-duration",
                "0.8",
                "--transition-fps",
                "60",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if res.returncode != 0:
            subprocess.run(
                ["awww", "img", str(img)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        for mon in get_monitors():
            subprocess.run(
                [
                    "awww",
                    "img",
                    str(img),
                    "-o",
                    mon,
                    "--transition-type",
                    "wipe",
                    "--transition-duration",
                    "0.8",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        return True

    if shutil.which("swww"):
        if not _daemon_running("swww-daemon"):
            _spawn_daemon(["swww-daemon"])
            time.sleep(0.2)
        res = subprocess.run(
            [
                "swww",
                "img",
                str(img),
                "--transition-type",
                "wipe",
                "--transition-duration",
                "0.8",
                "--transition-fps",
                "60",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if res.returncode != 0:
            subprocess.run(
                ["swww", "img", str(img)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        return True

    if shutil.which("hyprpaper"):
        return _apply_hyprpaper(img)

    print("No wallpaper daemon found (awww/swww/hyprpaper)", file=sys.stderr)
    return False


def notify(img: Path) -> None:
    if shutil.which("notify-send"):
        subprocess.run(
            ["notify-send", "-i", "preferences-desktop-wallpaper", "Wallpaper", img.name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )


def apply_wallpaper(img: Path, *, notify_user: bool = True) -> Path:
    resolved = img.expanduser().resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"Wallpaper not found: {resolved}")
    config.write_current(resolved)
    if not set_wallpaper_daemon(resolved):
        raise RuntimeError("Failed to apply wallpaper via daemon")
    theme.apply_theme(resolved)
    theme.reload_targets()
    if notify_user:
        notify(resolved)
    return resolved
