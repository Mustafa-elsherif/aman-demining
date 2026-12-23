"""Run the page's campaign again and compare it with what the page shows.

Machines round differently, and one changed choice changes every later week, so the two are
allowed to differ by a few points at the end; the first week must agree exactly.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from aman import campaign as C
from aman import terrain

ROOT = Path(__file__).resolve().parent.parent
MOST = 0.05


def main() -> int:
    text = (ROOT / "docs" / "data.js").read_text(encoding="utf-8")
    page = json.loads(text.removeprefix("window.AMAN = ").removesuffix(";\n"))
    bad = 0
    for way, key in (("Aman", "found"), ("Follow finds", "rival_found")):
        log = C.run(terrain.load(), page["seed"], way, len(page["found"]))[2]
        gap = abs(log.found[-1] - page[key][-1]) / page["mined"]
        same = log.found[0] == page[key][0] and log.mined == page["mined"]
        print(f"{way}: {log.found[-1]} found, the page says {page[key][-1]} of {page['mined']}")
        bad += gap > MOST or not same
    return bad


if __name__ == "__main__":
    sys.exit(main())
