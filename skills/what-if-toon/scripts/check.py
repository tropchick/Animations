"""Run with Python 3.10+ and ffprobe. Uses the standard library only."""

import argparse
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path


def require(test, message):
    if not test:
        raise ValueError(message)


# Small editorial glossary for the series. Ambiguous forms are reviewed in context.
KNOWN_STRESS = {
    w.replace("\u0301", ""): w
    for w in (
        "миллио́н",
        "миллио́на",
        "миллио́нов",
        "четырна́дцать",
        "кварта́л",
        "звони́т",
        "догово́р",
        "краси́вее",
        "то́рты",
        "катало́г",
        "метро́",
        "спосо́бность",
        "суперспосо́бность",
        "го́лубь",
        "у́ровень",
        "у́ровня",
        "за́втра",
        "вре́мя",
        "вре́мени",
    )
}


def speech(path, preflight=False):
    # Each row has an editorial version, a listening aid and the actual TTS input.
    seen = set()
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    require(isinstance(rows, list) and rows, "Empty narration")
    for row in rows:
        key = row["id"]
        require(key and key not in seen, f"Missing or duplicate id {key}")
        seen.add(key)
        clean, marked = row["text"], row["stress"]
        require(row["tts"].strip() and clean.strip(), f"{key}: empty voice text")
        require(
            "\u0301" not in clean and marked.replace("\u0301", "") == clean,
            f"{key}: stress copy must differ only by combining accents",
        )
        require(not re.search(r"(?<![аеёиоуыэюя])\u0301", marked, re.I), f"{key}: misplaced accent")
        for token in re.findall("[а-яё\u0301]+", marked.lower()):
            require(token.count("\u0301") <= 1, f"{key}: multiple accents in {token}")
            plain = token.replace("\u0301", "")
            if plain in KNOWN_STRESS:
                require(token == KNOWN_STRESS[plain], f"{key}: check {KNOWN_STRESS[plain]}")
            if plain in {
                "замок",
                "замка",
                "замки",
                "мука",
                "муки",
                "плачу",
                "стоит",
                "уже",
                "атлас",
                "дорога",
                "белки",
                "стрелки",
                "орган",
                "пропасть",
                "потом",
                "передохнуть",
            }:
                require("\u0301" in token, f"{key}: resolve stress for {token}")
        # A reviewed script is not evidence that the audio was reviewed.
        if clean == row["tts"] and clean != marked:
            print(f"Review pronunciation settings for {key}: TTS text has no accent marks")
        if not preflight:
            require(row.get("heard") is True, f"{key}: listen to the rendered line")
    print("Text preflight:" if preflight else "Reviewed lines:", len(rows))


def probe(path, exe):
    require(path.is_file() and path.stat().st_size > 0, f"Missing {path}")
    return json.loads(
        subprocess.check_output(
            [exe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]
        )
    )


def subtitles(path, duration, lang):
    content = path.read_text(encoding="utf-8-sig").strip()

    def seconds(stamp):
        h, m, s, ms = map(int, re.split("[:,]", stamp))
        require(m < 60 and s < 60, stamp)
        return 3600 * h + 60 * m + s + ms / 1000

    prev = 0
    blocks = re.split(r"\n\s*\n", content)
    for i, block in enumerate(blocks, 1):
        lines = block.splitlines()
        require(3 <= len(lines) <= 4 and lines[0] == str(i), f"{path} cue {i}: check lines/index")
        stamp = r"(\d{2}:\d{2}:\d{2},\d{3})"
        match = re.fullmatch(stamp + " --> " + stamp, lines[1])
        require(match, f"{path} cue {i}: timestamp")
        a, b = map(seconds, match.groups())
        require(prev <= a < b <= duration + 0.001, f"{path} cue {i}: overlap or outside video")
        prev = b
        txt = unicodedata.normalize("NFC", " ".join(lines[2:]))
        require(not (lang == "RU" and "\u0301" in txt), f"{path} cue {i}: TTS accent")
        if max(map(len, lines[2:])) > 42 or len(txt) / (b - a) > 21:
            print(f"Review readability: {path.name} cue {i}")
    print(path.name, len(blocks), "cues")


def delivery(folder, languages, exe, aspect="16:9"):
    aw, ah = map(int, aspect.split(":"))
    for lang in languages:
        base = folder / lang.upper()
        info = probe(base.with_suffix(".mp4"), exe)
        streams = info["streams"]
        video = next((x for x in streams if x["codec_type"] == "video"), None)
        require(
            video and any(x["codec_type"] == "audio" for x in streams), f"{base}: need audio and video"
        )
        require(video["width"] * ah == video["height"] * aw, f"{base}: expected {aspect}")
        require(
            video.get("codec_name") == "h264"
            and any(x.get("codec_name") == "aac" and x.get("codec_type") == "audio" for x in streams),
            f"{base}: expected H.264 + AAC",
        )
        expected = {"RU": "rus", "DE": "deu", "FR": "fra"}.get(lang.upper())
        audio = next(x for x in streams if x["codec_type"] == "audio")
        if expected and audio.get("tags", {}).get("language") != expected:
            print(f"Review audio language tag: {base.name}, expected {expected}")
        subtitles(base.with_suffix(".srt"), float(info["format"]["duration"]), lang.upper())
        fields = re.split(r"\n\s*\n", base.with_suffix(".txt").read_text(encoding="utf-8-sig").strip())
        require(
            len(fields) >= 3
            and fields[0].strip()
            and any(x.strip() for x in fields[1:-1])
            and re.search(r"#\w", fields[-1]),
            f"{base}: title, description, hashtags",
        )
        thumb = folder / (lang.upper() + "-A.jpg")
        if not thumb.exists():
            thumb = folder / "A.jpg"
        pic = probe(thumb, exe)["streams"][0]
        require(
            pic["width"] * ah == pic["height"] * aw
            and max(pic["width"], pic["height"]) >= 1280
            and pic.get("codec_name") == "mjpeg",
            f"{thumb}: need JPEG {aspect}, long side >= 1280",
        )
        print(lang, "package OK")


if __name__ == "__main__":
    # Older Windows pipe encodings cannot represent Russian combining stress.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    cli = argparse.ArgumentParser()
    cli.add_argument("--speech", type=Path)
    cli.add_argument("--preflight", action="store_true", help="Validate narration before recording")
    cli.add_argument("--folder", type=Path)
    cli.add_argument("--langs", nargs="+", default=["RU", "DE", "FR"])
    cli.add_argument("--ffprobe", default="ffprobe")
    cli.add_argument("--aspect", choices=("16:9", "9:16"), default="16:9")
    opts = cli.parse_args()
    if opts.preflight and not opts.speech:
        cli.error("--preflight requires --speech")
    if not (opts.speech or opts.folder):
        cli.error("Supply --speech or --folder")
    try:
        if opts.speech:
            speech(opts.speech, opts.preflight)
        if opts.folder:
            delivery(opts.folder, opts.langs, opts.ffprobe, opts.aspect)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as err:
        sys.exit(str(err))
