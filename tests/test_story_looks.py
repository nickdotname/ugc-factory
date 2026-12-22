"""The story pages' new formats (2026-12-21): onenight, boss, and the looks held back with `dice:` until Dylan has seen them."""
import importlib.util, json, os, re, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAIT = re.compile(r'\b(comment|tag a|follow|save this|like if|link in bio|share)\b', re.I)


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f: return f.read()


def _load(name):
    sys.path.insert(0, os.path.join(REPO, 'studio'))
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, 'studio', name + '.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def test_wired_and_waiting():
    yaml = pytest.importorskip('yaml'); T = yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets']; n = _rd('studio', 'nightly.py')
    for style, camp in (('onenight', 'nostalgia'), ('boss', 'retro_arcade')):
        t = [x for x in T if x.get('style') == style]
        assert len(t) == 1 and t[0]['campaign'] == camp
        assert "VISUAL['%s'] = '%s_video.py'" % (style, style) in n and "'%s': '" % style in re.search(r'^SUBJECT = .*', n, re.M).group(0)
        for name in ('WHOLE', 'OWN_CREDIT'): assert "'%s'" % style in re.search(r'^%s = \{[^\n]*' % name, n, re.M).group(0)
        for b in _rd('campaigns', camp, 'captions', style + '.txt').split('\n---\n'):
            hook, credit = b.strip().split('\n'); assert '{name}' in credit and not BAIT.search(hook)


def test_every_choice_is_four_places_of_three_shots_that_exist():
    m = _load('onenight_video'); page = _rd('studio', 'animkit', 'skills', 'sims', 'nostalgia.html')
    shots = set(re.findall(r'^  (\w+): (?:\{|at0\()', page, re.M))
    for name, C in m.CHOICES.items():
        assert len(C['places']) == 4 and C['stake'] and C['end'], name
        for place, grid, three in C['places']:
            assert len(three) == 3 and grid in shots, (name, place)
            for shot, line in three: assert shot in shots and len(line) <= 52 and not BAIT.search(line), (shot, line)
    beats = [i * .52 for i in range(200)]; T, d = m.plan(beats, 0)
    assert len(T) == 13 and T == sorted(T) and 38 < d < 46
    assert all(x in shots for x in _load_list('BURST') + _load_list('STOP'))


def _load_list(name):
    return re.findall(r"'(\w+)'", re.search(r'^%s = \[[^\]]*\]' % name, _rd('studio', 'familiar_video.py'), re.M).group(0))


def test_a_boss_fight_fits_and_ends_on_a_downbeat():
    m = _load('boss_video')
    for step in (.35, .5, .62):
        p = m.plan([i * step for i in range(200)], 0, seed=2)
        assert p['hits'] == sorted(p['hits']) and max(p['hits']) < p['ko'] < p['dur'] <= 24 and p['cuts'][0][0] == 0
    for b in m.BOSSES.values(): assert len(b['attack']) == 3 and not BAIT.search(b['win'] + b['sub'])


def test_every_boss_hangs_its_parts_on_something():
    """2026-12-21: box(null, ...) in the printer and the vending machine threw, and both fights rendered black."""
    page = _rd('studio', 'animkit', 'skills', 'sims', 'boss.html')
    assert not re.search(r'\b(r?box|cyl|add)\(null,', page)
    for b in _load('boss_video').BOSSES: assert re.search(r'^  %s\(r\) \{' % b, page, re.M), b
