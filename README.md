# Aman · أمان

**Plans where demining teams should survey next, and corrects the old minefield map as they report back.** Built for the Second World War minefields of Egypt's Western Desert, where the surviving maps are sketches and mines turn up in places no map marks.

[![ci](https://github.com/Mustafa-elsherif/aman-demining/actions/workflows/ci.yml/badge.svg)](https://github.com/Mustafa-elsherif/aman-demining/actions/workflows/ci.yml)
[![licence](https://img.shields.io/badge/licence-MIT-3a4030)](LICENSE)

[**Open the planning room replay**](https://mustafa-elsherif.github.io/aman-demining/) · [العربية](README.ar.md)

![A survey campaign near El Alamein, drawn as a map sheet: the old map in blue, finds in red, team routes from the camp](docs/screen.png)

> The ground is real: Copernicus elevations west of El Alamein. **Every mine position is invented** to test the method. Aman ranks where to survey. It never declares land safe.

## The idea

An old minefield map can be badly placed and still be right about the shape of the fields. So Aman does not ask only "which cells are contaminated?" It asks two questions at once: which cells are contaminated, **and where does each sheet of the map really belong?** Every survey result, a find or a clean pass, answers a little of both. When a sheet slides back into place, everything drawn on it becomes useful again, including belts no team has reached.

Each week Aman then

1. updates the chance of contamination in 10,448 cells of 250 m,
2. values each cell by its chance of a find now *and* by what it would teach about the weeks ahead,
3. gives eight teams routes that fit their working hours.

## Results

24 invented worlds that no choice was made on; 40 weeks, 8 teams, 18% of the ground surveyed.

| Way of deciding | Contaminated cells found | |
|---|---|---|
| **Aman** | **65.7%** [63.5–68.0] | |
| Aman without looking ahead | 63.8% | what planning for later weeks adds |
| Aman without linking nearby cells | 54.2% | what the spatial field adds |
| Follow finds outward, then the map | 49.7% [46.5–53.0] | the strongest simple rule; Aman won in 23 of 24 worlds |
| Aman without correcting the map | 41.4% | what correcting the map adds |
| Old map first | 33.7% | |
| Sweep in rows | 17.1% | |

It stays ahead, not retuned, when the map is twice as far out (57% against 45%), when half the belts are missing from the map (51% against 45%) and when the detector misses 30% (48% against 35%). [Evaluation](docs/evaluation.md) has the intervals, the calibration and **what does not work**.

![Finds by week, and the same comparison under worse conditions](docs/results.png)

## Run it

Python 3.11 or newer. After installing, nothing needs the internet.

```bash
git clone https://github.com/Mustafa-elsherif/aman-demining && cd aman-demining
pip install .
aman serve            # the planning room, at http://localhost:8000
```

In the planning room, start a campaign, choose the number of teams, draw the ground you need first, and plan week after week beside the usual way of working.

**With your own map and results**, as GeoJSON and CSV, and routes back as GeoJSON for any GIS:

```bash
aman example try                       # writes an invented map and results to try with
aman next --map try/old_map.geojson --results try/results.csv --sheets 2x2 \
          --teams 6 --camp 30.72 28.82 --out week.geojson --risk risk.csv
```

For a laptop that never sees a network, build the [offline kit](docs/deploy.md): one zip with everything, for Windows or Linux. There is a [container](docs/deploy.md) too.

## How it works

| Part | What it does |
|---|---|
| [`belief.py`](src/aman/belief.py) | Places each map sheet and estimates contamination together: 289 possible displacements a sheet, a Gaussian Markov random field for what the map missed, and a Laplace approximation on sparse matrices |
| [`search.py`](src/aman/search.py) | Values a survey by its chance of a find and by the finds it makes likelier later (efficient nonmyopic search) |
| [`route.py`](src/aman/route.py) | Team orienteering by ruin and recreate; within 0.1% of the proved optimum on average on small cases |
| [`world.py`](src/aman/world.py) | Invents minefields and flawed maps that break some of the model's own assumptions |
| [`campaign.py`](src/aman/campaign.py) | Runs seven ways of deciding through the same weeks |
| [`own.py`](src/aman/own.py), [`serve.py`](src/aman/serve.py) | Your own files, and the planning room |

NumPy and SciPy only. A week is planned in about 1.3 seconds on one core. Read the [method](docs/method.md), the [data](docs/DATA.md), [safety and limits](docs/safety.md) and [deployment](docs/deploy.md).

## Related work

RELand (Dulce Rubio et al., 2023) and Desk-AId (Cirillo et al., 2024) predict hazardous areas from geography and past records, and RestoreAI (2025) predicts the next mine from the pattern of those just found. Aman takes up a different part of the problem: treating the old map's position as unknown, correcting it during the campaign, and turning the result into routes for several teams. We did not find this combination published; if you know of it, please open an issue.

## Credits

Software: Mustafa ElSherif, MIT licence. Elevation: Copernicus DEM GLO-30, © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved. Photograph on the page: National Army Museum, CC0, via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Two_sappers_of_the_Royal_Engineers_using_detectors_to_sweep_for_mines,_Egypt,_1942.jpg). Typefaces: Changa and IBM Plex Sans Arabic, SIL Open Font Licence.
