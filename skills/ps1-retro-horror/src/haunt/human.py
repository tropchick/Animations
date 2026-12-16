"""Segmented 3D puppet: rigid bone skinning, analytic limb IK, planted stride, face rig."""

from dataclasses import dataclass, field
from functools import lru_cache
from math import sin, cos, pi, atan2, sqrt
from .math3 import *
from .mesh import Mesh
from .materials import color


@dataclass(frozen=True)
class Cast:
    name: str = "Jo"
    gender: str = "woman"
    age: int = 26
    height: float = 1.75
    build: float = 1.0
    face: str = "heart"
    hair: str = "bob"
    outfit: str = "raincoat"
    skin: str = "#e6ac88"
    hair_color: str = "#442c27"
    jacket: str = "#ffbd13"
    shirt: str = "#302932"
    pants: str = "#453637"
    shoe: str = "#aa3739"
    accessory: str = "none"
    backpack: bool = False

    def __post_init__(self):
        if (
            not 0.65 <= self.height <= 2.6
            or not 0.55 <= self.build <= 1.9
            or not 1 <= self.age <= 120
        ):
            raise ValueError(f"{self.name}: invalid stature/build/age")
        for attr, opts in [
            ("hair", ("bob", "short", "bald", "ponytail", "long")),
            ("face", ("heart", "round", "square")),
            ("outfit", ("raincoat", "jacket", "work", "shirt", "coat")),
            ("accessory", ("none", "cap", "glasses", "scarf")),
        ]:
            if getattr(self, attr) not in opts:
                raise ValueError(f"{self.name}: {attr} must be one of {opts}")


@dataclass
class Pose:
    root: np.ndarray = field(default_factory=lambda: v(0, 0, 0))
    yaw: float = 0.0
    hip: np.ndarray = field(default_factory=lambda: v(0, 0.954, 0))
    lean: float = 0.05
    twist: float = 0.0
    roll: float = 0.0
    neck: tuple = (0.0, 0.0, 0.0)  # pitch, yaw, roll relative to body
    gaze: tuple = (0.0, 0.0)
    mood: str = "calm"
    mouth: float = 0.0
    blink: float = 0.0
    feet: list = field(default_factory=lambda: [v(-0.108, 0, 0.045), v(0.108, 0, -0.045)])
    toes: tuple = (0.0, 0.0)
    hands: list = field(default_factory=lambda: [v(-0.274, 0.823, 0.087), v(0.274, 0.823, 0.087)])
    clenched: float = 0.25
    grips: list = field(default_factory=lambda: [None, None])
    pinches: list = field(default_factory=lambda: [0.0, 0.0])
    wrist_flex: list = field(default_factory=lambda: [0.0, 0.0])
    hand_roll: list = field(default_factory=lambda: [0.0, 0.0])
    elbow_hints: list = field(default_factory=lambda: [None, None])
    elbow_weights: list = field(default_factory=lambda: [1.0, 1.0])
    planted: list = field(default_factory=lambda: [True, True])
    beat: float = 0.0
    hairwind: float = 0.0

    def world(self, cast, p):
        return self.root + ry(self.yaw) @ v(p) * (cast.height / 1.75)

    def local(self, cast, p):
        return ry(-self.yaw) @ (v(p) - self.root) / (cast.height / 1.75)


ACTIONS = (
    "idle",
    "walk",
    "run",
    "jump",
    "crouch",
    "breath",
    "talk",
    "scare",
    "panic",
    "sneak",
    "glance",
    "hide",
    "fall",
    "crawl",
    "door",
    "pickup",
    "carry",
    "pass",
    "receive",
    "retreat",
)
LOCOMOTION = ("walk", "run", "sneak", "carry", "retreat")
ARM_UPPER, ARM_FORE, ARM_PALM = 0.304, 0.283, 0.053
ARM_FLEX_LIMIT = 0.48


def stride(distance, run=False, step=None):
    """Gait advances in metres, not frames: stance is motionless in world space."""
    stride = step if step else (1.55 if run else 1.06)
    stance = 0.373 if run else 0.5
    feet = []
    planted = []
    for i, side in enumerate((-1, 1)):
        phase = (distance / stride + i * 0.5) % 1
        u = clamp((phase - stance) / (1 - stance))
        z = stride * (stance * 0.5 - phase + s(u))
        lift = (0.24 if run else 0.135) * sin(pi * u) ** 2
        feet.append(v(0.105 * side, lift, z))
        planted.append(phase <= stance)
    return feet, planted, sin(distance / stride * 2 * pi)


def torso(p):
    return ry(p.twist) @ rz(p.roll) @ rx(p.lean)


def shoulder(a, p, R, side):
    width = a.build * (1.065 if a.gender == "man" else 1.0)
    return p.hip + R @ v(side * 0.196 * width, 0.438, 0)


