"""studio/bauhaus_video.py (@tiny.code.loops): Bauhaus/Swiss motion graphics and the few lines that draw them. Locks
in: the program on screen is the program run, short enough to read; every look draws; the motion lands on beats and
the hero (cylinders) loops every bar; frames are deterministic; the caption bank is honest."""

import re
import sys
from pathlib import Path

import pytest

from src.descriptions import load_bank
from src.platforms import Service

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|wait for it)\b", re.I)


def test_bauhaus_bank_is_honest():
    path = REPO / "campaigns" / "tiny_code" / "captions" / "bauhaus.txt"
    bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
    assert len(bank) >= 6
    for d in bank:
        assert "{name} – @close__quarters" in d.body
        assert not BAIT.search(d.body), d.body
        assert len(re.findall(r"(?<![\w#])#\w+", d.body)) <= 5


@pytest.fixture(scope="module")
def B():
    pytest.importorskip("numpy")
    pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['bauhaus', '--frames', '0']
    return pytest.importorskip("bauhaus_video")


def _v(B, monkeypatch, look, palette='bauhaus', seed=3):
    import importlib, knobs
    monkeypatch.setenv('CQ_KNOBS', '{"look": "%s", "palette": "%s"}' % (look, palette))
    importlib.reload(knobs); B.K = knobs
    return B.Video(str(REPO / "studio" / "songs" / "talk"), seed, 23.0, 27.0)


def test_programs_are_short_and_are_what_runs(B, monkeypatch):
    assert len(B.PROGRAMS) >= 6 and 'cylinders' in B.PROGRAMS
    for look, code in B.PROGRAMS.items():
        lines = code.split('\n')
        assert lines[0] == 'from bauhaus import *'                    # says where the helpers come from
        assert len(lines) <= 6 and max(map(len, lines)) <= 46, look
        v = _v(B, monkeypatch, look)
        assert v.look == look and v.code == code                      # the text shown is the text exec'd


@pytest.mark.parametrize('look', ['cylinders', 'blocks', 'dots', 'pack', 'tiles', 'routes', 'symbols'])
def test_every_look_draws(B, monkeypatch, look):
    import numpy as np
    v = _v(B, monkeypatch, look)
    img = v.canvas_at(9.3)
    drawn = (np.abs(img.astype(int) - np.array(v.paper)).sum(-1) > 30).mean()
    assert drawn > 0.08, (look, drawn)


def test_cylinders_loop_every_bar_and_turn_on_the_beat(B, monkeypatch):
    import numpy as np
    v = _v(B, monkeypatch, 'cylinders')
    a, b = v.canvas_at(3.0), v.canvas_at(7.0)
    assert np.array_equal(a, b)                                       # a perfect 4-beat loop
    d = lambda x, y: np.abs(v.canvas_at(x).astype(int) - v.canvas_at(y).astype(int)).mean()
    assert d(3.45, 3.55) > 4 * d(3.0, 3.1)                            # the turn happens between beats, the hold on them


def test_frames_are_deterministic(B, monkeypatch):
    import numpy as np
    v1, v2 = _v(B, monkeypatch, 'pack'), _v(B, monkeypatch, 'pack')
    assert np.array_equal(v1.frame(30), v2.frame(30))
