"""Last Spin. Deterministic production example with a physical aperture, a handoff,
a hanging prop and a continuous stage shared by every cut. See examples/last-spin.json.
"""

from functools import lru_cache
import random
from .math3 import *
from .gl import Frame
from .mesh import Mesh
from .human import Cast, Pose, motion, draw, shade, route_feet, skeleton, grip_point, arm_grip
from .creature import BESTIARY, fold
from .props import (
    WHITE,
    IRON,
    BLACK,
    CREAM,
    dryer,
    dryer_door,
    fixture,
    bulbs,
    bench,
    pole_lamp,
    bundle,
    basket,
    sock,
    car,
    table,
    shelving,
)
from .weather import scatter, ballast

DRUM = v(2.07, 0.0, 0)
FACING = ry(-pi / 2)
BASKET = v(-1.105, 0.0, 0.125)
JO = Cast(name="Mira")
FOLD = BESTIARY["fold"]
FANS = [(-0.112, 2.486, -1.31), (-3.45, 2.77, -0.72), (-6.61, 2.77, -1.34)]
DROPS = [
    (-0.046, 0.229, 0.077, "#547087"),
    (0.119, 0.202, -0.044, "#dad1ac"),
    (-0.152, 0.218, -0.048, "#958c79"),
    (0.053, 0.247, 0.087, "#879c93"),
    (-0.061, 0.246, -0.05, "#c7c2ac"),
]
FALTER = [
    (2.16, 0.11, 0.44),
    (2.38, 0.13, 0.55),
    (6.18, 0.19, 0.52),
    (8.55, 0.24, 0.68),
    (9.13, 0.14, 0.56),
    (13.14, 0.28, 0.66),
    (15.88, 0.17, 0.56),
    (16.12, 0.34, 0.64),
    (18.36, 0.15, 0.44),
    (20.36, 0.32, 0.6),
    (22.58, 0.27, 0.68),
    (23.10, 0.4, 0.88),
    (26.96, 0.29, 0.45),
    (28.92, 0.17, 0.64),
    (31.12, 0.24, 0.57),
    (33.15, 0.42, 0.57),
    (35.50, 0.25, 0.71),
    (38.17, 0.42, 0.82),
]
KNOCKS = [6.17, 8.52, 9.13, 13.12]
OPEN = (13.21, 17.87)
PICK_UP = 2.38
RELEASE = 27.47


