import numpy as np

from aman import campaign, terrain
from aman.belief import Belief
from aman.search import worth
from aman.world import make

T = terrain.load()


def test_a_short_campaign_beats_sweeping_and_repeats_exactly():
    a = campaign.scores(*campaign.run(T, 21, "Aman", weeks=6))
    again = campaign.scores(*campaign.run(T, 21, "Aman", weeks=6))
    row = campaign.scores(*campaign.run(T, 21, "Sweep in rows", weeks=6))
    assert a["found"] == again["found"] > row["found"]
    assert a["found_by_week"] == sorted(a["found_by_week"])


def test_looking_ahead_only_adds_and_skips_surveyed_cells():
    w = make(T, 22)
    b = Belief(w.sketch, w.sheet, T.land, w.detect, w.false_alarm)
    b.record(b.cells[:50], np.zeros(50, bool))
    plain, ahead = worth(b, 500, look=0), worth(b, 500, look=0.5)
    assert (ahead >= plain).all() and (ahead > plain).any()
    assert (ahead[:50] == -1).all()
