# Safety and limits

## What Aman must not be used for

- **Declaring land safe.** Only clearance and quality control under national standards, or the International Mine Action Standards, can do that. A low number from Aman means "survey elsewhere first", nothing more.
- **Deciding where a person may walk, graze animals, build or drive.**
- **Finding a mine inside a cell.** A cell is 6.25 hectares. Aman knows nothing about what is in it beyond "contaminated" or "not".

## Why the maps here are invented

A public tool that drew likely positions of real mines could send people toward them, whether to salvage explosives or to avoid places that are in fact dangerous. So the repository holds no real minefield, the pages say so, and the planner for real files works only on the user's own machine, with the user's own records.

## Known weaknesses

They are measured in [evaluation.md](evaluation.md). The two that matter most in the field:

1. After one clean pass inside a belt, the remaining risk is about twice what Aman says. Plan a second pass near finds.
2. If a large part of the fields is missing from the map, the sheets can be pulled the wrong way. Watch whether the estimated displacement settles; one that keeps moving is a warning.

## How a field trial could work

1. Choose ground that has **already been cleared and recorded**, so no one is put at risk.
2. Give Aman the old map as it was before clearance, and hide the clearance records.
3. Each simulated week, let Aman choose cells and answer from the hidden records.
4. Compare the order in which it would have found the contaminated cells with the order in which clearance really went.
5. Only then consider running it beside a live programme, as advice that officers may ignore, with every disagreement written down.

The survey time, speed and detector rates must come from the teams themselves; `aman next` takes the first two as options.
