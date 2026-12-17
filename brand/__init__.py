"""Shared channel package. In scenes: `from brand import *`."""
from manim import *  # noqa: F401,F403  (scenes get manim + brand in one import)

from . import theme  # noqa: F401
from .theme import (  # noqa: F401
    AMBER, ATOM_C, ATOM_H, ATOM_N, ATOM_O, BG, BG_RAISED, CORAL, GRID, INK, MUTED, SKY, TEAL, VIOLET,
    FONT_BODY, FONT_MONO, FONT_TITLE, RUN, RUN_FAST, RUN_SLOW,
    SIZE_BODY, SIZE_H1, SIZE_H2, SIZE_LABEL, SIZE_SMALL, SIZE_TITLE,
)
from .beats import BeatScene  # noqa: F401
from .physics import (  # noqa: F401
    cloud, count_to, cylinder, glow_body, photo, planck, planck_norm, readout, sphere, sun_body, temp_color,
    wave_ray,
)
from .molecules import CO2_MODES, DIATOMIC_MODES, H2O_MODES, Molecule, spring_points  # noqa: F401
from .components import (  # noqa: F401
    dim, enter, eq, focus, heading, kicker, label, leave, panel, quote,
    recede, reveal_card, set_recede, section_card, title, title_card,
)
