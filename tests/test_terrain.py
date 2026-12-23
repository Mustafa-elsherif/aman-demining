import numpy as np
import pytest

from aman import terrain


def test_the_shipped_grid_is_the_ground_near_el_alamein():
    t = terrain.load()
    assert t.shape == (110, 95) and t.land.mean() > 0.99
    assert -5 < t.height.min() < t.height.max() < 120
    assert t.xy().shape == (110 * 95, 2) and np.allclose(t.xy()[0], 0.125)


def test_a_changed_tile_is_refused(tmp_path, monkeypatch):
    class Reply:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self, _):
            return b"not a tile"

    monkeypatch.setattr(terrain.urllib.request, "urlopen", lambda *a, **k: Reply())
    with pytest.raises(ValueError, match="refusing"):
        terrain.fetch(tmp_path)
    assert not list(tmp_path.iterdir())
