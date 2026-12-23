"""Do the risk numbers mean what they say? On the final worlds, after the last week, group
cells by the risk Aman gave them and count how many were contaminated.

Writes docs/calibration.json. It also repeats Aman's row of docs/results.json."""

from __future__ import annotations

import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from aman import campaign as C
from aman import terrain

ROOT = Path(__file__).resolve().parent.parent
EDGES = [0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 0.95, 1.0]


def one(seed: int):
    b, w, log = C.run(terrain.load(), seed)
    truth, new = w.mined.ravel()[b.cells], b.passes == 0
    bins = np.clip(np.searchsorted(EDGES, b.risk, side="right") - 1, 0, len(EDGES) - 2)
    out = []
    for m in (new, ~new):
        n = len(EDGES) - 1
        out.append([np.bincount(bins[m], w, n) for w in (None, b.risk[m], truth[m].astype(float))])
    return log.found[-1] / log.mined, out


def main() -> None:
    old = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))
    seeds = range(old["first_seed"], old["first_seed"] + old["worlds"])
    with Pool() as pool:
        done = pool.map(one, seeds, chunksize=1)
    report = {"worlds": len(done), "found": round(float(np.mean([f for f, _ in done])), 4)}
    for k, name in enumerate(("never_surveyed", "surveyed")):
        n, risk, mined = (sum(d[k][j] for _, d in done) for j in range(3))
        report[name] = [
            {
                "from": EDGES[i],
                "to": EDGES[i + 1],
                "cells": int(n[i]),
                "said": round(float(risk[i] / n[i]), 4),
                "was": round(float(mined[i] / n[i]), 4),
            }
            for i in range(len(n))
            if n[i] >= 50
        ]
        report[name + "_total"] = {
            "said": round(float(risk.sum() / n.sum()), 4),
            "was": round(float(mined.sum() / n.sum()), 4),
        }
    text = json.dumps(report, indent=1) + "\n"
    (ROOT / "docs" / "calibration.json").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
