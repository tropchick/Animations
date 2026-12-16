"""Offline stereo Foley and score. Curves are driven by beat times, not render speed."""

import json, wave, math, hashlib
from pathlib import Path
import numpy as np
from .math3 import clamp

RATE = 48000
SPF = RATE // 30
PI = math.pi
TAU = math.tau


def table(seconds):
    return np.arange(max(1, round(RATE * seconds)), dtype="f4") / RATE


def contour(t, points):
    return np.interp(t, [x for x, _ in points], [y for _, y in points]).astype("f4")


def env(t, attack, decay):
    return (1.0 - np.exp(-t / max(0.0001, attack))) * np.exp(-t / max(0.001, decay))


def tone(t, hz, phase=0):
    return np.sin(TAU * hz * t + phase)


def chirp(t, hz, finish):
    return np.sin(TAU * (hz * t + 0.5 * (finish - hz) * t * t / max(0.0001, float(t[-1]))))


def rng_for(seed, kind, at):
    key = f"{seed}|{kind}|{at:.6f}".encode()
    return np.random.default_rng(int.from_bytes(hashlib.sha256(key).digest()[:8], "little"))


def noise(t, rng, rate=20400):
    if rate >= 22000:
        return rng.standard_normal(len(t), dtype=np.float32) * 0.44
    n = max(3, int(len(t) * rate / RATE) + 2)
    return np.interp(t, np.arange(n) / rate, rng.normal(size=n)).astype("f4") * 0.49


