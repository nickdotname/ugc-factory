"""studio/oddone_video.py (@8bit.tests, style `oddone`): a grid moving to the beat with exactly one cell that breaks the
rule, and the answer shown in the video (we never ask for it in the comments)."""
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this)\b", re.I)


@pytest.fixture(scope="module")
def OV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['oddone']
    return pytest.importorskip("oddone_video")


def make(OV, seed=4, **kn):
    OV.K.FORCED.update(kn)
    try: return OV.Video(str(REPO / "studio" / "songs" / "talk"), seed, 52.0, 66.0)
    finally: OV.K.FORCED.clear()


def test_exactly_one_breaks_the_rule(OV):
    for kind in OV.KINDS:
        v = make(OV, kind=kind); i0 = int(v.first + 3 * v.spb) + 2; i1 = i0 + int(v.spb)        # one beat apart
        odd = []
        for r in range(OV.ROWS):
            for c in range(OV.COLS):
                if kind == 'bars':
                    late = v.jump(r, c, int(round(v.first + 3.5 * v.spb)) + 1) > 0.6 > v.jump(r, c, int(round(v.first + 3 * v.spb)) + 1)
                    if late: odd.append((r, c))
                else:
                    d = v.angle(r, c, i1) - v.angle(r, c, i0)
                    assert abs(abs(d) - 90) < 12                                             # a quarter turn a beat, everyone
                    if d < 0: odd.append((r, c))
        assert odd == [v.odd]
        r, c = v.odd; assert 0 < r < OV.ROWS - 1 and 0 < c < OV.COLS - 1                     # never on the rim


def test_the_answer_is_shown_not_asked_for(OV):
    import numpy as np
    v = make(OV, kind='arrows', palette='neon')
    assert 0.6 * v.n < v.f_rev < 0.85 * v.n and abs(((v.f_rev - v.first) / v.spb) - round((v.f_rev - v.first) / v.spb)) < 0.05     # on a beat
    before, after = v.small(v.f_rev - 1), v.small(v.f_rev + 40)
    r, c = v.odd; x, y = OV.GX + c * OV.CELL, OV.GY + r * OV.CELL
    assert (after[y, x:x + OV.CELL] == v.ink).all() and not (before[y, x:x + OV.CELL] == v.ink).all()      # the box
    other = (r + 1, c); ox, oy = OV.GX + other[1] * OV.CELL, OV.GY + other[0] * OV.CELL
    lit = lambda im: np.abs(im[oy:oy + OV.CELL, ox:ox + OV.CELL].astype(int) - np.array(v.bg)).sum(2).max()
    assert lit(after) < 0.5 * lit(before)                                                    # the rest dim
    assert OV.name_of(3, 3) == 'D4' and OV.name_of(0, 0) == 'A1'
    for lines in OV.CLAIM.values():
        for line in lines: assert not BAIT.search(line) and (len(line) * 6 - 1) * 3 <= OV.LW
    assert not BAIT.search(OV.SUB) and (len(OV.SUB) * 6 - 1) * 2 <= OV.LW
    assert not BAIT.search(v.caption)
    assert v.frame(5).shape == (OV.H, OV.W, 3)


def test_every_look_draws(OV):
    for k, (field, pal) in enumerate(zip(OV.FIELDS, sorted(OV.PALETTES))):
        v = make(OV, seed=7 + k, kind=OV.KINDS[k % 3], field=field, palette=pal)
        a, b = v.small(10), v.small(10 + int(v.spb * 0.4))
        assert (a != b).any() and a[0, 0].tolist() == list(v.bg)
