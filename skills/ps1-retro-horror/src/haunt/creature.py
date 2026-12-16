"""Original joint graphs. Long-neck socket rig and generated surface walkers."""

from dataclasses import dataclass
from math import floor
from .math3 import *
from .mesh import Mesh
from .human import shade


@dataclass(frozen=True)
class Species:
    name: str = "The Fold"
    form: str = "fold"
    tint: str = "#e6d9bb"
    shell: str = "#736459"
    scale: float = 1.0
    reach: float = 1.48
    neck: float = 1.12
    pairs: int = 2
    cadence: float = 1.4
    gait: str = "jerk"
    fingers: int = 5

    def __post_init__(self):
        if self.form not in ("fold", "molt", "watcher", "spire"):
            raise ValueError("unknown species form")
        if self.gait not in ("jerk", "creep", "lunge"):
            raise ValueError("bad gait")
        if (
            self.scale <= 0
            or self.reach <= 0
            or not 1 <= self.pairs <= 12
            or not 2 <= self.fingers <= 9
        ):
            raise ValueError("check limb counts and dimensions")


BESTIARY = {
    "fold": Species(),
    "molt": Species("Molt", "molt", "#9f9884", "#4a554f", 0.92, 1.15, 0.42, 5, 1.9, "creep", 3),
    "watcher": Species(
        "Hall Walker", "watcher", "#b9ac9d", "#594439", 1.33, 1.42, 0.66, 1, 0.96, "jerk", 4
    ),
    "spire": Species(
        "Anvil Rain", "spire", "#837a69", "#262d34", 9.0, 2.05, 0.82, 1, 0.29, "lunge", 6
    ),
}


def skull(g, c, mouth=0.0, size=1.0):
    """No eyes. Asymmetric occiput and a seam near the chin, not a featureless sphere."""
    h = g.at(scale=size)
    h.shape(
        [
            (-0.171, 0.036, 0.049, 0.09),
            (-0.137, 0.073, 0.098, 0.069),
            (-0.058, 0.119, 0.162, 0.024),
            (0.011, 0.14, 0.181),
            (0.10, 0.126, 0.159, -0.008),
            (0.155, 0.095, 0.113, -0.026),
            (0.178, 0.034, 0.054, -0.032),
        ],
        c.tint,
        "monster",
        n=9,
        phase=0.11,
    )
    h.ball(
        (0.001, -0.109, 0.177),
        (0.044, 0.011 + mouth * 0.027, 0.014),
        "#2b1f1b",
        "plain",
        n=6,
        m=4,
        R=rz(0.14),
    )
    if c.form in ("watcher", "spire"):
        for i in (-1, 1):
            h.rod(
                (i * 0.094, 0.114, -0.016),
                (i * 0.192, 0.314, 0.016),
                0.037,
                c.shell,
                "bark",
                end=0.003,
                n=5,
            )
        for i in range(-2, 3):
            h.rod(
                (i * 0.019, -0.13, 0.089),
                (i * 0.031, -0.23 + 0.01 * abs(i), 0.162),
                0.012,
                c.shell,
                "monster",
                end=0.002,
                n=5,
            )


def claw(g, c, p, yaw=0.0, grasp=0.0, spread=1.0, size=1.0, pitch=0.0):
    """Digits fork from a real palm; fingertips land at local y=-.176 at full extension."""
    h = g.at(p, ry(yaw) @ rx(pitch), size)
    h.rod(
        (0, 0.0, 0), (0, -0.078, 0.093), (0.039, 0.032), c.tint, "monster", end=(0.083, 0.021), n=7
    )
    for k in range(c.fingers):
        q = (k / (c.fingers - 1) - 0.5) * 2.0
        a = v(q * 0.067, -0.067, 0.087 - 0.022 * abs(q))
        b = v(q * 0.111 * spread, -0.106, 0.198 - 0.053 * q * q)
        d = v(q * 0.163 * spread, -0.17 + 0.021 * grasp, 0.262 - 0.094 * q * q - 0.112 * grasp)
        h.rod(a, b, 0.016, c.tint, "monster", end=0.011, n=5)
        h.rod(b, d, 0.012, c.tint, "monster", end=0.0055, n=5)
        h.rod(
            d,
            d + v(q * 0.005, -0.004, 0.013 - 0.021 * grasp),
            0.0058,
            c.shell,
            "monster",
            end=0.001,
            n=4,
        )