def arm_span(flex):
    # Triangle formed by the forearm and wrist-to-palm bones.
    return sqrt(ARM_FORE**2 + ARM_PALM**2 + 2 * ARM_FORE * ARM_PALM * cos(flex))


def twist_axis(axis, angle, vec):
    return vec * cos(angle) + cross(axis, vec) * sin(angle) + axis * (axis @ vec) * (1 - cos(angle))


def gait_arms(a, p, distance, run, sneak, step):
    """Pose this cycle at any time, with arms opposite the legs and no target cusp.

    Arm swing comes from shoulder pitch and elbow flexion, not a reflected copy of
    the feet's stop/start trajectory. IK only takes over when a prop is specified.
    """
    cycle = distance / (step or (1.55 if run else 1.06)) * 2 * pi
    R = torso(p)
    for i, side in enumerate((-1, 1)):
        phase = cycle + i * pi
        back = cos(phase - (0.22 if run else 0.12))
        lag = sin(phase - 0.48)
        if run:
            pitch, bend, lateral = -0.07 - 0.48 * back, 1.39 - 0.18 * back, 0.21
            p.wrist_flex[i], p.hand_roll[i], p.grips[i] = 0.04 * lag, -side * 0.16, 0.67
        elif sneak:
            pitch, bend, lateral = 0.12 - 0.17 * back, 0.55 - 0.09 * back, 0.215
            p.wrist_flex[i], p.hand_roll[i], p.grips[i] = 0.035 * lag, -side * 0.12, 0.39
        else:
            pitch, bend, lateral = 0.07 - 0.30 * back, 0.25 - 0.08 * back, 0.26
            p.wrist_flex[i], p.hand_roll[i], p.grips[i] = 0.05 * lag, -side * 0.085, 0.34
        upper = unit(v(side * lateral, -cos(pitch), sin(pitch)))
        # A small inward swing from the shoulder brings the forward fist near
        # the ribs; the elbow still stays on its own side of the torso.
        fold = -0.07 * side if run else -0.045 * side
        forward = v(fold, 0.0, 1.0)
        bend_dir = unit(forward - upper * (forward @ upper), Z)
        lower = cos(bend) * upper + sin(bend) * bend_dir
        sh = shoulder(a, p, R, side)
        p.hands[i] = sh + R @ (upper * ARM_UPPER + lower * arm_span(p.wrist_flex[i]))
        p.elbow_hints[i] = R @ upper


def arm_grip(p, i):
    return clamp(p.clenched if p.grips[i] is None else p.grips[i])


def route_feet(p, cast, distance, trajectory, step=1.55, run=True):
    """Lock ankle XZ to planted path distances, including through smooth turns.
    trajectory(m) returns (world position, facing yaw). Extend by half a stride at each end.
    """
    size = cast.height / 1.75
    span = step * size
    stance = 0.373 if run else 0.5
    for i, side in enumerate((-1, 1)):
        phase = (distance / span + i * 0.5) % 1
        start = distance + (stance * 0.5 - phase) * span
        q = clamp((phase - stance) / (1 - stance))

        def target(d):
            at, yaw = trajectory(d)
            return at + ry(yaw) @ v(0.105 * side * size, 0, 0)

        toe = mix(target(start), target(start + span), s(q))
        toe += Y * (0.24 if run else 0.135) * size * sin(pi * q) ** 2
        p.feet[i] = p.local(cast, toe)
        p.planted[i] = phase <= stance
    return p


