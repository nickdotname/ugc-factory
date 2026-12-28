"""2026-12-27, eye.trick.lab: a colour pair rests eight days, and the pair decides the kind of picture."""
import pytest
import ast, os, re, sys
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
with open(os.path.join(REPO, 'studio', 'nightly.py'), encoding='utf-8') as fh: SRC = fh.read()


def defs(*names):
    ns = {}
    for n in ast.parse(SRC).body:
        if (getattr(n, 'name', None) or (isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None))) in names: exec(compile(ast.Module([n], []), 'nightly.py', 'exec'), ns)
    return ns


def test_the_pairs_are_the_renderers():
    pytest.importorskip('numpy'); import hue_video as H
    s = defs('HUE_SETS')['HUE_SETS']
    assert set(s['munker']) == set(H.Munker.SETS) and set(s['confetti']) == set(H.Confetti.SETS)
    assert not set(s['munker']) & set(s['confetti']) and sum(map(len, s.values())) >= 2 * 8      # two a night for eight nights without a repeat


def test_kind_follows_the_pair():
    k = defs('HUE_SETS', 'hue_kind')['hue_kind']
    assert k({'kind': 'munker', 'set': 'rc_grey'})['kind'] == 'confetti' and k({'kind': 'confetti', 'set': 'gv_white', 'page': 'dark'}) == {'kind': 'munker', 'set': 'gv_white', 'page': 'dark'}
    assert re.search(r"REPEAT_DAYS\.update\(hue=8, stare=7\); SUBJECT\.update\(hue='set'\)", SRC) and "if style == 'hue': kn = hue_kind(kn)" in SRC
