"""The `turn` style (studio/turn_video.py): wired and paused, every script sourced and of the right shape, the slinky's numbers real, the kept reading of today's words."""
import json, os, re, sys

import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
from turn import scripts as SC


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f: return f.read()


def test_wired_paused_and_captioned():
    n = _rd('studio', 'nightly.py'); assert "VISUAL['turn'] = 'turn_video.py'" in n and "turn='script'" in n and "'turn': 60" in n
    mine = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == 'turn']; assert {t['campaign'] for t in mine} == {'psy_station', 'toon_edits'}
    for t in mine:
        assert t['paused'] is True
        for sid in t['dice']['script']:
            assert SC.S[sid]['page'] == t['campaign'] and SC.S[sid]['look']
            for name in ('turn', 'turn-' + sid):
                blocks = _rd('campaigns', t['campaign'], 'captions', name + '.txt').strip().split('\n---\n'); assert len(blocks) >= 4
                for b in blocks: hook, credit = b.strip().split('\n'); assert '?' not in hook and credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')
        assert yaml.safe_load(_rd('campaigns', t['campaign'], 'keywords.yaml'))['turn']


@pytest.mark.parametrize('sid', sorted(SC.S))
def test_a_script_has_its_source_and_its_shape(sid):
    s = SC.S[sid]; parts = [l[0] for l in s['lines']]; text = ' '.join(l[1] for l in s['lines']).lower()
    assert s['fact'] and s['src'] and all(len(x) == 2 for x in s['src']); assert os.path.isdir(os.path.join(REPO, 'campaigns', s['page']))
    assert parts == sorted(parts, key=['fact', 'turn', 'back'].index) and set(parts) == {'fact', 'turn', 'back'}
    last_turn = max(i for i, p in enumerate(parts) if p == 'turn'); assert s['lines'][last_turn][3] == max(l[3] for l in s['lines']) >= 1.2        # the longest silence is before the way back
    assert not re.search(r"comment|tag a|follow|like if|you've got this|never give up|believe in|healing|journey|remember that", text)


@pytest.mark.parametrize('sid', SC.DRAWN)
def test_the_reading_is_of_these_words(sid):
    d = json.loads(_rd('studio', 'turn', 'reads', sid + '.json')); assert [l['text'] for l in d['lines']] == [l[1] for l in SC.S[sid]['lines']] and d['voice'] == SC.S[sid]['voice']
    assert os.path.getsize(os.path.join(REPO, 'studio', 'turn', 'reads', sid + '.ogg')) > 50000 and os.path.exists(os.path.join(REPO, 'studio', 'turn', SC.S[sid]['look'] + '.py'))


def test_the_slinky_falls_like_one():
    pytest.importorskip('scipy'); from turn import slinky as Z
    assert .22 < Z.TC < .32                                       # measured on real ones: about 0.3 s
    for s in (0.05, .12, .2): assert abs((Z.com(Z.N) - Z.com(Z.front(s))) - .5 * Z.G * s * s) < 2e-3            # its average is in free fall from the release
    assert Z.front(0) == Z.N and Z.front(Z.TC) < .5


def test_the_light_goes_straight_from_one_particle_to_the_next():
    np = pytest.importorskip('numpy'); pytest.importorskip('scipy'); from turn import sun as Z
    o = Z.orbs(); p = Z.bounce(o, 20); assert len(p) == 21
    def skin(q): c = np.floor(q).astype(int); return min(abs(np.linalg.norm(q - Z.at(o, c + np.array([i, j, k]))[0]) - Z.at(o, c + np.array([i, j, k]))[1]) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1))
    assert max(skin(q) for q in p) < 1e-5


def test_the_seconds_in_the_light_script():
    assert abs(149597870.7 / 299792.458 / 60 - 8.32) < .01 and abs(149597870.7 / 1.609344 / 1e6 - 92.96) < .01


def test_the_camera_goes_over_the_houses_not_through_them():
    pytest.importorskip('scipy'); import json as J; from turn import sun as Z
    d = J.loads(_rd('studio', 'turn', 'reads', 'sun.json')); t, L = .1, []
    for l, s in zip(d['lines'], SC.S['sun']['lines']): L.append((t, t + l['dur'], [(a, b + t, c + t) for a, b, c in l['words']])); t += l['dur'] + s[3]
    class R: line = staticmethod(lambda i: L[i][:2]); word = staticmethod(lambda i, x: next(b for a, b, _c in L[i][2] if a.lower().strip('.,') == x.lower())); D = t
    f = Z.Film(R); q = f.down
    while q < f.hit:
        x, y, z = f.street(q)[1]['uCam']; assert not (-27 < z < -15.4 and y < 13.4), (q, y, z); q += 1 / 48          # the row in front is 11.4 m high, its chimneys 12.9
