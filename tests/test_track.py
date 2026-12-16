"""studio/track_video.py (earth.data.live, style `track`): one day of the ISS ground track, the numbers on screen true."""
import re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)


@pytest.fixture(scope="module")
def TV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    return pytest.importorskip("track_video")


def test_ground_track_matches_nasa(TV):
    import numpy as np
    lat, lon = TV.ground(np.linspace(0, TV.PERIOD, 2000), 0.0)
    assert abs(lat.max() - 51.6) < 0.05 and abs(lat.min() + 51.6) < 0.05                 # 51.6 N to 51.6 S
    _, lon1 = TV.ground(np.array([TV.PERIOD]), 0.0)
    shift = -((lon1[0] + 180) % 360 - 180)
    assert 22.5 < shift < 23.8                                                             # NASA: ~22.9 at the tutorial's lower orbit; ~23.6 at 92.9 min
    assert 15.4 < TV.LAPS < 15.6


def test_a_day_on_the_beats(TV):
    import numpy as np
    TV.K.FORCED.update(palette='night', ink='rainbow')
    try: v = TV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 23.0, 38.0)
    finally: TV.K.FORCED.clear()
    assert 8 * TV.FPS <= v.n <= 16.5 * TV.FPS and v.t_end < v.n - TV.FADE
    k = v.lap / (v.spb if hasattr(v, 'spb') else 1)
    assert abs(v.minutes(v.t_end) - TV.DAY) < 1e-6
    f0 = v.frame(0); assert f0.shape == (TV.H, TV.W, 3)
    assert np.abs(v.frame(v.n - 1).astype(int) - f0.astype(int)).mean() < 8
    for line in TV.LINES: assert not BAIT.search(line)
    assert not BAIT.search((REPO / "campaigns" / "earth_data" / "captions" / "track.txt").read_text().split('#')[0])
