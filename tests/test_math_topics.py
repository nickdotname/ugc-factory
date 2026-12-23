"""The math style's six-bar bank (2026-12-19): 14 new explainers, one menu (studio/math_topics.py) that the renderer
draws from and nightly reads, a seeded knob of its own per topic, a caption bank per topic, and the page at 3 a night.
The maths each scene puts on screen is asserted inside the scene (it will not import if a claim is false); the
checks here are the same claims again without the renderer's heavy imports."""

import pytest

pytest.importorskip("numpy")              # the studio's own packages (studio/requirements.txt); the posting-core CI job has none
pytest.importorskip("yaml")

import ast, importlib, math, os, random, re, sys
from fractions import Fraction

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDIO = os.path.join(REPO, 'studio')
sys.path.insert(0, STUDIO)
import math_topics as MT


def _read(path):
    with open(path, encoding='utf-8') as fh:
        return fh.read()


def _nightly():
    """nightly.py's imports, functions and constants without running the job (as tests/test_nightly.py does)."""
    ns = {'__name__': 'nightly_defs', '__file__': os.path.join(STUDIO, 'nightly.py')}
    for node in ast.parse(_read(os.path.join(STUDIO, 'nightly.py'))).body:
        keep = isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)) or (
            isinstance(node, ast.Assign) and all(isinstance(t, ast.Name) and t.id.isupper() for t in node.targets))
        if not keep: continue
        try: exec(compile(ast.Module([node], []), 'nightly.py', 'exec'), ns)
        except NameError: pass
    return ns


N = _nightly()


def test_the_menu_is_deep_and_every_six_bar_topic_has_a_scene_a_knob_and_captions():
    assert len(MT.SIX_BAR) >= 8 and len(MT.LIVE) >= 12 and MT.TOPICS['derivative'] == 0
    assert set(MT.SIX_BAR) - {'shapes', 'roll'} <= set(MT.LIVE)                   # those two wait at 0 until Dylan has seen a sample
    caps = os.path.join(REPO, 'campaigns', 'toon_edits', 'captions')
    hooks = []
    for t in MT.SIX_BAR:
        src = _read(os.path.join(STUDIO, 'mathviz', t + '.py'))
        assert 'from lab import *' in src and 'hook(c, ST, k, kick' in src        # the question on frame 0
        assert "knob('%s'" % MT.OWN[t] in src                                      # its own seeded, recorded choice
        blocks = [b.strip() for b in _read(os.path.join(caps, 'math-%s.txt' % t)).split('\n---\n')]
        assert len(blocks) >= 4
        for b in blocks:
            lines = b.split('\n')
            assert len(lines) == 2 and lines[1].startswith('🎧 {name} – @close__quarters #'), b
            assert not re.search(r'\b(comment|tag a friend|follow|like|share|subscribe|save this)\b', lines[0].replace('shared birthday', ''), re.I), b
            hooks.append(lines[0])
    assert len(set(hooks)) == len(hooks)


def test_the_renderer_draws_from_the_same_menu_and_six_bar_topics_are_always_24_beats():
    os.environ.pop('CQ_KNOBS', None)
    pytest.importorskip("soundfile")
    M = importlib.import_module('math_video')
    assert M.TOPICS == list(MT.TOPICS) and M.TOPIC_WEIGHTS == [MT.TOPICS[t] for t in M.TOPICS]
    src = _read(os.path.join(STUDIO, 'math_video.py'))
    assert "if topic in MT.SIX_BAR: beats = 24; K.drop('beats')" in src
    import knobs as K
    seen = {K.pick('topic', M.TOPICS, random.Random(s * 7919), weights=M.TOPIC_WEIGHTS) for s in range(600)}
    K.drop('topic')
    assert seen == set(MT.LIVE)                                                    # every live topic comes up; the retired one never


