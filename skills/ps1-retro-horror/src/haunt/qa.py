"""Inspect both the authored geometry AND the decoded deliverable. These are complementary."""

from collections import Counter
from fractions import Fraction
from pathlib import Path
import math, json, subprocess, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from .render import ffprobe


def evidence(chunks, scenes):
    """Streaming review of sidecars. 'test' markers are centre points, not occlusion queries."""
    results = []
    segment = iter(chunks)
    for sc in scenes:
        n = 0
        counts = Counter()
        examples = {}
        beats = {}
        prev = {}
        max_error = 0.0
        slip = 0.0
        wanted = sc.get("checkpoints", [])
        while n < sc["frames"]:
            path = next(segment)
            meta = json.loads(path.with_suffix(".json").read_text("utf8"))
            for row in meta["audit"]:
                if row["n"] != n:
                    raise ValueError("Gap or duplicate in " + sc["id"])
                notes = row["warnings"]
                shot = beats.setdefault(
                    row["shot"], dict(frames=0, min_luma=255, max_luma=0, motion=0)
                )
                shot["frames"] += 1
                shot["min_luma"] = min(shot["min_luma"], row["mean"])
                shot["max_luma"] = max(shot["max_luma"], row["mean"])
                shot["motion"] = round(max(shot["motion"], row["changed"] or 0), 3)
                for who, cur in row["focus"].items():
                    max_error = max(max_error, cur.get("reach", 0.0))
                    if "feet" in cur and who in prev and "feet" in prev[who]:
                        for j in (0, 1):
                            if cur["plant"][j] and prev[who]["plant"][j]:
                                d = math.dist(cur["feet"][j], prev[who]["feet"][j])
                                slip = max(slip, d)
                                if d > 0.003:
                                    notes.append(f"{who}: planted foot moved >3 mm")
                for gate in wanted:
                    if gate["at"] != n:
                        continue
                    p = row["focus"].get(gate["id"], {}).get(gate.get("mark", "head"))
                    lo = gate.get("margin", 0.02)
                    if not p or not (lo <= p[0] <= 1 - lo and lo <= p[1] <= 1 - lo):
                        raise ValueError(f"{sc['id']}:{n} {gate['id']} misses frame margin")
                for note in notes:
                    key = note.split(" by ")[0]
                    counts[key] += 1
                    examples.setdefault(key, n)
                prev = row["focus"]
                n += 1
        if n != sc["frames"] or any(not 0 <= g["at"] < n for g in wanted):
            raise ValueError("Check required frames")
        results.append(
            dict(
                id=sc["id"],
                frames=n,
                shots=beats,
                issues=dict(counts),
                first=examples,
                max_reach_mm=round(max_error * 1000, 3),
                max_plant_shift_mm=round(slip * 1000, 3),
                checkpoints=len(wanted),
            )
        )
    if next(segment, None) is not None:
        raise ValueError("Extra scene data")
    return results


def loudness(path):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-xerror",
        "-v",
        "info",
        "-i",
        str(path),
        "-map",
        "0:a:0",
        "-af",
        "ebur128=peak=true:framelog=verbose",
        "-vn",
        "-f",
        "null",
        "-",
    ]
    log = subprocess.run(cmd, check=True, stderr=subprocess.PIPE, text=True).stderr

    def met(pattern):
        vals = re.findall(pattern, log)
        return float(vals[-1]) if vals and "inf" not in vals[-1] else None

    return {"lufs": met(r"\bI:\s*(-?[\d.]+)\s*LUFS"), "dbtp": met(r"Peak:\s*(-?[\d.]+)\s*dBFS")}