def motion(
    cast,
    t,
    action="idle",
    root=(0, 0, 0),
    yaw=0,
    distance=0,
    phase=None,
    target=None,
    arm=1,
    step=None,
    speech=0,
    weight=1,
):
    """Normalized action parameter is phase; distance must match root displacement."""
    if action not in ACTIONS:
        raise ValueError(f"No action {action}. Choose {ACTIONS} or author a Pose.")
    size = cast.height / 1.75
    u = clamp(t / 1.25 if phase is None else phase)
    breath = sin(t * 3.5) * (0.014 if action == "breath" else 0.005)
    p = Pose(root=v(root), yaw=yaw, beat=t)
    margin = 0.196 * cast.build * (1.065 if cast.gender == "man" else 1.0) + 0.079
    p.hands = [v(i * margin, 0.823, 0.066) for i in (-1, 1)]
    p.hip[1] += breath
    p.lean += breath * 0.87
    p.neck = (-p.lean * 0.86 + 0.012 * sin(t * 2), 0.0, 0.0)
    p.blink = clamp((0.065 - abs((t + 0.97) % 4.15 - 0.12)) / 0.053)
    p.mouth = speech
    if action in LOCOMOTION:
        run = action == "run"
        dist = distance / size * (-1 if action == "retreat" else 1)
        p.feet, p.planted, k = stride(dist, run, step)
        p.hip[0] += 0.019 * k
        p.hip[1] -= (0.048 if run else 0.039) + (0.054 if run else 0.031) * abs(k)
        p.twist = k * (0.155 if run else 0.084)
        p.lean = 0.32 if run else 0.10
        p.neck = (-p.lean * 0.94, -p.twist * 0.81, 0.032 * k)
        p.hairwind = (0.22 if run else 0.06) * abs(k)
        if action == "sneak":
            p.hip[1] -= 0.17
            p.lean = 0.32
            p.neck = (-0.29, 0.19 * sin(t * 1.6), 0.0)
        if action == "retreat":
            p.hands = [
                v(-margin + 0.027, 1.20 + 0.019 * k, 0.33 + 0.037 * k),
                v(margin - 0.02, 1.09 - 0.016 * k, 0.36 - 0.022 * k),
            ]
            p.grips = [0.11, 0.18]
            p.hand_roll = [-0.29, 0.19]
            p.wrist_flex = [-0.14, -0.06]
            p.lean = -0.13
            p.neck = (0.16, 0, 0)
            p.mood = "fear"
        if action == "carry":
            p.hands = [v(-0.217, 1.06, 0.38), v(0.217, 1.06, 0.38)]
            p.clenched = 0.9
        if action in ("walk", "run", "sneak"):
            gait_arms(cast, p, dist, run, action == "sneak", step)
    elif action == "jump":
        lift = 0.51 * sin(pi * u) ** 1.4
        p.hip[1] += lift - 0.16 * sin(2 * pi * u) ** 4
        p.feet = [a + v(0, lift * (1.19 + i * 0.25), -0.19 * lift) for i, a in enumerate(p.feet)]
        p.planted = [lift < 0.0001] * 2
        p.hands = [v(i * 0.41, 0.88 + 1.55 * lift, 0.1) for i in (-1, 1)]
        p.lean = 0.15
    elif action in ("crouch", "hide", "pickup"):
        q = s(u) if action != "pickup" else sin(pi * u) ** 2
        p.hip -= v(0, 0.47 * q, 0.19 * q)
        p.lean = 0.06 + 0.78 * q
        p.neck = (-p.lean * 0.6, 0.22 * sin(t * 3) * q if action == "hide" else 0, 0)
        p.hands = [mix(a, v(a[0], 0.52 if action == "hide" else 0.275, 0.33), q) for a in p.hands]
        if action == "hide":
            p.mood = "fear"
    elif action in ("scare", "panic"):
        k = s(u * 4)
        flinch = 0.047 * sin(12 * t) if action == "panic" else 0
        p.hip -= v(0, 0.11 * k, 0.066 * k)
        p.lean = -0.12 * k
        p.mood = "fear"
        p.mouth = max(p.mouth, 0.46 * k)
        p.neck = (0.17, -0.05, flinch * 1.8)
        p.hands = [
            mix(a, v(side * (0.33 + flinch), 1.25 + side * flinch, 0.28), k)
            for side, a in zip((-1, 1), p.hands)
        ]
        p.clenched = 0.0
    elif action == "glance":
        k = sin(pi * u)
        p.twist = -0.44 * k
        p.neck = (0.01, -1.02 * k, -0.05 * k)
        p.gaze = (-0.85 * k, 0)
    elif action == "talk":
        p.mouth = speech if speech else 0.6 * abs(sin(t * 16.0))
        p.neck = (0.066 * sin(t * 4.4), 0.072 * sin(t * 2), 0.015 * sin(t))
        p.hands[arm] = v(0.29 if arm else -0.29, 1.0 + 0.158 * sin(t * 5), 0.31)
    elif action in ("fall", "crawl"):
        k = s(u) if action == "fall" else 1.0
        swing = sin(distance * 10 / size) if action == "crawl" else 0.0
        p.hip = mix(p.hip, v(0.03 * swing, 0.26, -0.13), k)
        p.lean = 1.51 * k
        p.neck = (-0.71 * k, 0, 0.04 * k)
        for i, side in enumerate((-1, 1)):
            p.hands[i] = mix(p.hands[i], v(0.235 * side, 0.043, 0.68 + 0.15 * side * swing), k)
            p.feet[i] = mix(p.feet[i], v(0.15 * side, 0.032, -0.83 - 0.11 * side * swing), k)
            p.planted[i] = k == 0.0
            p.toes = (k * 1.12, k * 1.12)
    elif action in ("pass", "receive", "door"):
        p.lean = 0.19
        p.hands[arm] = mix(p.hands[arm], v((arm * 2 - 1) * 0.177, 1.09, 0.575), s(u))
        p.clenched = s(u)
    if target is not None:
        p.hands[arm] = mix(p.hands[arm], p.local(cast, target), weight)
        # The gait pole encodes a particular FK arc; use a contact pole instead
        # whenever the path of a hand is explicitly overridden.
        p.elbow_hints[arm] = None
    return p


