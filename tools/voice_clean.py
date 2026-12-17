#!/usr/bin/env python
"""Clean a voice recording: noise, harsh "s"/"f", clicks and breaths, tone, uneven volume.

  python tools/voice_clean.py IN.wav OUT.wav                 # any file ffmpeg can read
  python tools/voice_clean.py IN.wav OUT.wav --tone 0.5 --lufs -16
  python tools/voice_clean.py IN.wav OUT.wav --report        # only measure IN, write nothing

Everything runs on this computer with numpy, scipy and ffmpeg. OUT is 48 kHz mono 16-bit and has
exactly the timing of IN, so beat times found on one are valid on the other.

Steps, in order:
  1. band limit     rumble below 70 Hz; hiss, whine and breath blasts above 15 kHz
  2. denoise        the noise is learned from the quietest moments, then subtracted gently
  3. level          evens out loud and quiet phrases, then light compression
  4. tone           moves the average spectrum towards that of natural speech (LTASS)
  5. de-ess         holds back bursts of high frequencies, only while they last
  6. pauses         breaths, clicks and room noise between phrases go down by --pause-db
  7. loudness       to --lufs, peaks limited to -1.5 dB
"""
from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

import numpy as np
import scipy.signal as sig

SR = 48000
WIN, HOP = 1024, 256
PEAK_DB = -1.5
# Long-term average speech spectrum, 1/3 octave (Byrne et al. 1994, J. Acoust. Soc. Am. 96, 2108)
LTASS = {100: 54.4, 125: 57.7, 160: 56.8, 200: 60.2, 250: 60.3, 315: 59.0, 400: 62.1, 500: 62.1,
         630: 60.5, 800: 56.8, 1000: 53.7, 1250: 53.0, 1600: 52.0, 2000: 48.7, 2500: 48.1,
         3150: 46.8, 4000: 45.6, 5000: 44.5, 6300: 44.3, 8000: 43.7, 10000: 43.4, 12500: 41.3}


def db(p):
    return 10 * np.log10(np.maximum(p, 1e-14))


