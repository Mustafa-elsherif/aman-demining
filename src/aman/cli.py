"""aman world | plan | replay: see one invented world, plan a week in it, or run a campaign."""

from __future__ import annotations

import argparse
import json
import sys

import numpy as np

from . import campaign as C
from . import terrain
from .route import Week

NOTE = "Every mine position is invented. Nothing here describes real ground as safe."


def main(argv: list[str] | None = None, out=sys.stdout) -> int:
    p = argparse.ArgumentParser(prog="aman", description=__doc__, epilog=NOTE)
    p.add_argument("--world", type=int, default=2000, help="number of the invented world")
    todo = p.add_subparsers(dest="action", required=True)
    todo.add_parser("world", help="what the old map gets wrong in this world")
    one = todo.add_parser("plan", help="routes for a week, after some weeks of results")
    one.add_argument("--after", type=int, default=0, help="weeks already worked")
    run = todo.add_parser("replay", help="run a whole campaign and score it")
    run.add_argument("--weeks", type=int, default=40)
    run.add_argument("--way", choices=list(C.WAYS), default="Aman")
    for q in (one, run):
        q.add_argument("--teams", type=int, default=8)
    a = p.parse_args(argv)
    if min(getattr(a, "teams", 1), getattr(a, "weeks", 1), getattr(a, "after", 0) + 1) < 1:
        print("aman: teams and weeks must be positive", file=sys.stderr)
        return 2
    t = terrain.load()
    if a.action == "world":
        w = C.W.make(t, a.world)
        shown = {
            "cells": int(t.land.sum()),
            "contaminated": int(w.mined.sum()),
            "marked_on_old_map": int(w.sketch.sum()),
            "marked_and_contaminated": int((w.sketch & w.mined).sum()),
            "sheet_shifts_km": np.round(w.shifts, 2).tolist(),
            "note": NOTE,
        }
    elif a.action == "plan":
        b, _, log = C.run(t, a.world, weeks=a.after + 1, week=Week(teams=a.teams), keep=True)
        xy = t.xy()
        shown = {
            "week": a.after + 1,
            "teams": [[np.round(xy[c], 2).tolist() for c in r] for r in log.routes[-1]],
            "units": "km east and south of the north-west corner",
            "note": NOTE,
        }
    else:
        b, w, log = C.run(t, a.world, a.way, a.weeks, Week(teams=a.teams))
        shown = {"way": a.way, "weeks": a.weeks, **C.scores(b, w, log), "note": NOTE}
        shown.pop("found_by_week")
    print(json.dumps(shown, indent=2), file=out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
