"""Generate original tileable or UV-mapped surface plates. No external fonts or images."""

from functools import lru_cache
import random
import math
from PIL import Image, ImageDraw, ImageFont
import numpy as np

# Layers in one nearest-neighbour array. Native sizes are powers of two.
NAMES = (
    "plain",
    "wear",
    "coat",
    "rust",
    "steel",
    "floor",
    "wall",
    "rubber",
    "skin",
    "hair",
    "linen",
    "wood",
    "cement",
    "road",
    "tree",
    "leaf",
    "monster",
    "dead",
    "bark",
    "speck",
    "cycle",
    "label",
    "panel",
    "bill",
    "way",
    "town",
    "price",
    "warning",
    "exit",
    "soot",
    "locker",
    "house",
    "script",
    "wet",
    "denim",
    "red",
    "duct",
    "wetglass",
    "asphalt",
    "steel_dark",
)
INDEX = {name: i for i, name in enumerate(NAMES)}
SMALL = {
    "plain",
    "hair",
    "coat",
    "leaf",
    "skin",
    "rubber",
    "linen",
    "wear",
    "denim",
    "dead",
    "monster",
    "speck",
    "red",
}
LARGE = {
    "floor",
    "wall",
    "rust",
    "panel",
    "road",
    "bill",
    "way",
    "town",
    "price",
    "warning",
    "exit",
    "house",
    "script",
    "asphalt",
}


def size(name):
    return 256 if name in LARGE else 64 if name in SMALL else 128


@lru_cache(maxsize=256)
def color(x):
    if isinstance(x, str):
        y = x.lstrip("#")
        return tuple(int(y[i : i + 2], 16) / 255 for i in [0, 2, 4])
    return x