def read(path: Path) -> np.ndarray:
    """Any audio file as 48 kHz mono float."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR),
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def phrases(x: np.ndarray, gap: float = 0.25, shortest: float = 0.25) -> list[tuple[float, float]]:
    """(start, end) in seconds of each stretch of speech. Pauses under `gap` s do not split;
    anything under `shortest` s, or never louder than a breath, is not speech."""
    y = sig.sosfiltfilt(sig.butter(4, [120, 5000], "band", fs=SR, output="sos"), x)
    h = SR // 100
    e = db((y[:len(y) // h * h].reshape(-1, h) ** 2).mean(1))
    e = np.convolve(e, np.ones(3) / 3, "same")
    loud, quiet = np.percentile(e, 95), np.percentile(e, 10)
    on = np.diff(np.r_[0, (e > max(loud - 26, quiet + 12)).astype(int), 0])
    out: list[list[int]] = []
    for a, b in zip(np.where(on == 1)[0], np.where(on == -1)[0]):
        if out and a - out[-1][1] < gap * 100:
            out[-1][1] = b
        else:
            out.append([a, b])
    return [(a / 100, b / 100) for a, b in out
            if b - a >= shortest * 100 and e[a:b].max() > loud - 15]


def stft(x):
    return sig.stft(x, SR, nperseg=WIN, noverlap=WIN - HOP)


def istft(S, n):
    y = sig.istft(S, SR, nperseg=WIN, noverlap=WIN - HOP)[1]
    return np.pad(y, (0, max(0, n - len(y))))[:n]


def follow(g_db: np.ndarray, attack: float, release: float) -> np.ndarray:
    """Smooth a gain curve in dB: fast when it goes down (attack), slow when it comes back."""
    a, r = np.exp(-HOP / SR / attack), np.exp(-HOP / SR / release)
    out, y = np.empty_like(g_db), 0.0
    for i, v in enumerate(g_db):
        k = a if v < y else r
        y = k * y + (1 - k) * v
        out[i] = y
    return out


def denoise(S, strength_db):
    P = np.abs(S) ** 2
    level = P.sum(0)
    noise = P[:, level <= np.percentile(level, 8)].mean(1, keepdims=True)
    floor, G, prev = 10 ** (-strength_db / 20), np.empty_like(P), None
    for i in range(P.shape[1]):                      # decision-directed Wiener filter
        post = P[:, i:i + 1] / (noise + 1e-20)
        prior = np.maximum(post - 1, 0) if prev is None else 0.96 * prev + 0.04 * np.maximum(post - 1, 0)
        g = np.maximum(prior / (1 + prior), floor)
        prev = g ** 2 * post
        G[:, i:i + 1] = g
    return S * G


def deess(S, f, speech):
    """Each band may exceed its own typical (median) level in speech by `room` dB, measured against
    the voice; what is above is turned down 4:1, at most `most` dB, only while it lasts."""
    P = np.abs(S) ** 2
    ref = np.percentile(db(P[(f > 200) & (f < 4000)].sum(0))[speech], 75)   # level of the voice
    S = S.copy()
    for lo, hi, below, most in ((4500, 9500, 10, 14), (9500, 15500, 17, 20)):
        band = db(P[(f >= lo) & (f < hi)].sum(0))
        over = np.maximum(band - (ref - below), 0) * 0.75
        g = follow(-np.minimum(over, most), 0.002, 0.03)
        g = np.minimum(g, np.r_[g[1:], 0])                                   # look ahead one frame
        edge = np.interp(f, [lo * 0.85, lo, hi, hi * 1.15], [0, 1, 1, 0 if hi < 12000 else 1])
        S *= 10 ** (np.outer(edge, g) / 20)
    return S


def tone_curve(S, f, speech, strength):
    """EQ in dB per STFT bin, and the measured distance from natural speech per 1/3 octave."""
    c = np.array(list(LTASS))
    P = np.abs(S[:, speech]) ** 2
    L = np.array([db(P[(f >= k / 2 ** (1 / 6)) & (f < k * 2 ** (1 / 6))].sum(0).mean()
                     if ((f >= k / 2 ** (1 / 6)) & (f < k * 2 ** (1 / 6))).any() else np.nan) for k in c])
    d = L - np.array(list(LTASS.values()))
    ok = ~np.isnan(d)
    c, d = c[ok], d[ok]
    d -= np.median(d[(c >= 250) & (c <= 4000)])
    want = np.convolve(np.pad(-d, 1, "edge"), [0.15, 0.7, 0.15], "valid")
    want = np.clip(want * strength, -9, 5)
    return np.interp(np.log(np.maximum(f, 20)), np.log(c), want), dict(zip(c.tolist(), d.round(1).tolist()))


def gate(n, spans, down_db, pre=0.08, post=0.18):
    """Gain per STFT frame: 0 dB in speech, -down_db in pauses, 60 ms ramps."""
    t = np.arange(n) * HOP / SR
    g = np.full(n, -float(down_db))
    for a, b in spans:
        edge = np.maximum(a - pre - t, t - b - post) / 0.06
        g = np.maximum(g, -down_db * np.clip(edge, 0, 1))
    return g


def ride(x, spans, reach=6.0):
    """One gain per phrase towards the median phrase level, at most +-reach dB."""
    lev = np.array([db((x[int(a * SR):int(b * SR)] ** 2).mean()) for a, b in spans])
    g = np.clip((np.median(lev) - lev) * 0.8, -reach, reach)
    t = np.array([v for s in spans for v in s])
    return np.interp(np.arange(len(x)) / SR, t, np.repeat(g, 2)), lev


def loudness(x) -> tuple[float, float]:
    """(integrated LUFS, true peak dB)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", "1",
                        "-i", "-", "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"],
                       input=x.astype(np.float32).tobytes(), capture_output=True).stderr.decode()
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", r)[-1])


def ffilter(x, af):
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-af", af, "-ar", str(SR), "-f", "f32le", "-"],
                       input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    y = np.frombuffer(r, np.float32).astype(np.float64)
    return np.pad(y, (0, max(0, len(x) - len(y))))[:len(x)]


