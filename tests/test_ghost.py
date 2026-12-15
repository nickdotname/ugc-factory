"""studio/ghost_video.py (@rotation.illusions, style `ghost`): words hidden in moving noise. Both halves of the trick are
checked on the frames themselves, the way the reel was measured: a single frame's letters cannot be told from its
ground, and the grain inside the letters moves the other way."""
import os
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this)\b", re.I)


@pytest.fixture(scope="module")
def GV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['ghost']
    return pytest.importorskip("ghost_video")


@pytest.fixture(scope="module")
def vid(GV):
    return GV.Video(str(REPO / "studio" / "songs" / "talk"), 4, 52.0, 66.0)


def test_a_still_holds_no_letters(GV, vid):
    import numpy as np
    for i in (10, vid.cuts[1] + 7, vid.cuts[3] + 20):
        f = vid.field(i); m = vid.masks[vid.screen_at(i)]
        assert 0.08 < m.mean() < 0.55                                               # the words fill a good part of the field
        assert abs(f[m].mean() - f[~m].mean()) < 0.02 and abs(f.mean() - 0.5) < 0.02   # as much light grain inside the letters as outside
        # and no edge between them: neighbours across the outline differ as often as neighbours anywhere
        dx = f[:, 1:] != f[:, :-1]; edge = m[:, 1:] != m[:, :-1]
        assert abs(dx[edge].mean() - dx[~edge].mean()) < 0.06


def test_the_letters_grain_moves_against_the_ground(GV, vid):
    import numpy as np
    i = 40; a, b = vid.field(i), vid.field(i + 2); m = vid.masks[vid.screen_at(i)]
    assert vid.screen_at(i) == vid.screen_at(i + 2)
    down = np.roll(a, 2 * GV.DOWN, 0); up = np.roll(a, -1, 0)                      # two frames: the ground two cells down, the letters one cell up
    inner = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 2, 0) & np.roll(m, -2, 0)
    outer = ~m & ~np.roll(m, 2, 0) & ~np.roll(m, -2, 0) & ~np.roll(m, 1, 0) & ~np.roll(m, -1, 0)
    rows = slice(4, GV.GH - 4)                                                      # away from the field's own top and bottom
    assert (b[rows][outer[rows]] == down[rows][outer[rows]]).mean() > 0.999 and (b[rows][inner[rows]] == up[rows][inner[rows]]).mean() > 0.999
    assert (b[rows][inner[rows]] == down[rows][inner[rows]]).mean() < 0.7           # the letters do not go with the ground
    assert GV.CELL * GV.DOWN == 3 and GV.UP_EVERY == 2                              # 3 px a frame down, 1.5 up: the reel's 2.6 and 1.4 at this size and rate


def test_the_words_change_on_beats_and_end_on_the_title(GV, vid):
    assert vid.cuts[0] == 0 and vid.cuts[-1] == vid.n and all(b - a >= 1.5 * GV.FPS for a, b in zip(vid.cuts, vid.cuts[1:]))
    assert vid.screens[-1] == ('TALK',) and len(vid.screens) == 4
    assert GV.rows_for("Won't Be the Same Again") == ("WON'T BE THE", 'SAME AGAIN') and GV.rows_for('Recess (Rewind)') == ('RECESS', 'REWIND')
    for name, script in GV.SCRIPTS.items():
        assert script[-1] == '{title}' and len(script) == 4, name
        for rows in script[:-1]:
            assert all(len(r) <= 9 and r == r.upper() for r in rows) and not BAIT.search(' '.join(rows)), rows
    for line in GV.ASK: assert not BAIT.search(line) and '?' not in line


def test_every_title_fits_the_field(GV):
    import json
    for d in sorted((REPO / "studio" / "songs").iterdir()):
        title = json.loads((d / "song.json").read_text())['title']; rows = GV.rows_for(title); m = GV.mask_of(rows)
        assert 1 <= len(rows) <= 2 and m.mean() > 0.08, title                       # big enough to read
        assert not m[:, :8].any() and not m[:, -8:].any() and not m[:6].any() and not m[-6:].any(), title    # and inside the field


def test_the_frame_is_the_page(GV, vid):
    f = vid.frame(30)
    assert f.shape == (GV.H, GV.W, 3)
    band = f[GV.Y0:GV.Y1]; assert set(map(tuple, band.reshape(-1, 3)[::997])) <= {tuple(vid.dark), tuple(vid.light)}     # two greys, nothing between: never blurred
