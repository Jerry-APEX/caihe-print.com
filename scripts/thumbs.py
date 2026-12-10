#!/usr/bin/env python3
"""Generate right-sized derivatives for guide cards and article heroes.

Cards render ~370px wide in a 3-column grid, so serving the 2400px original
wasted ~2.6 MB on the /guides/ hub. This writes:

  images/thumbs/<stem>-720.webp   4:3 crop, for cards and hub listings
  images/hero/<stem>-1280.webp    16:9 crop, for the article lead image

Idempotent: skips a file whose source is older than the derivative.
Run: python3 scripts/thumbs.py   (build.py calls main() automatically)
"""
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # Pillow is optional; fall back to originals
    Image = None

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "images"
CARD = SRC / "thumbs"
HERO = SRC / "hero"

CARD_SIZE = (720, 540)   # 4:3
HERO_SIZE = (1280, 720)  # 16:9
QUALITY = 78


def _cover(im, size):
    """Center-crop to the target aspect ratio, then resize."""
    tw, th = size
    target = tw / th
    w, h = im.size
    if w / h > target:                       # too wide -> trim sides
        nw = int(round(h * target))
        left = (w - nw) // 2
        im = im.crop((left, 0, left + nw, h))
    elif w / h < target:                     # too tall -> trim top/bottom
        nh = int(round(w / target))
        top = (h - nh) // 2
        im = im.crop((0, top, w, top + nh))
    return im.resize(size, Image.LANCZOS)


def _make(src, dest, size):
    if dest.exists() and dest.stat().st_mtime >= src.stat().st_mtime:
        return False
    with Image.open(src) as im:
        im = im.convert("RGB")
        _cover(im, size).save(dest, "WEBP", quality=QUALITY, method=6)
    return True


def derive(src_rel):
    """Map an /images/foo.webp path to its card and hero derivatives.

    Returns (card_path, hero_path) as site-absolute paths, or None when the
    source is missing or Pillow is unavailable (caller keeps the original).
    """
    if Image is None or not src_rel:
        return None
    src = ROOT / src_rel.lstrip("/")
    if not src.is_file():
        return None
    stem = src.stem
    card, hero = CARD / f"{stem}-720.webp", HERO / f"{stem}-1280.webp"
    try:
        _make(src, card, CARD_SIZE)
        _make(src, hero, HERO_SIZE)
    except Exception as exc:                 # never break the build for an image
        print(f"[warn] thumbnail failed for {src_rel}: {exc}")
        return None
    return f"/images/thumbs/{card.name}", f"/images/hero/{hero.name}"


def main():
    if Image is None:
        print("[skip] Pillow not installed; serving original images")
        return
    CARD.mkdir(exist_ok=True)
    HERO.mkdir(exist_ok=True)
    made = 0
    for f in sorted(SRC.glob("*.webp")):
        if derive(f"/images/{f.name}"):
            made += 1
    print(f"[thumbs] {made} source(s) updated")


if __name__ == "__main__":
    sys.exit(main())
