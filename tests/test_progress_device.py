"""2026-12-19, the reference standard on the network's two biggest pages.

digital.petri.dish (studio/satisfy_video.py, groove): a question and a MEASURED counter from frame one, an end on the
finished dish held 2 s, a `length` knob (short 12-14 s, long 35-45 s). rotation.illusions (studio/illusion_video.py,
walker): a question at 0 s, a flip on a beat 4-5 s in, a closing line, 12-17 s. The on-screen lines come from banks
that do not repeat inside 60 days (studio/linebank.py); the captions from banks of their own.
"""
import datetime, importlib, os, random, re, sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio')); sys.path.insert(0, os.path.join(REPO, 'studio', 'mathviz'))
BAIT = re.compile(r"comment|tag |tag a|follow|like if|wait for|watch till|share|save this|link in|guess in", re.I)
SONG = os.path.join(REPO, 'studio', 'songs', 'talk')


# ------------------------------------------------------------------------------------------------ the banks (no heavy deps)

def _rd(p):
    with open(p, encoding='utf-8') as f:
        return f.read()

def test_a_line_is_not_shown_twice_inside_sixty_days():
    import linebank
    today = datetime.date(2026, 12, 19); bank = ['a', 'b', 'c', 'd']
    rec = {'nightly': [{'date': '2026-12-18', 'plan': {'question': 'a'}}, {'date': '2026-11-01', 'plan': {'question': 'b'}},
                       {'date': '2026-10-01', 'plan': {'question': 'c'}}, {'date': '2026-12-01', 'plan': {'line': 'd'}}]}
    got = {linebank.fresh(bank, 'x', 'question', random.Random(k), today=today, recipes=rec) for k in range(60)}
    assert got == {'c', 'd'}                                   # a (yesterday) and b (48 days ago) rest; c is 79 days old, d never a question
    rec['nightly'] += [{'date': '2026-12-10', 'plan': {'question': 'c'}}, {'date': '2026-12-11', 'plan': {'question': 'd'}}]
    got = {linebank.fresh(bank, 'x', 'question', random.Random(k), today=today, recipes=rec) for k in range(60)}
    assert got == {'b'}                                        # all four inside the window: the one shown longest ago


def test_the_question_bank_is_big_enough_short_and_asks_nothing_of_the_viewer():
    import linebank
    bank = linebank.load(os.path.join(REPO, 'campaigns', 'petri_dish', 'progress_questions.txt'))
    every = bank['*']
    assert len(set(every)) == len(every) >= 12                 # at least 12 that fit any disturbance
    for key in ('scoop', 'swirl', 'pour'): assert len(bank[key]) >= 3
    lines = [l for ls in bank.values() for l in ls]
    assert len(set(lines)) == len(lines)
    for line in lines:
        assert line.endswith('?') and len(line) <= 34 and not BAIT.search(line), line


def test_the_walker_bank_has_twelve_pairs_that_ask_nothing_of_the_viewer():
    import linebank
    pairs = linebank.load(os.path.join(REPO, 'campaigns', 'illusions', 'walker_lines.txt'))['*']
    assert len(set(pairs)) == len(pairs) >= 12
    qs = set()
    for p in pairs:
        q, _, c = p.partition('|')
        assert q.strip().endswith('?') and c.strip() and not BAIT.search(p), p
        for part in (q, c):
            assert len(part.strip().split(' / ')) <= 2 and all(len(x) <= 26 for x in part.strip().split(' / ')), p
        qs.add(q.strip())
    assert len(qs) == len(pairs)                               # twelve different questions, not one asked twelve times


@pytest.mark.parametrize('path, tag', [('campaigns/petri_dish/captions/satisfy-counter.txt', '#satisfying'),
                                       ('campaigns/illusions/captions/illusion-walker.txt', '#opticalillusion')])
def test_the_new_caption_banks_keep_the_two_line_format(path, tag):
    blocks = [b.strip() for b in _rd(os.path.join(REPO, path)).split('\n---\n')]
    assert len(blocks) >= 15
    hooks = []
    for b in blocks:
        hook, credit = b.split('\n')
        assert credit.startswith('🎧 {name} – @close__quarters #') and tag in credit
        assert not BAIT.search(hook) and '?' not in hook, hook
        hooks.append(hook)
    assert len(set(hooks)) == len(hooks)


