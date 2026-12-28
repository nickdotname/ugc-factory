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


def test_a_mix_fixes_the_first_videos_of_the_night():
    """nightly.yaml `mix:` (2026-11-29): earth flights 3 / quakes 1 / satellites 1; illusions cloud or shadow 3 of 5."""
    mix = {'scene': {'flights': 3, 'quakes': 1, 'satellites': 1}}
    got = [N['mix_for'](mix, k, {}, random.Random(k)).get('scene') for k in range(6)]
    assert got == ['flights', 'flights', 'flights', 'quakes', 'satellites', None]
    group = {'kind': {'cloud|shadow': 3}}
    kinds = [N['mix_for'](group, k, {}, random.Random(k)).get('kind') for k in range(5)]
    assert all(x in ('cloud', 'shadow') for x in kinds[:3]) and kinds[3:] == [None, None]
    assert N['mix_for'](None, 0, {}, random.Random(0)) == {}


def test_a_mixed_subject_never_repeats_in_a_night():
    """2026-12-06: tiny_code mixes its subject (program). A group's pick keeps off tonight's programs, and off the
    window's where the group allows; a single named option is still forced as written."""
    mix = {'program': {'seeds|plasma|tiles|metaballs': 3}}
    for seed in range(50):
        tonight = []
        for k in range(3):
            got = N['mix_for'](mix, k, {}, random.Random(seed * 10 + k), 'program', ['plasma'] + tonight, tonight)['program']
            assert got not in tonight and got != 'plasma'
            tonight.append(got)
    # every winner in the window: only tonight's are kept off
    got = N['mix_for'](mix, 1, {}, random.Random(0), 'program', ['seeds', 'plasma', 'tiles', 'metaballs'], ['seeds'])['program']
    assert got != 'seeds'
    # not the subject knob: the old behaviour (illusions mixes kind; its subject is shape)
    assert N['mix_for']({'kind': {'ames': 1}}, 0, {}, random.Random(0), 'shape', ['ames'], ['ames']) == {'kind': 'ames'}


def test_the_real_mixes_name_options_on_the_menu():
    import json, yaml
    cfg = yaml.safe_load(_read(os.path.join(STUDIO, 'nightly.yaml')))
    mixed = [t for t in cfg['targets'] if t.get('mix') and (t['per_night'] or t['style'] == 'earth')]
    assert {(t['campaign'], t['style']) for t in mixed} >= {('earth_data', 'earth'), ('illusions', 'illusion')}
    for t in mixed:
        menus = json.loads(_read(os.path.join(os.path.dirname(STUDIO), 'campaigns', t['campaign'], 'recipes.json')))['menu']
        if t['style'] not in menus: continue                # a new style: its menu is written by its first render (satisfy, 2026-12-02)
        menu = menus[t['style']]
        for knob, counts in t['mix'].items():
            assert sum(counts.values()) <= (t['per_night'] or 1)
            if knob not in menu: continue                   # a new knob: on the menu from its first render (breakdown `mode`, 2026-12-16)
            for opt in counts:
                assert set(str(opt).split('|')) <= set(menu[knob]), (t['campaign'], knob, opt)


def test_a_retired_cut_is_out_even_on_a_free_video():
    learned = {'retired': {'knob:cut': ['full']}}
    for seed in range(200):
        assert N['choose_cut']('producer', 'free', learned, random.Random(seed), seed) == 'tight'
        assert N['choose_cut']('earth', 'free', learned, random.Random(seed), seed) in ('tight', 'short')
        assert N['choose_cut']('earth', 'learned', learned, random.Random(seed), seed) in ('tight', 'short')


def test_every_renderer_that_skips_shown_footage_renders_one_at_a_time():
    """Same-night renders saw nothing of each other (2026-11-29: two glitch videos on the same 3.1 s of a Shuttle
    launch). A style whose renderer reads CQ_USED is rendered serially and the record grows after each video."""
    import glob, re
    readers = set()
    for f in glob.glob(os.path.join(STUDIO, '*_video.py')):
        if re.search(r'^\s*import used\b|_used\.load\(', _read(f), re.M):
            readers.add(os.path.basename(f)[:-len('_video.py')])
    assert readers and readers <= N['SHOWS_FOOTAGE'] | {'vintage'}, readers - N['SHOWS_FOOTAGE']
    src = _read(os.path.join(STUDIO, 'nightly.py'))
    assert "_used.write(past_shown + rec.get('nightly', []) + tonight_used, used_path)" in src