def shell(seed=81):
    """The back windows are apertures: rain, a lamp and cars genuinely sit outside."""
    r = random.Random(seed)
    g = Mesh()
    g.quad(
        (-2.64, 0.0, 0.23),
        (11.95, 9.23),
        WHITE,
        "floor",
        R=rx(-pi / 2),
        sub=(32, 24),
        tile=(10.0, 7.75),
        wet=1.0,
    )
    g.quad(
        (-2.62, 2.975, 0.23),
        (11.97, 9.2),
        "#797e71",
        "cement",
        R=rx(pi / 2),
        sub=(20, 15),
        tile=(4, 3),
    )
    # Rain facing shopfront.
    z = -4.18
    g.box((-2.68, 0.37, z), (11.94, 0.74, 0.15), "#81795e", "wall", uv=(7, 0.5, 1))
    g.box((-2.68, 2.771, z), (11.98, 0.411, 0.13), "#726955", "soot", uv=(5, 0.41, 1))
    g.box((-2.68, 0.763, z + 0.015), (11.94, 0.07, 0.224), "#90775b", "rust", uv=(8, 1, 1))
    for i in range(15):
        x = -8.31 + i * 0.828
        g.box((x, 1.66, z), (0.055, 1.88, 0.104), IRON, "rust")
        g.box((x - 0.387, 2.535, z), (0.792, 0.061, 0.084), "#605444", "rust")
    for i in range(1):
        x = 2.282 + 2.142 * i
        g.box((x, 1.47, -4.13), (2.177, 2.94, 0.185), "#919984", "wall", uv=(1.74, 2.0, 1.0))
    g.box((3.302, 1.47, 0.28), (0.238, 2.94, 9.25), "#87927f", "cement")
    g.box((-2.65, 1.49, 4.76), (11.87, 3.0, 0.136), "#9d9681", "wall", uv=(6, 2.0, 1.0))
    for x in (-7.81, -4.561, -0.318, 1.89):
        g.box((x, 1.498, 4.627), (0.126, 2.98, 0.138), "#7a8a7a", "rust")
    for x in [-5.45, -1.798, 1.845]:
        g.quad(
            (x, 1.69, 4.657),
            (0.882, 1.202),
            WHITE,
            "bill" if x != -1.798 else "price",
            R=ry(pi) @ rz(0.034),
        )
    # Exit through west face; two automatic sliding panels part along Z.
    for side in (-1, 1):
        g.box(
            (-8.46, 1.48, side * 2.85), (0.161, 2.96, 3.54), "#729383", "wall", uv=(1.0, 2.0, 2.2)
        )
        g.box((-8.369, 1.173, side * 1.065), (0.19, 2.35, 0.124), IRON, "rust")
    g.box((-8.463, 2.662, 0), (0.163, 0.628, 2.344), "#7b816e", "wall")
    g.quad((-8.326, 2.60, 0.01), (0.753, 0.334), WHITE, "exit", R=ry(pi / 2), glow=1.2)
    g.box((-8.33, 2.31, 0), (0.28, 0.11, 2.322), IRON)
    g.box((-8.34, 0.011, 0), (0.36, 0.021, 2.25), IRON)
    for i, z0 in enumerate([-3.04, -1.52, 0.0, 1.52, 3.04]):
        h = g.at(DRUM + v(0, 0, z0), FACING)
        dryer(h, i == 2, i)
        if i != 2:
            dryer_door(h)
    for p in FANS:
        fixture(g.at(p))
        for end in (-0.58, 0.58):
            g.rod(
                v(p) + v(0, 0.026, end), v(p) + v(0, 0.49 if p[1] < 2.6 else 0.21, end), 0.012, IRON
            )
    for z0 in [-3.61, 3.8]:
        for y in (2.745, 2.799):
            g.rod((-8.42, y, z0), (2.01, y, z0), 0.026, "#6c6858", "rust")
    for x in [-6.88, -3.38, -0.625]:
        g.box((x, 2.929, 0), (0.076, 0.056, 8.36), IRON)
    bench(g.at((-1.935, 0, -3.299)), 4)
    bench(g.at((-5.21, 0, -3.299)), 4)
    table(g.at((-7.771, 0, -2.097), ry(pi / 2)), 2.51, 0.79, 0.904)
    shelving(g.at((-3.25, 0, 4.15), ry(pi)))
    for k in range(3):
        m = g.at((-7.737, 0.911, -2.623 + k * 0.521), ry(-0.4 + 0.2 * k), 0.52)
        m.stamp(basket())
    for i in range(19):
        x = r.uniform(-8.0, 1.98)
        zz = r.uniform(-3.76, 3.75)
        if abs(zz) < 1.17:
            continue
        g.quad(
            (x, 0.001, zz),
            (r.uniform(0.087, 0.211), r.uniform(0.056, 0.2)),
            r.choice(("#c1bb95", "#87806b", "#484842")),
            "linen",
            R=ry(r.uniform(-2, 2)) @ rx(-pi / 2),
        )
    # A forecourt, overhead cables, distant windows and the bounced glow of outdoor lamps.
    g.quad(
        (-4.64, -0.036, -4.0),
        (49.0, 33.0),
        "#81969a",
        "asphalt",
        R=rx(-pi / 2),
        sub=(12, 12),
        tile=(14, 11),
        wet=0.85,
    )
    g.box((-4.5, 3.1, -15.0), (31.0, 6.2, 0.3), "#2f4246", "house", uv=(14, 4, 1))
    g.box((-16.5, 3.9, -1.0), (0.3, 7.8, 27.0), "#354344", "house", uv=(1, 3, 14))
    for i in range(14):
        for j in range(2):
            x = -16.4 + 1.528 * i
            g.quad(
                (x, 2.0 + j * 2.0, -14.789),
                (0.741, 1.0),
                "#4a6364" if r.random() < 0.25 else "#182633",
                "wetglass",
                glow=0.52,
            )
    for p in [(-0.434, -0.03, -7.64), (-8.028, -0.03, -8.948), (-13.123, -0.033, 2.142)]:
        pole_lamp(g.at(p), 2.39)
    car(g.at((-5.59, -0.023, -8.02), ry(-1.19), 0.916), "#6b7166")
    for z0 in [-3.28, -1.963, 0.548, 1.925]:
        g.quad((-11.64, -0.031, z0), (4.795, 0.071), "#acac8d", "wear", R=rx(-pi / 2))
    return g.data()


