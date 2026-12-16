"""Portable shot contract. Build JSON data, not executable scene descriptions.
A Python director may explicitly pass a user-authored builder/pose pair to Stage.
"""

from functools import lru_cache
from pathlib import Path
import math, json, re, hashlib
from dataclasses import replace
from .math3 import *
from .gl import Frame, DEFAULT
from .camera import camera, MODES
from .human import Cast, Pose, draw, motion, route_feet, align_grip, light_grip, LOCOMOTION, ACTIONS
from .creature import BESTIARY, spawn, pursue
from .places import build, atmosphere, SETS
from .props import basket, telephone, prop, door
from .weather import scatter


def safe_id(s):
    if not isinstance(s, str) or not re.fullmatch(r"[a-zA-Z0-9][A-Za-z0-9_-]{0,80}", s):
        raise ValueError(f"Use a simple stable ASCII id, got {s!r}")
    return s


def validate(data):
    if data["fps"] != 30 or data["aspect"] not in ("16:9", "9:16"):
        raise ValueError("fps: 30, aspect: 16:9 or 9:16")
    if any(k not in DEFAULT for k in data.get("style", {})):
        raise ValueError("Unknown global style channel")
    w, h = data.get("internal", [640, 360])
    if not (w, h) in (
        (320, 180),
        (384, 216),
        (480, 270),
        (512, 288),
        (640, 360),
        (768, 432),
        (960, 540),
    ):
        raise ValueError("internal is a landscape 16:9 base size, e.g. [640,360]")
    for who, cast in data.get("cast", {}).items():
        safe_id(who)
        Cast(name=who, **cast)
    seen = set()
    if not data["scenes"]:
        raise ValueError("Empty cut")
    for sc in data["scenes"]:
        sid = safe_id(sc["id"])
        if sid in seen:
            raise ValueError("Duplicate scene id " + sid)
        seen.add(sid)
        if sc["set"] not in SETS:
            raise ValueError(f"{sid}: bad set")
        if type(sc["frames"]) is not int or not 1 <= sc["frames"] <= 5400:
            raise ValueError(
                "Use 1..5400 frames per scene for bounded audio RAM. Split long films into scenes."
            )
        if sc.get("motion_fps", 30) not in (5, 6, 10, 12, 15, 20, 24, 30):
            raise ValueError("bad motion_fps")
        if sc["set"] == "last-spin" and sc["frames"] != 1125:
            raise ValueError("Last Spin is a timed example. Use laundromat for a new shoot.")
        if not sc.get("shots") or sc["shots"][0].get("at") != 0:
            raise ValueError(f"{sid}: missing shot at 0")
        after = -1
        shot_ids = set()
        for shot in sc["shots"]:
            key = safe_id(shot["id"])
            if (
                key in shot_ids
                or type(shot["at"]) is not int
                or not after < shot["at"] < sc["frames"]
            ):
                raise ValueError("Unique shots in frame order needed in " + sid)
            shot_ids.add(key)
            after = shot["at"]
            if shot.get("mode", "keys") not in MODES:
                raise ValueError("Unknown camera mode")
            if any(k not in DEFAULT for k in shot.get("light", {})):
                raise ValueError("Unknown shot light channel")
            for keyframes in [shot.get("keys", []), shot.get("vertical", [])]:
                prev = -1
                for mark in keyframes:
                    if not (
                        mark[0] > prev and len(mark[1]) == len(mark[2]) == 3 and 8 <= mark[3] <= 126
                    ):
                        raise ValueError(
                            "Camera keys: [relative second, eye, aim, fov, optional roll in degrees]"
                        )
                    prev = mark[0]
        names = set()
        for row in sc.get("actors", []):
            if row["id"] not in data.get("cast", {}):
                raise ValueError("Add actor to cast: " + row["id"])
            if row["id"] in names:
                raise ValueError("Use one track per actor")
            names.add(row["id"])
            prev = -1
            for clip in row.get("beats", [row]):
                clip = {**row, **clip}
                if clip.get("action", "idle") not in ACTIONS:
                    raise ValueError("Unknown actor action")
                if not prev < clip.get("start", 0) < clip.get("end", sc["frames"] / 30):
                    raise ValueError("actor beats must be in time order with end after start")
                prev = clip.get("start", 0)
                if clip.get("arm", 1) not in (0, 1):
                    raise ValueError("arm must be 0 or 1")
        for x in sc.get("monsters", []):
            if x["species"] not in BESTIARY:
                raise ValueError("Unknown creature preset")
            key = safe_id(x.get("id", x["species"]))
            if key in names:
                raise ValueError("Duplicate character or creature ID")
            names.add(key)
            if (
                x.get("surface", "floor") not in ("wall", "ceiling", "floor", "right")
                or x.get("scale", 1.0) <= 0
            ):
                raise ValueError("Check creature scale and support surface")
        for key in ("kind", "to"):
            if sc.get("weather", {}).get(key, "dust") not in (
                "clear",
                "snow",
                "dust",
                "ash",
                "rain",
            ):
                raise ValueError("Check weather vocabulary")
        for start, end in sc.get("black_ranges", []):
            if not (0 <= start < end <= sc["frames"]):
                raise ValueError("Invalid expected blackout")
        if sc.get("portal", [0, 1])[0] >= sc.get("portal", [0, 1])[1]:
            raise ValueError("Portal needs opening start and end")
        for side in ("light", "light_end"):
            for k in sc.get(side, {}):
                if k not in DEFAULT:
                    raise ValueError("Unknown lighting key " + k)
        if any(k not in DEFAULT for k in sc.get("effects", {})):
            raise ValueError("Unknown effect channel")
    return data


