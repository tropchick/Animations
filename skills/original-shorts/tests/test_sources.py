"""Focused tests for rights checks, metadata filtering and bounded acquisition."""

from email.message import Message
from io import BytesIO
from pathlib import Path
import tempfile
from time import monotonic
import unittest
from unittest.mock import patch

import sources


def candidate(**patches):
    item = {
        "id": "test:film",
        "title": "Original recording",
        "kind": "video",
        "author": "Test contributor",
        "page_url": "https://example.org/recording",
        "media_url": "https://example.org/recording.mp4",
        "license": "CC0 1.0",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
    }
    return {**item, **patches}


class Response(BytesIO):
    def __init__(self, data, mime, *, content_length=None):
        super().__init__(data)
        self.headers = Message()
        self.headers["Content-Type"] = mime
        if content_length is not None:
            self.headers["Content-Length"] = str(content_length)


class SourceTests(unittest.TestCase):
    def test_refuses_missing_and_restricted_licenses(self):
        for item in (
            candidate(license=""),
            candidate(license="Creative Commons Attribution NonCommercial 4.0", license_url="https://creativecommons.org/licenses/by/4.0/"),
            candidate(license="CC BY-SA 4.0", license_url="https://creativecommons.org/licenses/by/4.0/"),
            candidate(restrictions="endorsement restrictions"),
            candidate(media_url="http://example.org/recording.mp4"),
            candidate(media_url="https://127.0.0.1/recording.mp4"),
        ):
            with self.subTest(candidate=item), self.assertRaises(sources.SourceError):
                sources.validate(item)
        self.assertEqual(sources.validate(candidate())["license"], "CC0 1.0")

    def test_segment_keeps_original_offset_and_skips_full_file(self):
        item = candidate(
            duration=6000, segment_url="https://example.org/segment.mp4",
            segment_start=672.25,
        )
        self.assertEqual(sources.validate(item)["offset"], 672.25)
        with tempfile.TemporaryDirectory() as work:
            with patch.object(sources, "_response", return_value=Response(b"mp4", "video/mp4")) as request:
                fetched = sources.acquire(item, Path(work), monotonic() + 2, 8)
            self.assertEqual(fetched.read_bytes(), b"mp4")
            self.assertEqual(request.call_args.args[0], item["segment_url"])
            with self.assertRaisesRegex(sources.SourceError, "long remote"):
                sources.acquire(candidate(duration=6000), Path(work), monotonic() + 2, 8)

    def test_real_byte_limit_cleans_partial_file(self):
        with tempfile.TemporaryDirectory() as work:
            with patch.object(sources, "_response", return_value=Response(b"too many bytes", "video/mp4")):
                with self.assertRaises(sources.SourceError):
                    sources.acquire(candidate(), Path(work), monotonic() + 2, 8)
            self.assertEqual(list(Path(work).iterdir()), [])

    def test_existing_download_can_be_used_with_no_free_cache_space(self):
        with tempfile.TemporaryDirectory() as work:
            with patch.object(sources, "_response", return_value=Response(b"mp4", "video/mp4")) as request:
                cached = sources.acquire(candidate(), Path(work), monotonic() + 2, 8)
                self.assertEqual(sources.acquire(candidate(), Path(work), monotonic() + 2, 8, free_bytes=0), cached)
            self.assertEqual(request.call_count, 1)

    def test_excessive_content_length_tries_permitted_transcode(self):
        item = candidate(alternatives=[{"media_url": "https://example.org/short.mp4", "height": 720, "size": 6}])
        first = Response(b"orig", "video/mp4", content_length=20)
        second = Response(b"short", "video/mp4", content_length=5)
        with tempfile.TemporaryDirectory() as work:
            with patch.object(sources, "_response", side_effect=[first, second]):
                path = sources.acquire(item, Path(work), monotonic() + 2, 8)
            self.assertEqual(path.read_bytes(), b"short")

    def test_subtitles_prefer_specific_action_within_broad_topic(self):
        broad = candidate(title="Apollo 11 live broadcast", id="broad")
        targeted = candidate(
            title="Apollo 11 live broadcast", id="targeted",
            chapters=[{"start": 80.0, "end": 99.0, "title": "Astronaut descending lunar ladder"}],
        )
        shot = {"entity": "Apollo 11", "action": "astronaut descending lunar ladder", "queries": []}
        ranked = sources.rank([broad, targeted], shot, "Apollo 11 Moon walk")
        self.assertEqual(ranked[0]["id"], "targeted")

    def test_photo_cannot_fill_a_shot_that_requires_an_action(self):
        photo = candidate(kind="image", title="Astronaut descending lunar ladder")
        self.assertEqual(sources.rank([photo], {"action": "astronaut descending lunar ladder"}, ""), [])
        self.assertEqual(sources.rank([photo], {"visual": "lunar ladder"}, ""), [photo])

    def test_provider_caption_timecode_parser(self):
        item = candidate(captions_url="https://example.org/subtitles.vtt")
        body = b"WEBVTT\n\n1\n01:03.250 --> 01:04.500 align:start\n<b>Step down.</b>\n\n"
        with patch.object(sources, "_response", return_value=Response(body, "text/vtt")):
            result = sources.load_captions(item, monotonic() + 2)
        self.assertEqual(result["captions"], [{"start": 63.25, "end": 64.5, "text": "Step down."}])


if __name__ == "__main__":
    unittest.main()
