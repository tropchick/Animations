"""Find visually relevant source ranges with a CPU-only CLIP model."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from time import monotonic
from urllib.request import Request, urlopen

MODEL_REPOSITORY = "Xenova/clip-vit-base-patch32"
MODEL_REVISION = "6b7c523703ae26e39be4b03774966f8571c7f523"
MODEL_FILES = {
    "tokenizer.json": "f7f3b7af117d467b58374797691a6438d3e6b9e9cef800dfd5dced7f697a90cd",
    "preprocessor_config.json": "6f638fb9401a6d6296feff533ee7efe657b787c49f954f82f5906b36ef2a1b1f",
    "onnx/text_model_quantized.onnx": "73baab855d406190da9faa498cfedf65f15cf309f4cc7385b7b032e6d08e5c3a",
    "onnx/vision_model_quantized.onnx": "583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299",
}
MIN_VISUAL = 0.19
MIN_SUBJECT = 0.17
MIN_NEGATIVE_MARGIN = 0.012
MIN_STATE = 0.19
MIN_STATE_MARGIN = 0.022
MIN_ACTION = 0.19
MIN_RELATIVE_STATE_CHANGE = 0.0075
MIN_RELATIVE_CONTRAST_CHANGE = 0.024
THRESHOLDS = {
    "visual": MIN_VISUAL, "subject": MIN_SUBJECT, "negative_margin": MIN_NEGATIVE_MARGIN,
    "state": MIN_STATE, "state_margin": MIN_STATE_MARGIN, "action": MIN_ACTION,
    "relative_state_change": MIN_RELATIVE_STATE_CHANGE, "relative_contrast_change": MIN_RELATIVE_CONTRAST_CHANGE,
}


class AnalysisUnavailable(RuntimeError):
    """The local analyzer cannot be initialized."""


def _check_time(deadline):
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise TimeoutError("Visual analysis time budget exhausted")
    return remaining


def fetch_model(model_dir: Path, deadline: float) -> None:
    """Download immutable model weights once and check their published digests."""
    model_dir.mkdir(parents=True, exist_ok=True)
    for key, expected_digest in MODEL_FILES.items():
        dest = model_dir / Path(key).name
        if dest.is_file():
            with dest.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() == expected_digest:
                    continue
        model_url = f"https://huggingface.co/{MODEL_REPOSITORY}/resolve/{MODEL_REVISION}/{key}?download=true"
        request = Request(model_url, headers={"User-Agent": "OriginalShorts/1.0"})
        temp = None
        try:
            with urlopen(request, timeout=min(20, _check_time(deadline))) as response:
                with tempfile.NamedTemporaryFile(dir=model_dir, delete=False) as stream:
                    temp = Path(stream.name)
                    digest = hashlib.sha256()
                    size = 0
                    while chunk := response.read(1024 * 1024):
                        _check_time(deadline)
                        size += len(chunk)
                        if size > 100 * 1024 * 1024:
                            raise AnalysisUnavailable(f"Unexpected size for {dest.name}")
                        digest.update(chunk)
                        stream.write(chunk)
            if digest.hexdigest() != expected_digest:
                raise AnalysisUnavailable(f"Checksum mismatch for {dest.name}")
            os.replace(temp, dest)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)


@dataclass
class Frame:
    time: float
    image: object
    sharpness: float
    exposure: float
    histogram: object
    layout: object


class Analyzer:
    """Adaptive seek-based scanning and temporal state refinement."""

    def __init__(self, model_dir: Path | None = None, threads: int = 2):
        try:
            import cv2
            import numpy as np
            import onnxruntime as ort
            from PIL import Image, ImageOps
            from tokenizers import Tokenizer
        except ImportError as exc:
            raise AnalysisUnavailable(f"Install the skill's requirements.txt: {exc}") from exc
        configured = os.environ.get("ORIGINAL_SHORTS_MODEL_DIR")
        self.model_dir = Path(model_dir or configured or Path.home() / ".cache/original-shorts/clip")
        missing = [Path(file).name for file in MODEL_FILES if not (self.model_dir / Path(file).name).is_file()]
        if missing:
            raise AnalysisUnavailable(f"CLIP weights missing in {self.model_dir}. Set up the model before analysis.")
        self.cv, self.np, self.Image, self.ImageOps = cv2, np, Image, ImageOps
        self.cv.setNumThreads(max(1, threads))
        options = ort.SessionOptions()
        options.intra_op_num_threads = max(1, threads)
        options.inter_op_num_threads = 1
        options.log_severity_level = 3
        try:
            self.vision = ort.InferenceSession(
                str(self.model_dir / "vision_model_quantized.onnx"), options, providers=["CPUExecutionProvider"]
            )
            self.text = ort.InferenceSession(
                str(self.model_dir / "text_model_quantized.onnx"), options, providers=["CPUExecutionProvider"]
            )
            self.tokenizer = Tokenizer.from_file(str(self.model_dir / "tokenizer.json"))
            self.tokenizer.enable_truncation(77)
            pad_id = self.tokenizer.token_to_id("<|endoftext|>")
            self.tokenizer.enable_padding(pad_id=pad_id, pad_token="<|endoftext|>", length=77)
            config = json.loads((self.model_dir / "preprocessor_config.json").read_text())
            self.mean = np.array(config["image_mean"], dtype=np.float32)
            self.std = np.array(config["image_std"], dtype=np.float32)
            if self.mean.shape != (3,) or self.std.shape != (3,) or not np.all(np.isfinite(self.mean)) or not np.all(self.std > 0):
                raise ValueError("invalid image normalization")
        except Exception as exc:
            # ONNX Runtime and the tokenizer raise their own loader exceptions.
            raise AnalysisUnavailable(f"Cannot load CLIP weights in {self.model_dir}: {exc}") from exc
        self.text_cache = {}

    def _normalize(self, values):
        return values / self.np.maximum(self.np.linalg.norm(values, axis=-1, keepdims=True), 1e-8)

    def _text_embeddings(self, prompts, deadline):
        missing = [prompt for prompt in dict.fromkeys(prompts) if prompt not in self.text_cache]
        if missing:
            _check_time(deadline)
            model_input = self.np.array([item.ids for item in self.tokenizer.encode_batch(missing)], dtype=self.np.int64)
            embeddings = self._normalize(self.text.run(["text_embeds"], {"input_ids": model_input})[0])
            self.text_cache.update(zip(missing, embeddings))
        return self.np.stack([self.text_cache[prompt] for prompt in prompts])

    def _image_input(self, rgb):
        image = self.Image.fromarray(rgb)
        image.thumbnail((224, 224), self.Image.Resampling.BICUBIC)
        if max(image.size) != 224:
            image = self.ImageOps.contain(image, (224, 224), self.Image.Resampling.BICUBIC)
        canvas = self.Image.new("RGB", (224, 224), tuple(int(v * 255) for v in self.mean))
        canvas.paste(image, ((224 - image.width) // 2, (224 - image.height) // 2))
        return ((self.np.asarray(canvas).astype(self.np.float32) / 255.0 - self.mean) / self.std).transpose(2, 0, 1)

    def _embeddings(self, frames, deadline):
        # Small batches keep RAM consumption and deadline overruns bounded.
        embeddings = []
        for i in range(0, len(frames), 6):
            _check_time(deadline)
            batch = self.np.stack([self._image_input(rgb) for rgb in frames[i:i + 6]])
            embeddings.extend(self._normalize(self.vision.run(["image_embeds"], {"pixel_values": batch})[0]))
        return self.np.stack(embeddings) if embeddings else self.np.empty((0, 512), dtype=self.np.float32)

    def _frame(self, rgb, t):
        width, height = rgb.shape[1], rgb.shape[0]
        if max(width, height) > 540:
            factor = 540 / max(width, height)
            rgb = self.cv.resize(rgb, (max(1, round(width * factor)), max(1, round(height * factor))),
                                 interpolation=self.cv.INTER_AREA)
        gray = self.cv.cvtColor(rgb, self.cv.COLOR_RGB2GRAY)
        sharpness = float(self.cv.Laplacian(gray, self.cv.CV_32F).var())
        exposure = float(((gray > 15) & (gray < 244)).mean())
        hsv = self.cv.cvtColor(rgb, self.cv.COLOR_RGB2HSV)
        histogram = self.cv.calcHist([hsv], [0, 1], None, [16, 8], [0, 180, 0, 256])
        histogram /= max(1, histogram.sum())
        layout = self.cv.resize(gray, (20, 12), interpolation=self.cv.INTER_AREA).astype(self.np.float32)
        return Frame(t, rgb, sharpness, exposure, histogram, layout)

    def _read(self, capture, positions, deadline):
        result = []
        fps = capture.get(self.cv.CAP_PROP_FPS)
        if not math.isfinite(fps) or fps <= 0:
            return result
        previous = None
        for t in sorted(set(round(float(t), 4) for t in positions)):
            _check_time(deadline)
            target_frame = round(t * fps)
            # Repeated seeks can decode the same long GOP for every sample. For
            # nearby targets, advance without converting the intervening frames.
            if previous is not None and 0 < t - previous <= 2:
                next_frame = round(capture.get(self.cv.CAP_PROP_POS_FRAMES))
                for _ in range(max(0, target_frame - next_frame)):
                    _check_time(deadline)
                    if not capture.grab():
                        break
                if target_frame < next_frame:
                    continue
            else:
                if not capture.set(self.cv.CAP_PROP_POS_MSEC, t * 1000):
                    continue
            ok, image = capture.read()
            if not ok:
                previous = None
                continue
            previous = t
            actual_time = capture.get(self.cv.CAP_PROP_POS_MSEC) / 1000
            if not math.isfinite(actual_time) or actual_time < 0 or (actual_time == 0 and t > 1 / fps):
                actual_time = t
            if not result or actual_time > result[-1].time:
                result.append(self._frame(self.cv.cvtColor(image, self.cv.COLOR_BGR2RGB), actual_time))
        return result

    def _scene_numbers(self, frames):
        scenes = [0]
        for left, right in zip(frames, frames[1:]):
            hsv_delta = self.cv.compareHist(left.histogram, right.histogram, self.cv.HISTCMP_BHATTACHARYYA)
            layout_delta = float(self.np.abs(left.layout - right.layout).mean()) / 255
            cut = (hsv_delta > 0.45 and layout_delta > 0.17) or layout_delta > 0.35
            scenes.append(scenes[-1] + int(cut))
        return self.np.array(scenes)

    @staticmethod
    def _time_hint(item):
        if not isinstance(item, dict):
            return None
        start = item.get("start", item.get("start_time", item.get("time")))
        if isinstance(start, (int, float)) and math.isfinite(start):
            return start
        if isinstance(start, str) and re.fullmatch(r"[\d:.]+", start):
            t = 0.0
            try:
                for part in start.split(":"):
                    t = 60 * t + float(part)
            except ValueError:
                return None
            return t
        return None

    def _positions(self, duration, candidate, shot):
        # Uniform coverage still includes footage whose metadata never mentions the action.
        stride = max(0.65, duration / 88)
        start = min(stride / 2, duration / 4)
        limit = max(0.001, duration - 0.08)
        positions = [0.0, *self.np.arange(start, limit, stride)]
        terms = set(re.findall(r"\b\w{3,}\b", " ".join(
            str(shot.get(key, "") or "") for key in ("visual", "subject", "action", "before", "after")
        ).lower())) - {"the", "with", "and", "from", "before", "after", "this", "that", "into", "shot", "footage"}
        offset = float(candidate.get("offset") or 0)
        matches = []
        for field in ("chapters", "captions"):
            entries = candidate.get(field) or []
            for item in entries[:1000] if isinstance(entries, list) else ():
                t = self._time_hint(item)
                if t is None or not 0 <= t - offset < duration:
                    continue
                text = " ".join(str(item.get(key, "")) for key in ("text", "title", "description")).lower()
                count = len(set(re.findall(r"\b\w{3,}\b", text)) & terms)
                if count:
                    matches.append((count, t - offset))
        for _, cue in sorted(matches, reverse=True)[:6]:
            positions.extend(max(0, min(limit, cue + shift)) for shift in (-0.8, 0, 0.8))
        return positions

    def _prompts(self, shot, deadline):
        visual = str(shot["visual"])
        subject = str(shot.get("subject") or visual)
        action = str(shot.get("action") or visual)
        before, after = str(shot.get("before") or ""), str(shot.get("after") or "")
        negatives = shot.get("negatives") or []
        if not isinstance(negatives, list):
            negatives = [negatives]
        bad = ["a black screen", "an empty blank slide", "an unrelated title card", *map(str, negatives[:8])]
        prompts = [visual, subject, action, before or visual, after or visual, *bad]
        return self._text_embeddings(prompts, deadline), bool(before and after)

    def _scores(self, frames, embeddings, deadline):
        vectors = self._embeddings([f.image for f in frames], deadline)
        return vectors @ embeddings.T

    @staticmethod
    def _eligible(row):
        return row[0] >= MIN_VISUAL and row[1] >= MIN_SUBJECT and row[0] - max(row[5:]) >= MIN_NEGATIVE_MARGIN

    def _temporal(self, frames, scores, scenes, preferred_len):
        if len(frames) < 4:
            return []
        relevant = scores[:, 1] >= MIN_SUBJECT
        before = relevant & (scores[:, 3] >= MIN_STATE)
        after = relevant & (scores[:, 4] >= MIN_STATE)
        evidence = [self._eligible(row) and row[2] >= MIN_ACTION and frame.exposure >= 0.20 and frame.sharpness >= 9
                    for frame, row in zip(frames, scores)]
        # A blur, flash, or isolated inference spike must not validate the action.
        before_stable = before[1:] & before[:-1] & (scenes[1:] == scenes[:-1])
        after_stable = after[1:] & after[:-1] & (scenes[1:] == scenes[:-1])
        matches = []
        for i in self.np.flatnonzero(before_stable) + 1:
            for j in self.np.flatnonzero(after_stable):
                if not i < j or scenes[i] != scenes[j]:
                    continue
                elapsed = frames[j].time - frames[i].time
                if elapsed > min(4.0, preferred_len):
                    continue
                left = scores[i - 1:i + 1, 3:5]
                right = scores[j:j + 2, 3:5]
                prior = left.mean(axis=0)
                later = right.mean(axis=0)
                before_margin = float((left[:, 0] - left[:, 1]).min())
                after_margin = float((right[:, 1] - right[:, 0]).min())
                before_drop = float(prior[0] - later[0])
                after_rise = float(later[1] - prior[1])
                absolute = min(before_margin, after_margin) >= MIN_STATE_MARGIN
                # CLIP can prefer one phrase throughout the same scene. Allow
                # a small bias only when both state scores change independently.
                relative = (min(before_margin, after_margin) >= -0.006
                            and max(before_margin, after_margin) >= MIN_STATE_MARGIN
                            and min(before_drop, after_rise) >= MIN_RELATIVE_STATE_CHANGE
                            and before_drop + after_rise >= MIN_RELATIVE_CONTRAST_CHANGE)
                if not (absolute or relative):
                    continue
                action_frames = [k for k in range(i, j + 1) if evidence[k]]
                if not action_frames:
                    continue
                action_frame = max(action_frames, key=lambda k: scores[k, 2])
                merit = float(prior[0] + later[1] + scores[action_frame, 2]) - elapsed * 0.025
                matches.append((absolute, merit, i, j, action_frame))
        return sorted(matches, reverse=True)

    def _focus(self, frame, text_embedding, deadline):
        height, width = frame.image.shape[:2]
        crop_width = min(width, round(height * 9 / 16))
        if crop_width >= width - 8:
            return [0.5, 0.5], "cover"
        centers = self.np.linspace(crop_width / 2, width - crop_width / 2, 5)
        crops = [frame.image[:, int(x - crop_width / 2):int(x - crop_width / 2) + crop_width] for x in centers]
        scores = self._embeddings(crops, deadline) @ text_embedding
        best = int(scores.argmax())
        # If equally plausible crops exclude each other's centers, keep the full view.
        plausible = centers[scores >= scores[best] - 0.012]
        if float(plausible.max() - plausible.min()) > crop_width / 2:
            return [0.5, 0.5], "contain"
        return [round(float(centers[best] / width), 3), 0.5], "cover"

    def _result(self, frame, row, shot, candidate, width, height, start, end, bounds, deadline, scenes=1):
        focus = shot.get("focus") or candidate.get("focus")
        mode = "cover" if focus else "contain"
        if not focus:
            subject = str(shot.get("subject") or shot["visual"])
            embedding = self._text_embeddings([subject], deadline)[0]
            focus, mode = self._focus(frame, embedding, deadline)
        quality = min(1.0, height / 720) * min(1.0, width / 720)
        quality *= min(1.0, frame.sharpness / 80) * min(1.0, frame.exposure / 0.76)
        return {
            "start": round(start, 3), "end": round(end, 3),
            "action_start": round(bounds[0], 3) if bounds else None,
            "action_end": round(bounds[1], 3) if bounds else None,
            "score": round(float(0.46 * row[0] + 0.26 * row[1] + 0.20 * row[2] + 0.08 * quality), 5),
            "visual_score": round(float(row[0]), 5), "subject_score": round(float(row[1]), 5),
            "action_score": round(float(row[2]), 5), "quality": round(float(quality), 3),
            "sharpness": round(frame.sharpness, 2), "exposure": round(frame.exposure, 3),
            "focus": focus, "crop_mode": mode, "width": width, "height": height,
            "review_required": bool((shot.get("action") or shot.get("before") or shot.get("after")) and not bounds),
            "evidence": "ordered_visual_states" if bounds else "frame_similarity",
            "watermark_status": "unchecked_by_model", "timestamp": round(frame.time, 3), "scenes_sampled": scenes,
        }

    def inspect(self, path: Path, candidate: dict, shot: dict, deadline: float) -> dict | None:
        """Analyze a local image or video, returning source-relative seconds."""
        length = float(shot["end"]) - float(shot["start"])
        if length <= 0:
            raise ValueError("Shot duration must be positive")
        prompts, states = self._prompts(shot, deadline)
        if candidate.get("kind") == "image":
            if shot.get("action") or states:
                return None
            with self.Image.open(path) as image:
                rgb = self.ImageOps.exif_transpose(image).convert("RGB")
                width, height = rgb.size
                rgb.thumbnail((540, 540), self.Image.Resampling.LANCZOS)
                frames = [self._frame(self.np.array(rgb), 0)]
            row = self._scores(frames, prompts, deadline)[0]
            if min(width, height) < 240 or frames[0].exposure < 0.25 or not self._eligible(row):
                return None
            return self._result(frames[0], row, shot, candidate, width, height, 0, 0, None, deadline)

        capture = self.cv.VideoCapture(str(path))
        try:
            if not capture.isOpened():
                return None
            width = round(capture.get(self.cv.CAP_PROP_FRAME_WIDTH))
            height = round(capture.get(self.cv.CAP_PROP_FRAME_HEIGHT))
            fps = capture.get(self.cv.CAP_PROP_FPS)
            count = capture.get(self.cv.CAP_PROP_FRAME_COUNT)
            if fps <= 0 or count <= 0 or min(width, height) < 240:
                return None
            duration = count / fps
            if duration + 0.03 < length:
                return None
            return self._scan(capture, duration, width, height, candidate, shot, length, prompts, states, deadline)
        finally:
            capture.release()

    def _scan(self, capture, duration, width, height, candidate, shot, length, prompts, states, deadline):
        coarse = self._read(capture, self._positions(duration, candidate, shot), deadline)
        if not coarse:
            return None
        scores = self._scores(coarse, prompts, deadline)
        appearance = scores[:, 0] + 0.4 * scores[:, 1] + 0.35 * scores[:, 2]
        coarse_scenes = self._scene_numbers(coarse)
        centers = []
        if states:
            appearance += 0.2 * self.np.maximum(scores[:, 3], scores[:, 4])
            coarse_matches = self._temporal(coarse, scores, coarse_scenes, length)
            if coarse_matches:
                _, _, first, last, _ = coarse_matches[0]
                centers.append((coarse[first].time + coarse[last].time) / 2)
        # Search several distinct promising neighborhoods rather than one near-duplicate scene.
        radius = max(1.7, min(5.5, duration / 88 * 0.8 + length * 0.45))
        for index in self.np.argsort(-appearance):
            time = coarse[index].time
            if all(abs(time - previous) >= radius * 1.15 for previous in centers):
                centers.append(time)
            if len(centers) == 4:
                break
        best = None
        for center in centers:
            try:
                left, right = max(0.0, center - radius), min(duration - 0.04, center + radius)
                if right <= left + 0.02:
                    continue
                step = max(0.20, (right - left) / 37)
                frames = self._read(capture, self.np.arange(left, right + 0.001, step), deadline)
                if not frames:
                    continue
                scores = self._scores(frames, prompts, deadline)
            except TimeoutError:
                if best is not None:
                    return best
                raise
            scene_index = self._scene_numbers(frames)
            temporal = self._temporal(frames, scores, scene_index, length) if states else []
            good = [i for i, row in enumerate(scores) if self._eligible(row) and frames[i].exposure >= 0.20
                    and frames[i].sharpness >= 9]
            if temporal:
                verified, _, first, last, index = temporal[0]
                bounds = (frames[first].time, frames[last].time)
                preferred = (bounds[0] + bounds[1]) / 2
            elif good:
                bounds = None
                index = max(good, key=lambda i: scores[i, 0] + 0.3 * scores[i, 1] + 0.25 * scores[i, 2])
                preferred = frames[index].time
            else:
                continue
            # Prefer a complete cut within a detected scene when that scene is long enough.
            matching = self.np.flatnonzero(scene_index == scene_index[index])
            left_limit = frames[matching[0]].time if matching[0] > 0 else 0
            right_limit = frames[matching[-1] + 1].time if matching[-1] + 1 < len(frames) else duration
            goal = preferred - length / 2
            action_at = shot.get("action_at")
            if bounds and isinstance(action_at, (int, float)) and 0 <= action_at <= length:
                goal = max(bounds[1] - length, min(preferred - action_at, bounds[0]))
            if right_limit - left_limit >= length:
                start = max(left_limit, min(goal, right_limit - length))
            else:
                start = max(0, min(goal, duration - length))
            end = min(duration, start + length)
            try:
                result = self._result(frames[index], scores[index], shot, candidate, width, height, start, end,
                                      bounds, deadline, int(coarse_scenes[-1] + 1))
            except TimeoutError:
                if best is not None:
                    return best
                raise
            result["sampling_step"] = round(step, 3)
            result["crosses_cut"] = start < left_limit or end > right_limit + 0.01
            if bounds and not verified:
                result["evidence"] = "relative_visual_states"
                result["review_required"] = True
            if result["crosses_cut"]:
                result["review_required"] = True
            if bounds and not (start <= bounds[0] <= bounds[1] <= end):
                result["review_required"] = True
            if best is None or (not result["review_required"], bool(bounds), result["score"]) > (
                not best["review_required"], best["action_start"] is not None, best["score"]
            ):
                best = result
            if bounds and not result["review_required"]:
                return result
        return best
