"""Command-line entrypoints: offline by default. Lumean ordering is a separate explicit action."""

import argparse, sys, subprocess, json
from pathlib import Path
from .project import load
from .render import tile, require_tools, regions, atomic
from .gl import Painter
from .release import deliver
from .qa import sheet, scan
from .voice import prepare
from .text import from_prompt


def emit(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def fresh(path, replace):
    path = Path(path).resolve()
    if path.exists() and not replace:
        raise ValueError(
            f"Exists: {path.name}. Use a fresh name, not --replace on someone else’s work."
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def runner(argv):
    a = argparse.ArgumentParser(description="PS1 Retro Horror | offline director and renderer")
    sub = a.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor")

    def output(p):
        p.add_argument("--out", required=True, type=Path)
        p.add_argument("--replace", action="store_true")

    def input_(p):
        p.add_argument("project", type=Path)
        p.add_argument("--cache", type=Path)

    new = sub.add_parser(
        "new", help="small deterministic RU/EN shot starter; review before rendering"
    )
    new.add_argument("--prompt", required=True)
    new.add_argument("--seconds", type=float, default=8)
    new.add_argument("--portrait", action="store_true")
    new.add_argument("--seed", type=int)
    output(new)
    for name in ("plan", "render", "frame", "voices"):
        p = sub.add_parser(name)
        input_(p)
        if name in ("render", "frame"):
            output(p)
            p.add_argument("--draft", action="store_true")
        if name == "frame":
            p.add_argument("--scene")
            p.add_argument("--at", type=int, required=True, help="zero-based scene frame")
        if name == "render":
            p.add_argument("--scene", action="append")
            p.add_argument("--strict", action="store_true", help="treat inspection flags as errors")
            p.add_argument("--threads", default=2, type=int)
            p.add_argument(
                "--chunk", type=float, default=5, help="seconds; splits also occur at every cut"
            )
    for name in ("check", "sheet"):
        p = sub.add_parser(name)
        p.add_argument("film", type=Path)
        if name == "sheet":
            output(p)
            p.add_argument("--frames", type=int, nargs="+")
            p.add_argument("--columns", type=int, default=3)
            p.add_argument("--width", type=int, default=360)
            p.add_argument("--no-labels", action="store_true")
    p = sub.add_parser("lumean")
    input_(p)
    p.add_argument("--scene", required=True)
    p.add_argument("--line", required=True)
    p.add_argument("--action", choices=["dry", "quote", "submit", "fetch"], default="dry")
    p.add_argument("--allow-paid", action="store_true")
    p.add_argument("--max-units", type=int)
    args = a.parse_args(argv)
    if args.cmd == "doctor":
        import numpy, PIL, moderngl, importlib.util

        require_tools()
        p = Painter((320, 180), 256)
        try:
            emit(
                dict(
                    gl=p.description,
                    ffmpeg=subprocess.check_output(["ffmpeg", "-version"], text=True).splitlines()[
                        0
                    ],
                    python=sys.version.split()[0],
                    numpy=numpy.__version__,
                    pillow=PIL.__version__,
                    moderngl=moderngl.__version__,
                    espeak_optional=importlib.util.find_spec("espeakng_loader") is not None,
                )
            )
        finally:
            p.close()
        return
    if args.cmd == "check":
        emit(scan(args.film))
        return
    if args.cmd == "sheet":
        if not 1 <= args.columns <= 12 or not 64 <= args.width <= 1920:
            raise ValueError("Use 1..12 columns, width 64..1920")
        return sheet(
            args.film,
            fresh(args.out, args.replace),
            args.frames,
            args.columns,
            args.width,
            not args.no_labels,
        )
    if args.cmd == "new":
        data = from_prompt(args.prompt, args.seconds, args.portrait, args.seed)
        out = fresh(args.out, args.replace)
        atomic(out, data)
        emit({"file": out.name, "set": data["scenes"][0]["set"], "notes": data["review"]})
        return
    data = load(args.project)
    root = args.project.resolve().parent
    cache = args.cache or root / ".cache"
    if args.cmd == "plan":
        f = sum(s["frames"] for s in data["scenes"])
        emit(
            dict(
                scenes=len(data["scenes"]),
                shots=sum(len(s["shots"]) for s in data["scenes"]),
                chunks=sum(len(regions(s)) for s in data["scenes"]),
                frames=f,
                seconds=round(f / 30, 4),
                pcm_bytes=f * 1600 * 4,
                aspect=data["aspect"],
            )
        )
        return
    if args.cmd == "render":
        info = deliver(
            data,
            root,
            args.out,
            cache,
            args.scene,
            args.draft,
            args.threads,
            args.chunk,
            args.replace,
            args.strict,
            logger=lambda msg: print(msg, flush=True),
        )
        emit(
            dict(
                decoded=info["decoded"],
                seconds=info["seconds_total"],
                geometry_issues=[s["issues"] for s in info["geometry"]],
                sha256=info["sha256"],
            )
        )
        return
    if args.cmd == "voices":
        emit({s["id"]: prepare(s, root, cache)[3] for s in data["scenes"]})
        return
    scene = next((s for s in data["scenes"] if not args.scene or s["id"] == args.scene), None)
    if not scene:
        raise ValueError("Unknown scene id")
    if args.cmd == "lumean":
        from .lumean import run

        line = next((q for q in scene.get("voice", []) if q["id"] == args.line), None)
        if not line:
            raise ValueError("Unknown line")
        emit(run(line, root, args.action, args.allow_paid, args.max_units))
        return
    if args.cmd == "frame":
        env = prepare(scene, root, cache)[2]
        return tile(
            data,
            args.at,
            scene["id"],
            fresh(args.out, args.replace),
            args.draft,
            {scene["id"]: env},
        )


def main():
    try:
        runner(sys.argv[1:])
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        FileNotFoundError,
        FileExistsError,
        RuntimeError,
        subprocess.CalledProcessError,
    ) as err:
        sys.exit(f"error: {err}")
