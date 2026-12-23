import numpy as np
import pytest

from aman import terrain, world
from aman.belief import STEPS, Belief, Prior

T = terrain.load()


@pytest.fixture(scope="module")
def surveyed():
    w = world.make(T, 11)
    b = Belief(w.sketch, w.sheet, T.land, w.detect, w.false_alarm)
    start = b.shift_km()
    before = b.risk.copy()
    rng = np.random.default_rng(0)
    cells = rng.choice(b.cells, 1500, replace=False)
    b.record(cells, world.survey(w, cells, rng))
    return w, b, start, before, cells


def test_surveys_pull_the_old_map_towards_its_true_place(surveyed):
    w, b, start, _, _ = surveyed
    assert np.allclose(start, 0, atol=1e-6)
    was = np.hypot(*(start - w.shifts).T).mean()
    now = np.hypot(*(b.shift_km() - w.shifts).T).mean()
    assert now < 0.7 * was


def test_risk_separates_mined_cells_even_where_nobody_went(surveyed):
    w, b, _, before, cells = surveyed
    rest = ~np.isin(b.cells, cells)
    truth = w.mined.ravel()[b.cells]

    def gap(r):
        return r[rest & truth].mean() - r[rest & ~truth].mean()

    assert gap(b.risk) > gap(before) > 0


def test_a_clean_pass_lowers_risk_but_never_to_zero():
    w = world.make(T, 12)
    b = Belief(w.sketch, w.sheet, T.land, w.detect, w.false_alarm)
    i = int(b.risk.argmax())
    risks = [b.risk[i]]
    for _ in range(3):
        b.record(b.cells[[i]], np.array([False]))
        risks.append(b.risk[i])
    assert risks[0] > risks[1] > risks[2] > risks[3] > 0


def test_the_map_stays_put_when_told_to():
    w = world.make(T, 13)
    b = Belief(w.sketch, w.sheet, T.land, w.detect, w.false_alarm, Prior(move_map=False))
    rng = np.random.default_rng(1)
    cells = rng.choice(b.cells, 200, replace=False)
    b.record(cells, world.survey(w, cells, rng))
    assert np.allclose(b.shift_km(), 0) and np.allclose(b.shift_weights().sum(1), 1)
    assert b.shift_weights().shape == (4, len(STEPS))


def test_draws_of_the_field_have_the_spread_the_matrix_says(surveyed):
    _, b, _, _, _ = surveyed
    some = np.arange(0, len(b.cells), 900)
    unit = np.zeros((len(b.cells), len(some)))
    unit[some, np.arange(len(some))] = 1
    exact = b.lu.solve(unit)[some, np.arange(len(some))]
    assert np.allclose(b.noise[some].var(1).mean(), exact.mean(), rtol=0.2)
