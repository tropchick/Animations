import importlib.util
import tempfile
import unittest
from pathlib import Path

from footage import alt_visual, prepare, read_srt, substitute, validate_plan


class PlanTest(unittest.TestCase):
    def test_srt_keeps_spoken_timing_and_contextual_queries(self):
        with tempfile.TemporaryDirectory() as folder:
            srt = Path(folder) / "speech.srt"
            srt.write_text(
                "1\n00:00:00,130 --> 00:00:01,600\nУстройство открылось.\n\n"
                "2\n00:00:01,830 --> 00:00:03,700\nТеперь виден механизм.\n",
                encoding="utf-8",
            )
            cues = read_srt(srt)
        brief = {"context": "A report about a folding phone", "shots": [
            {"cues": [1, 1], "subject": "Galaxy Z Fold", "action": "unfolds", "visual": "A hand unfolds the phone",
             "search_context": "Samsung Galaxy Z Fold demo"},
            {"cues": [2, 2], "subject": "hinge", "visual": "Closeup of the hinge"},
        ]}
        accents = [{"start": .13, "end": .8, "text": "Устройство", "accent": True}]
        plan = prepare(brief, cues, accents, 4)
        validate_plan(plan, 4)
        self.assertEqual([(s["start"], s["end"]) for s in plan["shots"]], [(0, 1.83), (1.83, 4)])
        self.assertIn("Galaxy Z Fold unfolds Samsung Galaxy Z Fold demo", plan["shots"][0]["queries"])
        self.assertEqual(plan["subtitles"], cues)
        self.assertEqual(plan["captions"], accents)

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow required")
    def test_typographic_fallback_is_portrait(self):
        from PIL import Image

        shot = {"id": "test", "fallback": {"title": "Возврат к началу"}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            visual = alt_visual(shot, path, path)
            with Image.open(visual["path"]) as image:
                self.assertEqual(image.size, (1080, 1920))

    def test_missing_cues_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unmapped"):
            prepare({"context": "Test", "shots": [{"cues": [1, 1], "subject": "ball", "visual": "ball"}]},
                    [{"start": 0, "end": 1, "text": "Test"}, {"start": 1, "end": 2, "text": "Test"}], None, 2)

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow required")
    def test_missing_alternative_file_uses_its_title(self):
        shot = {"id": "test", "visual": "A folding phone",
                "fallback": {"path": "missing.png", "title": "Le mécanisme", "origin": "own"}}
        report = {}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            selection = substitute(shot, path, path, report)
            self.assertTrue(Path(selection["path"]).is_file())
            self.assertEqual(selection["source"]["title"], "Le mécanisme")
            self.assertIn("fallback_rejection", report)


if __name__ == "__main__":
    unittest.main()
