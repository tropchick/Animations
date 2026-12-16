"""Modular, seeded street and room kits. Paths in the central lane are left clear."""

import random
from functools import lru_cache
from .math3 import *
from .mesh import Mesh
from .props import (
    WHITE,
    CREAM,
    IRON,
    BLACK,
    shade,
    bench,
    car,
    cot,
    sink,
    pump,
    door,
    table,
    chair,
    shelving,
    fixture,
    bulbs,
    dryer,
    dryer_door,
    pole_lamp,
    telephone,
    prop,
)
from .weather import sky, ballast, scatter

INTERIORS = (
    "laundromat",
    "apartment",
    "stairwell",
    "basement",
    "school",
    "hospital",
    "lab",
    "factory",
    "shop",
    "tunnel",
    "underground",
    "hall",
)
EXTERIORS = (
    "street",
    "forest",
    "road",
    "apartments",
    "town",
    "industrial",
    "station",
    "crossroads",
)
SETS = INTERIORS + EXTERIORS + ("last-spin",)


@lru_cache(maxsize=24)
def tree(seed=1, kind="pine"):
    r = random.Random(seed)
    g = Mesh()
    h = r.uniform(5.5, 8.6)
    wood = r.choice(("#604c42", "#4e4c40", "#615446"))
    trunk = v(r.uniform(-0.31, 0.31), h, r.uniform(-0.36, 0.36))
    g.rod((0, 0, 0), trunk, 0.169, wood, "bark", end=0.034, n=6)
    if kind == "pine":
        tone = r.choice(("#314b43", "#385446", "#52654a", "#395547", "#2b453c"))
        for i in range(5):
            height = h * (0.284 + 0.136 * i)
            radius = (1.61 - 0.23 * i) * r.uniform(0.82, 1.05)
            core = trunk * 0.075 + v(0, height - 0.41, 0)
            g.rod(
                core,
                core + v(0, h * (0.309 - 0.026 * i), 0),
                radius,
                shade(tone, 0.76 + i * 0.06),
                "leaf",
                end=0.023,
                n=7,
            )
            for k in range(6):
                a = k * pi / 3 + r.uniform(-0.26, 0.26)
                m = g.at(core, ry(a))
                m.tri(
                    [
                        (-0.42 * radius, 0.866, 0.195),
                        (0, -r.uniform(0.1, 0.59), 1.18 * radius),
                        (0.38 * radius, 0.88, 0.422),
                    ],
                    tone,
                    "leaf",
                )
    if kind in ("bare", "birch"):
        for i in range(10):
            a = 2 * pi * i / 6.17
            p = trunk * r.uniform(0.313, 0.94)
            q = p + v(1.37 * cos(a), r.uniform(0.24, 1.31), 1.37 * sin(a))
            u = q + v(0.76 * cos(a + 0.68), r.uniform(0.1, 1.6), 0.66 * sin(a + 0.68))
            g.rod(p, q, 0.055, wood, "bark", end=0.025, n=4)
            g.rod(q, u, 0.026, wood, "bark", end=0.006, n=4)
            g.rod(q, q + v(-0.76 * sin(a), 0.97, 0.56 * cos(a)), 0.03, wood, "bark", end=0.008, n=4)
            if kind == "birch":
                g.ball(
                    u,
                    (0.958, 0.593, 0.963),
                    r.choice(("#445947", "#686d42", "#505d44")),
                    "leaf",
                    n=5,
                    m=3,
                )
    return g.data()


@lru_cache(maxsize=12)
def shrub(seed=1):
    g = Mesh()
    r = random.Random(seed)
    for i in range(11):
        x, z = r.uniform(-0.28, 0.28), r.uniform(-0.23, 0.23)
        h = r.uniform(0.09, 0.54)
        g.tri(
            [
                (x - 0.064, 0, z),
                (x + r.uniform(-0.14, 0.14), h, z + 0.086),
                (x + 0.052, 0, z + 0.079),
            ],
            r.choice(("#7d7846", "#737b45", "#41592e", "#8b8760")),
            "leaf",
        )
    if seed % 3 == 0:
        g.ball((0, 0.12, 0), (0.33, 0.216, 0.29), "#415b3d", "leaf", n=6, m=3)
    return g.data()