def test_one_target_crashing_does_not_stop_the_rest():
    """2026-11-29: ascii's knob set-up raised and every target after it (stare_lab's hue among them) made nothing."""
    tree = ast.parse(_read(os.path.join(STUDIO, 'nightly.py')))
    loops = [n for n in tree.body if isinstance(n, ast.For) and ast.unparse(n.iter) == "cfg['targets']"]
    assert len(loops) == 1 and isinstance(loops[0].body[0], ast.Try)
    assert 'run_target' in {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}


def test_the_fact_reel_drug_filter_reads_the_subject():
    import json, glob, re
    src = _read(os.path.join(STUDIO, 'post_factreel.py'))
    ns = {'re': re}
    exec(src[src.index('DRUGS = re.compile'):src.index('def drug_spec')], ns)
    hit = lambda sp, slug='': bool(ns['DRUGS'].search(ns['drug_text'](sp, slug)))
    assert hit({'headline': 'The CIA secretly dosed Americans with LSD', 'slides': []})
    assert hit({'headline': 'A professor broke out of prison', 'slides': [], 'reel_hook': 'the acid professor'})
    assert hit({'headline': 'Harvard ran an experiment in a church', 'slides': [['', 'students took psilocybin']]})
    assert hit({'headline': 'x', 'slides': []}, 'magic-mushrooms-church')
    assert not hit({'headline': 'A code outside CIA headquarters went unsolved', 'slides': [], 'caption': 'x\n#psychedelic'})
    assert not hit({'headline': 'In 1958 the US studied a mushroom cloud on the moon', 'slides': []})
    by_slug = {}
    for f in glob.glob(os.path.join(STUDIO, 'carousels', '**', '*.json'), recursive=True):
        if os.path.basename(f) in ('posted.json', 'reeled.json'): continue
        sp = json.loads(_read(f)); by_slug[sp['slug']] = hit(sp, sp['slug'])
    for slug in ('mkultra', 'leary-escape', 'bicycle-day', 'good-friday', 'concord-prison', 'huxley', 'midnight-climax'):
        assert by_slug[slug], slug
    for slug in ('kryptos', 'acoustic-kitty', 'project-azorian', 'stargate', 'project-a119'):
        assert not by_slug[slug], slug


# 2026-11-29: ascii.terminal.dreams got two court videos from one night. freshen asked the third video for
# 'fireworks' (still on recipes.json's ever-growing menu, dropped by the renderer on 11-24), knobs.pick ignored the
# unknown value and drew its own scene, court, which the second video had already been given.
NIGHT_1129 = {
    'menu': {'ascii': {'scene': ['planet', 'boulder', 'jelly', 'aurora', 'daisies', 'galaxy', 'fireworks', 'goldfish',
                                 'bridge', 'court', 'hoops', 'subway', 'wild'], 'layout': ['code', 'clean']}},
    'odds': {'ascii': {'scene': {'planet': 0.0, 'boulder': 1.0, 'jelly': 1.0, 'aurora': 0.0, 'daisies': 0.0, 'galaxy': 4.0,
                                 'goldfish': 1.0, 'wild': 2.0, 'bridge': 4.0, 'court': 5.0, 'hoops': 2.0, 'subway': 4.0}}},
}


def test_the_menu_is_what_the_renderer_offers_now():
    menu = N['offered'](NIGHT_1129, 'ascii')
    assert 'fireworks' not in menu['scene'] and 'court' in menu['scene']
    assert menu['layout'] == ['code', 'clean']                                 # a knob without odds keeps its menu
    rec = dict(NIGHT_1129, offers={'ascii': {'scene': ['galaxy', 'court'], 'layout': ['code']}})
    assert N['offered'](rec, 'ascii') == {'scene': ['galaxy', 'court'], 'layout': ['code']}   # the latest render's menu wins
    assert N['offered']({}, 'ascii') == {}


def test_the_1129_night_replayed_makes_five_different_scenes():
    """The night's five ascii seeds and their recent window, as they were: every subject asked is one the renderer has."""
    learned = {'retired': {'knob:scene': ['aurora', 'daisies', 'planet']}}
    menu = N['offered'](NIGHT_1129, 'ascii')
    past = ['subway', 'galaxy', 'wild', 'bridge', 'jelly']
    t = {'per_night': 5}
    assert N['window_of'](t, menu, learned, 'scene') == 4                     # 9 live scenes, 5 a night
    tonight = []
    for seed in (765062, 991334, 222839, 902903, 432496):
        kn = N['freshen']('ascii', menu, {'scene': 'galaxy'}, past[-4:] + tonight, learned, random.Random(seed + 2), first=not tonight)
        if kn is None: continue
        assert kn['scene'] in menu['scene'] and kn['scene'] not in tonight
        tonight.append(kn['scene'])
    assert len(tonight) == len(set(tonight)) >= 4 and 'fireworks' not in tonight