def plate(name, seed=66):
    n = size(name)
    rng = np.random.default_rng(seed + INDEX[name] * 311)
    r = random.Random(seed + INDEX[name] * 1033)
    y, x = np.mgrid[:n, :n]

    def noise(k):
        a = rng.standard_normal((k, k))
        box = Image.fromarray(np.float32(a))
        return np.asarray(box.resize((n, n), Image.Resampling.BILINEAR))

    def shaded(g):
        return np.repeat(g[:, :, None], 3, axis=2).astype(float)

    def rgb(a):
        return Image.fromarray(np.uint8(np.clip(a, 0, 255)))

    def label(draw, xy, string, ink, h, anchor="mm"):
        font = ImageFont.load_default(size=h)
        draw.text(xy, string, font=font, fill=ink, anchor=anchor, stroke_width=0)

    a = noise(5)
    b = noise(17)
    c = noise(n // 2)
    d = noise(n)
    base = shaded(211 + a * 12 + b * 10 + c * 12 + d * 8)
    if name == "plain":
        return Image.new("RGB", (n, n), "white")
    if name in ("wear", "steel", "ruby", "steel_dark", "dead", "wetglass"):
        base += np.sin(y * 0.30)[:, :, None] * 5
        base *= np.where((a + b + c * 0.6) > 2.24, 0.62, 1)[:, :, None]
        if name == "wetglass":
            base = shaded(130 + 4 * a + b * 20 + d * 10)
            for i in range(50):
                xx = r.randrange(n)
                yy = r.randrange(n)
                base[yy : yy + r.randint(2, 22), xx] += r.randint(26, 80)
        if name == "steel_dark":
            base *= 0.67
    if name in ("coat", "linen", "denim", "red"):
        base = shaded(224 + a * 9 + b * 10 + c * 7 + d * 7 - ((x + y) % 3 == 0) * 7)
        base *= np.where((a + b * 0.7 + c * 0.45) > 2.2, 0.72, 1)[:, :, None]
        if name == "coat":
            base *= (1 - 0.20 * (y / n) ** 6)[:, :, None]
            base += np.maximum(0, (c + b * 0.35 - 1.6) * 26)[:, :, None]
            folds = np.sin((x + a * 3.2 + y * 0.375) * 0.49)
            base += (folds * 12 + c * 6 + a * 5 - (b + 0.6 * c > 1.75) * 42)[:, :, None]
    if name in ("skin", "monster"):
        base = shaded(229 + a * 6 + b * 5 + c * 6 + d * 3)
        if name == "monster":
            base[:, :, 0] += np.maximum(0, b + c * 0.5) * 7
            veins = (np.abs(b * 0.7 + a * 0.6) < 0.08) & (d > -0.7)
            base[veins] *= [0.93, 0.84, 0.83]
            base += np.clip(11 * a + 11 * b + 8 * c, -48, 20)[:, :, None]
        else:
            base[:, :, 1:] -= np.maximum(0, b + c * 0.35 - 1.4)[:, :, None] * 14
    if name in ("hair", "bark", "tree", "wood"):
        grain = np.repeat(rng.normal(size=(1, n)), n, axis=0)
        idx = (x + (a * 1.35).astype(int)) % n
        base = shaded(191 + grain[y, idx] * 23 + a * 24 + b * 20 + c * 15)
        if name == "bark":
            base *= (np.where((idx + 3) % 7 == 0, 0.6, 1))[:, :, None]
    if name in ("cement", "wall", "road", "asphalt", "soot", "house", "duct"):
        base = shaded(178 + a * 19 + b * 19 + c * 14 + d * 10)
        base *= np.where(a + b * 0.85 + c * 0.35 > 1.3, 0.73, 1)[:, :, None]
        if name == "wall":
            gr = (x % 64 < 2) | (y % 32 < 2)
            base[gr] *= 0.44
            base[(x % 64 == 2) | (y % 32 == 2)] += 16
            base *= np.where((y > 175) & (y < 193), 0.45, 1)[:, :, None]
        if name == "house":
            gr = (x % 128 < 3) | (y % 86 < 2)
            base[gr] *= 0.56
            for _ in range(30):
                xx = r.randrange(n)
                yy = r.randrange(n)
                base[yy : yy + r.randint(4, 70), xx : xx + r.randint(2, 10)] *= r.uniform(
                    0.56, 0.91
                )
        if name == "road":
            base[:, 6:10] += [55, 56, 37]
            base[:135, 119:126] += [60, 56, 25]
            base[:, -10:-6] += [48, 52, 32]
        if name == "asphalt":
            base = np.minimum(255, base * 1.03)
        if name == "duct":
            base[y % 8 < 3] *= 0.44
    if name in ("rust", "locker"):
        edge = np.minimum.reduce([x, y, n - 1 - x, n - 1 - y]) / n
        ox = (0.3 * b + 0.24 * c + 0.20 * d + 0.27 * a) + np.exp(-edge * 26) * 1.6
        for _ in range(n // 7):
            xx = r.randrange(n)
            yy = r.choice((0, r.randrange(n), n - r.randrange(1, n // 8)))
            w = r.randrange(1, max(2, n // 30))
            h = r.randrange(2, n // 2)
            ox += (
                np.exp(-(((x - xx) / (w * 0.73)) ** 2))
                * np.maximum(0, 1 - (y - yy) / h)
                * (y >= yy)
                * r.uniform(0.65, 1.9)
            )
        rust = np.asarray([134, 72, 37])[None, None, :] + shaded(b * 13 + d * 11)
        base = shaded(207 + a * 12 + b * 12 + c * 8 + d * 8)
        f = np.clip((ox - 1.01) * 1.45, 0, 1)[:, :, None]
        base = base * (1 - f) + rust * f
        base[ox > 1.68] *= 0.54
        base[edge <= 0.005] *= 0.57
    if name == "floor":
        joint = (x % 128 < 3) | (y % 128 < 3)
        chip = (
            np.minimum.reduce([x % 128, y % 128, 127 - x % 128, 127 - y % 128]) < 4 + 2 * b + 2 * c
        ) & (d > 0.1)
        check = (x // 128 + y // 128) % 2 == 0
        base = np.where(
            check[:, :, None], np.array([164, 165, 130]), np.array([41, 46, 46])
        ).astype(float)
        base += shaded(8 * a + 8 * b + 6 * c + 6 * d)
        base[joint | chip] = [46, 46, 35]
        base[(x % 128 == 4) | (y % 128 == 5)] *= 1.24
    if name == "wet":
        base = shaded(126 + 25 * a + 20 * b + 17 * c + 8 * d)
    if name == "speck":
        base = shaded(125 + 25 * a + 20 * b + 24 * c + 46 * d)
    if name == "leaf":
        base = shaded(166 + a * 24 + b * 23 + c * 24 + d * 9)
    im = rgb(base)
    draw = ImageDraw.Draw(im)
    if name in ("floor", "wall", "road", "cement", "house", "rust", "locker", "dead", "asphalt"):
        for i in range(19 if name != "floor" else 6):
            xx = r.randrange(n)
            yy = r.randrange(n)
            ink = (
                r.choice([(57, 55, 47), (82, 64, 47), (106, 92, 76)])
                if name != "floor"
                else (67, 69, 55)
            )
            for j in range(r.randint(1, 9)):
                nx = xx + r.randint(-4, 7)
                ny = yy + r.randint(1, 8)
                draw.line([xx, yy, nx, ny], ink, width=1)
                xx, yy = nx, ny
    if name == "cycle":
        draw.rectangle((0, 0, n, n), "#192329")
        for q in range(8):
            draw.rectangle((14 + 13 * q, 15, 18 + 13 * q, 23), "#ee6241" if q == 3 else "#647666")
        label(draw, (64, 63), " 06 ", "#ff9057", 60)
        label(draw, (64, 108), "DRY    ·    MIN", "#b5b185", 12)
    if name == "panel":
        draw.rectangle((0, 0, n, n), "#353e38")
        draw.rectangle((5, 5, n - 6, n - 6), outline="#a6ae8f", width=3)
        label(draw, (125, 55), "WASH   /   DRY", "#dce2c4", 24)
        for i, word in enumerate(["NORMAL", "HOT", "COLD"]):
            label(draw, (24, 116 + i * 41), word, "#d7dbc0", 18, "lm")
            draw.rectangle(
                (155, 103 + i * 41, 228, 129 + i * 41), "#8e4838" if i == 1 else "#748072"
            )
    if name in ("label", "exit", "bill", "way", "town", "price", "warning", "script"):
        bg, fg, text, lower, sz = {
            "label": ("#d0c29a", "#523d2e", "CAUTION", "UNPLUG FIRST", 20),
            "exit": ("#163f36", "#dbffbc", "EXIT", "<   <   <", 81),
            "bill": ("#b7b391", "#2f4543", "NIGHT", "LAUNDRY", 60),
            "script": ("#1a2c2d", "#b7edbd", "WASH", "24  /  7", 61),
            "way": ("#567362", "#dfd8b8", "NORTH", "BYPASS  9", 53),
            "town": ("#ced0b4", "#2e3531", "NO ENTRY", "ZONE 04", 45),
            "price": ("#d2b077", "#752d2e", "25¢", "PER CYCLE", 84),
            "warning": ("#e9bb60", "#241e1a", "DANGER", "KEEP OUT", 46),
        }[name]
        draw.rectangle((0, 0, n, n), bg)
        draw.rectangle((5, 5, n - 6, n - 6), outline=fg, width=max(2, n // 68))
        label(draw, (n // 2, int(n * 0.41)), text, fg, sz)
        label(draw, (n // 2, int(n * 0.73)), lower, fg, sz // 2)
    if name in (
        "cycle",
        "label",
        "panel",
        "bill",
        "way",
        "town",
        "price",
        "warning",
        "exit",
        "script",
    ):
        raw = np.asarray(im).astype(float)
        raw *= np.clip(0.95 + a * 0.035 + b * 0.042 + c * 0.06 + d * 0.025, 0.55, 1.1)[:, :, None]
        im = rgb(raw)
    return im


def atlas(seed=66):
    return np.stack(
        [np.asarray(plate(k, seed).resize((256, 256), Image.Resampling.NEAREST)) for k in NAMES]
    )


def gallery(out):
    canvas = Image.new("RGB", (8 * 140, 5 * 152), "#111b1f")
    draw = ImageDraw.Draw(canvas)
    for i, k in enumerate(NAMES):
        x, y = i % 8 * 140, i // 8 * 152
        canvas.paste(plate(k).resize((128, 128), Image.Resampling.NEAREST), (x + 6, y + 5))
        draw.text(
            (x + 6, y + 134),
            f"{k}  {size(k)}",
            (200, 210, 203),
            font=ImageFont.load_default(size=11),
        )
    canvas.save(out)