def signaltag(kind, t, r, amount=1.0):
    """Mono source. Place in space through Mix.add or Mix.event."""
    dur = len(t) / RATE
    attack = contour(t, [(0, 0), (0.002, 1), (dur * 0.955, 1), (dur, 0)])
    if kind == "rain":
        a = noise(t, r, 17100) * 0.47 + noise(t, r, 5830) * 0.62 + noise(t, r, 690) * 0.27
        return a * (0.79 + 0.18 * noise(t, r, 2.1))
    if kind == "wind":
        return (0.7 * noise(t, r, 96) + 0.25 * noise(t, r, 997) + 0.14 * noise(t, r, 3435)) * (
            0.84 + 0.37 * noise(t, r, 1.4)
        )
    if kind == "knock":
        shock = (
            0.77 * chirp(t, 125, 32)
            + 0.41 * tone(t, 234)
            + 0.27 * tone(t, 373)
            + 0.12 * tone(t, 446)
        )
        shell = (
            0.21 * tone(t, 407) + 0.13 * tone(t, 664) + 0.061 * tone(t, 1579) + 0.07 * tone(t, 801)
        )
        return attack * (
            shock * env(t, 0.0013, 0.081)
            + shell * env(t, 0.002, 0.215)
            + noise(t, r, 4901) * env(t, 0.001, 0.025)
        )
    if kind == "drop":
        return attack * (
            0.95 * noise(t, r, 660) * env(t, 0.004, 0.064)
            + 0.39 * noise(t, r, 4200) * env(t, 0.008, 0.044)
        )
    if kind == "step":
        heel = chirp(t, 99, 26) * env(t, 0.003, 0.055)
        scrape = noise(t, r, 3841) * env(t, 0.015, 0.059)
        toe = np.maximum(t - 0.073, 0)
        return attack * (
            heel
            + 0.56 * scrape
            + 0.42 * tone(toe, 139) * env(toe, 0.004, 0.046)
            + 0.37 * noise(t, r, 7709) * env(toe, 0.003, 0.034)
        )
    if kind == "claw":
        return attack * (
            0.4 * chirp(t, 619, 130) * env(t, 0.001, 0.046)
            + 0.58 * noise(t, r, 1947) * env(t, 0.002, 0.059)
            + 0.34 * tone(t, 932) * env(t, 0.004, 0.08)
            + 0.32 * noise(t, r, 13942) * env(t, 0.0006, 0.013)
        )
    if kind == "rattle":
        x = np.zeros_like(t)
        for t0 in (0, 0.056, 0.084, 0.162, 0.213, 0.232, 0.329):
            y = np.maximum(t - t0, 0)
            x += (
                r.uniform(0.31, 0.77)
                * (
                    tone(y, r.uniform(322, 517))
                    + 0.57 * tone(y, r.uniform(783, 921))
                    + 0.46 * noise(t, r, 3206)
                )
                * env(y, 0.001, 0.046)
            )
        return x * attack
    if kind == "coin":
        return (
            attack
            * (tone(t, 1833) + 0.61 * tone(t, 2551) + 0.188 * tone(t, 3986))
            * env(t, 0.0007, 0.115)
        )
    if kind == "buzz":
        return attack * (
            0.44 * tone(t, 98)
            + 0.21 * tone(t, 302)
            + 0.114 * tone(t, 808)
            + noise(t, r, 4211) * 0.34
        )
    if kind == "creak":
        # FM rasp with discontinuous stick-slip beats.
        freq = 126 + 63 * np.sin(3 * t) + 58 * np.sin(1.93 * t) + noise(t, r, 38) * 14
        phase = TAU * np.cumsum(freq, dtype="f8") / RATE
        grain = 0.65 + 0.26 * np.sin(phase * 0.04) + 0.12 * noise(t, r, 56)
        groan = (
            0.37 * np.sin(phase)
            + 0.42 * np.sin(phase * 1.98)
            + 0.21 * np.sin(phase * 5.09)
            + 0.076 * np.sin(phase * 8.0)
        )
        return (groan * grain + 0.12 * noise(t, r, 3200)) * np.power(
            np.maximum(0.0, np.sin(pi_ratio(t))), 0.63
        )
    if kind == "cloth":
        return noise(t, r, 5655) * (0.61 + noise(t, r, 18) * 0.57) * np.sin(pi_ratio(t)) ** 2
    if kind == "breath":
        air = 0.88 * noise(t, r, 1280) + 0.51 * noise(t, r, 4370) + 0.16 * noise(t, r, 8774)
        return (
            (air + 0.114 * chirp(t, 188, 116))
            * (0.8 + noise(t, r, 14) * 0.37)
            * np.sin(pi_ratio(t)) ** 2
        )
    if kind == "monster":
        mod = 1.0 + 0.077 * tone(t, 4.47)
        freq = np.linspace(81, 44, len(t)) * mod + noise(t, r, 80) * 7
        phase = TAU * np.cumsum(freq, dtype="f8") / RATE
        body = (
            0.6 * np.sin(phase)
            + 0.31 * np.sin(phase * 2)
            + 0.18 * np.sin(phase * 3.13)
            + 0.18 * np.sin(phase * 5.1)
        )
        raw = np.tanh(body * 2.7 + noise(t, r, 881) * 0.461)
        return (
            (raw * 0.86 + noise(t, r, 3468) * 0.21)
            * (0.76 + 0.23 * tone(t, 18.3))
            * np.sin(pi_ratio(t)) ** 2
        )
    if kind == "hit":
        return attack * (
            0.98 * chirp(t, 83, 27) * env(t, 0.004, 0.31)
            + noise(t, r, 742) * env(t, 0.003, 0.165)
            + 0.58 * noise(t, r, 6024) * env(t, 0.002, 0.064)
            + 0.35 * tone(t, 159) * env(t, 0.001, 0.173)
        )
    if kind == "thunder":
        return (
            (0.91 * noise(t, r, 291) + 0.32 * noise(t, r, 934)) * env(t, 0.045, 0.71)
            + 0.72 * chirp(t, 62, 29) * env(t, 0.023, 0.8)
        ) * (0.8 + 0.38 * noise(t, r, 9))
    if kind == "rush":
        return (
            0.64 * noise(t, r, 567) + 0.32 * noise(t, r, 2856) + 0.27 * chirp(t, 176, 39)
        ) * np.sin(pi_ratio(t)) ** 2
    if kind == "drone":
        return (
            0.68 * tone(t, 55.0)
            + 0.26 * tone(t, 82.48)
            + 0.17 * tone(t, 110.6)
            + 0.18 * tone(t, 116.6)
            + 0.061 * tone(t, 163.4)
            + 0.051 * tone(t, 356.48)
        ) * (0.72 + 0.24 * np.sin(1.89 * t))
    if kind == "music":
        return (
            0.54 * tone(t, 73.42)
            + 0.23 * tone(t, 109.96)
            + 0.18 * tone(t, 146.83)
            + 0.12 * tone(t, 155.563)
            + 0.142 * tone(t, 219.95)
            + 0.089 * tone(t, 311.07)
        ) * np.sin(pi_ratio(t)) ** 2
    if kind == "gasp":
        return (
            (chirp(t, 303, 189) * 0.27 + noise(t, r, 3812))
            * (0.88 + 0.18 * tone(t, 39))
            * env(t, 0.092, 0.218)
        )
    raise ValueError(f"No sound preset {kind}")


