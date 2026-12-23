# Data

## Ground: real

| | |
|---|---|
| Source | Copernicus DEM GLO-30, tile N30 E028, from the Copernicus open data on AWS |
| File | `Copernicus_DSM_COG_10_N30_00_E028_00_DEM.tif`, 44 MB |
| SHA-256 | `6e33a3c03f86c0ef2263e8dd4e50e3c4b86451d35b51f9a17be5722ae6759619` |
| Window | 28.70–28.95° E, 30.60–30.85° N: 24 by 28 km west of El Alamein |
| Grid | 110 by 95 cells of 250 m; mean height and mean slope in each |

`terrain.fetch` downloads the tile over HTTPS and refuses it unless the hash matches. The gridded window (`src/aman/alamein.npz`) ships with the package, so nothing is downloaded in normal use. Two cells in the north-east corner are water and are left out. Slope lowers the detector's chance of a find.

The surface model records the ground as the TanDEM-X satellites saw it between 2010 and 2015, not in 1942.

## Mines and maps: invented

**No official, georeferenced record of the remaining minefields is public, and publishing one could hurt people.** What is known comes from general reports:

- Contamination lies mostly around the battle sites between the Qattara Depression and El Alamein, with more near Marsa Matruh and Sallum.
- An Egyptian military engineering official has described the surviving British maps as sketch maps, with mines found in areas the maps do not mark.
- Published totals of mines and cleared land disagree with one another, and Mine Action Review calls past estimates unreliable.

Source: [Mine Action Review, *Clearing the Mines 2025: Egypt*](https://www.mineactionreview.org/assets/downloads/Egypt_Clearing_the_Mines_2025.pdf). No figure from these reports is used in the software.

`world.make(seed)` builds a world with only that general shape:

| | Default |
|---|---|
| Belts running roughly north to south, bending, 200 to 700 m wide | 7 |
| Displacement of each of four map sheets | about 1 km, up to 2 km each way |
| Rotation of each sheet | about 2.5° |
| Belt sections missing from the map | 20% |
| Belts on the map that were never laid | 2 |
| Patches on no map | 10 |
| Contaminated cells | about 11% |

The belts' number, places and directions are drawn at random. They are not taken from any map, and any resemblance to a real field is chance.

## Planning assumptions

Eight teams, 40 hours a week, 6 hours a cell, 12 km/h on desert tracks with straight distances stretched by 1.3, and a detector that finds contamination in 90% of contaminated cells on flat ground with 3% false alarms. These are round numbers for comparing ways of deciding. **They are not figures from the Egyptian Armed Forces or any demining organisation.**

## Your own files

- **Old map**: GeoJSON in WGS 84 (longitude, latitude). Points, lines and areas, with holes; up to 20 MB and 300,000 points. A line marks every cell it crosses.
- **Results**: CSV with the columns `lat`, `lon`, `found` (1 or 0), one row for each pass over a cell. Rows outside the window are counted and reported, never guessed at.
- **Other ground**: `--tile` with a Copernicus GLO-30 file and `--bounds W S E N` (needs `pip install aman-demining[terrain]`).

Files are read on your machine and nothing is sent anywhere.