def block(g, stories=4, bays=5, seed=8, abandoned=True):
    """Poured concrete core, recesses, sills, boarded flats and individual balconies."""
    r = random.Random(seed)
    w = bays * 1.871
    h = stories * 2.636 + 0.45
    base = r.choice(("#967f66", "#989783", "#a19e8e", "#83948d"))
    g.box((0, h * 0.5, -2.16), (w, h, 4.27), base, "house", uv=(bays, stories, 3))
    g.box((0, h + 0.062, -2.13), (w + 0.276, 0.201, 4.67), "#625d57", "cement", uv=(bays, 1, 3))
    for j in range(stories):
        y = j * 2.636
        g.box((0, y + 0.254, 0.014), (w, 0.267, 0.084), "#6b695e", "cement", uv=(bays, 1, 1))
        for i in range(bays):
            x = (i - (bays - 1) / 2) * 1.871
            if j == 0 and i == bays // 2:
                door(g.at((x, 0, 0.068)), c="#485653")
                g.box((x, 2.38, 0.214), (1.61, 0.14, 0.87), "#686b62", "cement")
                continue
            d = g.at((x, y + 1.564, 0.039))
            d.box((0, 0, 0), (1.332, 1.588, 0.139), "#5a5448", "rust")
            lit = not abandoned and r.random() < 0.16
            d.quad(
                (0, 0, 0.071),
                (1.179, 1.406),
                "#d0b570" if lit else r.choice(("#14202b", "#263237", "#0c1517", "#213336")),
                "wetglass",
                glow=1.1 if lit else 0.11,
            )
            d.box((0, 0.028, 0.091), (0.052, 1.457, 0.028), "#6f776b", "rust")
            d.box((0, 0.364, 0.088), (1.247, 0.044, 0.036), "#777a68", "rust")
            d.box((0, -0.766, 0.132), (1.396, 0.068, 0.228), "#72766b", "cement")
            if abandoned and r.random() < 0.334:
                d.box(
                    (-0.041, r.uniform(-0.28, 0.28), 0.146),
                    (1.41, 0.185, 0.058),
                    "#8f7455",
                    "wood",
                    R=rz(r.uniform(-0.67, 0.67)),
                )
            if i % 3 == 0 and j > 0:
                d.box((0, -1.088, 0.377), (1.611, 0.143, 0.887), "#88877c", "cement")
                d.box((0, -0.749, 0.788), (1.533, 0.615, 0.064), "#758577", "rust")
                d.box((0, -0.28, 0.788), (1.563, 0.051, 0.041), IRON)
                for k in [-0.71, 0, 0.71]:
                    d.box((k, -0.476, 0.798), (0.035, 0.417, 0.05), IRON)
    for i in range(3):
        x = r.uniform(-0.4, 0.4) * w
        g.rod((x, h, -1.641), (x, h + r.uniform(0.48, 2.6), -1.641), 0.043, IRON, n=5)
    for x in (-w / 2 + 0.116, w / 2 - 0.116):
        g.rod((x, 0.118, 0.181), (x, h, 0.181), 0.063, "#66533d", "rust")
    for i in range(stories * 2):
        x = r.uniform(-0.45, 0.45) * w
        g.box(
            (x, r.uniform(0.79, 2.56), 0.011),
            (0.095, r.uniform(0.79, 1.71), 0.029),
            "#4d5044",
            "soot",
        )


