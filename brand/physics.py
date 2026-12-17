"""Physics-flavoured building blocks: rays, waves, readouts, glowing bodies."""
from __future__ import annotations

import numpy as np
from manim import (
    PI, Circle, DecimalNumber, ParametricFunction, Polygon, Text, VGroup,
    interpolate_color,
)

from . import theme as T


def wave_ray(start, end, wavelength=0.35, amplitude=0.09, color=T.AMBER,
             stroke_width=3.5, tip=True) -> VGroup:
    """A sinusoidal ray from start to end (photons / EM radiation).

    Short wavelength = visible light, long wavelength = infrared.
    Amplitude tapers at both ends so it reads as a ray, not a spring.
    """
    start, end = np.array(start, float), np.array(end, float)
    d = end - start
    L = float(np.linalg.norm(d))
    u = d / L
    n = np.array([-u[1], u[0], 0.0])
    tip_len = 0.22 if tip else 0.0
    body = L - tip_len

    def f(t):
        s = t * body
        env = min(1.0, s / 0.35, (body - s) / 0.35)
        return start + u * s + n * amplitude * env * np.sin(2 * PI * s / wavelength)

    curve = ParametricFunction(f, t_range=[0, 1, 1 / max(60, int(body / wavelength * 24))],
                               color=color, stroke_width=stroke_width)
    g = VGroup(curve)
    if tip:
        base = start + u * body
        w = 0.11
        tri = Polygon(end, base + n * w, base - n * w,
                      fill_color=color, fill_opacity=1, stroke_width=0)
        g.add(tri)
    return g


def glow_body(radius=0.7, color=T.AMBER, layers=8, spread=2.2) -> VGroup:
    """A luminous disc (sun, star, lamp) with a soft halo."""
    halo = VGroup(*[
        Circle(radius=radius * (1 + (spread - 1) * i / layers), stroke_width=0,
               fill_color=color, fill_opacity=0.06 * (1 - i / layers))
        for i in range(layers, 0, -1)
    ])
    core = Circle(radius=radius, stroke_width=0, fill_color=color, fill_opacity=1)
    return VGroup(halo, core)


def readout(value: float, unit: str = "°C", decimals=0, color=T.INK, size=44,
            label: str | None = None) -> VGroup:
    """A live numeric readout: VGroup(number, unit[, label]). Animate group[0]."""
    num = DecimalNumber(value, num_decimal_places=decimals, include_sign=True,
                        font_size=size, color=color,
                        mob_class=lambda s, **kw: Text(s, font=T.FONT_MONO, **kw))
    u = Text(unit, font=T.FONT_MONO, font_size=size * 0.7, color=T.MUTED)
    u.next_to(num, [1, 0, 0], buff=0.12, aligned_edge=[0, -1, 0])
    g = VGroup(num, u)
    u.add_updater(lambda m: m.next_to(num, [1, 0, 0], buff=0.12, aligned_edge=[0, -1, 0]))
    if label:
        lab = Text(label, font=T.FONT_BODY, font_size=size * 0.45, color=T.MUTED)
        lab.add_updater(lambda m: m.next_to(VGroup(num, u), [0, 1, 0], buff=0.15,
                                            aligned_edge=[-1, 0, 0]))
        g.add(lab)
    return g


def temp_color(celsius: float, cold=-20.0, hot=20.0) -> str:
    """Map a temperature to SKY (cold) -> TEAL (mild) -> CORAL (hot)."""
    x = (celsius - cold) / (hot - cold)
    x = max(0.0, min(1.0, x))
    if x < 0.5:
        return interpolate_color(T.SKY, T.TEAL, x * 2)
    return interpolate_color(T.TEAL, T.CORAL, (x - 0.5) * 2)


def count_to(num, value: float, color=None, **kw):
    """Animate a DecimalNumber to `value`, optionally fading its colour too."""
    from manim import UpdateFromAlphaFunc
    start = num.get_value()
    c0 = num.get_color()

    def upd(m, a):
        m.set_value(start + (value - start) * a)
        if color is not None:
            m.set_color(interpolate_color(c0, color, a))
    return UpdateFromAlphaFunc(num, upd, **kw)


HC_OVER_K_UM_K = 14387.77  # h c / k_B in micrometre * kelvin


def planck(lam_um, T_kelvin):
    """Spectral radiance B_lambda (arbitrary units) at wavelength lam_um, temperature T.

    Use it normalised: planck(l, T) / planck(2897.77 / T, T) peaks at 1 (Wien)."""
    lam = np.asarray(lam_um, float)
    return lam ** -5 / np.expm1(HC_OVER_K_UM_K / (lam * T_kelvin))


def planck_norm(lam_um, T_kelvin):
    """Planck curve scaled so its peak (at Wien's wavelength) is 1."""
    return planck(lam_um, T_kelvin) / planck(2897.77 / T_kelvin, T_kelvin)


