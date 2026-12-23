import csv
import io
import json

import pytest

from aman.cli import main


def run(*args):
    out = io.StringIO()
    code = main([str(a) for a in args], out=out)
    return code, json.loads(out.getvalue()) if code == 0 else None


def test_world_and_plan_say_the_mines_are_invented():
    code, shown = run("world")
    assert code == 0 and "invented" in shown["note"]
    assert shown["marked_and_contaminated"] < shown["marked_on_old_map"]
    code, shown = run("plan", "--teams", 3)
    assert code == 0 and len(shown["teams_lon_lat"]) == 3 and all(shown["teams_lon_lat"])


def test_replay_scores_a_short_campaign():
    code, shown = run("replay", "--weeks", 2)
    assert code == 0 and 0 < shown["found"] < 1


def test_the_example_leads_to_routes_and_risks(tmp_path):
    code, shown = run("example", tmp_path)
    assert code == 0 and "invented" in shown["note"]
    out, risk = tmp_path / "week.geojson", tmp_path / "risk.csv"
    code, shown = run(
        "next",
        "--map",
        shown["map"],
        "--results",
        shown["results"],
        "--sheets",
        "2x2",
        "--camp",
        30.72,
        28.82,
        "--teams",
        4,
        "--out",
        out,
        "--risk",
        risk,
    )
    assert (
        code == 0 and shown["results_used"] > 200 and len(shown["old_map_moved_km_east_south"]) == 4
    )
    doc = json.loads(out.read_text())
    assert {f["properties"]["team"] for f in doc["features"]} == {1, 2, 3, 4}
    with risk.open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == shown["cells"] and all(0 < float(r["risk"]) < 1 for r in rows)


def test_impossible_requests_are_refused(tmp_path, capsys):
    for wrong in (
        ["replay", "--weeks", 0],
        ["plan", "--teams", "many"],
        ["next", "--map", "x", "--sheets", "2by2"],
    ):
        with pytest.raises(SystemExit):
            run(*wrong)
    assert run("next", "--map", tmp_path / "missing.geojson")[0] == 1
    capsys.readouterr()
    (tmp_path / "m.geojson").write_text("{}")
    assert run("next", "--map", tmp_path / "m.geojson")[0] == 1
    assert "not a GeoJSON map" in capsys.readouterr().err
    assert run("next", "--map", tmp_path / "m.geojson", "--kmh", 0)[0] == 1
    assert run("next", "--map", tmp_path / "m.geojson", "--tile", "t.tif")[0] == 1
