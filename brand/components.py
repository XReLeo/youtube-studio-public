"""Reusable visual building blocks in the channel style."""
from __future__ import annotations

from manim import (
    FullScreenRectangle, DOWN, LEFT, ORIGIN, RIGHT, UP, AnimationGroup, Create, FadeIn, FadeOut,
    Line, MathTex, RoundedRectangle, SurroundingRectangle, Text, UpdateFromAlphaFunc, VGroup,
    Write, interpolate_color, smooth,
)

from . import theme as T


# ---------------------------------------------------------------- text
def title(text: str, size: int = T.SIZE_TITLE, color: str = T.INK, italic=False) -> Text:
    """Serif display text (titles, big statements)."""
    return Text(text, font=T.FONT_TITLE, font_size=size, color=color,
                slant="ITALIC" if italic else "NORMAL")


def heading(text: str, size: int = T.SIZE_H2, color: str = T.INK) -> Text:
    return Text(text, font=T.FONT_BODY, font_size=size, color=color, weight="SEMIBOLD")


def label(text: str, size: int = T.SIZE_LABEL, color: str = T.MUTED) -> Text:
    return Text(text, font=T.FONT_BODY, font_size=size, color=color)


def kicker(text: str, color: str = T.AMBER) -> Text:
    """Small spaced uppercase line above a title."""
    return Text(" ".join(text.upper()), font=T.FONT_BODY, font_size=T.SIZE_SMALL,
                color=color, weight="MEDIUM")


def eq(*tex: str, size: int = 48, **kw) -> MathTex:
    """MathTex in channel style. Pass several strings to colour parts: eq("E", "=", "mc^2")."""
    return MathTex(*tex, font_size=size, **kw)


# ---------------------------------------------------------------- cards
def title_card(main: str, sub: str | None = None, top: str | None = None) -> VGroup:
    """Opening card: kicker / big serif title / amber rule / subtitle."""
    parts = []
    if top:
        parts.append(kicker(top))
    t = title(main)
    if t.width > T.SAFE_W:
        t.scale_to_fit_width(T.SAFE_W)
    parts.append(t)
    rule = Line(LEFT, RIGHT, color=T.BRAND, stroke_width=3).set_width(min(t.width * 0.35, 3))
    parts.append(rule)
    if sub:
        parts.append(label(sub, size=T.SIZE_BODY, color=T.MUTED))
    return VGroup(*parts).arrange(DOWN, buff=0.35)


def section_card(number: int | str, name: str) -> VGroup:
    n = Text(f"{int(number):02d}" if str(number).isdigit() else str(number),
             font=T.FONT_MONO, font_size=T.SIZE_H2, color=T.AMBER)
    t = title(name, size=T.SIZE_H1)
    return VGroup(n, t).arrange(RIGHT, buff=0.5)


def panel(width: float, height: float, color: str = T.GRID) -> RoundedRectangle:
    return RoundedRectangle(corner_radius=0.18, width=width, height=height,
                            fill_color=T.BG_RAISED, fill_opacity=1,
                            stroke_color=color, stroke_width=1.5)


def focus(mob, color: str = T.AMBER, buff: float = 0.15) -> SurroundingRectangle:
    """Rounded highlight box around a mobject."""
    return SurroundingRectangle(mob, color=color, buff=buff, corner_radius=0.08,
                                stroke_width=3)


def quote(text: str, author: str | None = None, width: float = 10.5) -> VGroup:
    """Philosophy-style quotation: italic serif + muted attribution."""
    import textwrap
    lines = "\n".join(textwrap.wrap(text, 42))
    q = Text(f"“{lines}”", font=T.FONT_TITLE, slant="ITALIC", font_size=T.SIZE_H2,
             color=T.INK, line_spacing=1.1)
    if q.width > width:
        q.scale_to_fit_width(width)
    g = VGroup(q)
    if author:
        g.add(label(f"— {author}", size=T.SIZE_LABEL).next_to(q, DOWN, buff=0.4).align_to(q, RIGHT))
    return g


# ---------------------------------------------------------------- motion
def enter(mob, shift=0.25 * UP, **kw):
    """Default entrance: soft fade with a small rise."""
    return FadeIn(mob, shift=shift, **kw)


def leave(mob, shift=0.25 * UP, **kw):
    return FadeOut(mob, shift=shift, **kw)


def reveal_card(card: VGroup, run_time: float = 1.6):
    """Animate a title_card: text writes, rule draws from the centre."""
    anims = []
    for p in card:
        if isinstance(p, Line):
            anims.append(Create(p, rate_func=smooth))
        else:
            anims.append(FadeIn(p, shift=0.15 * UP))
    return AnimationGroup(*anims, lag_ratio=0.25, run_time=run_time)


def dim(opacity: float = 1.0) -> FullScreenRectangle:
    """A background-coloured cover: FadeIn(dim()) hides the scene completely (no ghosts: author
    feedback, video 01) so a
    formula or statement can sit on top. Never fade objects individually
    (glows and layered fills turn into solid blobs)."""
    return FullScreenRectangle(fill_color=T.BG, fill_opacity=opacity, stroke_width=0)


def set_recede(mob, amount: float):
    """Push `mob` toward the background colour (0 = as created, 1 = gone). Unlike opacity it keeps
    layered objects (shaded spheres, glows) solid, so the result reads as "a bit transparent"."""
    if not hasattr(mob, "_base_cols"):
        mob._base_cols = [(m, m.get_fill_color(), m.get_stroke_color())
                          for m in mob.family_members_with_points()]
    for m, f, st in mob._base_cols:
        m.set_fill(interpolate_color(f, T.BG, amount), family=False)
        m.set_stroke(interpolate_color(st, T.BG, amount), family=False)
    mob._recede = amount
    return mob


def recede(mob, amount: float = 0.6, **kw):
    """Animate set_recede; the object keeps moving (updaters run). amount=0 brings it back.
    Use to focus one item of a set (e.g. normal modes) while the others stay visible."""
    start = getattr(mob, "_recede", 0.0)
    return UpdateFromAlphaFunc(mob, lambda m, a: set_recede(m, start + (amount - start) * a),
                               suspend_mobject_updating=False, **kw)
