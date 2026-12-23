"""Run a survey campaign week by week in an invented world, under one way of deciding."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage

from . import world as W
from .belief import Belief, Prior
from .route import Week, plan
from .search import LOOK, worth
from .terrain import CELL_KM, Terrain

WAYS = {
    "Aman": {},
    "Aman, no look-ahead": {"look": 0.0},
    "Aman, map not corrected": {"prior": {"move_map": False}},
    "Aman, no spatial field": {"prior": {"smooth": False}},
    "Follow finds": {"rule": "follow"},
    "Old map first": {"rule": "map"},
    "Sweep in rows": {"rule": "sweep"},
}
SAFE = 0.01  # a cell may be proposed for release below this risk


@dataclass
class Log:
    found: list[int] = field(default_factory=list)  # contaminated cells found, by week
    surveyed: list[int] = field(default_factory=list)
    routes: list[list[list[int]]] = field(default_factory=list)  # grid cells, by week and team
    alarms: list[list[int]] = field(default_factory=list)
    risks: list[np.ndarray] = field(default_factory=list)
    shifts: list[np.ndarray] = field(default_factory=list)
    mined: int = 0


def _rule(name, b: Belief, sketch, finds, xy):
    """The simple ways of choosing: a rank for every cell, higher first."""
    order = -1e-4 * (xy[:, 1] * 100 + xy[:, 0]) / 100
    if name == "sweep":
        return order
    off_map = ndimage.distance_transform_edt(~sketch).ravel()[b.cells]
    if name == "follow" and finds.any():
        grid = np.zeros(sketch.size, bool)
        grid[b.cells[finds]] = True
        gap = ndimage.distance_transform_edt(~grid.reshape(sketch.shape)).ravel()[b.cells]
        return np.where(gap < 1.5, 1000 - gap, -off_map) + order
    return -off_map + order


def camp_site(t: Terrain) -> np.ndarray:
    return np.array([t.shape[1], t.shape[0]]) * CELL_KM / 2


def run(
    t: Terrain,
    seed: int,
    way: str = "Aman",
    weeks: int = 40,
    week: Week | None = None,
    settings: W.Settings | None = None,
    keep: bool = False,
) -> tuple[Belief, W.World, Log]:
    opts, week = WAYS[way], week or Week()
    w = W.make(t, seed, settings)
    rng = np.random.default_rng(10_000 + seed)
    # The planner is told the detector's stated error rates, not this world's settings.
    told = np.clip(0.90 - 0.02 * t.slope, 0.5, 0.99)
    b = Belief(w.sketch, w.sheet, t.land, told, 0.03, Prior(**opts.get("prior", {})))
    xy = t.xy()[b.cells]
    truth = w.mined.ravel()[b.cells]
    finds, camp = np.zeros(len(truth), bool), camp_site(t)
    log = Log(mined=int(truth.sum()))
    per_week = week.teams * int(week.hours / week.survey_hours)
    pool = 4 * per_week
    for k in range(weeks):
        if rule := opts.get("rule"):
            rank = np.where(b.passes == 0, _rule(rule, b, w.sketch, finds, xy), -np.inf)
            top = np.argsort(-rank, kind="stable")[:per_week]
            prize = np.linspace(2, 1, len(top))
        else:
            value = worth(b, (weeks - k - 1) * per_week, opts.get("look", LOOK))
            top = np.argsort(-value, kind="stable")[:pool]
            prize = np.maximum(value[top], 0)
        routes = plan(prize, camp, xy[top], week, seed=k)
        chosen = [top[r] for r in routes]
        i = np.concatenate([c for c in chosen if len(c)]).astype(int)
        alarm = W.survey(w, b.cells[i], rng)
        finds[i[alarm & truth[i]]] = True
        last = k == weeks - 1
        b.record(b.cells[i], alarm, settle=last or "rule" not in opts)
        log.found.append(int(finds.sum()))
        log.surveyed.append(int((b.passes > 0).sum()))
        if keep:
            log.routes.append([b.cells[c].tolist() for c in chosen])
            log.alarms.append(b.cells[i[alarm]].tolist())
            log.risks.append(b.risk.copy())
            log.shifts.append(b.shift_km())
    return b, w, log


def scores(b: Belief, w: W.World, log: Log) -> dict:
    truth = w.mined.ravel()[b.cells]
    safe = b.risk < SAFE
    r = np.clip(b.risk, 1e-6, 1 - 1e-6)
    return {
        "found": log.found[-1] / log.mined,
        "found_by_week": [f / log.mined for f in log.found],
        "surveyed": log.surveyed[-1],
        "released": int(safe.sum()),
        "released_mined": int((safe & truth).sum()),
        "log_loss": float(-np.where(truth, np.log(r), np.log1p(-r)).mean()),
        "map_error_km": float(np.hypot(*(b.shift_km() - w.shifts).T).mean()),
        "map_error_start_km": float(np.hypot(*w.shifts.T).mean()),
    }
