"""voice in our heads (@psychedelic.station): the plot is data that holds together, the reading is of its words, the joke has room, nothing is live."""
import json, os, re, sys
import pytest, yaml
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
from headvoice import episodes as EP
DAY2 = EP.aloud('the best cook on the street', 'proud'); ALL = [('ep%d' % n, d) for n, d in EP.E.items()] + [('aloud', DAY2)]


@pytest.fixture(scope='module')
def V():
    for m in ('numpy', 'cv2', 'cairocffi', 'fontTools', 'scipy', 'soundfile'): pytest.importorskip(m)
    import headvoice_video as V
    return V


def film(V, name, d): return V.Film(int(name[2:]) if name != 'aloud' else 0, os.path.join(REPO, 'studio', 'songs', d['song']), None if name != 'aloud' else d)


@pytest.mark.parametrize('name,d', ALL)
def test_words(name, d):
    t = ' '.join([l[1] for l in d['lines']] + list(d.get('hooks', EP.HOOK)) + list(d.get('end', EP.END)) + [d['caption']]).lower()
    t = t.replace('as high as a kite', '')              # day 2's own top comment, word for word: a saying, and she is on an aeroplane
    assert not re.search(r'mushroom|acid|lsd|dose|\bdrugs?\b|\bhigh\b|\bpill|tag a|follow|like if|\bshare', t) and t.count('comment') <= 1 and {l[0] for l in d['lines']} <= {'priest', 'red', 'blue', 'inner', 'gran'}


@pytest.mark.parametrize('name,d', ALL)
def test_the_plot_holds_together(V, name, d):
    F = film(V, name, d); starts = [s[0] for s in F.shots]; assert 12 <= F.dur <= 45 and starts[0] == 0 and starts == sorted(starts) and F.t0 >= 0 and F.shots[-1][2].get('card') and F.dur - starts[-1] > 2.5
    assert (F.rap or abs(F.t0 + F.hit - d['swell']) < .01) and all(g in V.GRAN for _a, g, _n in F.gran) and all(a['b'] <= b['a'] + 1e-6 for a, b in zip(F.caps, F.caps[1:]))
    said = ' '.join(c['text'] for c in F.caps); assert said == ' '.join(l[1] for l in d['lines'])


def test_grandma_says_no_while_the_world_stands_still(V):
    F = film(V, 'ep1', EP.E[1]); at, _n, long = next(g for g in F.gran if g[1] == 'shake'); a, b = F.hold[0]; assert a <= at and long > 2.4 and at + long * .9 <= b and not any(c['a'] < at + long * .9 and c['b'] > at + .2 for c in F.caps)
    turn = [F.state(at + long * u)['gran']['turn'] for u in (.2, .4, .6, .8)]; assert all(x * y < 0 and abs(x) > .5 for x, y in zip(turn, turn[1:]))
    p, q = F.state(at + .3), F.state(at + long * .8); assert p['t'] == q['t'] and p['red'].get('turn') == q['red'].get('turn') and p['cam'] == q['cam']


def test_the_last_what_is_held_open(V):
    F = film(V, 'ep1', EP.E[1]); w = F.at('L11:what'); assert all(F.state(w + .25 + .1 * i)['say']['red'][0] > .95 for i in range(6)) and F.shots[-1][0] > w + .75


@pytest.mark.parametrize('name,d', ALL)
def test_it_draws(V, name, d):
    F = film(V, name, d)
    for t in (0, F.hit + .6, F.dur - .2): a = F.draw(t); assert a.shape == (1920, 1080, 3) and a.std() > 25


def test_she_raps_only_confirmed_words_on_proven_times(V):
    F = film(V, 'ep3', EP.E[3]); a, b = F.d['rap']['words']; assert len(F.rap) > 40 and all(a <= w[1] < b and w[2] for w in F.rap) and abs(F.at('S54.68') - F.hit) < 1e-6 and not any('fuck' in w.lower() for c in F.big for w, _t in c['words'])
    assert F.rapmouth(F.at('S59.95'))[0] > .2 and all(x['b'] <= y['a'] + 1e-6 for x, y in zip(F.big, F.big[1:]))


def test_registered_and_paused():
    import cast
    assert not cast.PAGES['headvoice']['live']
    with open(os.path.join(REPO, 'studio', 'nightly.yaml')) as f: t = [t for t in yaml.safe_load(f)['targets'] if t['style'] == 'headvoice']
    assert len(t) == 1 and t[0]['paused'] is True and t[0]['campaign'] == 'psy_station'
    for n in EP.E: assert os.path.exists(os.path.join(REPO, 'studio', 'headvoice', 'voice', 'ep%d' % n, 'read.mp3'))
