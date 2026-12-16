"""studio/morph_video.py (fourier.reveal, style `morph`): one set of 60 circles, country into country, an exact loop."""
import re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)


@pytest.fixture(scope="module")
def MV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    return pytest.importorskip("morph_video")


def make(MV, seed=5, **kn):
    MV.K.FORCED.update(kn)
    try: return MV.Video(str(REPO / "studio" / "songs" / "talk"), seed, 23.0, 38.0)
    finally: MV.K.FORCED.clear()


def test_sixty_circles_draw_each_country(MV):
    import numpy as np
    v = make(MV, country='Italy')
    assert len(MV.FREQ) == 60 and v.countries[0] == 'Italy' and len(set(v.countries)) == len(v.countries) >= 2
    for j, name in enumerate(v.countries):                     # in a hold, the pen traces that country's outline closely
        z = MV.prepare(name)
        t0 = j * 4 * v.bar - v.bar + 1                        # frame of the start of country j's hold
        if t0 < 0: t0 += v.n
        pts = np.array([v.pen_at(t0 + v.bar * u) for u in np.linspace(0, 1, 200)])
        d = np.min(np.abs(pts[:, None] - z[None, ::4]), axis=1).mean()
        assert d < 0.02, (name, d)


def test_the_loop_is_exact(MV):
    import numpy as np
    v = make(MV, country='Chile')
    assert abs(v.n - v.count * 4 * v.bar) < 1 and 8 * MV.FPS <= v.n <= 16.5 * MV.FPS
    assert abs(v.pen_at(v.n) - v.pen_at(0)) < 0.01                 # frame n is frame 0
    assert v.frame(0).shape == (MV.H, MV.W, 3)
    assert not BAIT.search((REPO / "campaigns" / "circle_atlas" / "captions" / "morph.txt").read_text().split('#')[0])
