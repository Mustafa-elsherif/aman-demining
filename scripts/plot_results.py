"""The README's chart: finds by week, and the comparison under worse conditions."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PAPER, INK, SOFT, GRID = "#faf4e3", "#2a2a22", "#5d5847", "#cddbe2"
LINES = {
    "Aman": "#bb3324",
    "Follow finds": "#b0801f",
    "Aman, map not corrected": "#2b5a99",
    "Old map first": "#8a4f9e",
    "Sweep in rows": "#2f8a55",
}
PLACE = {"Aman": 0, "Follow finds": 1.2, "Aman, map not corrected": -1.2}  # points, up or down


def main() -> None:
    r = json.loads((ROOT / "docs" / "results.json").read_text(encoding="utf-8"))["stress"]
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(12, 4.8), dpi=150, facecolor=PAPER, gridspec_kw={"width_ratios": [1.25, 1]}
    )
    for ax in (left, right):
        ax.set_facecolor(PAPER)
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color(SOFT)
        ax.tick_params(colors=SOFT, labelsize=9.5)
        ax.set_axisbelow(True)
    for way, colour in LINES.items():
        y = [0, *(100 * v for v in r["As designed"][way]["found_by_week"])]
        left.plot(range(41), y, color=colour, lw=3 if way == "Aman" else 1.8)
        left.annotate(
            f"{way}  {y[-1]:.0f}%",
            (40, y[-1] + PLACE.get(way, 0)),
            xytext=(8, 0),
            textcoords="offset points",
            va="center",
            fontsize=9.5,
            color=INK,
        )
    left.grid(color=GRID)
    left.set_xlim(0, 40)
    left.set_ylim(0, 72)
    left.set_xlabel("Week", color=SOFT)
    left.set_title(
        "Contaminated cells found, % (24 unseen worlds)", loc="left", color=INK, fontsize=11
    )
    names = {
        "As designed": "Main setting",
        "Map twice as far out": "Map twice\nas far out",
        "Half the belts not on the map": "Half the belts\nnot on the map",
        "Detector misses 30%": "Detector\nmisses 30%",
    }
    for i, key in enumerate(names):
        for j, way in enumerate(("Aman", "Follow finds")):
            v = 100 * r[key][way]["found"]
            right.bar(i + (j - 0.5) * 0.36, v, 0.34, color=LINES[way], label=way if not i else None)
            right.text(
                i + (j - 0.5) * 0.36, v + 1, f"{v:.0f}", ha="center", fontsize=9.5, color=INK
            )
    right.set_xticks(range(len(names)), names.values())
    right.set_yticks([])
    right.spines["left"].set_visible(False)
    right.set_ylim(0, 80)
    right.legend(frameon=False, loc="upper right", ncols=2, fontsize=9.5)
    right.set_title(
        "The same after 40 weeks, in worse conditions", loc="left", color=INK, fontsize=11
    )
    fig.tight_layout()
    fig.savefig(ROOT / "docs" / "results.png", facecolor=PAPER)


if __name__ == "__main__":
    main()