def arm(g, c, joints, side, thickness=1):
    """Link count is not fixed: the Fold has two elbows and a wrist."""
    for k, (a, b) in enumerate(zip(joints, joints[1:])):
        r = (0.071, 0.052, 0.044, 0.036)[min(k, 3)] * thickness
        g.rod(a, b, r, c.tint, "monster", end=r * 0.76, n=6, side=Z)
        g.ball(a, (r * 1.1, r * 1.1, r * 1.1), c.tint, "monster", n=6, m=3)
    g.rod(
        mix(joints[-1], joints[-2], 0.22),
        joints[-1],
        0.036 * thickness,
        c.tint,
        "monster",
        end=0.043 * thickness,
        n=5,
    )


def fold(
    f,
    c,
    pelvis,
    chest,
    neck,
    forelimbs,
    tail,
    chin=(0.0, 0.0, 0.0),
    mouth=0.0,
    hands=None,
    power=1.0,
):
    """Special directable rig for climbing through a tight aperture, local +Z forward.
    All arguments are WORLD knots; silhouette before body volume, sharp but linked joints.
    """
    g = f.opaque
    g.rod(
        pelvis,
        chest,
        (0.134, 0.14),
        shade(c.tint, 0.79),
        "monster",
        end=(0.234, 0.163),
        n=9,
        side=Z,
    )
    g.ball(chest, (0.186, 0.16, 0.238), shade(c.tint, 0.89), "monster", n=9, m=5)
    for i in range(4):
        k = mix(pelvis, chest, 0.22 + 0.156 * i)
        g.rod(
            k + v(0.038, 0.107, 0),
            k + v(-0.025, 0.148, 0),
            0.025,
            c.shell,
            "monster",
            end=0.007,
            n=5,
        )
    g.rope(
        [chest] + neck,
        [0.125]
        + [
            mix(0.104, 0.069, min(1.0, i / 4)) + 0.034 * s(i / (len(neck) - 1))
            for i in range(len(neck))
        ],
        c.tint,
        "monster",
        n=8,
        side=Z,
    )
    skull(g.at(neck[-1], ry(-pi / 2 + chin[1]) @ rx(chin[0]) @ rz(chin[2])), c, mouth, 1.094)
    for i, side in enumerate((-1, 1)):
        j = forelimbs[i]
        arm(g, c, j, side)
        spec = hands[i] if hands else {}
        claw(g, c, j[-1], -pi / 2 + side * 0.18, **spec)
        if j[-1][1] < 0.3:
            f.alpha.contact((j[-1][0] - 0.09, 0.003, j[-1][2]), 0.265, 0.17, 0.55)
        if tail:
            h = tail[i]
            arm(g, c, h, side, 0.79)
            claw(g, c, h[-1], -pi / 2 + side * 0.48, size=0.68)
    f.marks[c.name] = {"head": neck[-1], "chest": chest, "hands": [j[-1] for j in forelimbs]}


def pursue(path, distance, standoff=0.75):
    """Arc-length pursuit. Provide the target's travelled distance, not wall-clock seconds."""
    root, forward = route(path, max(0.0, distance - standoff))
    return root, atan2(forward[0], forward[2])