def report(x, spans, name):
    f, t, S = stft(x)
    P = np.abs(S) ** 2
    speech = gate(S.shape[1], spans, 1, 0, 0) > -0.5
    lufs, peak = loudness(x)
    pause = gate(S.shape[1], spans, 1, 0.2, 0.3) < -0.99
    body = db(P[(f > 200) & (f < 4000)].sum(0))[speech]
    harsh = db(P[(f > 4500) & (f < 20000)].sum(0))[speech]
    _, d = tone_curve(S, f, speech, 1)
    lev = [db((x[int(a * SR):int(b * SR)] ** 2).mean()) for a, b in spans]
    print(f"{name}: {lufs:.1f} LUFS, peak {peak:.1f} dB | speech to pause {np.mean(body) - np.mean(db(P.sum(0))[pause]):.0f} dB"
          f" | harshest highs vs voice {np.percentile(harsh, 99) - np.percentile(body, 90):+.1f} dB"
          f" | phrase level spread {np.std(lev):.1f} dB")
    print("   tone vs natural speech (dB):", " ".join(f"{k}:{v:+.0f}" for k, v in d.items()))


def clean(x, noise_db=14.0, tone=0.75, pause_db=24.0, lufs=-14.0):
    spans = phrases(x)
    if not spans:
        raise SystemExit("no speech found in the recording")
    n = len(x)
    x = sig.sosfiltfilt(sig.butter(2, 70, "high", fs=SR, output="sos"), x)
    x = sig.sosfiltfilt(sig.butter(6, 15000, "low", fs=SR, output="sos"), x)
    y = istft(denoise(stft(x)[2], noise_db), n)
    g, _ = ride(y, spans)
    y = y * 10 ** (g / 20)
    y *= 10 ** ((-20 - loudness(y)[0]) / 20)         # known level, so the compressor acts as intended
    y = ffilter(y, "acompressor=threshold=-20dB:ratio=2:attack=20:release=220:knee=6")
    # tone after the compressor, which lifts consonants with respect to vowels
    f, _, S = stft(y)
    speech = gate(S.shape[1], spans, 1, 0, 0) > -0.5
    for _ in range(2):                               # the de-esser and the EQ affect each other
        eq, _ = tone_curve(S, f, speech, tone)
        S = deess(S * 10 ** (eq / 20)[:, None], f, speech)
    y = istft(S * 10 ** (gate(S.shape[1], spans, pause_db) / 20), n)
    for _ in range(3):                               # gain + limiter until the target is met
        z = y * 10 ** ((lufs - loudness(y)[0]) / 20)
        y = ffilter(z, f"aresample=192000,alimiter=limit={10 ** ((PEAK_DB - 0.3) / 20):.4f}:attack=4:release=60:level=0:latency=1,aresample={SR}")
        if abs(loudness(y)[0] - lufs) < 0.2:
            break
    return y, spans


def write(path: Path, x):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "pcm_s16le", str(path)], input=x.astype(np.float32).tobytes(), check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", type=Path)
    ap.add_argument("out", type=Path, nargs="?")
    ap.add_argument("--noise-db", type=float, default=14, help="how far noise is turned down under the voice")
    ap.add_argument("--tone", type=float, default=0.75, help="0 = keep the microphone's tone, 1 = full correction")
    ap.add_argument("--pause-db", type=float, default=24, help="how far breaths and clicks in pauses go down")
    ap.add_argument("--lufs", type=float, default=-14, help="final loudness (YouTube plays at -14)")
    ap.add_argument("--report", action="store_true", help="only measure")
    a = ap.parse_args()
    x = read(a.src)
    report(x, phrases(x), "before")
    if a.report:
        return
    if a.out is None:
        ap.error("OUT is needed (or use --report)")
    if a.out.resolve() == a.src.resolve():
        ap.error("OUT must not be the original recording")
    y, spans = clean(x, a.noise_db, a.tone, a.pause_db, a.lufs)
    write(a.out, y)
    report(y, spans, "after ")
    print(f"==> {a.out}")


if __name__ == "__main__":
    main()
