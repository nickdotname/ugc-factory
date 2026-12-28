"""The toys (studio/toys): their shapes are one closed line that does not cross itself, and the marble film's own rules hold."""
import shutil, sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "studio" / "toys"))
import band_shapes, marble_run  # noqa: E402


def test_no_band_crosses_itself():
    for name in band_shapes.S:
        p = band_shapes.outline(name, 96); q = np.roll(p, -1, 0); n = len(p)
        side = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        for i in range(n):
            for j in range(i + 2, n):
                if (j + 1) % n == i: continue
                assert not (side(p[i], q[i], p[j]) * side(p[i], q[i], q[j]) < 0 and side(p[j], q[j], p[i]) * side(p[j], q[j], q[i]) < 0), name


@pytest.mark.skipif(not shutil.which("gcc"), reason="needs gcc")
def test_the_tenth_marble_gets_there_and_then_the_floor_opens():
    o, fall, slat, hit, facts = marble_run.film(1, 130)
    assert 12 * 30 < hit < 14 * 30 and facts["slowest"] < 1.2
    assert fall[hit] == 0 and slat[hit] == 0 and fall[-1] == pytest.approx(marble_run.FALL)
    in_bin = o[hit, :facts["bin"], 1]; end = o[-1, :facts["bin"], 1]
    assert (in_bin < marble_run.BIN[3] + .2).all() and (end > marble_run.BIN[3] + .5).mean() > .9
    assert (end < marble_run.PIT[3] + .1).all()
