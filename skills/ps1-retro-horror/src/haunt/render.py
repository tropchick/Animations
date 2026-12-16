"""Frame → raw RGB → independently decodable, verified H.264 scene chunks.
No frame directory and no dependence on previous frames. Every cache hit is authenticated by SHA-256.
"""

import os, json, hashlib, time, subprocess, shutil, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import ROOT, VERSION
from .math3 import v, lens, project, length, hitbox
from .gl import Painter
from .project import Stage


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checksum(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as src:
        for buf in iter(lambda: src.read(1024 * 1024), b""):
            h.update(buf)
    return h.hexdigest()


def json_key(data):
    return digest(
        json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    )


def atomic(path, data):
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=lambda a: a.tolist()), "utf-8"
    )
    tmp.replace(path)


def version():
    return json_key(
        [
            (x.name, checksum(x))
            for x in sorted(
                [
                    *(ROOT / "shaders").glob("*.*"),
                    *(
                        p
                        for p in (ROOT / "src/haunt").glob("*.py")
                        if p.stem
                        not in ("voice", "sound", "lumean", "qa", "release", "text", "cli")
                    ),
                ]
            )
        ]
    )


def ffprobe(path, frames=False):
    return json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                *(["-count_frames"] if frames else []),
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(path),
            ]
        )
    )


def require_tools():
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError("Install FFmpeg with " + tool + " and libx264 on PATH")
    if "libx264 " not in subprocess.check_output(
        ["ffmpeg", "-hide_banner", "-encoders"], text=True
    ):
        raise RuntimeError("Need FFmpeg with libx264")


def sizes(data, draft=False):
    native = tuple(data.get("internal", [640, 360])) if not draft else (320, 180)
    final = (1920, 1080) if not draft else (640, 360)
    if data["aspect"] == "9:16":
        return native[::-1], final[::-1]
    return native, final


def encode_cmd(target, raw, out, draft, threads):
    return [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{raw[0]}x{raw[1]}",
        "-r",
        "30",
        "-i",
        "pipe:0",
        "-an",
        "-vf",
        f"scale={out[0]}:{out[1]}:flags=neighbor:out_color_matrix=bt709,setsar=1,format=yuv420p",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast" if draft else "fast",
        "-threads",
        str(threads),
        "-bf",
        "0",
        "-g",
        "60",
        "-crf",
        "22" if draft else "19",
        "-maxrate",
        "16M",
        "-bufsize",
        "24M",
        "-video_track_timescale",
        "90000",
        "-movflags",
        "+faststart",
        str(target),
    ]


def inspect_frame(scene, n, fr, img, prior):
    if not np.isfinite(np.r_[fr.eye, fr.aim, fr.fov, fr.roll]).all():
        raise ValueError(f"Bad camera at {n}")
    vp = lens(v(fr.eye), v(fr.aim), fr.fov, img.shape[1] / img.shape[0], fr.roll)
    observed = {}
    warning = []
    bodies = []
    for name, q in fr.marks.items():
        obs = {}
        for tag in ("head", "chest", "grip", "centre", "handle"):
            if tag in q:
                obs[tag] = project(vp, v(q[tag]))
        if "errors" in q:
            obs["reach"] = max(q["errors"])
            obs["feet"] = [z.tolist() for z in q["feet"]]
            obs["plant"] = q["planted"]
            if obs["reach"] > 0.012:
                warning.append(f'{name} unreachable by {obs["reach"]:.3f}m')
            if min(z[1] for z in q["feet"]) < -0.014:
                warning.append(f"{name} below level floor")
        if q.get("target_error", 0) > 0.012:
            warning.append(f'{name} grip miss {q["target_error"]:.3f}m')
        if "root" in q:
            for other, root in bodies:
                if length(q["root"] - root) < 0.33:
                    warning.append(f"{name} and {other} root volumes overlap")
            bodies.append((name, q["root"]))
            for lo, hi in scene.get("colliders", []):
                if any(hitbox(joint, 0.18, lo, hi) for joint in (q["root"], q["chest"], q["head"])):
                    warning.append(f"{name} inside declared blocker")
        observed[name] = obs
    # Pixel checks are triage, not a substitute for looking at each beat.
    proxy = img[::6, ::6, :].astype(np.float32)
    light = proxy @ np.array([0.213, 0.715, 0.072], np.float32)
    motion = None if prior is None else float(np.mean(np.abs(proxy - prior)))
    if not np.isfinite(proxy).all():
        raise ValueError("Nonfinite pixels")
    audit = {
        "n": n,
        "shot": fr.shot,
        "focus": observed,
        "mean": round(float(light.mean()), 2),
        "sigma": round(float(light.std()), 2),
        "changed": round(motion, 3) if motion is not None else None,
        "warnings": warning,
    }
    return audit, proxy


def regions(sc, seconds=5):
    shots = [q["at"] for q in sc["shots"]] + [sc["frames"]]
    frames = max(1, int(round(30 * seconds)))
    return [
        (lo, min(lo + frames, b)) for a, b in zip(shots, shots[1:]) for lo in range(a, b, frames)
    ]


