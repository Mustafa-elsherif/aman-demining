import json

import numpy as np
import pytest

from aman import campaign, own, terrain
from aman.route import Week
from aman.terrain import CELL_KM

T = terrain.load()


def write(folder, geometry, name="map.geojson"):
    path = folder / name
    feature = {"type": "Feature", "properties": {}, "geometry": geometry}
    path.write_text(json.dumps({"type": "FeatureCollection", "features": [feature]}))
    return path


def test_degrees_and_kilometres_go_both_ways():
    xy = T.xy()[::1000]
    assert np.allclose(T.from_lonlat(T.lonlat(xy)), xy)
    assert np.allclose(T.lonlat(np.zeros((1, 2))), [[T.bounds[0], T.bounds[3]]])


def test_an_invented_world_reads_back_exactly_as_it_was_written(tmp_path):
    c = campaign.Campaign(T, 31)
    did = c.step(5)
    cells = np.concatenate([r for r in did["routes"] if r]).astype(int)
    alarm = np.isin(cells, did["alarms"])
    old, done = own.example(T, c.world, cells, alarm, tmp_path)
    assert (own.old_map(old, T) == c.world.sketch).all()
    at, found, outside = own.results(done, T)
    assert (at == cells).all() and (found == alarm).all() and outside == 0


def test_an_area_keeps_its_hole_and_a_line_keeps_its_cells(tmp_path):
    def ring(x0, y0, x1, y1):
        return T.lonlat(np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]])).tolist()

    area = {"type": "Polygon", "coordinates": [ring(2, 2, 8, 8), ring(4, 4, 6, 6)]}
    marked = own.old_map(write(tmp_path, area), T)

    def at(x, y):
        return marked[int(y / CELL_KM), int(x / CELL_KM)]

    assert at(3, 3) and at(7, 7) and not at(5, 5) and not at(1, 1)
    line = {
        "type": "LineString",
        "coordinates": T.lonlat(np.array([[1.1, 1.1], [1.1, 8.9]])).tolist(),
    }
    marked = own.old_map(write(tmp_path, line), T)
    assert marked[4:36, 4].all() and marked.sum() <= 34


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        "[]",
        '{"type": "FeatureCollection"}',
        '{"type": "Point", "coordinates": []}',
        '{"type": "Circle", "coordinates": [0, 0]}',
        '{"type": "Point", "coordinates": [28.8, NaN]}',
        '{"type": "Point", "coordinates": [0, 0]}',
        '{"type": "Point", "coordinates": "ab"}',
    ],
)
def test_a_map_that_cannot_be_right_is_refused(tmp_path, text):
    path = tmp_path / "map.geojson"
    path.write_text(text)
    with pytest.raises(ValueError, match=r"."):
        own.old_map(path, T)


def test_results_say_which_line_is_wrong_and_count_what_is_outside(tmp_path):
    path = tmp_path / "r.csv"
    path.write_text("Lat, Lon ,found\n30.7,28.8,1\n30.7,28.8,maybe\n")
    with pytest.raises(ValueError, match="line 3"):
        own.results(path, T)
    path.write_text("lat,lon,found\n30.7,28.8,1\n10,10,0\nnan,28.8,0\n")
    cells, found, outside = own.results(path, T)
    assert len(cells) == 1 and found.all() and outside == 2
    path.write_text("a,b\n1,2\n")
    with pytest.raises(ValueError, match="needs the columns"):
        own.results(path, T)


def test_ground_needed_first_is_visited_first():
    c = campaign.Campaign(T, 32)
    none = (np.array([], int), np.array([], bool))
    first = (28.70, 30.60, 28.80, 30.70)  # the south-west

    def inside(plan):
        at = T.lonlat(T.xy()[plan.belief.cells][np.concatenate(plan.routes).astype(int)])
        return ((at[:, 0] <= 28.80) & (at[:, 1] <= 30.70)).mean()

    free = own.next_week(T, c.world.sketch, *none, Week(), 10)
    asked = own.next_week(T, c.world.sketch, *none, Week(), 10, first=first)
    assert inside(asked) > inside(free) + 0.3
    shown = own.geojson(T, asked)
    routes = [f for f in shown["features"] if f["properties"]["kind"] == "route"]
    assert all(f["geometry"]["coordinates"][0] == f["geometry"]["coordinates"][-1] for f in routes)
    assert "never declares ground safe" in shown["note"]
    assert len(own.risk_table(T, asked)) == T.land.sum()