def load(path):
    return validate(json.loads(Path(path).read_text("utf-8-sig")))


def shot_for(scene, frame):
    shots = scene["shots"]
    i = max(k for k, shot in enumerate(shots) if frame >= shot["at"])
    end = shots[i + 1]["at"] if i < len(shots) - 1 else scene["frames"]
    return shots[i], (frame - shots[i]["at"]) / 30, (end - shots[i]["at"]) / 30


def avatar(f, scene, cast, row, t, duration, speech=None):
    options = {k: v_ for k, v_ in row.items() if k != "beats"}
    if row.get("beats"):
        candidates = [q for q in row["beats"] if q.get("start", 0.0) <= t]
        if not candidates:
            return
        options.update(candidates[-1])
    q = options
    t0 = q.get("start", 0.0)
    t1 = q.get("end", duration)
    if t < t0 or (t >= t1 and q.get("hide_after", False)):
        return
    frac = clamp((t - t0) / (t1 - t0))
    u = s(frac) if q.get("ease", False) else frac
    a = v(q.get("from", (0, 0, 0)))
    b = v(q.get("to", a))
    path = q.get("path")
    path = [v(x) for x in path] if path else [a, b]
    if q.get("avoid") and len(path) == 2:
        path = go_around(a, b, scene.get("colliders", []), q.get("radius", 0.25))
    length_m = sum(length(y - x) for x, y in zip(path, path[1:]))
    along = length_m * u
    action = q.get("action", "idle")

    def trajectory(d):
        if length_m < 1e-6:
            return a, q.get("yaw", 0)
        if d < 0:
            _, direction = route(path, 0)
            x = a + d * direction if "path" not in q else path[0] + d * direction
        else:
            x, direction = route(path, d)
            x = x + max(0, d - length_m) * direction
        yaw = q.get("yaw", atan2(direction[0], direction[2]) + (pi if action == "retreat" else 0))
        return x, yaw

    root, yaw = trajectory(along)
    if "turn_to" in q:
        yaw = mix(yaw, q["turn_to"], s(frac))
    direction = ry(yaw) @ Z
    c = cast[row["id"]]
    tar = q.get("target")
    arm = q.get("arm", 1)
    item = q.get("item")
    door_grip = tar == "door"
    if tar == "door":
        # The same pivot produces the handle in atmosphere(); do not add a second door.
        ang = -ramp(t, *scene.get("portal", [2.0, 4.0])) * 1.58
        tar = v(-0.61, 0, -5.266) + ry(ang) @ v(1.098, 1.0, 0.113)
    elif isinstance(tar, str):
        raise ValueError("target must be a world point or door")
    if tar is not None:
        tar = v(tar)
    if "target_keys" in q:
        tar = curve(t, [(sec, v(point)) for sec, point in q["target_keys"]])
    # Rotate a planted step around the real door hinge, not along a chord through its panel.
    grab = q.get("target") == "door" and q.get("ride_handle", False)
    if grab:
        arm = q.get("arm", 1)
        size = c.height / 1.75
        pivot = v(-0.61, 0, -5.266)
        offset = v(1.098 + (0.19 if arm else -0.19) * size, 0, 0.113 + 0.49 * size)
        radius = length(offset)

        def orbit(d):
            return pivot + ry(-d / radius) @ offset, pi - d / radius

        along = -ang * radius
        root, yaw = orbit(along)
        direction = ry(yaw) @ Z
    p = motion(
        c,
        t - t0,
        action,
        root,
        yaw,
        distance=along,
        phase=q.get("phase", frac),
        target=tar,
        arm=q.get("arm", 1),
        step=q.get("stride"),
        speech=speech or 0.0,
        weight=q.get("weight", 1),
    )
    if speech is not None:
        p.mouth = speech
    if grab:
        p.hip[1] -= 0.038
        route_feet(p, c, along, orbit, step=0.86, run=False)
    if item == "flashlight":
        if tar is None:
            light_grip(c, p, arm, t)
        else:
            p.grips[arm] = 0.71
    elif item in ("basket", "phone"):
        p.grips[arm] = 0.72
    pickup = item == "box" and action == "pickup"
    if pickup:
        down = frac < 0.5
        amount = s(frac * 2) if down else s(2.0 - 2 * frac)
        # A two-handed object rests on the floor until the fingers reach both grips.
        p.hip = v(0, 0.916 - 0.449 * amount, -0.19 * amount)
        p.lean = 0.069 + 0.777 * amount
        p.feet = [v(-0.105, 0, 0.265), v(0.105, 0, -0.265)]
        p.hands = [
            mix(
                v(i * 0.267, 0.827, 0.07) if down else v(i * 0.217, 1.06, 0.38),
                v(i * 0.217, 0.153, 0.279),
                amount,
            )
            for i in (-1, 1)
        ]
        p.grips = [ramp(frac, 0.33, 0.5) * 0.83] * 2
    if (
        length_m > 0
        and action in LOCOMOTION
        and action != "retreat"
        and "turn_to" not in q
        and "yaw" not in q
    ):
        route_feet(
            p,
            c,
            along,
            trajectory,
            step=q.get("stride", 1.55 if action == "run" else 1.06),
            run=action == "run",
        )
    if not length_m and action in LOCOMOTION and not q.get("in_place", False):
        raise ValueError(f'{row["id"]}: walking needs a path or distinct from/to')
    p.mood = q.get("mood", p.mood)
    p.gaze = tuple(q.get("gaze", p.gaze))
    if "look" in q:
        look = ry(-yaw) @ (v(q["look"]) - root - Y * c.height * 0.89)
        turn = atan2(look[0], look[2])
        tilt = -atan2(look[1], math.hypot(look[0], look[2]))
        p.neck = (clamp(tilt, -0.7, 0.7) - p.lean, clamp(turn, -1.16, 1.16), 0.0)
        p.gaze = (clamp(turn, -0.9, 0.9), clamp(-tilt, -0.9, 0.9))
    for k, target in enumerate(q.get("hands", [])):
        if target is not None:
            p.hands[k] = p.local(c, v(target))
            p.elbow_hints[k] = None
    if door_grip:
        p.grips[arm] = 0.79
        align_grip(c, p, arm, p.local(c, tar))
    marks = draw(f, c, p)
    marks["forward"] = direction
    marks["root"] = root
    if tar is not None:
        marks["target_error"] = length(tar - marks["grips" if door_grip else "hands"][arm])
    if item:
        anchor = marks["grips"][arm]
        m = f.opaque.at(anchor, ry(q.get("item_yaw", yaw)))
        if item == "flashlight":
            beam = unit(v(q["look"]) - anchor, direction) if "look" in q else direction
            # The lens and cone use the same axis all the way through the held
            # prop. Tie its handle to the closed fingers, not the wrist.
            mount = frame(beam, marks["palm_basis"][arm][:, 2]) @ rx(-pi / 2)
            m = f.opaque.at(anchor, mount, c.height / 1.75)
            m.rod((0, 0, -0.072), (0, 0, 0.105), 0.023, "#474943", "steel")
            m.rod((0, 0, 0.073), (0, 0, 0.149), 0.048, "#717874", "steel")
            m.rod((0, 0, 0.147), (0, 0, 0.161), 0.037, "#fff5cf", "plain", glow=1.19)
            f.light["flash"] = q.get("intensity", 2.4)
            f.light["torch_pos"] = m.point((0, 0, 0.172))
            f.light["torch_dir"] = beam
            f.marks[row["id"] + "-light"] = {
                "grip": anchor,
                "lens": f.light["torch_pos"],
                "beam": beam,
            }
        elif item == "box":
            p0, p1 = marks["hands"]
            size = c.height / 1.75
            centre = p.world(c, v(0, 0.153, 0.279)) if pickup and frac < 0.5 else (p0 + p1) / 2
            width = 0.434 * size if pickup and frac < 0.5 else length(p0 - p1)
            box = f.opaque.at(centre, ry(yaw))
            box.box((0, 0, 0), (width, 0.306 * size, 0.227 * size), "#ad8963", "wood")
            box.box((0, 0, 0), (0.043 * size, 0.308 * size, 0.229 * size), "#dab580", "linen")
            f.marks[row["id"] + "-box"] = {"centre": centre}
        elif item == "phone":
            telephone(m.at((q.get("item_offset", 0.0), -0.028, 0), scale=0.51))
        elif item == "basket":
            m.stamp(basket(), (0, -0.302, 0.184), scale=0.86)
        else:
            raise ValueError("item: flashlight, box, phone or basket")


