"""Compose the 1280x640 social-preview image from a committed render and the project title.

Usage: python tools/make_social_preview.py
Writes docs/_static/img/social-preview.png.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs/_static/img/3d_pebble_bed.png"
OUT = ROOT / "docs/_static/img/social-preview.png"
W, H = 1280, 640


def font(size, bold=False):
    names = ["DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", "arialbd.ttf" if bold else "arial.ttf"]
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            continue
    return ImageFont.load_default()


img = Image.new("RGB", (W, H), (16, 24, 38))
art = Image.open(SRC).convert("RGB")
scale = H / art.height
art = art.resize((int(art.width * scale), H))
img.paste(art, (W - art.width, 0))
d = ImageDraw.Draw(img)
bg = art.getpixel((art.width - 5, 5))
d.rectangle([W - art.width, 0, W, 62], fill=bg)  # blank the render caption strip
d.rectangle([W - art.width, 585, W, H], fill=bg)
d.rectangle([0, 0, 660, H], fill=(16, 24, 38))
d.text((60, 190), "pebble_node", font=font(72, True), fill=(255, 255, 255))
d.text((60, 310), "On-line burnup inference for", font=font(34), fill=(200, 215, 235))
d.text((60, 356), "pebble-bed reactor fuel", font=font(34), fill=(200, 215, 235))
d.text((60, 450), "github.com/phylas-integrity/pebble_node", font=font(24), fill=(120, 160, 210))
img.save(OUT, optimize=True)
print("wrote", OUT)
