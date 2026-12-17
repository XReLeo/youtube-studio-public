"""BeatScene: scenes paced by the narration script.

Workflow B (animate first, record later): each narration *beat* gets a
duration estimated from its word count (or set explicitly). Inside
``with self.beat("id"):`` you animate; when the block ends the scene waits
until the beat's duration is reached. Every render writes a cue file with
the start time of each beat, so you know exactly when to say what.

Language is chosen with the env var VIDEO_LANG (it | en).
TELEPROMPTER=1 burns the narration text at the bottom (drafts only).
BEAT_TIMINGS=<json {beat_id: seconds}> makes each listed beat last exactly as long as
the author spoke it (recorded with tools/present.py); render.py sets it.
"""
from __future__ import annotations

import inspect
import json
import os
import textwrap
from contextlib import contextmanager
from pathlib import Path

import yaml
from manim import (
    DOWN, FadeIn, FadeOut, RoundedRectangle, Scene, Text, VGroup, logger,
)

from . import theme

DEFAULT_WPS = {"it": 2.4, "en": 2.5}  # words per second, calm narration
BEAT_PAD = 1.2  # breathing room after each beat (seconds); per video: `pad:` in video.yaml
BEAT_HOLD = 1.0  # minimum stillness after the last animation of a beat, so text can be read; `hold:`


def _load_yaml(p: Path):
    if not p.exists():
        return {}
    with p.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


class BeatScene(Scene):
    """Base class for every scene in the channel."""

    def setup(self):
        self.video_dir = Path(inspect.getfile(type(self))).resolve().parent
        meta = _load_yaml(self.video_dir / "video.yaml")
        theme.use_identity(meta.get("identity"))
        theme.apply()
        self.camera.background_color = theme.BG
        self.lang = os.environ.get("VIDEO_LANG", "it")
        self.teleprompter = os.environ.get("TELEPROMPTER") == "1"

        self.wps = meta.get("wps", {}).get(self.lang, DEFAULT_WPS.get(self.lang, 2.4))
        self.pad = float(meta.get("pad", BEAT_PAD))
        self.hold = float(meta.get("hold", BEAT_HOLD))

        narr = _load_yaml(self.video_dir / f"narration.{self.lang}.yaml")
        if not narr and self.lang != "it":
            logger.warning(f"narration.{self.lang}.yaml missing, falling back to Italian")
            narr = _load_yaml(self.video_dir / "narration.it.yaml")
        self._beats = {b["id"]: b for b in narr.get("beats", [])}
        self._strings = _load_yaml(self.video_dir / "strings.yaml")
        self._cues: list[dict] = []
        tf = os.environ.get("BEAT_TIMINGS")
        self._timings = json.loads(Path(tf).read_text(encoding="utf-8")) if tf else {}

    # ------------------------------------------------------------ text
    def t(self, key: str) -> str:
        """On-screen string in the current language (from strings.yaml)."""
        entry = self._strings.get(key)
        if entry is None:
            raise KeyError(f"strings.yaml has no key '{key}'")
        if isinstance(entry, str):  # language-neutral
            return entry
        return entry.get(self.lang) or entry["it"]

    # ------------------------------------------------------------ beats
    def beat_duration(self, bid: str) -> float:
        if bid in self._timings:  # recorded: exactly as long as the author spoke
            return float(self._timings[bid])
        b = self._beats[bid]
        if "duration" in b:
            return float(b["duration"])
        words = len(str(b.get("text", "")).split())
        return words / self.wps + self.pad

    @contextmanager
    def beat(self, bid: str, extra: float = 0.0):
        """Animate inside this block; the beat lasts at least its narration."""
        if bid not in self._beats:
            raise KeyError(f"beat '{bid}' not in narration.{self.lang}.yaml")
        start = self.renderer.time
        recorded = bid in self._timings
        target = self.beat_duration(bid) + (0.0 if recorded else extra)
        prompter = None
        if self.teleprompter and str(self._beats[bid].get("text") or "").strip():
            prompter = self._prompter(bid)
            self.add_foreground_mobject(prompter)
        yield
        elapsed = self.renderer.time - start
        if elapsed > target + 0.05 and not recorded:
            logger.warning(
                f"beat '{bid}': animations take {elapsed:.1f}s, narration ~{target:.1f}s "
                "(narration will need to slow down, or trim the animation)"
            )
        # recorded beats: no minimum hold, or the video would drift from the voice
        rest = target - elapsed if recorded else max(target - elapsed, self.hold)
        if rest > 1e-3:
            self.wait(rest)
        anim = elapsed
        if prompter is not None:
            self.remove_foreground_mobject(prompter)
            self.remove(prompter)
        self._cues.append({
            "id": bid, "start": round(start, 2),
            "duration": round(self.renderer.time - start, 2),
            "anim": round(anim, 2),
            "text": self._beats[bid].get("text", ""),
        })

    def _prompter(self, bid: str):
        txt = " ".join(str(self._beats[bid].get("text", "")).split())
        lines = textwrap.wrap(txt, 78)[:3]
        label = Text("\n".join(lines), font_size=20, color=theme.INK, line_spacing=0.8)
        tag = Text(bid, font=theme.FONT_MONO, font_size=14, color=theme.AMBER)
        box = RoundedRectangle(
            corner_radius=0.12, width=13.6, height=label.height + 0.4,
            fill_color="#000000", fill_opacity=0.75, stroke_width=0,
        )
        g = VGroup(box, label).to_edge(DOWN, buff=0.1)
        tag.next_to(box.get_corner([-1, 1, 0]), [1, 1, 0], buff=0.05)
        return VGroup(g, tag)

    # ------------------------------------------------------------ output
    def tear_down(self):
        out = self.video_dir / "build" / "cues"
        out.mkdir(parents=True, exist_ok=True)
        data = {"scene": type(self).__name__, "lang": self.lang,
                "duration": round(self.renderer.time, 2), "cues": self._cues}
        (out / f"{type(self).__name__}.{self.lang}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
