"""retro.vibes.arcade `jump`: the plan holds on every stretch of every song (some songs' counted beats stop early), and heights are x10."""
import glob, json, os, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
import jump_video as J
SONGS = sorted(glob.glob(os.path.join(REPO, 'studio', 'songs', '*', 'song.json')))


@pytest.mark.parametrize('path', SONGS, ids=lambda p: p.split(os.sep)[-2])
def test_plan_holds_everywhere(path):
    with open(path) as f: song = json.load(f)
    for t0 in range(0, 260, 9):
        a, p = J.plan(song, t0); js = p['jumps']; beats = [round(x, 3) for x in p['beats']]
        assert [j['h1'] for j in js] == [10 ** k for k in range(8)] and all(x['h1'] == y['h0'] and x['t1'] == y['t0'] for x, y in zip(js, js[1:]))
        assert all(j['t1'] - j['t0'] > .35 and round(j['t1'], 3) in beats for j in js)
        assert js[-1]['t1'] == p['pop'] < p['fall'] < p['land'] < p['dur'] and 14 < p['dur'] < 26


def test_lines_are_clean():
    assert all(not any(w in x.lower() for w in ('comment', 'tag ', 'follow')) for x in J.LINES)


def test_every_start_and_discovery_is_drawn():
    with open(os.path.join(REPO, 'studio', 'animkit', 'skills', 'jump', 'jump.html')) as f: page = f.read()
    for x in J.STARTS: assert '\n%s: () => {' % x in page and '%s: { 0:' % x in page, x
    for x in J.BEYOND: assert "%s: ['#" % x in page, x


def test_live_without_adding_a_post():
    yaml = pytest.importorskip('yaml')
    with open(os.path.join(REPO, 'campaigns', 'retro_arcade', 'config.yaml')) as f: c = yaml.safe_load(f)
    with open(os.path.join(REPO, 'studio', 'nightly.yaml')) as f: page = [x for x in yaml.safe_load(f)['targets'] if x['campaign'] == 'retro_arcade']
    t = [x for x in page if x['style'] == 'jump']; off = {x['style'] for x in page if x.get('paused')}
    assert len(t) == 1 and not t[0].get('paused') and c['selection']['style_quota']['jump'] == t[0]['per_night'] == 1
    assert sum(n for s, n in c['selection']['style_quota'].items() if s not in off) <= c['posting']['posts_per_day'] + 1        # the shares were already one over the day before jump