def test_nightly_asks_for_a_topic_before_its_first_render_and_keeps_three_nights_apart():
    old = {'topic': ['integral', 'fourier', 'derivative', 'zeta', 'fold', 'sci8'], 'beats': ['44', '24']}
    menu, odds = N['math_menu'](old, {'topic': {'fourier': 3.0}, 'beats': {'44': 1.0, '24': 2.0}})
    assert set(menu['topic']) == set(MT.TOPICS) - {t for t in ('shapes', 'roll') if not MT.TOPICS[t]} and menu['beats'] == ['44', '24']
    assert odds['topic']['derivative'] == 0 and odds['topic']['ulam'] > 0 and odds['beats'] == {'44': 1.0, '24': 2.0}
    assert N['SUBJECT']['math'] == 'topic'
    L = {'retired': {'knob:topic': ['derivative']}}
    w = N['window_of']({'per_night': 3}, menu, L, 'topic')
    assert w == 9                                                                  # three nights of three, and still 10 topics fresh
    recent, got = [], []
    for night in range(12):                                                        # twelve nights of three: never a topic twice inside nine videos
        tonight = []
        for j in range(3):
            kn = N['freshen']('math', menu, {'topic': 'fourier'}, recent[-w:] + tonight, L, random.Random(night * 10 + j), first=not tonight)
            assert kn is not None and kn['topic'] not in recent[-w:] + tonight and kn['topic'] != 'derivative'
            tonight.append(kn['topic'])
        recent += tonight; got += tonight
    assert len(set(got)) >= 15                                                     # and most of the menu came round in 36 videos


def test_a_topic_comes_back_as_a_different_video():
    menu = {'topic': list(MT.TOPICS), 'start': ['27', '97', '871', '703'], 'terms': ['6']}
    past = [dict(style='math', knobs={'topic': 'collatz', 'start': s}) for s in ('27', '97')] + [dict(style='math', knobs={'topic': 'fold', 'start': '871'})]
    for seed in range(30):
        kn = N['own_fresh'](menu, {'topic': 'collatz', 'start': '97'}, past, {}, random.Random(seed))
        assert kn['start'] in ('871', '703')
    assert N['own_fresh'](menu, {'topic': 'collatz', 'start': '703'}, past, {}, random.Random(1))['start'] == '703'
    assert N['own_fresh'](menu, {'topic': 'basel', 'terms': '6'}, past, {}, random.Random(1)) == {'topic': 'basel', 'terms': '6'}   # one option: left alone
    assert N['own_fresh']({'topic': list(MT.TOPICS)}, {'topic': 'ulam'}, past, {}, random.Random(1)) == {'topic': 'ulam'}           # menu not recorded yet


def test_the_page_makes_and_books_one_a_night_beside_the_3d_one():
    import yaml
    with open(os.path.join(STUDIO, 'nightly.yaml'), encoding='utf-8') as fh:
        t = next(x for x in yaml.safe_load(fh)['targets'] if x.get('campaign') == 'toon_edits' and x.get('style') == 'math')
    with open(os.path.join(REPO, 'campaigns', 'toon_edits', 'config.yaml'), encoding='utf-8') as fh:
        cfg = yaml.safe_load(fh)
    assert t['per_night'] == cfg['selection']['style_quota']['math'] == 1 and cfg['selection']['style_quota']['math3d'] == 1 and cfg['posting']['posts_per_day'] == 3      # 2026-12-22: one of its two slots to blocks
    assert 'derivative' in t['retire']['topic']
    assert len(MT.LIVE) >= 12                                                      # enough that a topic never comes back within days
    from src.cli import BANK_KNOBS
    assert 'topic' in BANK_KNOBS