def sliding(f, t):
    opening = ramp(t, 33.84, 34.77)
    for i in (-1, 1):
        p = (-8.411, 0, i * (0.522 + 1.073 * opening))
        g = f.opaque.at(p, ry(pi / 2))
        for x in (-0.509, 0.509):
            g.box((x, 1.14, 0), (0.044, 2.259, 0.071), IRON, "rust")
        for y in (0.054, 0.896, 2.26):
            g.box((0, y, 0), (1.04, 0.071, 0.071), IRON, "rust")
        f.alpha.at(p, ry(pi / 2)).quad(
            (0, 1.146, 0), (1.016, 2.24), "#96b9ae", "wetglass", alpha=0.16, wet=0.46
        )


def drum(f, t):
    q = sum(
        (0.034 * cos((t - k) * 84) * max(0.0, 1 - (t - k) / 0.34) ** 2 if k <= t <= k + 0.34 else 0)
        for k in KNOCKS
    )
    theta = 2.511 * ramp(t, *OPEN) + 0.403 * ramp(t, 18.43, 18.96) + 0.09 * ramp(t, 24.33, 25.12)
    h = f.opaque.at(DRUM, FACING)
    handle = dryer_door(h, f.alpha.at(DRUM, FACING), theta + q * 1.13, q * 0.41)
    f.marks["machine"] = {"handle": handle, "centre": h.point((0, 1.13, 0)), "angle": theta}
    # A small laundry token rattles down the casing on the double knock.
    fall = ramp(t, 9.16, 9.65)
    y = (
        0.659
        + 0.017 * abs(q * 28)
        - 0.616 * fall
        + 0.037 * max(0, sin((t - 9.65) * 15)) * ramp(t, 10.06, 9.65) * float(t > 9.65)
    )
    z = 0.085 + 0.346 * fall
    h.rod((-0.588, y, z), (-0.588, y, z + 0.014), 0.042, "#d7ad64", "rust", n=10)
    h.box((-0.588, 0.608, 0.027), (0.153, 0.022, 0.087), "#706349", "wear")
    # A votive glow inside the glass goes out when the latch breaks.
    if t < 13.36:
        h.rod(
            (-0.411, 1.741, 0.033),
            (-0.411, 1.741, 0.061),
            0.021,
            "#ff9b52",
            "plain",
            n=6,
            glow=1.14,
        )
    if 5.94 < t < 13.36:
        # A blur of pallor only at each impact. These bones are behind the glass.
        q = max([ramp(t, k - 0.14, k - 0.02) * ramp(t, k + 0.31, k + 0.0) for k in KNOCKS])
        if q > 0.01:
            flesh = shade("#87857c", q)
            h.ball(
                (-0.074, 1.116, -0.39 + 0.34 * q), (0.103, 0.116, 0.044), flesh, "monster", n=6, m=3
            )
            for i in range(-2, 3):
                h.rod(
                    (-0.074 + 0.034 * i, 1.177, -0.36 + 0.34 * q),
                    (-0.082 + 0.077 * i, 1.405 - 0.031 * abs(i), -0.36 + 0.34 * q),
                    0.017,
                    flesh,
                    "monster",
                    end=0.009,
                    n=5,
                )
    return theta


