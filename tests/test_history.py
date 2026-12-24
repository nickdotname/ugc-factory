"""studio/history_video.py (what.if.town, 2026-12-23): what if a moment of history ran on our song."""
import os, pathlib, re, sys
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio')); sys.path.insert(0, os.path.join(REPO, 'studio', 'history'))
import history_stories as H
import history_video as V

PER = 60 / 122
lay = lambda st: V.lay_out(st, PER, lambda i, t: V.guess(t))


@pytest.mark.parametrize('st', sorted(H.STORIES))
def test_a_story_is_whole(st):
    s = H.STORIES[st]; assert s['title'].startswith('What if') and s['true'] and len(s['beats']) >= 8 and s['song'] in V.DROPS
    assert os.path.isdir(os.path.join(REPO, 'studio', 'songs', s['song'])); assert all(b[2]['bed'] in V.BEDS for b in s['beats'])
    assert sum(bool(b[2].get('drop') or b[2].get('dropword')) for b in s['beats']) == 1; assert 18 <= lay(st)["dur"] <= 38


@pytest.mark.parametrize('st', sorted(H.STORIES))
def test_cuts_and_drop_sit_on_the_beat(st):
    p = lay(st); on = lambda t, q: abs(t / q - round(t / q)) < 1e-2
    assert p['beats'][0]['t0'] == 0 and all(a['t1'] == b['t0'] for a, b in zip(p['beats'], p['beats'][1:])); assert all(on(b['t0'], PER / 2) for b in p['beats']) and on(p['drop'], PER) and p['drop'] > 2


@pytest.mark.parametrize('st', sorted(H.STORIES))
def test_captions_say_something(st):
    p = lay(st); g = V.groups(p['words']); assert g[0]['t0'] == 0 and all(a['t1'] <= b['t0'] + 1e-6 for a, b in zip(g, g[1:]))
    assert not [q['t'] for q in g if q['t'].strip('?!').lower() in V.WEAK - {'so'}]; assert max(len(q['t']) for q in g) <= 18
    said = ' '.join(b['text'] for b in p['beats']).upper(); assert ' '.join(q['t'] for q in g).replace(' ', '') == re.sub(r'[.,:…"]', '', said).replace(' ', '').replace('…', '')


def test_every_staged_story_has_its_shots_and_sounds():
    import cues, sfx
    for st in H.ready():
        src = pathlib.Path(REPO, 'studio', 'history', st + '.py').read_text(); table = src[src.rindex('SHOTS ='):]; p = lay(st); assert all(re.search(r'\b%s=\[' % b['shot'], table) for b in p['beats']); ev = cues.sounds(p); assert ev and all(e[0] in sfx.NAMES and -.5 < e[1] < p['dur'] for e in ev)
    assert set(H.ready()) == {'troy', 'pyramid', 'pisa', 'moon'}


def test_new_sounds_play():
    pytest.importorskip('numpy')
    import sfx
    for n in ('knock', 'creak', 'clang', 'cheer'): y = sfx.sound(n); assert abs(abs(y).max() - 1) < 1e-6


def test_paused_and_never_nightly():
    yaml = pytest.importorskip('yaml'); t = [x for x in yaml.safe_load(pathlib.Path(REPO, 'studio', 'nightly.yaml').read_text())['targets'] if x['style'] == 'history']; assert len(t) == 1 and t[0]['paused'] and t[0]['per_night'] == 0
    import cast; assert cast.PAGES['history']['live'] is False
