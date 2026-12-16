"""Tiny deterministic camera, curve, rig and collision helpers. Times are seconds."""

from math import cos, sin, sqrt, tan, radians, atan2, pi
from functools import lru_cache
import numpy as np


def v(*a):
    return np.asarray(a[0] if len(a) == 1 else a, dtype=float)


X, Y, Z = v(1, 0, 0), v(0, 1, 0), v(0, 0, 1)
I = np.eye(3)


def length(a):
    return sqrt(max(0, float(a @ a)))


def unit(a, fallback=Y):
    n = length(a)
    return a / n if n > 1e-8 else fallback


def cross(a, b):
    return v(a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def clamp(x, a=0.0, b=1.0):
    return min(b, max(a, x))


def mix(a, b, u):
    return a + (b - a) * u


def s(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return s((t - a) / (b - a))


def curve(t, keys, smooth=True):
    """Piecewise keys: (seconds, scalar/vector) with held endpoints."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            u = (t - a) / (b - a)
            return mix(x, y, s(u) if smooth else u)
    return keys[-1][1]


def bezier(a, b, c, d, u):
    w = 1 - u
    return a * w**3 + 3 * b * w * w * u + 3 * c * w * u * u + d * u**3


def rx(a):
    c, b = cos(a), sin(a)
    return np.array(((1, 0, 0), (0, c, -b), (0, b, c)))


def ry(a):
    c, b = cos(a), sin(a)
    return np.array(((c, 0, b), (0, 1, 0), (-b, 0, c)))


def rz(a):
    c, b = cos(a), sin(a)
    return np.array(((c, -b, 0), (b, c, 0), (0, 0, 1)))


def frame(axis, side=X):
    """Local Y along axis; prefer local X along side."""
    y = unit(axis)
    ref = side if abs(side @ y) < 0.985 else (Z if abs(Z @ y) < 0.985 else Y)
    z = unit(cross(ref, y))
    return np.column_stack((cross(y, z), y, z))


def look(eye, target, roll=0):
    b = unit(eye - target)
    r = unit(cross(Y, b), X)
    basis = rz(-roll) @ np.array([r, cross(b, r), b])
    m = np.eye(4)
    m[:3, :3] = basis
    m[:3, 3] = -basis @ eye
    return m


def perspective(fov, aspect, near=0.04, far=140):
    f = 1 / tan(radians(fov) / 2)
    return np.array(
        [
            [f / aspect, 0, 0, 0],
            [0, f, 0, 0],
            [0, 0, -(far + near) / (far - near), -2 * near * far / (far - near)],
            [0, 0, -1, 0],
        ]
    )


def lens(eye, aim, fov=42, aspect=16 / 9, roll=0):
    if not 8 <= fov <= 126 or length(eye - aim) < 0.001:
        raise ValueError("Invalid camera: check FOV and target")
    return perspective(fov, aspect) @ look(eye, aim, roll)


def project(vp, p):
    q = vp @ np.append(p, 1)
    if q[3] <= 0:
        return None
    return [float(0.5 + 0.5 * q[0] / q[3]), float(0.5 - 0.5 * q[1] / q[3]), float(q[3])]


def ik(a, b, l1, l2, pole):
    """Analytic two-link IK, no hidden stretch. Returns joint, attainable tip, error."""
    delta = b - a
    n = unit(delta, -Y)
    d = clamp(length(delta), abs(l1 - l2) + 1e-6, l1 + l2 - 1e-6)
    along = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    bend = unit(pole - n * (pole @ n), frame(n)[:, 0])
    tip = a + n * d
    return a + n * along + bend * sqrt(max(0, l1 * l1 - along * along)), tip, length(tip - b)


def route(path, dist):
    """Position & tangent on a polyline (also useful for deterministic pursuit)."""
    if len(path) < 2:
        raise ValueError("a path needs two different points")
    for a, b in zip(path, path[1:]):
        segment = b - a
        d = length(segment)
        if d < 1e-6:
            raise ValueError("zero-length path segment")
        if dist <= d:
            return mix(a, b, clamp(dist / d)), segment / d
        dist -= d
    return b, segment / d


def hitbox(point, radius, lo, hi):
    delta = point - np.clip(point, lo, hi)
    return length(delta) < radius


def go_around(start, goal, boxes, r=0.24):
    """Shortest clear polyline in XZ using expanded boxes. For level floors only."""
    from heapq import heappush, heappop

    rects = [(v(a)[[0, 2]] - r, v(b)[[0, 2]] + r) for a, b in boxes]

    def free(a, b):
        for lo, hi in rects:
            mn, mx = 0, 1
            for i, k in enumerate((0, 2)):
                d = b[k] - a[k]
                if abs(d) < 1e-8:
                    if not lo[i] < a[k] < hi[i]:
                        mn = 2
                    continue
                x, y = (lo[i] - a[k]) / d, (hi[i] - a[k]) / d
                mn, mx = max(mn, min(x, y)), min(mx, max(x, y))
            if mn < mx - 1e-8:
                return False
        return True

    nodes = [start, goal] + [
        v(x, start[1], z) for lo, hi in rects for x in (lo[0], hi[0]) for z in (lo[1], hi[1])
    ]
    heap = [(0, 0, [0])]
    seen = set()
    while heap:
        cost, i, path = heappop(heap)
        if i in seen:
            continue
        if i == 1:
            return [nodes[n] for n in path]
        seen.add(i)
        for j, q in enumerate(nodes):
            if j not in seen and free(nodes[i], q):
                heappush(heap, (cost + length(q - nodes[i]), j, path + [j]))
    raise ValueError("No unobstructed route; change blocking or actor radius.")
