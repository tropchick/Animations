"""Frame-aligned portrait assembly for Original Shorts."""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import textwrap

WIDTH, HEIGHT = 1080, 1920
TARGET_ASPECT = WIDTH / HEIGHT


class EditError(RuntimeError):
    """The edit could not be assembled from the given timeline and files."""


class ClipError(EditError):
    """One selected visual failed; the caller can try its shot's fallback."""

    def __init__(self, shot_id, detail):
        self.shot_id = shot_id
        super().__init__(f"Shot {shot_id}: {detail}")


def _run(args, *, cwd=None, timeout=180):
    try:
        return subprocess.run(
            list(map(str, args)), cwd=cwd, timeout=timeout, check=True,
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ).stdout
    except subprocess.CalledProcessError as error:
        raise EditError(error.stderr.strip()[-1800:] or str(error)) from error
    except (OSError, subprocess.TimeoutExpired) as error:
        raise EditError(str(error)) from error


def dependencies(burn_captions=True):
    """List missing mandatory render tools for the requested options."""
    missing = [command for command in ("ffmpeg", "ffprobe") if not shutil.which(command)]
    if "ffmpeg" in missing:
        return missing
    encoders = _run(["ffmpeg", "-hide_banner", "-encoders"], timeout=10)
    if not re.search(r"^\s*\S+\s+libx264\s", encoders, flags=re.MULTILINE):
        missing.append("FFmpeg libx264 encoder")
    if not re.search(r"^\s*\S+\s+aac\s", encoders, flags=re.MULTILINE):
        missing.append("FFmpeg AAC encoder")
    if burn_captions:
        filters = _run(["ffmpeg", "-hide_banner", "-filters"], timeout=10)
        if not re.search(r"^\s*\S+\s+ass\s", filters, flags=re.MULTILINE):
            missing.append("FFmpeg compiled with libass")
    return missing


def _path(value):
    path = Path(value).resolve(strict=True)
    if not path.is_file():
        raise EditError(f"Expected a local media file: {path}")
    return path


def probe(path):
    """Read metadata for a local file, with network protocols disabled."""
    if Path(path).suffix.lower() in {".m3u8", ".m3u", ".ffconcat", ".mpd"}:
        raise EditError(f"Expected a media file, not a playlist: {path}")
    return json.loads(_run(
        ["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
         "-show_streams", "-show_format", "-of", "json", _path(path)],
        timeout=20,
    ))


def _stream(info, kind):
    for stream in info.get("streams", []):
        if stream.get("codec_type") == kind and not stream.get("disposition", {}).get("attached_pic"):
            return stream
    raise EditError(f"Could not find a {kind} stream")


def _duration(info, stream):
    for value in (stream.get("duration"), info.get("format", {}).get("duration")):
        try:
            duration = float(value)
        except (ValueError, TypeError):
            continue
        if math.isfinite(duration) and duration > 0:
            return duration
    return None


def audio_duration(path):
    """Return the narration duration when reported by FFprobe, in seconds."""
    info = probe(path)
    return _duration(info, _stream(info, "audio"))


def _unit_coords(value, length, label):
    if not isinstance(value, (tuple, list)) or len(value) != length:
        raise EditError(f"{label} must contain {length} normalized coordinates")
    values = tuple(float(part) for part in value)
    if not all(0 <= part <= 1 for part in values):
        raise EditError(f"{label} coordinates must be between zero and one")
    if length == 4 and (values[0] >= values[2] or values[1] >= values[3]):
        raise EditError(f"{label} must be [left, top, right, bottom]")
    return values


def _dimensions(stream):
    width, height = stream["width"], stream["height"]
    ratio = stream.get("sample_aspect_ratio") or "1:1"
    if re.fullmatch(r"[1-9]\d*:[1-9]\d*", ratio):
        num, den = map(int, ratio.split(":"))
        width *= num / den
    rotation = next(
        (side["rotation"] for side in stream.get("side_data_list", []) if "rotation" in side),
        0,
    )
    if abs(int(rotation)) % 180 == 90:
        width, height = height, width
    return width, height


