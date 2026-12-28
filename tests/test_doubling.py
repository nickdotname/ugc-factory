"""The `doubling` style (studio/doubling_video.py): wired, live, captioned, and every number on the screen true."""
import importlib, os, re, sys
import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ('studio', os.path.join('studio', 'mathviz'), os.path.join('studio', 'doubling')): sys.path.insert(0, os.path.join(REPO, p))
import questions as Q


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as fh: return fh.read()


def _mod(name):
    for m in ('numpy', 'cv2', 'PIL', 'librosa', 'numba'): pytest.importorskip(m)
    return importlib.import_module(name)


def test_wired_paused_and_captioned():
    assert "VISUAL['doubling'] = 'doubling_video.py'" in _rd('studio', 'nightly.py') and "doubling='question'" in _rd('studio', 'nightly.py')
    mine = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == 'doubling']
    assert len(mine) == 1 and mine[0]['campaign'] == 'toon_edits' and not mine[0].get('paused')
    for name in ['doubling'] + ['doubling-' + q for q in Q.BUILT]:
        blocks = _rd('campaigns', 'toon_edits', 'captions', name + '.txt').strip().split('\n---\n'); assert len(blocks) >= 5
        for b in blocks:
            hook, credit = b.strip().split('\n'); assert '?' not in hook and not re.search(r'comment|tag |like if|follow', hook) and credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')
    assert yaml.safe_load(_rd('campaigns', 'toon_edits', 'keywords.yaml'))['doubling']


@pytest.mark.parametrize('name', sorted(Q.QUESTIONS))
def test_the_hopeless_side_is_behind_until_the_very_last_step(name):
    q = Q.QUESTIONS[name]; n = q['steps']
    assert all(q['b'](k) < q['a'](k) for k in range(1, n)) and q['b'](n) >= q['a'](n)
    assert (q['b'](n) == q['a'](n)) == (name == 'pond')                                              # one of them is a dead heat


def test_the_numbers_said_out_loud():
    q = Q.QUESTIONS; assert len(q) >= 6
    assert (q['sand']['b'](20), q['sand']['a'](20), q['sand']['b'](19)) == (1048576, 1000000, 524288)
    assert (q['blocks']['b'](12), q['blocks']['a'](12), q['blocks']['a'](11), q['blocks']['b'](11)) == (531441, 409600, 204800, 177147)
    assert (q['penny']['b'](27), q['penny']['b'](28)) == (67108864, 134217728) and round(q['dominoes']['b'](28) / 1e6) == 426


def test_every_block_is_there():
    B = _mod('blocks')
    for k in range(B.Blocks.STEPS + B.Blocks.AFTER + 1):
        for s in 'ab': d = B.size(s, k); assert d[0] * d[1] * d[2] == Q.QUESTIONS['blocks'][s](k)
    assert B.size('a', 12) == (80, 80, 64) and B.size('b', 12) == (81, 81, 81)
    import numpy as np
    for s in 'ab':                                                        # a copy turned over its edge comes down exactly where the next solid needs it, and nothing standing ever moves
        for k in range(14):
            (l0, h0), (l1, h1) = B.place(s, k), B.place(s, k + 1); assert (l1 <= l0).all() and (h1 >= h0).all() and tuple(h1 - l1) == B.size(s, k + 1)
            ax = 'xyz'.index(B.WAY[s][k])
            if ax < 2:
                for sg in ([-1, 1] if s == 'b' and ax == 1 else [1] if s == 'b' else [-1 if l1[ax] < l0[ax] else 1]):
                    c, E = B.turned(l0, h0, ax, sg, 1.0); o = (l0 + h0) / 2; o[ax] += sg * (h0 - l0)[ax]; assert np.allclose(c, o) and np.allclose(abs(E), np.eye(3))


@pytest.mark.parametrize('name', ['sand', 'blocks', 'penny'])
def test_the_eye_flies_and_never_goes_through_anything(name, monkeypatch):
    np = pytest.importorskip('numpy'); M = _mod(name); cls = getattr(M, name.capitalize())
    if name == 'sand':
        class Flat:                                                       # the shape of a heap without its nine million grains
            def __init__(self, n, seed): self.n = 4
            def top(self, n): return float(M.G.radius(max(1, n))) * M.G.SLOPE
        monkeypatch.setattr(M.G, 'Heap', Flat)
    for slug, seed in (('full-ride', 3), ('talk', 4), ('prologue', 5)):
        v = cls(os.path.join(REPO, 'studio', 'songs', slug), seed, 10, 60); at = np.array([v.eye(i)[0] for i in range(v.n)]); assert v.n / 30 < 34 and at[:, 2].min() > 0
        size = v.cam[:, 3]; move = np.linalg.norm(at[15:] - at[:-15], axis=1) / size[15:]; assert (move > .02).mean() > .95, (slug, (move > .02).mean())          # in every half second it has gone somewhere
        for i in range(0, v.n, 3):
            if name == 'sand':
                for j in (0, 1): assert at[i][2] > M.G.SLOPE * (v.foot(j, i) + 3 - np.hypot(at[i][0] - M.X[j], at[i][1])), (slug, i)
            if name == 'blocks':
                for s in 'ab':
                    for c, A, h, _ in v.pieces(s, i): assert not (np.abs(A @ (at[i] - c)) < h + .5).all(), (slug, i)


