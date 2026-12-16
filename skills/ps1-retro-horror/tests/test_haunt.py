"""Run with python -m unittest discover -s tests -v. Never contacts a server."""

from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch
import tempfile, sys, os, json, subprocess, copy, importlib.util
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from haunt.gl import Frame, Painter
from haunt.camera import camera, MODES
from haunt.materials import plate, NAMES
from haunt.human import Cast, Pose, draw, motion, skeleton, ACTIONS, route_feet
from haunt.creature import BESTIARY, spawn, pursue
from haunt.places import SETS, build
from haunt.project import validate, load, Stage, avatar, monster
from haunt.props import prop, OBJECTS
from haunt.math3 import v, Z, Y, go_around, length, hitbox, route, ry
from haunt.render import regions, sizes, checksum, video, inspect_frame
from haunt.release import deliver
from haunt.text import from_prompt
from haunt.weather import scatter, sky
from haunt.voice import prepare, validate_line, edges, resolve, subtitle
from haunt.sound import score, RATE, write_wav
from haunt import lumean


def sample():
    return load(ROOT / "templates" / "empty.json")


class Planning(TestCase):
    def test_examples(self):
        for folder in ("templates", "examples"):
            for entry in (ROOT / folder).glob("*.json"):
                d = load(entry)
                for sc in d["scenes"]:
                    self.assertEqual(sum(b - a for a, b in regions(sc)), sc["frames"])
                    frames = {n for a, b in regions(sc) for n in range(a, b)}
                    self.assertEqual(frames, set(range(sc["frames"])))
        self.assertEqual(sizes(sample()), ((640, 360), (1920, 1080)))

    def test_plan_40_minutes(self):
        # Planning/scaling test, not a claim that the full 72,000 frames were rendered.
        d = sample()
        s = d["scenes"][0]
        d["scenes"] = [{**s, "id": f"s{i:03}", "frames": 600} for i in range(120)]
        validate(d)
        self.assertEqual(sum(sum(b - a for a, b in regions(sc)) for sc in d["scenes"]), 72000)
        for i in (0, 59, 119):
            st = Stage(d, d["scenes"][i])
            self.assertTrue(np.isfinite(st.frame(599).opaque.data()).all())

    def test_reject_bad_scene_paths_cameras_and_duration(self):
        for change in (
            {"id": "../a"},
            {"frames": 5401},
            {"shots": []},
            {"set": "not-implemented"},
            {"weather": {"kind": "flood"}},
            {"actors": [{"id": "ghost"}]},
            {"shots": [{"id": "x", "at": 0, "mode": "unknown"}]},
        ):
            d = sample()
            d["scenes"][0].update(change)
            with self.assertRaises(ValueError):
                validate(d)
        with self.assertRaises(ValueError):
            resolve(ROOT, "../voice.wav")

    def test_brief(self):
        q = "В тёмной больнице охранник в синей куртке с фонариком крадётся по коридору. По потолку за ним ползёт многоногое существо."
        d = from_prompt(q, 6, True)
        sc = d["scenes"][0]
        self.assertEqual(sc["set"], "hospital")
        self.assertEqual(sc["monsters"][0]["surface"], "ceiling")
        self.assertEqual(sc["actors"][0]["item"], "flashlight")
        self.assertEqual(d, from_prompt(q, 6, True))
        self.assertEqual(sizes(d), ((360, 640), (1080, 1920)))
        self.assertEqual(
            from_prompt("A foggy forest with abandoned buildings")["scenes"][0]["set"], "crossroads"
        )
        self.assertTrue("No supported" in from_prompt("on a ferry")["review"][0])

    def test_camera_presets(self):
        marks = {"hero": dict(head=v(0, 1.66, 0), forward=Z)}
        for mode in MODES:
            for portrait in (False, True):
                c = camera({"mode": mode, "target": "hero"}, 0.73, 2.0, marks, portrait)
                self.assertGreater(length(c["eye"] - c["aim"]), 0.01)
                self.assertTrue(np.isfinite(c["roll"]))


