# Evaluation

`python scripts/evaluate.py` repeats the comparison (228 campaigns, about 45 minutes on two cores) and writes `docs/results.json`. `python scripts/calibrate.py` writes `docs/calibration.json`.

## How it was kept fair

- **Tuning and testing never met.** Settings were chosen on invented worlds 1000 to 1007. The comparison below uses worlds 2000 to 2023, run once, after every setting was fixed.
- **The worlds do not follow the model.** Aman assumes each map sheet was only shifted. In the worlds, sheets are also turned, belts bend and have gaps, a fifth of belt sections are missing from the map, two belts on the map were never laid, and ten patches appear on no map.
- **Every way of deciding gets the same teams, hours, router and detector**, in the same worlds. Only the choice of cells differs.
- The main measure is the share of contaminated cells found in 40 weeks with 8 teams, which is enough to survey 18% of the ground. Intervals are 95% bootstrap intervals over worlds.

## Main comparison, 24 worlds

| Way of deciding | Found | Aman ahead by | Aman won |
|---|---|---|---|
| **Aman** | **65.7%** [63.5–68.0] | | |
| No look-ahead: go to the likeliest cells | 63.8% [60.8–66.8] | 2.0 points [0.5–3.5] | 17 of 24 |
| No spatial field: cells tell nothing about their neighbours | 54.2% [50.3–57.9] | 11.5 points [9.2–14.2] | 24 of 24 |
| Follow finds outward, then the map | 49.7% [46.5–53.0] | 16.1 points [13.5–18.6] | 23 of 24 |
| Map not corrected: sheets stay where they were drawn | 41.4% [36.4–46.5] | 24.3 points [20.3–28.4] | 24 of 24 |
| Old map first | 33.7% [29.0–38.4] | 32.0 points [28.4–35.7] | 24 of 24 |
| Sweep in rows | 17.1% [15.5–18.6] | 48.6 points [45.3–51.9] | 24 of 24 |

Correcting the map is worth the most, 24 points. Without it, a full statistical model does *worse* than simply following finds: it keeps trusting a map that is a kilometre out. Looking ahead is worth little, 2 points, but the interval stays above zero.

The sheets start 1.17 km from their true place on average. After 40 weeks Aman has them 0.63 km out.

## Worse conditions, 12 worlds each, nothing retuned

| | Aman | Follow finds | Ahead by | Won |
|---|---|---|---|---|
| Map twice as far out, sheets turned more | 57.1% | 45.1% | 12.0 points [8.3–15.9] | 12 of 12 |
| Half the belts missing from the map, five false belts | 51.5% | 45.3% | 6.2 points [3.0–9.8] | 10 of 12 |
| Detector misses 30% and gives 8% false alarms, and the planner is not told | 48.0% | 34.8% | 13.2 points [10.3–15.8] | 12 of 12 |

Another machine can end a few finds apart, because two nearly equal cells may swap places and every later week follows from that. The campaign on the page ends at 930 finds here and 911 on GitHub's machines; CI allows five points.

## Do the risk numbers mean what they say?

Cells of all 24 worlds after the last week, grouped by the risk Aman gave them:

| Cells | Said | Was |
|---|---|---|
| Never surveyed, all | 9.3% | 3.8% |
| Surveyed, all | 47.6% | 48.1% |
| Surveyed, risk below 1% | 0.7% | 0 of 1,718 contaminated |
| Surveyed, risk 5–10% | 7.4% | 2.9% |
| Surveyed, risk 10–20% | 13.4% | **24.6%** |
| Surveyed, risk 20–35% | 24.6% | **48.6%** |
| Surveyed, risk above 95% | 97.8% | 98.5% |

## What does not work

- **A clean pass inside a belt reassures Aman too much.** Cells surveyed once with nothing found, in the middle of a belt, were given 10 to 35% when the truth was about twice that. The model expects belts to be patchier than they are. Anyone using these numbers should send a second pass before believing a clean one next to finds.
- **Unsurveyed land is given too much risk**, 9.3% against 3.8%. That is the safe direction, but it means almost no land can be proposed for release without a visit.
- **When half the belts are missing, correcting the map stops helping.** The sheets end slightly further from their true place (1.33 km) than they started (1.19 km), because finds from unmapped belts pull them the wrong way. Aman still finds more, thanks to the spatial field.
- **Releasing land is not what it is for.** Sweeping in rows leaves 1,046 cells below 1% risk; Aman leaves 72, because it goes where the mines are. A programme that wants land released quickly needs a different aim.
- **All of this is simulation.** The worlds copy the general shape of the problem, not any real field. Only a trial against ground that has already been cleared and recorded could show how Aman does in the Western Desert; [safety.md](safety.md) describes one.

## Routing

On 12 small cases (11 cells, 2 teams) solved to proved optimality with OR-Tools CP-SAT, the router reached 99.9% of the best value on average and 98.8% at worst. On 12 full weeks it kept 99.2% of the value the week would have with no travel at all, which no router can beat.
