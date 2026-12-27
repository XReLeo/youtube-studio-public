#!/usr/bin/env python
"""Present the video beat by beat, like slides, while recording your voice.

  python tools/present.py videos_personal/01-my-video              # from the first beat
  python tools/present.py videos_personal/01-my-video --resume     # first beat not recorded yet
  python tools/present.py videos_personal/01-my-video --scene Intro   # only one scene
  python tools/present.py videos_personal/01-my-video --from intro-3

Each beat plays its animation, then holds on its last frame until you press a key.
Keys (presentation clickers work: they send PageDown / PageUp):
  Space  →  PageDown  Enter   next beat (saves the take of this one)
  ←  PageUp  Backspace        back: redo the previous beat
  R                           redo the current beat
  P  B                        pause (the current beat restarts when you resume)
  F                           fullscreen
  Esc  Q                      quit (beats already advanced past are saved)

Beats without narration (silent) advance on their own.
If the microphone stops or loses audio mid-session, the presenter notices within a few seconds:
it drops the takes that may be affected, starts a new recording and asks you to redo from there.
You can re-record any beat later: run again with --from <id>; new takes replace old ones.

Then `python tools/render.py videos_personal/NN-slug --final` renders every beat exactly as long as
you spoke it and muxes your voice. Needs a draft render first (what you see here).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import threading
import time
import wave
from datetime import datetime
from pathlib import Path

import numpy as np
import yaml

import takes as takes_mod

ROOT = Path(__file__).resolve().parent.parent
SR = takes_mod.SR
LATENCY = 0.03  # s: capture buffer delay; cuts fall in the pauses between beats anyway
W, VH, PANEL = 1280, 720, 250
H = VH + PANEL
DEBOUNCE = 0.3  # s: ignore a second "next" right after a beat starts (double clicks)

# brand palette (kept in sync with brand/theme.py; importing it would load manim)
BG = (15, 17, 21)
RAISED = (24, 27, 34)
GRID = (38, 42, 51)
INK = (245, 239, 227)
MUTED = (158, 165, 176)
AMBER = (255, 170, 43)
CORAL = (255, 91, 63)
TEAL = (34, 199, 181)

KEY_NEXT = {"space", "right", "page down", "return", "down", "enter"}
KEY_BACK = {"left", "page up", "backspace", "up"}


# ------------------------------------------------------------------ media
def rel(p: Path) -> str:
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)


def probe(path: Path) -> tuple[float, float]:
    """(fps, duration) of a video."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=r_frame_rate:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    num, den = d["streams"][0]["r_frame_rate"].split("/")
    return float(num) / float(den), float(d["format"]["duration"])


class Clip:
    """Frames of one beat, decoded by ffmpeg in the background."""

    def __init__(self, path: Path, start: float, dur: float):
        self.n = W * VH * 3
        self.proc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", str(path),
             "-t", f"{dur:.3f}", "-vf", f"scale={W}:{VH}:flags=bicubic",
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        self.read = 0
        self.last = None
        self.done = False

    def _next(self):
        buf = bytearray()
        while len(buf) < self.n:
            chunk = self.proc.stdout.read(self.n - len(buf))
            if not chunk:
                self.done = True
                return None
            buf += chunk
        self.read += 1
        return bytes(buf)

    def frame(self, idx: int):
        import pygame
        data = None
        while not self.done and self.read <= idx:
            d = self._next()
            if d is not None:
                data = d
        if data is not None:
            self.last = pygame.image.frombuffer(data, (W, VH), "RGB")
        return self.last

    def close(self):
        if self.proc.poll() is None:
            self.proc.kill()
        self.proc.wait()


