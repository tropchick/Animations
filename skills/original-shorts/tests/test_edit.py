"""Small FFmpeg integration fixtures for portrait framing and exact shot timing."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from edit import ClipError, EditError, dependencies, framing, probe, render


def ffmpeg(*args):
    return subprocess.check_output(
        ["ffmpeg", "-v", "error", "-y", "-threads", "1",
         "-filter_threads", "1", "-filter_complex_threads", "1", *map(str, args)],
        stderr=subprocess.PIPE,
    )


class FramingTests(unittest.TestCase):
    def test_wide_subject_uses_full_frame(self):
        stream = {"width": 1920, "height": 1080}
        self.assertEqual(framing(stream, {}, {})[0], "contain")
        selection = {"focus": [.9, .5], "subject_box": [.08, .3, .92, .8]}
        self.assertEqual(framing(stream, {}, selection)[0], "contain")

    def test_crop_center_is_clamped_to_keep_subject(self):
        stream = {"width": 1920, "height": 1080}
        subject = [.72, .35, .91, .55]
        mode, x, _ = framing(stream, {"focus": [.2, .5]}, {"subject_box": subject})
        self.assertEqual(mode, "crop")
        half_window = (1080 / 1920) * (1080 / 1920) / 2
        self.assertGreaterEqual(x + half_window, subject[2] - 1e-8)
        self.assertLessEqual(x - half_window, subject[0] + 1e-8)


class EditIntegrationTests(unittest.TestCase):
    @unittest.skipIf(dependencies(), "FFmpeg with libass and ffprobe required")
    def test_cut_contain_caption_and_effect(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            video = folder / "source.mp4"
            audio = folder / "voice.wav"
            effect = folder / "effect.wav"
            photo = folder / "fallback.ppm"
            output = folder / "out.mp4"
            ffmpeg(
                "-f", "lavfi", "-i", "color=c=red:s=360x200:r=25:d=2",
                "-f", "lavfi", "-i", "color=c=blue:s=360x200:r=25:d=3",
                "-filter_complex", "concat=n=2:v=1:a=0", "-c:v", "libx264",
                "-threads", "1", video,
            )
            ffmpeg("-f", "lavfi", "-i", "sine=f=430:r=48000:d=3", audio)
            ffmpeg("-f", "lavfi", "-i", "sine=f=800:r=48000:d=0.15", effect)
            photo.write_bytes(b"P6\n32 48\n255\n" + bytes([20, 200, 30]) * 32 * 48)
            picks = [
                {"shot": {"start": 0, "end": 1.5, "sfx": {"path": effect, "offset": .25}},
                 "path": video, "media_kind": "video", "start": 2.4, "end": 3.9},
                {"shot": {"start": 1.5, "end": 3, "motion": "zoom_in", "fit": "crop",
                          "transition": "fade_in", "highlight": [.1, .2, .25, .6]},
                 "path": photo, "media_kind": "image", "label": "Иллюстрация"},
            ]
            report = render(audio, picks, output, folder / "cache",
                            [{"start": .2, "end": .8, "text": "Test écoute и кадр", "accent": "Test"}])
            self.assertEqual(report["frames"], 90)
            self.assertEqual(report["shots"][0]["fit"], "contain")
            self.assertGreater(report["shots"][0]["caption_y"], 1300)
            self.assertEqual(report["shots"][1]["caption_y"], 1110)
            streams = probe(output)["streams"]
            self.assertEqual((streams[0]["width"], streams[0]["height"]), (1080, 1920))
            self.assertEqual(streams[1]["codec_type"], "audio")
            self.assertIn("Test écoute и кадр", output.with_suffix(".srt").read_text())
            self.assertEqual(list((folder / "cache").iterdir()), [])
            for time, stronger in ((.1, 2), (2, 1)):
                rgb = ffmpeg("-ss", time, "-i", output, "-frames:v", 1,
                             "-vf", "crop=16:16:532:952,scale=1:1,format=rgb24",
                             "-f", "rawvideo", "-threads", "1", "-")
                self.assertGreater(rgb[stronger], 100)
                self.assertGreater(rgb[stronger], max(c for i, c in enumerate(rgb) if i != stronger) * 2)

    @unittest.skipIf(dependencies(False), "FFmpeg and ffprobe required")
    def test_rejects_timeline_with_missing_narration(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            audio = folder / "voice.wav"
            ffmpeg("-f", "lavfi", "-i", "sine=f=430:r=48000:d=3", audio)
            with self.assertRaisesRegex(EditError, "Timeline ends"):
                render(audio, [{"shot": {"start": 0, "end": 2}}], folder / "out.mp4", folder)

    @unittest.skipIf(dependencies(False), "FFmpeg and ffprobe required")
    def test_bad_visual_propagates_shot_id_for_fallback(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            audio = folder / "voice.wav"
            visual = folder / "broken.mp4"
            ffmpeg("-f", "lavfi", "-i", "sine=f=430:r=48000:d=1", audio)
            visual.write_bytes(b"bad video")
            shot = {"shot": {"id": "picks-up-item", "start": 0, "end": 1},
                    "path": visual, "media_kind": "video", "start": 2, "end": 3}
            with self.assertRaises(ClipError) as error:
                render(audio, [shot], folder / "out.mp4", folder)
            self.assertEqual(error.exception.shot_id, "picks-up-item")
            self.assertIn("picks-up-item", str(error.exception))
            self.assertFalse((folder / "out.mp4").exists())


if __name__ == "__main__":
    unittest.main()
