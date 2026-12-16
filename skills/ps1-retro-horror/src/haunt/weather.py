"""Frame-addressable wind, atmospheric motes, practical light failure & sky."""

import math
from functools import lru_cache
import numpy as np
from .math3 import v, clamp, s, ramp, unit, cross, mix, Y, X
from .mesh import STRIDE
from .materials import INDEX, color


def ballast(t, amount=1.0, pulses=()):
    bright = 0.978 + 0.019 * math.sin(50.0 * t) + 0.015 * math.sin(17.2 * t)
    for start, duration, depth in pulses:
        if start <= t <= start + duration:
            p = (t - start) / duration
            bright *= 1 - depth * min(1, p * 9, (1 - p) * 9)
    return mix(1, clamp(bright, 0.07, 1.06), amount)


def sky(hour, storm=0.0):
    intensity = s((math.sin((hour - 6) * math.pi / 12) + 0.19) / 1.1)
    dawn = math.exp(-(((hour - 6.5) / 1.5) ** 2)) + math.exp(-(((hour - 17.5) / 1.5) ** 2))
    haze = (
        mix(v(0.079, 0.134, 0.168), v(0.63, 0.71, 0.72), intensity) + v(0.16, 0.047, -0.034) * dawn
    )
    ambient = mix(v(0.23, 0.29, 0.34), v(0.61, 0.65, 0.68), intensity) + dawn * v(0.12, 0.03, -0.05)
    return {
        "fog_color": haze * (1 - 0.26 * storm),
        "ambient": ambient * (1 - 0.11 * storm),
        "key_pos": (math.cos(hour / 12 * math.pi) * 9, 3 + 9 * intensity, -3),
        "key_aim": (0, 0, 0),
        "key": mix(v(0.51, 0.68, 0.85), v(1.0, 0.98, 0.83), intensity) * (1 - 0.28 * storm),
        "wetness": clamp(0.065 + storm * 0.88),
    }


@lru_cache(maxsize=24)
def field(n, seed):
    return np.random.default_rng(seed).random((n, 7))


def scatter(f, t, kind, amount, center, size, seed=0, wind=0.31):
    """Actual world-space quads; depth tested with walls/characters. No rendered overlay."""
    if amount <= 0 or kind == "clear":
        return
    rates = {
        "rain": (1400, 7.8, 0.221, 0.0085, "#c7e7e7", 0.73),
        "snow": (1170, 0.52, 0.025, 0.014, "#dfecdf", 0.79),
        "dust": (460, -0.035, 0.013, 0.008, "#fff6b8", 0.45),
        "ash": (790, 0.34, 0.026, 0.014, "#cdc7bc", 0.69),
    }
    cap, fall, height, width, tint, alpha = rates[kind]
    n = int(cap * min(3.0, amount))
    if n == 0:
        return
    seed_data = field(cap * 3, seed)[:n]
    dims = v(size)
    drift = seed_data[:, :3].copy()
    speed = seed_data[:, 3] * 0.71 + 0.7
    drift[:, 1] -= t * speed * fall / dims[1]
    drift[:, 0] += t * wind / dims[0]
    if kind != "rain":
        drift[:, 0] += np.sin(t * speed + seed_data[:, 4] * 7.0) * 0.2 / dims[0]
        drift[:, 2] += np.cos(t * speed + seed_data[:, 5] * 7.0) * 0.14 / dims[2]
    p = v(center) + (np.mod(drift, 1.0) - 0.5) * dims
    right = unit(cross(v(f.aim) - v(f.eye), Y), X)
    h = (
        (height * (0.35 + seed_data[:, 4]))[:, None] * v(-wind / max(0.16, abs(fall)), 1, 0)
        if kind == "rain"
        else (height * (0.41 + seed_data[:, 4]))[:, None] * Y
    )
    w = (width * (0.45 + seed_data[:, 5]))[:, None] * right
    out = np.zeros((n, 6, STRIDE), "f4")
    out[:, :, :3] = np.stack([p - w, p + w, p + h + w, p - w, p + h + w, p + h - w], axis=1)
    out[:, :, 4] = 1
    out[:, :, 8] = INDEX["plain"]
    out[:, :, 9:12] = color(tint)
    out[:, :, 12] = 1.06
    distance = np.linalg.norm(p - v(f.eye), axis=1)
    out[:, :, 14] = (
        alpha * (0.25 + 0.75 * seed_data[:, 6]) * np.clip((distance - 0.42) / 1.44, 0, 1)
    )[:, None]
    f.alpha.blocks.append(out.reshape(-1, STRIDE))