def test_a_video_whose_renderer_drew_a_recent_subject_is_dropped():
    why = N['drew_other']({'scene': 'fireworks'}, {'scene': 'court'}, 'scene', ['jelly', 'hoops', 'court'])
    assert 'court' in why and 'fireworks' in why
    assert N['drew_other']({'scene': 'court'}, {'scene': 'court'}, 'scene', ['court']) == ''        # what was asked (mix, a set run)
    assert N['drew_other']({'scene': 'fireworks'}, {'scene': 'galaxy'}, 'scene', ['court']) == ''   # different, but fresh
    assert N['drew_other']({}, {'scene': 'court'}, 'scene', ['court']) == ''
    src = _read(os.path.join(STUDIO, 'nightly.py'))
    assert "why = drew_other(job[5][0], r.get('knobs') or {}, sub, drawn)" in src
    assert "rec.setdefault('offers', {})" in src and 'menu, odds = offered(rec, style), ' in src


def test_knobs_says_when_a_forced_option_is_not_on_the_menu(capsys, monkeypatch):
    import knobs
    monkeypatch.setattr(knobs, 'FORCED', {'scene': 'fireworks'})
    v = knobs.pick('scene', ['galaxy', 'court'], random.Random(1))
    assert v in ('galaxy', 'court') and 'fireworks is not on the menu' in capsys.readouterr().err
    monkeypatch.setattr(knobs, 'FORCED', {'scene': 'court'})
    assert knobs.pick('scene', ['galaxy', 'court'], random.Random(1)) == 'court'


# 2026-12-19: the night's studio spent the repo's GitHub hour and every later ingest failed, losing five campaigns' videos.
def test_rate_wait_waits_for_the_reset_when_the_hour_is_spent(monkeypatch):
    monkeypatch.setenv('CQ_BUDGET_MIN', '285')
    now = N['_STARTED'] + 60 * 200                      # 200 min into the run
    slept = []
    ok = N['rate_wait'](now=now, fetch=lambda: {'resources': {'core': {'remaining': 0, 'reset': now + 600}}},
                        sleep=slept.append)
    assert ok is True and slept and 600 <= slept[0] <= 700


def test_rate_wait_does_not_wait_for_other_failures_or_past_the_run(monkeypatch):
    monkeypatch.setenv('CQ_BUDGET_MIN', '285')
    now = N['_STARTED'] + 60 * 200
    slept = []
    assert N['rate_wait'](now=now, fetch=lambda: {'resources': {'core': {'remaining': 412, 'reset': now + 600}}},
                          sleep=slept.append) is False
    late = N['_STARTED'] + 60 * 300                     # 300 min in: a 30-min wait would run past the job's timeout
    assert N['rate_wait'](now=late, fetch=lambda: {'resources': {'core': {'remaining': 0, 'reset': late + 1800}}},
                          sleep=slept.append) is False
    assert N['rate_wait'](now=now, fetch=lambda: (_ for _ in ()).throw(OSError('offline')), sleep=slept.append) is False
    assert slept == []


def test_every_name_nightly_uses_exists():
    """2026-12-22: `re` was used and never imported: the whole night would have stopped at import, and every test passed,
    because the tests load the definitions one by one and step over what fails."""
    import builtins, symtable
    top = symtable.symtable(_read(os.path.join(STUDIO, 'nightly.py')), 'nightly.py', 'exec')
    known = {x.get_name() for x in top.get_symbols() if x.is_assigned() or x.is_imported() or x.is_namespace()} | set(dir(builtins)) | {'__file__', '__name__', '__doc__'}
    missing = {x.get_name() for x in top.get_symbols() if x.is_referenced()} - known
    todo = list(top.get_children())
    while todo:
        t = todo.pop(); todo += t.get_children(); missing |= {x.get_name() for x in t.get_symbols() if x.is_global() and x.is_referenced() and x.get_name() not in known}
    assert not missing, sorted(missing)


# ---- 2026-12-22: a refused stretch gets another one, and recipes reach the branch as they are made

CANDS = [('talk', 'talk', 's01', (0, 20), True), ('talk', 'talk', 's02', (20, 40), True), ('fixation', 'fixation', 's01', (0, 20), True), ('prologue', 'prologue', 's01', (0, 20), True)]


def refilled(answers, skipped=(0,), picked=CANDS[:1]):
    tried, left = [], list(answers)
    make = lambda k, c: (('dir', 'timing', 1, '/x/%s_%s.mp4' % (c[0], c[2])), (c[1], c[0], c[2], 'full', 'learned'))
    def attempt(job): tried.append(os.path.basename(job[3])); return left.pop(0)
    return N['refill'](list(skipped), CANDS, list(picked), make, attempt), tried