# ---------------------------------------------------------------- pseudo-3D (cheap, 2D renderer)
LIGHT = np.array([-0.38, 0.42, 0.0])  # light from the upper left, everywhere in the channel


def sphere(radius=0.5, color=T.MUTED, steps=14, highlight=True, shadow=False) -> VGroup:
    """A shaded ball: stacked discs from a dark rim to a lit spot, plus a specular dot.
    Looks 3D, renders as fast as a circle. Scale it freely (it is a plain VGroup)."""
    from manim import Ellipse, ManimColor
    base = ManimColor(color)
    dark = interpolate_color(base, T.BG, 0.5)
    lite = interpolate_color(base, T.INK, 0.28)  # keep the hue: shading must not wash colour out
    g = VGroup()
    if shadow:
        g.add(Ellipse(width=2.2 * radius, height=0.36 * radius, fill_color="#000000", fill_opacity=0.35,
                      stroke_width=0).shift(1.05 * radius * np.array([0, -1, 0])))
    for i in range(steps):
        a = i / (steps - 1)
        c = Circle(radius=radius * (1 - 0.86 * a), stroke_width=0,
                   fill_color=interpolate_color(dark, lite, a ** 0.8), fill_opacity=1)
        c.shift(LIGHT * radius * a * 0.75)
        g.add(c)
    if highlight:
        g.add(Circle(radius=0.13 * radius, stroke_width=0, fill_color=T.INK, fill_opacity=0.75)
              .shift(LIGHT * radius * 0.82))
    return g


def cylinder(width, height, color=T.MUTED, vertical=False):
    """A rectangle shaded like a cylinder (light from the upper left)."""
    from manim import Rectangle, ManimColor, RIGHT, UP
    base = ManimColor(color)
    cols = [interpolate_color(base, T.BG, 0.45), interpolate_color(base, T.INK, 0.25),
            base, interpolate_color(base, T.BG, 0.5)]
    r = Rectangle(width=width, height=height, stroke_width=0)
    r.set_fill(cols, opacity=1)
    r.set_sheen_direction(RIGHT if vertical else -UP)
    return r


def sun_body(radius=0.7, layers=8, spread=2.2) -> VGroup:
    """The Sun with limb darkening (bright centre, deeper amber edge) and a soft halo."""
    from manim import ManimColor
    halo = VGroup(*[
        Circle(radius=radius * (1 + (spread - 1) * i / layers), stroke_width=0,
               fill_color=T.AMBER, fill_opacity=0.06 * (1 - i / layers))
        for i in range(layers, 0, -1)
    ])
    edge = interpolate_color(T.AMBER, ManimColor("#B5542C"), 0.45)
    centre = interpolate_color(T.AMBER, ManimColor("#FFF4D6"), 0.75)
    disc = VGroup(*[Circle(radius=radius * (1 - 0.92 * a), stroke_width=0, fill_opacity=1,
                           fill_color=interpolate_color(edge, centre, a ** 0.6))
                    for a in np.linspace(0, 1, 12)])
    return VGroup(halo, disc)


def photo(path, height=4.0, credit: str | None = None, border=T.GRID):
    """A real image (ImageMobject) with a thin frame and an optional small credit line."""
    from manim import Group, ImageMobject, Rectangle, Text as _T, DOWN, RIGHT
    img = ImageMobject(str(path)).set_height(height)
    frame = Rectangle(width=img.width, height=img.height, stroke_color=border, stroke_width=1.5).move_to(img)
    g = Group(img, frame)
    if credit:
        c = _T(credit, font=T.FONT_BODY, font_size=14, color=T.MUTED)
        c.next_to(frame, DOWN, buff=0.08).align_to(frame, RIGHT)
        g.add(c)
    return g


def cloud(scale=1.0, color=None) -> VGroup:
    """A solid cumulus: one silhouette (union of puffs) with a vertical light gradient, plus a
    lit inner layer toward the light. No overlapping outlines, so it never looks see-through."""
    from manim import Union, DOWN
    base = color if color is not None else interpolate_color(T.MUTED, T.INK, 0.45)
    spec = [(0.62, -0.95, 0), (0.85, 0, 0.25), (0.68, 0.95, 0.02), (0.55, 0.42, -0.22), (0.5, -0.45, -0.2)]
    def blob(k, shift):
        cs = [Circle(radius=r * k).shift(np.array([dx, dy, 0]) + shift * r) for r, dx, dy in spec]
        u = Union(*cs)
        u.set_stroke(width=0)
        return u
    body = blob(1.0, 0 * LIGHT)
    body.set_fill([interpolate_color(base, T.INK, 0.35), interpolate_color(base, T.BG, 0.45)], opacity=1)
    body.set_sheen_direction(DOWN)
    lit = blob(0.72, LIGHT * 0.35)
    lit.set_fill([interpolate_color(base, T.INK, 0.6), base], opacity=1)
    lit.set_sheen_direction(DOWN)
    return VGroup(body, lit).scale(scale)