def test_captions_about_the_counter_only_go_to_videos_that_have_one():
    src = _rd(os.path.join(REPO, 'src', 'cli.py'))
    m = re.search(r'^BANK_KNOBS = \(([^)]*)\)', src, re.M)
    knobs = [k.strip().strip('"') for k in m.group(1).split(',')]
    assert knobs.index('progress') < knobs.index('scene') and 'kind' in knobs
    groove = _rd(os.path.join(REPO, 'campaigns', 'petri_dish', 'captions', 'satisfy-groove.txt'))
    assert 'counter' not in groove and 'number' not in groove and 'percentage' not in groove


# ------------------------------------------------------------------------------------------------ the dish
class Stub:
    """What a groove reads off its Video."""
    def __init__(self, SV, length, spb=0.49):
        seconds = SV.LENGTHS[length][1]
        self.spb = spb; self.n = int(seconds * SV.FPS); self.progress = 'counter'; self.length = length
        self.beat_frames = [i * spb * SV.FPS for i in range(int(seconds / spb))]
        self.kicks = self.beat_frames[::2]; self.light = None
        self.kick = [0.0] * self.n; self.bass = [0.5] * self.n


def groove(monkeypatch, disturb, length):
    np = pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("numba")
    monkeypatch.setenv('CQ_KNOBS', '{"disturb": "%s", "material": "foam", "bar": "comb"}' % disturb)
    import knobs; importlib.reload(knobs)
    import satisfy_video as SV
    SV = importlib.reload(SV)
    v = Stub(SV, length)
    return np, SV, v, SV.Groove(v, random.Random(5))