def test_a_refused_stretch_is_replaced_by_another_song_first():
    got, tried = refilled([True])
    assert tried == ['fixation_s01.mp4'] and got[0][2] is True and got[0][1][:3] == ('fixation', 'fixation', 's01')


def test_refill_gives_up_after_two_and_never_offers_the_same_stretch_twice():
    got, tried = refilled([None, None, None])
    assert got == {} and tried == ['fixation_s01.mp4', 'prologue_s01.mp4']
    got, tried = refilled([None] * 9, skipped=(0, 1), picked=CANDS[:2])
    assert got == {} and len(tried) == len(set(tried)) == 2          # only two stretches were left for both slots


def test_a_crash_in_a_refill_is_still_a_crash():
    got, _ = refilled([False])
    assert got[0][2] is False                                         # run_target turns the night red for it, as for any other


def test_planned_stretches_are_not_refilled():
    assert set(N['PUNCH']) | {'postcard', 'penletter', 'gags', 'paper', 'lyricmat'} == N['NO_REFILL']


def _branch(tmp_path):
    import subprocess
    git = lambda cwd, *x: subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.test', *x], cwd=cwd, check=True, capture_output=True, text=True).stdout
    remote = tmp_path / 'r.git'; subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', str(remote)], check=True)
    a = tmp_path / 'a'; subprocess.run(['git', 'clone', '-q', str(remote), str(a)], check=True, capture_output=True); git(a, 'checkout', '-q', '-B', 'main')
    for f, x in (('campaigns/p/recipes.json', '{}\n'), ('studio/weights.json', '1\n')): (a / f).parent.mkdir(parents=True); (a / f).write_text(x)
    git(a, 'add', '.'); git(a, 'commit', '-q', '-m', 'x'); git(a, 'push', '-q', '-u', 'origin', 'main')
    b = tmp_path / 'b'; subprocess.run(['git', 'clone', '-q', '--depth', '1', '--no-single-branch', 'file://%s' % remote, str(b)], check=True, capture_output=True)
    (a / 'other').write_text('o\n'); git(a, 'add', '.'); git(a, 'commit', '-q', '-m', 'other'); git(a, 'push', '-q')     # someone pushed since b was checked out
    return git, a, b


def test_recipes_are_pushed_while_the_night_goes_on(tmp_path, monkeypatch):
    git, a, b = _branch(tmp_path)
    monkeypatch.setitem(N, 'REPO', str(b))
    (b / 'campaigns/p/recipes.json').write_text('{"nightly": [1]}\n'); (b / 'studio/weights.json').write_text('2\n')
    assert N['push_recipes']('p', 'timing') is False                  # only where studio.yml asks for it
    monkeypatch.setenv('CQ_PUSH_RECIPES', '1')
    assert N['push_recipes']('p', 'timing') is True
    git(a, 'pull', '-q', 'origin', 'main')
    assert (a / 'campaigns/p/recipes.json').read_text() == '{"nightly": [1]}\n' and (a / 'studio/weights.json').read_text() == '1\n'
    assert (b / 'studio/weights.json').read_text() == '2\n'           # the job's own last step commits the rest


def test_a_push_that_cannot_land_does_not_stop_the_night(tmp_path, monkeypatch):
    git, a, b = _branch(tmp_path)
    monkeypatch.setitem(N, 'REPO', str(b)); monkeypatch.setenv('CQ_PUSH_RECIPES', '1')
    (b / 'campaigns/p/recipes.json').write_text('{"nightly": [1]}\n'); git(b, 'remote', 'set-url', 'origin', str(tmp_path / 'gone'))
    assert N['push_recipes']('p', 'timing', tries=1) is False
    git(b, 'remote', 'set-url', 'origin', 'file://%s' % (tmp_path / 'r.git'))
    assert N['push_recipes']('p', 'timing') is True                   # the next push takes it along
    git(a, 'pull', '-q', 'origin', 'main'); assert 'nightly' in (a / 'campaigns/p/recipes.json').read_text()


def test_every_target_says_how_many_a_night():
    import yaml, pathlib
    y = yaml.safe_load((pathlib.Path(__file__).resolve().parents[1] / 'studio' / 'nightly.yaml').read_text(encoding='utf-8'))
    assert [(t['campaign'], t['style']) for t in y['targets'] if 'per_night' not in t] == []


def test_the_ascii_scenes_do_not_share_a_module_name_with_a_package():
    import pathlib
    r = pathlib.Path(__file__).resolve().parents[1] / 'studio'
    scenes, top = {p.stem for p in (r / 'asciiviz').glob('*.py')}, {p.name for p in r.iterdir() if (p / '__init__.py').exists()}
    assert not scenes & top          # 2026-12-25: asciiviz/paint.py lost to studio/paint/ and the ascii videos failed
