"""studio/oddone_video.py (@8bit.tests, style `oddone`): a grid moving to the beat with exactly one cell that breaks the
rule. The answer is never shown (the video loops, to be watched again) and never asked for in so many words."""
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
                elif kind in ('moonwalk', 'nod'):
                    continue                                                             # told apart by how they step or shake: the pictures are checked below
                else:
                    d = v.angle(r, c, i1) - v.angle(r, c, i0)
                    assert abs(abs(d) - 90) < 12                                             # a quarter turn a beat, everyone
                    if d < 0: odd.append((r, c))
        assert odd == ([] if kind in ('moonwalk', 'nod') else [v.odd])
        r, c = v.odd; assert 0 < r < OV.ROWS - 1 and 0 < c < OV.COLS - 1                     # never on the rim


def test_the_answer_is_never_shown_and_never_asked_for(OV):
    import numpy as np
    for kind in OV.KINDS:
        v = make(OV, kind=kind, palette='neon')
        # the video is whole four-beat bars, so the picture after the last frame is the first frame: a seamless loop
        assert abs(v.n / (4 * v.spb) - round(v.n / (4 * v.spb))) < 0.02 and v.n >= 8 * OV.FPS
        a, b = v.small(0), v.small(v.n); y0, y1 = OV.GY, OV.GY + OV.ROWS * OV.CELL
        assert (a[y0:y1] != b[y0:y1]).mean() < (0.004 if kind in ('arrows', 'clocks', 'bars') else 0.03)
        # nothing marks the odd cell: same header all the way through, no box on its border, its colours those of a cell
        r, c = v.odd; x, y = OV.GX + c * OV.CELL, OV.GY + r * OV.CELL
        for i in (0, v.n // 2, v.n - 1):
            f = v.small(i); assert (f[:150] == a[:150]).all()
            assert not (f[y, x:x + OV.CELL] == v.ink).all()
            if kind in ('arrows', 'clocks', 'bars'): assert {tuple(p) for p in f[y:y + OV.CELL, x:x + OV.CELL].reshape(-1, 3).tolist()} <= {tuple(v.bg), tuple(v.col[r][c]), tuple(v.dim)}
            else: assert {tuple(p) for p in f[y + 2:y + OV.CELL - 2, x + 2:x + OV.CELL - 2].reshape(-1, 3).tolist()} - {tuple(v.col[r][c])} <= {tuple(p) for p in f[y0:y1].reshape(-1, 3).tolist()}
    assert OV.name_of(3, 3) == 'D4' and OV.name_of(0, 0) == 'A1'
    for lines in OV.CLAIM.values():
        for line in lines: assert not BAIT.search(line) and (len(line) * 6 - 1) * 3 <= OV.LW
    assert not BAIT.search(OV.SUB) and (len(OV.SUB) * 6 - 1) * 2 <= OV.LW and not BAIT.search(v.caption)
    assert v.frame(5).shape == (OV.H, OV.W, 3)


def test_every_look_draws(OV):
    for k, (field, pal) in enumerate(zip(OV.FIELDS, sorted(OV.PALETTES))):
        v = make(OV, seed=7 + k, kind=OV.KINDS[k % 3], field=field, palette=pal)
        a, b = v.small(10), v.small(10 + int(v.spb * 0.4))
        assert (a != b).any() and a[0, 0].tolist() == list(v.bg)
