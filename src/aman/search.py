"""Which cells are worth a team's day: finding mines now, against learning where to look next.

The rule follows efficient nonmyopic search (Jiang et al., 2017). Surveying a cell is worth
its chance of a find, plus how much its result, either way, is expected to raise the finds
of all the days still to come if they simply went to the most likely cells. The belief's
own draws give that second part: a result re-weights the draws that agree with it.
"""

from __future__ import annotations

import numpy as np

from .belief import Belief

LOOK = 0.5  # weight on the future, chosen on the tuning worlds (see docs/evaluation.md)


def worth(b: Belief, days_left: int, look: float = LOOK, candidates: int = 250) -> np.ndarray:
    """A score for every land cell; -1 for cells already surveyed."""
    fresh = b.passes == 0
    score = np.where(fresh, b.risk, -1.0)
    if look == 0 or days_left < 1 or fresh.sum() <= candidates:
        return score
    draws, n = b.draws, b.draws.shape[1]
    later = np.where(fresh, b.risk, 0)
    m = min(days_left, len(later) - 1)
    bar = np.partition(later, -m)[-m]  # a cell above this is worth a day already
    now = np.maximum(later - bar, 0).sum()
    spread = draws.std(1)
    top = np.argsort(-(score + 0.3 * np.where(fresh, spread, 0)), kind="stable")[:candidates]
    found = np.exp(b.hit[top])[:, None]
    alarm = draws[top] * found + (1 - draws[top]) * np.exp(b.fa)
    open_draws = (draws * fresh[:, None]).astype("f4")
    mean = open_draws.mean(1)
    noise = 2 * open_draws.std(1)
    gain = np.zeros(len(top))
    for like in (alarm, 1 - alarm):
        w = like / like.sum(1, keepdims=True)
        change = w.astype("f4") @ open_draws.T - mean
        # Finite draws link cells that have nothing to do with each other: keep only the
        # part of a change beyond two standard errors.
        doubt = noise * np.sqrt(np.maximum((w**2).sum(1, keepdims=True) - 1 / n, 0) + 1e-9)
        change = np.sign(change) * np.maximum(np.abs(change) - doubt, 0)
        gain += like.mean(1) * (np.maximum(later + change - bar, 0).sum(1) - now)
    score[top] += look * np.maximum(gain, 0)
    return score