def shade(c, k):
    return tuple(min(1.0, x * k) for x in color(c))


@lru_cache(maxsize=64)
def head(a):
    g = Mesh()
    skin = a.skin
    hair = a.hair_color
    jaw = {"round": 0.103, "heart": 0.078, "square": 0.106}[a.face]
    if a.age >= 61:
        hair = shade(hair, 1.45)
    # Asymmetric sagittal profile. A narrow, protruding nose catches a side light.
    g.shape(
        [
            (-0.133, 0.045, 0.054, 0.034),
            (-0.109, jaw, 0.085, 0.023),
            (-0.057, 0.108, 0.107, 0.009),
            (-0.002, 0.119, 0.122, 0.002),
            (0.065, 0.115, 0.118),
            (0.116, 0.097, 0.097),
            (0.144, 0.034, 0.058),
        ],
        skin,
        "skin",
        n=12,
    )
    g.shape(
        [
            (-0.054, 0.015, 0.013, 0.126),
            (-0.041, 0.019, 0.022, 0.13),
            (-0.023, 0.014, 0.017, 0.127),
            (0.015, 0.009, 0.009, 0.119),
        ],
        skin,
        "skin",
        n=5,
    )
    for sign in (-1, 1):
        g.ball((sign * 0.115, -0.018, -0.003), (0.019, 0.032, 0.018), skin, "skin", n=6, m=4)
        g.ball((sign * 0.115, -0.045, 0.003), (0.009, 0.009, 0.009), "#deb972", "steel", n=6, m=3)
        if a.age >= 55:
            g.rod(
                (sign * 0.046, -0.034, 0.112),
                (sign * 0.076, -0.023, 0.093),
                0.0014,
                shade(skin, 0.69),
                "skin",
                n=4,
            )
    if a.hair != "bald":
        g.shape(
            [
                (0.042, 0.137, 0.145, -0.009),
                (0.112, 0.13, 0.138, -0.008),
                (0.155, 0.106, 0.107, -0.011),
                (0.176, 0.054, 0.063, -0.021),
                (0.18, 0.021, 0.024, -0.018),
            ],
            hair,
            "hair",
            n=11,
            phase=0.18,
        )
        # Separate irregular locks around the occiput. Keep both eyes clear in profile.
        for j in range(10):
            ang = 1.50 + j * (2 * pi - 3.0) / 9
            h = 0.133 if a.hair == "bob" else 0.036 if a.hair in ("short", "ponytail") else 0.31
            h += 0.021 * cos(5.4 * j)
            zshift = 0.006 if a.hair == "bob" else 0.0
            m = g.at((0, 0, -0.008), ry(ang))
            m.shape(
                [
                    (-h, 0.044, 0.038, 0.14 + zshift),
                    (-h + 0.036, 0.055, 0.041, 0.14),
                    (0.062, 0.05, 0.033, 0.119),
                    (0.122, 0.04, 0.019, 0.097),
                ],
                shade(hair, 0.87 + 0.08 * (j % 4)),
                "hair",
                n=5,
            )
        for i in range(-2, 3):
            g.rod(
                (i * 0.028, 0.13, 0.073),
                (i * 0.045, 0.067 + 0.017 * i, 0.119 - 0.009 * i * i),
                (0.026, 0.02),
                hair,
                "hair",
                end=(0.034, 0.013),
                n=5,
            )
        if a.hair == "ponytail":
            g.rod((0, 0.086, -0.12), (0, -0.137, -0.233), 0.06, hair, "hair", end=0.034)
    if a.accessory == "glasses":
        for sign in (-1, 1):
            g.ring(
                (sign * 0.049, 0.009, 0.121), 0.04, 0.035, 0.01, "#332929", n=10, R=ry(0.38 * sign)
            )
        g.box((0, 0.01, 0.129), (0.031, 0.006, 0.008), "#5a4434")
    if a.accessory == "cap":
        g.ball((0, 0.13, -0.01), (0.154, 0.091, 0.171), a.jacket, "coat")
        g.box((0, 0.112, 0.156), (0.226, 0.016, 0.155), shade(a.jacket, 0.9), "coat")
    return g.data()


