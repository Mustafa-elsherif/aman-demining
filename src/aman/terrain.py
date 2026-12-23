"""Real ground around El Alamein: the Copernicus 30 m elevation model on a 250 m grid.

The elevation is real. No mine position in this project is: see world.py.
"""

from __future__ import annotations

import hashlib
import urllib.request
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import ndimage

NAME = "Copernicus_DSM_COG_10_N30_00_E028_00_DEM"
SOURCE = f"https://copernicus-dem-30m.s3.amazonaws.com/{NAME}/{NAME}.tif"
SHA256 = "6e33a3c03f86c0ef2263e8dd4e50e3c4b86451d35b51f9a17be5722ae6759619"
LIMIT = 60_000_000
BOUNDS = (28.70, 30.60, 28.95, 30.85)  # west, south, east, north of the shipped ground
CELL_KM = 0.25
MOST_CELLS = 40_000


@dataclass
class Terrain:
    height: np.ndarray  # metres, row 0 in the north
    slope: np.ndarray  # degrees, mean over the cell
    land: np.ndarray  # False for sea and coastal lagoons
    bounds: tuple[float, float, float, float] = BOUNDS

    @property
    def shape(self) -> tuple[int, int]:
        return self.land.shape

    def xy(self) -> np.ndarray:
        """Cell centres in km east and south of the north-west corner."""
        r, c = np.indices(self.shape)
        return np.column_stack([c.ravel() + 0.5, r.ravel() + 0.5]) * CELL_KM

    def lonlat(self, xy: np.ndarray) -> np.ndarray:
        west, south, east, north = self.bounds
        size = np.array([self.shape[1], self.shape[0]]) * CELL_KM
        return np.array([west, north]) + np.asarray(xy) / size * [east - west, south - north]

    def from_lonlat(self, lonlat: np.ndarray) -> np.ndarray:
        west, south, east, north = self.bounds
        size = np.array([self.shape[1], self.shape[0]]) * CELL_KM
        return (np.asarray(lonlat) - [west, north]) / [east - west, south - north] * size


def fetch(folder: Path) -> Path:
    path = Path(folder) / f"{NAME}.tif"
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == SHA256:
        return path
    with urllib.request.urlopen(SOURCE, timeout=300) as reply:  # noqa: S310 - fixed https URL
        raw = reply.read(LIMIT + 1)
    if len(raw) > LIMIT or hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("the elevation tile is not the expected one; refusing to use it")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def grid(tile: Path, bounds: tuple[float, float, float, float] = BOUNDS) -> Terrain:
    """Average a window of an elevation tile onto the planning grid."""
    import rasterio
    from rasterio.windows import from_bounds

    west, south, east, north = bounds
    km_x = (east - west) * 111.32 * np.cos(np.radians((north + south) / 2))
    km_y = (north - south) * 110.86
    rows, cols = int(km_y / CELL_KM), int(km_x / CELL_KM)
    if min(rows, cols) < 8 or rows * cols > MOST_CELLS:
        raise ValueError(
            f"the window makes {rows} x {cols} cells; use 8 to a side or more, "
            f"and {MOST_CELLS:,} at most"
        )
    with rasterio.open(tile) as src:
        b = src.bounds
        if not (b.left <= west < east <= b.right and b.bottom <= south < north <= b.top):
            raise ValueError("the window is not inside this elevation tile")
        z = src.read(1, window=from_bounds(west, south, east, north, src.transform)).astype(float)
    gy, gx = np.gradient(z, 1000 * km_y / z.shape[0], 1000 * km_x / z.shape[1])
    steep = np.degrees(np.arctan(np.hypot(gx, gy)))
    # Water is flat and at or below zero, and touches the northern edge of the window.
    low, _ = ndimage.label(z <= 0.5)
    coastal = np.unique(low[0][low[0] > 0])
    sea = np.isin(low, coastal)
    ri = (np.arange(z.shape[0]) * rows // z.shape[0])[:, None] * cols
    index = ri + np.arange(z.shape[1]) * cols // z.shape[1]
    n = np.bincount(index.ravel())

    def mean(a):
        return (np.bincount(index.ravel(), a.ravel().astype(float)) / n).reshape(rows, cols)

    return Terrain(mean(z), mean(steep), mean(sea) < 0.5, tuple(bounds))


def save(t: Terrain, path: Path) -> None:
    np.savez_compressed(path, height=t.height.astype("f4"), slope=t.slope.astype("f4"), land=t.land)


def load(path: Path | None = None) -> Terrain:
    """The gridded ground, shipped with the package so nothing else is needed to run."""
    path = path or Path(__file__).with_name("alamein.npz")
    with np.load(path) as f:
        return Terrain(f["height"].astype(float), f["slope"].astype(float), f["land"])
