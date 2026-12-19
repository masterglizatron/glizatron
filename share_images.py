"""Draws a 1200x630 share image for each match: teams, kick-off and the best price on each result.

Used by build_pages.py when Pillow is installed. If Pillow or a font is missing,
build_pages falls back to the site-wide og-image.png, so the build never breaks.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIRS = [
    ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/segoeui.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
]
for _b, _r in FONT_DIRS:
    if Path(_b).exists() and Path(_r).exists():
        BOLD, REG = _b, _r
        break
else:
    raise ImportError("no usable font found")

W, H = 1200, 630
ACCENT = (43, 227, 160)
TEXT = (238, 242, 255)
MUTED = (154, 168, 214)
_fonts = {}


def font(bold, size):
    key = (bold, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(BOLD if bold else REG, size)
    return _fonts[key]


def _background():
    img = Image.new("RGB", (W, H), (10, 18, 48))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-200, -300, 700, 400), fill=(60, 50, 200))
    gd.ellipse((800, 250, 1500, 900), fill=(0, 120, 110))
    img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(160)), 0.45)
    band = Image.new("RGB", (W, 12))
    bd = ImageDraw.Draw(band)
    for x in range(W):
        t = x / (W - 1)
        c0, c1 = ((47, 76, 255), (106, 60, 255)) if t < 0.55 else ((106, 60, 255), (177, 60, 255))
        k = t / 0.55 if t < 0.55 else (t - 0.55) / 0.45
        bd.line([(x, 0), (x, 11)], fill=tuple(round(c0[j] + (c1[j] - c0[j]) * k) for j in range(3)))
    img.paste(band, (0, 0))
    d = ImageDraw.Draw(img)
    cx, cy, r = 92, 72, 24
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=ACCENT, width=8)
    d.ellipse((cx - 9, cy - 9, cx + 9, cy + 9), fill=ACCENT)
    d.text((130, 72), "Pitchside Odds", font=font(True, 38), fill=(255, 255, 255), anchor="lm")
    d.text((60, 596), "18+  ·  Please gamble responsibly  ·  Free help: 0808 8020 133", font=font(False, 22), fill=MUTED, anchor="lm")
    return img


_BG = None


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4)) if len(c) == 6 else ACCENT


def _fit(d, text, bold, start, max_w, min_size=34):
    size = start
    while size > min_size and d.textlength(text, font=font(bold, size)) > max_w:
        size -= 2
    f = font(bold, size)
    if d.textlength(text, font=f) > max_w:  # still too long: shorten with an ellipsis
        while text and d.textlength(text + "…", font=f) > max_w:
            text = text[:-1]
        text = text.rstrip() + "…"
    return text, f


def draw_match(a, league, kickoff_text, path):
    """a: analysed match from build_pages; writes a PNG to path."""
    global _BG
    if _BG is None:
        _BG = _background()
    img = _BG.copy()
    d = ImageDraw.Draw(img)
    home, away = a["names"][0], a["names"][2]
    lc = _hex(league.get("color", "#2be3a0"))

    lg = league["name"].upper()
    d.text((1140, 72), lg, font=font(True, 24), fill=lc, anchor="rm")
    title, f = _fit(d, f"{home} v {away}", True, 66, W - 120)
    d.text((60, 175), title, font=f, fill=TEXT, anchor="lm")
    d.text((60, 240), f"Kick-off {kickoff_text} UK  ·  best odds from {len(a['books'])} bookmakers", font=font(False, 28), fill=MUTED, anchor="lm")

    labels = (home, "Draw", away)
    box_w, gap, top, bottom = 340, 30, 300, 540
    for i, b in enumerate(a["best"]):
        x0 = 60 + i * (box_w + gap)
        d.rounded_rectangle((x0, top, x0 + box_w, bottom), radius=22, fill=(18, 30, 74), outline=(39, 58, 122), width=2)
        lab, lf = _fit(d, labels[i], False, 28, box_w - 40, 20)
        d.text((x0 + box_w / 2, top + 42), lab, font=lf, fill=MUTED, anchor="mm")
        d.text((x0 + box_w / 2, top + 118), f"{b['price']:.2f}", font=font(True, 84), fill=ACCENT, anchor="mm")
        bk, bf = _fit(d, b["books"][0]["title"], False, 26, box_w - 40, 18)
        d.text((x0 + box_w / 2, top + 196), bk, font=bf, fill=TEXT, anchor="mm")
    d.text((1140, 596), "Odds at time of update", font=font(False, 22), fill=MUTED, anchor="rm")
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, optimize=True)
