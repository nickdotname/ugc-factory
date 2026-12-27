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


# ---------------------------------------------------------------- LEVEL 1, 2, 3 (knob `level` = three, 2026-12-23)
def cells(OV, v, L, i):
    """Every cell of a level as drawn on frame i, sway and all."""
    f = v.small(i); return {(r, c): f[L.gy + r * L.ch:L.gy + (r + 1) * L.ch, L.gx + c * L.cw:L.gx + (c + 1) * L.cw] for r in range(L.rows) for c in range(L.cols)}


def tall(OV, v, L, i):
    """The bars' heights, counted in the picture (any colour that is not the ground or the line under the bar)."""
    x = L.cw // 2; bg, dim = list(v.bg), list(v.dim)
    return {k: sum(p.tolist() not in (bg, dim) for p in a[:, x]) for k, a in cells(OV, v, L, i).items()}


def test_levels_come_up_one_video_in_three_and_the_old_looks_are_untouched(OV):
    import yaml
    for s in range(40): assert make(OV, seed=s, kind='clocks').level == 'one'
    t = next(t for t in yaml.safe_load((REPO / 'studio' / 'nightly.yaml').read_text())['targets'] if t.get('style') == 'oddone')
    assert t['dice']['level'] == {'one': 2, 'three': 1}
    assert set(t['retire']['kind']) == {'clocks', 'arrows'} and not t['dice']['kind']['clocks'] and not t['dice']['kind']['arrows']      # worn out, they rest (docs/brain/reviews/2026-12-27-8bit.md)
    try:                                                          # once they are on, bars always has them; the winners keep both
        OV.K.DICE['level'] = {'one': 1.0, 'three': 1.0}
        assert {make(OV, seed=s, kind='bars').level for s in range(12)} == {'three'}
        assert {make(OV, seed=s, kind='clocks').level for s in range(12)} == {'one', 'three'}
    finally: OV.K.DICE.clear()


def test_levels_change_on_bar_lines_and_the_odd_one_moves(OV):
    for s in range(12):
        v = make(OV, seed=s, level='three', kind=OV.KINDS[s % 7]); a = [L.middle(*L.odd) for L in v.lv]
        assert [L.n for L in v.lv] == [1, 2, 3] and v.lv[0].start == 0 and v.lv[-1].end == v.beats
        for L in v.lv:
            assert L.start % 4 == 0 and L.end % 4 == 0 and L.end - L.start >= 4
            assert 0 < L.odd[0] < L.rows - 1 and 0 < L.odd[1] < L.cols - 1
            assert L.gx + L.cols * L.cw <= OV.LW - 12 and L.gy + L.rows * L.ch <= 560
        for p, q in ((0, 1), (1, 2), (0, 2)): assert OV.math.dist(a[p], a[q]) > 90
        assert v.lv[2].cols * v.lv[2].rows > v.lv[1].cols * v.lv[1].rows > v.lv[0].cols * v.lv[0].rows
        assert v.b0 % 4 == 0 and v.answer().count(',') == 2


@pytest.mark.parametrize('seed', [3, 8])
def test_bars_in_the_picture_one_late_bar_a_level_and_no_still_frame_gives_it_away(OV, seed):
    v = make(OV, seed=seed, level='three', kind='bars', palette='neon'); beat_frames = {next(i for i in range(v.n) if v.mbeat(i) >= b) for b in range(1, v.beats)}
    for L in v.lv:
        fs = [i for i in range(v.n) if v.shown(i)[:2] == (L, 1.0)]; h = [tall(OV, v, L, i) for i in fs]; late = {}; alone = 0
        for i, a, b in zip(fs[1:], h, h[1:]):
            for k in a:
                if b[k] > a[k] + 1 and i not in beat_frames: late.setdefault(k, []).append(i)
        assert set(late) == {L.odd}, (L.n, late)                                         # solvable: one bar, and only one, ever leaves the ground off the beat
        assert {min(abs(i - L.late - b) for b in beat_frames | {0}) for i in late[L.odd]} == {0} and L.late >= OV.LATE3 >= 3      # by the same whole number of frames every time
        assert len(late[L.odd]) >= 2
        if L.n == 1: continue
        for a in h:                                                                       # paused anywhere, others stand as high and as low as it does
            o = a[L.odd]; rest = [x for k, x in a.items() if k != L.odd]; assert min(rest) <= o <= max(rest)
        assert sum(sum(x != y for x, y in zip(a.values(), b.values())) for a, b in zip(h, h[1:])) > 5 * len(h)      # something always moves
    assert v.lv[0].late > v.lv[1].late > v.lv[2].late


