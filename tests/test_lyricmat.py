"""The lyric film that stages itself (studio/lyricmat_video.py): only verses Dylan has checked, no pair twice, no stuff two nights running."""
import json, os, re, sys
import pytest, yaml
for _m in ("numpy", "cv2", "soundfile"): pytest.importorskip(_m)
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST = os.path.join(REPO, 'studio'); sys.path.insert(0, ST)
import lyricmat_video as M
from lyricmat import gags as G, stage as S, verses as V


def test_only_checked_verses_are_filmed(monkeypatch, tmp_path):
    every = V.load(True); assert all(isinstance(v['checked'], bool) for v in every)
    live = V.load(); assert live and all(v['checked'] is True for v in live) and 'subway-maintenance-55' in {v['key'] for v in live}
    waiting = {v['slug'] for v in every} - {v['slug'] for v in live}
    for slug in waiting: assert M.choose(slug, 1, []) is None and M.choose(slug, 1, [], dict(verse=next(v['key'] for v in every if v['slug'] == slug))) is None
    for bad in (dict(checked=False), dict(checked='true'), dict(checked=None), dict(words=live[0]['words'] + ' more')):      # not checked, or sung otherwise than he read it
        p = tmp_path / 'v.json'; p.write_text(json.dumps([dict(live[0], **bad)])); monkeypatch.setattr(V, 'OUT', str(p)); assert V.load() == [] and M.choose(live[0]['slug'], 1, []) is None


def test_a_checked_verse_still_reads_as_checked():
    for v in V.load(True):
        if v['checked']: assert v['words'] == V.sung(v), v['key'] + ': lines.json changed under a verse he had checked; ask him again'


def test_no_pair_twice_and_no_stuff_twice_running():
    shown = []; slug = V.load()[0]['slug']; mine = [v for v in V.load() if v['slug'] == slug]
    while (got := M.choose(slug, len(shown), shown, dict(mat='lava'))): shown.append(dict(verse=got[0]['key'], mat=got[1])); assert len(shown) < 500
    assert len({tuple(sorted(s.items())) for s in shown}) == len(shown) and all(a['mat'] != b['mat'] for a, b in zip(shown, shown[1:]))
    assert len(shown) >= len(mine) * len(M.MATS) - 1


def test_the_dictionary_draws_what_it_names():
    glsl = open(os.path.join(ST, 'lyricmat', 'props.glsl'), encoding='utf-8').read(); kinds = set(re.findall(r'#ifdef K_(\w+)', glsl))
    assert len(G.E) >= 25
    assert set(G.SMALL.values()) <= set(S.ACTS)
    for e in G.E + G.GENERIC: assert e['k'] in kinds | {'', 'BALLFACE'} and e['a'] in S.ACTS and set(e['m']) <= set(S.ZONE) and e.get('world', 'own') in S.WORLDS
    assert G.find('dogs')['k'] == 'DOG' and G.find('Uber,')['k'] == 'CAR' and G.find('platter,')['k'] == 'BURGER' and G.find('the') is None


@pytest.mark.parametrize('deck', range(3))
def test_every_verse_can_be_staged(deck):
    for v in V.load(True):
        L = json.load(open(os.path.join(ST, 'songs', v['slug'], 'lines.json'), encoding='utf-8')); w = [(x, t - v['t0']) for _e, ws in L for x, t in ws if v['t0'] <= t < v['t0'] + v['dur'] - .06]
        m = S.Stage(w, {len(w) - 1}, v['bar'], .3, v['dur'], 7, S.WORLDS[deck], M.CAMERAS[deck], deck)
        assert sorted(x[1] for c in m.cards_ for r in c['rows'] for x in r['w']) == list(range(len(w)))       # every sung word is on a card, once
        assert all(re.search(r'fuck|shit|bitch', x[0], re.I) is None for c in m.cards_ for r in c['rows'] for x in r['w'])
        assert all(sh.props or sh.rain or sh.ball for sh in m.shots) and all(a.wname != b.wname for a, b in zip(m.shots, m.shots[1:]))
        for k in range(0, int(v['dur'] * 30), 9):
            t = k / 30; i, j, _p = m.at(t); m.camera(t); [m.place(q, t) for q in ({i, j} - {None})]; assert len(m.cast(t)) == 2


def test_it_only_stands_in():
    t = next(t for t in yaml.safe_load(open(os.path.join(ST, 'nightly.yaml'), encoding='utf-8'))['targets'] if t['style'] == 'lyricmat')
    assert t['stands_in_for'] == 'gags' and t['campaign'] == 'cq_band' and t['trial'] is True and t['per_night'] == 1
    c = yaml.safe_load(open(os.path.join(REPO, 'campaigns', 'cq_band', 'config.yaml'), encoding='utf-8')); assert c['selection']['stand_in'] == {'gags': 'lyricmat'}
    assert 'lyricmat_shown' in open(os.path.join(ST, 'nightly.py'), encoding='utf-8').read()
