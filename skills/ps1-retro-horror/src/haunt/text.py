"""Deterministic RU/EN blocking assistant. The directing agent still interprets the full story."""

import hashlib, re
from .project import validate
from .places import EXTERIORS

LOCATIONS = [
    ("laundromat", "laundr|прачеч"),
    ("hospital", "hospital|ward|больниц|палат[аеуы]"),
    ("school", "school|школ"),
    ("lab", "laborator|laboratory|лаборатор"),
    ("underground", "subway|подзем|метро"),
    ("tunnel", "tunnel|тоннел|туннел"),
    ("station", "gas station|service station|заправк"),
    ("shop", "shop|store|магазин"),
    ("industrial", "industrial|промзон"),
    ("factory", "factory|завод"),
    ("stairwell", "stair|подъезд|лестниц"),
    ("apartment", "flat|apartment room|квартир"),
    ("basement", "basement|cellar|подвал"),
    ("apartments", "tenement|многоэтаж|высотк"),
    ("hall", "corridor|hall|коридор"),
    ("street", "street|улиц"),
    ("forest", "forest|woods|лес[а-я]*\\b"),
    ("road", "road|дорог"),
    ("town", "town|city|город"),
    ("crossroads", "crossroad|перекр[её]ст"),
]


def from_prompt(brief, seconds=8, portrait=False, seed=None):
    if not brief.strip() or not 3 <= seconds <= 60:
        raise ValueError("Describe one moment lasting 3..60 s")
    t = brief.casefold()

    def has(pattern):
        return bool(re.search(pattern, t))

    matches = [name for name, pattern in LOCATIONS if has(pattern)]
    notes = []
    if not matches:
        notes.append("No supported location; blocked in hall. Replace the set before delivery.")
    setting = next(iter(matches), "hall")
    if "forest" in matches and any(
        has(x) for x in ("здан", "дом", "деревн", "building", "abandoned town")
    ):
        setting = "crossroads"
    outer = setting in EXTERIORS
    mood = (
        "rain"
        if has("дожд|ливен|rain")
        else "snow" if has("сне[гж]|snow") else "ash" if has("пепел|пепл|ash") else "dust"
    )
    if not outer and mood in ("rain", "snow"):
        notes.append(
            "Indoor weather needs a window or an exterior insert. Keeping precipitation outside the room."
        )
        mood = "dust"
    gender = (
        "man" if has("мужчин|охранник|юнош|парень|мужик|сторож|\\bman\\b|\\bguard\\b") else "woman"
    )
    tone = next(
        (
            color
            for pat, color in [
                ("син[еияю]|blue", "#5292ae"),
                ("красн|red\\b", "#ce453c"),
                ("зел[её]н|green", "#62956a"),
                ("ж[ёе]лт|yellow", "#efb621"),
                ("бел[аыоуе]|white", "#e2dfd0"),
                ("оранжев|orange", "#df6c26"),
            ]
            if has(pat)
        ),
        "#db9437",
    )
    threat = has(
        "монстр|существ|твар|чудовищ|гигант|многоног|преслед|призрак|силуэт|monster|spider|creature|giant|pursu|figure"
    )
    if has("без (?:монстр|существ|чудовищ)|no (?:monster|creature)"):
        threat = False
    surface = "ceiling" if has("потол|ceiling") and not outer else "floor"
    kind = (
        "spire"
        if outer and has("гигант|огромн|giant")
        else (
            "molt"
            if (surface == "ceiling" or has("паук|spider|многоно"))
            else "watcher" if has("силуэт|figure|гуманоид|humanoid") else "fold"
        )
    )
    action = (
        "run"
        if has("бежит|бег|гонит|run|chase|убег")
        else "sneak" if has("крад|осторож|sneak") else "walk"
    )
    n = round(seconds * 30)
    d = n / 30
    light = {
        "fog": 0.103 if has("туман|fog|mist") else 0.047,
        "wetness": 0.77 if mood == "rain" else 0.39,
        "exposure": 1.08,
        "vignette": 0.46,
        "shadow_fov": 106,
    }
    if not outer:
        light.update(key_pos=[-0.42, 2.77, 1.53], key_aim=[0.02, 0.52, -1.7])
    c = {
        "gender": gender,
        "jacket": tone,
        "outfit": (
            "raincoat" if has("дождевик|плащ|raincoat") else "work" if gender == "man" else "jacket"
        ),
        "hair": "short" if gender == "man" else "bob",
        "face": "square" if gender == "man" else "round",
        "accessory": "cap" if has("кепк|фураж|guard|охранник") else "none",
        "backpack": has("рюкзак|backpack"),
    }
    hero = {"id": "lead", "from": [-0.34, 0, -2.36], "to": [-0.34, 0, 1.59], "action": action}
    if has("фонар|torch|flashlight"):
        hero.update(item="flashlight", look=[0.45, 0.47, 3.8], intensity=2.93)
    if threat:
        hero.update(mood="alert")
    n0, n1 = round(n * 0.37), round(n * 0.67)
    shots = [
        {
            "id": "aisle",
            "at": 0,
            "mode": "push",
            "push": 0.185,
            "keys": [[0, [1.22, 1.97, 3.3], [-0.17, 1.07, -1.55], 43, -2.4]],
            "vertical": [[0, [0.61, 1.84, 3.6], [-0.19, 1.21, -1.49], 44, -2.2]],
        },
        {
            "id": "listen",
            "at": n0,
            "mode": "keys",
            "keys": [
                [0, [-1.28, 1.55, 0.65], [-0.34, 1.39, -0.88], 36],
                [(n1 - n0) / 30, [-1.18, 1.48, 1.83], [-0.34, 1.49, 0.29], 32],
            ],
            "vertical": [
                [0, [-1.23, 1.47, 0.85], [-0.34, 1.33, -0.88], 47],
                [(n1 - n0) / 30, [-1.16, 1.41, 2.03], [-0.34, 1.36, 0.29], 46],
            ],
        },
        {
            "id": "negative-space",
            "at": n1,
            "mode": "chase" if action == "run" else "keys",
            "keys": [
                [0, [-0.34, 0.83, 3.4], [0.14, 1.26, -0.59], 47, 0.4],
                [(n - n1) / 30, [0.16, 1.28, 4.41], [0.19, 1.34, 0.19], 45, -1.8],
            ],
            "vertical": [
                [0, [-0.34, 0.98, 3.68], [0.14, 1.24, -0.59], 59, 0.4],
                [(n - n1) / 30, [0.08, 1.14, 4.46], [0.18, 1.32, 0.19], 57, -1.4],
            ],
        },
    ]
    if has("видеонаблюд|cctv"):
        shots[0] = {
            "id": "camera-1",
            "at": 0,
            "mode": "cctv",
            "eye": [2.78, 2.84, 3.38],
            "aim": [0, 1.0, -1.6],
            "fov": 43,
            "pan": 0.32,
        }
    hide = has("без людей|пустая улица|без персонаж|no people|empty street")
    if hide:
        shots = [
            dict(
                id="absence",
                at=0,
                mode="push",
                eye=[0.81, 1.41, 3.17],
                aim=[0.09, 1.1, -3.22],
                fov=56,
                push=0.476,
            )
        ]
    scene = {
        "id": "approach",
        "set": setting,
        "frames": n,
        "shots": shots,
        "motion_fps": 30,
        "actors": [] if hide else [hero],
        "light": light,
        "hour": 1.9 if has("ноч|night") else 5.62,
        "weather": {
            "kind": mood,
            "amount": 0.78 if outer else 0.26,
            "center": [0, 2.2, 0],
            "size": [9, 5.6, 11],
        },
        "sound": "ambient",
        "portal": [d + 1, d + 2],
        "events": [],
    }
    if threat:
        y = 3.12 if surface == "ceiling" else 0
        monster = {
            "id": "other",
            "species": kind,
            "start": round(d * 0.47, 3),
            "surface": surface,
            "emerge": round(d * 0.273, 3),
            "from": [0.69, y, -3.83],
            "to": [0.68, y, -0.63],
            "scale": 0.69 if kind == "molt" else 0.86,
            "neck_from": 0.35,
            "neck_to": 1,
        }
        if kind == "spire":
            monster.update({"from": [2.9, 0, -28], "to": [1.8, 0, -21], "scale": 0.374})
            shots[-1].update(aim=[0.48, 3.8, -8.7], eye=[-0.5, 0.49, 4.1], fov=68)
            shots[-1].pop("keys", None)
            shots[-1].pop("vertical", None)
        scene["monsters"] = [monster]
        scene["events"] += [
            dict(kind="knock", at=round(d * 0.35, 3), pan=0.53, gain=0.36),
            dict(kind="monster", at=round(d * 0.689, 3), duration=d * 0.291, gain=0.17, pan=0.31),
        ]
    if not hide:
        # Match the stride distance used by the rig rather than the length of the scene.
        half = (1.55 if action == "run" else 1.06) / 2
        for i in range(1, int(3.95 / half) + 1):
            scene["events"].append(
                dict(
                    kind="step",
                    at=round(d * i * half / 3.95, 4),
                    duration=0.28,
                    pan=-0.16,
                    gain=0.134,
                )
            )
    seed = (
        seed
        if seed is not None
        else int.from_bytes(hashlib.sha256(brief.encode()).digest()[:4], "big")
    )
    notes.append(
        "Keyword blocking only: check identities, path, screen direction and the actual reveal against the brief."
    )
    return validate(
        {
            "title": brief,
            "fps": 30,
            "aspect": "9:16" if portrait else "16:9",
            "seed": seed,
            "cast": {} if hide else {"lead": c},
            "scenes": [scene],
            "review": notes,
        }
    )
