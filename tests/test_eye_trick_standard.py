"""eye.trick.lab's two formats at the niche's standard (2026-12-19): hue asks for ~4.4 s, holds a proof bar ~3 s and ends
on one sentence, with wording that turns; stare is long (~60 s) two times in three, always instrumental, at most ~1 in 5
of the page's posts. The renderers need numpy/cv2/PIL (studio/requirements.txt), so those tests skip in the light job."""
import ast, importlib, os, sys

import pytest
import yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDIO = os.path.join(REPO, 'studio')
SONG = os.path.join(STUDIO, 'songs', 'suspended')



def _rd(p):
    with open(p, encoding='utf-8') as f:
        return f.read()

def targets():
    cfg = yaml.safe_load(_rd(os.path.join(STUDIO, 'nightly.yaml')))
    return [t for t in cfg['targets'] if t.get('campaign') == 'stare_lab']


def nightly_defs(*names):
    """The named top-level definitions of studio/nightly.py (a script: it cannot be imported)."""
    tree = ast.parse(_rd(os.path.join(STUDIO, 'nightly.py'))); ns = {}
    for node in tree.body:
        got = [t.id for t in getattr(node, 'targets', []) if isinstance(t, ast.Name)] + [getattr(node, 'name', None)]
        if any(n in names for n in got): exec(compile(ast.Module([node], []), 'nightly.py', 'exec'), ns)
    return ns


def test_stare_is_at_most_one_in_five_and_its_join_fits_the_long_form():
    per = {t['style']: t.get('per_night', 0) for t in targets()}
    # 2026-12-21: 1 in 3 (was 1 in 5, the 12-18 Muse note written while the old stare lost): the rebuilt stare did
    # ~1,464 median since 12-15 against hue's 162, so it takes 2 of 6
    assert per['stare'] * 3 <= sum(per.values()), per
    cfg = yaml.safe_load(_rd(os.path.join(REPO, 'campaigns', 'stare_lab', 'config.yaml')))
    q = cfg['selection']['style_quota']
    assert q['stare'] * 3 <= sum(q.values()), q                       # and of the day's posts: 2 of 6
    stare = next(t for t in targets() if t['style'] == 'stare')
    assert stare['join'] >= 64                                        # the long form's 64 s (stare_video.LENGTHS)
    assert cfg['video']['max_duration_sec'] >= 64
    assert 'long' not in (stare.get('retire') or {}).get('length', [])


def test_stare_makes_its_own_sound_and_lines_turn():
    ns = nightly_defs('OWN_SOUND', 'TURNS', 'turn_env', 'OWN_CREDIT')
    assert 'stare' in ns['OWN_SOUND'] and 'stare' in ns['OWN_CREDIT']
    assert ns['turn_env']('hue', 40, 2) == {'CQ_TURN': '42'} and ns['turn_env']('stare', 3, 0) == {'CQ_TURN': '3'}
    assert ns['turn_env']('fluid', 9, 1) == {}
    src = _rd(os.path.join(STUDIO, 'nightly.py'))
    assert "style not in OWN_SOUND: vocal_or_not" in src


def test_no_bank_line_repeats_or_baits():
    bait = ('comment', 'tag a', 'like if', 'follow', 'share this', 'link in bio')
    for rel in ('captions.txt', os.path.join('captions', 'hue.txt')):
        blocks = [b.strip() for b in _rd(os.path.join(REPO, 'campaigns', 'stare_lab', rel)).split('\n---\n') if b.strip()]
        hooks = [b.split('\n')[0].strip().lower() for b in blocks]
        assert len(hooks) == len(set(hooks)), rel
        assert len(hooks) >= 24, (rel, len(hooks))
        for b in blocks:
            assert len(b.split('\n')) == 2 and b.split('\n')[1].startswith('🎧 {name} – @close__quarters #'), b
            assert not any(w in b.lower() for w in bait), b


@pytest.fixture
def studio(monkeypatch):
    pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('PIL'); pytest.importorskip('soundfile')
    monkeypatch.syspath_prepend(STUDIO); monkeypatch.syspath_prepend(os.path.join(STUDIO, 'mathviz'))
    monkeypatch.delenv('CQ_KNOBS', raising=False); monkeypatch.delenv('CQ_TURN', raising=False)
    import knobs
    importlib.reload(knobs)
    return knobs


