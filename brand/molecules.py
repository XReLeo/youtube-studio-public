"""Ball-and-spring molecules with normal-mode motion and a live dipole.

    mol = Molecule.co2(scale=1.2).place(LEFT * 3)
    mol.set_modes([(CO2_MODES["asym"], 1.0)])   # (mode, amplitude)
    self.add(mol); mol.run()                    # moves whenever the scene advances
    arrow = mol.dipole_arrow()                  # always_redraw arrow of sum(q r)

Positions are computed from equilibrium + modes every frame, so move a molecule
with `mol.place(p)` / `mol.origin.animate.move_to(p)`, rotate it via `mol.theta`
(a ValueTracker), never with mol.animate.shift (the updater would undo it).
Out-of-plane motion (z) is drawn as a change of atom size.
"""
from __future__ import annotations

import numpy as np
from manim import (
    Arrow, Circle, VectorizedPoint, VGroup, VMobject, ValueTracker, always_redraw, interpolate_color,
)

from . import theme as T
from .physics import sphere

MASS = {"H": 1.008, "C": 12.011, "N": 14.007, "O": 15.999}
# radius, colour (neutral tones: colour roles stay free for light, heat, focus)
STYLE = {
    "C": (0.25, T.ATOM_C),
    "O": (0.30, T.ATOM_O),
    "N": (0.29, T.ATOM_N),
    "H": (0.17, T.ATOM_H),
}


def spring_points(a, b, coils=5, width=0.11, lead=0.12):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d)
    if L < 1e-6:
        return [a, b]
    u = d / L
    n = np.array([-u[1], u[0], 0.0])
    lead = min(lead, 0.3 * L)
    pts = [a, a + u * lead]
    k = 2 * coils
    for i in range(1, k):
        s = lead + (L - 2 * lead) * i / k
        pts.append(a + u * s + n * width * (1 if i % 2 else -1))
    pts += [b - u * lead, b]
    return pts


def _rot(theta):
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


class Molecule(VGroup):
    def __init__(self, symbols, positions, bonds, scale=1.0, charges=None,
                 springs=True, bond_color=T.MUTED, **kw):
        super().__init__(**kw)
        self.symbols = list(symbols)
        self.masses = np.array([MASS[s] for s in self.symbols])
        eq = np.array(positions, float)
        if eq.shape[1] == 2:
            eq = np.hstack([eq, np.zeros((len(eq), 1))])
        com = (self.masses[:, None] * eq).sum(0) / self.masses.sum()
        self.eq = eq - com
        self.bonds_idx = list(bonds)
        self.scale_ = scale
        self.charges = np.array(charges if charges is not None else [0.0] * len(eq))
        self.springs = springs
        self.bond_color = bond_color
        self.origin = VectorizedPoint()  # invisible anchor
        self.theta = ValueTracker(0.0)
        self.t = 0.0
        self.speed = 1.0
        self.modes: list[tuple[np.ndarray, float, float, float]] = []  # vec, amp, omega, phase
        # bonds: a dark body stroke plus a thin highlight, so they read as tubes / coiled wire
        self.bond_mobs = VGroup(*[
            VGroup(VMobject(stroke_color=interpolate_color(bond_color, T.BG, 0.25),
                            stroke_width=(4.5 if springs else 9) * min(1.0, scale)),
                   VMobject(stroke_color=interpolate_color(bond_color, T.INK, 0.5),
                            stroke_width=(1.4 if springs else 2.5) * min(1.0, scale)))
            for _ in self.bonds_idx])
        self.atom_mobs = VGroup()
        for s in self.symbols:
            r, c = STYLE[s]
            self.atom_mobs.add(sphere(r * scale, c))
        self.add(self.bond_mobs, self.atom_mobs)
        self.refresh()

    # ------------------------------------------------------------ factories
    @classmethod
    def co2(cls, scale=1.0, **kw):
        return cls(["O", "C", "O"], [[-1.15, 0], [0, 0], [1.15, 0]], [(0, 1), (1, 2)],
                   scale=scale, charges=[-0.5, 1.0, -0.5], **kw)

    @classmethod
    def h2o(cls, scale=1.0, **kw):
        a = np.deg2rad(104.5 / 2)
        L = 0.95
        return cls(["H", "O", "H"],
                   [[-L * np.sin(a), -L * np.cos(a)], [0, 0], [L * np.sin(a), -L * np.cos(a)]],
                   [(0, 1), (1, 2)], scale=scale, charges=[0.5, -1.0, 0.5], **kw)

    @classmethod
    def diatomic(cls, sym, scale=1.0, **kw):
        return cls([sym, sym], [[-0.6, 0], [0.6, 0]], [(0, 1)], scale=scale,
                   charges=[0.0, 0.0], **kw)

    # ------------------------------------------------------------ geometry
    def displacement(self):
        d = np.zeros_like(self.eq)
        for vec, amp, om, ph in self.modes:
            d += amp * vec * np.sin(om * self.t + ph)
        return d

    def local_positions(self):
        return (self.eq + self.displacement()) @ _rot(self.theta.get_value()).T

    def positions(self):
        return self.origin.get_center() + self.scale_ * self.local_positions() * np.array([1, 1, 0])

    def refresh(self):
        loc = self.local_positions()
        pos = self.origin.get_center() + self.scale_ * loc * np.array([1, 1, 0])
        for i, (atom, s) in enumerate(zip(self.atom_mobs, self.symbols)):
            r = STYLE[s][0] * self.scale_ * (1 + 0.9 * loc[i, 2])
            atom.set(width=2 * r)
            atom.move_to(pos[i])
        lift = np.array([0, 0.025, 0]) * self.scale_
        for mob, (i, j) in zip(self.bond_mobs, self.bonds_idx):
            if self.springs:
                pts = spring_points(pos[i], pos[j], width=0.1 * self.scale_)
            else:
                pts = [pos[i], pos[j]]
            mob[0].set_points_as_corners(pts)
            mob[1].set_points_as_corners([p + lift for p in pts])
        return self

    def place(self, point):
        self.origin.move_to(point)
        return self.refresh()

    # ------------------------------------------------------------ motion
    def set_modes(self, modes):
        """modes: list of (MODE dict or (vec, omega)), amplitude[, phase])."""
        self.modes = []
        for m in modes:
            mode, amp = m[0], m[1]
            ph = m[2] if len(m) > 2 else 0.0
            self.modes.append((np.asarray(mode["vec"], float), amp, mode["omega"], ph))
        return self

    def run(self, speed=1.0):
        self.speed = speed
        self.clear_updaters()

        def upd(m, dt):
            m.t += dt * m.speed
            m.refresh()
        self.add_updater(upd)
        return self

    def stop(self):
        self.clear_updaters()
        return self

    def dipole(self):
        return (self.charges[:, None] * self.local_positions()).sum(0)

    def dipole_arrow(self, gain=1.6, color=T.AMBER, min_len=0.02):
        def make():
            mu = self.dipole() * self.scale_ * gain
            c = self.origin.get_center()
            if np.linalg.norm(mu[:2]) < min_len:
                return VMobject()
            return Arrow(c - mu * 0.5, c + mu * 0.5, buff=0, color=color, stroke_width=5,
                         max_tip_length_to_length_ratio=0.35, tip_length=0.2)
        return always_redraw(make)


