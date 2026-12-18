"""studio/cs_video.py (algorithm.races, style `cs`): the explainers' numbers are computed, and the scenes draw."""
import os, sys, random
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope='module')
def kit():
    pytest.importorskip('cairocffi'); pytest.importorskip('cv2')
    sys.path.insert(0, str(REPO / 'studio' / 'csviz'))
    import core
    return core


def test_memory_numbers(kit):
    import memory
    assert memory.human(1.0) == '1 second'
    assert memory.human(100e-9 * memory.SCALE) == '3 min 20 s'
    assert memory.human(150e-3 * memory.SCALE) == '9.5 years'


def test_bigo_times(kit):
    import bigo
    T = {o: lg for o, _, _, lg in bigo.ALGOS}
    assert bigo.dur(T['n']) == '1.0 s' and bigo.dur(T['n^2']) == '11.6 days' and bigo.dur(T['log n']) == '20 \u00b5s'


def test_bsearch_is_real(kit):
    import bsearch
    s = bsearch.Scene(random.Random(3))
    assert s.steps[-1][2] == s.target and s.steps[-1][3] == 'found' and len(s.steps) <= 20


@pytest.mark.parametrize('topic', ['memory', 'bigo', 'bsearch'])
def test_scene_draws(kit, topic):
    mod = __import__(topic)
    fr = kit.Frame(1); sc = mod.Scene(random.Random(1)); sc.credit = '\u266a Talk \u2014 Close Quarters'
    for b in (0.0, 10.3, 31.5):
        c = fr.begin(); sc.draw(c, b, dict(kick=0.5, snare=0.0, i=0, t=0.0)); out = fr.finish(0)
        assert out.shape == (1920, 1080, 3) and out.mean() > 5


def test_cs_wired():
    assert "VISUAL['cs'] = 'cs_video.py'" in (REPO / 'studio' / 'nightly.py').read_text()


def test_findit_draws_every_ask(kit):
    import findit, json as _j
    for ask in findit.ASKS:
        sc = findit.Scene(random.Random(4)); sc.ask = ask
        fr = kit.Frame(1)
        for b in (0.0, 12.2, 25.0):
            c = fr.begin(); sc.draw(c, b, dict(kick=0.3, snare=0.0, i=0, t=0.0)); assert fr.finish(0, sc.bloom).mean() > 5
        assert 1 <= sc.tc < findit.COLS - 1 and sc.tc != findit.COLS // 2
