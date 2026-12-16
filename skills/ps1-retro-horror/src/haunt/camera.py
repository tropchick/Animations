"""Camera plans. All clocks are in unscaled local seconds; cuts are not interpolated."""

from math import sin, pi, atan, tan, degrees, radians
import numpy as np
from .math3 import v, unit, Y, X, curve, ramp, clamp, s

MODES = ("lock", "push", "track", "cctv", "keys", "first", "third", "chase", "reveal", "detail")


def camera(shot, t, duration, marks=None, portrait=False):
    mode = shot.get("mode", "keys")
    if mode not in MODES:
        raise ValueError(f"camera.mode must be in {MODES}")
    keys = shot.get("vertical") if portrait and shot.get("vertical") else shot.get("keys")
    if keys:
        choice = curve(
            t,
            [(q[0], v([*q[1], *q[2], q[3], q[4] if len(q) > 4 else 0])) for q in keys],
            shot.get("smooth", True),
        )
        eye, aim, fov, roll = choice[:3], choice[3:6], float(choice[6]), radians(choice[7])
    else:
        eye = v(shot.get("eye", (2.4, 1.4, 4.0)))
        aim = v(shot.get("aim", (0, 1.1, 0)))
        fov = shot.get("fov", 42.0)
        roll = radians(shot.get("roll", 0))
    u = clamp(t / max(0.001, duration))
    if mode in ("push", "reveal"):
        eye = eye + (aim - eye) * s(u) * shot.get("push", 0.22)
    if mode == "track":
        delta = v(shot.get("move", (1.0, 0, 0))) * (s(u) if shot.get("smooth", False) else u)
        eye = eye + delta
        aim = aim + delta
    if mode in ("first", "third", "chase") and shot.get("target"):
        target = marks[shot["target"]]
        head = v(target["head"])
        forward = unit(v(shot.get("forward", target.get("forward", (0, 0, -1)))))
        if mode == "first":
            eye = v(target.get("eyes", head)) + forward * 0.194
            aim = eye + forward * 3 + v(shot.get("offset", (0, 0, 0)))
        else:
            aim = head + v(shot.get("offset", (0, -0.303, 0)))
            eye = aim - forward * shot.get("distance", 3.3) + v(shot.get("boom", (0.544, 0.43, 0)))
    if mode == "chase" or shot.get("handheld"):
        strength = shot.get("handheld", 0.74)
        eye += v(0.021 * sin(t * 8.46), 0.055 * sin(t * 13.39), 0.035 * sin(t * 11.72)) * strength
        roll += 0.0205 * sin(t * 7.9) * strength
    if mode == "cctv" and (not keys or len(keys) == 1):
        aim += X * shot.get("pan", 0) * sin(2 * pi * u)
    # A fallback for a rough portrait board, not a substitute for re-blocking.
    if portrait and not shot.get("vertical"):
        fov = min(100.0, degrees(2 * atan(tan(radians(fov) / 2) * 1.44)))
    return dict(eye=eye, aim=aim, fov=fov, roll=roll)
