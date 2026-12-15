"""Visual regression for the four bundled examples. Python 3, OpenCV, NumPy."""

import argparse
import json
from pathlib import Path

import cv2 as cv
import numpy as np


def require(value, message):
    if not value:
        raise ValueError(message)


def meta(folder, i):
    return json.loads((folder / f"{i:06d}.json").read_text(encoding="utf8"))


def img(folder, i):
    a = cv.imread(str(folder / f"{i:06d}.jpg"))
    require(a is not None, f"Missing frame {i}")
    return a


def vec(coords):
    return np.array(coords[:2])


def crop(a, point, r):
    x, y = np.rint(point[:2]).astype(int)
    r = max(1, int(round(r)))
    require(x >= r and y >= r and x + r < a.shape[1] and y + r < a.shape[0], "Contact left frame")
    return a[y - r : y + r + 1, x - r : x + r + 1]


def err(a, b):
    return float(np.mean(cv.absdiff(a, b)))


def pencil(folder):
    dark = []
    for i in range(60, 108):
        d = meta(folder, i)
        a = img(folder, i)
        size = min(a.shape[:2])
        for mark in ["tip", "hand"]:
            roi = crop(a, d[mark], size * 0.009)
            dark.append(np.min(cv.cvtColor(roi, cv.COLOR_BGR2GRAY)))
            require(dark[-1] < 152, f"No dark {mark} near projected point at {i}")
    d = meta(folder, 69)
    # The upper right point must acquire a line. Test after the hand has moved away.
    spot = d["tip"]
    before = img(folder, 59)
    after = img(folder, 104)
    r = min(after.shape[:2]) * 0.014
    require(err(crop(before, spot, r), crop(after, spot, r)) > 18, "Ink not visible")
    print("Pencil: 48 tip and grip patches, visible ink after stroke")


def vision(folder):
    data = [meta(folder, i) for i in range(168)]
    for i, d in enumerate(data):
        require((folder / f"{i:06d}.jpg").is_file() and d["frame"] == i, f"Frame sequence at {i}")
        if i >= 38:
            require(
                np.linalg.norm(vec(d["fixed"]) - vec(data[38]["fixed"])) < 0.03, f"Wall drift at {i}"
            )
        if i <= 89:
            require(d["pawGap"] >= -1e-6, f"Paw collision at {i}")
        if 121 <= i <= 151:
            require(np.linalg.norm(vec(d["hand"]) - vec(d["ball"])) <= 1, f"Missed ball at {i}")
        for j, foot in enumerate(d["feet"]):
            if foot[3]:
                require(abs(foot[1]) < 1e-6, f"Foot height at {i}")
                if i and data[i - 1]["feet"][j][3]:
                    require(
                        np.linalg.norm(np.array(foot[:3]) - data[i - 1]["feet"][j][:3]) < 1e-5,
                        f"Slide at {i}",
                    )
    hit = data[89]
    require(
        abs(hit["pawGap"]) < 1e-6 and np.linalg.norm(vec(hit["paw"]) - vec(hit["rim"])) < 1,
        "Paw misses ball",
    )
    idle, tap, away = [img(folder, i) for i in (74, 89, 107)]
    width = np.linalg.norm(vec(hit["rim"]) - vec(hit["ball"]))
    # Inspect the paw itself: its world point can move even if the texture never uploads.
    spot = vec(hit["paw"]) - np.array([0.38 * width, 0])
    patch = lambda a: crop(a, spot, 0.23 * width)
    require(
        min(err(patch(idle), patch(tap)), err(patch(away), patch(tap))) > 22,
        "Paw stroke missing in pixels",
    )

    def red(a, point):
        b, g, r = np.mean(crop(a, point, 0.42 * width), axis=(0, 1))
        return r > g + 56 and r > b + 56

    require(red(tap, hit["ball"]) and red(away, data[107]["ball"]), "Red ball lost")
    p = data[70]["wall"]
    check = lambda i: crop(img(folder, i), p, 1.96 * width)
    a, b, c = check(46), check(78), check(154)
    require(err(a, b) > 12 and err(a, c) < 6, "Check reveal and restoration")
    print("Vision: 168 frames, stance, fixed wall, paw, ball, occlusion and pointing OK")


