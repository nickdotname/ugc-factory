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


def test_not_a_nightly_style():
    """Films are booked by hand: nothing here may be drawn by the nightly run."""
    import yaml
    assert not [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t.get('style') == 'dialogue']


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
        for who, a in s['act'].items():
            assert set(values(a.get('mood', 'plain'))) <= MOODS and set(values(a.get('pose', 'stand'))) <= POSES
            assert not words({k: v for k, v in a.items() if k not in ('mood', 'pose', 'lhand', 'rhand', 'seat', 'only')}) and a.get('seat', who) in d['cast'] and a.get('only', 'arm') == 'arm' and {x for k in ('lhand', 'rhand') for x in values(a.get(k, 'fist'))} <= {'fist', 'open', 'point'}


def test_a_signed_number_without_its_zero_is_a_number():
    c = D.load('door')['shots'][4]['cam']['from']; assert all(isinstance(x, float) for x in c) and min(c) < 0


def test_the_mouth_sings_when_he_does():
    np = pytest.importorskip('numpy'); d = D.load('door'); W = LY.words(SONG(d), d['verse'][0], d['verse'][1] + .3); m = np.array(D.mouths(d, W, SONG(d))['red'])[:, 0]; f = lambda t: int((t - d['from']) * D.FPS)
    assert m[:f(86.5)].max() == 0 and m[f(99.6):].max() == 0 and m[f(86.7):f(98.4)].max() > .7 and (m[f(86.7):f(98.4)] > .15).mean() > .5
    assert D.shapes('beer')[0][1][0] == 0 and D.shapes('more')[0][1][0] == 0                             # lips meet on b and m


def test_the_breakfast():
    np = pytest.importorskip('numpy'); d = D.load('breakfast'); W = LY.words(SONG(d), d['verse'][0], d['verse'][1] + .3); T = D.mouths(d, W, SONG(d)); m = np.array(T['red'])[:, 0] + np.array(T['out'])[:, 0]; f = lambda t: int((t - d['from']) * D.FPS)      # out: the same man in his coat
    assert np.array(T['out'])[f(107.9):f(109.3), 0].max() > .5 and m[:f(96.6)].max() == 0 and m[f(109.8):].max() == 0 and m[f(96.8):f(109)].max() > .7
    # the singer goes on after the confirmed words, and sings before them: only the band may be heard there
    keys = sorted(d['music'].items()); assert [k for _, k in keys] == ['radio', 'full', 'bed', 'radio'] and 96.5 < keys[1][0] < 96.75 and 109.2 < keys[2][0] < 109.39
    S = D.shots(d); red = [s for s in S if s['set'] == 'kitchen' and 'imp' in s['act'] and s['act']['imp'].get('seat')]
    for s in red: assert list(s['act']).index(s['act']['imp']['seat']) < list(s['act']).index('imp')            # who carries it is placed first
    blue = [s['act']['blue'] for s in S if s['t1'] <= 108.7 and 'blue' in s['act']]; assert all(b['gaze'][1] < -.5 for b in blue)            # he does not look up before the turn
    assert d['cast']['out']['scarf'] == d['cast']['imp']['scarf'] == d['cast']['red']['scarf']


def test_every_sound_can_be_drawn():
    np = pytest.importorskip('numpy')
    for n in NAMES: d = D.load(n); y = D.foley(d, int((d['to'] - d['from']) * 48000), 48000, float(d['from'])); assert np.isfinite(y).all() and np.abs(y).max() > .05


def test_no_borrowed_names():
    for n in NAMES: assert not re.search(r'roblox|minecraft|lego', _rd('studio', 'dialogue', n + '.yaml') + PAGE, re.I)


# ---- a told film: spoken lines over the untouched record (roommates, 2026-12-28)
def test_roommates_is_read_and_holds_together():
    d = D.load('roommates'); assert d['draft'] and 'roommates' not in D.scripts()
    _, L = D.reading(d); assert [l['text'] for l in L] == [q['text'] for q in d['spoken']]
    ends = [(l['t'], l['t'] + l['dur']) for l in L]; assert all(a[1] <= b[0] + .05 for a, b in zip(ends, ends[1:])) and ends[-1][1] < d['to']      # nobody talks over anybody
    song = __import__('json').load(open(os.path.join(SONG(d), 'song.json'))); assert min(abs(d['song_from'] + 24 - b) for b in song['beat_times']) < .05 and abs(d['song_from'] + 23.97 - 32.12) < .05      # the door opens on the drop
    at = [s['at'] for s in d['shots']]; assert at == sorted(at) and {s['set'] for s in d['shots']} <= set(d['sets'])
    for s in d['shots']: assert set(s['act']) <= set(d['cast'])
    used = {k for v in d['sets'].values() for q in v for k in q}; assert used <= PIECES, used - PIECES