def face(g, a, p):
    g.stamp(head(a))
    fear = 1.0 if p.mood in ("fear", "panic") else 0.32 if p.mood in ("alert", "sad") else 0.0
    blink = clamp(p.blink)
    for sign in (-1, 1):
        eye = g.at((sign * 0.055, 0.003, 0.108), ry(0.48 * sign))
        e = (0.0125 + 0.007 * fear) * (1 - 0.96 * blink)
        eye.ball((0, 0, 0.001), (0.029, e + 0.003, 0.006), "#402828", "plain", n=8, m=4)
        if blink < 0.92:
            eye.ball((0, -0.001, 0.003), (0.025, e, 0.006), "#fff4d6", "plain", n=8, m=4, glow=0.22)
            xx = clamp(p.gaze[0], -1, 1) * 0.013 - sign * 0.0038
            yy = clamp(p.gaze[1], -1, 1) * e * 0.39
            eye.ball((xx, yy, 0.01), (0.009, 0.8 * e, 0.004), "#2d201d", "plain", n=7, m=4)
            eye.ball(
                (xx - 0.002, 0.004 + yy, 0.015),
                (0.0032, 0.0033, 0.002),
                "#ffedc5",
                "plain",
                n=5,
                m=3,
                glow=0.96,
            )
        ang = (0.006 + 0.006 * fear) if p.mood != "angry" else -0.016
        eye.rod(
            (sign * -0.029, 0.031 + ang + 0.009 * fear, 0),
            (sign * 0.031, 0.035 + 0.01 * fear, -0.002),
            0.006,
            shade(a.hair_color, 0.76),
            "hair",
            end=0.0038,
            n=5,
        )
    open_ = clamp(p.mouth + fear * 0.14)
    g.ball((0, -0.079, 0.11), (0.033, 0.0035 + 0.015 * open_, 0.005), "#782e31", "skin", n=8, m=4)
    if open_ > 0.08:
        g.ball(
            (0, -0.079, 0.112), (0.025, 0.002 + 0.011 * open_, 0.0044), "#201616", "plain", n=7, m=4
        )
        if open_ > 0.5:
            g.box((0, -0.072, 0.116), (0.032, 0.004, 0.003), "#f4dfc8", "plain")


@lru_cache(maxsize=64)
def body(a):
    g = Mesh()
    w = a.build * (1.065 if a.gender == "man" else 1)
    coat = a.jacket
    hem = {"raincoat": -0.143, "jacket": -0.06, "work": -0.061, "shirt": -0.031, "coat": -0.231}[
        a.outfit
    ]
    mat = "coat" if a.outfit == "raincoat" else "linen"
    g.shape(
        [
            (hem, 0.247 * w, 0.21, 0.012),
            (0.033, 0.221 * w, 0.161, -0.001),
            (0.18, 0.177 * w, 0.121),
            (0.345, 0.197 * w, 0.148, 0.014),
            (0.447, 0.232 * w, 0.121),
            (0.484, 0.16 * w, 0.108),
            (0.519, 0.082 * w, 0.074),
        ],
        coat,
        mat,
        n=10,
        phase=0.13,
    )
    # The low-poly placket and hem remain legible on a thumbnail.
    g.shape(
        [(hem - 0.008, 0.249 * w, 0.213, 0.012), (hem + 0.012, 0.243 * w, 0.207, 0.012)],
        shade(coat, 0.6),
        mat,
        n=10,
        phase=0.13,
    )
    g.face(
        [
            (-0.058, 0.44, 0.126),
            (0.058, 0.44, 0.126),
            (0.074, 0.529, 0.069),
            (-0.074, 0.529, 0.069),
        ],
        a.shirt,
        "denim",
    )
    for sgn in (-1, 1):
        g.tri(
            [(sgn * 0.121, 0.5, 0.083), (sgn * 0.079, 0.379, 0.169), (sgn * 0.017, 0.447, 0.142)],
            shade(coat, 0.75),
            mat,
        )
        if a.outfit != "shirt":
            g.box(
                (sgn * 0.128, 0.104, 0.104),
                (0.103, 0.078, 0.016),
                shade(coat, 0.87),
                mat,
                R=ry(0.6 * sgn),
            )
            g.box(
                (sgn * 0.128, 0.145, 0.111),
                (0.106, 0.022, 0.02),
                shade(coat, 0.7),
                mat,
                R=ry(0.6 * sgn),
            )
    for a0, b in [
        ((0, hem, 0.137), (0, 0.2, 0.13)),
        ((0, 0.2, 0.13), (0, 0.35, 0.167)),
        ((0, 0.35, 0.167), (0, 0.45, 0.133)),
    ]:
        g.rod(a0, b, 0.005, shade(coat, 0.53), mat, n=5)
    for h, z0 in ((0.09, 0.142), (0.209, 0.14), (0.338, 0.176), (0.426, 0.148)):
        g.ball((0.012, h, z0), (0.008, 0.008, 0.004), "#8e7750", "steel", n=5, m=3)
    if a.outfit == "raincoat":
        # Empty hood drapes over the back with a deep, darker inner fold.
        g.shape(
            [
                (0.259, 0.062, 0.047, -0.169),
                (0.325, 0.157, 0.078, -0.169),
                (0.443, 0.213, 0.106, -0.139),
                (0.509, 0.174, 0.098, -0.103),
                (0.552, 0.133, 0.079, -0.091),
            ],
            shade(coat, 0.93),
            mat,
            n=8,
        )
        g.rod((-0.137, 0.537, -0.085), (0.137, 0.537, -0.085), 0.036, coat, mat, side=Z, n=8)
        for side in (-1, 1):
            g.rod(
                (side * 0.15, 0.49, -0.13),
                (side * 0.09, 0.447, 0.127),
                0.035,
                shade(coat, 0.9),
                mat,
                end=0.023,
                n=6,
            )
    if a.accessory == "scarf":
        g.ball((0, 0.507, 0.015), (0.155, 0.057, 0.127), "#963336", "linen")
        g.box((-0.09, 0.392, 0.151), (0.082, 0.216, 0.031), "#b3383f", "linen", R=rz(-0.1))
    if a.backpack:
        g.box((0, 0.293, -0.206), (0.344, 0.392, 0.199), "#5a6250", "denim")
        g.box((0, 0.232, -0.313), (0.294, 0.171, 0.055), "#424b40", "denim")
        for side in (-1, 1):
            g.rod(
                (side * 0.146, 0.461, 0.096), (side * 0.13, 0.177, 0.09), 0.026, "#594635", "denim"
            )
            g.rod(
                (side * 0.146, 0.461, 0.096),
                (side * 0.14, 0.458, -0.227),
                0.027,
                "#594635",
                "denim",
            )
    return g.data()