def plaza(folder):
    data = [meta(folder, i) for i in range(198)]
    anchors = [None, None]
    for i, d in enumerate(data):
        require((folder / f"{i:06d}.jpg").is_file() and d["frame"] == i, f"Frame sequence at {i}")
        w, h = d["width"], d["height"]
        for j, foot in enumerate(d["feet"]):
            if foot[3]:
                if anchors[j] is None:
                    anchors[j] = foot[:3]
                require(
                    abs(foot[1]) < 1e-6 and np.linalg.norm(np.array(foot[:3]) - anchors[j]) < 1e-5,
                    f"Bird foot drift at {i}",
                )
            else:
                anchors[j] = None
        if i <= 56:
            require(np.linalg.norm(vec(d["grip"]) - vec(d["crumb"])) < 0.5, f"Early release {i}")
        if 75 <= i <= 114:
            require(np.linalg.norm(vec(d["target"]) - vec(d["crumb"])) < 0.5, f"Crumb sliding {i}")
        if 114 <= i < 127:
            require(np.linalg.norm(vec(d["beak"]) - vec(d["crumb"])) < 0.5, f"Pickup error {i}")
        if i == 114:
            require(d["gap"] < 1e-5, "No 3D beak contact")
        if 86 <= i <= 114:
            x, y = vec(d["target"])
            require(0.07 * w < x < 0.93 * w and 0.05 * h < y < 0.85 * h, f"Crumb leaves insert {i}")
        if i >= 148:
            (x, y, _), (x1, _, _) = d["corners"]
            require(0.035 * w < x < x1 < w * 0.96 and 0.1 * h < y < h * 0.8, f"Clipped label at {i}")
    hit = data[114]
    before = img(folder, 100)
    pick = img(folder, 114)
    after = img(folder, 133)
    r = min(pick.shape[:2]) * 0.021
    pos = hit["target"]
    require(err(crop(after, pos, r), crop(pick, pos, r)) > 10, "No visible pickup")
    require(
        err(crop(before, hit["beak"], r * 2), crop(pick, hit["beak"], r * 2)) > 7,
        "No visible movement at the contact",
    )
    label = img(folder, 160)
    d = data[160]
    cell = crop(label, d["badge"], (d["corners"][1][0] - d["corners"][0][0]) * 0.118)
    require(np.std(cv.cvtColor(cell, cv.COLOR_BGR2GRAY)) > 26, "Missing number or unreadable contrast")
    print("Plaza: 198 frames, feet, release, crumb, beak, label and pixels OK")


def lamp(folder):
    data = [meta(folder, i) for i in range(99)]
    for i, d in enumerate(data):
        require((folder / f"{i:06d}.jpg").is_file() and d["frame"] == i, f"Frame sequence at {i}")
        if i >= 46:
            for tag in ["lamp", "tower", "feet"]:
                require(
                    np.max(np.abs(np.array(d[tag]) - np.array(data[46][tag]))) < 1e-5,
                    f"Drift of {tag} at {i}",
                )
        if 59 <= i <= 79:
            require(
                abs(d["grab"]) < 1e-5 and np.linalg.norm(vec(d["pad"]) - vec(d["button"])) < 1,
                f"Missed slider at {i}",
            )
            require(all(foot[0] for foot in d["feet"]), f"Unstable pose at {i}")
    r = np.linalg.norm(vec(data[59]["button"]) - vec(data[59]["buttonCenter"]))

    def edge(i):
        d = data[i]
        p = d["buttonCenter"]
        a = img(folder, i)
        x, y = np.rint(p[:2]).astype(int)
        delta = max(1, int(round(r * 0.09)))
        b, g, red = np.moveaxis(
            a[y - delta : y + delta + 1, x : x + round(r * 1.35)].astype(float), -1, 0
        )
        hits = np.where((red > g * 1.7) & (red > 105) & (red > b * 1.4))[1]
        require(hits.size > 0, f"Red slider missing at {i}")
        return float(x + hits.max())

    shift = edge(59) - edge(65)
    advance = data[59]["button"][0] - data[65]["button"][0]
    require(
        advance > r * 0.3 and abs(shift - advance) < max(1.7, r * 0.1), "Wrong slider travel in pixels"
    )
    light = np.array([np.mean(crop(img(folder, i), data[i]["lamp"], r * 1.4)) for i in range(64, 75)])
    require(
        abs(light[0] - light[1]) < 2 and np.min(np.diff(light)) > -1.2 and light[-1] - light[0] > 69,
        "Light timing or brightness",
    )
    print(
        f"Lamp: 99 frames, 21 contact frames, visible slider travel {shift:.1f} px and lamp response OK"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pencil", type=Path)
    p.add_argument("--vision", type=Path)
    p.add_argument("--plaza", type=Path)
    p.add_argument("--lamp", type=Path)
    opts = p.parse_args()
    if not (opts.pencil or opts.vision or opts.plaza or opts.lamp):
        p.error("Choose an example")
    if opts.pencil:
        pencil(opts.pencil)
    if opts.vision:
        vision(opts.vision)
    if opts.plaza:
        plaza(opts.plaza)
    if opts.lamp:
        lamp(opts.lamp)
