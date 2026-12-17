"""Recorded narration takes (one audio segment per beat), shared by present.py and render.py.

present.py records your voice while you advance the beats by hand and stores, for each
beat, where its audio lies in a session recording and how long you spoke:

  audio/takes.<lang>.json      {"beats": {beat_id: {file, start, end, silent}},
                                "sessions": {file: {rate, offset}}}
  audio/takes/<lang>/*.wav     raw session recordings (mono, labelled 48 kHz)

start/end are seconds of system clock since the session began. The microphone's real
sample rate can differ from 48 kHz (about +3% under WSLg): samples = offset + rate * t,
so each session is resampled to a true 48 kHz before it is cut.

render.py then renders every beat exactly as long as you spoke it (env BEAT_TIMINGS,
read by BeatScene) and rebuilds one voice track by placing each beat's audio at the
start time of that beat in the render.
"""
from __future__ import annotations

import json
import os
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48000
FADE = 0.015  # s, fade at every cut so segments never click


def takes_file(vdir: Path, lang: str) -> Path:
    return vdir / "audio" / f"takes.{lang}.json"


def load(vdir: Path, lang: str) -> dict:
    f = takes_file(vdir, lang)
    if not f.exists():
        return {"lang": lang, "beats": {}}
    return json.loads(f.read_text(encoding="utf-8"))


def save(vdir: Path, lang: str, data: dict) -> None:
    f = takes_file(vdir, lang)
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, f)


def durations(data: dict) -> dict[str, float]:
    return {bid: round(t["end"] - t["start"], 3) for bid, t in data["beats"].items()}


def write_timings(vdir: Path, lang: str, out: Path) -> Path | None:
    """Beat durations for BeatScene (env BEAT_TIMINGS), or None if nothing was recorded."""
    data = load(vdir, lang)
    if not data["beats"]:
        return None
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(durations(data), indent=1), encoding="utf-8")
    return out


def _read(vdir: Path, rel: str, clock: dict, cache: dict) -> tuple[np.ndarray, float]:
    """Session audio at a true 48 kHz, and the sample index of session time 0."""
    if rel not in cache:
        src = vdir / "audio" / rel
        rate, offset = clock.get("rate", SR), clock.get("offset", 0.0)
        path = src
        if abs(rate / SR - 1) > 1e-3:
            path = vdir / "build" / "voice-cache" / f"{src.stem}.{int(rate)}.wav"
            if not path.exists() or path.stat().st_mtime < src.stat().st_mtime:
                path.parent.mkdir(parents=True, exist_ok=True)
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af",
                                f"asetrate={rate},aresample={SR}:filter_size=64:phase_shift=10:cutoff=0.97", "-ar", str(SR),
                                str(path)], check=True)
        with wave.open(str(path)) as w:
            if w.getframerate() != SR or w.getnchannels() != 1 or w.getsampwidth() != 2:
                raise ValueError(f"{path}: expected 48 kHz mono 16-bit")
            audio = np.frombuffer(w.readframes(w.getnframes()), np.int16)
        cache[rel] = (audio, offset * SR / rate)
    return cache[rel]


def assemble(vdir: Path, scenes: list[str], lang: str, out: Path) -> list[str]:
    """Build the voice track for the rendered scenes; returns warnings for the author."""
    data = load(vdir, lang)
    beats, cache, warnings, missing = data["beats"], {}, [], []
    placed, offset = [], 0.0
    for s in scenes:
        cf = vdir / "build" / "cues" / f"{s}.{lang}.json"
        if not cf.exists():
            warnings.append(f"{s}: no cue file, scene skipped")
            continue
        d = json.loads(cf.read_text(encoding="utf-8"))
        for c in d["cues"]:
            take = beats.get(c["id"])
            spoken = str(c.get("text") or "").strip()
            if take is None:
                if spoken:
                    missing.append(c["id"])
                continue
            if take.get("silent") or not spoken:
                continue
            clock = data.get("sessions", {}).get(take["file"], {})
            audio, zero = _read(vdir, take["file"], clock, cache)
            a, b = int(zero + take["start"] * SR), int(zero + take["end"] * SR)
            seg = audio[max(a, 0):b].astype(np.float32)
            n = min(len(seg), int(c["duration"] * SR))
            seg = seg[:n]
            f = min(int(FADE * SR), n // 2)
            if f:
                ramp = np.linspace(0, 1, f, dtype=np.float32)
                seg[:f] *= ramp
                seg[-f:] *= ramp[::-1]
            placed.append((int((offset + c["start"]) * SR), seg))
            extra = c["duration"] - (take["end"] - take["start"])
            if extra > 0.25:
                warnings.append(f"{c['id']}: the animation outlasts your reading by "
                                f"{extra:.1f}s (pause added)")
        offset += d["duration"]
    if missing:
        more = f" … (+{len(missing) - 6})" if len(missing) > 6 else ""
        warnings.insert(0, f"{len(missing)} beats not recorded yet, left silent: "
                           + ", ".join(missing[:6]) + more)

    track = np.zeros(int(offset * SR) + 1, np.float32)
    for pos, seg in placed:
        end = min(pos + len(seg), len(track))
        track[pos:end] += seg[:end - pos]
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(np.clip(track, -32768, 32767).astype(np.int16).tobytes())
    return warnings
