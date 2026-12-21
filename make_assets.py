"""Draw the 13 space scenes for projects/black-holes with code (free, no AI image tool).

Usage:  python make_assets.py projects/black-holes
Writes assets/01.jpg ... 13.jpg (1080x1920). Subject sits in the upper 60% so captions stay clear.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 540, 960  # drawn at half size, saved at 2x
rng = np.random.default_rng(7)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
CY = int(H * 0.38)

FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]


def font(size):
    for p in FONTS:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def col(r, g, b):
    return np.array([r, g, b], dtype=np.float32)


def base(tint=(0.01, 0.012, 0.035)):
    a = np.zeros((H, W, 3), np.float32) + col(*tint)
    a += (yy / H)[..., None] * col(0.012, 0.008, 0.03)
    n = 450
    sx, sy = rng.integers(0, W, n), rng.integers(0, H, n)
    br = rng.random(n) ** 4 * 0.9 + 0.08
    a[sy, sx] += br[:, None] * col(0.9, 0.95, 1.0)
    for _ in range(18):
        glow(a, rng.integers(0, W), rng.integers(0, H), 5, col(0.7, 0.8, 1.0), k=0.5)
    return a


def glow(a, cx, cy, r, c, k=1.0):
    d = np.hypot(xx - cx, yy - cy) / r
    a += (k * np.exp(-(d * 2) ** 2))[..., None] * c


def ring(a, cx, cy, rx, ry, width, c, k=1.0, angle=0.0):
    ca, sa = np.cos(angle), np.sin(angle)
    x, y = xx - cx, yy - cy
    u, v = x * ca + y * sa, -x * sa + y * ca
    e = np.sqrt((u / rx) ** 2 + (v / ry) ** 2)
    d = np.abs(e - 1) * min(rx, ry) / width
    a += (k * np.exp(-d ** 2))[..., None] * c


def disc(a, cx, cy, r):
    m = np.clip((r - np.hypot(xx - cx, yy - cy)) / 1.5, 0, 1)
    a *= (1 - m)[..., None]


def black_hole(a, cx, cy, r, angle=-0.25):
    glow(a, cx, cy, r * 3.4, col(1.0, 0.5, 0.12), k=0.55)
    ring(a, cx, cy, r * 2.4, r * 0.75, r * 0.4, col(1.0, 0.72, 0.3), k=1.5, angle=angle)
    ring(a, cx, cy, r * 1.18, r * 1.18, r * 0.13, col(1.0, 0.95, 0.85), k=1.3)
    disc(a, cx, cy, r)


def blurred(layer, radius):
    im = Image.fromarray((np.clip(layer, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(im, np.float32) / 255


def galaxy(a, cx, cy, R, c, rot=0.0, tilt=0.6, arms=2, n=9000):
    layer = np.zeros_like(a)
    r = R * rng.random(n) ** 0.8
    ang = rot + r / R * 5.0 + rng.integers(0, arms, n) * 2 * np.pi / arms + rng.normal(0, 0.28, n)
    x = (cx + r * np.cos(ang)).astype(int)
    y = (cy + r * np.sin(ang) * tilt).astype(int)
    ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
    np.add.at(layer, (y[ok], x[ok]), c * 0.9)
    a += blurred(layer, 1.6) * 2.2
    glow(a, cx, cy, R * 0.28, c, k=0.9)


def label(img, s, xy, size=26, fill=(255, 255, 255)):
    d = ImageDraw.Draw(img)
    f = font(size)
    w = d.textlength(s, font=f)
    d.text((xy[0] - w / 2, xy[1]), s, font=f, fill=fill, stroke_width=3, stroke_fill=(0, 0, 0))


def finish(a, texts=()):
    img = Image.fromarray((np.clip(1 - np.exp(-a * 1.25), 0, 1) * 255).astype(np.uint8))
    for t in texts:
        label(img, *t)
    return img.resize((W * 2, H * 2), Image.LANCZOS)


def line(a_img_fn):
    return a_img_fn


# ---------------- scenes ----------------
def s01():  # two monsters locked in orbit
    a = base()
    ring(a, W / 2, CY, 150, 62, 2.2, col(0.5, 0.6, 1.0), k=0.7, angle=-0.3)
    black_hole(a, W / 2 - 112, CY - 24, 24)
    black_hole(a, W / 2 + 112, CY + 24, 24)
    return finish(a)


def s02():  # Chandra X-ray view
    a = base((0.005, 0.01, 0.04))
    layer = np.zeros_like(a)
    for _ in range(40):
        glow(layer, W / 2 + rng.normal(0, 70), CY + rng.normal(0, 70), rng.uniform(30, 70),
             col(0.25, 0.3, 1.0) if rng.random() < .5 else col(0.6, 0.2, 0.9), k=0.22)
    a += layer
    glow(a, W / 2 - 14, CY - 8, 10, col(1, 1, 1), k=1.4)
    glow(a, W / 2 + 14, CY + 8, 10, col(1, 1, 1), k=1.4)
    for dx in (-1, 1):  # crosshair
        ring(a, W / 2, CY, 120, 120, 1.2, col(0.4, 0.9, 1.0), k=0.9)
    return finish(a, [("CHANDRA X-RAY", (W / 2, CY + 150), 26, (120, 220, 255)), ("DEC 2026", (W / 2, CY - 190), 24, (255, 255, 255))])


def s03():  # two supermassive black holes 570 ly apart
    a = base()
    black_hole(a, W / 2 - 78, CY, 30)
    black_hole(a, W / 2 + 78, CY, 30)
    img = finish(a)
    d = ImageDraw.Draw(img)
    y = (CY + 90) * 2
    d.line([((W / 2 - 78) * 2, y), ((W / 2 + 78) * 2, y)], fill=(255, 214, 10), width=4)
    for x in ((W / 2 - 78) * 2, (W / 2 + 78) * 2):
        d.line([(x, y - 16), (x, y + 16)], fill=(255, 214, 10), width=4)
    label(img, "570 light-years", (W, y + 24), 52, (255, 214, 10))
    return img


def s04():  # galaxy shrunk to India: <20 km
    a = base()
    galaxy(a, W / 2, CY, 190, col(0.55, 0.7, 1.0), rot=0.4, tilt=0.55)
    glow(a, W / 2 - 6, CY - 3, 5, col(1, .7, .3), k=1.6)
    glow(a, W / 2 + 6, CY + 3, 5, col(1, .7, .3), k=1.6)
    img = finish(a)
    d = ImageDraw.Draw(img)
    label(img, "GALAXY = INDIA", (W, (CY - 215) * 2), 60)
    label(img, "< 20 km", (W, (CY + 215) * 2), 70, (255, 214, 10))
    return img


def s05():  # 12 billion light-years away
    a = base()
    glow(a, W / 2 - 150, CY + 190, 9, col(0.3, 0.6, 1.0), k=1.6)
    glow(a, W / 2 + 140, CY - 150, 14, col(1.0, 0.7, 0.3), k=1.4)
    glow(a, W / 2 + 140, CY - 150, 5, col(1, 1, 1), k=1.5)
    img = finish(a)
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = (W / 2 - 150) * 2, (CY + 190) * 2, (W / 2 + 140) * 2, (CY - 150) * 2
    for i in range(0, 40, 2):
        t0, t1 = i / 40, (i + 1) / 40
        d.line([(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0), (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)],
               fill=(255, 255, 255), width=3)
    label(img, "EARTH", (x0, y0 + 24), 40, (120, 190, 255))
    label(img, "12 BILLION LIGHT-YEARS", (W, (CY - 250) * 2), 52, (255, 214, 10))
    return img


def s06():  # gravitational lens
    a = base()
    glow(a, W / 2, CY, 36, col(1.0, 0.8, 0.45), k=1.3)
    glow(a, W / 2, CY, 70, col(1.0, 0.6, 0.25), k=0.4)
    ring(a, W / 2, CY, 125, 125, 5, col(0.35, 0.65, 1.0), k=1.6)
    ring(a, W / 2, CY, 125, 125, 14, col(0.2, 0.4, 1.0), k=0.5)
    for ang in (0.7, 3.84):  # two bright images on the ring
        glow(a, W / 2 + 125 * np.cos(ang), CY + 125 * np.sin(ang), 11, col(0.7, 0.9, 1.0), k=1.8)
    return finish(a, [("GRAVITY LENS", (W / 2, CY + 160), 28, (140, 200, 255))])


def s07():  # not one, two
    a = base()
    glow(a, W / 2, CY, 120, col(0.35, 0.5, 1.0), k=0.35)
    black_hole(a, W / 2 - 78, CY, 30)
    black_hole(a, W / 2 + 78, CY, 30)
    return finish(a, [("1  \u2192  2", (W / 2, CY - 150), 76, (255, 214, 10))])


def s08():  # galaxies collide
    a = base()
    galaxy(a, W / 2 - 80, CY - 30, 150, col(0.5, 0.7, 1.0), rot=0.2, tilt=0.5)
    galaxy(a, W / 2 + 80, CY + 40, 150, col(1.0, 0.65, 0.5), rot=2.5, tilt=0.5)
    return finish(a)


def s09():  # not gravitationally bound
    a = base()
    black_hole(a, W / 2 - 110, CY + 10, 26)
    black_hole(a, W / 2 + 110, CY - 10, 26)
    ring(a, W / 2 - 110, CY + 10, 62, 62, 1.4, col(0.5, 0.6, 1.0), k=0.5)
    ring(a, W / 2 + 110, CY - 10, 62, 62, 1.4, col(0.5, 0.6, 1.0), k=0.5)
    return finish(a, [("NOT BOUND YET", (W / 2, CY + 120), 46, (255, 90, 90))])


def s10():  # need to get much closer
    a = base()
    black_hole(a, W / 2 - 150, CY, 24)
    black_hole(a, W / 2 + 150, CY, 24)
    img = finish(a)
    d = ImageDraw.Draw(img)
    for sgn in (-1, 1):
        x = (W / 2 + sgn * 100) * 2
        d.polygon([(x, (CY - 18) * 2), (x - sgn * 60, CY * 2), (x, (CY + 18) * 2)], fill=(255, 214, 10))
        d.polygon([(x - sgn * 60, CY * 2)] * 3, fill=(255, 214, 10))
    return img


def s11():  # merge into one giant
    a = base()
    glow(a, W / 2, CY, 150, col(1.0, 0.5, 0.15), k=0.4)
    black_hole(a, W / 2, CY, 58, angle=-0.2)
    return finish(a)


def s12():  # ripples through space
    a = base()
    for i, r in enumerate((40, 80, 125, 175, 230, 290)):
        ring(a, W / 2, CY, r, r, 3 + i, col(0.4, 0.7, 1.0), k=1.0 - i * 0.13)
    black_hole(a, W / 2, CY, 22)
    return finish(a)


def s13():  # follow
    a = base()
    galaxy(a, W / 2, CY, 170, col(0.6, 0.75, 1.0), rot=1.0, tilt=0.5)
    return finish(a)


SCENES = [s01, s02, s03, s04, s05, s06, s07, s08, s09, s10, s11, s12, s13]


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "projects/black-holes") / "assets"
    out.mkdir(parents=True, exist_ok=True)
    for i, fn in enumerate(SCENES, start=1):
        fn().convert("RGB").save(out / f"{i:02d}.jpg", quality=88)
        print("saved", out / f"{i:02d}.jpg")


if __name__ == "__main__":
    main()
