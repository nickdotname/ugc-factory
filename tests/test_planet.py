"""studio/planet_video.py (@what.if.town, style `planet`): "choose a planet", then a six-shot story on the one picked
(grid, fly, orbit, ground, home, night), drawn by Cycles. The timeline and the words are checked without Blender; two
pictures are drawn where Blender's Python module is installed."""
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
    return PV.Video(str(REPO / "studio" / "songs" / "notta-problem"), 4, 30.0, 56.0)      # 26 s: the nightly gives the planet `join: 26`


def test_every_line_fits_the_picture_and_asks_nothing(PV):
    assert set(PV.LINES) == set(PV.WORLDS)
    assert set(PV.GROUND) == set(PV.HOMELY) == set(PV.WORLDS)                    # every world has its own scenario and its own room
    for s in [x for d in (PV.LINES, PV.GROUND, PV.HOMELY) for v in d.values() for x in v] + PV.CLOSING:
        assert not BAIT.search(s), s
        rows = PV.Video.wrap(s).split('\n')
        assert len(rows) <= 3 and all(len(row) <= 24 for row in rows), s          # 24 letters of 9 px in a 270 px picture


def test_every_world_is_visited_and_every_cut_is_on_a_beat(PV, vid):
    """2026-12-16 (Dylan: "show all the planets, not just the one"): the grid, then all four worlds in turn (fly, orbit,
    their ground scenario, their room), the picked one first, then night."""
    shots = [s_[0] for s_ in vid.segs]; worlds = [s_[1] for s_ in vid.segs if s_[0] == 'ground']
    assert shots[0] == 'grid' and shots[-1] == 'night' and shots[1:-1] == ['fly', 'orbit', 'ground', 'home'] * 4
    assert sorted(worlds) == [0, 1, 2, 3] and worlds[0] == vid.pick
    for a, b in zip(vid.segs, vid.segs[1:]): assert b[2] == a[3]
    assert 2.0 * PV.FPS <= vid.segs[0][3] <= 3.6 * PV.FPS
    for shot, w, a_, b_, _p in vid.segs:
        if shot in ('ground', 'home'): assert b_ - a_ >= 0.9 * PV.FPS, (shot, w)     # every scene has time to be read
    near = lambda f: min(abs(f - b) for b in vid.beats) <= PV.HOLD
    assert all(near(a_) for shot, _w, a_, _b, _p in vid.segs if shot in ('ground', 'home') and a_ % PV.HOLD == 0), vid.segs
    assert vid.n - vid.segs[-1][2] >= 2.0 * PV.FPS


def test_the_plan_blender_gets(PV, vid):
    frames = list(range(0, vid.n, PV.HOLD)); plan = vid.plan(frames)
    assert plan['w'] * PV.PX == PV.W and plan['h'] * PV.PX == PV.H
    assert plan['worlds'][plan['pick']] == vid.world and len(set(plan['worlds'])) == 4
    assert len(plan['frames']) == vid.n // PV.HOLD                                 # 15 pictures a second
    assert {f['shot'] for f in plan['frames']} == set(PV.SHOTS)
    assert {f['w'] for f in plan['frames'] if f['shot'] in ('ground', 'home')} == {0, 1, 2, 3}
    assert all('from' in f for f in plan['frames'] if f['shot'] == 'fly')
    hops = [f for f in plan['frames'] if 0 <= f['hop'] <= 0.25]
    assert len(hops) >= len(vid.beats) - 2                                         # a hop starts on (nearly) every beat
    assert all(0 <= f['u'] < 1 and 0 <= f['kick'] <= 1.5 for f in plan['frames'])
    assert plan['turn'] > 0 and plan['f_orbit'] == vid.cuts['orbit']


def test_every_world_has_a_scenario_and_a_room(PV):
    src = (REPO / "studio" / "planet" / "scenes.py").read_text()
    for w in PV.WORLDS:
        assert re.search(r"'%s': \w+" % w, src.split("SCENARIO = {")[1].split("}")[0]), w      # something happens on its ground
        assert "'%s':" % w in src.split("ROOM = {")[1], w                                      # and it has a room of its own
    dishes = set(re.findall(r"dish='(\w+)'", src)); assert len(dishes) == len(PV.WORLDS), dishes  # six different things on six tables


def test_two_pictures_draw_where_blender_is(PV, vid):
    if importlib.util.find_spec('bpy') is None: pytest.skip('no bpy on this host')
    import numpy as np
    fs = [0, vid.cuts['home'] + 20]
    vid._sheet = fs; vid.blender(fs); vid.wait()
    a, b = vid.frame(fs[0]), vid.frame(fs[1])
    assert a.shape == (PV.H, PV.W, 3) and a.dtype == np.uint8
    assert np.array_equal(a[0:4, 0:4], np.repeat(np.repeat(a[0:1, 0:1], 4, 0), 4, 1))    # hard pixels: every dot is 4 x 4
    assert len(vid.meta['0']) == 4 and all(0.05 < x < 0.95 and 0.1 < y < 0.9 for x, y, _r in vid.meta['0'])   # four worlds on the grid
    assert b[600:1500].std() > 25                                                 # a lit room, not a flat picture


def test_nightly_never_cuts_a_planet_short():
    """2026-12-15: its first night on the server drew the 6-9 s loop ("8.7 s is too short for six shots") and made nothing."""
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8")
    whole = re.search(r"^WHOLE = \{([^}]*)\}", src, re.M).group(1)
    assert "'planet'" in whole

