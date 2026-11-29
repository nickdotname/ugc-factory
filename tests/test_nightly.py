"""studio/nightly.py: how tonight's knobs are chosen (2026-11-26 learner hygiene).

nightly.py is a script (it parses argv, warms librosa and renders at import), so its definitions are loaded on their
own: every import, function and UPPER_CASE constant at the top level, nothing that runs the job."""

import pytest

pytest.importorskip("numpy")              # the studio's own packages (studio/requirements.txt); the posting-core CI job has none

import ast, os, random, sys

STUDIO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio')


def _read(path, *a, **k):
    """A file's text, closed after (the suite fails on unclosed files)."""
    with open(path, *a, **k) as fh:
        return fh.read()

sys.path.insert(0, STUDIO)


def load():
    src = _read(os.path.join(STUDIO, 'nightly.py'))
    ns = {'__name__': 'nightly_defs', '__file__': os.path.join(STUDIO, 'nightly.py')}
    for node in ast.parse(src).body:
        keep = isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef)) or (
            isinstance(node, ast.Assign) and all(isinstance(t, ast.Name) and t.id.isupper() for t in node.targets))
        if not keep: continue
        try: exec(compile(ast.Module([node], []), 'nightly.py', 'exec'), ns)
        except NameError: pass                       # a constant built from the parsed args or the yaml: not needed here
    return ns


N = load()


def draws(fn, n=400):
    out = {}
    for seed in range(n):
        v = fn(seed); out[v] = out.get(v, 0) + 1
    return out


def test_explore_is_one_in_ten():
    assert N['EXPLORE'] == 0.1


def test_picture_styles_start_from_a_short_cut_until_data_says_otherwise():
    cuts = ['full', 'tight', 'short']
    assert set(N['CUT_PRIOR']) == set(cuts)
    assert N['CUT_PRIOR']['short'][1] > N['CUT_PRIOR']['tight'][1] > N['CUT_PRIOR']['full'][1]
    got = draws(lambda s: N['thompson'](cuts, N['CUT_PRIOR'], random.Random(s)))
    assert got['short'] > got['tight'] > got['full']
    # a style whose own posts say the whole stretch wins overrides the prior: 12 posts at a 0.9 mean score
    data = dict(N['CUT_PRIOR'], full=[12, 11.0, 0.9])
    got = draws(lambda s: N['thompson'](cuts, data, random.Random(s)))
    assert got['full'] > got['short'] + got['tight']


def test_frozen_knobs_are_fixed_on_every_video_and_lapse_by_date():
    frozen = N['frozen_for']('math', {}, today='2026-11-27')
    assert frozen == N['FROZEN']['math'] and 'theme' in frozen
    assert N['frozen_for']('math', {}, today='2026-12-11') == {}                   # the freeze ends on FREEZE_UNTIL
    assert N['frozen_for']('math', {'freeze': {'theme': 'mono', 'chip': 'tag'}}, today='2026-11-27') == dict(frozen, theme='mono', chip='tag')
    assert N['frozen_for']('race', {}, today='2026-11-27') == {}                   # nothing frozen for other styles
    menu = {'theme': ['chalk', 'mono', 'synth'], 'topic': ['zeta', 'fourier'], 'glow': ['0.6', '1.0']}
    frees, topics = 0, set()
    for seed in range(60):
        kn, env, how = N['choose']('math', menu, {}, seed, frozen)
        assert kn['theme'] == 'chalk' and kn['glow'] == '1.0'                     # learned or free alike
        if how == 'free': frees += 1; assert 'topic' not in kn
        else: topics.add(kn['topic'])
    assert frees and topics == {'zeta', 'fourier'}                                # the subject is still the learner's
    kn, _, how = N['choose']('math', menu, {}, 3, None)
    assert how == 'free' or kn['theme'] in menu['theme']                         # without a freeze nothing is pinned


def test_every_frozen_knob_is_one_the_renderer_offers():
    """A frozen value is forced through CQ_KNOBS, which only takes an option on the renderer's own menu."""
    import glob, json
    menus = {}
    for f in glob.glob(os.path.join(os.path.dirname(STUDIO), 'campaigns', '*', 'recipes.json')):
        try: rec = json.loads(_read(f))
        except (OSError, ValueError): continue
        for style, m in (rec.get('menu') or {}).items():
            for knob, opts in m.items(): menus.setdefault(style, {}).setdefault(knob, set()).update(opts)
    for style, knobs in N['FROZEN'].items():
        if style not in menus: continue                                           # not rendered on this checkout
        for knob, value in knobs.items():
            assert value in menus[style].get(knob, ()), (style, knob, value)


