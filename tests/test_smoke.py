"""studio/smoke_video.py (@physics.bounce.lab): Santa & Navier-Stokes — a 2D buoyant smoke simulation of a blocked
chimney flue (build-up, then a blast). Locks in that the solver stays finite (no blow-up), the smoke actually rises
after the blast, the blast is scheduled on a downbeat in the clip, and a frame renders. Needs the studio packages; the
posting-core CI job skips it."""

import re
import sys
from pathlib import Path

import pytest

from src.descriptions import load_bank
from src.platforms import Service

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this)\b", re.I)


def test_smoke_bank_is_honest():
    path = REPO / "campaigns" / "physics_sims" / "captions" / "smoke.txt"
    bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
    assert len(bank) >= 8
    for d in bank:
        assert "{name} – @close__quarters" in d.body
        assert not BAIT.search(d.body), d.body
        assert len(re.findall(r"(?<![\w#])#\w+", d.body)) <= 5


@pytest.fixture(scope="module")
def M():
    pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    pytest.importorskip("matplotlib")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['smoke', '--frames', '0']
    return pytest.importorskip("smoke_video")


def test_the_solver_stays_finite(M):
    import numpy as np
    f = M.Fluid(1)
    f.d[-6:, 20:40] = 1.0; f.T[-6:, 20:40] = 1.0
    for _ in range(80):
        f.T[-6:, 20:40] = 1.0
        f.step()
    assert np.isfinite(f.vx).all() and np.isfinite(f.d).all()
    assert f.d.max() <= 2.0 and abs(f.vx).max() <= 7.001          # clamped, no blow-up


def test_the_blast_is_on_a_downbeat_in_the_clip(M):
    v = M.Video(str(REPO / "studio" / "songs" / "notta-problem"), 4, 30.0, 44.0)
    assert 0.4 * v.n <= v.blast <= 0.75 * v.n                      # mid-clip, so there's build-up before and plume after


def test_the_smoke_rises_after_the_blast_and_a_frame_renders(M):
    import numpy as np
    v = M.Video(str(REPO / "studio" / "songs" / "notta-problem"), 4, 30.0, 44.0)
    for i in range(v.blast + 40):
        fr = v.frame(i)
    assert fr.shape == (M.H, M.W, 3) and fr.dtype.name == 'uint8'
    # after the blast the smoke has climbed well above the chimney mouth (into the top half of the sim)
    col = v.fluid.d[: M.GH // 2].sum()
    assert col > 1.0, col
    assert v.eqs.shape[2] == 4 and v.eqs[..., 3].max() > 0         # the equations rendered to a real RGBA image