def spawn(
    f,
    c,
    t,
    root=(0, 0, 0),
    yaw=0.0,
    distance=0.0,
    surface="floor",
    extension=1.0,
    lunging=0.0,
    bend=0.0,
    scale=1.0,
):
    """Surface contact frame transforms the complete skeleton, including claw tips."""
    if surface not in ("floor", "wall", "ceiling", "right"):
        raise ValueError("surface: floor/wall/ceiling/right")
    base = {"floor": I, "wall": rx(pi / 2), "ceiling": rz(pi), "right": rz(-pi / 2)}[surface]
    turn = base @ ry(yaw)
    size = c.scale * scale
    g = f.opaque.at(root, turn, size)
    phase = t * c.cadence
    if c.gait == "jerk":
        phase = floor(phase) + s(clamp(((phase % 1) - 0.63) / 0.37))
    elif c.gait == "lunge":
        phase += 0.36 * sin(phase * pi * 2)
    a = sin(phase * 2 * pi)
    upright = c.form in ("watcher", "spire")
    h = 1.42 if upright else 0.52
    back = 0.08 if upright else -0.63
    chest = v(0.043 * a, h + 0.055 * a, 0.12 + 0.17 * lunging)
    pelvis = v(-0.02 * a, 0.86 if upright else 0.46, back)
    g.rod(pelvis, chest, (0.147, 0.14), c.shell, "bark", end=(0.242, 0.171), n=9)
    for i in range(c.pairs):
        progress = i / max(1, c.pairs - 1)
        p = mix(chest, pelvis, progress)
        if c.form == "molt":
            p += v(0.064 * sin(i + phase * 3), 0, -progress * 0.61)
            g.ball(p, (0.235, 0.19, 0.261), c.shell, "bark", n=8, m=4)
            g.rod(p + 0.103 * Y, p + 0.34 * Y - 0.12 * Z, 0.046, c.tint, "monster", end=0.005, n=5)
        for side in (-1, 1):
            joint = p + X * (side * 0.151)
            stride = 0.96 if not upright else 1.17
            k = (distance / size / stride + (0 if side == 1 else 0.5) + i * 0.45) % 1
            q = s((k - 0.53) / 0.47)
            lift = 0.22 * sin(q * pi)
            z = stride * (0.265 - k + q)
            if upright:
                tip = v(
                    side * (0.4 + 0.12 * a),
                    h - c.reach * 0.89 + 0.24 * abs(a),
                    0.12 + side * 0.21 * a,
                )
                elbow, tip, _ = ik(joint, tip, c.reach * 0.52, c.reach * 0.49, v(side, -0.2, -1))
                arm(g, c, [joint, elbow, tip], side)
                claw(g, c, tip, grasp=s(a), size=1.05)
                hp = pelvis + v(side * 0.07, 0, 0)
                foot = v(side * 0.13, lift + 0.087, z + back)
                knee, foot, _ = ik(hp, foot, 0.463, 0.46, v(0.44 * side, 0, -1))
                g.rod(hp, knee, 0.092, c.shell, "monster", end=0.052)
                g.rod(knee, foot, 0.051, c.tint, "monster", end=0.035)
                g.rod(foot, foot + v(0, -0.069, 0.15), 0.041, c.tint, "monster", end=0.019)
            else:
                span = 0.41 + 0.28 * c.reach
                palm = v(side * span, 0.125 + lift, z + joint[2] + 0.16)
                elbow, tip, _ = ik(joint, palm, c.reach * 0.57, c.reach * 0.56, v(side, 0.7, -0.7))
                arm(g, c, [joint, elbow, tip], side, 0.78)
                claw(g, c, tip, side * 0.4, size=0.71, spread=0.77)
    m = clamp(extension) * c.neck + 0.09
    end = chest + v(0.128 * a + bend, m * (1 if upright else 0.53), m * (0.43 if upright else 0.84))
    line = [
        bezier(chest, chest + v(0.22 * a, 0.18, 0.21), end + v(-0.14, -0.16, -0.25), end, i / 7)
        for i in range(8)
    ]
    g.rope(line, [0.12, 0.1, 0.082, 0.071, 0.066, 0.071, 0.079, 0.095], c.tint, "monster")
    skull(g.at(end, rx(0.14 + 0.24 * a) @ rz(0.22 * a)), c, 0.5 * (1 + a), 0.94)
    if c.form == "spire":
        for side in (-1, 1):
            g.rod(
                chest + v(side * 0.14, 0, 0),
                chest + v(side * 0.47, 0.49, -0.16),
                0.09,
                c.shell,
                "bark",
                end=0.008,
                n=5,
            )
    f.marks[c.name] = {"head": g.point(end), "chest": g.point(chest)}
    return f.marks[c.name]