class Acting(TestCase):
    def test_all_actions(self):
        a = Cast()
        self.assertEqual(len(ACTIONS), 20)
        for kind in ACTIONS:
            for u in np.linspace(0.0, 1.0, 15):
                p = motion(a, 2 * u, kind, distance=u * 2, phase=u)
                b = skeleton(a, p)
                self.assertLess(max(b["errors"]), 0.004, kind)
        for age, gender, style, hair, face in [
            (12, "woman", "coat", "long", "round"),
            (71, "man", "work", "bald", "square"),
            (28, "woman", "shirt", "ponytail", "heart"),
        ]:
            c = Cast(
                age=age,
                gender=gender,
                outfit=style,
                hair=hair,
                face=face,
                backpack=True,
                accessory="glasses",
            )
            f = Frame()
            draw(f, c, Pose())
            self.assertTrue(np.isfinite(f.opaque.data()).all())

    def test_stance_lock_and_reach(self):
        c = Cast(name="actor")
        old = None

        def arc(d):
            return v(2 * (1 - np.cos(d / 2)), 0, 2 * np.sin(d / 2)), d / 2

        for distance in np.linspace(0, 3.8, 130):
            p = motion(c, distance, "run", *arc(distance), distance)
            route_feet(p, c, distance, arc)
            sk = skeleton(c, p)
            self.assertLess(max(sk["errors"]), 0.006)
            feet = [p.world(c, q) for q in p.feet]
            if old:
                for j in (0, 1):
                    if old[0][j] and p.planted[j]:
                        self.assertLess(length(feet[j] - old[1][j]), 1e-6)
            old = (p.planted, feet)

    def test_real_door_and_transfer(self):
        d = load(ROOT / "templates" / "interactions.json")
        st = Stage(d, d["scenes"][0])
        for n in range(0, 105, 4):
            q = st.frame(n).marks
            self.assertLess(length(q["Jo"]["grips"][1] - q["door"]["handle"]), 0.001)
        st = Stage(d, d["scenes"][1])
        for n in (0, 12, 39, 40, 58, 79, 80, 113, 153):
            q = st.frame(n).marks
            self.assertLess(max(q["Jo"]["errors"]), 0.001)
            centre = q["Jo-box"]["centre"]
            if n < 39:
                self.assertAlmostEqual(centre[1], 0.153)
            else:
                self.assertLess(length(centre - np.mean(q["Jo"]["hands"], axis=0)), 0.001)
        st = Stage(d, d["scenes"][2])
        for n in (44, 45):
            q = st.frame(n).marks
            self.assertAlmostEqual(
                length(q["Jo"]["hands"][1] - q["Sam"]["hands"][0]), 0.094, places=4
            )

    def test_laundry_interactions(self):
        from haunt.laundry import actor, laundry_props, RELEASE

        for t in (2.38, 4.0, 9.0, 24.0, RELEASE - 0.0001):
            f = Frame()
            hero = actor(f, t)
            laundry_props(f, t, hero)
            self.assertLess(length(hero["pinches"][0] - f.marks["sock"]["grip"]), 0.001)
        for t in (2.38, RELEASE):
            marks = []
            for moment in (t - 0.0001, t):
                f = Frame()
                hero = actor(f, moment)
                laundry_props(f, moment, hero)
                marks.append(f.marks["sock"])
            for k in ("grip", "toe"):
                self.assertLess(length(marks[0][k] - marks[1][k]), 0.002)

    def test_obstacle_avoidance_and_contact_flags(self):
        box = [[-0.62, 0, -0.7], [0.55, 1.7, 0.73]]
        path = go_around(v(-2, 0, 0), v(2, 0, 0), [box], 0.245)
        self.assertGreater(len(path), 2)
        for a, b in zip(path, path[1:]):
            for x in np.linspace(a, b, 24):
                self.assertFalse(hitbox(x, 0.24, *box))
        f = Frame()
        for who in ("a", "b"):
            avatar(f, {}, {who: Cast(name=who)}, {"id": who}, 0, 3)
        row, _ = inspect_frame({"colliders": [box]}, 0, f, np.zeros((8, 8, 3)), None)
        self.assertEqual(len(row["warnings"]), 3)

    def test_creature_surfaces(self):
        for key, c in BESTIARY.items():
            for surface in ("floor", "wall", "right", "ceiling"):
                f = Frame()
                spawn(f, c, 0.61, distance=1.36, surface=surface)
                self.assertTrue(np.isfinite(f.opaque.data()).all())
                self.assertIn(c.name, f.marks)
        p, y = pursue([v(0, 0, 0), v(0, 0, 5)], 3.75, 0.75)
        self.assertTrue(np.allclose(p, v(0, 0, 3)))

    def test_props_and_weather(self):
        f = Frame()
        for key in (*OBJECTS, "crate", "basket"):
            prop(f.opaque, key, (0, 0, 0))
        self.assertTrue(np.isfinite(f.opaque.data()).all())
        for weather in ("dust", "rain", "ash", "snow"):
            f = Frame()
            scatter(f, 1.61, weather, 0.66, [0, 1, 1], [9, 9, 9])
            self.assertGreater(len(f.alpha.data()), 60)
        self.assertFalse(np.allclose(sky(12.0)["ambient"], sky(0.0)["ambient"]))


