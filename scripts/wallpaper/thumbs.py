"""Path-hashed thumbnail cache and listing builder."""
from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

from PIL import Image

import config


def thumb_path_for(wall: Path) -> Path:
    digest = hashlib.sha1(str(wall.resolve()).encode("utf-8")).hexdigest()[:16]
    return config.THUMBS_DIR / f"{digest}.png"


def thumb_ok(thumb: Path, wall: Path) -> bool:
    try:
        with Image.open(thumb) as im:
            return (
                im.size[0] >= config.THUMB_WIDTH
                and im.mode == "RGB"
                and wall.stat().st_mtime <= thumb.stat().st_mtime
            )
    except OSError:
        return False


def ensure_thumb(wall: Path) -> Path:
    config.THUMBS_DIR.mkdir(parents=True, exist_ok=True)
    thumb = thumb_path_for(wall)
    if thumb_ok(thumb, wall):
        return thumb
    tmp_name: str | None = None
    try:
        with Image.open(wall) as src:
            im = src.convert("RGB")
            w, h = im.size
            resized = im.resize(
                (config.THUMB_WIDTH, max(1, round(h * config.THUMB_WIDTH / w))),
                Image.Resampling.LANCZOS,
            )
            fd, tmp_name = tempfile.mkstemp(
                dir=config.THUMBS_DIR, prefix=".thumb.", suffix=".png"
            )
            os.close(fd)
            resized.save(tmp_name, format="PNG")
            os.replace(tmp_name, thumb)
            tmp_name = None
        return thumb
    except OSError:
        if tmp_name:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
        return wall


def prune_thumbs(keep: set[Path] | None = None) -> int:
    if not config.THUMBS_DIR.is_dir():
        return 0
    if keep is None:
        keep = {thumb_path_for(w) for w in config.list_wallpapers()}
    keep_resolved = {p.resolve() for p in keep}
    removed = 0
    for entry in config.THUMBS_DIR.iterdir():
        if entry.is_file() and entry.suffix.lower() == ".png":
            if entry.resolve() not in keep_resolved:
                try:
                    entry.unlink()
                    removed += 1
                except OSError:
                    pass
    return removed


def build_listing(prune: bool = True) -> dict:
    walls = config.list_wallpapers()
    items = []
    keep: set[Path] = set()
    for wall in walls:
        resolved = wall.resolve()
        keep.add(thumb_path_for(resolved))
        thumb = ensure_thumb(resolved)
        items.append(
            {
                "path": str(resolved),
                "thumb": str(thumb),
                "name": wall.stem,
            }
        )
    if prune:
        prune_thumbs(keep)
    return {"current": config.read_current(), "items": items}
