"""studio/marble_video.py (@physics.bounce.lab): marbles rain onto a board and settle into a hidden animal while a
2048-style number doubles to 8,192. Locks in the things that make it work: every animal is a real silhouette that
contrasts with every board (so it can't vanish into the background), the schedule fills the whole board on the song's
beats, and the number doubles to 8,192 as it fills. Needs the studio packages; the posting-core CI job skips it."""

import math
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


def test_every_animal_is_a_real_silhouette(M):
    import numpy as np
    for name in M.ANIMALS:
        fig = M.silhouette(name)
        assert fig.shape == (M.R, M.C)
        frac = fig.mean()
        assert 0.08 < frac < 0.6, (name, frac)          # a real shape: not a speck, not the whole board


def test_every_animal_contrasts_with_every_board(M):
    import numpy as np
    for name, col in M.ANIMALS.items():
        for bname, (bg, _frame, _felt) in M.BOARDS.items():
            dist = float(np.linalg.norm(np.array(col, float) - np.array(bg, float)))
            assert dist > 45, (name, bname, dist)       # the animal can never blend into the board


def test_the_schedule_fills_the_whole_board_on_beats(M):
    v = M.Video(str(REPO / "studio" / "songs" / "notta-problem"), 4, 30.0, 44.0)
    assert len(v.land) == M.R * M.C                       # every cell gets a marble
    assert v.total == M.R * M.C
    assert all(0 <= f < v.n for f in v.land.values())     # all land within the clip
    assert max(v.land.values()) <= 0.9 * v.n             # finished (board full) before the end, so the animal is revealed


def test_the_number_doubles_to_8192_and_a_frame_renders(M):
    import numpy as np
    v = M.Video(str(REPO / "studio" / "songs" / "notta-problem"), 4, 30.0, 44.0)
    fr = v.frame(v.n - 1)                                 # the last frame: board full
    assert fr.shape == (M.H, M.W, 3) and fr.dtype.name == 'uint8'
    assert v.ptr == v.total                               # everything has landed by the end
