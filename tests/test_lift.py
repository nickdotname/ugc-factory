"""studio/lift_video.py (@rotation.illusions, style `lift`): one ball, one path, two shadows. Checked the way the reel was
measured: the ball's pixels do not depend on the reading, the shadow does, and the two shadows agree where they swap."""
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this)\b", re.I)


@pytest.fixture(scope="module")
def LV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['lift']
    return pytest.importorskip("lift_video")


@pytest.fixture(scope="module")
def vid(LV):
    return LV.Video(str(REPO / "studio" / "songs" / "talk"), 4, 52.0, 66.0)


def test_the_ball_is_the_same_in_both_readings(LV, vid):
    import numpy as np
    P = vid.period; i = int(round(vid.first + P * 1.5)); j = int(round(i + P))            # the top of the path, one pass apart
    assert {vid.mode(i), vid.mode(j)} == {'roll', 'float'}
    (x1, y1), (x2, y2) = vid.ball_at(i), vid.ball_at(j)
    assert abs(x1 - x2) < 1.0 and abs(y1 - y2) < 1.0                                       # the same place on the screen
    a, b = vid.panel(i), vid.panel(j); n = vid.ball.shape[0]; x0, y0 = int(round(x1)) - n // 2, int(round(y1)) - n // 2
    solid = vid.alpha > 0.999
    assert solid.sum() > 0.9 * 3.14159 * LV.R ** 2 * 0.95                                  # one size of ball, its whole disc
    assert (a[y0:y0 + n, x0:x0 + n][solid] == b[y0:y0 + n, x0:x0 + n][solid]).all()        # and the same pixels
    assert (a != b).any()                                                                  # yet the pictures differ: the shadow
    sa, sb = vid.shadow_at(i), vid.shadow_at(j); roll, flt = (sa, sb) if vid.mode(i) == 'roll' else (sb, sa)
    assert abs(roll[1] - (y1 + LV.SH[2])) < 1 and abs(flt[1] - (vid.a[1] + LV.SH[2])) < 1 and flt[1] - roll[1] > 300


def test_the_two_shadows_meet_where_they_swap(LV, vid):
    P = vid.period
    for k in (1, 2, 3):
        f = vid.first + P * k; before, after = vid.shadow_at(int(f) - 1), vid.shadow_at(int(f) + 1)
        assert abs(before[0] - after[0]) < 6 and abs(before[1] - after[1]) < 6            # no jump when the reading changes
    xs = [vid.ball_at(i) for i in range(vid.n)]
    (ax, ay), (bx, by) = vid.a, vid.b                                                      # every position lies on the one straight line
    assert max(abs((x - ax) * (by - ay) - (y - ay) * (bx - ax)) for x, y in xs) < 1e-3 * abs(bx - ax) * abs(by - ay)
    assert 56 <= P < 112 and 0 < vid.f_path < vid.f_end < vid.n - 2 * LV.FPS + 1


def test_the_floor_and_the_words(LV, vid):
    import numpy as np
    assert (vid.base[LV.Y0:LV.HORIZON].std(axis=1) < 1).all()                              # a plain sky: nothing above the horizon gives depth away
    near = vid.base[LV.Y1 - 60:LV.Y1].astype(int).sum(2); far = vid.base[LV.HORIZON + 4:LV.HORIZON + 30].astype(int).sum(2)
    assert near.std() > 4 * far.std()                                                      # squares near, haze far
    for line in LV.ASK: assert not BAIT.search(line) and len(line) <= 36
    for pal in LV.PALETTES.values(): assert len(pal) == 5
    for kn in ({'floor': 'grid', 'way': 'left', 'palette': 'night'},):
        LV.K.FORCED.update(kn); v = LV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 52.0, 66.0); LV.K.FORCED.clear()
        assert v.a[0] > v.b[0] and v.panel(40).shape == (LV.H, LV.W, 3)
