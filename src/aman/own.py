"""Plan a week from your own old map and your own survey results. Nothing leaves the machine.

The old map is a GeoJSON file of lines or areas in WGS 84 degrees. The results are a CSV of
lat, lon, found: one row for each pass over a cell, found being 1 or 0. The answer is the
routes for the coming week and the estimated risk of every cell, in files any GIS opens.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .belief import Belief
from .campaign import FALSE_ALARM, choose, told
from .route import Week
from .terrain import CELL_KM, Terrain
from .world import World, sheets

BIGGEST = 20_000_000  # bytes
MOST_POINTS = 300_000
NOTE = "Ranks where to survey next. It never declares ground safe; only accredited clearance can."


def _read(path: Path) -> str:
    if path.stat().st_size > BIGGEST:
        raise ValueError(f"{path.name} is larger than {BIGGEST // 1_000_000} MB")
    return path.read_text(encoding="utf-8-sig")


def _parts(geometry: dict):
    """(points, is_area) for every line or ring in a geometry."""
    kind, at = geometry.get("type"), geometry.get("coordinates")
    if kind == "GeometryCollection":
        for g in geometry.get("geometries", []):
            yield from _parts(g)
    elif kind == "Point":
        yield [at], None
    elif kind in ("MultiPoint", "LineString"):
        yield at, None
    elif kind == "MultiLineString":
        yield from ((line, None) for line in at)
    elif kind == "Polygon":
        yield at, True
    elif kind == "MultiPolygon":
        yield from ((rings, True) for rings in at)
    else:
        raise ValueError(f"the old map holds a geometry this cannot read: {kind!r}")


def _numbers(points, t: Terrain) -> np.ndarray:
    a = np.array([[float(p[0]), float(p[1])] for p in points]).reshape(-1, 2)
    if not np.isfinite(a).all() or (np.abs(a) > [180, 90]).any():
        raise ValueError("the old map has coordinates that are not longitude and latitude")
    return t.from_lonlat(a)


def _along(xy: np.ndarray) -> np.ndarray:
    """Points every 50 m along a line."""
    if len(xy) == 1:
        return xy
    out = []
    for a, b in zip(xy, xy[1:], strict=False):
        n = min(int(np.hypot(*(b - a)) / 0.05) + 1, 100_000)
        out.append(a + (b - a) * np.linspace(0, 1, n + 1)[:, None])
    return np.vstack(out)


def _inside(xy: np.ndarray, rings: list[np.ndarray]) -> np.ndarray:
    """Even-odd rule, so holes are left out."""
    odd = np.zeros(len(xy), bool)
    x, y = xy.T
    for ring in rings:
        for (x0, y0), (x1, y1) in zip(ring, np.roll(ring, -1, axis=0), strict=True):
            if y0 != y1:
                cross = (y0 > y) != (y1 > y)
                odd ^= cross & (x < x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    return odd


def old_map(path: Path, t: Terrain) -> np.ndarray:
    """The cells a GeoJSON map marks, on the planning grid."""
    try:
        doc = json.loads(_read(path))
        if doc["type"] == "FeatureCollection":
            shapes = [f["geometry"] for f in doc["features"] if f["geometry"]]
        else:
            shapes = [doc["geometry"] if doc["type"] == "Feature" else doc]
        parts = [p for g in shapes for p in _parts(g)]
        used, marked, centres = 0, np.zeros(t.shape, bool), t.xy()
        for points, area in parts:
            rings = [_numbers(r, t) for r in points] if area else [_numbers(points, t)]
            used += sum(len(r) for r in rings)
            if used > MOST_POINTS:
                raise ValueError(f"the old map has more than {MOST_POINTS:,} points")
            if area:
                marked |= _inside(centres, rings).reshape(t.shape)
            for ring in rings:  # and what its lines pass through, so thin belts are kept
                col, row = np.floor(_along(ring) / CELL_KM).astype(int).T
                ok = (row >= 0) & (col >= 0) & (row < t.shape[0]) & (col < t.shape[1])
                marked[row[ok], col[ok]] = True
    except (KeyError, TypeError, IndexError, AttributeError) as error:
        raise ValueError(f"{path.name} is not a GeoJSON map: {error!r}") from error
    if not (marked & t.land).any():
        raise ValueError("nothing on the old map falls on land inside the planning window")
    return marked & t.land


def results(path: Path, t: Terrain) -> tuple[np.ndarray, np.ndarray, int]:
    """Cells surveyed, whether each pass found anything, and how many rows fell outside."""
    rows = csv.DictReader(_read(path).splitlines())
    if not {"lat", "lon", "found"} <= {(n or "").strip().lower() for n in rows.fieldnames or []}:
        raise ValueError(f"{path.name} needs the columns lat, lon and found")
    rows.fieldnames = [n.strip().lower() for n in rows.fieldnames]
    at, found = [], []
    for line, row in enumerate(rows, 2):
        try:
            at.append((float(row["lon"]), float(row["lat"])))
            found.append({"0": False, "1": True}[row["found"].strip()])
        except (ValueError, KeyError, AttributeError, TypeError) as error:
            raise ValueError(f"{path.name}, line {line}: cannot read {row!r}") from error
    if not at:
        return np.array([], int), np.array([], bool), 0
    xy = t.from_lonlat(np.array(at))
    col, row = np.floor(np.nan_to_num(xy, nan=-1, posinf=-1, neginf=-1) / CELL_KM).astype(int).T
    ok = (row >= 0) & (col >= 0) & (row < t.shape[0]) & (col < t.shape[1])
    ok[ok] = t.land[row[ok], col[ok]]
    return (row * t.shape[1] + col)[ok], np.array(found)[ok], int((~ok).sum())


@dataclass
class Plan:
    belief: Belief
    routes: list[np.ndarray]  # positions in belief.cells
    camp: np.ndarray
    used: int  # results taken in
    outside: int


def next_week(
    t: Terrain,
    sketch,
    done,
    found,
    week: Week,
    weeks_left: int,
    camp=None,
    layout=(1, 1),
    first=None,
    outside: int = 0,
) -> Plan:
    b = Belief(sketch, sheets(t.shape, layout), t.land, told(t), FALSE_ALARM)
    if len(done):
        b.record(done, found)
    xy = t.xy()[b.cells]
    camp = np.array([t.shape[1], t.shape[0]]) * CELL_KM / 2 if camp is None else camp
    weight = None
    if first is not None:  # west, south, east, north of the ground needed first
        lon, lat = t.lonlat(xy).T
        inside = (lon >= first[0]) & (lat >= first[1]) & (lon <= first[2]) & (lat <= first[3])
        weight = np.where(inside, 3.0, 1.0)
    return Plan(b, choose(b, camp, xy, week, weeks_left, weight=weight), camp, len(done), outside)


def geojson(t: Terrain, plan: Plan) -> dict:
    """Each team's route, and each stop with its order and estimated risk."""
    b, out = plan.belief, []
    xy = t.xy()[b.cells]

    def at(p):
        return np.round(t.lonlat(p), 6).tolist()

    for team, route in enumerate(plan.routes, 1):
        if not len(route):
            continue
        line = [at(plan.camp), *(at(xy[i]) for i in route), at(plan.camp)]
        out.append(
            {
                "type": "Feature",
                "properties": {"team": team, "kind": "route"},
                "geometry": {"type": "LineString", "coordinates": line},
            }
        )
        for stop, i in enumerate(route, 1):
            facts = {"team": team, "kind": "stop", "stop": stop, "risk": round(float(b.risk[i]), 4)}
            out.append(
                {
                    "type": "Feature",
                    "properties": facts,
                    "geometry": {"type": "Point", "coordinates": at(xy[i])},
                }
            )
    return {"type": "FeatureCollection", "note": NOTE, "features": out}


