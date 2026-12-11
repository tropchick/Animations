import importlib.util
import unittest
from time import monotonic
from unittest.mock import patch

from moments import Analyzer, Frame


@unittest.skipUnless(importlib.util.find_spec("numpy"), "NumPy required")
class MomentTest(unittest.TestCase):
    def setUp(self):
        import numpy as np

        self.analyzer = Analyzer.__new__(Analyzer)
        self.analyzer.np = np
        self.frames = [Frame(11 + i / 2, None, 100, 1, None, None) for i in range(5)]
        # visual, subject, action, before, after, strongest negative
        self.scores = np.array([
            [.29, .26, .21, .32, .25, .16],
            [.28, .26, .21, .31, .25, .16],
            [.32, .29, .32, .28, .28, .16],
            [.28, .26, .21, .24, .31, .16],
            [.28, .26, .21, .24, .32, .16],
        ])
        self.scenes = np.zeros(5, dtype=int)

    def test_orders_stable_states_and_requires_subject_and_action(self):
        detect = self.analyzer._temporal
        verified = detect(self.frames, self.scores, self.scenes, 4)
        self.assertEqual(verified[0][2:], (1, 3, 2))
        self.assertFalse(detect(self.frames, self.scores[::-1], self.scenes, 4))

        without_subject = self.scores.copy()
        without_subject[[0, 1, 3, 4], 1] = .12
        self.assertFalse(detect(self.frames, without_subject, self.scenes, 4))

        unrelated_action = self.scores.copy()
        unrelated_action[:, 2] = .12
        unrelated_action[2, 2] = .35
        unrelated_action[2, 1] = .12
        self.assertFalse(detect(self.frames, unrelated_action, self.scenes, 4))

        self.scenes[2:] = 1
        self.assertFalse(detect(self.frames, self.scores, self.scenes, 4))

    def test_relative_change_requires_evidence_for_both_states(self):
        self.scores[:, 3:5] = [(.32, .29), (.32, .29), (.31, .295), (.30, .30), (.30, .30)]
        verified = self.analyzer._temporal(self.frames, self.scores, self.scenes, 4)
        self.assertFalse(verified[0][0])
        self.assertEqual(verified[0][2:], (1, 3, 2))

        self.scores[:, 4] = .29
        self.assertFalse(self.analyzer._temporal(self.frames, self.scores, self.scenes, 4))

    def test_scan_refines_dense_timestamps_and_places_action_at_narration_cue(self):
        analyzer = self.analyzer
        shot = {"action": "rises", "action_at": 1}
        with patch.object(analyzer, "_read", return_value=self.frames) as read, \
             patch.object(analyzer, "_scores", return_value=self.scores), \
             patch.object(analyzer, "_scene_numbers", return_value=self.scenes), \
             patch.object(analyzer, "_result", side_effect=self._result):
            result = analyzer._scan(None, 53, 1280, 720, {}, shot, 4, None, True, monotonic() + 10)
        self.assertEqual(read.call_count, 2)
        self.assertEqual((result["start"], result["end"], result["bounds"]), (11, 15, (11.5, 12.5)))
        self.assertFalse(result["review_required"])

    def test_scan_preserves_frame_evidence_on_later_timeout(self):
        analyzer = self.analyzer
        with patch.object(analyzer, "_read", side_effect=[self.frames, self.frames, TimeoutError]), \
             patch.object(analyzer, "_scores", return_value=self.scores), \
             patch.object(analyzer, "_scene_numbers", return_value=self.scenes), \
             patch.object(analyzer, "_result", side_effect=self._result):
            result = analyzer._scan(None, 53, 1280, 720, {}, {"action": "rises"}, 4, None, False, monotonic() + 10)
        self.assertTrue(result["review_required"])
        self.assertIsNone(result["bounds"])

    def test_scan_reports_relative_bounds_for_review(self):
        analyzer = self.analyzer
        self.scores[:, 3:5] = [(.32, .29), (.32, .29), (.31, .295), (.30, .30), (.30, .30)]
        with patch.object(analyzer, "_read", return_value=self.frames), \
             patch.object(analyzer, "_scores", return_value=self.scores), \
             patch.object(analyzer, "_scene_numbers", return_value=self.scenes), \
             patch.object(analyzer, "_result", side_effect=self._result):
            result = analyzer._scan(None, 53, 1280, 720, {}, {"action": "rises"}, 4, None, True, monotonic() + 10)
        self.assertEqual(result["bounds"], (11.5, 12.5))
        self.assertEqual(result["evidence"], "relative_visual_states")
        self.assertTrue(result["review_required"])

    def test_ambiguous_vertical_crop_preserves_whole_frame(self):
        analyzer = self.analyzer
        frame = Frame(0, analyzer.np.zeros((180, 320, 3)), 100, 1, None, None)
        with patch.object(analyzer, "_embeddings", return_value=analyzer.np.array([[.2], [.31], [.32], [.325], [.22]])):
            focus, mode = analyzer._focus(frame, analyzer.np.ones(1), monotonic() + 10)
        self.assertEqual((focus, mode), ([.5, .5], "contain"))

    @staticmethod
    def _result(frame, row, shot, candidate, width, height, start, end, bounds, deadline, scenes):
        return {"start": start, "end": end, "bounds": bounds, "action_start": bounds[0] if bounds else None,
                "score": 1, "review_required": not bounds}


if __name__ == "__main__":
    unittest.main()
