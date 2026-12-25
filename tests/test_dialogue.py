"""what.if.town, a verse as the dialogue of a small film (style dialogue, 2026-12-25): the wiring, the words, and that a script only asks for what the page can do."""
import glob, os, re, sys
import pytest
pytest.importorskip('yaml')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
import dialogue_video as D, lyrics as LY


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f: return f.read()


PAGE = _rd('studio', 'animkit', 'skills', 'blox', 'dialogue.html'); NAMES = [os.path.basename(p)[:-5] for p in glob.glob(os.path.join(REPO, 'studio', 'dialogue', '*.yaml'))]
block = lambda a, b: PAGE[PAGE.index(a):PAGE.index(b, PAGE.index(a))]
PIECES = set(re.findall(r'^  (\w+): \(g, o\)', block('const PIECE = {', '\n};'), re.M)); MOODS = set(re.findall(r'^  (\w+): \{', block('const MOOD = {', '\n};'), re.M)); POSES = set(re.findall(r'(\w+): \{ hip', PAGE))
SONG = lambda d: os.path.join(REPO, 'studio', 'songs', d['song'])


def values(v):
    """What a value in a script can be at any moment: itself, or each of its stops."""
    return list(v.values()) if isinstance(v, dict) else [v]


def test_wired_and_paused():
    import yaml
    n = _rd('studio', 'nightly.py'); assert "VISUAL['dialogue'] = 'dialogue_video.py'" in n
    for name in ('STORY', 'WHOLE', 'OWN_CREDIT', 'SUBJECT'): assert "'dialogue'" in re.search(r'^%s = \{[^\n]*' % name, n, re.M).group(0)
    t = [x for x in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if x.get('style') == 'dialogue']
    assert len(t) == 1 and t[0]['paused'] is True and t[0]['campaign'] == 'lowpoly_stories' and 'dialogue' not in yaml.safe_load(_rd('campaigns', 'lowpoly_stories', 'config.yaml'))['selection']['style_quota']
    assert re.search(r'style: \((\w+\|)*dialogue\|', _rd('.github', 'workflows', 'studio.yml'))
    for bank in ['dialogue'] + ['dialogue-' + s for s in D.scripts()]:
        bs = _rd('campaigns', 'lowpoly_stories', 'captions', bank + '.txt').strip().split('\n---\n'); assert len(bs) >= 4
        for b in bs: hook, credit = b.split('\n'); assert '{name}' in credit and not re.search(r'comment|tag a|follow|like if|share this', hook, re.I)


@pytest.mark.parametrize('name', NAMES)
def test_the_words_are_the_confirmed_ones(name):
    d = D.load(name); W = LY.words(SONG(d), d['verse'][0], d['verse'][1] + .3); subs = D.subtitles(d, W); text = ' '.join(s['text'] for s in subs)
    assert any(text == D.printed(' '.join(e['text'].split())) for e in LY.confirmed(d['song'])) or d.get('part')            # the whole stretch, word for word
    assert not re.search(r'fuck|shit', text, re.I) and all(a['t1'] <= b['t0'] + .001 for a, b in zip(subs, subs[1:])) and all(s['t1'] - s['t0'] > .4 for s in subs)
    assert D.shots(d)[0]['t0'] == d['from'] and 3 <= W[0][1] - d['from'] <= 5 and 18 <= d['to'] - d['from'] <= 26        # nothing is said before the first line


@pytest.mark.parametrize('name', NAMES)
def test_a_script_asks_only_for_what_the_page_can_do(name):
    d = D.load(name); S = D.shots(d); assert all(a['t1'] == b['t0'] and a['t1'] - a['t0'] > .4 for a, b in zip(S, S[1:])) and S[-1]['t1'] == d['to']
    kinds = {n: {k for p in ps for k in p} for n, ps in d['sets'].items()}; assert set().union(*kinds.values()) <= PIECES
    here = {n: {o.get('name') for p in ps for o in p.values()} for n, ps in d['sets'].items()}; assert set(d['says'].values()) <= set(d['cast'])
    def words(v):                                                    # a word where a number should be is a black frame
        if isinstance(v, dict): return [w for x in v.values() for w in words(x)]
        return [w for x in v for w in words(x)] if isinstance(v, list) else [v] if isinstance(v, str) else []
    for s in S:
        assert set(s.get('hide') or []) <= here[s['set']] and set(s.get('props') or {}) <= here[s['set']] and set(s['act']) <= set(d['cast'])
        assert not words(s['cam']['from']) + words(s['cam']['to']) + words(s['cam']['fov'])
        for a in s['act'].values():
            assert set(values(a.get('mood', 'plain'))) <= MOODS and set(values(a.get('pose', 'stand'))) <= POSES
            assert not words({k: v for k, v in a.items() if k not in ('mood', 'pose', 'lhand', 'rhand')}) and {x for k in ('lhand', 'rhand') for x in values(a.get(k, 'fist'))} <= {'fist', 'open', 'point'}


def test_a_signed_number_without_its_zero_is_a_number():
    c = D.load('door')['shots'][4]['cam']['from']; assert all(isinstance(x, float) for x in c) and min(c) < 0


def test_the_mouth_sings_when_he_does():
    np = pytest.importorskip('numpy'); d = D.load('door'); W = LY.words(SONG(d), d['verse'][0], d['verse'][1] + .3); m = np.array(D.mouths(d, W, SONG(d))['red'])[:, 0]; f = lambda t: int((t - d['from']) * D.FPS)
    assert m[:f(86.5)].max() == 0 and m[f(99.6):].max() == 0 and m[f(86.7):f(98.4)].max() > .7 and (m[f(86.7):f(98.4)] > .15).mean() > .5
    assert D.shapes('beer')[0][1][0] == 0 and D.shapes('more')[0][1][0] == 0                             # lips meet on b and m


def test_no_borrowed_names():
    for n in NAMES: assert not re.search(r'roblox|minecraft|lego', _rd('studio', 'dialogue', n + '.yaml') + PAGE, re.I)
