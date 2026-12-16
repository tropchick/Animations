"""Regression coverage for independent arm channels, anatomical bends and prop mounting."""

from math import acos, degrees
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from haunt import human
from haunt.laundry import JO, actor_pose
from haunt.math3 import I, length, ry, unit, v
from haunt.project import Stage, load


def delta(a, b):
    return degrees(acos(np.clip((np.trace(a.T @ b) - 1) / 2, -1, 1)))


class Arms(unittest.TestCase):
    def test_fk_gait_opposes_the_stride_without_winging(self):
        for model in (human.Cast(), human.Cast(gender="man", build=1.28)):
            for mode in ("walk", "run", "sneak"):
                with self.subTest(model=model.gender, mode=mode):
                    foot = []
                    arm = []
                    last = None
                    gait_span = 1.55 if mode == "run" else 1.06
                    for i, d in enumerate(np.linspace(0, gait_span * 2, 181)):
                        p = human.motion(model, i / 30, mode, distance=d * model.height / 1.75)
                        rig = human.skeleton(model, p)
                        self.assertLess(max(rig["errors"][1::2]), 1e-8)
                        sh, el, palm = rig["arms"][0]
                        self.assertLess(el[1], sh[1] - 0.13)
                        self.assertLess(abs(el[0] - sh[0]), 0.107)
                        foot.append(p.feet[0][2])
                        arm.append((palm - sh)[2])
                        if last is not None:
                            self.assertLess(delta(rig["palms"][0], last), 6.0)
                        last = rig["palms"][0]
                    self.assertLess(np.corrcoef(foot, arm)[0, 1], -0.75)

    def test_wrist_lengths_and_rotation_through_side_reach(self):
        # The old hand frame picked a new roll axis abruptly near +X or -X.
        for side in (-1, 1):
            last = None
            for z in np.linspace(-0.15, 0.24, 181):
                sh = v(0, 0, 0)
                reach = v(side * 0.54, -0.07, z)
                flex = 0.36 * (z + 0.15) / 0.39
                e, w, p, R, seam, err = human.solve_arm(sh, reach, I, side, flex, 0.23)
                self.assertLess(err, 1e-9)
                self.assertAlmostEqual(length(e - sh), human.ARM_UPPER, places=9)
                self.assertAlmostEqual(length(w - e), human.ARM_FORE, places=9)
                self.assertAlmostEqual(length(p - w), human.ARM_PALM, places=9)
                self.assertAlmostEqual(unit(w - e) @ R[:, 1], np.cos(flex), places=9)
                self.assertAlmostEqual(np.linalg.det(R), 1.0, places=9)
                if last is not None:
                    self.assertLess(delta(R, last), 2.0)
                last = R

    def test_laundry_choreography_through_every_frame_and_cut(self):
        # Same continuous body time over all camera cuts. Exposes a snap at
        # release, pivot, the fast back-swing, or changing the running route.
        last = None
        for n in range(1125):
            p = actor_pose(n / 30)
            sk = human.skeleton(JO, p)
            R = ry(p.yaw)
            wrists = [p.world(JO, q) for q in sk["wrists"]]
            elbows = [p.world(JO, q[1]) for q in sk["arms"]]
            bases = [R @ q for q in sk["palms"]]
            self.assertLess(max(sk["errors"][1::2]), 0.002, n)
            if n >= 947:
                for sh, el, _ in sk["arms"]:
                    self.assertLess(el[1], sh[1] - 0.13, n)
            if last:
                self.assertLess(max(delta(a, b) for a, b in zip(bases, last[0])), 17.0, n)
                self.assertLess(max(length(a - b) for a, b in zip(elbows, last[1])), 0.099, n)
                self.assertLess(max(length(a - b) for a, b in zip(wrists, last[2])), 0.125, n)
            last = bases, elbows, wrists

    def test_guard_light_held_with_lens_on_beam_in_all_three_shots(self):
        data = load(ROOT / "examples" / "ward.json")
        st = Stage(data, data["scenes"][0])
        last = None
        for n in range(st.scene["frames"]):
            fr = st.frame(n)
            q, lamp = fr.marks["lead"], fr.marks["lead-light"]
            v_ = lamp["lens"] - lamp["grip"]
            self.assertLess(max(q["errors"][1::2]), 0.002, n)
            self.assertLess(length(lamp["grip"] - q["grips"][1]), 1e-8, n)
            self.assertAlmostEqual(length(v_), 0.172, places=9)
            np.testing.assert_allclose(unit(v_), fr.light["torch_dir"], atol=1e-8)
            self.assertLess(length(q["elbows"][0] - q["shoulders"][0]), 0.308, n)
            if last is not None:
                self.assertLess(max(delta(a, b) for a, b in zip(q["palm_basis"], last)), 3.2, n)
            last = q["palm_basis"]
