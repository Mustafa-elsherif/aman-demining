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
DETECT, SLOPE_LOSS, FALSE_ALARM = 0.90, 0.02, 0.03  # the error rates a planner is told


@dataclass
class Log:
    found: list[int] = field(default_factory=list)  # contaminated cells found, by week
    surveyed: list[int] = field(default_factory=list)
    routes: list[list[list[int]]] = field(default_factory=list)  # grid cells, by week and team
    alarms: list[list[int]] = field(default_factory=list)
    risks: list[np.ndarray] = field(default_factory=list)
    shifts: list[np.ndarray] = field(default_factory=list)
    mined: int = 0


def told(t: Terrain) -> np.ndarray:
    """Chance of a find in a contaminated cell, as stated for the detector on this ground."""
    return np.clip(DETECT - SLOPE_LOSS * t.slope, 0.5, 0.99)


def camp_site(t: Terrain) -> np.ndarray:
    return np.array([t.shape[1], t.shape[0]]) * CELL_KM / 2


def capacity(week: Week) -> int:
    """Cells the teams could survey in a week if travel took no time."""
    return week.teams * int(week.hours / week.survey_hours)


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


def choose(
    b: Belief, camp, xy, week: Week, weeks_left: int, look: float = LOOK, weight=None, seed: int = 0
) -> list[np.ndarray]:
    """Next week's routes: positions in b.cells for each team, in the order to visit them.

    weight multiplies the worth of each cell, for ground the commander needs first."""
    value = worth(b, weeks_left * capacity(week), look)
    if weight is not None:
        value = np.where(value > 0, value * weight, value)
    top = np.argsort(-value, kind="stable")[: 4 * capacity(week)]
    return [top[r] for r in plan(np.maximum(value[top], 0), camp, xy[top], week, seed=seed)]


class Campaign:
    """One campaign in progress. step() plans a week, sends the teams and learns from it."""

    def __init__(
        self,
        t: Terrain,
        seed: int,
        way: str = "Aman",
        week: Week | None = None,
        settings: W.Settings | None = None,
    ):
        self.opts, self.week = WAYS[way], week or Week()
        self.world = w = W.make(t, seed, settings)
        self.rng = np.random.default_rng(10_000 + seed)
        # The planner is told the detector's stated error rates, not this world's settings.
        prior = Prior(**self.opts.get("prior", {}))
        self.belief = b = Belief(w.sketch, w.sheet, t.land, told(t), FALSE_ALARM, prior)
        self.xy, self.camp = t.xy()[b.cells], camp_site(t)
        self.truth = w.mined.ravel()[b.cells]
        self.finds = np.zeros(len(self.truth), bool)
        self.log = Log(mined=int(self.truth.sum()))

    def step(self, weeks_left: int, settle: bool = True, weight=None) -> dict:
        b, k = self.belief, len(self.log.found)
        if rule := self.opts.get("rule"):
            rank = _rule(rule, b, self.world.sketch, self.finds, self.xy)
            rank = np.where(b.passes == 0, rank, -np.inf)
            top = np.argsort(-rank, kind="stable")[: capacity(self.week)]
            prize = np.linspace(2, 1, len(top))
            chosen = [top[r] for r in plan(prize, self.camp, self.xy[top], self.week, seed=k)]
        else:
            look = self.opts.get("look", LOOK)
            chosen = choose(b, self.camp, self.xy, self.week, weeks_left, look, weight, k)
        i = np.concatenate([c for c in chosen if len(c)] or [np.array([], int)]).astype(int)
        alarm = W.survey(self.world, b.cells[i], self.rng)
        self.finds[i[alarm & self.truth[i]]] = True
        b.record(b.cells[i], alarm, settle=settle)
        self.log.found.append(int(self.finds.sum()))
        self.log.surveyed.append(int((b.passes > 0).sum()))
        return {
            "routes": [b.cells[c].tolist() for c in chosen],
            "alarms": b.cells[i[alarm]].tolist(),
        }


def run(
    t: Terrain,
    seed: int,
    way: str = "Aman",
    weeks: int = 40,
    week: Week | None = None,
    settings: W.Settings | None = None,
    keep: bool = False,
) -> tuple[Belief, W.World, Log]:
    c = Campaign(t, seed, way, week, settings)
    for k in range(weeks):
        # Rules that never read the belief need it brought up to date only at the end.
        did = c.step(weeks - k - 1, settle=k == weeks - 1 or "rule" not in c.opts)
        if keep:
            c.log.routes.append(did["routes"])
            c.log.alarms.append(did["alarms"])
            c.log.risks.append(c.belief.risk.copy())
            c.log.shifts.append(c.belief.shift_km())
    return c.belief, c.world, c.log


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
