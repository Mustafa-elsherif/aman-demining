"""What the page needs to draw a campaign, as compact text."""

from __future__ import annotations

import base64

import numpy as np

from .belief import Belief
from .campaign import Campaign
from .terrain import CELL_KM, Terrain


def pack(a) -> str:
    return base64.b64encode(np.asarray(a, np.uint8).tobytes()).decode()


def risk(b: Belief, values: np.ndarray | None = None) -> str:
    """Risk on a square-root scale, so small risks keep their detail in one byte."""
    out = np.zeros(b.land.size)
    out[b.cells] = np.sqrt(b.risk if values is None else values)
    return pack(np.round(out * 255))


def ground(t: Terrain) -> str:
    """Lit from the north-west, and lighter where higher."""
    gy, gx = np.gradient(t.height)
    light = 1 / np.sqrt(1 + gx**2 + gy**2) * (1 - 0.7 * gx - 0.7 * gy)
    light = (light - light.min()) / np.ptp(light)
    height = (t.height - t.height.min()) / np.ptp(t.height)
    return pack((light + height) / 2 * 255)


def scene(t: Terrain, c: Campaign) -> dict:
    """Everything about a campaign that no week changes."""
    w = c.world
    return {
        "rows": t.shape[0],
        "cols": t.shape[1],
        "cell_km": CELL_KM,
        "mined": c.log.mined,
        "camp": (c.camp / CELL_KM).tolist(),
        "window": list(t.bounds),
        "ground": ground(t),
        "land": pack(t.land),
        "sheet": pack(w.sheet),
        "sketch": pack(w.sketch),
        "truth": pack(w.mined),
        "true_shifts": np.round(w.shifts, 3).tolist(),
    }
