"""Run the page's campaign again and compare it with what the page shows.

Machines round differently, two nearly equal cells can swap places, and one changed choice
changes every later week. So the two may differ by a few points at the end.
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
        print(f"{way}: {log.found[-1]} found, the page says {page[key][-1]} of {page['mined']}")
        bad += gap > MOST or log.mined != page["mined"]
    return bad


if __name__ == "__main__":
    sys.exit(main())