def test_the_numbers_the_scenes_put_on_screen():
    # odds: the k-th L-shaped border has 2k - 1 dots and n of them make n x n
    assert all(sum(2 * k - 1 for k in range(1, n + 1)) == n * n for n in range(1, 11))
    # pythag: (a + b)² less four triangles is c², for every `legs` option
    for a, b in ((3, 4), (2, 3), (5, 12), (8, 15), (1, 2), (4, 7), (3, 5), (6, 8)):
        assert (a + b) ** 2 - 4 * Fraction(a * b, 2) == a * a + b * b
    # euler: (1 + i theta / n)^n closes on e^(i theta)
    for th in (math.pi, math.pi / 2, 2 * math.pi / 3):
        assert abs((1 + 1j * th / 1000) ** 1000 - complex(math.cos(th), math.sin(th))) < 0.02
    # basel: the partial sums stay under pi²/6 and the tail after n terms is under 1/n
    s = sum(1.0 / n ** 2 for n in range(1, 100001)); goal = math.pi ** 2 / 6
    assert s < goal and goal - s < 1e-5 and abs(goal - 1.644934) < 1e-6
    # nines: 0.99..9 (n nines) + 0.00..1 = 1 exactly
    assert all(Fraction('0.' + '9' * n) + Fraction('0.' + '0' * (n - 1) + '1') == 1 for n in range(1, 12))
    # birthday: 23 is the first room past 50%, 57 the first past 99%
    def chance(n):
        q = 1.0
        for j in range(n): q *= (365 - j) / 365
        return 1 - q
    assert chance(22) < 0.5 < chance(23) and chance(56) < 0.99 < chance(57) and round(100 * chance(23), 1) == 50.7
    # sunflower: the golden angle
    phi = (1 + 5 ** 0.5) / 2
    assert abs(360 / phi ** 2 - 137.5078) < 1e-4
    # collatz: 27 takes 111 steps and peaks at 9,232
    n, steps, peak = 27, 0, 27
    while n != 1: n = n // 2 if n % 2 == 0 else 3 * n + 1; steps += 1; peak = max(peak, n)
    assert (steps, peak) == (111, 9232)
    # galton: the paths to the middle slot
    assert math.comb(12, 6) == 924 and 2 ** 12 == 4096 and math.comb(10, 5) == 252
    # ulam: n² + n + 41 is prime for n = 0..39 and not for 40
    prime = lambda v: v > 1 and all(v % d for d in range(2, int(v ** 0.5) + 1))
    assert all(prime(n * n + n + 41) for n in range(40)) and not prime(40 * 40 + 40 + 41)
    # logistic: the fixed point 1 - 1/r is stable below r = 3 (|2 - r| < 1) and not above
    assert abs(2 - 2.9) < 1 < abs(2 - 3.1)


def test_a_scene_renders_its_question_on_frame_zero(monkeypatch, tmp_path):
    """One six-bar scene end to end (the cheapest): frame 0 carries the hook, the last frame is a picture, and the
    scene's own knob is on the record."""
    pytest.importorskip("cv2"); pytest.importorskip("soundfile"); pytest.importorskip("matplotlib"); pytest.importorskip("PIL")
    if not os.path.exists(os.path.join(STUDIO, 'songs', 'talk', 'stems')): pytest.skip('song stems not checked out')
    for k, v in dict(CQ_MATH_SONG='talk', CQ_MATH_B0='48', CQ_MATH_SEED='5', CQ_MATH_BEATS='24', CQ_KNOBS='{"side": "8"}').items(): monkeypatch.setenv(k, v)
    monkeypatch.setattr(sys, 'argv', ['math_video.py'])
    sys.path.insert(0, os.path.join(STUDIO, 'mathviz'))
    import knobs as K
    monkeypatch.setattr(K, 'FORCED', {'side': '8'})
    sys.modules.pop('odds', None)
    odds = importlib.import_module('odds')
    assert odds.N == 8 and K.record()['knobs']['side'] == '8' and odds.CL.beats == 24 and odds.CL.loop
    a, b = odds.frame(0), odds.frame(odds.CL.n - 20)
    assert a.shape == b.shape == (1920, 1080, 3) and a.dtype.name == 'uint8'
    band = a[1200:1380].astype(int) - odds.BG[1200:1380].astype(int)              # 'a square?' sits here on the cover
    assert (abs(band).max(axis=2) > 60).mean() > 0.02
    import lab
    assert lab.face(lab.FONTS['poppins'], 'z → z² + c') != lab.FONTS['poppins'] or lab.covers(lab.FONTS['poppins'], '→')   # never a missing-glyph box
    for name in ('side', 'topic'): K.drop(name)
