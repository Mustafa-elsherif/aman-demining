import numpy as np

from aman import terrain, world

T = terrain.load()


def test_a_world_is_repeatable_and_its_map_is_wrong():
    a, b = world.make(T, 5), world.make(T, 5)
    assert (a.mined == b.mined).all() and (a.sketch == b.sketch).all()
    assert 0.05 < a.mined[T.land].mean() < 0.2
    # The old map helps, but most of what it marks is not where it says.
    assert a.mined.mean() < a.mined[a.sketch].mean() < 0.6


def test_no_mines_in_water_and_worlds_differ():
    a, b = world.make(T, 1), world.make(T, 2)
    assert not (a.mined & ~T.land).any() and (a.mined != b.mined).any()


def test_surveys_err_at_the_stated_rates():
    w = world.make(T, 3)
    rng = np.random.default_rng(0)
    yes, no = np.flatnonzero(w.mined), np.flatnonzero(~w.mined)
    hit = world.survey(w, np.repeat(yes, 20), rng).mean()
    false = world.survey(w, np.repeat(no, 5), rng).mean()
    assert abs(hit - w.detect.ravel()[yes].mean()) < 0.01 and abs(false - 0.03) < 0.005