def framing(stream, shot, selection):
    """Return the portrait fit mode and normalized crop center."""
    width, height = _dimensions(stream)
    aspect = width / height
    retained = min(aspect / TARGET_ASPECT, TARGET_ASPECT / aspect)
    fit = shot.get("fit", "auto")
    if fit not in {"auto", "crop", "contain"}:
        raise EditError(f"Unknown fit mode: {fit}")
    box = selection.get("subject_box") or shot.get("subject_box")
    focus = shot.get("focus") or selection.get("focus")
    if box is not None:
        box = _unit_coords(box, 4, "subject_box")
        if focus is None:
            focus = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    x, y = _unit_coords(focus, 2, "focus") if focus is not None else (.5, .5)
    crop_w, crop_h = (retained, 1) if aspect >= TARGET_ASPECT else (1, retained)
    if fit == "auto":
        suggested_fit = selection.get("crop_mode")
        if suggested_fit == "contain" and shot.get("focus") is None:
            fit = "contain"
        else:
            fit = "crop" if retained >= .75 or focus is not None else "contain"
    if fit == "crop" and box is not None:
        if box[2] - box[0] > crop_w or box[3] - box[1] > crop_h:
            return "contain", x, y
        x = min(max(x, box[2] - crop_w / 2), box[0] + crop_w / 2)
        y = min(max(y, box[3] - crop_h / 2), box[1] + crop_h / 2)
    return fit, x, y


