"""studio/strings_video.py (@physics.bounce.lab): a ball whose weight doubles on the beat tears down through a column
of simulated strings. Locks in: the doublings land on the song's beats and the number really doubles; the physics is
the same sim every time (deterministic); the strings really hold the ball between doublings and really snap after
them; the caption bank is honest. Needs the studio packages; the posting-core CI job skips it."""

import re
import sys
from pathlib import Path

import pytest

from src.descriptions import load_bank
from src.platforms import Service

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|wait for it)\b", re.I)


def test_strings_bank_is_honest():
    path = REPO / "campaigns" / "physics_sims" / "captions" / "strings.txt"
    bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
    assert len(bank) >= 8
    for d in bank:
        assert "{name} – @close__quarters" in d.body
        assert not BAIT.search(d.body), d.body
        assert len(re.findall(r"(?<![\w#])#\w+", d.body)) <= 5


@pytest.fixture(scope="module")
def S():
    pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['strings', '--frames', '0']
    return pytest.importorskip("strings_video")


def _v(S, seed=5, t0=23.0, t1=31.0):
    return S.Video(str(REPO / "studio" / "songs" / "talk"), seed, t0, t1)


def test_doublings_land_on_beats_and_really_double(S):
    v = _v(S)
    beats = set(v.beat_frames)
    assert v.land in beats
    assert v.doubles and all(f in beats for f in v.doubles)          # every doubling is a beat of the song
    assert v.doubles == sorted(v.doubles) and v.doubles[0] > v.land
    gaps = [b - a for a, b in zip([v.land] + v.doubles, v.doubles)]
    assert gaps[-1] >= gaps[0]                                        # the falls get longer, not shorter
    assert v.counts == [2 ** k for k in range(len(v.doubles) + 1)]    # 1, 2, 4, 8 ...
    assert v.doubles[-1] < v.n - 0.6 * S.FPS                          # the last one has room to play out


def test_the_sim_is_deterministic(S):
    a, b = _v(S), _v(S)
    for v in (a, b): v.advance(60)
    assert (a.bx, a.by, a.vx, a.vy) == (b.bx, b.by, b.vx, b.vy)
    assert len(a.snaps) == len(b.snaps)
    import numpy as np
    assert np.array_equal(a.frame(61), b.frame(61))


def test_strings_hold_then_snap(S):
    """Between doublings the layer under the ball holds it (it comes to rest); after a doubling strings snap and the
    ball goes deeper. This is the mechanic, so it is checked on the real sim."""
    import numpy as np
    v = _v(S)
    depth_at, speed_before, snaps_after = [], [], []
    for i in range(v.n):
        v.advance(i)
        if i + 1 in v.doubles: depth_at.append(v.by); speed_before.append(abs(v.vy))
        if i in v.doubles: n0 = len(v.snaps)
        if v.doubles and i - 12 in v.doubles: snaps_after.append(len(v.snaps) - n0)
    assert all(np.diff(depth_at) > -40)                               # never climbs back (a held ball bobs a little)
    assert depth_at[-1] - depth_at[0] > 1000                          # and the doublings take it far down
    assert sum(s > 0 for s in snaps_after) >= len(snaps_after) - 1    # a doubling snaps strings within 0.4 s
    assert np.median(speed_before) < 400                              # ...and the ball is held again before the next
    assert np.isfinite(v.P).all() and np.abs(v.P).max() < 1e5          # the sim never blows up


def test_a_frame_renders(S):
    v = _v(S, t0=23.0, t1=26.0)
    f = v.frame(40)
    assert f.shape == (S.H, S.W, 3) and f.dtype.name == 'uint8'
    assert f.mean() > 4                                               # something is lit
