"""Small flat-shaded triangle builder with local rigid transforms & cached parts."""

from functools import lru_cache
from math import pi, sin, cos
import numpy as np
from .math3 import I, X, Y, Z, v, frame, length, unit, rx, ry, rz
from .materials import INDEX, color

# x,y,z | face normal | UV | layer | sRGB multiplier | glow, wetness, opacity
STRIDE = 15


def geometry(tri, uv):
    tri = np.asarray(tri, dtype="f4").reshape(-1, 3, 3)
    p = tri[:, 1] - tri[:, 0]
    q = tri[:, 2] - tri[:, 0]
    n = np.cross(p, q)
    n /= np.maximum(1e-10, np.linalg.norm(n, axis=1)[:, None])
    result = np.empty((tri.size // 3, 8), dtype="f4")
    result[:, :3] = tri.reshape(-1, 3)
    result[:, 3:6] = np.repeat(n, 3, axis=0)
    result[:, 6:] = np.asarray(uv, dtype="f4").reshape(-1, 2)
    return result


def quads(points, uv=None):
    """Four positions per face, counterclockwise as seen from outside."""
    ids = [0, 1, 2, 0, 2, 3]
    coords = np.asarray(points)[:, ids]
    if uv is None:
        uv = np.tile([[0, 1], [1, 1], [1, 0], [0, 0]], (len(points), 1, 1))
    return geometry(coords, np.asarray(uv)[:, ids])


@lru_cache(maxsize=256)
def cube(rx=1, ry=1, rz=1):
    p = []
    uv = []
    for a, b, n, w, h in (
        (X, Y, Z, rx, ry),
        (-X, Y, -Z, rx, ry),
        (-Z, Y, X, rz, ry),
        (Z, Y, -X, rz, ry),
        (X, -Z, Y, rx, rz),
        (X, Z, -Y, rx, rz),
    ):
        p.append([(n - a - b) * 0.5, (n + a - b) * 0.5, (n + a + b) * 0.5, (n - a + b) * 0.5])
        uv.append([(0, h), (w, h), (w, 0), (0, 0)])
    return quads(p, uv)


@lru_cache(maxsize=256)
def sheet(cols=1, rows=1, tile_x=1, tile_y=1):
    pts = []
    uv = []
    for j in range(rows):
        for i in range(cols):
            xy = [(x / cols, y / rows) for x, y in [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]]
            pts.append([(x - 0.5, y - 0.5, 0) for x, y in xy])
            uv.append([(x * tile_x, (1 - y) * tile_y) for x, y in xy])
    return quads(pts, uv)


@lru_cache(maxsize=512)
def loft(profile, n=10, phase=0, cap=True, repeat=1):
    """Rings (height, halfwidth, halfdepth, [z shift, x shift])."""
    rings = []
    for row in profile:
        h, w, d, *off = row
        dz, dx = (off + [0, 0])[:2]
        rings.append(
            [
                (w * sin(2 * pi * i / n + phase) + dx, h, d * cos(2 * pi * i / n + phase) + dz)
                for i in range(n)
            ]
        )
    pts = []
    uv = []
    for j, (first, last) in enumerate(zip(rings, rings[1:])):
        for i in range(n):
            k = (i + 1) % n
            pts.append([first[i], first[k], last[k], last[i]])
            x = i * repeat / n
            xx = (i + 1) * repeat / n
            y = 1 - j / (len(rings) - 1)
            yy = y - 1 / (len(rings) - 1)
            uv.append([(x, y), (xx, y), (xx, yy), (x, yy)])
    out = quads(pts, uv)
    if not cap:
        return out
    ends = []
    tex = []
    for ring, m in [(rings[0], -1), (rings[-1], 1)]:
        centre = np.mean(ring, axis=0)
        for i in range(n):
            ends.append([centre, ring[i], ring[(i + m) % n]])
            tex.append(
                [(0.5, 0.5)]
                + [
                    (
                        0.5 + 0.5 * sin(2 * pi * j / n + phase),
                        0.5 + 0.5 * cos(2 * pi * j / n + phase),
                    )
                    for j in (i, i + m)
                ]
            )
    return np.concatenate([out, geometry(ends, tex)])


@lru_cache(maxsize=96)
def loop(n, ratio, depth):
    """A hollow ring, centred on XY and looking along Z."""
    faces = []
    uv = []
    for i in range(n):
        a, b = i * 2 * pi / n, (i + 1) * 2 * pi / n
        for w, z, ww, zz in (
            (1, depth, ratio, depth),
            (ratio, -depth, 1, -depth),
            (1, -depth, 1, depth),
            (ratio, depth, ratio, -depth),
        ):
            faces.append(
                [
                    (r * cos(t), r * sin(t), s)
                    for t, r, s in [(a, w, z), (b, w, z), (b, ww, zz), (a, ww, zz)]
                ]
            )
            uv.append([(i / 4, 1), ((i + 1) / 4, 1), ((i + 1) / 4, 0), (i / 4, 0)])
    return quads(faces, uv)


@lru_cache(maxsize=48)
def globe(n, m):
    profile = []
    for j in range(m + 1):
        a = (j / m - 0.5) * pi
        profile.append((sin(a), max(0.002, cos(a)), max(0.002, cos(a))))
    return loft(tuple(profile), n, 0, False)


class Mesh:
    """Append-only context; child transforms share a buffer, not a graphics API."""

    def __init__(self, blocks=None, origin=None, rotation=I, scale=1):
        self.blocks = [] if blocks is None else blocks
        self.o = v(0, 0, 0) if origin is None else origin
        self.R = rotation
        self.scale = scale

    def point(self, p):
        return self.o + (self.R @ p) * self.scale

    def at(self, p=(0, 0, 0), R=I, scale=1):
        return Mesh(self.blocks, self.point(p), self.R @ R, self.scale * scale)

    def data(self):
        return np.concatenate(self.blocks) if self.blocks else np.empty((0, STRIDE), "f4")

    def stamp(self, data, p=(0, 0, 0), R=I, scale=1):
        g = self.at(p, R, scale)
        a = data.copy()
        a[:, :3] = data[:, :3] @ (g.R * g.scale).T + g.o
        a[:, 3:6] = data[:, 3:6] @ g.R.T
        self.blocks.append(a)

    def emit(self, geom, p, dim, R, c, mat, glow=0, wet=0, alpha=1):
        M = self.R @ R
        d = np.asarray(dim)
        q = np.empty((len(geom), STRIDE), dtype="f4")
        q[:, :3] = geom[:, :3] @ (M * (d * self.scale)).T + self.point(p)
        q[:, 3:6] = geom[:, 3:6] @ (M / d).T
        q[:, 6:8] = geom[:, 6:8]
        q[:, 8] = INDEX[mat]
        q[:, 9:12] = color(c)
        q[:, 12:15] = [glow, wet, alpha]
        self.blocks.append(q)

    def box(self, p, size, c, mat="wear", R=I, uv=(1, 1, 1), **fx):
        self.emit(cube(*uv), p, size, R, c, mat, **fx)

    def quad(self, p, size, c, mat="wear", R=I, sub=(1, 1), tile=(1, 1), **fx):
        self.emit(sheet(*sub, *tile), p, (*size, 1), R, c, mat, **fx)

    def face(self, points, c, mat="wear", **fx):
        self.emit(quads([points]), (0, 0, 0), (1, 1, 1), I, c, mat, **fx)

    def tri(self, points, c, mat="wear", **fx):
        self.emit(
            geometry(points, [(0, 1), (1, 1), (0.5, 0)]), (0, 0, 0), (1, 1, 1), I, c, mat, **fx
        )

    def ring(self, p, outer, inner, thick, c, mat="steel", R=I, n=16, **fx):
        self.emit(loop(n, inner / outer, thick * 0.5 / outer), p, (outer,) * 3, R, c, mat, **fx)

    def ball(self, p, radii, c, mat="wear", R=I, n=8, m=5, **fx):
        self.emit(globe(n, m), p, radii, R, c, mat, **fx)

    def shape(
        self, profile, c, mat="wear", p=(0, 0, 0), R=I, n=10, phase=0, cap=True, repeat=1, **fx
    ):
        self.emit(
            loft(tuple(tuple(r) for r in profile), n, phase, cap, repeat),
            p,
            (1, 1, 1),
            R,
            c,
            mat,
            **fx
        )

    def rod(self, a, b, r, c, mat="steel", end=None, n=7, side=X, cap=True, **fx):
        a, b = v(a), v(b)
        axis = b - a
        L = length(axis)
        if L < 1e-7:
            return
        w, d = r if isinstance(r, (tuple, list)) else (r, r)
        end = end if end is not None else r
        we, de = end if isinstance(end, (tuple, list)) else (end, end)
        geom = loft(((0, 1, 1), (1, we / w, de / d)), n, 0, cap)
        self.emit(geom, a, (w, L, d), frame(axis, side), c, mat, **fx)

    def beam(self, a, b, w, d, c, mat="steel", side=X, **fx):
        a, b = v(a), v(b)
        axis = b - a
        L = length(axis)
        if L > 1e-7:
            self.box((a + b) * 0.5, (w, L, d), c, mat, R=frame(axis, side), **fx)

    def rope(self, knots, radii, c, mat="wear", n=8, side=X):
        """Continuous skinned tube through joint centres. Fixed side locks seam."""
        pts = np.asarray(knots, float)
        tang = np.gradient(pts, axis=0)
        theta = np.arange(n) * 2 * pi / n
        strips = []
        for p, t, r in zip(pts, tang, radii):
            right, _, forward = frame(t, side).T
            rx_, rz_ = r if isinstance(r, (tuple, list)) else (r, r)
            strips.append(
                p + np.outer(np.sin(theta), right * rx_) + np.outer(np.cos(theta), forward * rz_)
            )
        p = np.stack(strips)
        nxt = np.roll(p, -1, axis=1)
        faces = np.stack([p[:-1], nxt[:-1], nxt[1:], p[1:]], axis=2).reshape(-1, 4, 3)
        rows = len(p) - 1
        self.emit(quads(faces, _tube_uv(n, rows)), (0, 0, 0), (1, 1, 1), I, c, mat)

    def contact(self, p, rx_, rz_, alpha=0.66):
        """Soft foot contact, used in a separate transparent pass."""
        self.quad(p, (2 * rx_, 2 * rz_), "#121313", "plain", R=rx(-pi / 2), glow=-2, alpha=alpha)


@lru_cache(maxsize=64)
def _tube_uv(n, m):
    return [
        [(i / n, j / m), ((i + 1) / n, j / m), ((i + 1) / n, (j + 1) / m), (i / n, (j + 1) / m)]
        for j in range(m)
        for i in range(n)
    ]