def test_every_grain_is_there_and_lands_once():
    np = pytest.importorskip('numpy')
    G = _mod('grains'); h = G.Heap(5000, 1); c = [2 ** k for k in range(13)]
    assert len(h.p) == 5000 and (np.diff(h.s) >= 0).all() and h.p[:, 2].min() >= .5
    p = G.Pour(h, c, [10 + 20 * k for k in range(12)], [8.0] * 12, [5.0] * 12); got = [p.landed(i) for i in range(260)]
    assert got[0] == 1 and got[-1] == 4096 and (np.diff(got) >= 0).all()
    for k in range(12): assert p.landed(10 + 20 * k - 1) == c[k] and p.landed(10 + 20 * k + 8) == c[k + 1]          # a step's count is exact before the next one
    x, ids = p.grains(259, 60, 9); assert len(set(ids.tolist())) == len(ids)                                         # nobody is drawn twice
    assert abs(float(G.radius(8000)) / float(G.radius(1000)) - 2) < 1e-6                                              # eight times the grains, twice as wide


@pytest.mark.parametrize('name', Q.BUILT)
def test_the_win_lands_on_a_bar_line_of_the_song(name):
    import json
    R = _mod('race'); A = importlib.import_module('beat')
    class Plan(R.Race):
        def plan(self, r): pass
    cls = getattr(importlib.import_module(name), name.capitalize()); Plan.STEPS, Plan.AFTER, Plan.TAIL_BEATS, Plan.LEAD, Plan.HALF = cls.STEPS, cls.AFTER, cls.TAIL_BEATS, cls.LEAD, cls.HALF
    for slug in ('full-ride', 'talk', 'prologue'):
        d = os.path.join(REPO, 'studio', 'songs', slug); v = Plan(d, 3, 10, 60); song = json.loads(_rd('studio', 'songs', slug, 'song.json')); b = A.beat_of_time(song, v.t0 + v.at[cls.STEPS - 1] / R.FPS)
        assert abs(b - round(b)) < 1e-3 and round(b) % 4 == 0 and cls.STEPS == Q.QUESTIONS[name]['steps'] and v.n / R.FPS < 34 and v.gap[1] - v.gap[0] < .6, (slug, b, v.n)


def test_new_questions_wait_for_a_yes():
    t = next(t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == 'doubling')
    assert set((t.get('retire') or {}).get('question', [])) == set(Q.HELD) and set(Q.HELD) < set(Q.BUILT)      # held in both places, or in neither
    assert 'weights=[0 if x in HELD' in _rd('studio', 'doubling_video.py')