def monster(f, x, t, duration):
    start = x.get("start", 0.0)
    end = x.get("end", duration)
    if t < start or t > end:
        return
    q = clamp((t - start) / max(0.001, end - start))
    u = s(q) if x.get("ease", False) else q
    a = v(x.get("from", [0, 0, -3]))
    b = v(x.get("to", a))
    pos = mix(a, b, u)
    delta = b - a
    distance = length(delta) * u
    plane = {"floor": I, "wall": rx(pi / 2), "ceiling": rz(pi), "right": rz(-pi / 2)}[
        x.get("surface", "floor")
    ]
    tangent = plane.T @ delta
    yaw = x.get("yaw", atan2(tangent[0], tangent[2]))
    if "pursuit" in x:
        path = [v(j) for j in x["pursuit"]]
        distance = sum(length(y - z) for y, z in zip(path, path[1:])) * u
        pos, yaw = pursue(path, distance, x.get("standoff", 0.7))
        distance = max(0.0, distance - x.get("standoff", 0.7))
        _, direction = route(path, distance)
        tangent = plane.T @ direction
        yaw = x.get("yaw", atan2(tangent[0], tangent[2]))
    species = replace(BESTIARY[x["species"]], name=x.get("id", x["species"]), **x.get("design", {}))
    beginning = len(f.opaque.blocks)
    spawn(
        f,
        species,
        t - start,
        root=pos,
        yaw=yaw,
        distance=distance,
        surface=x.get("surface", "floor"),
        extension=mix(x.get("neck_from", 0.84), x.get("neck_to", 1.0), s(q)),
        scale=x.get("scale", 1.0),
    )
    if x.get("emerge"):
        # Reveal by light, not by scaling a static object.
        strength = 0.027 + 0.973 * ramp(t, start, start + x["emerge"])
        for part in f.opaque.blocks[beginning:]:
            part[:, 9:12] *= strength


