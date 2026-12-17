"""A transparent layer over a whole video, e.g. a character who reacts.

Write `overlay.py` in the video folder with a class Overlay(OverlayScene). render.py renders it
after the scenes and lays it on top, so the scenes don't change and it follows the voice:

    class Overlay(OverlayScene):
        def construct(self):
            t = self.at("tr-3", 1.2)      # video time of 1.2 s into beat tr-3; -0.5: before its end
            ...                           # None when that scene is not being rendered
            self.wait(self.total)
"""
from __future__ import annotations

import inspect
import json
import os
from pathlib import Path

from manim import Scene

from . import theme
from .beats import _load_yaml


class OverlayScene(Scene):
    def setup(self):
        self.video_dir = Path(inspect.getfile(type(self))).resolve().parent
        meta = _load_yaml(self.video_dir / "video.yaml")
        theme.use_identity(meta.get("identity"))
        theme.apply()
        self.lang = os.environ.get("VIDEO_LANG", "it")
        scenes = os.environ.get("OVERLAY_SCENES")
        self.beats, self.total = {}, 0.0
        for s in scenes.split(",") if scenes else meta["scenes"]:
            d = json.loads((self.video_dir / "build" / "cues" / f"{s}.{self.lang}.json").read_text(encoding="utf-8"))
            for c in d["cues"]:
                self.beats[c["id"]] = (self.total + c["start"], c["duration"])
            self.total += d["duration"]

    def at(self, beat: str, offset: float = 0.0) -> float | None:
        """Video time `offset` s after the beat starts, or before it ends if negative."""
        if beat not in self.beats:
            return None
        start, length = self.beats[beat]
        return start + (offset if offset >= 0 else length + offset)