def dress_set(f, t, amount=1.0):
    flicker = ballast(t, 0.98, FALTER)
    for j, p in enumerate(FANS):
        power = flicker if j == 0 else 0.7 + 0.24 * sin(j + t * 2.4) if j == 2 else 0.85
        bulbs(f.opaque.at(p), power)
    xtrack = curve(t, [(0.0, 0.0), (31.5, 0.0), (33.9, -3.32), (35.5, -6.331), (38.5, -9.613)])
    side = curve(t, [(0.0, -0.255), (12.0, 0.112), (22.2, -0.69), (28.53, 0.042), (35.0, -0.2)])
    f.light.update(
        {
            "ambient": (0.232, 0.259, 0.246),
            "key_pos": (xtrack + side, 2.6, 0.89),
            "key_aim": (xtrack - 0.19, 0.52, -0.088),
            "key": v(1.189, 1.28, 1.001) * (0.245 + 0.755 * flicker),
            "fill_pos": (-2.113, 1.745, -3.19),
            "fill": (0.29, 0.585, 0.662),
            "rim_pos": (xtrack - 1.773, 1.875, 1.41),
            "rim": (0.528, 0.469, 0.403),
            "wetness": 0.966,
            "fog": 0.053,
            "fog_color": (0.076, 0.124, 0.129),
            "vignette": 0.76,
            "exposure": 0.93,
            "grade": (1.028, 1.002, 0.96),
            "bloom": 0.791,
            "snap": 0.206,
            "warp": 0.108,
            "grain": 0.008,
            "shadow_fov": 118.0,
            "levels": 45.0,
        }
    )
    if t >= 33:
        u = ramp(t, 33.18, 35.47)
        f.light["rim_pos"] = mix(v(f.light["rim_pos"]), v(-12.741, 2.526, 1.491), u)
        f.light["rim"] = mix(v(f.light["rim"]), v(0.795, 0.918, 1.118), u)
        f.light["key_pos"] = mix(v(f.light["key_pos"]), v(-11.552, 2.81, 0.458), u)
        f.light["key_aim"] = mix(v(f.light["key_aim"]), v(-10.44, 1.0, 0.36), u)
        f.light["fade"] = ramp(t, 37.18, 36.98)
    if t > 29:
        f.light["ghost"] = 0.139 * ramp(t, 28.96, 30.083) * ramp(t, 30.73, 30.37)
    scatter(
        f, t, "rain", amount * 1.6, (-3, 1.569, -5.196), (12.536, 3.65, 1.889), seed=22, wind=1.13
    )
    scatter(
        f, t, "rain", amount * 0.53, (-10.323, 1.691, 0.1), (3.531, 3.988, 9.2), seed=106, wind=1.13
    )
    scatter(f, t, "dust", 0.197, (-0.316, 1.372, 0.094), (5.986, 2.724, 4.73), seed=12, wind=0.028)
    m = f.alpha
    m.quad((-0.434, 2.305, -6.84), (2.62, 1.737), "#a2efbc", "plain", glow=-1, alpha=0.61)
    m.quad((-0.434, 1.796, -6.85), (1.724, 2.74), "#8cd4bd", "plain", glow=-1, alpha=0.25)
    m.quad((-4.04, 1.652, -4.126), (10.427, 1.739), "#80a694", "wetglass", alpha=0.076, glow=0.96)
    sliding(f, t)
    drum(f, t)


