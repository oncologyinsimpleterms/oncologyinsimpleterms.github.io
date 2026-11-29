#!/usr/bin/env python3
"""One-time helper: turn the logo cut-outs into small WebP files, the share
image and the icons. Needs Pillow (pip install pillow). The site build and the
GitHub workflow do not run this; the results are committed in assets/.

Usage: python3 scripts/make_assets.py /path/to/cut /path/to/logo-EN.png
"""
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "img"
NAMES = ["navy", "white", "burgundy", "green", "lavender", "gray", "gold",
         "purple", "lightblue", "teal", "orange", "pink", "wordmark"]


def main(cut_dir, logo_path):
    cut = Path(cut_dir)
    OUT.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        im = Image.open(cut / f"{name}.png").convert("RGBA")
        im.save(OUT / f"{name}.webp", "WEBP", quality=82, method=6)

    # Share image 1200x630: the full logo (with tagline) centered on its own background.
    logo = Image.open(logo_path).convert("RGB")
    bg = logo.getpixel((8, 8))
    h = 630
    w = round(logo.width * h / logo.height)
    canvas = Image.new("RGB", (1200, 630), bg)
    canvas.paste(logo.resize((w, h), Image.LANCZOS), ((1200 - w) // 2, 0))
    canvas.save(ROOT / "assets" / "og-image.jpg", "JPEG", quality=84, optimize=True, progressive=True)

    # Icons from the navy ribbon.
    rib = Image.open(cut / "navy.png").convert("RGBA")
    for size, name, fill in [(64, "favicon.png", None), (180, "apple-touch-icon.png", (247, 249, 250, 255))]:
        icon = Image.new("RGBA", (size, size), fill or (0, 0, 0, 0))
        r = rib.copy()
        r.thumbnail((int(size * 0.86), int(size * 0.86)), Image.LANCZOS)
        icon.alpha_composite(r, ((size - r.width) // 2, (size - r.height) // 2))
        icon.save(ROOT / "assets" / name)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
