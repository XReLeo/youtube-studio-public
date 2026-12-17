#!/usr/bin/env python
"""Match one long recording of the narration to the beats, so render.py can follow your voice.

  python tools/voice_align.py videos_personal/NN-slug recording.wav            # clean + match
  python tools/voice_align.py videos_personal/NN-slug recording.wav --raw      # don't clean it
  python tools/voice_align.py videos_personal/NN-slug recording.wav --set tr-4=154.2   # fix one beat

Use it when you recorded in another app, in one go, instead of with present.py. Read the whole
script in order, with a short pause between beats. Reading along with the draft works best: the
tool finds by itself how far the recording is shifted from the video and uses the cue times.

How: the recording is split at the pauses; each beat gets the run of phrases whose length fits
its number of syllables and whose start fits the draft's cue. No speech recognition: it can't
notice wrong or repeated words, so it prints every match; check the lines marked "?".

Result: audio/takes.<lang>.json and audio/takes/<lang>/<name>.clean.wav, the same files
present.py makes. Then `render.py` makes every beat as long as you spoke it and adds the voice.
Pauses longer than --max-pause are shortened. A previous takes file is kept as *.bak.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import unicodedata
from pathlib import Path

import numpy as np
import yaml

import takes as takes_mod
import voice_clean as vc

LEAD = 0.15   # s kept before the first sound of a beat
TAIL = 0.35   # s always kept after its last sound
DIGITS = 2.3  # syllables per spoken digit, about right for years and large numbers


def syllables(text: str) -> float:
    """Rough count: groups of vowels, plus digits."""
    t = unicodedata.normalize("NFD", text.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return max(1.0, len(re.findall(r"[aeiouy]+", t)) + DIGITS * len(re.findall(r"\d", t)))


def draft_cues(vdir: Path, meta: dict, lang: str) -> dict[str, float]:
    """Start time of each beat in the last render, {} if any scene is missing."""
    out, offset = {}, 0.0
    for s in meta["scenes"]:
        f = vdir / "build" / "cues" / f"{s}.{lang}.json"
        if not f.exists():
            return {}
        d = json.loads(f.read_text(encoding="utf-8"))
        out.update({c["id"]: offset + c["start"] for c in d["cues"]})
        offset += d["duration"]
    return out


def find_offset(starts, cues):
    """Shift that makes phrase starts meet the cues; (shift, mean misfit, median misfit)."""
    def miss(o):
        return np.minimum(np.abs(starts[None] - cues[:, None] - o).min(1), 1.5)
    best = min(np.arange(-60, 120, 0.05), key=lambda o: miss(o).mean())
    return float(best), float(miss(best).mean()), float(np.median(miss(best)))


def match(ph, need, cue=None):
    """First phrase of every beat (dynamic programming). ph: phrases; need: syllables per beat;
    cue: expected start of each beat in the recording, or None."""
    n, m = len(need), len(ph)
    if m < n:
        raise SystemExit(f"only {m} phrases for {n} beats: pause a little between beats, or lower --gap")
    a, b = np.array(ph).T
    said = np.r_[0, np.cumsum(b - a)]
    per = said[-1] / need.sum()                              # seconds per syllable, this speaker
    before = np.r_[9, a[1:] - b[:-1]]                        # pause before each phrase
    cost, back = np.full((n + 1, m + 1), np.inf), np.zeros((n + 1, m + 1), int)
    cost[0, 0] = 0
    for i in range(1, n + 1):
        for e in range(i, m + 1):                            # beat i-1 = phrases j..e-1
            j = np.arange(i - 1, e)
            c = cost[i - 1, j] + (np.log((said[e] - said[j]) / (per * need[i - 1])) / 0.22) ** 2
            c = c + 2 * np.clip(0.6 - before[j], 0, None) / 0.35
            if cue is not None:
                c = c + np.minimum(((a[j] - cue[i - 1]) / 0.8) ** 2, 25)
            k = int(np.argmin(c))
            cost[i, e], back[i, e] = c[k], j[k]
    first, e = [], m
    for i in range(n, 0, -1):
        e = back[i, e]
        first.append(int(e))
    return first[::-1], per


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("recording", type=Path)
    ap.add_argument("--lang", default="it")
    ap.add_argument("--raw", action="store_true", help="use the recording as it is, without voice_clean")
    ap.add_argument("--gap", type=float, default=0.22, help="shortest pause (s) that separates two phrases")
    ap.add_argument("--max-pause", type=float, default=1.6, help="longest pause (s) kept between beats")
    ap.add_argument("--free", action="store_true", help="ignore the draft's cue times")
    ap.add_argument("--set", action="append", default=[], metavar="BEAT=SECONDS",
                    help="start of a beat in the recording, when the match is wrong (repeatable)")
    ap.add_argument("--dry-run", action="store_true", help="only print the match")
    a = ap.parse_args()

    vdir = a.video.resolve()
    meta = yaml.safe_load((vdir / "video.yaml").read_text(encoding="utf-8"))
    narr = yaml.safe_load((vdir / f"narration.{a.lang}.yaml").read_text(encoding="utf-8"))["beats"]
    beats = [(b["id"], " ".join(str(b["text"]).split())) for b in narr if str(b.get("text") or "").strip()]
    ids = [b for b, _ in beats]

    x = vc.read(a.recording)
    ph = vc.phrases(x, gap=a.gap)
    need = np.array([syllables(t) for _, t in beats])
    # The video you read along with: the last render, or, when that one already follows this
    # recording, the draft remembered in the takes file. The one that fits better wins.
    cue, along = None, {}
    old = takes_mod.load(vdir, a.lang).get("read_along", {})
    begins = np.array([p[0] for p in ph])
    for cues in ([] if a.free else [draft_cues(vdir, meta, a.lang), old]):
        if all(i in cues for i in ids):
            want = np.array([cues[i] for i in ids])
            fit = find_offset(begins, want)
            if fit[2] < 0.5 and (cue is None or fit[1] < best[1]):
                best, cue, along = fit, want + fit[0], {i: round(cues[i], 2) for i in ids}
    if cue is not None:
        print(f"read along with the draft, shifted by {best[0]:.2f} s (typical difference {best[2]:.2f} s)")
    if cue is None:
        print("no match with the draft's cue times: using phrase lengths and pauses only")

    first, per = match(ph, need, cue)
    start = [ph[k][0] for k in first]
    stop = [ph[k - 1][1] for k in first[1:]] + [ph[-1][1]]
    for item in a.set:
        bid, _, t = item.partition("=")
        if bid not in ids:
            raise SystemExit(f"--set: no spoken beat '{bid}'")
        i, t = ids.index(bid), float(t)
        start[i] = t
        if i:
            stop[i - 1] = max([min(p[1], t) for p in ph if p[0] < t] or [t])
    if any(s >= e for s, e in zip(start, stop)) or start != sorted(start):
        raise SystemExit("beats out of order: check the --set values")

    out, odd = {}, 0
    order = [b["id"] for b in narr]
    print(f"\n{'beat':8}{'start':>8}{'spoken':>8}{'pace':>6}  narration")
    for i, (bid, text) in enumerate(beats):
        s = max(0.0, start[i] - LEAD)
        follows = i + 1 < len(beats) and order.index(ids[i + 1]) == order.index(bid) + 1
        e = stop[i] + max(TAIL, a.max_pause - LEAD)
        if i + 1 < len(beats):
            e = min(e, max(start[i + 1] - LEAD, stop[i]))
        if not follows:
            e = min(e, stop[i] + 0.9)                        # a silent beat comes next
        said = sum(min(q, stop[i]) - max(p, start[i]) for p, q in ph if q > start[i] and p < stop[i])
        pace = said / (per * need[i])
        mark = "?" if not 0.65 < pace < 1.5 or (cue is not None and abs(start[i] - cue[i]) > 1.2) else " "
        odd += mark == "?"
        out[bid] = {"start": round(s, 3), "end": round(min(e, len(x) / vc.SR), 3), "silent": False}
        print(f"{bid:8}{start[i]:8.2f}{stop[i] - start[i]:8.2f}{pace:6.2f}{mark} {text[:70]}")
    print(f"\n{len(out)} beats, {odd} to check ('?')")
    if a.dry_run:
        return

    rel = f"takes/{a.lang}/{a.recording.stem}.{'raw' if a.raw else 'clean'}.wav"
    if a.raw:
        vc.write(vdir / "audio" / rel, x)
    else:
        vc.report(x, vc.phrases(x), "before")
        y, spans = vc.clean(x)
        vc.write(vdir / "audio" / rel, y)
        vc.report(y, spans, "after ")
    old = takes_mod.takes_file(vdir, a.lang)
    if old.exists():
        shutil.copy(old, old.with_suffix(".json.bak"))
    takes_mod.save(vdir, a.lang, {"lang": a.lang, "beats": {k: {"file": rel, **v} for k, v in out.items()},
                                  "sessions": {rel: {"rate": vc.SR, "offset": 0.0}},
                                  "read_along": along})
    print(f"==> {old}\nNow: python tools/render.py {a.video} --lang {a.lang}")


if __name__ == "__main__":
    main()