class Stage:
    """One bounded scene in memory. Rendering frame N never requires N-1."""

    def __init__(self, data, scene, voices=None, custom=None):
        self.data = data
        self.scene = scene
        self.voices = voices or {}
        self.cast = {key: Cast(name=key, **spec) for key, spec in data.get("cast", {}).items()}
        self.custom = custom
        self.static = (custom[0] if custom else build)(
            scene, scene.get("seed", data.get("seed", 81))
        )

    def frame(self, n):
        scene = self.scene
        t = n / 30.0
        dur = scene["frames"] / 30
        if n < 0 or n >= scene["frames"]:
            raise IndexError(n)
        hz = scene.get("motion_fps", 30)
        actor_t = (n * hz // 30) / hz
        shot, local, d = shot_for(scene, n)
        portrait = self.data["aspect"] == "9:16"
        if self.custom:
            f = self.custom[1](self, n)
        elif scene["set"] == "last-spin":
            from .laundry import compose, JO

            f = compose(
                t,
                camera(shot, local, d, portrait=portrait),
                scene.get("rain", 1.0),
                self.cast.get("Mira", JO),
                actor_t,
            )
        else:
            f = Frame()
            for row in scene.get("actors", []):
                envelope = self.voices.get(row["id"])
                speech = float(envelope[n]) if envelope is not None else None
                avatar(f, scene, self.cast, row, actor_t, dur, speech)
            for x in scene.get("monsters", []):
                monster(f, x, actor_t, dur)
            cam = camera(shot, local, d, f.marks, portrait)
            for k, x in cam.items():
                setattr(f, k, x)
            atmosphere(f, scene, t, dur, actor_t)
        f.shot = shot["id"]
        if shot.get("mode") == "cctv":
            f.light.update(scan=0.57, grain=0.069, static_fx=0.23, grade=(0.76, 1.0, 0.857))
        f.light.update(scene.get("light", {}))
        for key, end in scene.get("light_end", {}).items():
            begin = f.light.get(key, DEFAULT[key])
            f.light[key] = (
                mix(v(begin), v(end), s(t / dur))
                if isinstance(end, list)
                else mix(begin, end, s(t / dur))
            )
        for key, keys in scene.get("effects", {}).items():
            f.light[key] = curve(
                t, [(time, v(a) if isinstance(a, list) else a) for time, a in keys]
            )
        f.light.update(shot.get("light", {}))
        return f