def test_hue_wording_turns_and_never_meets_itself_soon(studio):
    hue = importlib.reload(importlib.import_module('hue_video'))
    for kind, bank in hue.ASKS.items():
        assert len(bank) >= 8 and len(set(bank)) == len(bank), kind
        asks = [hue.lines_for(kind, t, 'blue')[0] for t in range(len(bank))]
        assert len(set(asks)) == len(bank)                              # every wording out once before one returns
        pairs = [hue.lines_for(kind, t, 'blue') for t in range(len(bank) * 3)]
        assert len(set(pairs)) == len(pairs)                            # and not with the same payoff for a long while
        assert all(len(line) <= 24 for a in bank for line in a.split('\n')), kind     # two lines that fit at 70 px
    assert len(set(hue.PAYOFFS)) == len(hue.PAYOFFS) >= 12
    assert all(len(line) <= 26 for p in hue.PAYOFFS for line in p.split('\n'))
    text = ' '.join(a for b in hue.ASKS.values() for a in b) + ' '.join(hue.PAYOFFS)
    assert 'comment' not in text and 'follow' not in text


def test_hue_timeline_question_proof_payoff(studio, monkeypatch):
    monkeypatch.setenv('CQ_KNOBS', '{"kind": "munker", "set": "om_teal", "stripe": "14", "grid": "four", "shape": "square"}')
    monkeypatch.setenv('CQ_TURN', '0')
    K = importlib.reload(studio); hue = importlib.reload(importlib.import_module('hue_video'))
    v = hue.Video(SONG, 5, 40.0, 60.0); F = hue.FPS
    assert 4.4 <= v.t_pick[0] / F <= 5.0                               # the question alone
    assert 3.0 <= (v.t_back[0] - v.t_slide[1]) / F <= 3.6              # the proof bar whole and held
    assert 8.0 <= v.t_back[0] / F <= 9.6 and 10.0 <= v.n / F <= 12.6   # the payoff sentence, then the loop
    assert v.ask == hue.ASKS['munker'][0] and v.payoff == hue.PAYOFFS[0]
    rec = K.record()
    assert rec['knobs']['voice'] == 'off' and rec['weights']['voice'] == {'off': 1.0, 'on': 0.0}
    assert rec['knobs']['stripe'] == '14' and rec['knobs']['grid'] == 'four' and rec['knobs']['shape'] == 'square'
    # the proof: both marked pixels read the same off the held frame, and the two patches are that colour
    f = v.frame((v.t_slide[1] + v.t_back[0]) // 2)
    (x0, y0), (x1, y1) = [(x, y + hue.PY0) for x, y in v.ill.points()]
    assert tuple(f[y0, x0]) == tuple(f[y1, x1]) == (0, 226, 160)
    assert tuple(f[hue.BAR_Y, 540 - 60]) == tuple(f[hue.BAR_Y, 540 + 60]) == tuple(f[hue.BAR_Y, 540]) == (0, 226, 160)
    # with the stripes back the two targets differ on screen (that is the illusion) although their own pixels do not
    q = v.frame(30)
    assert tuple(q[y0, x0]) == tuple(q[y1, x1]) == (0, 226, 160)
    assert tuple(q[y0 - v.ill.w, x0]) != tuple(q[y1 - v.ill.w, x1])


def test_stare_lengths_window_and_lines(studio, monkeypatch):
    st = importlib.reload(importlib.import_module('stare_video'))
    assert st.plan_window('long', 40.0, 160.0) == ('long', 40.0, 104.0)
    assert st.plan_window('long', 140.0, 160.0) == ('long', 96.0, 160.0)          # too near the end: taken from earlier
    assert st.plan_window('long', 10.0, 40.0)[0] == 'short'                        # no minute in the song
    assert st.plan_window('short', 40.0, 160.0) == ('short', 40.0, 55.5)
    assert len(st.LINES) >= 6 and not any('stare long enough' in l for l in st.LINES)
    assert all(len(row) <= 30 for l in st.LINES + st.PAYOFF['colour'] + st.PAYOFF['spiral'] for row in l.split('\n'))
    monkeypatch.setenv('CQ_KNOBS', '{"kind": "colour", "length": "long"}'); monkeypatch.setenv('CQ_TURN', '1')
    K = importlib.reload(studio); st = importlib.reload(importlib.import_module('stare_video'))
    v = st.Video(SONG, 5, 40.0, 60.0); F = st.FPS
    assert 50.0 <= v.switch / F <= 54.0 and 59.0 <= v.n / F <= 63.5               # ~60 s, the switch on a beat
    assert v.line == st.LINES[1] % (('dot',) * st.LINES[1].count('%s')) and v.payoff == st.PAYOFF['colour'][1]
    rec = K.record()
    assert rec['knobs']['length'] == 'long' and rec['weights']['length'] == {'long': 1.0, 'short': 1.0}
    assert 'hold' not in rec['knobs']
    monkeypatch.setenv('CQ_KNOBS', '{"kind": "colour", "length": "short"}')
    K = importlib.reload(studio); st = importlib.reload(importlib.import_module('stare_video'))
    v = st.Video(SONG, 5, 40.0, 60.0)
    assert 8.5 <= v.switch / F <= 10.5 and 13.0 <= v.n / F <= 15.1
