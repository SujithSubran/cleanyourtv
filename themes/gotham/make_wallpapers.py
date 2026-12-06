#!/usr/bin/env python3
"""Draws three Gotham-style night scenes from code alone: a gothic skyline at last light, the same city
under a searchlight with a bat in the clouds, and a rainy midnight. No photos, artwork or fonts are used.

    tools/venv/bin/python themes/gotham/make_wallpapers.py      # needs Pillow and NumPy

The clock and the buttons sit on the top corners and the dock on the bottom third, so the light stays in
the middle band: the moon, the beam and the far towers.
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 1080
SS = 2  # supersampling for the silhouettes
OUT = Path(__file__).resolve().parent / "wallpapers"
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def gradient(stops):
    """Vertical gradient from (position 0..1, rgb) stops."""
    t = YY / (H - 1)
    img = np.zeros((H, W, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (t >= p0) & (t <= p1)
        f = ((t - p0) / max(p1 - p0, 1e-6))[m][:, None]
        img[m] = np.array(c0) * (1 - f) + np.array(c1) * f
    img[t < stops[0][0]] = stops[0][1]
    img[t > stops[-1][0]] = stops[-1][1]
    return img


def noise(seed, octaves=((6, 1.0), (14, 0.5), (34, 0.25), (80, 0.12))):
    """Smooth value noise in 0..1, stretched wide like cloud banks."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((H, W), np.float32)
    total = 0
    for cells, amp in octaves:
        small = rng.random((max(2, cells // 2), cells)).astype(np.float32)
        layer = Image.fromarray((small * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        acc += np.asarray(layer, np.float32) / 255 * amp
        total += amp
    return acc / total


def blend(img, colour, alpha):
    a = np.clip(alpha, 0, 1)[..., None]
    return img * (1 - a) + np.array(colour, np.float32) * a


def radial(cx, cy, r):
    return np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2) / r


def bat_polygon(cx, cy, w):
    """An original stylised bat: pointed ears, wide wings with a scalloped trailing edge."""
    half = [(0.00, -0.10), (0.05, -0.12), (0.07, -0.30), (0.11, -0.10), (0.22, -0.12), (0.40, -0.24),
            (0.62, -0.34), (0.84, -0.36), (1.00, -0.18), (0.90, -0.04), (0.80, 0.06), (0.74, -0.02),
            (0.64, 0.02), (0.56, 0.16), (0.50, 0.06), (0.40, 0.08), (0.30, 0.26), (0.24, 0.14),
            (0.14, 0.18), (0.06, 0.38), (0.00, 0.46)]
    right = [(cx + x * w / 2, cy + y * w / 2) for x, y in half]
    left = [(cx - x * w / 2, cy + y * w / 2) for x, y in reversed(half[1:-1])]
    return right + left


def small_bat(draw, x, y, s, fill):
    pts = [(x, y), (x - s * 0.5, y - s * 0.35), (x - s, y - s * 0.1), (x - s * 0.7, y + s * 0.05),
           (x - s * 0.45, y - s * 0.02), (x, y + s * 0.2), (x + s * 0.45, y - s * 0.02),
           (x + s * 0.7, y + s * 0.05), (x + s, y - s * 0.1), (x + s * 0.5, y - s * 0.35)]
    draw.polygon(pts, fill=fill)


def skyline(seed, base_y, height, colour, windows=None, density=1.0, landmark=False):
    """A row of gothic towers as an RGBA layer: spires, stepped deco tops, gables, gargoyle ledges."""
    rnd = random.Random(seed)
    layer = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    lit = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lit)
    x = -40
    while x < W + 40:
        bw = rnd.randint(36, 110)
        bh = height * rnd.uniform(0.35, 1.0)
        if landmark and abs(x - W * 0.5) < 70:
            bw, bh = 120, height * 1.75
        top = base_y - bh
        S = lambda v: v * SS
        d.rectangle([S(x), S(top), S(x + bw), S(H)], fill=colour)
        kind = rnd.random()
        if landmark and abs(x - W * 0.5) < 70:
            # a tall stepped deco tower with a needle
            for i in range(4):
                inset = (i + 1) * bw * 0.11
                d.rectangle([S(x + inset), S(top - (i + 1) * 26), S(x + bw - inset), S(top)], fill=colour)
            mid = x + bw / 2
            d.polygon([(S(mid - 6), S(top - 104)), (S(mid), S(top - 230)), (S(mid + 6), S(top - 104))],
                      fill=colour)
        elif kind < 0.30:  # spire
            mid = x + bw / 2
            sh = rnd.uniform(0.6, 1.4) * bw
            d.polygon([(S(x + bw * 0.15), S(top)), (S(mid), S(top - sh)), (S(x + bw * 0.85), S(top))],
                      fill=colour)
            for side in (x + 2, x + bw - 2):
                d.polygon([(S(side - 5), S(top)), (S(side), S(top - sh * 0.35)), (S(side + 5), S(top))],
                          fill=colour)
        elif kind < 0.55:  # stepped deco top
            steps = rnd.randint(2, 4)
            for i in range(steps):
                inset = (i + 1) * bw / (steps * 2 + 2)
                d.rectangle([S(x + inset), S(top - (i + 1) * 14), S(x + bw - inset), S(top)], fill=colour)
        elif kind < 0.75:  # gable
            d.polygon([(S(x), S(top)), (S(x + bw / 2), S(top - bw * 0.45)), (S(x + bw), S(top))], fill=colour)
        else:  # flat roof with ledge, water tank or gargoyles
            d.rectangle([S(x - 6), S(top - 6), S(x + bw + 6), S(top)], fill=colour)
            if rnd.random() < 0.5:
                tx = x + rnd.uniform(0.2, 0.6) * bw
                d.rectangle([S(tx), S(top - 30), S(tx + 22), S(top - 8)], fill=colour)
                d.polygon([(S(tx - 3), S(top - 30)), (S(tx + 11), S(top - 42)), (S(tx + 25), S(top - 30))],
                          fill=colour)
            else:
                for gx in (x - 4, x + bw - 10):
                    d.polygon([(S(gx), S(top - 6)), (S(gx + 14), S(top - 18)), (S(gx + 10), S(top - 6))],
                              fill=colour)
        if windows:
            wc, chance = windows
            for wy in range(int(top) + 14, H, 16):
                for wx in range(int(x) + 6, int(x + bw) - 6, 11):
                    if rnd.random() < chance * density * 0.45:
                        k = rnd.uniform(0.30, 0.75)
                        c = tuple(min(255, int(v * k)) for v in wc)
                        ld.rectangle([S(wx), S(wy), S(wx + 4), S(wy + 6)], fill=c + (255,))
        x += bw + rnd.randint(-8, 10)
    layer.alpha_composite(lit)
    return layer.resize((W, H), Image.LANCZOS)


def paste(img, layer):
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
    base.alpha_composite(layer)
    return np.asarray(base.convert("RGB"), np.float32)


def vignette(img, strength=0.55):
    r = radial(W / 2, H * 0.45, W * 0.75)
    img = img * (1 - np.clip(r, 0, 1)[..., None] ** 2 * strength)
    # darker band under the dock and the top corners for the clock and the buttons
    t = YY / H
    img = img * (1 - np.clip((t - 0.62) / 0.38, 0, 1)[..., None] * 0.55)
    img = img * (1 - np.clip((0.22 - t) / 0.22, 0, 1)[..., None] * 0.35)
    return img


def grade(img, desat=0.45, gamma=1.35, tint=(0.96, 1.0, 1.06)):
    lum = img @ np.array([0.299, 0.587, 0.114], np.float32)
    img = img * (1 - desat) + lum[..., None] * desat
    img = 255 * (np.clip(img, 0, 255) / 255) ** gamma
    return img * np.array(tint, np.float32)


def smog(img, seed, y, spread, colour, strength):
    """A band of smoke or fog hanging in the skyline."""
    n = noise(seed, ((4, 1.0), (10, 0.6), (26, 0.3)))
    band = np.exp(-((YY / H - y) / spread) ** 2)
    return blend(img, colour, np.clip(n * 1.3 - 0.15, 0, 1) * band * strength)


def city_glow(img, y, colour, strength, spread=0.09):
    """The dirty light a city throws onto its own smog, just above the rooftops."""
    band = np.exp(-((YY / H - y) / spread) ** 2) * (0.75 + 0.25 * noise(71, ((5, 1.0), (12, 0.5))))
    return blend(img, colour, band * strength)


def grain(img, seed, amount=3.0):
    rng = np.random.default_rng(seed)
    return img + rng.normal(0, amount, img.shape[:2])[..., None]


def save(img, name):
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(OUT / f"{name}.jpg", quality=92, optimize=True)


def twilight():
    img = gradient([(0.00, (4, 5, 8)), (0.30, (12, 13, 18)), (0.50, (34, 28, 28)),
                    (0.60, (82, 48, 28)), (0.65, (118, 66, 32)), (0.74, (30, 20, 16)), (1.0, (4, 3, 3))])
    clouds = noise(3)
    band = np.exp(-((YY / H - 0.40) / 0.12) ** 2)
    img = blend(img, (20, 18, 20), np.clip((clouds - 0.40) * 2.4, 0, 1) * band * 0.95)
    img = blend(img, (150, 84, 40), np.clip((clouds - 0.64) * 3, 0, 1) * band * 0.25)
    # a pale moon rising
    m = radial(W * 0.68, H * 0.26, 34)
    img = blend(img, (176, 150, 120), np.clip(1.6 - m * 1.6, 0, 1) * 0.7)
    img = blend(img, (180, 140, 140), np.exp(-m * 0.6) * 0.18)
    img = city_glow(img, 0.60, (120, 74, 40), 0.55, 0.10)
    img = paste(img, skyline(21, H * 0.70, 260, (30, 24, 26, 255), ((230, 160, 90), 0.10)))
    img = paste(img, skyline(22, H * 0.78, 330, (14, 11, 12, 255), ((230, 150, 80), 0.14), landmark=True))
    img = smog(img, 51, 0.68, 0.10, (60, 40, 28), 0.75)
    img = paste(img, skyline(23, H * 0.90, 230, (5, 4, 5, 255), ((220, 140, 70), 0.08)))
    img = smog(img, 52, 0.86, 0.08, (26, 20, 18), 0.6)
    birds = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(birds)
    rnd = random.Random(5)
    for _ in range(14):
        small_bat(bd, rnd.uniform(W * 0.36, W * 0.62), rnd.uniform(H * 0.30, H * 0.46), rnd.uniform(7, 15),
                  (20, 12, 18, 255))
    img = paste(img, birds)
    return grain(grade(vignette(img, 0.55), desat=0.4, gamma=1.12), 1)


def signal():
    img = gradient([(0.00, (2, 3, 5)), (0.35, (7, 9, 14)), (0.65, (12, 14, 20)), (1.0, (3, 3, 5))])
    clouds = noise(8)
    band = np.exp(-((YY / H - 0.30) / 0.20) ** 2)
    img = blend(img, (20, 23, 30), np.clip((clouds - 0.40) * 2.2, 0, 1) * band)
    # full moon behind thin cloud, far right
    m = radial(W * 0.84, H * 0.30, 46)
    img = blend(img, (150, 156, 164), np.clip(1.5 - m * 1.5, 0, 1) * 0.45)
    img = blend(img, (120, 132, 150), np.exp(-m * 0.5) * 0.20)
    # the searchlight beam from a rooftop to the clouds
    sx, sy = W * 0.40, H * 0.655
    tx, ty = W * 0.31, H * 0.37
    vx, vy = tx - sx, ty - sy
    L = math.hypot(vx, vy)
    ux, uy = vx / L, vy / L
    along = (XX - sx) * ux + (YY - sy) * uy
    across = np.abs(-(XX - sx) * uy + (YY - sy) * ux)
    width = 8 + along * 0.17
    beam = np.clip(1 - across / width, 0, 1) ** 1.5 * (along > 0) * (along < L)
    img = blend(img, (236, 226, 180), beam * 0.34 * (0.6 + 0.4 * clouds))
    # the lit disc on the cloud with the bat cut out of it
    disc = radial(tx, ty, 175)
    glow = np.clip(1.15 - disc, 0, 1) ** 0.8
    img = blend(img, (240, 224, 150), glow * (0.55 + 0.35 * clouds))
    img = blend(img, (220, 200, 120), np.exp(-disc * 1.6) * 0.18)
    bat = Image.new("L", (W * SS, H * SS), 0)
    ImageDraw.Draw(bat).polygon([(px * SS, py * SS) for px, py in bat_polygon(tx, ty + 8, 270)], fill=255)
    bat = np.asarray(bat.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.9)), np.float32) / 255
    img = blend(img, (24, 22, 26), bat * np.clip(glow * 1.4, 0, 1) * 0.92)
    img = city_glow(img, 0.58, (64, 58, 50), 0.6, 0.11)
    img = paste(img, skyline(31, H * 0.70, 280, (12, 14, 19, 255), ((210, 170, 100), 0.08)))
    img = smog(img, 61, 0.66, 0.09, (22, 24, 28), 0.7)
    img = paste(img, skyline(32, H * 0.80, 330, (11, 13, 19, 255), ((240, 196, 110), 0.12), landmark=True))
    # the rooftop with the searchlight
    roof = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    rd = ImageDraw.Draw(roof)
    S = lambda v: v * SS
    rd.rectangle([S(sx - 80), S(sy + 10), S(sx + 60), S(H)], fill=(6, 7, 10, 255))
    rd.ellipse([S(sx - 16), S(sy - 12), S(sx + 16), S(sy + 14)], fill=(30, 30, 30, 255))
    rd.polygon([(S(sx - 8), S(sy + 10)), (S(sx - 18), S(sy + 30)), (S(sx + 18), S(sy + 30)), (S(sx + 8), S(sy + 10))],
               fill=(14, 14, 16, 255))
    img = paste(img, roof.resize((W, H), Image.LANCZOS))
    img = blend(img, (255, 240, 190), np.exp(-radial(sx, sy, 22)) * 0.6)
    img = paste(img, skyline(33, H * 0.92, 220, (4, 5, 7, 255), ((230, 180, 100), 0.06)))
    return grain(grade(vignette(img, 0.55), desat=0.35, gamma=1.12), 2)


def rain():
    img = gradient([(0.00, (3, 4, 6)), (0.45, (10, 13, 18)), (0.70, (14, 17, 22)), (1.0, (3, 3, 4))])
    clouds = noise(13)
    img = blend(img, (18, 22, 28), np.clip((clouds - 0.35) * 2, 0, 1) * 0.9)
    # a lightning flash lighting one cloud bank from behind
    img = blend(img, (130, 150, 190), np.exp(-radial(W * 0.22, H * 0.24, 260) ** 2) * clouds * 0.45)
    bolt = Image.new("L", (W * SS, H * SS), 0)
    bd = ImageDraw.Draw(bolt)
    rnd = random.Random(4)
    x, y = W * 0.20, H * 0.18
    pts = [(x, y)]
    while y < H * 0.58:
        x += rnd.uniform(-26, 22)
        y += rnd.uniform(20, 42)
        pts.append((x, y))
    bd.line([(px * SS, py * SS) for px, py in pts], fill=255, width=3 * SS, joint="curve")
    b = np.asarray(bolt.resize((W, H), Image.LANCZOS), np.float32) / 255
    halo = np.asarray(Image.fromarray((b * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)), np.float32) / 255
    img = blend(img, (170, 190, 255), np.clip(halo * 5, 0, 1) * 0.55)
    img = blend(img, (236, 242, 255), b)
    img = blend(img, (150, 170, 220), np.exp(-radial(W * 0.20, H * 0.30, 420) ** 2) * 0.18)
    img = city_glow(img, 0.58, (52, 58, 66), 0.55, 0.11)
    img = paste(img, skyline(41, H * 0.68, 290, (26, 32, 42, 255), ((150, 180, 210), 0.06)))
    img = paste(img, skyline(42, H * 0.79, 340, (12, 15, 20, 255), ((214, 186, 120), 0.10), landmark=True))
    # mist over the streets
    img = blend(img, (40, 48, 58), np.exp(-((YY / H - 0.80) / 0.07) ** 2) * (0.3 + 0.4 * noise(17)))
    img = paste(img, skyline(43, H * 0.92, 230, (4, 5, 7, 255), ((200, 170, 110), 0.05)))
    # rain streaks, slanted
    streaks = Image.new("L", (W, H), 0)
    sd = ImageDraw.Draw(streaks)
    rnd = random.Random(9)
    for _ in range(2600):
        x0, y0 = rnd.uniform(-200, W), rnd.uniform(-60, H)
        ln = rnd.uniform(18, 46)
        sd.line([(x0, y0), (x0 + ln * 0.28, y0 + ln)], fill=rnd.randint(40, 120), width=1)
    s = np.asarray(streaks, np.float32) / 255
    img = blend(img, (130, 142, 158), s * 0.45)
    return grain(grade(vignette(img, 0.55), desat=0.45, gamma=1.15), 3, 4.0)


SCENES = {
    "01-gotham-last-light": ("Gotham, last light", twilight),
    "02-the-signal": ("The signal is lit", signal),
    "03-midnight-rain": ("Midnight rain over Gotham", rain),
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, (caption, fn) in SCENES.items():
        save(fn(), name)
        lines.append(f"{name}.jpg\t{caption}")
        print("wrote", name)
    (OUT / "captions.txt").write_text("\n".join(lines) + "\n")