def actor_pose(t, cast=JO):
    """Keep the original hand actions and use distinct pinch, retreat and sprint shapes."""
    left = curve(
        t,
        [(0, -1.78), (3.26, -1.78), (9.22, -1.78), (11.67, -1.71), (22.51, -1.71), (26.42, -1.782)],
    )
    angle = curve(
        t, [(0, 1.12), (5.2, 1.204), (9.43, 1.204), (11.49, 1.313), (24.5, 1.284), (27.5, 1.237)]
    )
    p = Pose(root=v(left, 0, -0.17), yaw=angle, beat=t)
    p.feet = [
        p.local(cast, v(-1.78, 0, -0.17) + ry(1.12) @ q)
        for q in (v(-0.119, 0, 0.209), v(0.128, 0, -0.147))
    ]
    h = curve(
        t,
        [
            (0, 0.533),
            (2.1, 0.452),
            (3.46, 0.501),
            (5.356, 0.722),
            (6.183, 0.702),
            (6.456, 0.776),
            (7.13, 0.72),
            (10.1, 0.723),
            (12.17, 0.775),
            (14.6, 0.728),
            (20.88, 0.69),
            (23.07, 0.648),
            (24.21, 0.723),
            (26.58, 0.715),
            (27.48, 0.773),
        ],
    )
    lean = curve(
        t,
        [
            (0, 0.456),
            (1.87, 0.839),
            (3.379, 0.741),
            (5.49, 0.332),
            (6.17, 0.389),
            (6.636, 0.278),
            (8.414, 0.266),
            (10.42, 0.235),
            (12.54, 0.389),
            (19.85, 0.478),
            (23.19, 0.603),
            (24.97, 0.434),
            (26.707, 0.397),
            (27.5, 0.274),
        ],
    )
    p.hip = v(0, h + 0.009 * sin(t * 3.2), -0.068)
    p.lean = lean
    p.neck = (
        curve(
            t,
            [
                (0.0, 0.431),
                (3.47, 0.41),
                (6.17, 0.318),
                (6.843, -0.048),
                (10.94, -0.109),
                (13.12, 0.021),
                (18.32, 0.081),
                (21.03, 0.026),
                (23.81, -0.161),
                (26.28, -0.04),
                (27.5, -0.172),
            ],
        )
        - lean * 0.742,
        0.095 * sin(t * 1.613) - 0.061,
        0.047 * sin(t * 1.133),
    )
    p.gaze = (0.27 if t >= 6.15 else -0.041, 0.033 if t > 6.15 else -0.6)
    p.mood = "calm" if t < 6.17 else "alert" if t < 20.1 else "fear"
    p.mouth = 0.025 + 0.08 * max(0, sin(t * 3.1)) + ramp(t, 21.214, 23.85) * 0.35
    p.blink = sum(
        max(0, 1 - abs(t - k) / 0.066)
        for k in [1.32, 4.134, 6.21, 9.144, 12.76, 16.242, 21.78, 24.39]
    )
    p.twist = -0.09 + 0.045 * sin(t * 1.472)
    grip = curve(
        t,
        [
            (0, v(-1.232, 0.662, 0.017)),
            (1.89, v(-1.187, 0.292, 0.073)),
            (2.38, v(-1.187, 0.294, 0.073)),
            (4.356, v(-1.029, 0.891, 0.084)),
            (5.47, v(-1.22, 1.081, 0.061)),
            (6.141, v(-1.206, 1.069, 0.048)),
            (6.59, v(-1.298, 1.055, 0.052)),
            (8.81, v(-1.218, 1.023, 0.051)),
            (10.49, v(-1.158, 1.044, 0.074)),
            (12.734, v(-1.113, 1.026, 0.03)),
            (16.52, v(-1.01, 1.005, 0.046)),
            (22.5, v(-1.107, 0.848, 0.071)),
            (24.89, v(-1.125, 0.941, 0.065)),
            (26.63, v(-1.129, 0.925, 0.055)),
            (RELEASE, v(-1.184, 1.027, 0.073)),
        ],
    )
    grip += v(0.01 * sin(t * 3.411), 0.006 * sin(t * 4.0), 0)
    grip -= X * (
        0.071 * ramp(t, 1.31, 1.807)
        + 0.055 * ramp(t, 3.98, 4.42) * ramp(t, 5.06, 4.55)
        + 0.049 * ramp(t, 20.301, 24.351)
    )
    p.hands[0] = p.local(cast, grip)
    p.hands[1] = curve(
        t,
        [
            (0, v(0.248, 0.65, 0.29)),
            (1.93, v(0.242, 0.302, 0.526)),
            (2.55, v(0.227, 0.343, 0.538)),
            (4.574, v(0.179, 0.83, 0.44)),
            (5.74, v(0.152, 0.914, 0.469)),
            (6.17, v(0.152, 0.912, 0.467)),
            (6.99, v(0.204, 0.692, 0.333)),
            (11.219, v(0.23, 0.692, 0.323)),
            (14.842, v(0.229, 0.742, 0.353)),
            (20.932, v(0.244, 0.661, 0.398)),
            (25.71, v(0.232, 0.667, 0.226)),
            (27.5, v(0.23, 0.834, 0.221)),
        ],
    )
    p.grips = [
        curve(t, [(0, 0.18), (2.32, 0.66), (27.39, 0.66), (27.58, 0.09)]),
        curve(t, [(0, 0.31), (5.74, 0.27), (6.6, 0.19), (25.1, 0.26), (27.49, 0.14)]),
    ]
    p.pinches[0] = ramp(t, 2.14, PICK_UP) * ramp(t, 27.55, 27.43)
    p.hand_roll = [
        curve(
            t,
            [
                (0, -0.02),
                (2.69, -0.21),
                (4.38, 0.12),
                (5.47, 0.24),
                (18.7, 0.19),
                (23.19, 0.37),
                (27.5, 0.22),
            ],
        ),
        curve(t, [(0, -0.09), (2.38, -0.41), (4.5, -0.18), (7.5, -0.11), (27.5, -0.09)]),
    ]
    p.wrist_flex = [
        curve(
            t, [(0, -0.02), (2.38, 0.14), (4.36, 0.14), (5.47, -0.035), (23.19, 0.12), (27.5, -0.1)]
        ),
        0.065 * sin(t * 0.72) - 0.035,
    ]
    if t > RELEASE:
        # Retreat on the same axis before the pivot. The first step plants beside the basket.
        retreat = ramp(t, 27.52, 30.889)
        turn = ramp(t, 30.76, 31.521)
        dist = max(0.0, t - 31.311)
        travel = dist * dist * 1.25 if dist < 0.7 else 0.6125 + (dist - 0.7) * 1.75
        bend = 0.598

        def route_x(m):
            turnoff = max(0.0, m - 6.092)
            # A 1.1 m constant curvature arc leads away to camera-left, past the lens.
            arc = min(1.0, turnoff / 1.1) * bend
            sx = 1.1 * sin(arc) / bend + max(0.0, turnoff - 1.1) * cos(bend)
            sz = 1.1 * (1.0 - cos(arc)) / bend + max(0.0, turnoff - 1.1) * sin(bend)
            return v(-1.782 - 1.12 * retreat - m + turnoff - sx, 0, -0.17 - sz), -pi / 2 - arc

        root, heading = route_x(travel)
        arc = -pi / 2 - heading
        retreatpose = motion(cast, t, "retreat", root, pi / 2, 1.12 * retreat, step=1.12)
        retreatpose.neck = (0.131, -0.057, 0.029)
        escape = motion(cast, t, "run", root, -pi / 2 - arc, travel, step=1.55)
        route_feet(escape, cast, travel, route_x)
        escape.mood = "panic"
        escape.mouth = 0.406
        escape.neck = (-0.306, -0.869 * ramp(t, 32.01, 32.45) * ramp(t, 33.011, 32.751), 0.043)
        p.root = root
        pivot = turn
        p.yaw = mix(mix(1.237, pi / 2, ramp(t, 27.47, 28.17)), -pi / 2 - arc, pivot)
        for key in ("hip", "lean", "twist", "roll", "mouth"):
            setattr(
                p,
                key,
                mix(
                    getattr(p, key),
                    mix(getattr(retreatpose, key), getattr(escape, key), turn),
                    ramp(t, 27.47, 28.349),
                ),
            )
        p.neck = tuple(
            mix(v(p.neck), mix(v(retreatpose.neck), v(escape.neck), turn), ramp(t, 27.47, 28.22))
        )
        for key in ("hands", "feet"):
            for i in (0, 1):
                q = mix(getattr(retreatpose, key)[i], getattr(escape, key)[i], turn)
                getattr(p, key)[i] = mix(getattr(p, key)[i], q, ramp(t, 27.47, 28.179))
        arm_blend = ramp(t, RELEASE, 28.179)
        p.elbow_hints = escape.elbow_hints
        p.elbow_weights = [turn * arm_blend] * 2
        for i in (0, 1):
            p.grips[i] = mix(
                arm_grip(p, i), mix(arm_grip(retreatpose, i), arm_grip(escape, i), turn), arm_blend
            )
        for key in ("hand_roll", "wrist_flex"):
            for i in (0, 1):
                q = mix(getattr(retreatpose, key)[i], getattr(escape, key)[i], turn)
                getattr(p, key)[i] = mix(getattr(p, key)[i], q, arm_blend)
        p.planted = (
            escape.planted
            if turn > 0.999
            else retreatpose.planted if turn == 0 and t > 28.179 else [False, False]
        )
    return p