class Audio(TestCase):
    def test_stress_check(self):
        c = {"id": "line", "actor": "hero", "text": "Машина работает?", "lang": "ru"}
        for invalid in (
            "Машина работает?",
            "Маши́на рабо́тае́т?",
            "Маши́на ра́ботает?",
            "Маши́на е́дет?",
        ):
            with self.assertRaises(ValueError):
                validate_line({**c, "stress": invalid})
        self.assertEqual(validate_line({**c, "stress": "Маши́на рабо́тает?"}), "Маши́на рабо́тает?")
        with self.assertRaises(ValueError):
            validate_line({**c, "text": "Идет", "stress": "Идёт"})

    def test_sound_clocks_and_edges(self):
        sc = {"frames": 45, "sound": "silent", "events": [dict(kind="knock", at=0.33, pan=-0.88)]}
        a, _ = score(sc, 54)
        b, _ = score(sc, 54)
        self.assertEqual(a.shape, (RATE * 3 // 2, 2))
        self.assertTrue(np.array_equal(a, b))
        self.assertGreater(np.std(a[:, 0]), np.std(a[:, 1]))
        x = 0.56 * np.sin(np.arange(RATE // 2) * 2 * np.pi * 440 / RATE)
        for truncated in (x, np.pad(x, (5000, 0)), np.pad(x, (0, 5000)), np.zeros_like(x)):
            with self.assertRaises(ValueError):
                edges(truncated)
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            write_wav(root / "voice.wav", np.pad(x, 5000))
            line = dict(id="cue", actor="speaker", file="voice.wav", text="Come here.", at=0.2)
            scene = dict(frames=45, voice=[line])
            clips, _, env, notes = prepare(scene, root, root)
            self.assertEqual(len(clips[0][1]), len(x) + 10000)
            self.assertGreater(env["speaker"].max(), 0.8)
            self.assertEqual(env["speaker"][0], 0.0)
            self.assertIn("Come here.", subtitle(notes))
            line["end"] = 0.56
            with self.assertRaises(ValueError):
                prepare(scene, root, root)

    @skipUnless(importlib.util.find_spec("espeakng_loader"), "optional offline voice package")
    def test_two_russian_local_voices(self):
        d = load(ROOT / "templates" / "radio.json")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            clips, _, env, notes = prepare(d["scenes"][0], root, root)
            self.assertEqual(set(env), {"Nina", "Petrov"})
            self.assertNotEqual(notes[0]["source_sha256"], notes[1]["source_sha256"])
            self.assertNotIn("\u0301", subtitle(notes))
            self.assertFalse(any((env["Nina"] > 0) & (env["Petrov"] > 0)))
            self.assertTrue(all(x["raw_start_ms"] >= 20 and x["raw_end_ms"] >= 20 for x in notes))

    def test_lumean_offline_no_spend_or_duplicate(self):
        from uuid import uuid4

        mockenv = {"LUMEAN_TEMPLATE_JO": str(uuid4()), "LUMEAN_VOICE_JO": "fixture-voice"}
        q = dict(id="e1", actor="Jo", text="Hold on.")
        settings = dict(model_id="eleven_v4", voice_id="fixture-voice", language_code="en")
        template = dict(service_key="elevenlabs", config=dict(tts_settings=settings))
        quote = dict(total_price_units=70, chunks_count=1, paragraphs=None)
        with tempfile.TemporaryDirectory() as temp, patch.dict(
            os.environ, mockenv, clear=True
        ), patch.object(lumean, "api") as request:
            root = Path(temp)
            self.assertFalse(lumean.run(q, root)["network"])
            with self.assertRaises(ValueError):
                lumean.run(q, root, "submit")
            request.assert_not_called()
            request.side_effect = [template, quote]
            with self.assertRaises(ValueError):
                lumean.run(q, root, "submit", True, 21)
            request.side_effect = [template, {**quote, "paragraphs": [{}]}]
            with self.assertRaises(ValueError):
                lumean.run(q, root, "quote")
            request.side_effect = [template, quote, {"id": str(uuid4()), "price_units": 70}]
            self.assertTrue(lumean.run(q, root, "submit", True, 70)["created"])
            self.assertEqual(
                request.call_args.args[1]["config_override"]["generation_mode"], "default"
            )
            with self.assertRaises(ValueError):
                lumean.run(q, root, "submit", True, 70)
            self.assertEqual(sum(c.args[0] == "/orders" for c in request.call_args_list), 1)
            request.side_effect = [
                {"status": "completed", "template": template, "result": {"files": ["voice.wav"]}},
                {"url": "https://s3.lumean.app/fixture"},
            ]
            take = root / "test.wav"
            write_wav(take, np.pad(np.sin(np.arange(29000) * 0.17).astype("f4") * 0.35, 4000))
            with patch.object(lumean, "signed_audio", return_value=take.read_bytes()):
                result = lumean.run(q, root, "fetch")
                self.assertEqual(take.read_bytes(), (root / result["file"]).read_bytes())
            with self.assertRaises(ValueError):
                lumean.signed_audio("https://invalid.example/file")

    def test_lumean_timeout_retains_receipt(self):
        from uuid import uuid4

        q = dict(id="l", actor="Anon", text="Is it still here?")
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ,
            {"LUMEAN_TEMPLATE_ANON": str(uuid4()), "LUMEAN_VOICE_ANON": "fixture"},
            clear=True,
        ), patch.object(lumean, "api") as api:
            api.side_effect = [
                {
                    "service_key": "elevenlabs",
                    "config": {"tts_settings": {"model_id": "eleven_v4"}},
                },
                {"total_price_units": 30, "paragraphs": None, "chunks_count": 1},
                RuntimeError("timeout"),
            ]
            with self.assertRaises(RuntimeError):
                lumean.run(q, Path(tmp), "submit", True, 50)
            with self.assertRaises(ValueError):
                lumean.run(q, Path(tmp), "submit", True, 50)
            self.assertEqual(api.call_count, 3)


class Render(TestCase):
    def test_sets_and_deterministic_frames(self):
        self.assertEqual({plate(k).size[0] for k in NAMES}, {64, 128, 256})
        painter = Painter((320, 180), 256)
        try:
            for place in SETS:
                d = load(ROOT / "examples" / "last-spin.json") if place == "last-spin" else sample()
                sc = d["scenes"][0]
                sc["set"] = place
                st = Stage(d, sc)
                self.assertTrue(np.isfinite(st.static).all(), place)
                shot = st.frame(56)
                img = painter.render(st.static, shot, 56 / 30)
                self.assertGreater(float(img.std()), 4.0, place)
                if place == "last-spin":
                    painter.render(st.static, st.frame(701), 701 / 30)
                    self.assertTrue(
                        np.array_equal(img, painter.render(st.static, st.frame(56), 56 / 30))
                    )
                    clean = painter.render(
                        st.static,
                        st.frame(56),
                        56 / 30,
                        {"snap": 0.0, "warp": 0.0, "dither": 0.0, "levels": 0.0, "wetness": 0.0},
                    )
                    self.assertFalse(np.array_equal(img, clean))
                if place == "school":
                    altered = painter.render(
                        st.static,
                        st.frame(56),
                        56 / 30,
                        {"static_fx": 0.2, "ghost": 0.2, "alarm": 0.3},
                    )
                    self.assertFalse(np.array_equal(img, altered))
        finally:
            painter.close()

    def test_chunk_resume_and_assembly(self):
        d = sample()
        sc = d["scenes"][0]
        sc["frames"] = 15
        sc["events"] = []
        sc["actors"][0]["to"] = [-0.28, 0, -2.36]
        sc["shots"][0].pop("vertical")
        d["aspect"] = "9:16"
        d["scenes"].append({**copy.deepcopy(sc), "id": "other", "frames": 14})
        with tempfile.TemporaryDirectory() as text:
            root = Path(text)
            cache = root / "cache"
            out = root / "new.mp4"

            def call():
                return deliver(
                    d,
                    root,
                    out,
                    cache,
                    draft=True,
                    chunk_seconds=0.3,
                    replace=True,
                    logger=lambda _: None,
                )

            a = call()
            self.assertEqual(a["decoded"]["frames"], 29)
            self.assertEqual(a["render"]["output"], (360, 640))
            self.assertEqual(a["segments"], 4)
            self.assertEqual(sum(x["reused"] for x in call()["render"]["scenes"]), 29)
            bad = next((cache / "other").glob("*/*0000000-*.mp4"))
            bad.write_bytes(b"broken")
            c = call()
            self.assertEqual(sum(x["reused"] for x in c["render"]["scenes"]), 20)
            self.assertEqual(c["sha256"], a["sha256"])
            single = deliver(
                d, root, root / "cut.mp4", cache, clips=["other"], draft=True, logger=lambda _: None
            )
            self.assertEqual(single["decoded"]["frames"], 14)
            with self.assertRaises(FileExistsError):
                deliver(d, root, out, cache, draft=True)