def _drawn(tmp_path, seed, **env):
    """What doubling_video.py would draw for a seed: (module, knobs recorded), with the drawing itself left out."""
    import json, subprocess
    code = ("import sys, json, runpy, types; sys.path[:0] = [%r, %r, %r]; m = types.ModuleType('onewait'); got = []; m.main = lambda cls, default: got.append(cls.__module__); sys.modules['onewait'] = m\n"
            "for n in ('sand', 'sand_still', 'blocks', 'blocks_still', 'pond', 'dominoes', 'penny'): t = types.ModuleType(n); [setattr(t, c, type(c, (), {'__module__': n})) for c in ('Sand', 'Blocks', 'Pond', 'Dominoes', 'Penny')]; sys.modules[n] = t\n"
            "import knobs; out = []\n"
            "for s in %r:\n    knobs.MENU.clear(); knobs.CHOSEN.clear(); knobs.WEIGHTS.clear(); sys.argv = ['x', 'song', str(s), 'o.mp4']; runpy.run_path(%r, run_name='__main__'); out.append([got[-1], knobs.record()])\n"
            "print(json.dumps(out))") % (os.path.join(REPO, 'studio', 'mathviz'), os.path.join(REPO, 'studio', 'doubling'), os.path.join(REPO, 'studio'), list(seed), os.path.join(REPO, 'studio', 'doubling_video.py'))
    r = subprocess.run([sys.executable, '-W', 'ignore', '-c', code], capture_output=True, text=True, env=dict({k: v for k, v in os.environ.items() if not k.startswith('CQ_')}, **env)); assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_two_takes_half_and_half_and_one_question(tmp_path):
    import json
    t = next(t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['style'] == 'doubling'); assert t['dice'] == {'take': {'still': 1, 'flying': 1}} and t['per_night'] == 0
    dice = dict(CQ_DICE=json.dumps(t['dice']))                             # as nightly.py sends it: it takes `take` out of the learner's picks and the renderer tosses
    for q in ('sand', 'blocks'):
        got = _drawn(tmp_path, range(1000, 1400), CQ_KNOBS=json.dumps({'question': q}), **dice); still = sum(k['knobs']['take'] == 'still' for _, k in got); assert 160 < still < 240, (q, still)
        for mod, k in got: assert k['knobs']['question'] == q and k['menu']['take'] == ['still', 'flying'] and mod == q + ('_still' if k['knobs']['take'] == 'still' else '')      # the subject is the question, whatever the take
    for q in ('pond', 'dominoes', 'penny'):                                # one take: none on record, so nothing is scored for it
        for mod, k in _drawn(tmp_path, range(1000, 1010), CQ_KNOBS=json.dumps({'question': q}), **dice): assert mod == q and 'take' not in k['knobs'] and 'take' not in k['menu']
    assert _drawn(tmp_path, [1], CQ_KNOBS='{"question": "sand", "take": "still"}')[0][0] == 'sand_still' and _drawn(tmp_path, [1], CQ_KNOBS='{"question": "sand", "take": "flying"}')[0][0] == 'sand'
    assert "SUBJECT.update(doubling='question')" in _rd('studio', 'nightly.py') and "WHAT.update(doubling=['question', 'take', 'look'])" in _rd('scripts', 'dash_data.py')


@pytest.mark.parametrize('q', ['sand', 'blocks'])
def test_both_takes_tell_the_same_story(q):
    a, b = _mod(q), _mod(q + '_still'); C = q.capitalize(); assert set(a.LOOKS) == set(b.LOOKS)
    for k in ('STEPS', 'LEAD', 'HALF'): assert getattr(getattr(a, C), k) == getattr(getattr(b, C), k)
    if q == 'sand': assert (a.A, a.B) == (b.A, b.B) and b.G.__name__ == 'grains_still'
    else: assert all(a.size(s, k) == b.size(s, k) for s in 'ab' for k in range(15))


def test_the_dominoes_are_true_to_size_and_fall_through_nothing():
    import math
    D = _mod('dominoes')
    assert abs(D.HT[28] - 426.1) < .1 and all(abs(b / a - 1.5) < 1e-3 for a, b in zip(D.HT, D.HT[1:])) and D.spell(D.HT[0]) == '5 mm' and D.spell(D.HT[28]) == '426 m'
    for th in (0.0, .3, .8, 1.3):                                         # however far the next one has tipped, this one comes to rest on its back
        a = D.lean(12, th); x, z = D.corner(12, a); h = D.HT[13]; bx, bz = D.FRONT[13] - D.THICK * h * math.cos(th), D.THICK * h * math.sin(th)
        assert abs((x - bx) * math.cos(th) - (z - bz) * math.sin(th)) < 1e-6 * h and 0 < a < 1.5
    r = 1 - (D.FRONT[28] + D.HT[28] * math.sin(math.asin((D.TX - D.SIDE / 2 - D.FRONT[28]) / D.HT[28]))) / (D.TX - D.SIDE / 2); assert abs(r) < 1e-9      # and the last one reaches the tower


@pytest.mark.parametrize('name', ['dominoes', 'pond'])
def test_the_new_questions_plan_on_every_song_without_drawing(name, monkeypatch):
    import knobs
    M = _mod(name); cls = getattr(M, name.capitalize())
    if name == 'pond': monkeypatch.setattr(M.WT, 'props', lambda petals: None)
    for slug in ('full-ride', 'talk'):
        v = cls(os.path.join(REPO, 'studio', 'songs', slug), 3, 10, 60); assert len(v.cam) == v.n > v.land + 60 and v.n / 30 < 32
        if name == 'pond':
            for k in range(17):                                           # after each step exactly its number of pads is open, on both sides
                i = (v.at[k] if k < 16 else v.n) - .6
                assert [int((v.order[s][0] <= i).sum()) for s in (-1, 1)] == [M.Q_['a'](k), M.Q_['b'](k)]
        else: assert v.push < v.tip[1] and v.down < v.n - 20 and all(a < b for a, b in zip(v.tip, v.tip[1:]))
