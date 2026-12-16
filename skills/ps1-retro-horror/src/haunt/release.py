"""Bounded scene mix, sample-clock assembly, verified release; no network and no paid path."""

import os, time, wave, json, subprocess, tempfile
from pathlib import Path
import numpy as np
from .project import validate
from .voice import prepare, subtitle
from .sound import RATE, SPF, score
from .render import video, checksum, atomic, require_tools, json_key
from .qa import scan, evidence


def join(chunks, wav, out, tmp):
    # The concat demuxer rounds segment lengths to microseconds. Restore the exact
    # 90 kHz clock from the access-unit index; -bf 0 is an invariant of encode_cmd.
    listing = tmp / "cuts.ffconcat"
    lines = ["ffconcat version 1.0"]
    for chunk in chunks:
        q = chunk.resolve().as_posix()
        if "\n" in q or "\r" in q:
            raise ValueError("Newline in cache path")
        lines.append("file '" + q.replace("'", "'\\''") + "'")
    listing.write_text("\n".join(lines) + "\n", "utf8")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-xerror",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-protocol_whitelist",
            "file",
            "-i",
            str(listing),
            "-i",
            str(wav),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-video_track_timescale",
            "90000",
            "-bsf:v",
            "setts=pts=N*3000:dts=N*3000:duration=3000",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(out),
        ],
        check=True,
    )


def mix(data, scenes, root, cache, destination):
    envelopes = {}
    captions = []
    sessions = []
    count = 0
    with wave.open(str(destination), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(RATE)
        for sc in scenes:
            speech, tracks, envelopes[sc["id"]], notes = prepare(sc, root, cache)
            pcm, events = score(sc, sc.get("seed", data.get("seed", 81)), speech, tracks)
            if len(pcm) != sc["frames"] * SPF or not np.isfinite(pcm).all() or abs(pcm).max() > 1:
                raise ValueError("Invalid or over-range master")
            for cue in notes:
                a, b = (round(cue[k] * RATE) for k in ("start", "end"))
                if np.max(abs(pcm[a:b])) < 0.001:
                    raise ValueError("Voice missing from mix")
                captions.append(
                    {**cue, "start": cue["start"] + count / 30, "end": cue["end"] + count / 30}
                )
            sessions.append(
                dict(
                    scene=sc["id"],
                    events=events,
                    lines=notes,
                    frames=sc["frames"],
                    peak=round(float(abs(pcm).max()), 4),
                )
            )
            out.writeframesraw(np.round(pcm * 32767.0).astype("<i2").tobytes())
            count += sc["frames"]
            del pcm, speech, tracks
    return envelopes, captions, sessions


def deliver(
    data,
    root,
    destination,
    cache,
    clips=None,
    draft=False,
    threads=2,
    chunk_seconds=5,
    replace=False,
    strict=False,
    logger=print,
    custom=None,
    signature=None,
):
    validate(data)
    if not 1 <= threads <= 128 or not 0.1 <= chunk_seconds <= 180:
        raise ValueError("threads 1..128; chunk seconds .1..180")
    require_tools()
    out = Path(destination).resolve()
    cache = Path(cache).resolve()
    root = Path(root).resolve()
    if out.suffix.lower() != ".mp4":
        raise ValueError("Use an .mp4 output")
    scenes = [sc for sc in data["scenes"] if not clips or sc["id"] in clips]
    if not scenes or clips and set(clips) - {s["id"] for s in scenes}:
        raise ValueError("Check --scene IDs")
    log = out.with_suffix(".qa.json")
    srt = out.with_suffix(".srt")
    if not replace and any(p.exists() for p in (out, log, srt)):
        raise FileExistsError("Choose a new release name or use --replace for your own outputs")
    if srt.exists() and not any(sc.get("voice") for sc in scenes):
        raise ValueError("Choose another name: previous subtitles would become stale")
    out.parent.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    with tempfile.TemporaryDirectory(prefix="film-", dir=out.parent) as temp:
        tmp = Path(temp)
        wav = tmp / "master.wav"
        mp4 = tmp / "delivery.mp4"
        env, subs, sessions = mix(data, scenes, root, cache, wav)
        chunks, stats = video(
            data, cache, clips, draft, threads, chunk_seconds, env, logger, custom, signature
        )
        marks = evidence(chunks, scenes)
        e = sum(sum(sc["issues"].values()) for sc in marks)
        if e and strict:
            raise ValueError("Resolve geometry flags: " + str([x["first"] for x in marks]))
        join(chunks, wav, mp4, tmp)
        total = 0
        fades = []
        for sc in scenes:
            fades.extend((a + total, b + total) for a, b in sc.get("black_ranges", []))
            total += sc["frames"]
        verified = scan(mp4, total, stats["output"], fades)
        if verified["warnings"] and strict:
            raise ValueError(str(verified["warnings"]))
        duration = round(time.perf_counter() - start, 3)
        info = dict(
            title=data.get("title", ""),
            project=json_key(data),
            sha256=checksum(mp4),
            segments=len(chunks),
            seconds_total=duration,
            render=stats,
            decoded=verified,
            geometry=marks,
            audio=sessions,
        )
        if subs:
            (tmp / "words.srt").write_text(subtitle(subs), "utf8")
            (tmp / "words.srt").replace(srt)
        mp4.replace(out)
        atomic(log, info)
    return info