def _video_filter(stream, shot, selection, fps, frames, photo):
    mode, x, y = framing(stream, shot, selection)
    # Normalize sample aspect ratio before either framing path.
    graph = "[0:v:0]scale='max(2,trunc(iw*sar/2)*2)':ih,setsar=1"
    if mode == "crop":
        graph += (
            f",crop='min(iw,trunc(ih*{TARGET_ASPECT:.9f}/2)*2)'"
            f":'min(ih,trunc(iw/{TARGET_ASPECT:.9f}/2)*2)'"
            f":'max(0,min(iw-ow,iw*{x:.6f}-ow/2))'"
            f":'max(0,min(ih-oh,ih*{y:.6f}-oh/2))'"
            f",scale={WIDTH}:{HEIGHT}[portrait];"
        )
    else:
        graph += (
            "[square];[square]split[foreground][background];"
            f"[foreground]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease"
            ":force_divisible_by=2[fit];"
            "[background]scale=270:480:force_original_aspect_ratio=increase:"
            "force_divisible_by=2,crop=270:480,boxblur=10:2,"
            f"scale={WIDTH}:{HEIGHT},eq=brightness=-0.13[blur];"
            "[blur][fit]overlay=(W-w)/2:(H-h)/2:shortest=1[portrait];"
        )
    duration = frames / fps
    padding = duration if photo else 2 / fps
    filters = [
        f"fps={fps}", f"tpad=stop_mode=clone:stop_duration={padding:.6f}",
        f"trim=end_frame={frames}", "setpts=PTS-STARTPTS",
    ]
    motion = shot.get("motion", "none")
    if motion not in {"none", "zoom_in", "zoom_out", "pan_left", "pan_right"}:
        raise EditError(f"Unknown camera motion: {motion}")
    box = selection.get("subject_box") or shot.get("subject_box")
    # Keep an explicit subject box and a contained wide shot fully visible.
    if mode == "crop" and box is None and motion != "none":
        progress = f"on/{max(1, frames-1)}"
        zoom = {"zoom_in": f"1+0.07*{progress}", "zoom_out": f"1.07-0.07*{progress}"}.get(motion, "1.07")
        position = {
            "pan_left": f"(iw-iw/zoom)*(0.65-0.30*{progress})",
            "pan_right": f"(iw-iw/zoom)*(0.35+0.30*{progress})",
        }.get(motion, "(iw-iw/zoom)/2")
        filters.append(
            f"zoompan=z='{zoom}':x='{position}':y='(ih-ih/zoom)/2':d=1:s={WIDTH}x{HEIGHT}:fps={fps}"
        )
    transition = shot.get("transition", "cut")
    if transition not in {"cut", "fade_in", "fade_out", "dip"}:
        raise EditError(f"Unknown transition: {transition}")
    fade = min(round(fps * .12), frames // 4)
    if fade and transition in {"fade_in", "dip"}:
        filters.append(f"fade=t=in:s=0:n={fade}")
    if fade and transition in {"fade_out", "dip"}:
        filters.append(f"fade=t=out:s={frames-fade-1}:n={fade}")
    if shot.get("highlight") is not None:
        left, top, right, bottom = _unit_coords(shot["highlight"], 4, "highlight")
        filters.append(
            f"drawbox=x={int(left*WIDTH)}:y={int(top*HEIGHT)}:"
            f"w={int((right-left)*WIDTH)}:h={int((bottom-top)*HEIGHT)}:"
            "color=0xE2FC62@0.95:t=6"
        )
    return mode, graph + "[portrait]" + ",".join(filters) + ",setsar=1,format=yuv420p[v]"


def _input(path):
    return ["-protocol_whitelist", "file,pipe", "-i", path]


def _ffmpeg(args, cwd, timeout=180):
    return _run(
        ["ffmpeg", "-v", "error", "-nostdin", "-y", "-threads", "2",
         "-filter_threads", "1", "-filter_complex_threads", "1", *args],
        cwd=cwd, timeout=timeout,
    )


def _segments(selections, folder, fps):
    timeline = []
    previous_end = 0
    for index, selection in enumerate(selections):
        shot = selection["shot"]
        shot_id = shot.get("id", index + 1)
        start, stop = (round(float(shot[key]) * fps) for key in ("start", "end"))
        if start != previous_end or stop <= start:
            raise EditError(f"Shots must be contiguous, in order, and at least one frame long (shot {index+1})")
        frames = stop - start
        previous_end = stop
        photo = selection["media_kind"] == "image"
        if not photo and selection["media_kind"] != "video":
            raise EditError(f"Unknown media kind: {selection['media_kind']}")
        try:
            path = _path(selection["path"])
            info = probe(path)
            stream = _stream(info, "video")
        except (EditError, OSError, ValueError) as error:
            raise ClipError(shot_id, error) from error
        source_start = float(selection.get("start", 0))
        source_end = float(selection.get("end", source_start + frames / fps))
        runtime = _duration(info, stream)
        if not photo:
            if not (math.isfinite(source_start) and math.isfinite(source_end) and 0 <= source_start < source_end):
                raise ClipError(shot_id, f"Invalid source time interval: {path}")
            if source_end - source_start + 1 / fps < frames / fps:
                raise ClipError(shot_id, f"Source interval is shorter than its shot: {path}")
            if runtime is not None and source_end > runtime + 1 / fps:
                raise ClipError(shot_id, f"Source interval exceeds duration: {path}")
        mode, graph = _video_filter(stream, shot, selection, fps, frames, photo)
        seek = [] if photo else ["-ss", f"{source_start:.6f}", "-t", f"{min(source_end-source_start, frames/fps+1/fps):.6f}"]
        name = f"shot-{index:04d}.mp4"
        try:
            _ffmpeg(
                [*seek, *_input(path), "-filter_complex", graph, "-map", "[v]", "-an",
                 "-frames:v", frames, "-c:v", "libx264", "-threads", 2, "-preset",
                 "ultrafast", "-crf", 18, "-r", fps, name],
                cwd=folder, timeout=max(30, min(180, 15 + frames / fps * 5)),
            )
            clip = _stream(probe(folder / name), "video")
        except EditError as error:
            if "no space left" in str(error).lower() or "unknown encoder" in str(error).lower():
                raise
            raise ClipError(shot_id, error) from error
        if int(clip.get("nb_frames", "0")) != frames:
            raise ClipError(shot_id, f"Source yielded fewer frames than planned: {path}")
        width, height = _dimensions(stream)
        lower_edge = HEIGHT / 2 + WIDTH * height / width / 2
        # Put captions just below landscape footage when the portrait padding is
        # tall enough, keeping the visible action clear of the caption block.
        caption_y = round(lower_edge + 142) if mode == "contain" and lower_edge <= 1300 else 1110
        timeline.append({"file": name, "frames": frames, "fit": mode, "caption_y": caption_y})
    (folder / "concat.txt").write_text(
        "".join(f"file '{item['file']}'\n" for item in timeline), encoding="utf-8"
    )
    return timeline, previous_end


def _timestamp(seconds, ass=False):
    base = 100 if ass else 1000
    whole, frac = divmod(round(seconds * base), base)
    hours, seconds = divmod(whole, 3600)
    minutes, seconds = divmod(seconds, 60)
    if ass:
        return f"{hours}:{minutes:02}:{seconds:02}.{frac:02}"
    return f"{hours:02}:{minutes:02}:{seconds:02},{frac:03}"


def _safe_ass(text):
    return text.translate(str.maketrans({"\\": "＼", "{": "｛", "}": "｝"}))


ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Captions,DejaVu Sans Condensed,70,&H00FFFFFF,&H00FFFFFF,&H00101010,&H66000000,-1,0,0,0,100,100,0,0,1,7,2,5,50,50,30,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _captions(items, end, folder, *, labels=None, srt_items=None, positions=()):
    if not items and not labels and not srt_items:
        return None, None
    ass_entries, srt_entries = [], []
    def captions(source):
        for cue in sorted(source, key=lambda value: float(value["start"])):
            start, stop = max(0, float(cue["start"])), min(end, float(cue["end"]))
            text = " ".join(str(cue["text"]).split())
            if text and stop-start >= .02:
                yield start, stop, text, cue

    for start, stop, text, cue in captions(items or []):
        wrapped = textwrap.wrap(text, width=25, break_long_words=False, break_on_hyphens=False)
        accent = cue.get("accent")
        excerpt = r"\N".join(_safe_ass(line) for line in wrapped)
        if accent is True:
            excerpt = r"{\c&H0062FCE2&}" + excerpt
        elif accent:
            words = accent if isinstance(accent, (tuple, list)) else [accent]
            terms = sorted({_safe_ass(str(word)).strip() for word in words} - {""}, key=len, reverse=True)
            if terms:
                pattern = "|".join(re.escape(term) for term in terms)
                excerpt = re.sub(
                    rf"(?<!\w)(?:{pattern})(?!\w)",
                    lambda result: r"{\c&H0062FCE2&}" + result[0] + r"{\c&H00FFFFFF&}",
                    excerpt, flags=re.IGNORECASE,
                )
        longest = max(map(len, wrapped))
        size = min(78, round(1860 / max(24, longest)))
        if len(wrapped) > 2:
            size = min(size, 58)
        y = max((y for first, last, y in positions if first < stop and last > start), default=1110)
        position = rf"{{\pos(520,{y})\fs{size}}}"
        ass_entries.append(
            f"Dialogue: 1,{_timestamp(start,True)},{_timestamp(stop,True)},Captions,,0,0,0,,{position}{excerpt}"
        )
    for start, stop, text, cue in captions(labels or []):
        excerpt = _safe_ass(text[:80])
        position = r"{\an7\pos(76,154)\fs30\bord4\shad0}"
        ass_entries.append(
            f"Dialogue: 0,{_timestamp(start,True)},{_timestamp(stop,True)},Captions,,0,0,0,,{position}{excerpt}"
        )
    for start, stop, text, cue in captions(srt_items if srt_items is not None else items or []):
        wrapped = textwrap.fill(text, width=42, break_long_words=False, break_on_hyphens=False)
        srt_entries.append(
            f"{len(srt_entries)+1}\n{_timestamp(start)} --> {_timestamp(stop)}\n{wrapped}"
        )
    ass = folder / "captions.ass" if ass_entries else None
    srt = folder / "captions.srt" if srt_entries else None
    if ass:
        ass.write_text(ASS_HEADER + "\n".join(ass_entries) + "\n", encoding="utf-8")
    if srt:
        srt.write_text("\n\n".join(srt_entries) + "\n", encoding="utf-8")
    return ass, srt


def _audio_filter(narration, selections, end):
    inputs = _input(narration)
    filters = [
        f"[1:a:0]aresample=48000,apad,atrim=duration={end:.6f},asetpts=PTS-STARTPTS[voice]"
    ]
    tracks = ["[voice]"]
    for selection in selections:
        shot = selection["shot"]
        effect = shot.get("sfx")
        if not effect:
            continue
        info = effect if isinstance(effect, dict) else {"path": effect}
        path = _path(info["path"])
        offset = float(info.get("offset", 0))
        gain = float(info.get("gain_db", -14))
        duration = float(shot["end"]) - float(shot["start"]) - offset
        if not (0 <= offset and duration > 0 and -48 <= gain <= -6):
            raise EditError(f"Invalid SFX offset or gain: {path}")
        delay = round((float(shot["start"]) + offset) * 1000)
        index = 1 + len(tracks)
        track = f"[fx{index}]"
        inputs.extend(_input(path))
        filters.append(
            f"[{index}:a:0]aresample=48000,atrim=duration={duration:.6f},"
            f"asetpts=PTS-STARTPTS,volume={gain:.2f}dB,adelay={delay}:all=1{track}"
        )
        tracks.append(track)
    filters.append(
        "".join(tracks) + f"amix=inputs={len(tracks)}:duration=first:normalize=0,"
        "alimiter=limit=0.92:level=false:latency=true[audio]"
    )
    return inputs, ";".join(filters)


def render(audio, selections, output, scratch, captions=None, fps=30, *, srt_captions=None):
    """Compose approved clips, burn captions and verify duration and dimensions."""
    if not isinstance(fps, int) or not 1 <= fps <= 60:
        raise EditError("fps must be an integer from 1 to 60")
    if not selections:
        raise EditError("The timeline is empty")
    labels = [
        {"start": sel["shot"]["start"], "end": sel["shot"]["end"], "text": sel["label"]}
        for sel in selections if sel.get("label")
    ]
    missing = dependencies(bool(captions or labels))
    if missing:
        raise EditError("Missing rendering dependencies: " + ", ".join(missing))
    output = Path(output).resolve()
    if output.suffix.lower() != ".mp4":
        raise EditError("Output must have an .mp4 extension")
    narration = _path(audio)
    recording_duration = audio_duration(narration)
    end = round(float(selections[-1]["shot"]["end"]) * fps) / fps
    if recording_duration is not None and abs(recording_duration - end) > max(0.10, 1 / fps):
        raise EditError(
            f"Timeline ends at {end:.3f}s but narration is {recording_duration:.3f}s. "
            "Use the narration duration for the last shot's end."
        )

    scratch = Path(scratch).resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="edit-", dir=scratch) as work_dir, \
         tempfile.TemporaryDirectory(prefix=".edit-", dir=output.parent) as stage_dir:
        folder = Path(work_dir)
        staged = Path(stage_dir) / output.name
        timeline, frames = _segments(selections, folder, fps)
        positions = [(selection["shot"]["start"], selection["shot"]["end"], item["caption_y"])
                     for selection, item in zip(selections, timeline)]
        ass, srt = _captions(captions, end, folder, labels=labels, srt_items=srt_captions, positions=positions)
        speech_inputs, audio_graph = _audio_filter(narration, selections, end)
        video_args = (
            ["-vf", f"ass={ass.name}", "-c:v", "libx264", "-threads", 2, "-preset", "superfast", "-crf", 20]
            if ass else ["-c:v", "copy"]
        )
        _ffmpeg(
            ["-f", "concat", "-safe", 1, *_input("concat.txt"), *speech_inputs,
             "-filter_complex", audio_graph, "-map", "0:v:0", "-map", "[audio]",
             "-t", f"{end:.6f}", *video_args, "-c:a", "aac", "-b:a", "160k",
             "-ac", 2, "-movflags", "+faststart", staged],
            cwd=folder, timeout=max(90, min(600, 30 + end * 7)),
        )
        info = probe(staged)
        video, voice = _stream(info, "video"), _stream(info, "audio")
        audio_end = _duration(info, voice)
        if ((video["width"], video["height"]) != (WIDTH, HEIGHT)
                or int(video.get("nb_frames", "0")) != frames
                or audio_end is None or abs(audio_end - end) > 1 / fps):
            raise EditError("Output verification failed: expected 1080x1920, planned frames and synchronized audio")

        if srt:
            sidecar = staged.with_suffix(".srt")
            shutil.copyfile(srt, sidecar)
            os.replace(sidecar, output.with_suffix(".srt"))
        os.replace(staged, output)
    return {"path": output, "duration": end, "frames": frames, "shots": timeline}