def risk_table(t: Terrain, plan: Plan) -> list[tuple]:
    b = plan.belief
    lon, lat = t.lonlat(t.xy()[b.cells]).T
    return list(
        zip(
            np.round(lat, 6).tolist(),
            np.round(lon, 6).tolist(),
            np.round(b.risk, 5).tolist(),
            b.passes.tolist(),
            strict=True,
        )
    )


def example(t: Terrain, w: World, cells, alarms, folder: Path) -> tuple[Path, Path]:
    """Write an invented world's old map and first results in the formats read above."""
    folder.mkdir(parents=True, exist_ok=True)
    shapes, edge = [], 0.1  # drawn a little inside its cells, so it reads back the same
    for c in range(t.shape[1]):
        column = np.flatnonzero(np.diff(np.r_[False, w.sketch[:, c], False].astype(int)))
        for top, bottom in column.reshape(-1, 2):
            box = (
                np.array(
                    [
                        [c + edge, top + edge],
                        [c + 1 - edge, top + edge],
                        [c + 1 - edge, bottom - edge],
                        [c + edge, bottom - edge],
                    ]
                )
                * CELL_KM
            )
            ring = np.round(t.lonlat(np.vstack([box, box[:1]])), 6).tolist()
            shapes.append(
                {
                    "type": "Feature",
                    "properties": {"invented": True},
                    "geometry": {"type": "Polygon", "coordinates": [ring]},
                }
            )
    old, done = folder / "old_map.geojson", folder / "results.csv"
    note = "INVENTED for trying the software. No real minefield is shown."
    text = json.dumps({"type": "FeatureCollection", "note": note, "features": shapes})
    old.write_text(text + "\n", encoding="utf-8")
    where = np.round(t.lonlat(t.xy()[cells]), 6)
    rows = [f"{lat},{lon},{int(a)}" for (lon, lat), a in zip(where, alarms, strict=True)]
    done.write_text("\n".join(["lat,lon,found", *rows]) + "\n", encoding="utf-8")
    return old, done
