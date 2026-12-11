"""Plan footage against narration and assemble a vertical Short."""
import argparse
from io import BytesIO
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

from sources import SourceError, acquire, discover, load_captions, rank, validate


SRT_TIME = re.compile(r"(\d+):(\d{2}):(\d{2})[,.](\d{3})")
CROP = "1080×1920"
STOCK_MARK = re.compile(
    r"\b(getty\s*images|shutterstock|istock|depositphotos|pond5|videohive|adobe\s*stock|storyblocks|sample\s*footage)\b",
    re.IGNORECASE,
)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            json.dump(value, handle, indent=2, ensure_ascii=False, default=str, allow_nan=False)
            handle.write("\n")
        except Exception:
            temp.unlink(missing_ok=True)
            raise
    temp.replace(path)


def seconds(value):
    match = SRT_TIME.fullmatch(value)
    if not match:
        raise ValueError(f"Bad SRT timestamp: {value}")
    hours, minutes, seconds, millis = map(int, match.groups())
    return hours * 3600 + minutes * 60 + seconds + millis / 1000


def read_srt(path):
    blocks = re.split(r"\n[ \t]*\n", path.read_text(encoding="utf-8-sig").strip())
    cues = []
    for block in blocks:
        lines = block.splitlines()
        if len(lines) < 3 or not lines[0].strip().isdigit() or " --> " not in lines[1]:
            raise ValueError(f"Invalid SRT cue in {path}: {block[:70]}")
        start, end = (seconds(part.strip().split()[0]) for part in lines[1].split(" --> ", 1))
        if end <= start or (cues and start < cues[-1]["start"]):
            raise ValueError(f"Invalid SRT cue order in {path}: {lines[0]}")
        cues.append({"start": start, "end": end, "text": " ".join(lines[2:])})
    if not cues:
        raise ValueError(f"No timed subtitles in {path}")
    return cues


def query_variants(shot):
    variants = [*shot.get("queries", [])]
    subject = shot["subject"]
    action = shot.get("action")
    context = shot.get("search_context") or shot.get("entity", "")
    if action:
        variants += [f"{subject} {action} {context}", f"{subject} {action} footage"]
    variants.append(f"{shot['visual']} {context}")
    return list(dict.fromkeys(" ".join(query.split()) for query in variants if query.strip()))[:5]


def prepare(brief, cues, accents, duration):
    """Turn contextual shot annotations and narration cues into a timed plan."""
    shots = []
    next_cue = 1
    for original in brief["shots"]:
        shot = dict(original)
        first, last = shot.pop("cues")
        if first != next_cue or not first <= last <= len(cues):
            raise ValueError("Shot cue ranges must cover the narration consecutively, starting at 1")
        span = cues[first - 1:last]
        shot.setdefault("id", f"shot-{len(shots) + 1:02}")
        shot["start"] = 0 if first == 1 else span[0]["start"]
        shot["end"] = cues[last]["start"] if last < len(cues) else duration
        shot["text"] = " ".join(cue["text"] for cue in span)
        shot["queries"] = query_variants(shot)
        shots.append(shot)
        next_cue = last + 1
    if next_cue != len(cues) + 1:
        raise ValueError("The plan leaves narration cues unmapped")
    return {"context": brief["context"], "shots": shots, "captions": accents or cues, "subtitles": cues}


def duration_of(audio):
    from edit import audio_duration

    duration = audio_duration(audio)
    if duration is None:
        raise ValueError(f"Could not determine narration duration: {audio}")
    return duration


def validate_plan(plan, duration):
    if not plan.get("context") or not plan.get("shots"):
        raise ValueError("The plan needs story context and at least one shot")
    prior = 0.0
    identifiers = set()
    for shot in plan["shots"]:
        start, end = shot["start"], shot["end"]
        if not math.isfinite(start) or not math.isfinite(end) or abs(start - prior) > .001 or end - start < 1 / 30:
            raise ValueError(f"Shots must be contiguous and at least one frame long: {shot.get('id')}")
        if shot["id"] in identifiers or not shot.get("subject") or not shot.get("visual"):
            raise ValueError("Every shot needs a unique id, subject and visual")
        if "action_at" in shot:
            action_at = shot["action_at"]
            if not isinstance(action_at, (int, float)) or not 0 <= action_at <= end - start:
                raise ValueError(f"action_at must be a number of seconds within the shot: {shot['id']}")
        if shot.get("media_kind") not in {None, "image", "video"}:
            raise ValueError(f"media_kind must be image or video: {shot['id']}")
        identifiers.add(shot["id"])
        prior = end
    if abs(prior - duration) > .04:
        raise ValueError(f"Plan ends at {prior:.3f}s but audio lasts {duration:.3f}s")