def actor(f, t, cast=JO):
    return draw(f, cast, actor_pose(t, cast))


@lru_cache(maxsize=32)
def grip_at(cast, t):
    # Grounded sock, held sock and falling sock share the real pinch anchor at
    # each handoff. Changing wrist orientation no longer strands the prop.
    p = actor_pose(t, cast)
    b = skeleton(cast, p)
    return p.world(cast, b["arms"][0][-1] + b["palms"][0] @ grip_point(-1, True))


def laundry_props(f, t, hero, cast=JO):
    hit = ramp(t, 28.586, 29.073)
    pos = BASKET + v(0.066 * hit, 0.232 * sin(1.491 * hit), 0.307 * hit)
    g = f.opaque.at(pos, rx(1.491 * hit) @ ry(0.189 * (1.0 - hit)))
    g.stamp(basket())
    f.alpha.contact((pos[0] + hit * 0.122, 0.002, pos[2]), 0.516, 0.37, 0.69)
    for j, (x, y, z, c) in enumerate(DROPS):
        f0 = BASKET + v(x, y, z)
        target = BASKET + v(0.068 + sin(j * 3.79) * 0.499, 0.04, 0.867 + cos(j * 4.4) * 0.267)
        u = ramp(t, 28.687 + 0.024 * j, 29.106 + 0.052 * j)
        xyz = mix(f0, target, u) + Y * 0.259 * sin(pi * u)
        bundle(f.opaque, xyz, c, 0.873 + j * 0.043, 0.597 * j + u * 3.65)
    if t < PICK_UP:
        q = grip_at(cast, PICK_UP)
        h = v(-1.049, 0.311, 0.143)
    elif t < RELEASE:
        q = hero["pinches"][0]
        u = ramp(t, PICK_UP, 4.67)
        h = mix(
            v(-1.049, 0.311, 0.143),
            q + v(0.021 + 0.029 * sin(4 * t), -0.471, 0.005 + 0.031 * sin(3.47 * t)),
            u,
        )
    else:
        u = clamp((t - RELEASE) / 0.476)
        start = grip_at(cast, RELEASE)
        toe = start + v(
            0.021 + 0.029 * sin(4 * RELEASE), -0.471, 0.005 + 0.031 * sin(3.47 * RELEASE)
        )
        q = mix(start, v(-1.639, 0.046, 0.512), u * u)
        h = mix(toe, v(-1.423, 0.04, 0.57), s(u))
    sock(f.opaque, q, h, side=mix(Z, Y, ramp(t, 27.74, 27.923)), twist=ramp(t, 27.74, 27.923))
    f.marks["sock"] = {"grip": q, "toe": h, "attached": PICK_UP <= t < RELEASE}