def pi_ratio(t):
    return np.float32(PI) * t / max(float(t[-1]), 0.0001)


def write_wav(path, pcm):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1 if pcm.ndim == 1 else pcm.shape[1])
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(np.round(np.clip(pcm, -1, 1) * 32767.0).astype("<i2").tobytes())


class Mix:
    def __init__(self, frames, seed):
        self.data = np.zeros((SPF * frames, 2), "f4")
        self.seed = seed
        self.duration = frames / 30
        self.events = []

    def add(self, x, at, gain=0.2, pan=0.0, space=0.18):
        """Equal-power panning plus decorrelated room reflections. Strictly local."""
        first = int(round(at * RATE))
        if first < 0:
            raise ValueError("negative audio time")
        if first >= len(self.data):
            return
        pan = clamp(pan, -1, 1)
        mono = np.asarray(x, "f4")
        for side in range(2):
            p = math.sqrt((1 + (1 if side else -1) * pan) / 2)
            count = min(len(mono), len(self.data) - first)
            self.data[first : first + count, side] += mono[:count] * p * gain
            if space > 0:
                for k, lag in enumerate(
                    ([0.027, 0.073, 0.134, 0.213] if side else [0.021, 0.064, 0.151, 0.239])
                ):
                    begin = first + round(lag * RATE)
                    count = min(len(mono), len(self.data) - begin)
                    if count > 0:
                        self.data[begin : begin + count, side] += (
                            mono[:count] * space * (0.59**k) * gain * 0.71 * (1.0 - p * 0.46)
                        )

    def event(
        self,
        kind,
        at,
        duration=0.5,
        gain=0.2,
        pan=0.0,
        space=0.22,
        position=None,
        listener=(0, 1.4, 0),
        right=(1, 0, 0),
    ):
        if not (0 < duration <= 180.0 and 0 <= at < self.duration):
            raise ValueError(f"Out-of-scene event {kind} at {at}")
        if position is not None:
            d = np.asarray(position) - np.asarray(listener)
            dist = np.linalg.norm(d)
            pan = clamp(float(d @ np.asarray(right)) / max(0.15, dist), -0.94, 0.94)
            gain /= 1 + 0.115 * dist * dist
        self.events.append((kind, round(at, 4)))
        r = rng_for(self.seed, kind, at)
        self.add(signaltag(kind, table(duration), r), at, gain, pan, space)

    def bed(self, kind, gain, pan=0):
        t = table(self.duration)
        shape = contour(t, gain) if isinstance(gain, list) else gain
        self.add(signaltag(kind, t, rng_for(self.seed, kind, pan)) * shape, 0, 1.0, pan, 0)

    def note(self, at, hz, duration, gain=0.08, pan=0.0, bowed=False):
        t = table(duration)
        phase = TAU * hz * t + 0.064 * np.sin(21 * t)
        x = (
            np.sin(phase)
            + 0.43 * np.sin(2.001 * phase)
            + 0.26 * np.sin(3.017 * phase)
            + 0.12 * np.sin(5.926 * phase)
        )
        x *= np.sin(pi_ratio(t)) ** 2 if bowed else env(t, 0.009, duration * 0.243)
        self.add(x, at, gain, pan, 0.41)

    def duck(self, start, end, gain=0.35):
        lo = max(0, round(RATE * (start - 0.08)))
        hi = min(len(self.data), round(RATE * (end + 0.144)))
        if hi <= lo:
            return
        g = contour(
            np.arange(lo, hi) / RATE,
            [(start - 0.08, 1.0), (start, gain), (end, gain), (end + 0.144, 1.0)],
        )
        self.data[lo:hi] *= g[:, None]

    def finish(self):
        # Linear scaling preserves relative dynamics. No squeezing quiet passages.
        a = self.data
        a -= a.mean(axis=0)
        peak = float(np.max(np.abs(a)))
        if peak > 0:
            a *= min(0.869 / peak, 1.61)
        k = min(len(a) // 3, int(RATE * 0.009))
        if k:
            a[:k] *= np.linspace(0, 1, k)[:, None]
            a[-k:] *= np.linspace(1, 0, k)[:, None]
        return a


def spin_score(m):
    from .laundry import KNOCKS, FALTER

    rain = [
        (0, 0.068),
        (5, 0.062),
        (6.13, 0.052),
        (6.47, 0.04),
        (12.48, 0.016),
        (13.8, 0.044),
        (19.2, 0.027),
        (22.52, 0.013),
        (23.16, 0.002),
        (23.54, 0.038),
        (28.92, 0.043),
        (34.58, 0.051),
        (35.2, 0.102),
        (37.41, 0.054),
    ]
    m.bed("rain", rain, -0.86)
    m.bed("rain", rain, 0.79)
    m.bed(
        "buzz",
        [(0, 0.023), (6.2, 0.019), (15.79, 0.018), (16.113, 0.003), (18.33, 0.012), (29.0, 0.001)],
        0.43,
    )
    m.bed(
        "drone",
        [
            (0, 0.025),
            (3.8, 0.046),
            (5.86, 0.017),
            (6.2, 0.004),
            (8.2, 0.018),
            (10.6, 0.049),
            (13.2, 0.007),
            (16.71, 0.053),
            (19.42, 0.022),
            (21.89, 0.058),
            (22.91, 0.001),
            (23.34, 0.011),
            (27.17, 0.055),
            (29.53, 0.036),
            (32.4, 0.061),
            (36.55, 0.026),
            (37.1, 0.003),
        ],
        -0.02,
    )
    for i, k in enumerate(KNOCKS):
        m.event("knock", k, 0.72, [0.437, 0.371, 0.584, 0.402][i], 0.44, 0.38)
        m.event("rattle", k + 0.022, 0.392, 0.136, 0.37, 0.31)
    for k, d, _ in FALTER:
        if k < m.duration:
            m.event("buzz", k, d, 0.047, 0.18, 0.12)
    m.event("cloth", 1.31, 1.224, 0.117, -0.47)
    m.event("cloth", 2.52, 1.639, 0.099, -0.423)
    m.event("cloth", 4.38, 0.627, 0.083, -0.27)
    m.event("gasp", 6.331, 0.665, 0.129, -0.41)
    for j, k in enumerate([9.598, 9.731, 9.816, 9.858]):
        m.event("coin", k, 0.421, 0.096 / (1.0 + 0.43 * j), 0.18)
    m.event("breath", 10.681, 1.53, 0.106, -0.19)
    m.event("rattle", 13.283, 0.416, 0.132, 0.24)
    m.event("creak", 13.494, 4.53, 0.204, 0.31, 0.38)
    m.event("claw", 17.71, 0.33, 0.083, 0.32)
    for k in (18.644, 18.81, 18.87, 19.161, 19.979, 20.686, 21.111):
        m.event("claw", k, 0.287, 0.126, 0.31)
    m.event("monster", 17.72, 3.98, 0.108, 0.17, 0.4)
    m.event("breath", 20.85, 1.49, 0.162, -0.42)
    m.event("rush", 22.91, 0.579, 0.151, 0.32)
    m.event("hit", 23.262, 1.178, 0.386, 0.088, 0.29)
    m.event("gasp", 23.419, 0.71, 0.223, -0.61)
    m.event("claw", 22.865, 0.49, 0.21, 0.272)
    m.event("claw", 24.733, 0.49, 0.25, 0.415)
    m.event("monster", 23.911, 3.41, 0.153, 0.31, 0.346)
    m.event("breath", 25.544, 1.254, 0.127, -0.36)
    m.event("cloth", 27.322, 0.65, 0.116, -0.33)
    m.event("drop", 27.92, 0.492, 0.244, -0.414)
    m.event("rush", 28.141, 0.607, 0.161, 0.27)
    m.event("rattle", 28.615, 0.552, 0.286, 0.07)
    m.event("drop", 29.042, 0.569, 0.32, -0.191)
    for i, k in enumerate((28.179, 29.224, 30.734)):
        m.event("step", k, 0.355, 0.265, -0.48)
    m.event("gasp", 30.62, 0.858, 0.216, -0.537)
    m.event("rush", 31.188, 0.673, 0.208, -0.314)
    for j in range(13):
        k = 31.82 + 0.443 * j
        if k < 37.11:
            m.event("step", k, 0.343, 0.315, -0.36 if j % 2 == 0 else -0.54)
        if k + 0.17 < 37.16:
            m.event("claw", k + 0.17, 0.273, 0.201, 0.418 if j % 2 == 0 else 0.19)
    m.event("creak", 33.921, 0.871, 0.072, -0.53)
    m.event("monster", 30.6, 1.71, 0.161, 0.21)
    m.event("monster", 34.116, 2.27, 0.211, 0.319, 0.276)
    for k in [32.087, 32.96, 33.734, 34.572, 35.42, 36.093]:
        m.event("breath", k, 0.627, 0.149, -0.405)
    m.event("rush", 36.476, 0.613, 0.244, -0.072)
    m.event("hit", 37.006, 0.488, 0.54, 0.017, 0.19)
    # A three-note motif returns a semitone lower when the creature turns.
    for at, hz, sec, gain, pan in [
        (1.33, 329.63, 3.7, 0.024, -0.66),
        (3.736, 311.13, 3.282, 0.028, 0.27),
        (5.174, 123.47, 2.34, 0.041, -0.34),
        (10.22, 164.81, 2.75, 0.041, 0.33),
        (11.824, 155.56, 2.147, 0.043, -0.208),
        (12.417, 61.735, 1.666, 0.055, 0.14),
        (17.101, 311.13, 2.6, 0.026, -0.41),
        (19.517, 293.66, 2.857, 0.031, 0.447),
        (21.261, 116.54, 1.913, 0.049, -0.341),
        (24.065, 155.56, 3.22, 0.047, -0.57),
        (26.111, 146.83, 2.867, 0.041, 0.56),
        (27.351, 58.27, 1.126, 0.04, 0.05),
    ]:
        m.note(at, hz, sec, gain, pan, bowed=at > 16.0)
    for j in range(15):
        m.note(
            30.199 + j * 0.427, [73.42, 73.42, 77.78, 69.3][j % 4], 0.669, 0.082, (-1) ** j * 0.337
        )
    m.duck(22.903, 23.137, 0.041)
    m.duck(12.883, 13.067, 0.229)


def road_score(m):
    m.bed("wind", 0.119, -0.68)
    m.bed("wind", 0.113, 0.84)
    m.bed("drone", [(0, 0.008), (3, 0.037), (7, 0.059), (11.44, 0.081), (14.99, 0.042)], -0.1)
    for pan in (0.88, -0.73):
        m.bed("rain", [(0, 0), (6, 0.012), (9, 0.042), (14.91, 0.084)], pan)
    m.event("creak", 1.55, 2.986, 0.063, -0.63, 0.43)
    m.event("rattle", 3.689, 0.552, 0.079, -0.528)
    m.event("wind", 5.777, 3.854, 0.089, 0.51, 0.217)
    m.event("monster", 10.34, 4.55, 0.114, 0.199, 0.38)
    for k in (10.681, 12.213, 13.81):
        m.event("hit", k, 1.179, 0.227, 0.25, 0.31)
    m.event("thunder", 12.991, 1.94, 0.274, 0.25, 0.413)
    for n, hz in enumerate((110.0, 164.81, 155.56, 82.407, 77.781)):
        m.note(0.214 + n * 2.624, hz, 3.784, 0.037 + n * 0.005, (-1) ** n * 0.55, True)


def score(scene, seed, voice_tracks=(), external=()):
    m = Mix(scene["frames"], seed)
    track = scene.get("sound", "ambient")
    if track == "last-spin":
        spin_score(m)
    elif track == "bypass":
        road_score(m)
    elif track == "ambient":
        m.bed("wind", 0.063, 0.17)
        m.bed("drone", 0.064, -0.18)
        m.bed("music", 0.065, 0.31)
    elif track != "silent":
        raise ValueError("sound must be ambient, silent, last-spin or bypass")
    for cue in scene.get("events", []):
        m.event(**cue)
    for cue, x in external:
        m.add(x, cue["at"], cue.get("gain", 1.0), cue.get("pan", 0), cue.get("space", 0.07))
    for cue, x in voice_tracks:
        m.duck(cue["audio_start"], cue["audio_end"], cue.get("duck", 0.246))
        m.add(x, cue["at"], cue.get("gain", 0.92), cue.get("pan", 0.0), 0.048)
    return m.finish(), m.events