@lru_cache(maxsize=64)
def shoe(a):
    g = Mesh()
    g.shape(
        [(0, 0.069, 0.136, 0.049), (0.03, 0.07, 0.144, 0.049), (0.048, 0.069, 0.142, 0.049)],
        "#daceab",
        "rubber",
        n=10,
    )
    g.shape(
        [
            (0.037, 0.068, 0.14, 0.05),
            (0.078, 0.067, 0.129, 0.044),
            (0.101, 0.064, 0.092, 0.008),
            (0.155, 0.062, 0.071, -0.011),
        ],
        a.shoe,
        "denim",
        n=10,
    )
    g.ball((0, 0.055, 0.142), (0.064, 0.037, 0.052), "#dfd2ad", "rubber", n=8, m=4)
    for i in range(4):
        g.box(
            (0, 0.107 - i * 0.008, 0.055 + i * 0.018),
            (0.081, 0.008, 0.009),
            "#e1d4ae",
            "linen",
            R=ry((-0.14 if i % 2 else 0.14)),
        )
    return g.data()


def grip_point(side, pinch=False):
    """Local anchor between fingers and palm, not the centre of the skin mesh."""
    if pinch:
        return v(-side * 0.015, 0.039, 0.040)
    return v(0, 0.018, 0.034)


def hand(g, p, basis, a, side, grip, pinch):
    # Each finger bends into the palm on two segments. The palm stays attached
    # to the wrist; only finger joints curl. Mirrored thumbs meet the index.
    m = g.at(p, basis)
    m.shape(
        [
            (-0.049, 0.022, 0.020),
            (-0.021, 0.034, 0.026),
            (0.019, 0.032, 0.021),
            (0.032, 0.027, 0.015),
        ],
        a.skin,
        "skin",
        n=8,
    )
    thumb_side = -side
    contact = grip_point(side, True)
    for j in range(4):
        x = (j - 1.5) * 0.015
        is_index = j == (3 if thumb_side > 0 else 0)
        curl = 0.13 + grip * 1.13 + 0.12 * abs(1.5 - j)
        joint = v(x, 0.023, 0.007)
        mid = joint + v(x * 0.08 * (1 - grip), cos(curl), sin(curl)) * (
            0.026 - 0.002 * abs(1.5 - j)
        )
        tip = mid + v(0, cos(curl * 1.76), sin(curl * 1.76)) * 0.019
        if is_index:
            mid = mix(mid, contact + v(thumb_side * 0.009, 0.009, -0.013), pinch)
            tip = mix(tip, contact + v(-thumb_side * 0.003, 0.005, -0.003), pinch)
        m.rod(joint, mid, 0.009, a.skin, "skin", end=0.008, n=5, side=X)
        m.rod(mid, tip, 0.008, a.skin, "skin", end=0.007, n=5, side=X)
    th = v(thumb_side * 0.026, -0.021, 0.009)
    kn = v(thumb_side * (0.041 - 0.013 * grip), 0.004, 0.024)
    tip = mix(
        v(thumb_side * (0.044 - 0.033 * grip), 0.031, 0.018 + 0.024 * grip),
        contact + v(thumb_side * 0.003, -0.005, 0.003),
        pinch,
    )
    m.rod(th, kn, 0.012, a.skin, "skin", end=0.0105, n=5, side=Z)
    m.rod(kn, tip, 0.0105, a.skin, "skin", end=0.009, n=5, side=Z)