def creature(f, t):
    if t < 16.24:
        return
    free = ramp(t, 28.52, 31.524)
    crawl = max(0.0, t - 31.311)
    travel = 0.77 * crawl * crawl if crawl < 0.9 else 0.6237 + (crawl - 0.9) * 1.992
    phase = travel / 1.49
    gasp = sin(t * 3.12)
    jump = ramp(t, 23.227, 23.407)
    torso = (
        curve(
            t,
            [
                (16.24, 2.822),
                (19.423, 2.679),
                (21.94, 2.411),
                (23.21, 2.29),
                (23.61, 1.944),
                (25.221, 1.803),
                (27.821, 1.682),
                (29.443, 1.385),
                (31.33, 0.038),
            ],
        )
        - travel
    )
    chest = v(
        torso,
        1.178 + 0.035 * gasp - 0.464 * free + 0.059 * sin(phase * 4 * pi),
        0.029 * sin(t * 1.32),
    )
    pelvis = v(min(2.943, torso + 0.674), 1.103 - 0.528 * free + 0.026 * sin(phase * 4 * pi), 0.019)
    skull = curve(
        t,
        [
            (16.24, v(2.719, 1.151, -0.008)),
            (19.512, v(2.497, 1.179, -0.035)),
            (20.414, v(2.101, 1.109, -0.028)),
            (21.226, v(1.572, 1.101, -0.105)),
            (22.234, v(1.364, 1.283, -0.044)),
            (23.165, v(1.288, 1.257, -0.039)),
            (23.431, v(0.312, 1.472, -0.018)),
            (24.333, v(0.17, 1.366, -0.062)),
            (25.958, v(-0.04, 1.332, -0.015)),
            (27.474, v(-0.261, 1.419, 0.013)),
            (28.541, v(-0.348, 1.231, -0.028)),
            (30.294, v(-1.192, 1.422, -0.054)),
            (31.343, v(-1.479, 1.021, -0.054)),
        ],
    )
    skull += v(
        -travel, 0.029 * sin(t * 2.39) + 0.086 * free * sin(phase * 4 * pi), 0.022 * sin(t * 1.863)
    )
    neck = []
    gap = length(skull - chest)
    for i in range(1, 11):
        u = i / 10
        fall = clamp(gap / 0.958)
        knot = bezier(
            chest,
            chest + v(-0.408, -0.292, 0.01) * fall,
            skull + v(0.357, 0.073, 0.028) * fall,
            skull,
            u,
        )
        knot += Y * (0.084 * sin(u * 7.0 + t * 2.0) * sin(u * pi) * fall)
        neck.append(knot)
    arms = []
    tail = []
    hands = []
    for i, side in enumerate((-1, 1)):
        shift = t - (1.879 if i else 0)
        reach = ramp(shift, 16.264, 19.614)
        plant = ramp(shift, 19.87, 22.932)
        grip = curve(
            shift,
            [
                (16.25, v(2.686, 1.121, 0.122 * side)),
                (17.91, v(2.251, 0.974, 0.172 * side)),
                (18.867, v(2.059, 0.761, 0.185 * side)),
                (19.353, v(1.958, 0.694, 0.192 * side)),
                (20.178, v(1.853, 0.736, 0.245 * side)),
                (21.442, v(1.165, 0.769, 0.391 * side)),
                (22.868, v(0.469 + 0.157 * side, 0.231, 0.531 * side)),
            ],
        )
        wrist = grip.copy()
        k = (phase + 0.5 * i) % 1
        u = clamp((k - 0.53) / 0.47)
        step = 1.49 * (0.265 - k + s(u))
        moving = v(
            chest[0] - 0.763 - step,
            0.23 + 0.363 * sin(pi * u) ** 2,
            0.493 * side,
        )
        wrist = mix(wrist, moving, ramp(t, 28.444 + 0.319 * i, 31.498))
        shoulder = chest + v(0.015, -0.017, 0.175 * side)
        elbow = mix(shoulder, wrist, 0.32) + v(0.111, -0.224, 0.121 * side) * reach
        kink = mix(shoulder, wrist, 0.585) + v(-0.145, 0.241, 0.124 * side) * reach
        elbow += v(-0.021, -0.096 * free, 0.067 * side * free)
        kink += v(0, 0.142 * free, 0.026 * side * free)
        arms.append([shoulder, elbow, kink, wrist])
        hands.append(
            dict(
                grasp=0.6 * reach * (1 - plant),
                spread=0.744 + 0.41 * reach,
                size=1.309,
                pitch=-0.301 * (1 - plant),
            )
        )
        u = (phase + i * 0.5 + 0.58) % 1
        w = clamp((u - 0.51) / 0.49)
        rear = pelvis + v(0.0, 0.0, 0.121 * side)
        heel = v(
            pelvis[0] + 0.371 - 1.49 * (0.255 - u + s(w)),
            0.121 + 0.28 * sin(pi * w) ** 2,
            0.31 * side,
        )
        heel = mix(pelvis + v(0.113, 0.041, 0.087 * side), heel, ramp(t, 29.472, 31.864))
        knee = mix(rear, heel, 0.51) + v(-0.332, 0.399, side * 0.205) * free
        tail.append([rear, knee, heel])
        if i == 1 and 28.028 < t < 29.724:
            # Wrist catches the top rail then sweeps the basket aside, not through the actor.
            w = curve(
                t,
                [
                    (28.028, wrist),
                    (28.552, v(-0.668, 0.344, 0.127)),
                    (28.873, v(-0.661, 0.397, 0.604)),
                    (29.724, wrist),
                ],
            )
            arms[-1][-1] = w
            arms[-1][-2] = mix(
                kink, w + v(0.333, 0.559, -0.079), ramp(t, 28.028, 28.45) * ramp(t, 29.724, 29.06)
            )
    first = len(f.opaque.blocks)
    fold(
        f,
        FOLD,
        pelvis,
        chest,
        neck,
        arms,
        tail,
        chin=(
            0.225 + 0.13 * gasp,
            0.289 + 0.082 * sin(2 * t),
            0.086 + 0.12 * sin(2.8 * t) + 0.243 * ramp(t, 25.43, 25.76),
        ),
        mouth=0.046 + 0.198 * jump + 0.647 * free,
        hands=hands,
    )
    if t < 31.6:
        # Occlusion inside the metal shell: fingertips reach the light before the skull.
        block = np.concatenate(f.opaque.blocks[first:])
        interior = np.clip((block[:, 0] - 1.99) / 0.466, 0.0, 1.0)
        black = 1.0 - 0.994 * interior * interior * (3.0 - 2.0 * interior)
        block[:, 9:12] *= black[:, None] * ramp(t, 16.24, 16.59)
        f.opaque.blocks[first:] = [block]


def compose(t, camera, amount=1.0, cast=JO, actor_t=None):
    f = Frame(**camera)
    dress_set(f, t, amount)
    hero = actor(f, t if actor_t is None else actor_t, cast)
    laundry_props(f, t, hero, cast)
    creature(f, t if actor_t is None else actor_t)
    return f
