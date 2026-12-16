"""studio/defrag_video.py (nostalgia.hub.vhs, style `defrag`): a made-up drive put in order on the beats, ending whole
and looping into frame 0."""
import re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)


@pytest.fixture(scope="module")
def DV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    return pytest.importorskip("defrag_video")


def make(DV, seed=5, **kn):
    DV.K.FORCED.update(kn)
    try: return DV.Video(str(REPO / "studio" / "songs" / "talk"), seed, 23.0, 38.0)
    finally: DV.K.FORCED.clear()


def test_the_walk_really_sorts_the_drive(DV):
    import numpy as np
    for look in ('rainbow', 'classic'):
        v = make(DV, look=look)
        A = v.start.copy()
        for p, q, want, other in v.moves:
            assert q > p and A[q] == want and A[p] == other
            A[p], A[q] = A[q], A[p]
        assert (A == v.target).all()
        assert (v.start != v.target).mean() > 0.5                  # frame 0 is really scrambled
        st, placed, air, landed, nxt = v.state(v.n - 1)
        assert (st == v.target).all() and not air and v.t_done < v.n - DV.FADE


def test_moves_follow_the_beats_and_the_loop_closes(DV):
    import numpy as np
    v = make(DV, look='rainbow')
    assert 8 * DV.FPS <= v.n <= 16.5 * DV.FPS
    assert (np.diff(v.when) >= 0).all() and v.when[0] >= v.first
    a, b = v.frame(0).astype(int), v.frame(v.n - 1).astype(int)
    assert np.abs(a - b).mean() < 6                                # the last frame has faded into the first
    assert v.frame(5).shape == (DV.H, DV.W, 3)


def test_words_are_not_bait(DV):
    for line in DV.LINES: assert not BAIT.search(line) and len(line) < 60
    bank = (REPO / "campaigns" / "nostalgia" / "captions" / "defrag.txt").read_text()
    assert not BAIT.search(bank.split('#')[0]) and bank.count('---') >= 5