def tower(g, seed=2):
    """Factory wall, tank and service pipe."""
    block(g, 2, 4, seed)
    g.rod((3.0, 0, -1.0), (3.0, 11.0, -1.0), 0.86, "#885749", "rust", end=0.5, n=10)
    for y in (7.12, 8.51, 9.95):
        g.rod((3.0, y, -1.0), (3.0, y + 0.36, -1.0), 0.658, "#b3b19c", "rust", n=10)
    g.rod((-3.0, 0, 1.41), (-3.0, 4.31, 1.41), 1.26, "#82897d", "rust", n=12)
    g.rope(
        [
            (-3.0, 3.45, 1.41),
            (-2.01, 3.43, 1.41),
            (1.347, 3.43, 1.41),
            (1.576, 3.148, 1.41),
            (1.576, 0.1, 1.41),
        ],
        [0.181] * 5,
        "#93705c",
        "rust",
    )


def canopy(g):
    g.box((0, 3.111, 0), (6.641, 0.278, 3.469), "#b6b193", "rust")
    g.box((0, 3.211, 1.783), (6.654, 0.18, 0.05), "#b5423c", "wear")
    for sgn in (-1, 1):
        g.box((sgn * 2.79, 1.489, -0.86), (0.201, 2.976, 0.208), CREAM, "rust")
        pump(g.at((sgn * 1.488, 0, 0.082)))
        fixture(g.at((sgn * 1.488, 2.86, 0)))
        bulbs(g.at((sgn * 1.488, 2.86, 0)), 0.54)


