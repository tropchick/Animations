"""Whole utterances only. Never trim silence by force, shorten words or contact a service here."""

from pathlib import Path
import ctypes as C
from functools import lru_cache
import re, subprocess, tempfile
import numpy as np
from .sound import RATE, SPF, write_wav
from .render import checksum, json_key
from .project import safe_id

STRESS = "\u0301"
VOWELS = "аеёиоуыэюя"
RU = re.compile("[а-яё\u0301]+", re.I)
EXAMPLES = {
    "работает": "рабо́тает",
    "слышала": "слы́шала",
    "идёт": "идёт",
    "машина": "маши́на",
    "стучит": "стучи́т",
    "сюда": "сюда́",
    "нельзя": "нельзя́",
    "дверь": "дверь",
}
GUARD = 0.105


def hints(text):
    """Offer known spellings only. Never guess a homograph from spelling."""
    return [
        w
        for w in RU.findall(text.lower())
        if sum(c in VOWELS for c in w) > 1 and STRESS not in w and "ё" not in w
    ]


def validate_line(cue):
    safe_id(cue["id"])
    safe_id(cue["actor"])
    text = cue["text"].strip()
    if not text or STRESS in text or "\n" in text or len(text) > 800:
        raise ValueError("One clean viewer line per cue, up to 800 characters")
    lang = cue.get("lang", "en")
    if not re.fullmatch("[a-z]{2,3}(-[a-z]{2})?", lang):
        raise ValueError("Use a lowercase language code")
    spoken = cue.get("tts", cue.get("stress", text))
    if not spoken or "\n" in spoken or not spoken.strip():
        raise ValueError("One continuous line for synthesis")
    if lang == "ru":
        accent = cue.get("stress", text)
        if accent.replace(STRESS, "") != text:
            raise ValueError(
                f"{cue['id']}: stress must preserve spelling, including ё, spacing and punctuation"
            )
        for value in (accent, spoken):
            if hints(value):
                raise ValueError("Add U+0301 stress or ё: " + ", ".join(hints(value)))
            for w in RU.findall(value.lower()):
                if sum(ch in (STRESS, "ё") for ch in w) > 1 or (
                    STRESS in w and (not w.index(STRESS) or w[w.index(STRESS) - 1] not in VOWELS)
                ):
                    raise ValueError("Invalid stress mark in " + w)
                raw = w.replace(STRESS, "")
                if raw in EXAMPLES and EXAMPLES[raw] != w:
                    raise ValueError("Check stress: " + EXAMPLES[raw])
    return spoken


def resolve(root, value):
    raw = Path(value)
    p = (root / raw).resolve()
    if raw.is_absolute() or not p.is_relative_to(Path(root).resolve()):
        raise ValueError("Keep audio under the project directory")
    return p


def decode(path):
    if not Path(path).is_file():
        raise ValueError(f"Missing local sound: {path}")
    pcm = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(Path(path).resolve()),
            "-map",
            "0:a:0",
            "-ac",
            "1",
            "-ar",
            str(RATE),
            "-f",
            "f32le",
            "pipe:1",
        ]
    )
    x = np.frombuffer(pcm, "<f4").copy()
    if not len(x) or not np.isfinite(x).all():
        raise ValueError("Invalid or empty sound")
    return x


@lru_cache(maxsize=1)
def _engine():
    try:
        import espeakng_loader as loader
    except ImportError as e:
        raise ValueError(
            "Install -r voice-requirements.txt for offline multilingual scratch speech"
        ) from e
    lib = loader.load_library()
    if not lib:
        raise ValueError("eSpeak shared library unavailable")
    lib.espeak_Initialize.argtypes = [C.c_int, C.c_int, C.c_char_p, C.c_int]
    rate = lib.espeak_Initialize(2, 0, str(Path(loader.get_data_path()).parent).encode(), 0)
    if rate <= 0:
        raise ValueError("eSpeak did not initialise")
    return lib, rate


def espeak(text, name, speed=155):
    """Synchronous CPU synthesis, no sound device. Only plain UTF-8 input; SSML disabled."""
    if not re.fullmatch("[a-z]{2,3}(-[a-z]{2})?([+][fm][1-7])?", name) or not 80 <= speed <= 360:
        raise ValueError("Use e.g. ru+f3, en-us+m2 or fr; rate 80..360")
    lib, rate = _engine()
    blocks = []

    @C.CFUNCTYPE(C.c_int, C.POINTER(C.c_short), C.c_int, C.c_void_p)
    def append(ptr, n, events):
        if ptr and n > 0:
            blocks.append(C.string_at(ptr, 2 * n))
        return 0

    lib.espeak_SetSynthCallback(append)
    if lib.espeak_SetVoiceByName(name.encode()) != 0:
        raise ValueError(f"No local eSpeak voice: {name}")
    lib.espeak_SetParameter(1, int(speed), 0)
    b = text.encode() + b"\x00"
    if lib.espeak_Synth(b, C.c_size_t(len(b)), 0, 1, 0, 1 | 0x1000, None, None) != 0 or not blocks:
        raise RuntimeError("Empty eSpeak result")
    src = np.frombuffer(b"".join(blocks), "<i2").astype("f4") / 32768.0
    return np.interp(
        np.arange(round(len(src) * RATE / rate)) * (rate / RATE), np.arange(len(src)), src
    ).astype("f4")


