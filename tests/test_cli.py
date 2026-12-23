import io
import json

from aman.cli import main


def run(*args):
    out = io.StringIO()
    code = main(list(args), out=out)
    return code, json.loads(out.getvalue()) if code == 0 else None


def test_world_and_plan_say_the_mines_are_invented():
    code, shown = run("world")
    assert code == 0 and "invented" in shown["note"]
    assert shown["marked_and_contaminated"] < shown["marked_on_old_map"]
    code, shown = run("plan", "--teams", "3")
    assert code == 0 and len(shown["teams"]) == 3 and all(shown["teams"])


def test_replay_scores_a_short_campaign():
    code, shown = run("replay", "--weeks", "2")
    assert code == 0 and 0 < shown["found"] < 1


def test_impossible_numbers_are_refused(capsys):
    assert run("replay", "--weeks", "0")[0] == 2
    assert "positive" in capsys.readouterr().err