def scan(path, count=None, size=None, planned=()):
    """Actually decode every video frame and every audio sample, including after the last cut."""
    path = Path(path).resolve()
    meta = ffprobe(path)
    vids = [x for x in meta["streams"] if x["codec_type"] == "video"]
    tracks = [x for x in meta["streams"] if x["codec_type"] == "audio"]
    if len(vids) != 1 or len(tracks) != 1:
        raise ValueError("One video plus one final stereo track required")
    v, a = vids[0], tracks[0]
    W, H = v["width"], v["height"]
    if (size and tuple(size) != (W, H)) or (W, H) not in (
        (1920, 1080),
        (1080, 1920),
        (360, 640),
        (640, 360),
    ):
        raise ValueError("Unexpected master dimensions")
    if (
        Fraction(v["avg_frame_rate"]) != 30
        or Fraction(v["r_frame_rate"]) != 30
        or v["pix_fmt"] != "yuv420p"
        or v["codec_name"] != "h264"
    ):
        raise ValueError("Expected CFR H.264, 30 fps, yuv420p")
    if a["codec_name"] != "aac" or int(a["sample_rate"]) != 48000 or int(a["channels"]) != 2:
        raise ValueError("Expected stereo AAC, 48 kHz")
    count = count or int(v["nb_frames"])
    if int(v["nb_frames"]) != count or abs(float(v["duration"]) - count / 30) > 0.001:
        raise ValueError("Master lost or gained frames")
    if abs(float(a["duration"]) - count / 30) > 0.025 or any(
        abs(float(x.get("start_time", "0"))) > 0.003 for x in (a, v)
    ):
        raise ValueError("Timeline offset or A/V duration mismatch")
    cw, ch = (112, 63) if W > H else (63, 112)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-xerror",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-an",
        "-vf",
        f"scale={cw}:{ch}:flags=area,format=gray",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "gray",
        "pipe:1",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = 0
    black = 0
    unplanned = 0
    max_still = 0
    still = 0
    prev = None
    luma = [255, 0]
    cuts = []
    warn = []
    expected = {i for a, b in planned for i in range(a, b)}
    try:
        while True:
            buf = proc.stdout.read(cw * ch)
            if not buf:
                break
            if len(buf) != cw * ch:
                raise ValueError("Decode truncated")
            x = np.frombuffer(buf, np.uint8).astype("f4")
            if x.max() < 9:
                black += 1
                if n not in expected:
                    unplanned += 1
            if prev is not None:
                delta = float(np.mean(abs(x - prev)))
                if delta > 28 and len(cuts) < 60:
                    cuts.append(n)
                still = still + 1 if delta < 0.115 else 0
                max_still = max(max_still, still)
            prev = x
            luma = [min(luma[0], float(x.mean())), max(luma[1], float(x.mean()))]
            n += 1
        if proc.wait() != 0 or n != count:
            raise ValueError(f"Corrupt video: decoded {n} of {count}")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        proc.stdout.close()
    meters = loudness(path)
    if meters["dbtp"] is not None and meters["dbtp"] >= 0:
        warn.append("Clipping risk in AAC")
    if unplanned:
        warn.append("Review dark frames")
    if max_still > 24:
        warn.append("Review still holds")
    if meters["lufs"] is None or meters["lufs"] <= -68:
        warn.append("Silent audio")
    return dict(
        frames=n,
        seconds=round(n / 30, 4),
        format=f"{W}x{H} H.264 30/1 + AAC stereo 48000",
        audio_seconds=float(a["duration"]),
        luma=[round(x, 2) for x in luma],
        black_frames=black,
        unplanned_black=unplanned,
        longest_still=max_still,
        large_changes=cuts,
        meters=meters,
        warnings=warn,
        bytes=path.stat().st_size,
    )


def sheet(path, dest, indices=None, columns=3, cell=360, labels=True):
    path = Path(path).resolve()
    meta = next(x for x in ffprobe(path)["streams"] if x["codec_type"] == "video")
    count = int(meta["nb_frames"])
    if indices is None:
        indices = [int(i) for i in np.linspace(0, count - 1, min(count, 15))]
    indices = sorted(set(indices))
    if not indices or indices[0] < 0 or indices[-1] >= count or len(indices) > 120:
        raise ValueError("Select 1–120 in-range frames")
    w = cell
    h = round(w * meta["height"] / meta["width"])
    rows = math.ceil(len(indices) / columns)
    if w * columns * h * rows > 90_000_000:
        raise ValueError("Reduce contact sheet size")
    inset = 5
    band = 22 if labels else 0
    im = Image.new(
        "RGB", (columns * (w + inset) + inset, rows * (h + band + inset) + inset), "#0a1112"
    )
    draw = ImageDraw.Draw(im)
    font = ImageFont.load_default(size=13)
    expr = "+".join(f"eq(n\\,{i})" for i in indices)
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-an",
        "-vf",
        f"select={expr},scale={w}:{h}:flags=lanczos",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "pipe:1",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    try:
        for i, k in enumerate(indices):
            buf = proc.stdout.read(w * h * 3)
            if len(buf) != w * h * 3:
                raise ValueError("Could not decode contact sheet")
            tile = Image.frombytes("RGB", (w, h), buf)
            x = inset + (i % columns) * (w + inset)
            y = inset + (i // columns) * (h + band + inset)
            im.paste(tile, (x, y))
            if labels:
                draw.text(
                    (x + 4, y + h + 3),
                    f"{k//1800:02}:{k//30%60:02}.{k%30:02}   /   {k:05}",
                    fill="#b5caba",
                    font=font,
                )
        if proc.wait():
            raise ValueError("Sheet encoding failed")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        proc.stdout.close()
    im.save(dest, quality=92, subsampling=0)
