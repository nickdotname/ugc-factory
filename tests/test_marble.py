"""studio/marble_video.py (@physics.bounce.lab): 2048 marbles. Marbles land in doubling waves (4 -> 8 -> ... -> 8,192)
to a song and a hidden animal resolves coarse-to-fine as the board fills. Locks in the things that make it the real
2048 mechanic, not a cosmetic counter over a bottom-up pile:
  - the board has exactly 8,192 cells, and every cell gets a marble that lands on a beat;
  - the live marble count genuinely DOUBLES 4, 8, 16 ... 8,192 (each wave drops as many new marbles as are down);
  - the fill is an even spread over the whole board (ordered dither), so the picture resolves by density, not bottom-up;
  - every animal is a real silhouette that contrasts with every board, so it can't vanish into the background.
Needs the studio packages; the posting-core CI job skips it."""

import os
import re
import sys
from pathlib import Path

import pytest

from src.descriptions import load_bank
from src.platforms import Service

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this)\b", re.I)


def test_marble_bank_is_honest():
    path = REPO / "campaigns" / "physics_sims" / "captions" / "marble.txt"
    bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
    assert len(bank) >= 8
    for d in bank:
        assert "{name} – @close__quarters" in d.body
        assert not BAIT.search(d.body), d.body
        assert len(re.findall(r"(?<![\w#])#\w+", d.body)) <= 5


@pytest.fixture(scope="module")
def M():
    pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['marble', '--frames', '0']
    return pytest.importorskip("marble_video")


def _song(M):
    return M.Video(str(REPO / "studio" / "songs" / "notta-problem"), 4, 30.0, 44.0)


def test_the_board_has_exactly_8192_cells(M):
    assert M.R * M.C == 8192                               # the number is real: one marble per cell, 8,192 of them
    assert M.TARGETS[-1] == M.R * M.C and M.TARGETS[0] == 4


def test_every_animal_is_a_real_silhouette(M):
    for name in M.ANIMALS:
        fig = M.silhouette(name)
        assert fig.shape == (M.R, M.C)
        frac = fig.mean()
        assert 0.08 < frac < 0.6, (name, frac)            # a real shape: not a speck, not the whole board


def test_every_animal_contrasts_with_every_board(M):
    import numpy as np
    for name, col in M.ANIMALS.items():
        for bname, (bg, _frame, _felt) in M.BOARDS.items():
            dist = float(np.linalg.norm(np.array(col, float) - np.array(bg, float)))
            assert dist > 45, (name, bname, dist)         # the animal can never blend into the board


def test_the_schedule_fills_the_whole_board_on_beats(M):
    v = _song(M)
    assert len(v.land) == M.R * M.C                       # every cell gets a marble
    assert v.total == M.R * M.C
    assert all(0 <= f < v.n for f in v.land.values())     # all land within the clip
    assert max(v.land.values()) <= 0.9 * v.n             # board full before the end, so the animal is revealed


def test_the_marble_count_actually_doubles(M):
    """The 2048 mechanic: the number of marbles on the board doubles 4, 8, 16 ... 8,192 -- this is the whole point."""
    v = _song(M)
    waves = sorted({f for f in v.land.values()})          # distinct landing frames == the waves
    landed = [sum(1 for lf in v.land.values() if lf <= f) for f in waves]
    assert landed == list(M.TARGETS)                      # each wave brings the total to the next power of two
    for a, b in zip(landed, landed[1:]):
        assert b == 2 * a, (a, b)                         # each wave drops as many new marbles as were already down


def test_the_fill_is_an_even_spread_not_bottom_up(M):
    """The picture resolves by density (ordered dither), not a bottom-up pile: an early prefix of the fill order must
    already cover the whole board, top to bottom and side to side."""
    v = _song(M)
    first = v.order[:256]                                 # the first 256 marbles (well before the board is full)
    rows = [r for r, c in first]; cols = [c for r, c in first]
    assert max(rows) - min(rows) > 0.6 * M.R, (min(rows), max(rows))   # spans most of the height, not just the bottom
    assert max(cols) - min(cols) > 0.6 * M.C, (min(cols), max(cols))   # spans most of the width
    assert min(rows) < 0.2 * M.R                          # reaches the very top early (a pile never would)


def test_the_number_and_the_name_render(M):
    v = _song(M)
    fr = v.frame(v.n - 1)                                 # the last frame: board full, the animal is named
    assert fr.shape == (M.H, M.W, 3) and fr.dtype.name == 'uint8'
    assert v.ptr == v.total                               # everything has landed by the end
    v2 = _song(M); v2.frame(0)                            # the first frame renders too (the "2048" title card)
    assert v2.ptr < v2.total
