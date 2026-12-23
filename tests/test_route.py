import numpy as np
import pytest

from aman.route import Week, hours, plan, travel


def test_every_team_is_back_in_time_and_no_cell_is_visited_twice():
    rng = np.random.default_rng(0)
    xy, prize, camp = rng.uniform(0, 25, (120, 2)), rng.random(120), np.array([12, 12])
    week = Week()
    routes = plan(prize, camp, xy, week)
    d = travel(camp, xy, week.kmh)
    served = [c for r in routes for c in r]
    assert len(routes) == week.teams and len(served) == len(set(served))
    assert all(hours([c + 1 for c in r], d, week) <= week.hours + 1e-6 for r in routes)
    # Search improves on the greedy start, or at least never loses to it.
    assert (
        prize[served].sum() >= prize[[c for r in plan(prize, camp, xy, week, 0) for c in r]].sum()
    )


def test_nothing_worth_visiting_means_nobody_leaves():
    assert plan(np.zeros(5), np.zeros(2), np.ones((5, 2))) == [[] for _ in range(8)]


def exact(prize, camp, xy, week):
    """The same problem in OR-Tools' CP-SAT, proved optimal."""
    cp_model = pytest.importorskip("ortools.sat.python.cp_model")
    d = np.round(travel(camp, xy, week.kmh) * 1000).astype(int)
    n, m = len(xy) + 1, cp_model.CpModel()
    visits = []
    for _ in range(week.teams):
        arcs, cost, go = [], [], [m.new_bool_var("") for _ in range(n)]
        for i in range(n):
            arcs.append((i, i, ~go[i]))
            for j in range(n):
                if i != j:
                    x = m.new_bool_var("")
                    arcs.append((i, j, x))
                    cost.append(x * int(d[i, j] + (week.survey_hours * 1000 if j else 0)))
        m.add_circuit(arcs)
        for i in range(1, n):
            m.add_implication(go[i], go[0])
        m.add(sum(cost) <= int(week.hours * 1000))
        visits.append(go)
    for i in range(1, n):
        m.add_at_most_one(go[i] for go in visits)
    points = np.round(prize * 1000).astype(int)
    m.maximize(sum(int(points[i - 1]) * go[i] for go in visits for i in range(1, n)))
    s = cp_model.CpSolver()
    s.parameters.max_time_in_seconds, s.parameters.num_workers = 60, 2
    assert s.solve(m) == cp_model.OPTIMAL
    return s.objective_value / 1000


def test_close_to_the_proved_best_on_small_cases():
    week, ratios = Week(teams=2, hours=24, kmh=5), []
    for seed in range(5):
        rng = np.random.default_rng(seed)
        xy, prize = rng.uniform(0, 20, (11, 2)), rng.random(11)
        got = prize[[c for r in plan(prize, np.array([10, 10]), xy, week) for c in r]].sum()
        ratios.append(got / exact(prize, np.array([10, 10]), xy, week))
    assert max(ratios) <= 1.002 and np.mean(ratios) > 0.97
