"""Reusable, metrically scaled practicals. All fronts face local +Z."""

from math import pi, cos, sin
import random
from functools import lru_cache
from .mesh import Mesh
from .math3 import *
from .human import shade

RUST = "#ab9e82"
IRON = "#596364"
CREAM = "#c8c8a9"
BLACK = "#161d20"
WHITE = "#ffffff"


def square_to_hole(g, centre, r, w, c, mat="rust", n=16):
    outer = []
    inner = []
    for i in range(n):
        a = 2 * pi * i / n
        d = v(cos(a), sin(a), 0)
        outer.append(centre + d * (w / max(abs(d[0]), abs(d[1]))))
        inner.append(centre + d * r)
    for i in range(n):
        j = (i + 1) % n
        g.face([outer[i], outer[j], inner[j], inner[i]], c, mat)


def dryer(g, active=False, serial=0):
    """1.46 m wide industrial machine. Door pivot at (0.585, 1.13, .065)."""
    body = "#b6bea0"
    g.box((0, 1.228, -1.03), (1.45, 2.38, 0.13), body, "rust")
    for sgn in (-1, 1):
        g.box((sgn * 0.705, 1.195, -0.5), (0.04, 2.39, 1.0), body, "rust")
    g.box((0, 0.245, -0.44), (1.45, 0.429, 0.884), body, "rust")
    g.box((0, 2.098, -0.44), (1.45, 0.56, 0.884), body, "rust")
    g.box((0, 2.571, -0.5), (1.45, 0.356, 0.99), "#888c75", "rust")
    g.box((0, 0.079, 0.01), (1.45, 0.104, 0.04), "#43453d", "steel")
    g.box((0, 0.254, 0.013), (1.12, 0.111, 0.023), "#686f5d", "duct")
    # Oxidation from the vents leaches onto the plinth. Seed each housing independently.
    drip = random.Random(2221 + serial)
    for i in range(27):
        x = drip.uniform(-0.592, 0.592)
        y = drip.choice((0.194, 0.411))
        length_ = drip.uniform(0.019, 0.085 if y < 0.21 else 0.098)
        width = drip.uniform(0.006, 0.019)
        g.tri(
            [(x - width, y, 0.009), (x - 0.005, y - length_, 0.009), (x + width, y, 0.009)],
            drip.choice(("#9a5a35", "#82512c", "#74372b", "#ae764a")),
            "rust",
        )
    centre = v(0, 1.13, 0)
    square_to_hole(g, centre, 0.533, 0.724, body)
    g.ring(centre + 0.022 * Z, 0.644, 0.519, 0.058, "#b5b39a", "rust")
    g.ring(centre + 0.043 * Z, 0.56, 0.507, 0.066, "#5b635b", "rubber")
    g.ring(centre - 0.413 * Z, 0.537, 0.504, 0.913, "#303734", "duct")
    for k in range(4):
        g.ring(centre - (0.12 + 0.21 * k) * Z, 0.515, 0.494, 0.032, "#46493c", "steel_dark")
    g.rod(centre - 0.88 * Z, centre - 0.86 * Z, 0.512, "#080e10", "duct", n=16)
    g.ring(centre - 0.852 * Z, 0.281, 0.264, 0.018, "#38352a", "steel_dark")
    g.box((0, 1.874, 0.025), (1.42, 0.041, 0.045), IRON, "steel")
    g.box((0, 2.353, 0.016), (1.43, 0.034, 0.054), "#818568", "steel")
    g.box((0, 2.132, 0.025), (1.31, 0.353, 0.054), "#3c463c", "steel")
    g.quad((-0.39, 2.132, 0.055), (0.441, 0.252), WHITE, "panel")
    g.quad(
        (0.061, 2.139, 0.058),
        (0.312, 0.228),
        WHITE if active else "#7c8878",
        "cycle",
        glow=1.02 if active else 0.46,
    )
    for x in [0.353, 0.533]:
        g.rod((x, 2.133, 0.05), (x, 2.133, 0.116), 0.071, "#b3af93", "steel", n=10)
        g.box((x, 2.149, 0.122), (0.009, 0.058, 0.013), BLACK, R=rz(serial * 0.35))
    g.box((0, 2.575, 0.007), (1.262, 0.191, 0.049), BLACK, "duct")
    for i in range(8):
        x = 0.672 * (-1 if i % 2 else 1)
        y = [0.131, 0.405, 1.84, 2.319][i // 2]
        g.rod((x, y, 0.008), (x, y, 0.024), 0.014, "#865739", "rust", n=6)
    g.quad((-0.397, 0.441, 0.037), (0.23, 0.105), WHITE, "label", R=rz(-0.06 * serial))
    g.box((0.59, 1.13, 0.074), (0.099, 0.297, 0.09), "#967c5d", "rust")
    for y in (0.995, 1.268):
        g.rod((0.59, y - 0.022, 0.108), (0.59, y + 0.022, 0.108), 0.033, "#aa9480", "steel", n=8)


@lru_cache(maxsize=4)
def trim():
    g = Mesh()
    g.ring((0, 0, 0), 0.594, 0.464, 0.089, "#b9af91", "rust", n=16)
    g.ring((0, 0, 0.048), 0.57, 0.551, 0.028, "#d7d2b0", "steel", n=16)
    g.ring((0, 0, -0.013), 0.48, 0.438, 0.077, "#3f5149", "rubber", n=16)
    g.ring((0, 0, 0.04), 0.464, 0.44, 0.038, "#898a6f", "steel", n=16)
    g.box((-0.509, 0.004, 0.094), (0.076, 0.224, 0.128), "#564c3e", "steel")
    g.box((-0.517, 0.004, 0.152), (0.067, 0.253, 0.061), "#bea882", "rust")
    for k in range(9):
        x = 0.52 * cos(k * 2 * pi / 9)
        y = 0.52 * sin(k * 2 * pi / 9)
        g.rod((x, y, 0.041), (x, y, 0.051), 0.014, "#64452a", "steel_dark", n=6)
    return g.data()


def door_pose(g, angle=0, shift=0):
    return g.at((0.585, 1.13, 0.091 + shift), ry(angle)).at((-0.585, 0, 0))


def dryer_door(g, glass=None, angle=0, shift=0):
    h = door_pose(g, angle, shift)
    h.stamp(trim())
    if glass is None:
        h.rod((0, 0, -0.01), (0, 0, 0.018), 0.446, "#425650", "wetglass", n=16, wet=0.46)
        h.ring((0, 0, 0.029), 0.344, 0.319, 0.018, "#536861", "steel_dark", n=16)
        h.rod((-0.29, 0.245, 0.031), (-0.029, 0.367, 0.031), 0.009, "#b3baa5", "steel", n=5)
        h.rod((-0.28, 0.203, 0.033), (-0.059, 0.32, 0.033), 0.005, "#8ea597", "steel", n=5)
    else:
        t = door_pose(glass, angle, shift)
        t.rod((0, 0, -0.015), (0, 0, 0.01), 0.451, "#779386", "wetglass", n=16, wet=0.4, alpha=0.27)
        t.rod(
            (-0.283, 0.28, 0.015),
            (0.027, 0.385, 0.015),
            0.013,
            "#d0e7ce",
            "plain",
            n=5,
            glow=0.55,
            alpha=0.45,
        )
    return h.point((-0.517, 0, 0.15))


@lru_cache(maxsize=1)
def basket():
    """Tapered wire-weave plastic basket; authored weave, not a transparent box."""
    g = Mesh()
    cream = "#e1d6af"
    for i in range(4):
        w, d = (0.309, 0.228) if i % 2 == 0 else (0.228, 0.309)
        for h in [0, 0.101, 0.21, 0.286]:
            grow = 0.85 + 0.15 * h / 0.286
            m = g.at((0, 0, 0), ry(i * pi / 2))
            m.box(
                (0, h + 0.017, d * grow),
                (
                    2 * w * grow + 0.018,
                    0.035 if h < 0.285 else 0.051,
                    0.021 if h < 0.285 else 0.043,
                ),
                cream,
                "wear",
            )
        for k in range(-4, 5):
            x = k * w / 4.0
            m.beam((x * 0.85, 0.012, d * 0.85), (x, 0.294, d), 0.023, 0.022, cream, "wear")
    g.box((0, 0.017, 0), (0.551, 0.025, 0.401), "#b2ae98", "wear")
    return g.data()


def bundle(g, loc, c, scale=1, spin=0):
    m = g.at(loc, ry(spin), scale)
    m.ball((0, 0.035, 0.01), (0.148, 0.069, 0.089), c, "linen", n=7, m=4)
    m.rod(
        (-0.069, 0.085, -0.037), (0.123, 0.057, 0.024), (0.03, 0.049), shade(c, 0.78), "linen", n=7
    )
    m.rod((-0.119, 0.052, 0.044), (0.017, 0.041, 0.069), 0.043, shade(c, 0.93), "linen", n=6)
    m.ball((-0.077, 0.041, -0.052), (0.077, 0.059, 0.067), c, "linen", n=6, m=4)


def sock(g, start, bottom, side=Z, twist=0):
    """Red knitted prop. Opening stays on the hand until the release frame."""
    d = bottom - start
    c = "#c72b29"
    along = unit(d, -Y)
    right = unit(cross(side, along), X)
    knots = [
        start,
        start + 0.15 * d,
        start + 0.41 * d + right * 0.027,
        start + 0.81 * d - right * 0.016,
        bottom,
        bottom + right * 0.076 + Y * 0.008 * (1.0 - twist),
    ]
    g.rope(
        knots,
        [
            (0.052, 0.028),
            (0.049, 0.024),
            (0.042, 0.02),
            (0.041, 0.025),
            (0.048, 0.038),
            (0.04, 0.023),
        ],
        c,
        "red",
        n=7,
        side=side,
    )
    g.rod(start, start + 0.09 * d, 0.047, shade(c, 0.85), "red", end=0.054, n=8)
    g.ball(knots[-1], (0.04, 0.034, 0.041), c, "red", n=6, m=4)


def fixture(g, length=1.42):
    g.box((0, 0, 0), (0.316, 0.079, length + 0.088), "#bbbfa9", "rust")
    g.box((0, -0.045, 0), (0.302, 0.031, length), "#646c58", "steel")
    for sign in (-1, 1):
        g.box((0, -0.072, sign * (length / 2 - 0.022)), (0.29, 0.084, 0.053), CREAM, "rust")


def bulbs(g, power=1.0, length=1.42, hue="#c4fca7"):
    for x in [-0.081, 0, 0.081]:
        g.rod(
            (x, -0.089, -length / 2 + 0.009),
            (x, -0.089, length / 2 - 0.009),
            0.023,
            shade(hue, power),
            "plain",
            n=6,
            glow=1.24,
        )


def bench(g, count=3):
    for x in (-count * 0.22, count * 0.22):
        g.box((x, 0.23, 0), (0.054, 0.46, 0.39), IRON, "steel_dark")
        g.box((x, 0.025, 0), (0.13, 0.04, 0.48), IRON, "rust")
    g.box((0, 0.397, 0), (count * 0.542, 0.068, 0.126), IRON)
    for i in range(count):
        x = (i - (count - 1) * 0.5) * 0.546
        g.box((x, 0.458, 0.01), (0.523, 0.06, 0.484), "#98514a", "wear")
        g.box((x, 0.696, -0.212), (0.521, 0.482, 0.065), "#87423a", "wear", R=rx(-0.132))
        g.box((x, 0.945, -0.24), (0.502, 0.023, 0.069), "#b7695d", "wear")
        for k in (-1, 1):
            g.box((x + 0.227 * k, 0.566, -0.257), (0.041, 0.456, 0.041), IRON)


def pole_lamp(g, h=4.0, on=True):
    g.rod((0, 0, 0), (0, h, 0), 0.065, IRON, "steel", end=0.046)
    g.rod((0, h - 0.23, 0), (0, h, 0.73), 0.035, IRON)
    g.box((0, h, 0.72), (0.32, 0.097, 0.61), "#6b776e", "rust")
    g.box(
        (0, h - 0.066, 0.72),
        (0.273, 0.056, 0.564),
        "#e6f7bd" if on else "#8a8a78",
        "plain",
        glow=1.18 if on else 0,
    )


def door(g, angle=0.0, w=0.96, h=2.15, mat="rust", c="#7b9b91", hinge=-1):
    for x in (-w / 2 - 0.036, w / 2 + 0.036):
        g.box((x, h / 2, 0), (0.072, h, 0.134), IRON)
    g.box((0, h + 0.042, 0), (w + 0.15, 0.084, 0.13), IRON)
    m = g.at((hinge * w / 2, 0, 0), ry(angle * hinge)).at((-hinge * w / 2, 0, 0))
    m.box((0, h / 2, 0), (w - 0.015, h - 0.026, 0.074), c, mat)
    m.box((0, h * 0.706, 0.041), (w * 0.66, h * 0.19, 0.035), "#192e33", "wetglass")
    m.box((0, h * 0.721, 0.056), (w * 0.61, h * 0.142, 0.024), "#435653", "duct")
    m.box((-hinge * (w * 0.5 - 0.112), 1.0, 0.108), (0.178, 0.033, 0.036), "#c3b991")
    m.rod(
        (-hinge * (w * 0.5 - 0.069), 1.0, 0.039),
        (-hinge * (w * 0.5 - 0.069), 1.0, 0.117),
        0.021,
        "#aaa580",
    )
    return m.point((-hinge * (w * 0.5 - 0.122), 1.0, 0.113))


def car(g, c="#86443b"):
    g.box((0, 0.53, 0), (1.72, 0.60, 3.98), c, "rust")
    g.shape(
        [(0.765, 0.822, 1.51, -0.156), (1.27, 0.712, 0.973, -0.23), (1.34, 0.692, 0.926, -0.22)],
        "#324548",
        "wetglass",
        n=8,
        phase=pi / 8,
    )
    g.box((0, 1.327, -0.237), (1.379, 0.073, 1.874), shade(c, 0.91), "rust")
    for sign in (-1, 1):
        g.box((0, 0.351, 2.0 * sign), (1.78, 0.116, 0.083), "#686a5e", "steel")
        g.box((0, 0.591, 2.0 * sign), (0.773, 0.188, 0.021), IRON, "duct")
        for k in (-1, 1):
            g.box(
                (sign * 0.58, 0.64, 2 * k),
                (0.332, 0.164, 0.03),
                "#e1cf9f" if k > 0 else "#952b2f",
                "steel",
            )
            g.rod(
                (sign * 0.69, 0.315, k * 1.286),
                (sign * 0.918, 0.315, k * 1.286),
                0.315,
                "#24262b",
                "rubber",
                n=12,
            )
            g.rod(
                (sign * 0.877, 0.315, k * 1.286),
                (sign * 0.931, 0.315, k * 1.286),
                0.168,
                "#808579",
                "rust",
                n=10,
            )
        g.box((0.724 * sign, 1.056, -0.228), (0.066, 0.503, 0.085), c, "rust")
        g.box((sign * 0.895, 0.946, 0.633), (0.184, 0.107, 0.131), c, "rust")


def table(g, w=1.45, d=0.73, h=0.75):
    g.box((0, h - 0.031, 0), (w, 0.062, d), "#997652", "wood")
    for x in (-1, 1):
        for z in (-1, 1):
            g.box((x * (w / 2 - 0.053), h / 2, z * (d / 2 - 0.042)), (0.055, h, 0.055), IRON)


def chair(g, c="#78584a"):
    table(g, 0.439, 0.418, 0.455)
    for x in (-0.188, 0.188):
        g.box((x, 0.713, -0.164), (0.048, 0.551, 0.048), c, "wood")
    g.box((0, 0.877, -0.165), (0.45, 0.202, 0.04), c, "wood")


def cot(g):
    g.box((0, 0.513, 0), (0.825, 0.193, 1.994), "#b1b8aa", "linen")
    g.box((0, 0.604, 0.28), (0.843, 0.098, 1.36), "#849b90", "denim")
    g.ball((0, 0.646, -0.652), (0.351, 0.075, 0.212), "#dedfc7", "linen")
    for k in (-1, 1):
        for x in (-0.41, 0.41):
            g.rod((x, 0.015, k * 0.998), (x, 0.941, k * 0.998), 0.026, CREAM, "rust")
        for h in (0.336, 0.727, 0.94):
            g.rod((-0.41, h, k * 0.998), (0.41, h, k * 0.998), 0.021, CREAM, "rust")
        g.box((k * 0.408, 0.393, 0), (0.057, 0.07, 2.063), IRON)


def shelving(g, count=4, seed=8):
    r = random.Random(seed)
    for x in (-0.578, 0.578):
        for z in (-0.184, 0.184):
            g.box((x, 0.985, z), (0.041, 1.97, 0.041), IRON, "rust")
    for j in range(count):
        y = 0.124 + 1.82 * j / count
        g.box((0, y, 0), (1.204, 0.05, 0.402), "#9d9682", "rust")
        for i in range(7):
            if r.random() < 0.54:
                continue
            h = r.uniform(0.111, 0.301)
            m = r.choice(("#944731", "#8a8864", "#929e94", "#665441"))
            g.box((i * 0.159 - 0.473, y + h * 0.5 + 0.025, 0), (0.149, h, 0.235), m, "rust")


def sink(g):
    g.box((0, 0.378, 0), (0.691, 0.756, 0.621), "#9fafa9", "rust")
    g.box((0, 0.792, 0), (0.702, 0.135, 0.651), "#d0cfc2", "wear")
    g.box((0, 0.865, 0), (0.539, 0.012, 0.406), "#525f5c", "steel")
    g.rod((0, 0.844, -0.211), (0, 1.061, -0.211), 0.021, CREAM)
    g.rod((0, 1.05, -0.211), (0, 1.05, -0.04), 0.021, CREAM)


def pump(g):
    g.box((0, 0.496, 0), (0.64, 0.99, 0.583), "#9a493b", "rust")
    g.box((0, 1.291, 0), (0.791, 0.621, 0.605), "#c0c2ae", "rust")
    g.quad((0, 1.293, 0.307), (0.52, 0.317), WHITE, "price")
    g.rope(
        [
            (0.344, 1.45, 0),
            (0.603, 0.939, 0),
            (0.664, 0.175, 0),
            (0.422, 0.223, 0.12),
            (0.372, 0.819, 0.119),
        ],
        [0.024] * 5,
        BLACK,
        "rubber",
    )


def lamp_post(g):
    pole_lamp(g, 4)


def telephone(g):
    g.box((0, 0.06, 0), (0.29, 0.12, 0.19), "#534d42", "wear")
    g.box((0, 0.153, -0.039), (0.36, 0.055, 0.077), BLACK, "rubber")
    for x in (-0.14, 0.14):
        g.ball((x, 0.13, -0.04), (0.055, 0.042, 0.062), BLACK)
    g.ring((0, 0.127, 0.039), 0.052, 0.031, 0.013, CREAM, R=rx(-pi / 2), n=10)


OBJECTS = {
    "dryer": dryer,
    "chair": chair,
    "desk": table,
    "bed": cot,
    "bench": bench,
    "shelf": shelving,
    "lamp": lamp_post,
    "car": car,
    "sink": sink,
    "pump": pump,
    "phone": telephone,
    "door": door,
}


def prop(g, kind, point, yaw=0, scale=1, **kw):
    h = g.at(point, ry(yaw), scale)
    if kind == "basket":
        h.stamp(basket())
    elif kind == "dryer":
        dryer(h, **kw)
        dryer_door(h)
    elif kind in OBJECTS:
        return OBJECTS[kind](h, **kw)
    elif kind == "crate":
        h.box((0, 0.31, 0), (0.67, 0.62, 0.64), "#927452", "wood")
    else:
        raise ValueError(f"No prefab {kind}")
