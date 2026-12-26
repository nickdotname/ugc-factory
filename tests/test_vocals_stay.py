"""2026-12-26, Dylan: "I think we honestly just turn that off". No video loses its vocal after the render, on any page.

From 2026-12-18 a target in studio/nightly.yaml could ask for `audio: instrumental`, and one of its videos in four had
the vocal taken out. stare and afterglow mix their own sound without one, and three songs have none: that is not this.
"""
import os
import re

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f:
        return f.read()


def test_no_target_asks_for_the_vocal_to_go():
    yaml = pytest.importorskip('yaml')
    cfg = yaml.safe_load(_rd('studio', 'nightly.yaml'))
    assert [(t['campaign'], t['style']) for t in cfg['targets'] if 'audio' in t] == []


def test_nightly_never_takes_the_vocal_out():
    src = _rd('studio', 'nightly.py')
    assert 'CQ_AUDIO' not in src and "t.get('audio')" not in src
    assert not re.search(r'^def (instrumental|vocal_or_not)\b', src, re.M)


def test_an_old_record_cannot_bring_the_choice_back():
    """Records made during the experiment list `audio` as a knob with options: the learner must not deal it again."""
    src = _rd('studio', 'nightly.py')
    body = src[src.index('def choose('):src.index('def band_ok(')]
    ns = {'random': __import__('random'), 'EXPLORE': -1, 'PRIOR': {}, 'odds_prior': lambda o: ({}, ()),
          'thompson': lambda opts, belief, r, never=(): sorted(opts)[0],
          '_hook': type('H', (), {'ANGLES': {}})}
    exec(body, ns)
    kn, _, how = ns['choose']('hue', {'audio': ['vocals', 'vocals', 'vocals', 'instrumental'], 'look': ['a', 'b']}, {}, 7)
    assert how == 'learned' and kn == {'look': 'a'}
