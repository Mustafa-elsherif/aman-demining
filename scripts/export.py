"""Write one replayable campaign and the results for the page. The world is number 2000,
the first of the final comparison, not picked for its look."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from aman import campaign as C
from aman import page, terrain

ROOT = Path(__file__).resolve().parent.parent
SEED, WEEKS = 2000, 40


def main() -> None:
    t = terrain.load()
    c, rival = C.Campaign(t, SEED), C.Campaign(t, SEED, "Follow finds")
    weeks = {"risk": [], "routes": [], "alarms": [], "shifts": []}
    for k in range(WEEKS):
        did = c.step(WEEKS - k - 1)
        rival.step(WEEKS - k - 1, settle=False)
        weeks["risk"].append(page.risk(c.belief))
        weeks["routes"].append(did["routes"])
        weeks["alarms"].append(did["alarms"])
        weeks["shifts"].append(np.round(c.belief.shift_km(), 3).tolist())
    out = {
        "seed": SEED,
        "first_week": 1,
        **page.scene(t, c),
        **weeks,
        "found": c.log.found,
        "surveyed": c.log.surveyed,
        "rival_found": rival.log.found,
        "results": json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8")),
    }
    # A script, not JSON, so the page also opens straight from a folder with no server.
    text = "window.AMAN = " + json.dumps(out, separators=(",", ":"), allow_nan=False) + ";\n"
    (ROOT / "docs" / "data.js").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
