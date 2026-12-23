"""The final comparison, on worlds no choice was made on. Writes docs/results.json.

Tuning used worlds 1000 to 1007. These are 2000 onwards; every setting was fixed first.
"""

from __future__ import annotations

import argparse
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from aman import campaign as C
from aman import terrain
from aman.world import Settings

ROOT = Path(__file__).resolve().parent.parent
FIRST = 2000
STRESS = {
    "As designed": Settings(),
    "Map twice as far out": Settings(shift_km=2.0, turn_deg=6.0),
    "Half the belts not on the map": Settings(missing=0.5, phantom=5),
    "Detector misses 30%": Settings(detect=0.70, false_alarm=0.08),
}


def one(job):
    way, stress, seed = job
    return way, stress, seed, C.scores(*C.run(terrain.load(), seed, way, settings=STRESS[stress]))


def interval(x, seed=1):
    rng = np.random.default_rng(seed)
    x = np.asarray(x, float)
    means = x[rng.integers(0, len(x), (4000, len(x)))].mean(1)
    return [round(float(v), 4) for v in np.percentile(means, [2.5, 97.5])]


def main(worlds: int, stressed: int, out: Path) -> None:
    seeds = range(FIRST, FIRST + worlds)
    jobs = [(w, "As designed", s) for s in seeds for w in C.WAYS]
    hard = [s for s in STRESS if s != "As designed"]
    jobs += [(w, h, s) for h in hard for s in seeds[:stressed] for w in ("Aman", "Follow finds")]
    with Pool() as pool:
        done = pool.map(one, jobs, chunksize=1)
    table = {}
    for way, stress, seed, s in done:
        table.setdefault(stress, {}).setdefault(way, {})[seed] = s
    report = {"worlds": worlds, "stressed_worlds": stressed, "first_seed": FIRST, "stress": {}}
    for stress, ways in table.items():
        block = {}
        for way, by_seed in ways.items():
            rows = [by_seed[s] for s in sorted(by_seed)]
            block[way] = {
                k: round(float(np.mean([r[k] for r in rows])), 4)
                for k in rows[0]
                if k != "found_by_week"
            }
            block[way]["found_ci95"] = interval([r["found"] for r in rows])
            block[way]["found_by_week"] = [
                round(float(v), 4) for v in np.mean([r["found_by_week"] for r in rows], 0)
            ]
            if way != "Aman":
                gap = [ways["Aman"][s]["found"] - by_seed[s]["found"] for s in sorted(by_seed)]
                block[way]["aman_ahead_by"] = round(float(np.mean(gap)), 4)
                block[way]["aman_ahead_ci95"] = interval(gap)
                block[way]["aman_won"] = int(sum(g > 0 for g in gap))
        report["stress"][stress] = block
    out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--worlds", type=int, default=24)
    p.add_argument("--stressed", type=int, default=12)
    p.add_argument("--out", type=Path, default=ROOT / "docs" / "results.json")
    a = p.parse_args()
    main(a.worlds, a.stressed, a.out)
