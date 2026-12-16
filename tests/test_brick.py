"""studio/brick_video.py (retro.vibes.arcade, style `brick`): one brick a beat, the wall gone by the end, words in the safe area."""
import re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)


@pytest.fixture(scope="module")
def BV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    return pytest.importorskip("brick_video")


def make(BV, seed=5, **kn):
    BV.K.FORCED.update(kn)
    try: return BV.Video(str(REPO / "studio" / "songs" / "talk"), seed, 23.0, 38.0)
    finally: BV.K.FORCED.clear()


def test_one_brick_a_beat_bottom_row_first(BV):
    for order in ('sweep', 'zigzag', 'scatter'):
        v = make(BV, order=order)
        assert len(set(v.hits)) == v.N == len(v.hits) and v.rows >= 2
        rows = [r for r, _ in v.hits]; assert rows == sorted(rows, reverse=True)          # a row is cleared before the one above
        for k in range(v.N):
            assert abs(v.hit_t[k] - (v.first + (k + 0.5) * v.spb)) < 1e-6                   # half a beat after each launch
            bx, by = v.ball(v.hit_t[k]); x0, y0 = v.brick_xy(*v.hits[k])
            assert x0 - 4 <= bx <= x0 + BV.BW + 4 and abs(by - (y0 + BV.BH + BV.BALL / 2)) < 1.5
            px = v.paddle(v.launch(k + 1)); bx2, _ = v.ball(v.launch(k + 1) - 0.01)
            assert abs(px - bx2) < BV.PW / 2                                               # the paddle is there when it comes back
        assert v.broken(v.n - 1) == v.N and v.hit_t[-1] < v.n - BV.FADE


def test_frames_loop_and_words(BV):
    import numpy as np
    v = make(BV, palette='arcade')
    assert 8 * BV.FPS <= v.n <= 16.5 * BV.FPS
    f0 = v.frame(0); assert f0.shape == (BV.H, BV.W, 3)
    assert np.abs(v.frame(v.n - 1).astype(int) - f0.astype(int)).mean() < 6
    s = v.small(0); rows = np.nonzero((np.abs(s.astype(int) - np.array(v.P['bg'])).sum(2) > 30).any(1))[0]
    assert rows.min() * BV.UP >= 250 and (rows.max() + 1) * BV.UP <= 1500                # everything inside Instagram's safe area
    assert not BAIT.search((REPO / "campaigns" / "retro_arcade" / "captions" / "brick.txt").read_text().split('#')[0])