def local(cue, cache):
    spoken = validate_line(cue)
    profile = cue.get("speaker", cue.get("lang", "en"))
    speed = cue.get("speed", 155)
    engine = cue.get("engine", "espeak")
    key = json_key([engine, profile, speed, spoken, "scratch-1"])
    dest = Path(cache) / "voice" / (key + ".wav")
    if not dest.is_file():
        if engine == "espeak":
            x = espeak(spoken, profile, speed)
        elif engine == "flite":
            if cue.get("lang", "en") != "en" or profile not in (
                "kal",
                "kal16",
                "awb",
                "rms",
                "slt",
            ):
                raise ValueError("FFmpeg flite requires English and kal/kal16/awb/rms/slt")
            with tempfile.TemporaryDirectory() as d:
                (Path(d) / "words.txt").write_text(spoken, "utf8")
                p = subprocess.check_output(
                    [
                        "ffmpeg",
                        "-nostdin",
                        "-v",
                        "error",
                        "-f",
                        "lavfi",
                        "-i",
                        "flite=textfile=words.txt:voice=" + profile,
                        "-ar",
                        str(RATE),
                        "-ac",
                        "1",
                        "-f",
                        "f32le",
                        "pipe:1",
                    ],
                    cwd=d,
                )
                x = np.frombuffer(p, "<f4")
        else:
            raise ValueError("Local engines: espeak, flite. Use file for an existing recording.")
        if not len(x):
            raise RuntimeError("No local speech")
        # Reserve silence before the first and after the last sample, independent of the TTS engine.
        x = x * (0.81 / max(1e-6, float(abs(x).max())))
        write_wav(dest, np.pad(x, int(RATE * 0.065)))
    return dest


def edges(x):
    """Detect suspiciously cut sources before adding guard space; never cut to these estimates."""
    if len(x) < RATE // 12:
        raise ValueError("Implausibly short utterance")
    peak = float(np.max(abs(x)))
    if not np.isfinite(x).all() or peak < 0.003:
        raise ValueError("No usable speech")
    w = RATE // 200
    rms = np.sqrt(np.mean(np.pad(x, (0, (-len(x)) % w)).reshape(-1, w) ** 2, axis=1))
    above = np.flatnonzero(rms > max(0.00065, float(np.max(rms)) * 0.014))
    if len(above) < 2:
        raise ValueError("No voiced frames")
    a = int(above[0] * w)
    b = int((above[-1] + 1) * w)
    if a < 0.02 * RATE or len(x) - b < 0.02 * RATE:
        raise ValueError(
            "Speech reaches a source edge. Check original first/last syllable and re-export with handles, never auto-trim."
        )
    return a, b


def prepare(scene, root, cache):
    speech = []
    external = []
    mouth = {}
    notes = []
    ids = set()
    ends = {}
    for row in sorted(scene.get("voice", []), key=lambda q: q["at"]):
        validate_line(row)
        who = row["actor"]
        if row["id"] in ids:
            raise ValueError("Duplicate line id: " + row["id"])
        ids.add(row["id"])
        origin = resolve(root, row["file"]) if row.get("file") else local(row, cache)
        x = decode(origin)
        a, b = edges(x)
        n = round(RATE * row["at"])
        end = round(RATE * row.get("end", scene["frames"] / 30))
        stop = n + len(x)
        duration = scene["frames"] * SPF
        if n < round(GUARD * RATE) or stop + round(GUARD * RATE) > min(end, duration):
            raise ValueError(
                f"{row['id']}: keep 105 ms clear before and after the WHOLE source; need end >= {stop/RATE+GUARD:.3f}. Lengthen the shot."
            )
        if n < ends.get(who, 0):
            raise ValueError("Overlapping lines for " + who)
        ends[who] = stop + round(GUARD * RATE)
        first, last = (n + a) / RATE, (n + b) / RATE
        speech.append(({**row, "audio_start": first, "audio_end": last}, x))
        env = mouth.setdefault(who, np.zeros(scene["frames"], "f4"))
        start = n // SPF
        values = np.pad(x, (n % SPF, (-stop) % SPF)).reshape(-1, SPF)
        p = np.sqrt(np.mean(values**2, axis=1))
        p = np.clip((p - 0.001) / max(0.015, float(np.percentile(p, 92))), 0.0, 1.0)
        env[start : start + len(p)] = np.maximum(
            env[start : start + len(p)], np.convolve(p, [0.16, 0.65, 0.19], mode="same")
        )
        notes.append(
            {
                "actor": who,
                "id": row["id"],
                "text": row["text"],
                "start": first,
                "end": last,
                "samples": len(x),
                "source_sha256": checksum(origin),
                "raw_start_ms": round(a * 1000 / RATE),
                "raw_end_ms": round((len(x) - b) * 1000 / RATE),
                "slot_end_s": round(stop / RATE, 5),
            }
        )
    for row in scene.get("tracks", []):
        x = decode(resolve(root, row["file"]))
        if row["at"] < 0 or round(row["at"] * RATE) + len(x) > scene["frames"] * SPF:
            raise ValueError("Imported track exceeds scene")
        external.append((row, x))
    return speech, external, mouth, notes


def stamp(t):
    m, u = divmod(round(t * 1000), 1000)
    h, r = divmod(m, 3600)
    mm, s = divmod(r, 60)
    return f"{h:02d}:{mm:02d}:{s:02d},{u:03d}"


def subtitle(cues):
    return "".join(
        f"{i+1}\n{stamp(q['start'])} --> {stamp(q['end'])}\n{q['text']}\n\n"
        for i, q in enumerate(cues)
    )
