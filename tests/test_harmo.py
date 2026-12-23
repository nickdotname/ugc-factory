"""studio/harmo_video.py (psychedelic.station, style `harmo`): a damped harmonograph tied to the beat, coming to rest."""
import re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)


@pytest.fixture(scope="module")
def HV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    return pytest.importorskip("harmo_video")


def make(HV, seed=5, **kn):
    HV.K.FORCED.update(kn)
    try: return HV.Video(str(REPO / "studio" / "songs" / "talk"), seed, 23.0, 38.0)
    finally: HV.K.FORCED.clear()


def test_pendulums_swing_on_the_beat_and_run_down(HV):
    import numpy as np, math
    for ratio in HV.RATIOS:
        v = make(HV, ratio=ratio)
        assert abs(v.f[0] - 2 * math.pi * HV.SWINGS / v.spb) < 1e-9                       # the main swing is tied to the beat
        assert abs(v.f[3] / v.f[0] - HV.RATIOS[ratio]) < 0.06 * HV.RATIOS[ratio]           # the ratio on screen, detuned a little so it turns
        x0, y0 = v.pen(np.linspace(0, v.spb * 2, 200)); x1, y1 = v.pen(np.linspace(v.t_end + v.lead - v.spb * 2, v.t_end + v.lead, 200))
        r0 = np.hypot(x0 - HV.CX, y0 - HV.CY).max(); r1 = np.hypot(x1 - HV.CX, y1 - HV.CY).max()
        assert r1 < 0.2 * r0                                                                 # it comes to rest near the middle
        assert np.abs(x0 - HV.CX).max() <= HV.R * 1.01 and np.abs(y0 - HV.CY).max() <= HV.RY * 1.01            # an oval since 2026-12-21, taller than wide
        assert y0.min() >= 250 and y0.max() <= 1500                                           # and inside Instagram's safe area


def test_frames_and_loop(HV):
    import numpy as np
    v = make(HV, ratio='1:2', palette='acid')
    assert 8 * HV.FPS <= v.n <= 16.5 * HV.FPS
    f0 = v.frame(0); assert f0.shape == (HV.H, HV.W, 3) and f0[700:1200].max() > 100       # the first stroke is on frame 0
    assert np.abs(v.frame(v.n - 1).astype(int) - f0.astype(int)).mean() < 6
    for line in HV.LINES: assert not BAIT.search(line)
    bank = (REPO / "campaigns" / "psy_station" / "captions" / "harmo.txt").read_text()
    assert not BAIT.search(bank.split('#')[0])