def roadside(g, seed=8, theme="crossroads"):
    r = random.Random(seed)
    g.quad(
        (0, -0.035, -9.0),
        (74.0, 78.0),
        "#57583f",
        "cement",
        R=rx(-pi / 2),
        sub=(16, 18),
        tile=(26, 28),
    )
    g.quad(
        (0, 0, -9.0),
        (5.817, 59.0),
        "#737674",
        "road",
        R=rx(-pi / 2),
        sub=(10, 56),
        tile=(1, 14),
        wet=0.85,
    )
    for side in (-1, 1):
        for i in range(6):
            z = 4.5 - 6 * i
            g.box(
                (side * 2.885, 0.027, z), (0.165, 0.102, 5.947), "#87806e", "cement", uv=(1, 1, 5)
            )
            if i % 2 == 1:
                g.rod((side * 3.017, 0, z), (side * 3.017, 0.94, z), 0.045, IRON, "rust", n=5)
                g.box((side * 3.017, 0.879, z), (0.127, 0.208, 0.114), "#dbbc82", "wear")
        for i in range(86 if theme != "street" else 24):
            k = r.uniform(2.62, 5.7)
            z = r.uniform(-23.3, 7.3)
            g.stamp(
                shrub(i % 11), (side * k, -0.004, z), ry(r.random() * 6.28), r.uniform(0.437, 1.66)
            )
            if i % 4 == 0:
                g.ball((side * k, 0.025, z), (0.23, 0.111, 0.149), "#777771", "cement", n=5, m=3)
    for i in range(78):
        if i % 2 == 0 and theme in ("street", "industrial", "apartments"):
            continue
        side = r.choice((-1, 1))
        z = r.uniform(-34.0, 8.66)
        k = r.uniform(3.49, 17.74)
        if theme in ("town", "crossroads", "station", "street") and (
            (side == 1 and -15.53 < z < -3.1) or (side == -1 and -19.0 < z < -8.14)
        ):
            continue
        tree_type = r.choices(("pine", "bare", "birch"), (0.61, 0.26, 0.13))[0]
        g.stamp(
            tree(i % 8, tree_type),
            (side * k, -0.055, z),
            ry(r.random() * 6.0),
            r.uniform(0.725, 1.91),
        )
    if theme not in ("forest", "road"):
        if theme == "industrial":
            tower(g.at((6.974, 0, -8.0), ry(-1.26)), seed)
            tower(g.at((-7.678, 0, -15.925), ry(1.04)), seed + 14)
        else:
            block(g.at((5.726, 0, -9.821), ry(-1.198)), 5, 6, seed)
            block(g.at((-6.113, 0, -13.913), ry(1.09)), 4, 5, seed + 21)
            block(g.at((-2.64, 0, -34.2), ry(0.23)), 6, 8, seed + 49)
        if theme in ("town", "apartments", "street"):
            for side in (-1, 1):
                block(g.at((side * 6.92, 0, 3.135), ry(-side * 1.49)), 4, 5, seed + 3)
        if theme == "station":
            canopy(g.at((-5.49, 0, -1.629), ry(1.38)))
        car(g.at((2.112, 0, -3.217), ry(-0.362), 0.869), "#934837")
        for i in range(14):
            z = r.uniform(-5.0, -1.43)
            g.stamp(shrub(i % 11), (r.uniform(2.2, 3.415), 0, z), ry(r.random() * 5.0), 1.781)
    if theme != "forest":
        pole_lamp(g.at((-2.807, 0, -4.88), ry(1.36)), 3.978, True)
        pole_lamp(g.at((2.716, 0, -15.265), ry(-1.46)), 4.36, True)
        m = g.at((-2.78, 0, 1.384), ry(0.353) @ rz(-0.115))
        m.box((0, 1.165, 0), (0.067, 2.33, 0.056), "#978477", "rust")
        m.box((0, 1.76, 0.036), (1.554, 0.822, 0.094), "#969c82", "rust")
        m.quad((0, 1.76, 0.088), (1.486, 0.761), WHITE, "town")
        for j in range(5):
            z = 6 - j * 9
            g.rod((-3.701, 0, z), (-3.701, 5.307, z), 0.092, "#716052", "bark", end=0.061)
            g.box((-3.701, 4.852, z), (1.18, 0.076, 0.073), IRON)
            for x in (-4.2, -3.2):
                g.rope(
                    [(x, 4.852, z), (x, 4.338, z - 3), (x, 4.338, z - 6), (x, 4.852, z - 9)],
                    [0.016] * 4,
                    BLACK,
                    "rubber",
                    n=4,
                )
    if theme == "crossroads":
        for x, z, k, scale in [
            (-3.79, -7.228, "bare", 1.14),
            (3.862, -1.026, "bare", 1.227),
            (-4.123, -2.081, "pine", 1.125),
            (-3.82, -17.29, "pine", 1.62),
            (4.238, -17.808, "pine", 1.69),
            (-4.9, 1.041, "pine", 1.752),
        ]:
            g.stamp(tree(5, k), (x, 0, z), ry(z), scale)
        for j in range(13):
            m = g.at((2.903, 0.0, -0.05 - 1.736 * j))
            if j < 3 or j > 9:
                continue
            m.box((0.055, 0.384, 0), (0.106, 0.76, 0.09), "#545653", "rust")
            m.box((0, 0.628, 0), (0.083, 0.184, 1.794), "#978573", "rust", R=rx(0.062 * sin(j)))
        for x, z in [
            (-9.387, 1.708),
            (-6.14, 1.09),
            (-3.286, -7.21),
            (-3.44, -17.811),
            (3.588, -16.981),
        ]:
            g.stamp(tree(1, "pine"), (x, 0, z), ry(x), 0.87)
        for i in range(90):
            x = -r.uniform(4.09, 12.919)
            z = r.uniform(-6.811, 3.233)
            g.stamp(shrub(i % 11), (x, -0.013, z), ry(x + z), r.uniform(1.05, 2.34))
        for i in range(7):
            x = 2.141 + (0.051 * i)
            g.rod(
                (x, 0.0, -1.264),
                (x - 0.153, 0.611 + 0.166 * i, -1.263 + i * 0.069),
                0.013,
                "#665c42",
                "bark",
                end=0.003,
                n=4,
            )
    return g


