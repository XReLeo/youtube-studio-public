#!/usr/bin/env python
"""Background music: compose a calm ambient track for a video, and mix any track under the voice.

  python tools/music.py videos_personal/NN-slug               # compose audio/music.it.wav
  python tools/music.py videos_personal/NN-slug --seed 4      # another variation
  python tools/render.py videos_personal/NN-slug --final --mux-only    # put it in the video

render.py mixes audio/music.<lang>.* (or audio/music.*) by itself: quiet while you speak, louder
wherever the voice is silent for at least GAP seconds (opening, logos, credits). So any track
you have the rights to can be used instead: copy it there. Short tracks are looped.
Levels, optional, in video.yaml:   music: {under: -33, alone: -18}     (LUFS; the voice is at -14)

compose() is plain synthesis (no samples, no AI model): slow pads in D major, a soft bass and
bell-like notes, with reverb. It needs the voice track of a previous render: the moments without
voice get a fuller texture and end on the home chord.
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import numpy as np
import scipy.signal as sig
import yaml

import voice_clean as vc

SR = vc.SR
GAP = 3.0            # s without voice before the music comes up
UNDER, ALONE = -33.0, -18.0
DOWN, UP = 1.2, 1.5  # s: ramps; the music is down again 0.3 s before the voice

D = {"D": (38, 57, 62, 64, 66, 69), "Bm": (35, 54, 57, 62, 64, 69), "G": (31, 55, 59, 62, 66, 69),
     "A": (33, 52, 57, 59, 64, 69), "Em": (40, 55, 59, 62, 66, 67)}
VERSE = ("D", "Bm", "G", "A", "D", "Em", "G", "A")


def stereo(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "2", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64).reshape(-1, 2)


def write(path: Path, x: np.ndarray, af: str = "anull"):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-af", af, "-ar", str(SR), "-c:a", "pcm_s16le", str(path)],
                   input=x.astype(np.float32).tobytes(), check=True)


def gaps(voice: np.ndarray, total: float) -> list[tuple[float, float]]:
    """Stretches without voice, at least GAP seconds long."""
    edge = [0.0] + [t for p in vc.phrases(voice) for t in p] + [total]
    return [(float(a), float(b)) for a, b in zip(edge[::2], edge[1::2]) if b - a >= GAP]


# ------------------------------------------------------------------ mix
def envelope(n: int, free, total: float) -> np.ndarray:
    """0 under the voice, 1 where it is silent, with smooth ramps inside the gaps."""
    t, e = np.arange(n) / SR, np.zeros(n)
    for a, b in free:
        rise = np.ones(n) if a <= 0 else np.clip((t - a - 0.2) / UP, 0, 1)
        fall = np.ones(n) if b >= total - 0.05 else np.clip((b - 0.3 - t) / DOWN, 0, 1)
        e = np.maximum(e, np.minimum(rise, fall))
    return e * e * (3 - 2 * e)


def mix(voice_file: Path, music_file: Path, out: Path, total: float,
        under: float = UNDER, alone: float = ALONE) -> list[tuple[float, float]]:
    n = int(total * SR)
    v = vc.read(voice_file)
    v = np.pad(v, (0, max(0, n - len(v))))[:n]
    m = stereo(music_file)
    m = np.tile(m, (int(np.ceil(n / len(m))), 1))[:n]
    free = gaps(v, total)
    e = envelope(n, free, total)

    def level(mask):                                  # loudness of the music in part of the video
        part = m[mask].mean(1)
        return vc.loudness(part)[0] if len(part) > SR else vc.loudness(m.mean(1))[0]
    g = (under - level(e < 0.02)) * (1 - e) + (alone - level(e > 0.98)) * e
    t = np.arange(n) / SR
    fade = np.clip(t / 0.8, 0, 1) * np.clip((total - t) / 3.0, 0, 1)
    y = v[:, None] + m * (10 ** (g / 20) * fade)[:, None]
    write(out, y, f"aresample=192000,alimiter=limit=0.81:attack=4:release=80:level=0:latency=1,aresample={SR}")
    return free


# ------------------------------------------------------------------ compose
def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def plan(total, free):
    """(start, length, chord, full) for the whole piece: full = no voice there."""
    out, t, k = [], 0.0, 0
    spans = []
    for a, b in free:
        if a > t:
            spans.append((t, a, False))
        spans.append((a, b, True))
        t = b
    if t < total:
        spans.append((t, total, False))
    for a, b, full in spans:
        if full:
            names = ("D", "D") if a <= 0 else ("G", "A", "D", "D") if b >= total - 0.05 else ("G", "D")
        else:
            cnt = max(1, round((b - a) / 10))
            names = [VERSE[(k + i) % len(VERSE)] for i in range(cnt)]
            k += cnt
            names[-1] = "A"                           # leads into what follows
        step = (b - a) / len(names)
        out += [(a + i * step, step, c, full) for i, c in enumerate(names)]
    return out


def compose(total: float, free, seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    tail = 6.0
    n = int((total + tail) * SR)
    pad, bells = np.zeros((n, 2)), np.zeros((n, 2))

    def add(buf, t0, wave, pan, amp):
        i = int(t0 * SR)
        wave = wave[:n - i]
        buf[i:i + len(wave), 0] += wave * amp * np.cos((pan + 1) * np.pi / 4)
        buf[i:i + len(wave), 1] += wave * amp * np.sin((pan + 1) * np.pi / 4)

    def bell(f, length=3.2):
        t = np.arange(int(length * SR)) / SR
        w = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d)
                for r, a, d in ((1, 1, 1.5), (2, .28, 3.0), (3, .10, 5.0), (4.02, .05, 9.0)))
        return w * np.clip(t / 0.012, 0, 1) * np.clip((length - t) / 0.3, 0, 1)

    chords = plan(total, free)
    for c, (t0, length, name, full) in enumerate(chords):
        notes = D[name]
        blend = min(2.5, length * 0.45)               # chords melt into each other
        t = np.arange(int((length + blend) * SR)) / SR
        env = np.minimum(np.clip(t / blend, 0, 1), np.clip((length + blend - t) / blend, 0, 1))
        env = np.sin(env * np.pi / 2) ** 2
        for j, midi in enumerate(notes):
            f = hz(midi)
            if j == 0:
                w = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
                add(pad, t0, w * env, 0, 0.13)
                continue
            for side, cents in ((-0.7, -4), (0.7, 4)):
                fd, ph = f * 2 ** (cents / 1200), rng.uniform(0, 2 * np.pi, 7)
                bright = 0.7 if full else 1.3         # softer overtones under the voice
                slow = 1 + 0.18 * np.sin(2 * np.pi * rng.uniform(0.07, 0.16) * t + ph[0])
                w = sum(np.sin(2 * np.pi * fd * h * t + ph[h]) / h ** (1 + bright) for h in range(1, 7))
                add(pad, t0, w * env * slow, side, 0.085 * (f / 220) ** 0.25)
        # bells: a steady rising figure without voice, a few scattered notes under it
        steps = max(4, round(length / 0.42)) if full else max(4, round(length / 0.625))
        scale = [m + 12 for m in notes[1:]] + [notes[2] + 24]
        for s in range(steps):
            if not full and rng.random() > 0.22:
                continue
            i = (s % len(scale)) if full else rng.integers(len(scale))
            amp = (0.42 + 0.14 * (s % 3 == 0)) if full else 0.16
            at = t0 + s * length / steps
            if at < total - 2.5:
                add(bells, at, bell(hz(scale[i])), rng.uniform(-0.6, 0.6), amp * rng.uniform(0.8, 1.1))

    lp = sig.butter(2, 2600, "low", fs=SR, output="sos")
    dry = sig.sosfilt(lp, pad, axis=0) + bells
    # reverb: a dark, decaying noise tail, different left and right
    tr = np.arange(int(3.8 * SR)) / SR
    ir = rng.normal(size=(len(tr), 2)) * np.exp(-tr * 1.7)[:, None] * np.clip(tr / 0.03, 0, 1)[:, None]
    ir = sig.sosfilt(sig.butter(1, 3200, "low", fs=SR, output="sos"), ir, axis=0)
    ir = sig.sosfilt(sig.butter(2, 180, "high", fs=SR, output="sos"), ir, axis=0)
    ir /= np.sqrt((ir ** 2).sum(0))
    send = 0.45 * pad + 1.1 * bells
    wet = np.stack([sig.fftconvolve(send[:, i], ir[:, i])[:n] for i in (0, 1)], axis=1)
    y = sig.sosfilt(sig.butter(2, 35, "high", fs=SR, output="sos"), dry + 0.55 * wet, axis=0)
    y = y[:int(total * SR)]
    return y * 0.5 / np.abs(y).max()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--lang", default="it")
    ap.add_argument("--seed", type=int, default=1, help="another number gives another variation")
    a = ap.parse_args()
    vdir = a.video.resolve()
    voice = vdir / "build" / f"voice.{a.lang}.wav"
    if not voice.exists():
        raise SystemExit(f"{voice} not found: render the whole video with your voice first")
    v = vc.read(voice)
    total = len(v) / SR
    free = gaps(v, total)
    print("no voice, music comes up:", ", ".join(f"{x:.1f}-{y:.1f} s" for x, y in free))
    out = vdir / "audio" / f"music.{a.lang}.wav"
    write(out, compose(total, free, a.seed))
    meta = yaml.safe_load((vdir / "video.yaml").read_text(encoding="utf-8"))
    print(f"==> {out}  ({meta.get('slug', vdir.name)}, {total:.0f} s)\nNow: python tools/render.py {a.video} --final --mux-only")


if __name__ == "__main__":
    main()