# ---------------------------------------------------------------- normal modes
def _com_fix(vec, masses):
    """Remove the centre-of-mass motion from a displacement pattern."""
    vec = np.array(vec, float)
    p = (masses[:, None] * vec).sum(0)
    return vec - p / masses.sum()


def _co2_modes():
    m = np.array([MASS["O"], MASS["C"], MASS["O"]])
    x, y, z = np.eye(3)
    # animation angular speeds keep the real ordering: bend < sym < asym
    return {
        "sym": {"vec": np.array([-x, 0 * x, x]) * 0.16, "omega": 2 * np.pi * 0.8},
        "asym": {"vec": _com_fix([x, -x * 0, x], m) * 0.2, "omega": 2 * np.pi * 1.3},
        "bend": {"vec": _com_fix([y, 0 * y, y], m) * 0.3, "omega": 2 * np.pi * 0.45},
        "bend_z": {"vec": _com_fix([z, 0 * z, z], m) * 0.35, "omega": 2 * np.pi * 0.45},
    }


def _h2o_modes():
    ref = Molecule.h2o()
    m, eq = ref.masses, ref.eq
    b1 = (eq[0] - eq[1]) / np.linalg.norm(eq[0] - eq[1])   # O->H1
    b2 = (eq[2] - eq[1]) / np.linalg.norm(eq[2] - eq[1])   # O->H2
    zhat = np.array([0, 0, 1.0])
    t1, t2 = np.cross(zhat, b1), -np.cross(zhat, b2)       # opening the angle
    return {
        "sym": {"vec": _com_fix([b1, 0 * b1, b2], m) * 0.16, "omega": 2 * np.pi * 1.1},
        "asym": {"vec": _com_fix([b1, 0 * b1, -b2], m) * 0.16, "omega": 2 * np.pi * 1.2},
        "bend": {"vec": _com_fix([-t1, 0 * t1, -t2], m) * 0.22, "omega": 2 * np.pi * 0.55},
    }


def _diatomic_mode():
    x = np.eye(3)[0]
    return {"stretch": {"vec": np.array([-x, x]) * 0.12, "omega": 2 * np.pi * 1.0}}


CO2_MODES = _co2_modes()
H2O_MODES = _h2o_modes()
DIATOMIC_MODES = _diatomic_mode()