def tunnel(g, seed, subway=False):
    for i in range(13):
        z = 7 - i * 3.21
        g.ring((0, 0.775, z), 3.13, 3.0, 3.225, "#96a39d", "house", n=16)
        g.ring((0, 0.776, z + 1.41), 3.06, 2.91, 0.197, "#604e3d", "rust", n=16)
        m = g.at((0, 3.521, z))
        fixture(m)
        bulbs(m, 0.53 if i % 3 else 0.04)
        for side in (-1, 1):
            g.rod(
                (side * 2.731, 1.97, z + 1.625),
                (side * 2.731, 1.97, z - 1.626),
                0.096,
                "#7c735f",
                "rust",
            )
            if subway:
                g.box((side * 0.82, 0.046, z), (0.089, 0.09, 3.22), IRON)
                g.box((side * 2.225, 0.249, z), (0.89, 0.498, 3.22), "#71695e", "cement")
    g.quad(
        (0, 0, -11.0),
        (6.15, 41.0),
        "#8c897e",
        "cement",
        R=rx(-pi / 2),
        tile=(3, 21),
        sub=(11, 36),
        wet=0.8,
    )
    g.box((0, 1.02, -31.349), (6.0, 5.72, 0.199), "#242c2b", "duct")
    return g


def stair(g):
    for k in range(10):
        y = (k + 1) * 0.177
        z = -1.52 - k * 0.272
        g.box((-2.155, y / 2, z), (1.719, y, 0.277), "#b2ac98", "cement")
        g.box((-2.155, y + 0.007, z + 0.113), (1.723, 0.022, 0.051), "#7a7467", "steel")
        g.rod((-1.266, y, z), (-1.266, y + 0.846, z), 0.017, IRON, n=5)
    g.rod((-1.266, 1.023, -1.52), (-1.266, 2.616, -3.968), 0.039, "#874b39", "wood")


