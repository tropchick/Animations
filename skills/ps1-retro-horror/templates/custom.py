"""Example: a swinging practical fixture, animated from world time, not the previous frame.
Run: python templates/custom.py --out ../film/light-test.mp4 --draft
"""

from pathlib import Path
import math, sys, argparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from haunt.gl import Frame
from haunt.math3 import v
from haunt.mesh import Mesh
from haunt.places import build
from haunt.project import Stage, load
from haunt.release import deliver
from haunt.render import checksum


def shell(scene, seed):
    stage = Mesh()
    stage.blocks.append(build(scene, seed))
    stage.box((-0.78, 3.027, 0.0), (0.185, 0.21, 0.185), "#514337", "rust")
    return stage.data()


def swinging_light(stage, n):
    # Reuse the ordinary actor, atmosphere and camera, but add an animated light.
    # Do not call stage.frame(n) here: that would call this function recursively.
    if not hasattr(stage, "standard"):
        stage.standard = Stage(stage.data, stage.scene, stage.voices)
    f = stage.standard.frame(n)
    t = n / 30.0
    fixed = v(-0.78, 2.978, 0.0)
    angle = 0.92 * math.cos(3.21 * t) * math.exp(-t * 0.19)
    tip = fixed + v(1.084 * math.sin(angle), -1.084 * math.cos(angle), 0.0)
    f.opaque.rod(fixed, tip, 0.008, "#392c2b", "rubber")
    f.opaque.ball(tip, (0.071, 0.103, 0.071), "#ffe3bd", "plain", glow=1.48)
    f.alpha.quad(tip, (0.565, 0.565), "#ffb661", "plain", glow=-1, alpha=0.61)
    f.light.update(
        key_pos=tip + v(0, -0.139, 0),
        key=(1.61, 0.91, 0.36),
        key_aim=(0, 0.37, -1.03),
        ambient=(0.157, 0.19, 0.202),
    )
    f.marks["pendulum"] = {"centre": tip}
    return f


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args()
    base = Path(__file__).parent
    data = load(base / "empty.json")
    data["title"] = "Swing"
    sc = data["scenes"][0]
    sc["actors"][0].update({"from": [0.39, 0, -2.62], "to": [0.39, 0, 0.73]})
    sc["flicker"] = 0.0
    info = deliver(
        data,
        base,
        args.out,
        args.out.parent / ".cache",
        draft=args.draft,
        custom=(shell, swinging_light),
        signature=checksum(Path(__file__)),
    )
    print(info["decoded"])