def test_turning_levels_have_one_backwards(OV):
    for kind in ('arrows', 'clocks', 'records', 'spin'):
        v = make(OV, seed=6, level='three', kind=kind)
        for L in v.lv:
            seen = {}
            for b in range(int(L.end - L.start)):
                for r in range(L.rows):
                    for c in range(L.cols):
                        s = -1 if (r, c) == L.odd else 1; d = s * L.step[r][c] * (L.turns(r, c, b + .99) - L.turns(r, c, b))
                        if abs(d) > 1: assert 44 < abs(d) < 91; seen.setdefault((r, c), []).append(d > 0)      # never as much as half a turn: the way it goes is always plain
            assert len(seen) == L.rows * L.cols and [k for k, w in seen.items() if not all(w)] == [L.odd] and not any(seen[L.odd])


def test_three_levels_loop_and_never_mark_the_odd_one(OV):
    import numpy as np
    for kind in OV.KINDS:
        v = make(OV, seed=5, level='three', kind=kind, palette='neon'); a = v.small(0)
        step = lambda p, q: (p[OV.GY:560] != q[OV.GY:560]).any(2).mean(); one = next(i for i in range(5, v.n) if v.mbeat(i) >= 1)
        assert step(v.small(v.n - 1), a) < 1.3 * step(v.small(one - 1), v.small(one)) + .06      # going round again looks like any other beat
        assert v.shown(v.n - 1)[0] is v.lv[0]                                             # level 1 is already open when the video starts over
        for L in v.lv:                                                                    # the same frame without an odd one differs only inside its cell
            i = next(i for i in range(v.n) if v.shown(i)[:2] == (L, 1.0) and v.mbeat(i) > L.start + 1.7); f = v.small(i); odd, L.odd = L.odd, (-1, -1); g = v.small(i); L.odd = odd
            x, y = L.gx + odd[1] * L.cw, L.gy + odd[0] * L.ch; d = (f != g).any(2); d[y - 4:y + L.ch + 4, x - 4:x + L.cw + 4] = False; assert not d.any()
    assert 'three' not in OV.SUB and not any(BAIT.search(t) for t in ('LEVEL 1', 'LEVEL 2', 'LEVEL 3'))


def test_every_song_has_room_for_three_levels(OV):
    import json
    for d in sorted((REPO / 'studio' / 'songs').iterdir()):
        if not (d / 'song.json').exists(): continue
        OV.K.FORCED.update(level='three', kind='clocks')
        try: v = OV.Video(str(d), 2, 40.0, 58.0)
        finally: OV.K.FORCED.clear()
        assert v.level == 'three' and 8 * OV.FPS <= v.n <= 20 * OV.FPS, d.name
        assert v.lv[1].late > v.lv[2].late == OV.LATE3


def test_the_finished_file_keeps_every_frame(OV, tmp_path):
    import subprocess
    v = make(OV, seed=5, kind='arrows'); small = OV.cv2.resize(v.frame(0), (108, 192)); v.frame = lambda i: small; W, H = OV.W, OV.H; out = str(tmp_path / 'a.mp4')
    try: OV.W, OV.H = 108, 192; v.render(out)
    finally: OV.W, OV.H = W, H
    n = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', out], capture_output=True, text=True).stdout
    assert int(n.strip().strip(',')) == v.n                                               # -shortest cut the last few and the loop jumped