def room(g, seed, kind):
    if kind in ("tunnel", "underground"):
        return tunnel(g, seed, kind == "underground")
    paint = {
        "school": "#bcaa79",
        "lab": "#b8c2c3",
        "hospital": "#93ad9e",
        "shop": "#948d78",
        "factory": "#6a7e75",
        "basement": "#716f61",
        "apartment": "#b5a582",
        "laundromat": "#a19f82",
    }.get(kind, "#8e998a")
    mat = "house" if kind in ("basement", "factory", "stairwell") else "wall"
    g.quad(
        (0, 0, 0),
        (9.0, 11.0),
        "#c9d2c8",
        "floor" if kind in ("laundromat", "hospital", "lab", "shop") else "cement",
        R=rx(-pi / 2),
        tile=(7.0, 9.0),
        sub=(18, 22),
        wet=1.0,
    )
    g.quad((0, 3.157, 0), (9.0, 11.0), "#736e5e", "cement", R=rx(pi / 2), tile=(5, 6), sub=(14, 16))
    for side in (-1, 1):
        g.quad(
            (4.5 * side, 1.569, 0),
            (11.0, 3.2),
            paint,
            mat,
            R=ry(-pi / 2 * side),
            sub=(14, 8),
            tile=(6, 2),
        )
        g.box((4.41 * side, 0.143, 0), (0.088, 0.286, 10.966), "#61584a", "wood")
        # Back-wall opening and dark room behind it; use scene.portal in production.
        g.box((side * 2.57, 1.536, -5.341), (3.86, 3.214, 0.22), paint, mat, uv=(3, 2, 1))
        g.box((side * 1.338, 1.536, -7.145), (0.17, 3.214, 3.421), paint, mat)
    g.box((0, 2.708, -5.341), (1.39, 0.936, 0.22), paint, mat)
    g.box((0, 1.52, -8.833), (3.23, 3.12, 0.145), "#313739", "cement")
    g.quad((0, 2.598, -5.219), (0.67, 0.293), WHITE, "exit", glow=1.09)
    g.quad((0, -0.002, -6.808), (2.81, 3.74), "#8b8173", "cement", R=rx(-pi / 2))
    for z in (-3.776, -0.41, 3.2):
        fixture(g.at((0, 3.015, z)))
    if kind == "school":
        g.box((-2.191, 1.541, -5.164), (2.436, 1.283, 0.078), "#35473e", "soot")
        for sign in (-1, 1):
            for i in range(3):
                table(g.at((sign * 2.41, 0, -2.74 + i * 2.12)))
                chair(g.at((sign * 2.41, 0, -1.95 + i * 2.12), ry(pi)))
    elif kind == "hospital":
        for i in range(3):
            cot(g.at((2.948, 0, -3.804 + i * 2.44), ry(-pi / 2)))
        sink(g.at((-3.631, 0, -4.715)))
        bench(g.at((-3.808, 0, -1.29), ry(pi / 2)), 4)
        g.box((2.6, 1.681, -5.164), (0.283, 1.111, 0.072), "#8b3935")
        g.box((2.6, 1.681, -5.16), (1.11, 0.283, 0.074), "#8b3935")
    elif kind in ("basement", "factory"):
        for x in (-3.55, 3.55):
            for z in (-3.0, 0.0, 3.0):
                g.rod((x, 0, z), (x, 3.155, z), 0.178, IRON, "rust")
                g.rod((x, 2.841, z - 1.589), (x, 2.841, z + 1.59), 0.131, "#8f634c", "rust")
        for j in range(4):
            prop(g, "crate", (-2.866 + j * 0.25, 0, -3.163 - j * 0.661), j * 0.16)
        if kind == "factory":
            for j in range(3):
                g.rod(
                    (2.458, 0, -3.15 + j * 2.074),
                    (2.458, 2.46, -3.15 + j * 2.074),
                    0.875,
                    "#82856c",
                    "rust",
                    n=14,
                )
                g.rod(
                    (2.458, 2.46, -3.15 + j * 2.074),
                    (2.458, 3.104, -3.15 + j * 2.074),
                    0.131,
                    "#978165",
                    "steel",
                )
        g.quad((-2.391, 1.684, -5.164), (0.76, 0.589), WHITE, "warning")
    elif kind in ("lab", "shop"):
        for i in range(4):
            shelving(g.at((3.911, 0, -3.685 + i * 1.428), ry(-pi / 2)), seed=seed + i)
            if kind == "shop":
                shelving(g.at((-3.24, 0, -3.685 + i * 1.446), ry(pi / 2)), seed=seed + i + 5)
            else:
                table(g.at((-2.686, 0, -3.549 + i * 1.446)))
                for j in range(5):
                    m = g.at((-3.187 + j * 0.24, 0.749, -3.549 + i * 1.446))
                    m.rod((0, 0, 0), (0, 0.224, 0), 0.049, "#77c8b3", "wetglass")
                    m.rod((0, 0.224, 0), (0, 0.245, 0), 0.055, IRON)
    elif kind == "laundromat":
        for i in range(5):
            prop(g, "dryer", (3.17, 0, -3.682 + 1.531 * i), -pi / 2)
        bench(g.at((-3.68, 0, -0.48), ry(pi / 2)), 5)
        g.quad((-2.65, 1.715, -5.187), (0.68, 0.864), WHITE, "bill")
    elif kind == "stairwell":
        stair(g)
        for i in range(3):
            g.box((3.397, 0.96, -3.32 + i * 1.24), (0.64, 1.92, 0.98), IRON, "locker")
    elif kind == "apartment":
        cot(g.at((-3.28, 0, -2.816)))
        table(g.at((2.47, 0, -0.7)))
        telephone(g.at((2.41, 0.75, -0.716)))
        chair(g.at((2.46, 0, 0.11), ry(pi)))
        sink(g.at((2.63, 0, -4.795)))
        shelving(g.at((-3.66, 0, 0.92), ry(pi / 2)))
    else:
        for i in range(3):
            for sign in [-1, 1]:
                door(g.at((sign * 4.363, 0, -3.868 + 2.6 * i), ry(-pi / 2 * sign)))
    return g