class Recorder:
    """Microphone (PulseAudio via ffmpeg) to a WAV.

    The system clock is the reference: under WSLg the microphone delivers samples about 3%
    faster than its nominal 48 kHz, so sample counts can't be trusted as time. Every chunk
    logs (wall time, samples so far); fit() gives the true rate, which render.py uses to
    resample the voice and to find each beat's audio.

    health() watches the stream: if the samples stop or arrive much too slowly (the WSLg
    microphone can stall in the middle of a session), the presenter stops recording there
    instead of stamping takes that have no audio.
    """

    STALL = 2.5      # s without any audio: stalled (under CPU load WSLg delivers in bursts up to ~2 s)
    WINDOW = 6.0     # s over which the delivery rate is measured
    SLOW = 0.85      # below this fraction of the nominal rate: audio is being lost

    def __init__(self, path: Path, source: str):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path, self.source = path, source
        self.wav = wave.open(str(path), "wb")
        self.wav.setnchannels(1)
        self.wav.setsampwidth(2)
        self.wav.setframerate(SR)
        self.t0 = time.monotonic()
        self.proc = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-f", "pulse", "-sample_rate", str(SR), "-channels", "1",
             "-fragment_size", "1920", "-i", source, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.samples = 0
        self.level = 0.0
        self.anchors: list[tuple[float, int]] = []
        self.errors: list[str] = []
        self.lock = threading.Lock()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        # ffmpeg's messages must be read as they come: a full pipe would block it, and the audio
        threading.Thread(target=self._drain, daemon=True).start()

    def _drain(self):
        for line in self.proc.stderr:
            self.errors = (self.errors + [line.decode(errors="replace").strip()])[-5:]

    def _run(self):
        while True:
            data = self.proc.stdout.read(1920)
            if not data:
                break
            self.wav.writeframes(data)
            a = np.frombuffer(data[: len(data) // 2 * 2], np.int16).astype(np.float32)
            with self.lock:
                self.samples += len(a)
                self.anchors.append((time.monotonic() - self.t0, self.samples))
                self.level = float(np.sqrt((a * a).mean())) / 32768 if len(a) else 0.0

    def now(self) -> float:
        """Session time (s), the clock every take is stamped with."""
        return time.monotonic() - self.t0 + LATENCY

    def health(self) -> str | None:
        """None if audio is arriving at the expected pace, else what is wrong."""
        now = time.monotonic() - self.t0
        if self.proc.poll() is not None:
            return "the recorder stopped" + (f": {self.errors[-1]}" if self.errors else "")
        with self.lock:
            if not self.anchors:
                return None
            t1, n1 = self.anchors[-1]
            if now - t1 > self.STALL:
                return f"no audio for {now - t1:.1f} s"
            if now < self.WINDOW + 1.0:  # let the stream settle first
                return None
            k = len(self.anchors) - 1
            while k > 0 and self.anchors[k][0] > now - self.WINDOW:
                k -= 1
            t0, n0 = self.anchors[k]
        if t1 - t0 > 0.5 * self.WINDOW and (n1 - n0) / (t1 - t0) < self.SLOW * SR:
            return f"audio arriving at {(n1 - n0) / (t1 - t0) / SR:.0%} of its speed"
        return None

    def fit(self, until: float | None = None) -> dict:
        """samples ≈ offset + rate * session_time, from the chunk arrival log (up to `until`)."""
        with self.lock:
            pts = [p for p in self.anchors if until is None or p[0] <= until]
            pts = np.array(pts[::5] or [(0.0, 0)], dtype=np.float64)
        if len(pts) < 50:  # under ~5 s: not enough to measure, trust the nominal rate
            return {"rate": float(SR), "offset": float(pts[-1, 1] - SR * pts[-1, 0])}
        rate, offset = np.polyfit(pts[:, 0], pts[:, 1], 1)
        return {"rate": round(float(rate), 2), "offset": round(float(offset), 1)}

    def wait_ready(self, timeout=4.0):
        t = time.monotonic()
        while self.samples == 0:
            if self.proc.poll() is not None or time.monotonic() - t > timeout:
                time.sleep(0.1)  # let _drain collect ffmpeg's last words
                sys.exit(f"no audio from the microphone (source '{self.source}'). "
                         + " ".join(self.errors))
            time.sleep(0.05)

    def stop(self):
        self.proc.terminate()
        self.thread.join(timeout=2)
        self.wav.close()


# ------------------------------------------------------------------ beats
def load_beats(vdir: Path, meta: dict, lang: str, hq: bool) -> list[dict]:
    beats = []
    for s in meta["scenes"]:
        cf = vdir / "build" / "cues" / f"{s}.{lang}.json"
        name = f"{s}.{lang}.mp4" if hq else f"{s}.{lang}.draft.mp4"
        res = "1080p60" if hq else "480p15"
        clip = vdir / "build" / "media" / "videos" / "scenes" / res / name
        if not cf.exists() or not clip.exists():
            sys.exit(f"scene {s} not rendered yet: python tools/render.py {rel(vdir)}"
                     f"{' --final' if hq else ''} --lang {lang}")
        d = json.loads(cf.read_text(encoding="utf-8"))
        fps, dur = probe(clip)
        # Each animation is rendered as whole frames, so a clip with many short animations runs
        # a little longer than its cues (about 0.3% at 15 fps). Small gaps: stretch the cues to
        # the clip. Large gaps: the clip is from another render.
        if abs(dur - d["duration"]) > max(0.5, 0.02 * d["duration"]):
            sys.exit(f"scene {s}: the {res} clip ({dur:.1f}s) doesn't match the last cue file "
                     f"({d['duration']:.1f}s). Re-render it: python tools/render.py "
                     f"{rel(vdir)} --scene {s}{' --final' if hq else ''} --lang {lang}")
        k = dur / d["duration"] if d["duration"] else 1.0
        for c in d["cues"]:
            beats.append({**c, "start": c["start"] * k, "duration": c["duration"] * k,
                          "scene": s, "clip": clip, "fps": fps,
                          "text": " ".join(str(c.get("text") or "").split())})
    return beats


# ------------------------------------------------------------------ UI
def wrap(font, text: str, width: int, max_lines: int) -> list[str]:
    lines, cur = [], ""
    for w in text.split():
        t = f"{cur} {w}".strip()
        if font.size(t)[0] <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] += " …"
    return lines


def fmt(t: float) -> str:
    return f"{int(t // 60):02d}:{t % 60:04.1f}"


class Presenter:
    def __init__(self, vdir, lang, beats, first, last, source):
        import pygame
        self.pg = pygame
        self.vdir, self.lang, self.beats = vdir, lang, beats
        self.first, self.last = first, last
        self.i = first
        self.data = takes_mod.load(vdir, lang)
        self.source = source
        self.alert = ""
        self.new_session()
        self.recorded_now = 0

        pygame.init()
        pygame.display.set_caption(f"present · {vdir.name} · {lang}")
        self.screen = pygame.display.set_mode((W, H), pygame.RESIZABLE)
        self.base = pygame.Surface((W, H))
        font = str(ROOT / "brand" / "fonts" / "Inter.ttf")
        self.f_text = pygame.font.Font(font, 34)
        self.f_next = pygame.font.Font(font, 22)
        self.f_small = pygame.font.Font(font, 18)
        self.f_big = pygame.font.Font(font, 30)
        self.full = False

        self.state = "ready"
        self.clip = self.prefetch = None
        self.t_wall = self.t_audio = 0.0
        self.open_clip()

    def new_session(self):
        session = datetime.now().strftime("%Y%m%d-%H%M%S")
        self.rel = f"takes/{self.lang}/{session}.wav"
        k = 1
        while (self.vdir / "audio" / self.rel).exists():
            k += 1
            self.rel = f"takes/{self.lang}/{session}-{k}.wav"
        self.rec = Recorder(self.vdir / "audio" / self.rel, self.source)

    def recover(self, why: str) -> bool:
        """The microphone failed: drop the takes it spoiled, start a new recording, go back."""
        old, old_rel = self.rec, self.rel
        good = old.now() - Recorder.WINDOW - Recorder.STALL - 0.5  # audio trusted up to here
        bad = [bid for bid, t in self.data["beats"].items()
               if t["file"] == old_rel and t["end"] > good]
        for bid in bad:
            del self.data["beats"][bid]
        self.recorded_now -= len(bad)
        if any(t["file"] == old_rel for t in self.data["beats"].values()):
            self.data.setdefault("sessions", {})[old_rel] = old.fit(until=good)
        else:
            self.data.get("sessions", {}).pop(old_rel, None)
        takes_mod.save(self.vdir, self.lang, self.data)
        old.stop()
        index = {b["id"]: k for k, b in enumerate(self.beats)}
        redo = min([index[b] for b in bad if b in index] + [self.i])
        print(f"\nmicrophone problem at {self.beats[self.i]['id']}: {why}. "
              f"Dropped {len(bad)} take(s); new recording, redo from {self.beats[redo]['id']}.")
        try:
            self.new_session()
            self.rec.wait_ready()
        except SystemExit as e:
            print(e)
            return False
        self.goto(redo, play=False)
        self.state = "ready"
        self.alert = f"Microphone problem ({why})."
        return True

    # ---------------------------------------------------------- beat control
    def make_clip(self, i):
        b = self.beats[i]
        return Clip(b["clip"], b["start"], b["duration"])

    def open_clip(self):
        for c in (self.clip, self.prefetch):
            if c is not None:
                c.close()
        self.clip = self.make_clip(self.i)
        self.prefetch = self.make_clip(self.i + 1) if self.i + 1 <= self.last else None

    def start_beat(self):
        self.alert = ""
        self.state = "play"
        self.t_wall = time.monotonic()
        self.t_audio = self.rec.now()

    def save_take(self, silent_auto=False):
        b = self.beats[self.i]
        end = self.t_audio + b["duration"] if silent_auto else self.rec.now()
        self.data["beats"][b["id"]] = {
            "file": self.rel, "start": round(self.t_audio, 4), "end": round(end, 4),
            "silent": not b["text"], "scene": b["scene"],
        }
        self.data.setdefault("sessions", {})[self.rel] = self.rec.fit()
        takes_mod.save(self.vdir, self.lang, self.data)
        self.recorded_now += 1

    def advance(self, silent_auto=False):
        self.save_take(silent_auto)
        if self.i >= self.last:
            self.state = "done"
            return
        self.i += 1
        self.clip.close()
        self.clip, self.prefetch = self.prefetch, None
        if self.i + 1 <= self.last:
            self.prefetch = self.make_clip(self.i + 1)
        self.start_beat()

    def goto(self, i, play=True):
        self.i = max(self.first, min(i, self.last))
        self.open_clip()
        if play:
            self.start_beat()
        else:
            self.state = "paused"

    # ---------------------------------------------------------- input
    def key(self, name):
        st = self.state
        if name in ("escape", "q"):
            return False
        if name == "f":
            self.full = not self.full
            flags = self.pg.FULLSCREEN if self.full else self.pg.RESIZABLE
            self.screen = self.pg.display.set_mode((0, 0) if self.full else (W, H), flags)
        elif st == "ready":
            if name in KEY_NEXT:
                self.start_beat()
        elif st == "paused":
            if name in KEY_NEXT or name in ("p", "b"):
                self.goto(self.i)
            elif name in KEY_BACK:
                self.goto(self.i - 1, play=False)
        elif st == "play":
            if name in KEY_NEXT:
                if time.monotonic() - self.t_wall > DEBOUNCE:
                    self.advance()
            elif name in KEY_BACK:
                self.goto(self.i - 1)
            elif name == "r":
                self.goto(self.i)
            elif name in ("p", "b"):
                self.goto(self.i, play=False)
        elif st == "done":
            if name in KEY_BACK:
                self.goto(self.i)
        return True

    # ---------------------------------------------------------- drawing
    def draw(self):
        pg, s = self.pg, self.base
        b = self.beats[self.i]
        s.fill(BG)
        elapsed = time.monotonic() - self.t_wall if self.state == "play" else 0.0
        frame = self.clip.frame(int(elapsed * b["fps"]))
        if frame is not None:
            s.blit(frame, (0, 0))

        # animation progress: amber while the animation runs, then quiet
        anim = max(b.get("anim", 0.0), 0.01)
        pg.draw.rect(s, GRID, (0, VH, W, 6))
        if self.state == "play":
            frac = min(elapsed / anim, 1.0)
            pg.draw.rect(s, AMBER if frac < 1 else TEAL, (0, VH, int(W * frac), 6))

        # header
        y = VH + 16
        n_total = self.last - self.first + 1
        head = f"{b['scene']}  ·  {b['id']}  ·  {self.i - self.first + 1}/{n_total}"
        s.blit(self.f_small.render(head, True, MUTED), (24, y))
        if self.state == "play":
            rec = self.f_small.render(f"● REC  {fmt(elapsed)}", True, CORAL)
        else:
            rec = self.f_small.render("● mic", True, MUTED)
        s.blit(rec, (W - 330, y))
        lvl = min(1.0, self.rec.level * 6)
        pg.draw.rect(s, GRID, (W - 200, y + 4, 170, 12), border_radius=3)
        pg.draw.rect(s, TEAL if lvl < 0.9 else CORAL, (W - 200, y + 4, int(170 * lvl), 12),
                     border_radius=3)

        # what to say now, and what comes next
        y += 34
        if b["text"]:
            for line in wrap(self.f_text, b["text"], W - 48, 3):
                s.blit(self.f_text.render(line, True, INK), (24, y))
                y += 42
        else:
            s.blit(self.f_text.render("(silent, advances by itself)", True, MUTED), (24, y))
        if self.i + 1 <= self.last:
            nb = self.beats[self.i + 1]
            nxt = "→ " + (nb["text"] or "(silent)")
            line = wrap(self.f_next, nxt, W - 48, 1)[0] if nxt else ""
            s.blit(self.f_next.render(line, True, MUTED), (24, H - 40))

        overlay = {
            "ready": [f"Ready at {b['id']}.  Space / → to start recording.",
                      "← back   R redo   P pause   F fullscreen   Esc quit"],
            "paused": ["Paused.  Space to restart this beat,  ← previous beat."],
            "done": [f"Done: {self.recorded_now} beats recorded this session.",
                     "Esc to quit,  ← to redo the last beat."],
        }.get(self.state)
        if overlay and self.alert:
            overlay = [self.alert, f"Takes after it were dropped; a new recording started. "
                                   f"Space / → to redo from {b['id']}."]
        if overlay:
            box = pg.Surface((W, 120), pg.SRCALPHA)
            box.fill((0, 0, 0, 190))
            s.blit(box, (0, VH // 2 - 60))
            for k, line in enumerate(overlay):
                f = self.f_big if k == 0 else self.f_small
                img = f.render(line, True, INK if k == 0 else MUTED)
                s.blit(img, ((W - img.get_width()) // 2, VH // 2 - 40 + k * 50))

        sw, sh = self.screen.get_size()
        if (sw, sh) == (W, H):
            self.screen.blit(s, (0, 0))
        else:
            k = min(sw / W, sh / H)
            img = pg.transform.smoothscale(s, (int(W * k), int(H * k)))
            self.screen.fill(BG)
            self.screen.blit(img, ((sw - img.get_width()) // 2, (sh - img.get_height()) // 2))
        pg.display.flip()

    # ---------------------------------------------------------- loop
    def run(self):
        pg = self.pg
        self.rec.wait_ready()
        clock = pg.time.Clock()
        running = True
        try:
            while running:
                for e in pg.event.get():
                    if e.type == pg.QUIT:
                        running = False
                    elif e.type == pg.KEYDOWN:
                        running = self.key(pg.key.name(e.key))
                    elif e.type == pg.MOUSEBUTTONDOWN and e.button == 1 and self.state != "done":
                        running = self.key("space")
                problem = self.rec.health() if self.state != "done" else None
                if problem and not self.recover(problem):
                    break
                b = self.beats[self.i]
                if (self.state == "play" and not b["text"]
                        and time.monotonic() - self.t_wall >= b["duration"]):
                    self.advance(silent_auto=True)
                self.draw()
                clock.tick(60)
        finally:
            for c in (self.clip, self.prefetch):
                if c is not None:
                    c.close()
            if any(t["file"] == self.rel for t in self.data["beats"].values()):
                self.data.setdefault("sessions", {})[self.rel] = self.rec.fit()
                takes_mod.save(self.vdir, self.lang, self.data)
            self.rec.stop()
            pg.quit()
        return self.summary()

    def summary(self):
        spoken = [b for b in self.beats if b["text"]]
        missing = [b["id"] for b in spoken if b["id"] not in self.data["beats"]]
        print(f"\nThis session: {self.recorded_now} beats, audio in audio/{self.rel}")
        print(f"Recorded overall: {len(spoken) - len(missing)}/{len(spoken)} spoken beats")
        if missing:
            more = f" … (+{len(missing) - 8})" if len(missing) > 8 else ""
            print("Still missing: " + ", ".join(missing[:8]) + more)
            print(f"Continue with: python tools/present.py {rel(self.vdir)} --resume")
        print(f"Render with your voice: python tools/render.py {rel(self.vdir)} --final"
              f" --lang {self.lang}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--lang", default="it")
    ap.add_argument("--scene", help="only the beats of this scene")
    ap.add_argument("--from", dest="start", help="start at this beat id")
    ap.add_argument("--resume", action="store_true", help="start at the first beat not recorded yet")
    ap.add_argument("--hq", action="store_true", help="show the 1080p final render (no teleprompter)")
    ap.add_argument("--mic", default="default", help="PulseAudio source name (default: default)")
    a = ap.parse_args()

    vdir = a.video.resolve()
    meta = yaml.safe_load((vdir / "video.yaml").read_text(encoding="utf-8"))
    beats = load_beats(vdir, meta, a.lang, a.hq)
    ids = [b["id"] for b in beats]
    first, last = 0, len(beats) - 1
    if a.scene:
        idx = [k for k, b in enumerate(beats) if b["scene"] == a.scene]
        if not idx:
            sys.exit(f"scene {a.scene} not in video.yaml")
        first, last = idx[0], idx[-1]
    start = first
    if a.start:
        if a.start not in ids:
            sys.exit(f"beat {a.start} not found")
        start = min(max(ids.index(a.start), first), last)
    elif a.resume:
        done = takes_mod.load(vdir, a.lang)["beats"]
        todo = [k for k in range(first, last + 1)
                if beats[k]["text"] and beats[k]["id"] not in done]
        if not todo:
            sys.exit("every spoken beat is already recorded")
        start = todo[0]
        while start > first and not beats[start - 1]["text"] and beats[start - 1]["id"] not in done:
            start -= 1  # include silent beats just before it
    p = Presenter(vdir, a.lang, beats, first, last, a.mic)
    p.i = start
    p.open_clip()
    p.run()


if __name__ == "__main__":
    main()