def absolute_paths(record, directory):
    record = dict(record)
    path = record.get("path")
    if path:
        record["path"] = str((directory / path).resolve())
    return record


def frame_contact(path, result, destination, deadline):
    from PIL import Image, ImageOps

    start, end = result["start"], result["end"]
    stamps = [start] if end <= start else [start, (start + end) / 2, max(start, end - .08)]
    images = []
    for stamp in stamps:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        command = ["ffmpeg", "-v", "error", "-protocol_whitelist", "file,pipe",
                   "-ss", str(stamp), "-i", str(path),
                   "-frames:v", "1", "-vf", "scale=384:384:force_original_aspect_ratio=decrease",
                   "-threads", "1",
                   "-c:v", "mjpeg", "-f", "image2pipe", "-"]
        try:
            data = subprocess.check_output(command, timeout=min(remaining, 6), stderr=subprocess.DEVNULL)
            with Image.open(BytesIO(data)) as image:
                images.append(ImageOps.contain(image.convert("RGB"), (384, 384)))
        except (OSError, ValueError, subprocess.SubprocessError):
            return False
    sheet = Image.new("RGB", (384 * len(images), 384), "#151927")
    for idx, image in enumerate(images):
        sheet.paste(image, (384 * idx + (384 - image.width) // 2, (384 - image.height) // 2))
    sheet.save(destination, quality=91)
    return True


def ocr_watermark(image, deadline):
    executable = shutil.which("tesseract")
    remaining = deadline - time.monotonic()
    if not executable or remaining <= 0:
        return None
    try:
        recognized = subprocess.check_output(
            [executable, str(image), "stdout", "--psm", "11"],
            stderr=subprocess.DEVNULL, text=True, timeout=min(remaining, 5),
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return bool(STOCK_MARK.search(recognized))


def entity_matches(shot, candidate):
    """For named subjects, require evidence of the exact entity as well as a visual match."""
    entity = shot.get("entity")
    if not entity:
        return True

    def normalized(text):
        return " " + " ".join(re.findall(r"[^\W_]+", text.casefold())) + " "

    description = normalized(" ".join(str(candidate.get(field) or "")
                                      for field in ("title", "description", "entity")))
    return any(normalized(name) in description for name in [entity, *shot.get("entity_aliases", [])] if name)


def source_record(candidate, result):
    offset = float(candidate.get("offset") or 0)
    record = {key: candidate.get(key) for key in ("id", "title", "kind", "provider", "page_url", "author", "license", "license_url")}
    record["rights_evidence"] = candidate.get("rights_evidence") or candidate.get("permission_evidence")
    record["share_alike"] = bool(candidate.get("share_alike"))
    record["changes"] = ["vertical framing"] + (["excerpt"] if candidate["kind"] == "video" else [])
    record["source_in"] = round(offset + result["start"], 3)
    record["source_out"] = round(offset + result["end"], 3)
    for key in ("action_start", "action_end"):
        value = result.get(key)
        if value is not None:
            record[key] = round(offset + value, 3)
    return record


def find_visual(shot, context, candidates, analyzer, cache, options, used):
    deadline = time.monotonic() + options.seconds_per_shot
    report = {"shot": shot["id"], "queries": shot["queries"], "attempts": []}
    supplied = [candidate for candidate in candidates
                if not candidate.get("shots") or shot["id"] in candidate["shots"]]
    if shot.get("candidate_ids"):
        supplied = [candidate for candidate in supplied if candidate.get("id") in shot["candidate_ids"]]
    if analyzer is None or shot.get("search") is False:
        report["reason"] = "analysis unavailable" if analyzer is None else "search disabled for shot"
        return None, report
    discovered = []
    if not options.offline and not shot.get("candidate_ids"):
        try:
            diagnostics = []
            kind = shot.get("media_kind")
            if any(shot.get(key) for key in ("action", "before", "after")):
                kind = "video"
            discovered = discover(shot["queries"], context, time.monotonic() + options.seconds_per_shot * .32,
                                  options.candidates * 3, kinds=(kind,) if kind else ("video", "image"),
                                  diagnostics=diagnostics)
            if diagnostics:
                report["search_diagnostics"] = diagnostics
        except (SourceError, OSError, TimeoutError) as error:
            report["search_error"] = str(error)
    eligible = rank([*supplied, *discovered], shot, context)
    best = None
    for i, candidate in enumerate(eligible[:options.candidates]):
        now = time.monotonic()
        remaining = deadline - now
        if remaining <= 0:
            break
        candidate_deadline = min(deadline, now + max(8, remaining / min(2, len(eligible) - i)))
        attempt = {"id": candidate.get("id"), "page_url": candidate.get("page_url"), "title": candidate.get("title")}
        report["attempts"].append(attempt)
        try:
            candidate = validate(candidate)
            reserved = sum(file.stat().st_size for file in cache.iterdir() if file.is_file())
            allowance = max(0, options.cache_mib * 1024**2 - reserved)
            path = acquire(candidate, cache, candidate_deadline, options.max_mib * 1024**2,
                           free_bytes=allowance)
            try:
                candidate = load_captions(candidate, min(candidate_deadline, time.monotonic() + 2))
            except (SourceError, OSError, ValueError):
                attempt["metadata_notice"] = "subtitle fetch unavailable"
            result = analyzer.inspect(path, candidate, shot, candidate_deadline)
            if not result:
                attempt["reason"] = "no matching usable moment"
                continue
            attempt["analysis"] = result
            record = source_record(candidate, result)
            attempt["source_in"], attempt["source_out"] = record["source_in"], record["source_out"]
            proof = shot.get("reviews", {}).get(candidate["id"], {})
            approved = (proof.get("clean") is True and proof.get("context") is True
                        and (not shot.get("action") or proof.get("action") is True)
                        and float(proof.get("source_in", math.inf)) <= record["source_in"] + .05
                        and float(proof.get("source_out", -math.inf)) >= record["source_out"] - .05)
            identity = entity_matches(shot, candidate)
            attempt["watermark_ocr"] = "unavailable"
            if not identity and not approved and not options.preview_dir:
                attempt["reason"] = "named subject not established"
                continue
            contact = cache / f"review-{i}.jpg"
            if frame_contact(path, result, contact, candidate_deadline):
                if options.preview_dir:
                    options.preview_dir.mkdir(parents=True, exist_ok=True)
                    name = re.sub(r"[^a-zA-Z0-9_-]", "_", shot["id"])
                    saved = options.preview_dir / f"{name}-{i + 1}.jpg"
                    shutil.copyfile(contact, saved)
                    attempt["preview"] = str(saved)
                mark = ocr_watermark(contact, candidate_deadline)
                attempt["watermark_ocr"] = "unavailable" if mark is None else ("suspected" if mark else "no known mark detected")
                if mark:
                    attempt["reason"] = "suspected stock watermark"
                    continue
            if not identity and not approved:
                attempt["reason"] = "named subject not established"
                continue
            if result.get("review_required") and not approved:
                attempt["reason"] = "visual review needed"
                continue
            repeated = any(
                used_id == candidate["id"] and
                (candidate["kind"] == "image" or min(used_end, record["source_out"]) > max(used_start, record["source_in"]))
                for used_id, used_start, used_end in used
            )
            if repeated and not shot.get("reuse"):
                attempt["reason"] = "already used in this edit"
                continue
            if best is None or result["score"] > best["score"]:
                edit_shot = dict(shot)
                if result.get("crop_mode") == "contain":
                    edit_shot.setdefault("fit", "contain")
                best = {**result, "path": str(path), "media_kind": candidate["kind"],
                        "shot": edit_shot, "source": record}
        except (SourceError, OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
            attempt["reason"] = str(error)
    if best is None:
        report["reason"] = "no suitable authorized material within budget"
    return best, report


def alt_visual(shot, root, cache, *, title_only=False):
    alternate = shot.get("fallback") or {}
    path = alternate.get("path")
    if path and not title_only:
        path = (root / path).resolve()
        kind = alternate.get("kind", "image")
        if not path.is_file() or kind not in {"image", "video"}:
            raise ValueError(f"Invalid local fallback for {shot['id']}: {path}")
        if alternate.get("origin") not in {"own", "generated"}:
            alternate = validate({"id": shot["id"], "title": alternate.get("label", path.name),
                                  **alternate, "path": str(path), "kind": kind})
        start = float(alternate.get("start", 0))
        return {"shot": shot, "path": str(path), "start": start,
                "media_kind": kind,
                "source": {"kind": "provided fallback", "origin": alternate.get("origin"),
                           "title": alternate.get("label", path.name), "page_url": alternate.get("page_url"),
                           "license": alternate.get("license"), "author": alternate.get("author"),
                           "license_url": alternate.get("license_url"), "rights_evidence": alternate.get("rights_evidence"),
                           "share_alike": bool(alternate.get("share_alike")), "source_in": start,
                           "source_out": start + shot["end"] - shot["start"] if kind == "video" else start}}
    title = alternate.get("title")
    if not title:
        raise ValueError(f"Shot {shot['id']} needs a local fallback or meaningful fallback.title")
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1080, 1920), "#141b2a")
    draw = ImageDraw.Draw(image)
    for y in range(0, 1920, 64):
        draw.line((0, y, 1080, y), fill="#1e283a", width=2)
    draw.rectangle((100, 435, 260, 451), fill="#ffb965")
    font_file = subprocess.check_output(
        ["fc-match", "-f", "%{file}", "DejaVu Sans:style=Bold"], text=True, timeout=4,
    ).strip() if shutil.which("fc-match") else "DejaVuSans-Bold.ttf"
    font = ImageFont.truetype(font_file, 102)
    lines = []
    line = ""
    for word in title.split():
        trial = f"{line} {word}".strip()
        if line and draw.textlength(trial, font=font) > 875:
            lines.append(line)
            line = word
        else:
            line = trial
    lines.append(line)
    while font.size > 24 and (len(lines) * (font.size + 18) > 415 or
                               max(draw.textlength(line, font=font) for line in lines) > 875):
        font = ImageFont.truetype(font_file, font.size - 4)
    draw.multiline_text((100, 500), "\n".join(lines), font=font, fill="#ffffff", spacing=18,
                        stroke_width=1, stroke_fill="#141b2a")
    path = cache / f"alternative-{len(list(cache.glob('alternative-*.png')))}.png"
    image.save(path)
    return {"shot": shot, "path": str(path), "start": 0.0, "media_kind": "image",
            "source": {"kind": "generated typography", "title": title}}


def substitute(shot, root, cache, report):
    fallback = shot.get("fallback") or {}
    try:
        chosen = alt_visual(shot, root, cache)
    except (OSError, SourceError, ValueError) as error:
        if not (fallback.get("path") and fallback.get("title")):
            raise
        report["fallback_rejection"] = str(error)
        chosen = alt_visual(shot, root, cache, title_only=True)
    report["alternative_prompt"] = fallback.get("prompt", shot["visual"])
    if chosen["source"].get("origin") == "generated":
        chosen["label"] = fallback.get("screen_label", "Illustration")
    return chosen


def produce(options):
    from edit import ClipError, dependencies, render

    plan = read_json(options.plan)
    validate_plan(plan, duration_of(options.voice))
    missing = dependencies()
    if missing:
        raise ValueError(f"Install rendering dependencies: {', '.join(missing)}")
    if options.output.suffix.lower() != ".mp4" or options.output.resolve() == options.voice.resolve():
        raise ValueError("Output must be an .mp4 path distinct from the narration")
    root = options.plan.resolve().parent
    for shot in plan["shots"]:
        shot["queries"] = query_variants(shot)
        effect = shot.get("sfx")
        if isinstance(effect, str):
            shot["sfx"] = str((root / effect).resolve())
        elif isinstance(effect, dict):
            shot["sfx"] = {**effect, "path": str((root / effect["path"]).resolve())}
    candidates = []
    if options.sources:
        for record in read_json(options.sources):
            candidates.append(absolute_paths(record, options.sources.resolve().parent))
    analyzer, status = load_analyzer(options.model_dir)
    project = {"format": CROP, "analysis": status, "shots": []}
    options.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="shorts-media-") as directory:
        cache = Path(directory)
        selections = []
        used = []
        for shot in plan["shots"]:
            chosen, report = find_visual(shot, plan["context"], candidates, analyzer, cache, options, used)
            if chosen is None:
                chosen = substitute(shot, root, cache, report)
            else:
                selected = chosen["source"]
                used.append((selected["id"], selected["source_in"], selected["source_out"]))
            report["selected"] = chosen["source"]
            project["shots"].append(report)
            selections.append(chosen)
            print(f"{shot['id']}: {chosen['source']['title']}", flush=True)
        by_id = {selection["shot"]["id"]: index for index, selection in enumerate(selections)}
        while True:
            try:
                project["render"] = render(
                    options.voice.resolve(), selections, options.output.resolve(), cache,
                    captions=plan.get("captions", []), srt_captions=plan.get("subtitles"),
                )
                for track, selection in zip(project["render"]["shots"], selections):
                    track["shot"] = selection["shot"]["id"]
                    del track["file"]
                break
            except ClipError as error:
                index = by_id.get(error.shot_id)
                if index is None:
                    raise
                report = project["shots"][index]
                selection = selections[index]
                if selection["source"]["kind"] == "provided fallback" and plan["shots"][index].get("fallback", {}).get("title"):
                    replacement = alt_visual(plan["shots"][index], root, cache, title_only=True)
                elif selection["source"].get("id"):
                    replacement = substitute(plan["shots"][index], root, cache, report)
                else:
                    raise
                report["render_rejection"] = str(error).replace(str(cache), "<temporary cache>")
                selections[index] = replacement
                report["selected"] = selections[index]["source"]
                print(f"{error.shot_id}: using fallback after a clip render failure", flush=True)
    write_json(options.output.with_suffix(".sources.json"), project)


def load_analyzer(model_dir):
    try:
        from moments import Analyzer

        return Analyzer(model_dir=model_dir), "CLIP ViT-B/32 ONNX"
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        return None, f"Unavailable: {error}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    doctor = modes.add_parser("doctor", help="Check executables and the local vision model")
    doctor.add_argument("--model-dir", type=Path)
    setup = modes.add_parser("setup-model", help="Download the free local model into a project-owned directory")
    setup.add_argument("model_dir", type=Path)
    setup.add_argument("--seconds", type=float, default=600)
    plan = modes.add_parser("prepare", help="Bind contextual shot directions to narration cues")
    plan.add_argument("--brief", type=Path, required=True)
    plan.add_argument("--srt", type=Path, required=True)
    plan.add_argument("--accents", type=Path, help="Optional word/group timing JSON for burned captions")
    plan.add_argument("--voice", type=Path, required=True)
    plan.add_argument("--output", type=Path, required=True)
    run = modes.add_parser("run", help="Discover, select and render")
    for name in ("plan", "voice", "output"):
        run.add_argument(f"--{name}", type=Path, required=True)
    for name in ("sources", "model-dir", "preview-dir"):
        run.add_argument(f"--{name}", type=Path)
    run.add_argument("--offline", action="store_true", help="Search supplied candidates only")
    run.add_argument("--seconds-per-shot", type=float, default=50)
    run.add_argument("--max-mib", type=int, default=160)
    run.add_argument("--cache-mib", type=int, default=768)
    run.add_argument("--candidates", type=int, default=4)
    options = parser.parse_args()
    missing = [program for program in ("ffmpeg", "ffprobe") if not shutil.which(program)]
    try:
        if options.command == "doctor":
            from edit import dependencies

            missing = dependencies()
            _, status = load_analyzer(options.model_dir)
            print(json.dumps({"missing_executables": missing, "analysis": status,
                              "watermark_ocr": bool(shutil.which("tesseract"))}, ensure_ascii=False))
            return int(bool(missing) or status.startswith("Unavailable:"))
        if options.command == "setup-model":
            from moments import fetch_model

            fetch_model(options.model_dir, time.monotonic() + options.seconds)
            return 0
        if missing:
            raise ValueError(f"Install required programs: {', '.join(missing)}")
        if options.command == "prepare":
            duration = duration_of(options.voice)
            brief = read_json(options.brief)
            output = prepare(brief, read_srt(options.srt),
                             read_json(options.accents) if options.accents else None, duration)
            validate_plan(output, duration)
            write_json(options.output, output)
        else:
            if min(options.seconds_per_shot, options.max_mib, options.cache_mib, options.candidates) <= 0:
                raise ValueError("Search and download limits must be positive")
            produce(options)
    except (ImportError, OSError, ValueError, RuntimeError, KeyError, subprocess.SubprocessError) as error:
        print(f"footage: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
