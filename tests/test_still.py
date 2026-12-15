"""studio/still_video.py (@rotation.illusions, style `still`): animals that seem to run while nothing moves. Checked the way
the reel was measured: the outlines are the same pixels in every frame, and the light of the back rim, the body and the
front rim is one wave arriving a quarter of a period later at each."""
import math
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this)\b", re.I)


@pytest.fixture(scope="module")
def SV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['still']
    return pytest.importorskip("still_video")


@pytest.fixture(scope="module")
def vid(SV):
    return SV.Video(str(REPO / "studio" / "songs" / "talk"), 4, 52.0, 66.0)


def test_nothing_moves(SV, vid):
    import numpy as np
    assert len(vid.shapes) == 4 and {s['way'] for s in vid.shapes} == {1, -1}
    for s in vid.shapes:
        back, body, front = s['bands']
        assert not (back & body).any() and not (body & front).any() and not (back & front).any()
        assert body.sum() > 3 * (back.sum() + front.sum()) > 0                    # thin rims on a body
        x0, x1, y0, y1 = s['box']; assert SV.Y0 < y0 and y1 < SV.Y1 and 0 < x0 and x1 < SV.W     # inside the grey panel
    # every pixel that ever differs from the grey panel belongs to a shape or a tile, in every frame
    static = vid.drawn()
    assert vid.poles.any() and len(vid.canopy) == 9 and not (vid.poles & vid.shapes[0]['bands'][1]).any()
    for i in (0, 3, 7, 11, 40, 95):
        p = vid.panel(i)[SV.Y0:SV.Y1]; changed = (p != SV.GREY).any(-1)
        assert not (changed & ~static[SV.Y0:SV.Y1]).any()


def test_the_light_is_a_wave_towards_the_front(SV, vid):
    import numpy as np
    back, body, front = (np.array(v) for v in zip(*[SV.wave(2 * math.pi * k / 48) for k in range(48)]))
    lag = lambda a, b: max(range(-24, 24), key=lambda k: float(np.sum(a * np.roll(b, -k))))      # how many steps b is behind a
    assert lag(back, body) == 12 and lag(body, front) == 12                        # a quarter of the period each, as measured in the reel (2-3 of 12 frames)
    # on the frames themselves: the body of the first animal is lightest a quarter-period after its back rim
    s = vid.shapes[0]; n = int(round(vid.period * 4)); lum = lambda band: np.array([vid.panel(i)[band].mean() for i in range(n)])
    b, m, f = lum(s['bands'][0]), lum(s['bands'][1]), lum(s['bands'][2])
    peak = lambda v: float(np.angle(np.sum((v - v.mean()) * np.exp(-2j * np.pi * np.arange(n) / vid.period))))
    d1 = (peak(b) - peak(m)) % (2 * np.pi); d2 = (peak(m) - peak(f)) % (2 * np.pi)
    assert abs(d1 - np.pi / 2) < 0.35 and abs(d2 - np.pi / 2) < 0.35
    a, c = lum(vid.shapes[0]['bands'][1]), lum(vid.shapes[1]['bands'][1])
    assert abs(((peak(a) - peak(c)) % (2 * np.pi)) - np.pi) < 0.35                 # neighbours half a cycle apart: one light while the other is dark
    assert 9 <= vid.period <= 16.5                                                 # near the reel's 12 frames, and a whole fraction of the beat


def test_the_proof_and_the_words(SV, vid):
    import numpy as np
    assert 0 < vid.f_proof < vid.f_end < vid.n
    a, b = vid.frame(vid.f_proof - 2), vid.frame(vid.f_proof + 20)
    s = vid.shapes[0]; x0, x1, y0, y1 = s['box']
    assert (b[y0:y1, x0 - 2:x0] == 255).all() and not (a[y0:y1, x0 - 2:x0] == 255).all()     # a line at the tail, which the shape never crosses
    assert not (s['bands'][0] | s['bands'][1] | s['bands'][2])[:, :x0].any()
    for line in SV.ASK: assert not BAIT.search(line) and '?' not in line and len(line) <= 34
    for cast in SV.CASTS.values(): assert len(cast) == 4