def arm_plane(n, R, side, hint, influence):
    # Transport the rest bend as the target moves. Projecting one static
    # world axis made a near-sideways wrist jump to a different roll branch.
    rest = R @ v(0, -0.8, 0.6)
    elbow = R @ unit(v(side * 0.27, -0.6, -0.8))
    k = cross(rest, n)
    d = 1.0 + rest @ n
    if d > 1e-6:
        elbow += cross(k, elbow) + cross(k, cross(k, elbow)) / d
    else:
        # An exactly antipodal reach (far above/behind the shoulder) has
        # no unique transported orientation. Keep the elbow on its own side.
        elbow = R @ v(side, 0, 0)
    elbow = unit(elbow - n * (elbow @ n), R @ v(side, 0, 0))
    if hint is not None and influence > 0:
        b = hint - n * (hint @ n)
        if length(b) > 1e-7:
            b = unit(b)
            theta = atan2(n @ cross(elbow, b), elbow @ b)
            elbow = twist_axis(n, theta * clamp(influence), elbow)
    return elbow


def solve_arm(sh, target, R, side, flex, roll, hint=None, influence=1.0):
    """Solve shoulder, elbow, wrist, palm without stretching any of the three links."""
    n = unit(target - sh, R @ -Y)
    b = arm_plane(n, R, side, hint, influence)
    flex = clamp(flex, -ARM_FLEX_LIMIT, ARM_FLEX_LIMIT)
    span = arm_span(flex)
    el, palm, error = ik(sh, target, ARM_UPPER, span, b)
    direction = unit(palm - el, n)
    normal = -side * unit(cross(n, b))
    across = unit(cross(direction, normal))
    Rhand = np.column_stack((across, direction, normal)) @ ry(clamp(roll, -1.2, 1.2))
    delta = atan2(ARM_PALM * sin(flex), ARM_FORE + ARM_PALM * cos(flex))
    wrist = el + ARM_FORE * (Rhand @ rx(-delta) @ Y)
    palm_basis = Rhand @ rx(flex - delta)
    return el, wrist, palm, palm_basis, normal, error


def align_grip(a, p, i, point):
    """Keep the contact inside the closed fingers, not in the wrist or the hand mesh."""
    side = i * 2 - 1
    R = torso(p)
    sh = shoulder(a, p, R, side)
    centre = point
    for _ in range(7):
        basis = solve_arm(
            sh,
            centre,
            R,
            side,
            p.wrist_flex[i],
            p.hand_roll[i],
            p.elbow_hints[i],
            p.elbow_weights[i],
        )[3]
        centre = point - basis @ grip_point(side)
    p.hands[i] = centre


def light_grip(a, p, i, t):
    """Tuck the elbow and carry a light from the chest with restrained breath/step sway."""
    side = i * 2 - 1
    width = a.build * (1.065 if a.gender == "man" else 1.0)
    u = sin(t * 3.2)
    # Leading arm is stabilised by the weight of the light, not another gait arm.
    p.hands[i] = p.hip + ry(p.twist * 0.39) @ v(
        side * (0.196 * width + 0.035) + 0.012 * u,
        0.347 + 0.009 * sin(1.3 + t * 5),
        0.389 + 0.015 * u,
    )
    p.elbow_hints[i] = None
    p.grips[i], p.hand_roll[i], p.wrist_flex[i] = 0.71, -side * 0.28, 0.11


def skeleton(a, p):
    """Return local joint centres plus explicit reach errors, never implicit rubber limbs."""
    R = torso(p)
    neck = p.hip + R @ v(0, 0.539, 0)
    skull = neck + R @ v(0, 0.116, 0.018)
    legs = []
    arms = []
    wrists = []
    palms = []
    seams = []
    errors = []
    for i, side in enumerate((-1, 1)):
        ha = p.hip + v(side * 0.096 * a.build, 0.004, 0)
        ankle = p.feet[i] + v(0, 0.093, 0)
        knee, foot, e = ik(ha, ankle, 0.438, 0.447, v(side * 0.092, 0, 1.0))
        legs.append((ha, knee, foot))
        errors.append(e)
        sh = shoulder(a, p, R, side)
        elbow, wrist, palm, basis, seam, e = solve_arm(
            sh,
            p.hands[i],
            R,
            side,
            p.wrist_flex[i],
            p.hand_roll[i],
            p.elbow_hints[i],
            p.elbow_weights[i],
        )
        arms.append((sh, elbow, palm))
        wrists.append(wrist)
        palms.append(basis)
        seams.append(seam)
        errors.append(e)
    return dict(
        hips=p.hip,
        neck=neck,
        skull=skull,
        legs=legs,
        arms=arms,
        errors=errors,
        R=R,
        wrists=wrists,
        palms=palms,
        seams=seams,
    )


