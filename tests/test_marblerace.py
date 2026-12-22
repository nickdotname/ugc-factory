"""studio/marblerace_video.py (physics.bounce.lab, style `marblerace`): the race is simulated, the result is the simulation's."""
import re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)


@pytest.fixture(scope="module")
def race():
    for m in ("numpy", "cv2", "librosa", "numba"): pytest.importorskip(m)
    for p in ("studio", "studio/mathviz"): sys.path.insert(0, str(REPO / p))
    M = pytest.importorskip("marblerace_video")
    return M, M.Race(str(REPO / "studio" / "songs" / "talk"), 5, 23.0)


def test_the_first_over_the_line_wins_on_the_bar(race):
    import numpy as np
    M, r = race; y = r.path[:, :, 1]
    assert y[r.land].argmax() == r.win and y[:r.land].max() < r.line <= y[r.land].max() + 1e-6     # nobody was there before
    assert abs(r.beat[r.land] - round(r.beat[r.land])) < 0.05                                       # on a beat (a bar line)
    assert (y[:r.start] < 700).all()                                                               # nobody jumps the gate
    x = r.path[:, :, 0]; assert x.min() >= M.X0 and x.max() <= M.X1 and np.isfinite(r.path).all()
    f = r.frame(r.land); assert f.shape == (M.H, M.W, 3)


def test_caption_bank():
    t = (REPO / "campaigns" / "physics_sims" / "captions" / "marblerace.txt").read_text(encoding="utf-8")
    assert t.count("---") >= 3 and not BAIT.search(t)
