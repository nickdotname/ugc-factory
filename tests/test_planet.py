"""studio/planet_video.py (@what.if.town, style `planet`): "choose a planet", then one tiny world up close. The timeline
and the words are checked without Blender; one frame is drawn where Blender's Python module is installed."""
import importlib.util
import os
import re
import sys
from pathlib import Path

import pytest

from src.descriptions import load_bank
from src.platforms import Service

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this)\b", re.I)


def test_planet_bank_is_honest():
    path = REPO / "campaigns" / "lowpoly_stories" / "captions" / "planet.txt"
    bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
    assert len(bank) >= 8
    for d in bank:
        assert "{name} – @close__quarters" in d.body
        assert not BAIT.search(d.body), d.body
        assert len(re.findall(r"(?<![\w#])#\w+", d.body)) <= 5


@pytest.fixture(scope="module")
def PV():
    pytest.importorskip("numpy")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['planet', '--frames', '0']
    return pytest.importorskip("planet_video")


@pytest.fixture(scope="module")
def vid(PV):
    return PV.Video(str(REPO / "studio" / "songs" / "notta-problem"), 4, 30.0, 44.0)


def test_every_world_has_lines_that_fit_and_ask_nothing(PV):
    assert set(PV.LINES) == set(PV.WORLDS)
    for w, lines in PV.LINES.items():
        assert len(lines) >= 3
        for s in lines + PV.CLOSING:
            assert not BAIT.search(s), s
            assert all(len(row) <= 24 for row in PV.Video.wrap(None, s).split('\n')), s      # fits the picture's 360 pixels
            assert len(PV.Video.wrap(None, s).split('\n')) <= 2, s


def test_the_timeline_is_grid_then_pick_then_three_lines(PV, vid):
    assert 2.5 * PV.FPS <= vid.f_pick <= 4.2 * PV.FPS                   # the grid is the first three seconds or so
    assert vid.f_pick in vid.beats or vid.f_pick == int(3.0 * PV.FPS)   # the pick lands on a beat
    assert vid.f_hero < vid.f_l1 < vid.f_l2 < vid.f_end < vid.n
    assert vid.n - vid.f_end >= 2.0 * PV.FPS                            # the closing line has two seconds
    assert len(vid.cam) == len(vid.spin) == len(vid.hop) == len(vid.others) == vid.n
    assert vid.others[0] == 1.0 and vid.others[vid.f_hero] == 0.0       # the worlds not picked are gone when we arrive
    assert vid.cam[0] == list(PV.GRID) and abs(vid.cam[-1][2] - PV.HERO_SCALE) < 1e-6


def test_the_picked_world_is_one_of_the_four_and_the_cursor_lands_on_it(PV, vid):
    assert vid.worlds[vid.pick] == vid.world and len(set(vid.worlds)) == 4
    x, y, rad = vid.screen(vid.pick, vid.n - 1)
    assert abs(x - PV.LW / 2) < 1 and 300 < y < 400 and 100 < rad < 130           # up close: centred, two thirds of the width
    for k in range(4):
        x, y, rad = vid.screen(k, 0)
        assert rad < x < PV.LW - rad and 83 < y - rad and y + rad + 24 < 500      # the grid sits inside Instagram's safe area


def test_creatures_hop_on_the_beat(PV, vid):
    hops = [i for i, (u, _b) in enumerate(vid.hop) if 0 <= u <= 0.2]
    assert all(any(0 <= i - b <= 3 for b in vid.beats) for i in hops)             # every hop starts on a beat
    assert len({b for _u, b in vid.hop}) >= len(vid.beats) - 1


def test_a_frame_draws_where_blender_is(PV, vid, tmp_path):
    if importlib.util.find_spec('bpy') is None: pytest.skip('no bpy on this host')
    import numpy as np
    vid.blender([0, vid.n - 1])
    a, b = vid.frame(0), vid.frame(vid.n - 1)
    assert a.shape == (PV.H, PV.W, 3) and a.dtype == np.uint8
    assert np.array_equal(a[0:3, 0:3], np.repeat(np.repeat(a[0:1, 0:1], 3, 0), 3, 1))   # hard pixels: every dot is 3 x 3
    sx, sy, rad = vid.screen(vid.pick, vid.n - 1)
    disc = b[int(sy * 3) - 60:int(sy * 3) + 60, int(sx * 3) - 60:int(sx * 3) + 60].astype(float)
    assert disc.std() > 12                                                         # a planet is there, not a flat sky