def draw(f, a, p, debug=False):
    """Build the same character from any camera. Returned markers are in world space."""
    g = f.opaque.at(p.root, ry(p.yaw), a.height / 1.75)
    b = skeleton(a, p)
    R = b["R"]
    coat = a.jacket
    g.stamp(body(a), p.hip, R)
    g.rod(p.hip + R @ v(0, 0.47, 0), b["skull"], 0.073, a.skin, "skin", end=0.062, n=8)
    pitch, yaw, roll = p.neck
    tilt = R @ ry(yaw) @ rx(pitch) @ rz(roll)
    head_scale = 1.09 if a.age < 14 else 1.0
    face(g.at(b["skull"], tilt, head_scale), a, p)
    for i, side in enumerate((-1, 1)):
        hip, knee, ankle = b["legs"][i]
        leg = a.build**0.56
        g.rod(hip, knee, 0.096 * leg, a.pants, "denim", end=0.095 * leg, n=8)
        g.ball(knee, (0.096 * leg, 0.098, 0.096 * leg), a.pants, "denim", n=7, m=4)
        g.rod(knee, ankle, 0.092 * leg, a.pants, "denim", end=0.067 * leg, n=8)
        g.rod(
            mix(knee, ankle, 0.77),
            mix(knee, ankle, 0.86),
            0.079 * leg,
            shade(a.pants, 1.16),
            "denim",
            n=8,
        )
        g.stamp(shoe(a), ankle - Y * 0.093, ry(side * 0.08) @ rx(p.toes[i]))
        sh, el, palm = b["arms"][i]
        wrist, basis, seam = b["wrists"][i], b["palms"][i], b["seams"][i]
        mat = "coat" if a.outfit == "raincoat" else "linen"
        sleeve = a.build**0.57
        u, l = unit(el - sh), unit(wrist - el)
        cuff = wrist - l * 0.018
        # A continuous sleeve with a locked seam, not two rotating polygons
        # overlapping a ball on the elbow. Ease the cloth around sharp bends.
        g.ball(sh, (0.084 * sleeve, 0.075, 0.085 * sleeve), coat, mat, n=7, m=4)
        g.rope(
            [sh, el - 0.061 * u, el + 0.018 * (l - u), el + 0.064 * l, cuff],
            [q * sleeve for q in (0.086, 0.071, 0.068, 0.064, 0.048)],
            coat,
            mat,
            n=7,
            side=seam,
        )
        g.rod(
            cuff - 0.027 * l,
            cuff + 0.006 * l,
            0.051 * sleeve,
            shade(coat, 0.88),
            mat,
            end=0.047 * sleeve,
            n=7,
            side=seam,
        )
        g.rod(cuff, wrist + (palm - wrist) * 0.27, 0.025, a.skin, "skin", end=0.023, n=6, side=seam)
        hand(g, palm, basis, a, side, arm_grip(p, i), clamp(p.pinches[i]))
        contact = g.point(ankle - v(0, 0.093, -0.035))
        if contact[1] < 0.28 and abs(p.root[1]) < 0.05:
            f.alpha.contact(
                (contact[0], 0.003, contact[2]), 0.18, 0.135, 0.61 * (1 - clamp(contact[1] / 0.32))
            )
    markers = {
        "head": g.point(b["skull"]),
        "chest": g.point(p.hip + R @ v(0, 0.36, 0)),
        "eyes": g.point(b["skull"] + tilt @ v(0, 0, 0.117)),
        "hands": [g.point(z[-1]) for z in b["arms"]],
        "wrists": [g.point(z) for z in b["wrists"]],
        "elbows": [g.point(z[1]) for z in b["arms"]],
        "shoulders": [g.point(z[0]) for z in b["arms"]],
        "palm_basis": [g.R @ m for m in b["palms"]],
        "grips": [
            g.point(arm[-1] + mat @ grip_point(side))
            for side, arm, mat in zip((-1, 1), b["arms"], b["palms"])
        ],
        "pinches": [
            g.point(arm[-1] + mat @ grip_point(side, True))
            for side, arm, mat in zip((-1, 1), b["arms"], b["palms"])
        ],
        "feet": [g.point(z[-1] - Y * 0.093) for z in b["legs"]],
        "planted": p.planted,
        "errors": [e * a.height / 1.75 for e in b["errors"]],
    }
    f.marks[a.name] = markers
    return markers
