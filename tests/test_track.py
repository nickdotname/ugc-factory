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


def test_every_subject_is_real_and_sourced(TV):
    import numpy as np
    lat, lon = TV.under_sun(2026, np.arange(365))                                          # the sun: tropic to tropic, a figure 8
    assert abs(lat.max() - 23.43) < 0.05 and abs(lat.min() + 23.43) < 0.05 and 3 < np.abs(lon).max() < 4.5
    rows = TV.poles(); assert rows[0][0] == 1590 and len(rows) >= 430 and all(60 < r[1] < 90 for r in rows)
    for k, v in TV.SUBJECTS.items():
        for l in v['lines'] + [v['end']]: assert not BAIT.search(l) and 'right now' not in l, k


def test_sgp4_flies_the_station(TV):
    pytest.importorskip("sgp4"); import datetime as dt
    two = ('1 25544U 98067A   24001.50000000  .00016717  00000-0  30000-3 0  9990', '2 25544  51.6400 100.0000 0003000  50.0000 310.0000 15.50000000    09')
    lat, lon = TV.flown(two, dt.datetime(2024, 1, 1, 12, tzinfo=dt.timezone.utc), range(0, 1440, 1))
    assert 51.2 < lat.max() < 52.0 and -52.0 < lat.min() < -51.2


def test_a_day_on_the_beats(TV):
    import numpy as np
    TV.K.FORCED.update(palette='night', ink='rainbow', subject='iss')
    try: v = TV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 23.0, 38.0)
    finally: TV.K.FORCED.clear()
    assert 8 * TV.FPS <= v.n <= 16.5 * TV.FPS and v.t_end < v.n - TV.FADE
    k = v.lap / (v.spb if hasattr(v, 'spb') else 1)
    assert abs(v.minutes(v.t_end) - TV.DAY) < 1e-6
    f0 = v.frame(0); assert f0.shape == (TV.H, TV.W, 3)
    assert np.abs(v.frame(v.n - 1).astype(int) - f0.astype(int)).mean() < 8
    for line in TV.LINES: assert not BAIT.search(line)
    assert not BAIT.search((REPO / "campaigns" / "earth_data" / "captions" / "track.txt").read_text().split('#')[0])
