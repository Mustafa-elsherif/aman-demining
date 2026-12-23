"""Send the teams out: a team orienteering problem, solved each week.

Every team leaves camp, surveys some cells and is back within the week's hours. Which cells,
by which team, in what order, so the week is worth most? Greedy insertion gives a start;
ruin-and-recreate with annealed acceptance improves it. On small cases the tests compare it
with OR-Tools' exact solver.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Week:
    teams: int = 8
    hours: float = 40.0
    survey_hours: float = 6.0  # planning assumptions, not any army's figures
    kmh: float = 12.0


def travel(camp: np.ndarray, xy: np.ndarray, kmh: float) -> np.ndarray:
    """Hours between every two stops; stop 0 is the camp. Desert tracks: 1.3 x straight."""
    p = np.vstack([camp, xy])
    return 1.3 * np.sqrt(((p[:, None] - p[None]) ** 2).sum(2)) / kmh


def hours(route: list[int], d: np.ndarray, w: Week) -> float:
    stops = [0, *route, 0]
    return sum(d[a, b] for a, b in zip(stops, stops[1:], strict=False)) + w.survey_hours * len(
        route
    )


def _fill(routes, used, left, prize, d, w, rng=None):
    """Insert the best remaining stop, by prize per extra hour, until nothing fits."""
    left = set(left)
    while left:
        cells = np.fromiter(left, int)
        best = (0.0, None)
        for k, route in enumerate(routes):
            stops = np.array([0, *route, 0])
            a, b = stops[:-1], stops[1:]
            extra = d[cells][:, a] + d[cells][:, b] - d[a, b] + w.survey_hours
            at = extra.argmin(1)
            cost = extra[np.arange(len(cells)), at]
            rate = np.where(used[k] + cost <= w.hours + 1e-9, prize[cells] / cost, -1)
            if rng is not None:
                rate = rate * rng.uniform(0.85, 1.15, len(rate))
            i = rate.argmax()
            if rate[i] > best[0]:
                best = (rate[i], (k, int(cells[i]), int(at[i]), cost[i]))
        if best[1] is None:
            break
        k, cell, at, cost = best[1]
        routes[k].insert(at, cell)
        used[k] += cost
        left.discard(cell)
    return left


def plan(prize, camp, xy, week: Week | None = None, rounds: int = 60, seed: int = 0):
    """Routes as lists of positions in `prize`, one per team."""
    w = week or Week()
    rng = np.random.default_rng(seed)
    d = travel(camp, xy, w.kmh)
    value = np.concatenate([[0.0], np.maximum(np.asarray(prize, float), 0)])
    routes, used = [[] for _ in range(w.teams)], np.zeros(w.teams)
    left = _fill(routes, used, np.flatnonzero(value > 0), value, d, w)

    def total(rs):
        return sum(value[r].sum() for r in rs if r)

    now, top = total(routes), total(routes)
    best = [r[:] for r in routes]
    heat = 0.02 * max(now, 1e-9)
    for k in range(rounds):
        trial, free = [r[:] for r in routes], set(left)
        served = [c for r in trial for c in r]
        if not served:
            break
        if rng.random() < 0.5:  # clear a neighbourhood
            seed_cell = served[rng.integers(len(served))]
            out = sorted(served, key=lambda c: d[seed_cell, c])[: rng.integers(2, 10)]
        else:  # or send whole teams back to be planned again
            out = [c for t in rng.choice(w.teams, min(2, w.teams), replace=False) for c in trial[t]]
        gone = set(out)
        trial = [[c for c in r if c not in gone] for r in trial]
        time = np.array([hours(r, d, w) for r in trial])
        rest = _fill(trial, time, free | gone, value, d, w, rng)
        got = total(trial)
        if got > now or rng.random() < np.exp((got - now) / (heat * (1 - k / rounds) + 1e-12)):
            routes, left, now = trial, rest, got
            if now > top + 1e-12:
                top, best = now, [r[:] for r in routes]
    return [[c - 1 for c in r] for r in best]
