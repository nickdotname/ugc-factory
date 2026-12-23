"""The `doubling` style (studio/doubling_video.py): wired, paused, captioned, and every number on the screen true."""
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
    assert len(mine) == 1 and mine[0]['campaign'] == 'toon_edits' and mine[0]['paused'] is True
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