@pytest.mark.parametrize('disturb, length', [('scoop', 'short'), ('swirl', 'short'), ('pour', 'short'), ('scoop', 'long'), ('stamp', 'short'), ('poke', 'short')])
def test_the_counter_is_measured_falls_once_climbs_to_100_and_the_dish_is_held(monkeypatch, disturb, length):
    np, SV, v, g = groove(monkeypatch, disturb, length)
    lo, hi = SV.LENGTHS[length]; T = v.n / SV.FPS
    assert lo <= T <= hi
    assert abs(T / (4 * v.spb) - round(T / (4 * v.spb))) < 0.02            # whole bars
    p = g.pct
    assert len(p) == v.n and p[0] == 100                                   # readable from frame one: intact
    assert g.peak <= 3.2 * SV.FPS and p[g.peak] == 0                       # the tool has done its worst inside ~3 s
    assert (np.diff(p[g.peak:]) >= 0).all()                                # then it only climbs
    assert g.full_at is not None and g.full_at / SV.FPS <= g.t_stop        # 100% before the hold starts
    assert p[-1] == 100 and g.left < 0.005
    half = p[g.peak + (g.full_at - g.peak) // 2]
    assert 25 <= half <= 75                                                # spread over the clip, not done in one pass
    # the hold: the last HOLD seconds the dish does not turn, and before that it does
    assert g.phi(T) == g.phi(g.t_stop) and T - g.t_stop == pytest.approx(SV.HOLD)
    assert g.phi(g.t_slow) - g.phi(g.t_slow - 1.0) == pytest.approx(g.omega)
    # measured, not drawn: stepping the real simulation to the end leaves the comb's own profile
    g.step_to(v.n - 1)
    assert np.abs(g.h - g.prof2).max() < 1.0                               # under a pixel, whatever pattern the comb leaves
    assert g.tool_at(T - 0.5)[0] is None                                   # no tool comes back in during the hold


def test_the_device_takes_the_top_line_and_the_opener_off_and_is_recorded(monkeypatch):
    pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("numba"); pytest.importorskip("soundfile")
    if not os.path.exists(os.path.join(SONG, 'master.ogg')): pytest.skip('song audio not in this checkout')
    monkeypatch.setenv('CQ_KNOBS', '{"scene": "groove", "progress": "counter", "length": "short"}')
    import knobs; importlib.reload(knobs)
    import satisfy_video as SV
    SV = importlib.reload(SV)
    v = SV.Video(SONG, 5, 40.0, 60.0)
    rec = SV.K.record()['knobs']
    assert rec['progress'] == 'counter' and rec['length'] == 'short' and 'line' not in rec and 'opener' not in rec
    assert v.opener is None and v.says == '' and v.question.endswith('?')
    assert 12.0 <= v.n / SV.FPS <= 14.0
    assert v.f_q.getlength(v.question) <= 1000 and v.q_size >= 52          # one line inside the safe width
    assert SV.Q_LINE_Y >= 250 and SV.Q_LAB_Y + 20 < 1476 - 14              # question, counter, label, then the credit: nothing overlaps
    assert SV.Q_DISH_TOP + int(SV.S * SV.DISH_K) < SV.Q_NUM_Y - 50
    weights = SV.K.record()['weights']
    assert weights['length'] == {'short': 2.0, 'long': 1.0}
    # the control is the old loop, untouched
    monkeypatch.setenv('CQ_KNOBS', '{"scene": "groove", "progress": "none"}')
    importlib.reload(knobs); SV = importlib.reload(SV)
    v = SV.Video(SONG, 5, 40.0, 60.0)
    assert 'length' not in SV.K.record()['knobs'] and v.question == '' and not v.scene.counter


# ------------------------------------------------------------------------------------------------ the walker
@pytest.mark.parametrize('flipto', ['away', 'both', 'towards'])
def test_the_walker_asks_flips_on_a_beat_and_closes(monkeypatch, flipto):
    np = pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("PIL")
    if not os.path.exists(os.path.join(SONG, 'master.ogg')): pytest.skip('song audio not in this checkout')
    monkeypatch.setenv('CQ_KNOBS', '{"kind": "walker", "flipto": "%s"}' % flipto)
    import knobs; importlib.reload(knobs)
    import illusion_video as iv
    iv = importlib.reload(iv)
    for t0, t1 in ((23.0, 38.0), (40.0, 47.0), (60.0, 90.0)):               # whatever stretch nightly hands it
        v = iv.Video(SONG, 5, t0, t1)
        T = v.n / iv.FPS; a, b, c = v.marks
        assert 12.0 <= T <= 17.0
        assert abs(v.n - round(v.n / v.turn) * v.turn) <= 0.5               # whole strides: it still loops
        assert 4.0 * iv.FPS <= a <= 5.0 * iv.FPS                            # the flip, 4-5 s in ...
        beats = [(t0 + f / iv.FPS) for f in (a, b, c)]
        import beat as audio
        grid = [f for _, f in audio.load('talk', v.t0, v.t1)['beats']]
        for m in (a, b, c): assert min(abs(m - f) for f in grid) <= 1       # ... on a beat of the song, as are the others
        assert v.cue(0) == 0 and v.cue(a - 2) == 0                          # the question: nothing says which way
        assert abs(v.cue(a + 4)) == 1.0                                     # the flip snaps on within 4 frames
        assert v.cue(c) == 0 and v.cue(v.n - 1) == 0                        # the closer: the hint is gone
        q, flip, close = v.says(0), v.says(a + 5), v.says(c + 5)
        assert q.replace('\n', ' ').endswith('?') and flip in iv.FLIP_LINES.values() and len({q, flip, close}) == 3
        assert v.says(a - 1) == q and v.says(v.n - 20) == close
        if flipto == 'both':
            assert v.cue(a + 6) == -1.0 and v.cue(b + 6) == 1.0 and v.says(b + 5) != flip
        else:
            assert v.cue(a + 6) == v.cue(b + 6) == (-1.0 if flipto == 'away' else 1.0) and v.says(b + 5) == flip
        assert 2.4 <= T - c / iv.FPS <= 4.4                                 # the closer has ~3 s
    rec = iv.K.record()['knobs']
    assert rec['flipto'] == flipto and 'phase' not in rec
