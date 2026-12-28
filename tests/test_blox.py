"""what.if.town's rebuilt stories (style blox, 2026-12-19): the wiring and the story bank."""
import importlib.util, os, re, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f:
        return f.read()


def _mod():
    sys.path.insert(0, os.path.join(REPO, 'studio'))
    spec = importlib.util.spec_from_file_location('blox_video', os.path.join(REPO, 'studio', 'blox_video.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def test_blox_is_wired_into_the_night():
    n = _rd('studio', 'nightly.py')
    assert "VISUAL['blox'] = 'blox_video.py'" in n
    for name in ('STORY', 'WHOLE', 'SPEAKS', 'OWN_CREDIT'):
        assert "'blox'" in re.search(r'^%s = \{[^\n]*' % name, n, re.M).group(0)
    yaml = pytest.importorskip('yaml')
    t = [x for x in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if x.get('style') == 'blox']
    assert len(t) == 1 and t[0]['campaign'] == 'lowpoly_stories' and t[0]['retire'] == {'voice': ['off']}
    q = yaml.safe_load(_rd('campaigns', 'lowpoly_stories', 'config.yaml'))
    assert q['selection']['style_quota'].get('blox') == t[0]['per_night']
    assert sum(q['selection']['style_quota'].values()) == q['posting']['posts_per_day']


def test_every_story_builds_and_has_its_captions():
    b = _mod()
    assert len(b.STORIES) >= 8 and "names" not in b.STORIES
    page = _rd('studio', 'animkit', 'skills', 'blox', 'story.html'); sets = re.findall(r"^addSet\('(\w+)'", page, re.M)
    for name, st in b.STORIES.items():
        sp, voices, _sounds = b.build(name, '/tmp', None)
        assert 20 <= sp["dur"] <= 50 and not voices
        assert sp['shots'][0]['t0'] == 0 and all(a['t1'] <= c['t0'] + 1e-6 for a, c in zip(sp['shots'], sp['shots'][1:]))
        assert any(x[1].lower().startswith('in this town') for x in st['beats'][:2])   # the rule comes first, or right after one line from inside it (noon)
        assert all(s['set'] in sets for s in sp['shots']) and all("  %s: (g" % p['p'] in page for s in sp['shots'] for p in s.get('props', []))
        blocks = [x.strip() for x in _rd('campaigns', 'lowpoly_stories', 'captions', 'blox-%s.txt' % name).split('\n---\n')]
        for blk in blocks:
            hook, credit = blk.split('\n')
            assert '{name}' in credit and '@close__quarters' in credit
            assert not re.search(r'comment|tag a|follow|like if|share this', hook, re.I)
    assert "'story'" in _rd('src', 'cli.py').split('BANK_KNOBS = ')[1].split('\n')[0].replace('"', "'")


def test_the_physics_stories_do_their_sums():
    """What blox_physics.py states as fact (2026-12-22)."""
    import math
    b = _mod(); say = lambda k: ' '.join(x[1] for x in b.STORIES[k]['beats']).replace('*', ''); n = lambda k: [x[3]['n'] for x in b.STORIES[k]['beats'] if 'n' in x[3]]
    assert 2 ** 3 in n('moon') and 3 ** 3 in n('moon')                                    # tide ~ 1 / distance cubed
    assert round(1609 / 1.4 / 60) == 19 == n('sound')[0] and round(14 / 1.4) == 10
    assert abs(149.6e6 / 299792.458 - 500) < 2 and n('switch')[0] == 500
    assert round(math.pi * math.sqrt(6.371e6 / 9.81) / 60) == 42 and 84 in n('hole')
    for d, v in ((5, .16), (10, 5.12), (20, 5242.88), (30, 5368709.12)): assert abs(2 ** (d - 1) / 100 - v) < 1e-6 and v in n('penny')
    assert 2 ** 29 * 2.5e-6 > 1300 and 'thirteen hundred tons' in say('penny')             # tonnes of cents at 2.5 g
    assert round(1037.6 * math.cos(math.radians(40.71))) == n('brake')[0] == 787
    assert abs(1609 / 343 - 5) < .5


def test_nobody_is_weighed():
    """2026-12-23: `complain` counted "MY WEIGHT (POUNDS)" down to 0 while everybody smiled. No story puts a body's weight on screen or in the script."""
    b = _mod(); rx = re.compile(r"\b(my|his|her|your|our|blue's) weight\b|\bweighs?\b[^.]*\b(you|me|him|her|I|we)\b|\b(I|you|he|she|we|they)( all)? weigh|too light|\bpounds\b|\blbs?\b|skinny|skin and bones|\bdiet|calorie", re.I)
    for k, s in b.STORIES.items():
        for t in [s.get('counter') or ''] + [x[1].replace('*', '') for x in s['beats']] + [q.get('card') or '' for x in s['beats'] for q in x[2]]: assert not rx.search(t), (k, t)
    assert not rx.search(_rd('studio', 'animkit', 'specs.py')) and not rx.search(_rd('studio', 'spirit', 'scripts.py'))
