"""Draw the page's map sheet from the real 30 m elevations: relief shading and contours.

Usage: python scripts/relief.py   (needs the tile in data/, see aman.terrain.fetch)
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import rasterio  # noqa: E402
from PIL import Image  # noqa: E402
from rasterio.windows import from_bounds  # noqa: E402
from scipy import ndimage  # noqa: E402

from aman import terrain  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
WIDTH, HEIGHT = 1520, 1760  # the planning grid is 95 x 110 cells
PAPER, SEA = np.array([243, 234, 212.0]), np.array([190, 214, 219.0])


def main() -> None:
    west, south, east, north = terrain.BOUNDS
    with rasterio.open(terrain.fetch(ROOT / "data")) as src:
        z = src.read(1, window=from_bounds(west, south, east, north, src.transform)).astype(float)
    z = ndimage.zoom(
        ndimage.gaussian_filter(z, 1.2), (HEIGHT / z.shape[0], WIDTH / z.shape[1]), order=3
    )
    metres = 1000 * (north - south) * 110.86 / HEIGHT
    gy, gx = np.gradient(z * 9, metres)  # heights stretched nine times: this is flat country
    light = (1 + 0.6 * gx + 0.6 * gy) / np.sqrt(1 + gx**2 + gy**2)
    shade = np.clip(0.97 + 0.24 * (light - 1) / 0.35, 0.68, 1.04)
    tint = np.clip((z - z.min()) / np.ptp(z), 0, 1)[..., None]
    rgb = PAPER * (1 - tint * [0.02, 0.07, 0.16]) * shade[..., None]
    low, _ = ndimage.label(z <= 0.5)
    sea = np.isin(low, np.unique(low[0][low[0] > 0]))
    rgb[sea] = SEA
    fig = plt.figure(figsize=(WIDTH / 100, HEIGHT / 100), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.imshow(np.clip(rgb, 0, 255).astype(np.uint8), aspect="auto")
    smooth = ndimage.gaussian_filter(z, 7)
    ax.contour(smooth, levels=np.arange(5, 130, 5), colors="#a9743d", linewidths=0.55, alpha=0.65)
    index = ax.contour(
        smooth, levels=np.arange(20, 130, 20), colors="#8f5a28", linewidths=1.3, alpha=0.8
    )
    ax.clabel(index, fmt="%d", fontsize=9, inline_spacing=3)
    ax.axis("off")
    fig.canvas.draw()
    image = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3])
    image.save(ROOT / "docs" / "relief.webp", quality=78, method=6)


if __name__ == "__main__":
    main()
