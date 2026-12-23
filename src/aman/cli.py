"""aman serve | next | example | world | plan | replay.

serve opens the planning room in a browser. next plans a week from your own old map and
results. The others work in invented worlds, where the truth is known.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

from . import campaign as C
from . import own, terrain
from .route import Week

INVENTED = "Every mine position here is invented. Nothing shown says real ground is safe."


def _pair(text: str) -> tuple[int, int]:
    rows, _, cols = text.lower().partition("x")
    try:
        pair = int(rows), int(cols)
    except ValueError:
        pair = (0, 0)
    if not (1 <= pair[0] <= 10 and 1 <= pair[1] <= 10):
        raise argparse.ArgumentTypeError("sheets are written as rows x columns, such as 2x2")
    return pair


def _count(low: int, high: int):
    def read(text: str) -> int:
        n = int(text) if text.lstrip("-").isdigit() else low - 1
        if not low <= n <= high:
            raise argparse.ArgumentTypeError(f"must be a whole number from {low} to {high}")
        return n

    return read


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="aman",
        description=__doc__,
        epilog=own.NOTE,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    todo = p.add_subparsers(dest="action", required=True)
    q = todo.add_parser("serve", help="open the planning room on this machine")
    q.add_argument("--port", type=_count(0, 65535), default=8000)
    q.add_argument("--host", default="127.0.0.1", help="address to listen on (for containers)")

    q = todo.add_parser("next", help="plan a week from your own map and results")
    q.add_argument("--map", type=Path, required=True, help="old minefield map, GeoJSON")
    q.add_argument("--results", type=Path, help="surveys so far, CSV of lat,lon,found")
    q.add_argument("--teams", type=_count(1, 50), default=8)
    q.add_argument("--hours", type=float, default=Week.hours, help="working hours a week")
    q.add_argument("--survey-hours", type=float, default=Week.survey_hours, help="hours a cell")
    q.add_argument("--kmh", type=float, default=Week.kmh, help="speed on desert tracks")
    q.add_argument("--weeks-left", type=_count(0, 1000), default=30, help="after this one")
    q.add_argument(
        "--sheets",
        type=_pair,
        default=(1, 1),
        help="how the old map was split into sheets, such as 2x2",
    )
    q.add_argument("--camp", type=float, nargs=2, metavar=("LAT", "LON"))
    q.add_argument(
        "--first",
        type=float,
        nargs=4,
        metavar=("W", "S", "E", "N"),
        help="ground needed first; its cells count three times",
    )
    q.add_argument("--tile", type=Path, help="Copernicus GLO-30 tile, for ground other than ours")
    q.add_argument("--bounds", type=float, nargs=4, metavar=("W", "S", "E", "N"))
    q.add_argument("--out", type=Path, default=Path("week.geojson"))
    q.add_argument("--risk", type=Path, help="also write every cell's risk to this CSV")

    q = todo.add_parser("example", help="write an invented map and results to try next with")
    q.add_argument("folder", type=Path)

    for name, about in (
        ("world", "what the old map gets wrong in an invented world"),
        ("plan", "routes for one week in an invented world"),
        ("replay", "run a whole campaign in an invented world and score it"),
    ):
        q = todo.add_parser(name, help=about)
        q.add_argument("--world", type=_count(0, 999_999), default=2000)
        if name != "world":
            q.add_argument("--teams", type=_count(1, 50), default=8)
        if name == "plan":
            q.add_argument("--after", type=_count(0, 200), default=0, help="weeks already worked")
        if name == "replay":
            q.add_argument("--weeks", type=_count(1, 200), default=40)
            q.add_argument("--way", choices=list(C.WAYS), default="Aman")
    return p


def _next(a) -> dict:
    if (a.tile is None) != (a.bounds is None):
        raise ValueError("--tile and --bounds go together")
    if not (0 < a.survey_hours <= a.hours <= 168 and 0 < a.kmh <= 100):
        raise ValueError("hours, survey hours and speed must be positive and possible in a week")
    t = terrain.load() if a.tile is None else terrain.grid(a.tile, tuple(a.bounds))
    sketch = own.old_map(a.map, t)
    done, found, outside = np.array([], int), np.array([], bool), 0
    if a.results:
        done, found, outside = own.results(a.results, t)
    camp = t.from_lonlat(np.array(a.camp[::-1])) if a.camp else None
    week = Week(a.teams, a.hours, a.survey_hours, a.kmh)
    plan = own.next_week(
        t, sketch, done, found, week, a.weeks_left, camp, a.sheets, a.first, outside
    )
    a.out.write_text(json.dumps(own.geojson(t, plan)) + "\n", encoding="utf-8")
    if a.risk:
        with a.risk.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([("lat", "lon", "risk", "passes"), *own.risk_table(t, plan)])
    b = plan.belief
    return {
        "routes": str(a.out),
        "cells_to_survey": int(sum(len(r) for r in plan.routes)),
        "results_used": plan.used,
        "results_outside_the_window": plan.outside,
        "cells_surveyed": int((b.passes > 0).sum()),
        "cells": len(b.cells),
        "old_map_moved_km_east_south": np.round(-b.shift_km(), 2).tolist(),
        "note": own.NOTE,
    }


def _example(a, t) -> dict:
    c = C.Campaign(t, 77)
    for k in range(6):
        c.step(39 - k)
    b, seen = c.belief, np.flatnonzero(c.belief.passes)
    alarm = b.log_a[seen] - b.log_b[seen] > 0  # each was surveyed once, so this is its result
    old, done = own.example(t, c.world, b.cells[seen], alarm, a.folder)
    return {
        "map": str(old),
        "results": str(done),
        "note": INVENTED,
        "try": f"aman next --map {old} --results {done} --sheets 2x2",
    }


def _serve(a) -> int:
    from .serve import server

    room = server(a.port, a.host)
    print(
        f"The planning room is open at http://localhost:{room.server_port}/ (Ctrl+C closes it)",
        flush=True,
    )
    try:
        room.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        room.server_close()
    return 0


def main(argv: list[str] | None = None, out=sys.stdout) -> int:
    a = parser().parse_args(argv)
    try:
        if a.action == "serve":
            return _serve(a)
        if a.action == "next":
            shown = _next(a)
        else:
            t = terrain.load()
            if a.action == "example":
                shown = _example(a, t)
            elif a.action == "world":
                w = C.W.make(t, a.world)
                shown = {
                    "cells": int(t.land.sum()),
                    "contaminated": int(w.mined.sum()),
                    "marked_on_old_map": int(w.sketch.sum()),
                    "marked_and_contaminated": int((w.sketch & w.mined).sum()),
                    "sheet_shifts_km": np.round(w.shifts, 2).tolist(),
                    "note": INVENTED,
                }
            elif a.action == "plan":
                log = C.run(t, a.world, weeks=a.after + 1, week=Week(teams=a.teams), keep=True)[2]
                at = np.round(t.lonlat(t.xy()), 4)
                routes = [[at[c].tolist() for c in r] for r in log.routes[-1]]
                shown = {"week": a.after + 1, "teams_lon_lat": routes, "note": INVENTED}
            else:
                b, w, log = C.run(t, a.world, a.way, a.weeks, Week(teams=a.teams))
                shown = {"way": a.way, "weeks": a.weeks, **C.scores(b, w, log), "note": INVENTED}
                shown.pop("found_by_week")
        print(json.dumps(shown, indent=2), file=out)
        return 0
    except (OSError, ValueError, ImportError) as error:
        print(f"aman: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