def test_short_cut_is_offered_to_picture_and_footage_styles_only():
    """2026-11-26 review: the 6-9 s loop goes to the picture styles and the band's own footage (cutout, lofi); the other
    lyric styles keep full/tight; the WHOLE styles (math, race...) are choreographed in beats and are never cut."""
    cuts = N['cuts_for']
    assert cuts('cutout') == cuts('lofi') == cuts('psy') == ['full', 'tight', 'short']
    assert cuts('band') == cuts('producer') == cuts('type') == ['full', 'tight']
    assert cuts('math') == cuts('race') == ['full']
    # left to chance, a footage style follows CUT_PRIOR (short most); learned, Thompson over the prior does the same
    free = draws(lambda s: N['choose_cut']('cutout', 'free', {}, random.Random(s), s))
    assert set(free) == {'full', 'tight', 'short'} and free['short'] > free['tight'] > free['full']
    learned = draws(lambda s: N['choose_cut']('lofi', 'learned', {}, random.Random(s), s))
    assert learned['short'] > learned['full']
    band = draws(lambda s: N['choose_cut']('band', 'free', {}, random.Random(s), s))
    assert set(band) == {'full', 'tight'} and band['tight'] > band['full']        # TIGHT: three in four
    assert all(N['choose_cut']('math', how, {}, random.Random(s), s) == 'full' for s in range(20) for how in ('free', 'learned'))
    # a retired cut is not chosen on the learned path
    gone = {'retired': {'knob:cut': ['short']}}
    assert 'short' not in draws(lambda s: N['choose_cut']('cutout', 'learned', gone, random.Random(s), s))


def test_cq_band_joins_at_most_twenty_seconds():
    import yaml
    cfg = yaml.safe_load(open(os.path.join(STUDIO, 'nightly.yaml')))
    band = [t for t in cfg['targets'] if t['campaign'] == 'cq_band']
    assert band and all(t.get('join', 0) <= 20 for t in band)


def test_math_offers_a_24_beat_scene_twice_as_often_and_only_where_one_exists():
    """math_video's `beats` knob: 24 (the question on frame 0, the resolve by the end, a loop) 2:1 over 44; a topic with
    no 24-beat choreography keeps 44 and drops the knob from its record (knobs.drop), so it is never scored on it."""
    import importlib
    os.environ.pop('CQ_KNOBS', None)
    import knobs as K
    M = importlib.import_module('math_video')
    assert M.BEAT_MENU == [44, 24] and M.BEAT_WEIGHTS == [1, 2]
    assert {'zeta', 'fourier', 'fold', 'integral', 'sci8', 'sorts', 'paths'} <= M.SHORT_OK and 'derivative' not in M.SHORT_OK
    got = draws(lambda s: K.pick('beats', M.BEAT_MENU, random.Random(s * 104729), weights=M.BEAT_WEIGHTS))
    assert got[24] > got[44] * 1.5
    K.drop('beats'); assert 'beats' not in K.record()['knobs'] and 'beats' not in K.record()['menu']


def test_a_renderers_weights_become_the_learners_starting_odds():
    start, never = N["odds_prior"]({"cloud": 6, "shadow": 5, "group": 2, "cone": 0})
    assert never == ("cone",) and set(start) == {"cloud", "shadow", "group"}
    assert start["cloud"][2] == 0.8 and start["group"][2] < start["shadow"][2] < start["cloud"][2]
    assert N["odds_prior"]({}) == ({}, ()) and N["odds_prior"](None) == ({}, ())


def test_choose_follows_the_renderers_odds_and_never_draws_a_zero():
    menu = {"kind": ["cloud", "shadow", "group", "cone"]}
    odds = {"kind": {"cloud": 6, "shadow": 5, "group": 1, "cone": 0}}
    picks = draws(lambda s: N["choose"]("x", menu, {}, s, odds=odds)[0].get("kind"), 600)
    assert picks.get("cone", 0) == 0 or picks.get("cone", 0) <= picks.get(None, 0)
    assert picks.get("cloud", 0) > picks.get("group", 0)


def test_choose_merges_renderer_odds_hand_prior_and_stats_on_the_same_option():
    # 2026-11-29: ascii's 'clean' layout was in PRIOR and in the renderer's odds, and dict(a, **b, **c) raised
    # "got multiple values for keyword argument 'clean'", killing the whole nightly studio run.
    menu = {'layout': ['code', 'clean', 'split']}
    odds = {'layout': {'code': 1, 'clean': 1, 'split': 1}}
    learned = {'stats': {'knob:layout': {'clean': [1, 2, 0.5]}}}
    for s in range(30):
        kn, _, _ = N['choose']('ascii', menu, learned, s, odds=odds)
        assert kn.get('layout', 'code') in menu['layout']