def build(scene, seed):
    kind = scene["set"]
    if kind not in SETS:
        raise ValueError(f"No such environment {kind}")
    g = Mesh()
    if kind == "last-spin":
        from .laundry import shell

        g.blocks.append(shell(seed))
    elif kind in INTERIORS:
        room(g, seed, kind)
    else:
        roadside(g, seed, kind)
    for item in scene.get("props", []):
        q = dict(item)
        if q["kind"] in ("pine", "bare", "birch", "bush"):
            model = shrub(seed % 11) if q["kind"] == "bush" else tree(seed % 8, q["kind"])
            g.stamp(model, q["point"], ry(q.get("yaw", 0.0)), q.get("scale", 1.0))
        else:
            prop(g, **q)
    return g.data()


def atmosphere(f, scene, t, duration, actor_t=None):
    kind = scene["set"]
    climate = scene.get("weather", {})
    u = ramp(t, 0, duration)
    if kind in EXTERIORS:
        hr = scene.get("hour", 5.81)
        hour = mix(hr, scene.get("hour_end", hr), u)
        f.light.update(sky(hour, climate.get("wet", 0.45)))
        f.light.update(fog=0.068, shadow_fov=102.0)
        if kind != "forest":
            f.light.update(
                fill_pos=(-2.089, 3.799, -4.721),
                fill=(1.08, 0.82, 0.39),
                rim_pos=(2.391, 3.632, -14.941),
                rim=(0.556, 0.678, 0.634),
            )
            for q in [(-2.087, 3.831, -4.732), (2.023, 4.29, -15.191)]:
                f.alpha.quad(q, (2.37, 2.47), "#ffdb8d", "plain", glow=-1, alpha=0.72)
                f.alpha.quad(
                    (q[0], 0.014, q[2]),
                    (2.84, 4.46),
                    "#eab855",
                    "plain",
                    R=rx(-pi / 2),
                    glow=-1,
                    alpha=0.172,
                )
    else:
        f.light.update(
            ambient=(0.213, 0.236, 0.245),
            key_pos=(0.41, 2.802, 0.97),
            key_aim=(0, 0.7, -0.85),
            key=(1.0, 1.211, 1.018),
            fill=(0.32, 0.37, 0.474),
            rim=(0.405, 0.382, 0.313),
            wetness=0.238,
            fog=0.065,
        )
        if kind not in ("tunnel", "underground"):
            flick = ballast(
                t,
                scene.get("flicker", 0.56),
                [(2.44, 0.14, 0.85), (2.8, 0.26, 0.49), (6.18, 0.814, 0.71)],
            )
            for j, z in enumerate((-3.776, -0.41, 3.2)):
                bulbs(f.opaque.at((0, 3.015, z)), flick if j == 1 else 0.672)
            f.light["key"] = v(f.light["key"]) * flick
            f.marks["door"] = {
                "handle": door(
                    f.opaque.at((0, 0, -5.266)),
                    ramp(actor_t if actor_t is not None else t, *scene.get("portal", [2.0, 4.0]))
                    * 1.58,
                    w=1.22,
                )
            }
    kind0 = climate.get("kind", "dust")
    end = climate.get("to", kind0)
    amount = climate.get("amount", 0.222)
    amount2 = climate.get("amount_end", amount)
    center = climate.get("center", v(f.eye) + unit(v(f.aim) - v(f.eye)) * 5.0)
    dims = climate.get("size", (15, 9, 16))
    wind = climate.get("wind", 0.249)
    if kind0 == end:
        scatter(f, t, kind0, mix(amount, amount2, u), center, dims, seed=13, wind=wind)
    else:
        scatter(f, t, kind0, amount * (1 - u), center, dims, seed=13, wind=wind)
        scatter(f, t, end, amount2 * u, center, dims, seed=76, wind=wind)
