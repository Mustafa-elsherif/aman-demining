"""What the evidence says about every cell, and about how far the old map is out.

Two things are unknown at once: which cells are contaminated, and where each sheet of the
old map really belongs. Each cell's chance of contamination is

    logit P(contaminated) = map term (after moving the sheet) + u

where u is a smooth field (a Matern Gaussian Markov random field, Lindgren et al. 2011)
that carries what the map missed. Survey results enter through the detector's own error
rates, so one clean pass lowers a cell's risk without ever making it zero.

The posterior of u is a Laplace approximation on sparse matrices; draws from it are exact
draws from that approximation (perturbing the right-hand side, Papandreou and Yuille, 2010).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import ndimage, sparse
from scipy.sparse.linalg import splu
from scipy.special import expit, logit, logsumexp

from .terrain import CELL_KM

DRAWS = 192
REACH = 8  # sheets are tried up to this many cells (2 km) out of place, each way
STEPS = np.array([(dy, dx) for dy in range(-REACH, REACH + 1) for dx in range(-REACH, REACH + 1)])


@dataclass(frozen=True)
class Prior:
    on_map: float = 0.55  # chance a cell the (placed) map marks is contaminated
    off_map: float = 0.035
    shift_km: float = 1.0
    range_km: float = 1.0  # how far u stays alike
    spread: float = 1.3  # its standard deviation, in log odds
    move_map: bool = True  # False: trust the map where it was drawn
    smooth: bool = True  # False: cells tell nothing about their neighbours


def _placed(sketch: np.ndarray) -> np.ndarray:
    """The map moved by every step: placed[k] is the sketch if the sheet were drawn STEPS[k]
    away from the truth. Softened by a cell, since sheets were also turned and belts bend."""
    pad = np.pad(sketch.astype(float), REACH)
    pad = np.maximum(pad, 0.75 * ndimage.maximum_filter(pad, 3))
    h, w = sketch.shape
    return np.stack(
        [pad[REACH + dy : REACH + dy + h, REACH + dx : REACH + dx + w].ravel() for dy, dx in STEPS]
    ).astype("f4")


def _field(shape, land, range_km, spread) -> sparse.csc_matrix:
    """The square root K of the field's precision K'K, on land cells only."""
    h, w = shape
    index = np.full(shape, -1)
    index[land] = np.arange(land.sum())
    pairs = []
    for a, b in ((index[:, :-1], index[:, 1:]), (index[:-1], index[1:])):
        ok = (a >= 0) & (b >= 0)
        pairs.append(np.column_stack([a[ok], b[ok]]))
    ij = np.vstack(pairs)
    n = int(land.sum())
    adj = sparse.coo_matrix((np.ones(len(ij)), (ij[:, 0], ij[:, 1])), (n, n))
    adj = (adj + adj.T).tocsr()
    lap = sparse.diags(np.asarray(adj.sum(1)).ravel()) - adj
    kappa2 = 8 * (CELL_KM / range_km) ** 2  # range = sqrt(8 nu)/kappa with nu = 1
    tau = 1 / (spread * np.sqrt(4 * np.pi * kappa2))
    return sparse.csc_matrix(tau * (kappa2 * sparse.identity(n) + lap))


class Belief:
    def __init__(self, sketch, sheet, land, detect, false_alarm, prior: Prior | None = None):
        self.prior = p = prior or Prior()
        self.shape, self.land = land.shape, land
        self.cells = np.flatnonzero(land)  # position in the full grid of each land cell
        self.where = np.full(land.size, -1)
        self.where[self.cells] = np.arange(len(self.cells))
        self.sheet = sheet.ravel()[self.cells]
        self.placed = _placed(sketch)[:, self.cells]
        far = (STEPS**2).sum(1) * CELL_KM**2
        self.log_shift = np.tile(-far / (2 * p.shift_km**2), (sheet.max() + 1, 1))
        if not p.move_map:
            self.log_shift[:, far > 0] = -np.inf
        self.log_shift -= logsumexp(self.log_shift, axis=1, keepdims=True)
        self.hit = np.log(detect.ravel()[self.cells])
        self.miss = np.log1p(-detect.ravel()[self.cells])
        self.fa, self.quiet = np.log(false_alarm), np.log1p(-false_alarm)
        n = len(self.cells)
        self.log_a, self.log_b = np.zeros(n), np.zeros(n)  # evidence if mined, if clean
        self.passes = np.zeros(n, int)
        spread = p.spread if p.smooth else 0.05
        self.root = _field(self.shape, land, p.range_km, spread)
        self.precision = (self.root.T @ self.root).tocsc()
        self.u = np.zeros(n)
        self._refresh()

    def record(self, grid_cells: np.ndarray, alarms: np.ndarray, settle: bool = True) -> None:
        """Take in survey results. settle=False only stores them, for rules that never look."""
        i = self.where[grid_cells]
        np.add.at(self.log_a, i, np.where(alarms, self.hit[i], self.miss[i]))
        np.add.at(self.log_b, i, np.where(alarms, self.fa, self.quiet))
        np.add.at(self.passes, i, 1)
        if settle:
            self._refresh()

    def shift_weights(self) -> np.ndarray:
        """Posterior chance of each displacement, one row per sheet. The smooth field is
        left out here, so evidence is slightly over-counted; it is tempered to allow for it."""
        seen = np.flatnonzero(self.passes)
        logw = self.log_shift.copy()
        if self.prior.move_map and len(seen):
            q = self.prior.off_map + (self.prior.on_map - self.prior.off_map) * self.placed[:, seen]
            ll = np.logaddexp(np.log(q) + self.log_a[seen], np.log1p(-q) + self.log_b[seen])
            for k in range(len(logw)):
                logw[k] += 0.5 * ll[:, self.sheet[seen] == k].sum(1)
        return np.exp(logw - logsumexp(logw, axis=1, keepdims=True))

    def shift_km(self) -> np.ndarray:
        """Best guess of each sheet's displacement, km (x, y)."""
        return self.shift_weights() @ STEPS[:, ::-1] * CELL_KM

    def _refresh(self) -> None:
        weights = self.shift_weights()
        shown = np.empty(len(self.cells))
        for k in range(len(weights)):
            m = self.sheet == k
            shown[m] = weights[k] @ self.placed[:, m]
        p = self.prior
        self.base = logit(p.off_map + (p.on_map - p.off_map) * shown)
        gap = self.log_a - self.log_b
        for _ in range(30):
            eta = self.base + self.u
            prior, post = expit(eta), expit(eta + gap)
            # p(1-p) bounds the curvature, so every step is safe even where the mixture's
            # own curvature is not positive.
            curve = np.where(self.passes > 0, prior * (1 - prior), 0) + 1e-9
            slope = np.where(self.passes > 0, post - prior, 0) - self.precision @ self.u
            step = splu(
                self.precision + sparse.diags(curve, format="csc"), permc_spec="MMD_AT_PLUS_A"
            ).solve(slope)
            self.u = self.u + step
            if np.abs(step).max() < 1e-3:
                break
        eta = self.base + self.u
        prior, post = expit(eta), expit(eta + gap)
        info = np.clip(prior * (1 - prior) - post * (1 - post), 0, None)
        self.info = np.where(self.passes > 0, info, 0) + 1e-9
        self.lu = splu(
            self.precision + sparse.diags(self.info, format="csc"), permc_spec="MMD_AT_PLUS_A"
        )
        rng = np.random.default_rng(7)  # the same noise each time: smoother comparisons
        z = self.root.T @ rng.standard_normal((len(self.u), DRAWS))
        z += np.sqrt(self.info)[:, None] * rng.standard_normal(z.shape)
        self.noise = self.lu.solve(z)
        # Each draw also places every sheet once, so doubt about the map stays in the draws.
        shown = np.empty(z.shape, "f4")
        for k in range(len(weights)):
            m = self.sheet == k
            pick = rng.choice(len(STEPS), z.shape[1], p=weights[k])
            shown[m] = self.placed[pick][:, m].T
        base = logit(p.off_map + (p.on_map - p.off_map) * shown)
        self.draws = expit(base + (self.u + gap)[:, None] + self.noise).astype("f4")
        self.risk = self.draws.mean(1).astype(float)

    def risk_map(self) -> np.ndarray:
        """Chance each cell is contaminated, NaN over water."""
        out = np.full(self.land.size, np.nan)
        out[self.cells] = self.risk
        return out.reshape(self.shape)