def cache_read(path, record):
    if not path.is_file() or not record.is_file():
        return None
    try:
        meta = json.loads(record.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return None
    if (
        not isinstance(meta, dict)
        or not meta.get("frames")
        or not isinstance(meta.get("audit"), list)
    ):
        return None
    if len(meta["audit"]) != meta["frames"] or meta.get("sha256") != checksum(path):
        return None
    return meta


def chunk(painter, stage, key, out, raw, final, draft, threads):
    scene = stage.scene
    a, b = key
    name = out / f"{a:07d}-{b:07d}.mp4"
    record = name.with_suffix(".json")
    meta = cache_read(name, record)
    if meta is not None and meta["frames"] == b - a:
        return name, meta, True
    partial = name.with_suffix(f".{os.getpid()}.part.mp4")
    start = time.perf_counter()
    proc = subprocess.Popen(encode_cmd(partial, raw, final, draft, threads), stdin=subprocess.PIPE)
    audit = []
    prior = None
    try:
        for n in range(a, b):
            f = stage.frame(n)
            im = painter.render(stage.static, f, n / 30, stage.data.get("style"))
            row, prior = inspect_frame(scene, n, f, im, prior)
            audit.append(row)
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(f"FFmpeg could not encode {name.name}")
    except BaseException:
        proc.kill()
        proc.wait()
        if partial.exists():
            partial.unlink()
        raise
    got = ffprobe(partial)["streams"][0]
    if (
        int(got["nb_frames"]) != b - a
        or (got["width"], got["height"]) != final
        or got["r_frame_rate"] != "30/1"
    ):
        raise ValueError("Unexpected segment geometry or timing")
    partial.replace(name)
    meta = {
        "frames": b - a,
        "seconds": round(time.perf_counter() - start, 4),
        "sha256": checksum(name),
        "device": painter.description,
        "audit": audit,
    }
    atomic(record, meta)
    return name, meta, False


def video(
    data,
    cache,
    clips=None,
    draft=False,
    threads=2,
    chunk_seconds=5,
    voices=None,
    logger=print,
    custom=None,
    signature=None,
):
    """Return tools for assembly, not cached success by filename. custom needs code signature."""
    if custom and not signature:
        raise ValueError("Pass a source fingerprint when using a custom stage")
    require_tools()
    raw, final = sizes(data, draft)
    rev = version()
    cache = Path(cache).resolve()
    cache.mkdir(parents=True, exist_ok=True)
    painter = Painter(raw, 384 if draft else 768, cache / "textures" / rev[:12])
    ff_version = subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[0]
    chunks = []
    stats = []
    started = time.perf_counter()
    try:
        for sc in data["scenes"]:
            if clips and sc["id"] not in clips:
                continue
            env = (voices or {}).get(sc["id"], {})
            clock = {k: digest(np.asarray(a, "f4").tobytes()) for k, a in env.items()}
            key = json_key(
                dict(
                    tool=rev,
                    scene={k: x for k, x in sc.items() if k not in ("sound", "voice", "events")},
                    cast=data.get("cast"),
                    style=data.get("style"),
                    seed=data.get("seed"),
                    raw=raw,
                    out=final,
                    env=clock,
                    renderer=painter.description,
                    threads=threads,
                    ffmpeg=ff_version,
                    numpy=np.__version__,
                    pillow=Image.__version__,
                    custom=signature,
                )
            )
            out = cache / sc["id"] / key[:20]
            out.mkdir(parents=True, exist_ok=True)
            stage = Stage(data, sc, env, custom)
            start = time.perf_counter()
            count = 0
            hits = 0
            for bounds in regions(sc, chunk_seconds):
                name, info, hit = chunk(painter, stage, bounds, out, raw, final, draft, threads)
                count += info["frames"]
                hits += info["frames"] * hit
                chunks.append(name)
                logger(
                    f'{sc["id"]}  {count}/{sc["frames"]}  '
                    + ("cached" if hit else f'{info["seconds"]:.2f} s')
                )
            stats.append(
                {
                    "scene": sc["id"],
                    "frames": count,
                    "reused": hits,
                    "seconds": round(time.perf_counter() - start, 3),
                }
            )
            del stage
        if not chunks:
            raise ValueError("No matching scene")
        return chunks, dict(
            scenes=stats,
            renderer=painter.description,
            raw=raw,
            output=final,
            seconds=round(time.perf_counter() - started, 3),
            version=rev,
        )
    finally:
        painter.close()


def tile(data, frame, scene, output, draft=False, voices=None):
    sc = next(x for x in data["scenes"] if x["id"] == scene)
    st = Stage(data, sc, (voices or {}).get(scene, {}))
    raw, final = sizes(data, draft)
    p = Painter(raw, 384 if draft else 768)
    try:
        img = p.render(st.static, st.frame(frame), frame / 30, data.get("style"))
        Image.fromarray(img).resize(final, Image.Resampling.NEAREST).save(output)
    finally:
        p.close()
