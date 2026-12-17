"""Channel visual identity: palette, typography, defaults.

Every video imports from here. Change the look of the channel in ONE place.
Colour roles matter more than hues: use the role names in scene code.
"""
from manim import (
    ManimColor, Arrow, Dot, Line, MarkupText, MathTex, Tex, TexTemplate, Text, config,
)

# ---------------------------------------------------------------- palette
BG = ManimColor("#0F1115")       # near-black ink, slightly cool
BG_RAISED = ManimColor("#181B22")  # cards / panels
GRID = ManimColor("#262A33")     # axes, grids, dividers
INK = ManimColor("#F5EFE3")      # main text: warm paper white (never pure #FFF)
MUTED = ManimColor("#9EA5B0")    # secondary text, labels, de-emphasised objects

# Accent roles (use at most 2-3 per scene)
AMBER = ManimColor("#FFAA2B")    # FOCUS: the one thing to look at now
TEAL = ManimColor("#22C7B5")     # primary quantity / "the system"
CORAL = ManimColor("#FF5B3F")    # contrast, error, heat, the "other" thing
VIOLET = ManimColor("#A585FF")   # abstract / philosophical / hypothetical
SKY = ManimColor("#47A6FF")      # cool counterpart to CORAL (cold, light, water)

ACCENTS = [AMBER, TEAL, CORAL, VIOLET, SKY]

# Identity colour of who the video is for: title rules, lower thirds (see use_identity)
BRAND = AMBER

# ---------------------------------------------------------------- type
# Computer Modern everywhere (the 3Blue1Brown look, matches the LaTeX formulas). Author choice, video 01.
FONT_TITLE = "CMU Serif"   # titles, section cards, quotes
FONT_BODY = "CMU Serif"    # labels, captions
FONT_MONO = "CMU Serif"    # numbers and readouts (CM digits are tabular: counters don't jitter)

# Type scale (manim font_size units at 1080p)
SIZE_TITLE = 72
SIZE_H1 = 52
SIZE_H2 = 40
SIZE_BODY = 32
SIZE_LABEL = 26
SIZE_SMALL = 20

# ---------------------------------------------------------------- motion
# Calm pacing: the viewer must never feel rushed (author feedback, video 01).
RUN_FAST = 0.9
RUN = 1.4
RUN_SLOW = 2.4

# ---------------------------------------------------------------- atoms (CPK-like)
ATOM_O = ManimColor("#D9474F")   # oxygen: crimson (kept distinct from CORAL = infrared)
ATOM_C = ManimColor("#6E7787")   # carbon: graphite grey
ATOM_H = ManimColor("#F2F0EC")   # hydrogen: off-white
ATOM_N = ManimColor("#4F7BE8")   # nitrogen: blue

# Safe area: keep important content inside this (frame is 14.22 x 8 units)
SAFE_W = 12.8
SAFE_H = 7.0


def tex_template() -> TexTemplate:
    t = TexTemplate()
    return t


# ---------------------------------------------------------------- identities
# `identity:` in video.yaml picks one; without it the channel look above is used.
# unibo: University of Bologna brand manual p. 72 (at most two of Source Sans Pro, Merriweather,
# Calibri); DIFA's green is on p. 50.
IDENTITIES = {
    "unibo-difa": {"FONT_TITLE": "Merriweather", "FONT_BODY": "Source Sans Pro",
                   "FONT_MONO": "Source Sans Pro", "BRAND": ManimColor("#00843D")},
}


def use_identity(name: str | None) -> None:
    """Switch fonts and identity colour. BeatScene calls it before apply()."""
    if not name:
        return
    if name not in IDENTITIES:
        raise KeyError(f"unknown identity '{name}' in video.yaml; known: {', '.join(IDENTITIES)}")
    globals().update(IDENTITIES[name])


_applied = False


def apply() -> None:
    """Set global manim defaults. Called automatically by BeatScene."""
    global _applied
    if _applied:
        return
    config.background_color = BG
    Text.set_default(font=FONT_BODY, color=INK, font_size=SIZE_BODY)
    MarkupText.set_default(font=FONT_BODY, color=INK, font_size=SIZE_BODY)
    tpl = tex_template()
    MathTex.set_default(color=INK, tex_template=tpl)
    Tex.set_default(color=INK, tex_template=tpl)
    Line.set_default(color=INK)
    Arrow.set_default(color=INK)
    Dot.set_default(color=INK)
    _applied = True
