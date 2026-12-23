"""Invented minefields on real ground, and the flawed old map a planner would be given.

NO POSITION HERE IS REAL. No official georeferenced map of the remaining fields is public,
and publishing one could hurt people. The generator copies only the general shape of the
problem: long belts laid across the ground, a sketch map drawn sheet by sheet with each
sheet displaced, belts the map leaves out, belts it shows that were never laid or were
cleared long ago, and scattered patches nobody recorded.

The planner is deliberately given a simpler picture than this one: it assumes each sheet
was only shifted, while here sheets are also turned and belts bend between sheets.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import ndimage

from .terrain import CELL_KM, Terrain

SHEETS = (2, 2)  # the sketch map comes as four sheets, north to south and west to east


@dataclass(frozen=True)
class Settings:
    belts: int = 7
    shift_km: float = 1.0  # spread of each sheet's displacement
    turn_deg: float = 2.5  # spread of each sheet's rotation
    missing: float = 0.2  # share of true belt sections the map leaves out
    phantom: int = 2  # belts on the map with nothing under them
    scattered: int = 10  # patches nobody recorded
    detect: float = 0.90  # chance one survey of a contaminated cell finds it, on flat ground
    false_alarm: float = 0.03
    slope_loss: float = 0.02  # detection lost per degree of slope


@dataclass
class World:
    mined: np.ndarray  # the truth; only the simulator reads it
    sketch: np.ndarray  # what the old map shows
    sheet: np.ndarray  # which sheet each cell is on
    detect: np.ndarray  # chance a survey finds contamination, per cell
    false_alarm: float
    shifts: np.ndarray  # the true displacement of each sheet, km (x, y)


def sheets(shape: tuple[int, int]) -> np.ndarray:
    r, c = np.indices(shape)
    return (r * SHEETS[0] // shape[0]) * SHEETS[1] + c * SHEETS[1] // shape[1]


def _belt(rng, height: float, width: float) -> np.ndarray:
    """A line of points running roughly north to south, bending as it goes."""
    y = np.arange(0, height, 0.05)
    knots = np.linspace(0, height, 7)
    bend = np.cumsum(rng.normal(0, 0.7, 7))
    start, stop = np.sort(rng.uniform(0, height, 2))
    if stop - start < height / 3:
        start, stop = 0.0, height * rng.uniform(0.5, 1.0)
    x = rng.uniform(0.05, 0.95) * width + np.interp(y, knots, bend)
    keep = (y >= start) & (y <= stop)
    return np.column_stack([x[keep], y[keep]])


def _paint(shape, points: np.ndarray, half_width: float) -> np.ndarray:
    out = np.zeros(shape, bool)
    for dx in np.arange(-half_width, half_width + 1e-9, 0.1):
        c = np.floor((points[:, 0] + dx) / CELL_KM).astype(int)
        r = np.floor(points[:, 1] / CELL_KM).astype(int)
        ok = (r >= 0) & (c >= 0) & (r < shape[0]) & (c < shape[1])
        out[r[ok], c[ok]] = True
    return out


def make(t: Terrain, seed: int, s: Settings | None = None) -> World:
    s = s or Settings()
    rng = np.random.default_rng(seed)
    shape = t.shape
    size = np.array([shape[1], shape[0]]) * CELL_KM
    sheet = sheets(shape)
    shifts = np.clip(rng.normal(0, s.shift_km, (sheet.max() + 1, 2)), -2, 2)
    turns = np.radians(rng.normal(0, s.turn_deg, len(shifts)))
    centre = np.array([[xy.mean() for xy in np.nonzero(sheet == k)][::-1] for k in range(4)])
    centre = (centre + 0.5) * CELL_KM

    def drawn(points):
        """Where the mapmaker put these points: each sheet turned and shifted."""
        r = np.clip((points[:, 1] / CELL_KM).astype(int), 0, shape[0] - 1)
        c = np.clip((points[:, 0] / CELL_KM).astype(int), 0, shape[1] - 1)
        k = sheet[r, c]
        d = points - centre[k]
        cos, sin = np.cos(turns[k]), np.sin(turns[k])
        turned = np.column_stack([cos * d[:, 0] - sin * d[:, 1], sin * d[:, 0] + cos * d[:, 1]])
        return centre[k] + turned + shifts[k]

    mined, sketch = np.zeros(shape, bool), np.zeros(shape, bool)
    for _ in range(s.belts):
        line, half = _belt(rng, size[1], size[0]), rng.uniform(0.1, 0.35)
        gaps = np.interp(
            line[:, 1],
            np.arange(0, size[1] + 2, 2.0),
            rng.random(len(np.arange(0, size[1] + 2, 2.0))),
        )
        laid = line[gaps > 0.15]  # sections never laid, or cleared since
        mined |= _paint(shape, laid, half)
        section = (line[:, 1] // 3).astype(int)
        shown = rng.random(section.max() + 1)[section] > s.missing
        sketch |= _paint(shape, drawn(line[shown]), half)
    for _ in range(s.phantom):
        sketch |= _paint(shape, drawn(_belt(rng, size[1], size[0])), 0.2)
    for _ in range(s.scattered):
        spot = rng.uniform([0, 0], size) + rng.normal(0, 0.35, (12, 2))
        mined |= _paint(shape, spot, 0.1)
    # Mines lie thickly but not in every cell of a belt.
    mined &= rng.random(shape) < 0.9
    mined &= t.land
    rough = np.clip(s.detect - s.slope_loss * t.slope, 0.5, 0.99)
    return World(mined, sketch & t.land, sheet, rough, s.false_alarm, shifts)


def survey(w: World, cells: np.ndarray, rng) -> np.ndarray:
    """One pass over each cell: True where the team reports contamination."""
    truth = w.mined.ravel()[cells]
    chance = np.where(truth, w.detect.ravel()[cells], w.false_alarm)
    return rng.random(len(cells)) < chance


def near(sketch: np.ndarray, km: float) -> np.ndarray:
    """Cells within `km` of anything the map shows."""
    return ndimage.distance_transform_edt(~sketch) * CELL_KM <= km
