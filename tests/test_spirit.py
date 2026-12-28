"""@psychedelic.station's spirit conversation and holographic figure (2026-12-20): the wiring (paused targets), the
scripts (funny and kind, no drug instructions, 45-90 s), the timing plan, the cut list, the holo bar plan, the pages the
builders put together and the caption banks."""
import importlib.util, os, re, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STYLES = ('spirit', 'holo')


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f:
        return f.read()


def _load(name, *path):
    sys.path.insert(0, os.path.join(REPO, 'studio'))
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, *path))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def test_wired_live_on_the_page():
    n = _rd('studio', 'nightly.py')
    for st in STYLES:
        assert "VISUAL['%s'] = '%s_video.py'" % (st, st) in n
        for name in ('WHOLE', 'SUBJECT', 'OWN_CREDIT'):
            assert "'%s'" % st in re.search(r'^%s = \{[^\n]*' % name, n, re.M).group(0), (st, name)
    speaks = re.search(r'^SPEAKS = \{[^\n]*', n, re.M).group(0)
    assert "'spirit'" in speaks and "'holo'" not in speaks
    d = _rd('scripts', 'dash_data.py')
    for st in STYLES: assert "'%s': [" % st in d
    wf = _rd('.github', 'workflows', 'studio.yml')
    assert re.search(r'style: \([^)]*\bspirit\b[^)]*\bholo\b[^)]*\)" studio/nightly.yaml; then\n\s+bash studio/animkit/setup.sh', wf)
    assert re.search(r'style: \([^)]*\bspirit\b[^)]*\)" studio/nightly.yaml; then\n\s+pip install -q "torch', wf)
    yaml = pytest.importorskip('yaml')
    t = [x for x in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if x.get('style') in STYLES]
    assert sorted(x['style'] for x in t) == sorted(STYLES)
    for x in t: assert x['campaign'] == 'psy_station' and not x.get('paused') and x['per_night'] >= (0 if x['style'] == 'holo' else 1)
    assert [x for x in t if x['style'] == 'spirit'][0]['join'] >= 90


BAD = re.compile(r'\b(dose|dosage|mg|milligram|gram|grams|tab|tabs|blotter|microdose|buy|dealer|score some|take more|redose|'
                 r'shrooms|acid|lsd|dmt|mdma|molly|ketamine|weed|joint|edible)\b', re.I)


def test_scripts_are_kind_and_fit():
    S = _load('spirit_scripts', 'studio', 'spirit', 'scripts.py')
    v = _load('spirit_video', 'studio', 'spirit_video.py')
    assert len(S.SCRIPTS) >= 8
    for key, s in S.SCRIPTS.items():
        whos = {w for w, _t, _m in s['lines']}
        assert whos <= set(S.WHO) and 'SPIRIT' in whos and ('RED' in whos or 'BLUE' in whos), key
        assert all(m in S.MOODS for _w, _t, m in s['lines']), key
        assert 0 < s['turn'] < len(s['lines']) - 1, key
        for _w, text, _m in s['lines']:
            assert not BAD.search(text), (key, text)
            assert not re.search(r'\b(comment below|tag a friend|follow (us|for)|link in bio|like this video)\b', text, re.I), (key, text)
        lines, end, dur = v.plan(s, lambda k: (v.estimate(S.spoken(s['lines'][k][1])), []))
        assert 42 <= dur <= v.MAX_DUR, (key, dur)
        for a, b in zip(lines, lines[1:]): assert a['t1'] <= b['t0'], key          # nobody talks over anyone
        assert all(l['subs'] and l['words'] for l in lines), key


def test_subtitle_phrases_follow_the_words():
    S = _load('spirit_scripts', 'studio', 'spirit', 'scripts.py')
    words = [(w, i * .3, i * .3 + .25) for i, w in enumerate('Three years in that corner. I have seen everything, honestly.'.split())]
    ch = S.chunks(words)
    assert ch[0][0] == 'Three years in that corner.' and all(len(c[0]) <= 40 for c in ch)
    assert ' '.join(c[0] for c in ch) == ' '.join(w for w, _a, _b in words)
    assert S.spoken('...A little water.') == 'A little water.'


def test_cut_list():
    S = _load('spirit_scripts', 'studio', 'spirit', 'scripts.py')
    v = _load('spirit_video', 'studio', 'spirit_video.py')
    s = S.SCRIPTS['ficus']
    lines, end, dur = v.plan(s, lambda k: (v.estimate(S.spoken(s['lines'][k][1])), []))
    sh = v.shots(lines, s['turn'], end)
    assert sh[0]['t0'] == 0.0 and sh[-1]['name'] == 'end' and sh[-1]['t0'] == end
    assert [x['t0'] for x in sh] == sorted(x['t0'] for x in sh)
    turn = lines[s['turn']]
    assert any(x['name'] == 'spiritx' and abs(x['t0'] - (turn['t0'] - .12)) < .01 for x in sh)
    for l in lines:
        if l['who'] != 'SPIRIT' and l['k']: assert any(x['name'].startswith(l['who']) and x['t0'] <= l['t0'] for x in sh)
    gaps = [b['t0'] - a['t0'] for a, b in zip(sh, sh[1:])]
    assert max(gaps) < 6 and sum(gaps) / len(gaps) < 3.6                      # it keeps moving


def test_align_keeps_the_written_words():
    v = _load('spirit_video', 'studio', 'spirit_video.py')
    got = v.align("I'm the ficus.", [('I', .1, .2), ("'m", .2, .3), ('the', .3, .4), ('ficus', .4, .8)], 1.0)
    assert [w for w, _a, _b in got] == ["I'm", 'the', 'ficus.'] and got[0][1] == .1 and got[-1][2] <= .8
    same = v.align('Hello, Red.', [('Hello', .05, .4), ('Red', .5, .8)], 1.0)
    assert same == [('Hello,', .05, .4), ('Red.', .5, .8)]


def test_holo_plays_whole_bars():
    h = _load('holo_video', 'studio', 'holo_video.py')
    per = 60 / 122.0
    song = dict(tempo=122.0, offset_sec=1.35, beat_times=[round(1.35 + i * per, 4) for i in range(420)])
    for pace in h.PACES:
        start, dur, beats, downs, cuts = h.plan(song, 31.0, 210.0, pace)
        assert h.LO <= dur <= h.HI and start >= 31.0 - .05
        assert abs((dur / (4 * per)) - round(dur / (4 * per))) < .01          # whole bars
        assert downs[0] == 0.0 and all(c in beats for c in cuts) and cuts == sorted(cuts) and all(c < dur for c in cuts)
        assert len(cuts) >= int(dur / (h.PACES[pace] * per)) - 2
    start, dur, *_ = h.plan(song, 205.0, 210.0, 'bar')                          # near the end: starts earlier
    assert start + dur <= 210.0


def test_the_builders_put_the_kit_in():
    b = _load('build_spirit', 'studio', 'animkit', 'skills', 'sims', 'build_spirit.py')
    for name, scene in (('spirit', 'SCENE (ugc-factory): "spirit"'), ('holo', 'SCENE (ugc-factory): "holo"')):
        page = b.page(name)
        assert '@@SIMS_KIT@@' not in page and 'function makeSim(' in page and page.count('const SPEC = __SPEC__') == 1
        assert scene in page and page.rstrip().endswith('</html>') and "addEventListener('hf-seek'" in page
    h = _rd('studio', 'animkit', 'skills', 'sims', 'holo.html').lower()
    assert '.glb' not in h and '.gltf' not in h and '.obj' not in h and 'http' not in h.replace('http-equiv', '')   # no fetched models


@pytest.mark.parametrize('style', STYLES)
def test_caption_banks(style):
    txt = _rd('campaigns', 'psy_station', 'captions', '%s.txt' % style)
    blocks = [b.strip() for b in txt.split('---') if b.strip()]
    assert len(blocks) >= 10
    for b in blocks:
        hook, credit = b.split('\n')[:2]
        assert credit.startswith('🎧 {name} – @close__quarters')
        assert not re.search(r'\b(comment|tag|follow|link in bio|save|like)\b', b, re.I), b


def test_duo_names():
    """Dylan 2026-12-20: Red is Dylan, Blue is Nick; the lines call them by those names, never by colour."""
    src = _rd('studio', 'spirit', 'scripts.py')
    assert not re.search(r"'[^'\n]*\b(Red|Blue)\b[^'\n]*'", src.split('\n', 3)[-1])
    assert 'Dylan' in src and 'Nick' in src


def test_beings_and_places():
    """Dylan 2026-12-21: "the spirit should be different. Sometimes it should be a mushroom in the woods etc." Two knobs,
    `being` and `place`, each option built in spirit.html, with its own words for the scripts, voices and light colours."""
    v = _load('spirit_video', 'studio', 'spirit_video.py')
    S = _load('spirit_scripts', 'studio', 'spirit', 'scripts.py')
    h = _rd('studio', 'animkit', 'skills', 'sims', 'spirit.html')
    assert len(v.BEINGS) >= 5 and len(v.PLACES) >= 5 and 'face' in v.BEINGS and 'room' in v.PLACES
    body = lambda name, section: re.search(r'^const %s = \{(.*?)^\};' % section, h, re.M | re.S).group(1)
    for b in v.BEINGS: assert re.search(r'^  %s\(\) \{' % b, body('x', 'BEINGS'), re.M), b
    for p in v.PLACES: assert re.search(r'^  %s\(\) \{' % p, body('x', 'PLACES'), re.M), p
    hues = body('x', 'HUES')
    for b in v.BEINGS:
        assert set(v.BEING_VOICES[b]) <= set(v.SPIRIT_VOICES), b
        assert all(re.search(r'^  %s: \{' % c, hues, re.M) for c in v.HUES[b]), b
        assert b in v.SPIRIT_FX and b in S.BEING_WORDS
        w = v.PAIRS[b]
        assert len(w) == len(v.PLACES) and all(x > 0 for x in w), b          # any pair can happen
    best = {b: v.PLACES[max(range(len(v.PLACES)), key=lambda i: v.PAIRS[b][i])] for b in v.BEINGS}
    assert best['mushroom'] == 'forest' and best['cactus'] == 'desert' and best['frog'] == 'lake' and best['moon'] in ('rooftop', 'beach', 'desert')
    assert set(S.PLACE_WORDS) == set(S.ALL_PLACES) and set(v.PLACES) < set(S.ALL_PLACES)
    for p in S.ALL_PLACES: assert re.search(r'^  %s\(\) \{' % p, body('x', 'PLACES'), re.M), p
    for voice, (kokoro, speed) in v.SPIRIT_VOICES.items():
        assert re.match(r'^[ab][fm]_[a-z]+$', kokoro) and 0.8 <= speed <= 1.0
        assert kokoro not in v.VOICES.values()                                 # never one of the duo's voices
    src = _rd('studio', 'spirit_video.py')
    assert "K.pick('being'" in src and "K.pick('place'" in src and 'weights=list(PAIRS' in src
    assert "'being', 'place'" in re.search(r"'spirit': \[[^\]]*\]", _rd('scripts', 'dash_data.py')).group(0)
    low = h.lower()
    assert '.glb' not in low and '.gltf' not in low and '.obj' not in low and '.fbx' not in low and 'http' not in low.replace('http-equiv', '')


def test_tokens_resolve_everywhere():
    S = _load('spirit_scripts', 'studio', 'spirit', 'scripts.py')
    v = _load('spirit_video', 'studio', 'spirit_video.py')
    used = set()
    for key, s in S.SCRIPTS.items():
        for _w, text, _m in s['lines']: used |= set(re.findall(r'\{(\w+)\}', text))
        for b in v.BEINGS:
            for p in v.PLACES:
                f = S.fill(s, b, p)
                assert len(f['lines']) == len(s['lines']) and f['turn'] == s['turn']
                for _w, text, _m in f['lines']:
                    assert '{' not in text and '}' not in text, (key, b, p, text)
                    assert not BAD.search(text), (key, b, p, text)
                    assert not re.search(r'\b(Red|Blue)\b', text), (key, text)
    assert used <= set(S.TOKENS) and {'me', 'seat'} <= used
    for words in list(S.BEING_WORDS.values()) + list(S.PLACE_WORDS.values()):
        assert all(isinstance(x, str) and x and not BAD.search(x) for x in words.values())
    assert set(k for w in S.BEING_WORDS.values() for k in w) | set(k for w in S.PLACE_WORDS.values() for k in w) == set(S.TOKENS)
    # the room-only words are gone from the bank: the lines work anywhere
    src = _rd('studio', 'spirit', 'scripts.py')
    assert not re.search(r"'[^'\n]*\b(couch|wall|living room|apartment)\b[^'\n]*'", src.split('SCRIPTS = {', 1)[1].split('WHO = ')[0])


def test_every_script_opens_on_a_question():
    """Dylan 2026-12-21: "big heavy questions off the bat that draw the user in to stay": the first line of every script
    (said in the first seconds, in every being and place) is a question, and the deep ones come back to it at the end."""
    S = _load('spirit_scripts', 'studio', 'spirit', 'scripts.py')
    v = _load('spirit_video', 'studio', 'spirit_video.py')
    for key, s in S.SCRIPTS.items():
        for b in v.BEINGS:
            for p in v.PLACES:
                first = S.spoken(S.fill(s, b, p)['lines'][0][1])
                if s['depth'] == 'trip': assert any(t.rstrip().endswith('?') for _w, t, _m in s['lines'][:3]), key      # mid-crisis first, the question inside three lines
                else: assert first.endswith('?'), (key, first)
        assert len(s['lines'][0][1].split()) <= 16, key                       # a hook, not a speech
    new = [k for k, s in S.SCRIPTS.items() if s.get('depth') == 'deep' and k not in ('mathgod', 'valve', 'precision', 'coldgod', 'prophet')]
    assert len(new) >= 12
    for key in new:                                                          # the callback: the question asked again near the end
        tail = ' '.join(t for _w, t, _m in S.SCRIPTS[key]['lines'][-4:])
        assert '?' in tail, key


def test_deep_scripts_are_drawn_four_to_one():
    S = _load('spirit_scripts', 'studio', 'spirit', 'scripts.py')
    assert S.DEPTH_WEIGHT == {'trip': 10, 'deep': 5, 'light': 0}
    assert all(s.get('depth') in S.DEPTH_WEIGHT for s in S.SCRIPTS.values())
    for k in ('mathgod', 'valve', 'precision', 'coldgod', 'prophet'): assert S.SCRIPTS[k]['depth'] == 'deep'
    for k in ('ficus', 'gary', 'groupchat', 'moon', 'hats', 'first', 'socks', 'nice', 'time', 'soup'): assert S.SCRIPTS[k]['depth'] == 'light'
    keys = sorted(S.SCRIPTS); w = S.weights(keys)
    assert all(x == (0 if k in S.CUT else S.DEPTH_WEIGHT[S.SCRIPTS[k]['depth']]) for k, x in zip(keys, w))
    assert set(S.CUT) < set(S.SCRIPTS) and sum(x > 0 for x in w) >= 16
    src = _rd('studio', 'spirit_video.py')
    assert "K.pick('script', sorted(S.SCRIPTS), rng, weights=S.weights())" in src
    import random
    rng = random.Random(7); draws = rng.choices(keys, weights=w, k=20000)
    light = sum(S.SCRIPTS[k]['depth'] == 'light' for k in draws) / len(draws)
    assert abs(light - sum(x for k, x in zip(keys, w) if S.SCRIPTS[k]['depth'] == 'light') / sum(w)) < 0.02 and light < .08


def test_nightly_offers_every_script_with_its_depth():
    """nightly asks for a script before its first render (spirit_menu, as math_menu) and its fresh pick starts from the
    renderer's odds, so the 4 : 1 holds when nightly chooses the script, not only on the renderer's own dice."""
    import ast, random
    src = _rd('studio', 'nightly.py')
    sys.path.insert(0, os.path.join(REPO, 'studio'))
    ns = {'__name__': 'nightly_defs'}                       # only the pieces under test: no imports, no files opened
    want = {'spirit_menu', 'freshen', 'thompson', 'odds_prior', 'SUBJECT', 'REPEAT_NIGHTS'}
    for node in ast.parse(src).body:
        name = node.name if isinstance(node, ast.FunctionDef) else (node.targets[0].id if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) else None)
        if name in want: exec(compile(ast.Module([node], []), 'nightly.py', 'exec'), ns)
    S = _load('spirit_scripts', 'studio', 'spirit', 'scripts.py')
    menu, odds = ns['spirit_menu']({'script': ['ficus', 'gary'], 'being': ['face', 'moon']}, {'being': {'face': 1.0}})
    assert menu['script'] == sorted(k for k in S.SCRIPTS if S.SCRIPTS[k]['depth'] != 'light' and k not in S.CUT) and menu['being'] == ['face', 'moon'] and odds['being'] == {'face': 1.0}
    assert odds['script']['under'] == 5.0 and 'replay' not in odds['script'] and 'ficus' not in odds['script']
    assert "if style == 'spirit': menu, odds = spirit_menu(menu, odds)" in src and 'first=not tonight, odds=odds)' in src
    got = [ns['freshen']('spirit', menu, {}, ['under'], {}, random.Random(s), odds=odds)['script'] for s in range(400)]
    deep = sum(S.SCRIPTS[k]['depth'] != 'light' for k in got) / len(got)
    assert deep > 0.95 and 'under' not in got


def test_holo_and_triptake_open_on_a_question():
    """2026-12-21: holo has no words, so knob q (on / none, even odds) puts one question over its first ~2.5 s; triptake's
    opening game box draws a question twice as often as its old lines (knob message)."""
    h = _rd('studio', 'holo_video.py')
    assert "K.pick('q', ['none', 'on'], rng)" in h and "K.pick('ask', ASKS, rng)" in h and 'ask=ask' in h
    hv = _load('holo_video', 'studio', 'holo_video.py')
    assert len(hv.ASKS) >= 6 and all(q.endswith('?') and len(q) <= 52 for q in hv.ASKS)
    page = _rd('studio', 'animkit', 'skills', 'sims', 'holo.html')
    assert "el('ask')" in page and 'smooth(2.2, 2.6, t)' in page
    t = _rd('studio', 'triptake_video.py')
    assert "weights=MESSAGE_WEIGHTS" in t
    ns = {}
    exec(re.search(r'^LINES = .*?^MESSAGE_WEIGHTS = [^\n]*', t, re.M | re.S).group(0), ns)
    assert all(a.endswith('?') and len(a) <= 17 and len(b) <= 22 for a, b in ns['QUESTIONS'])
    w = dict(zip(ns['MESSAGES'], ns['MESSAGE_WEIGHTS']))
    q = sum(w[x] for x in ns['QUESTIONS']); old = sum(w[x] for x in ns['LINES'])
    assert 1.8 <= q / old <= 2.2
    BAIT = re.compile(r'\b(comment|tag|follow|link in bio|save|like)\b', re.I)
    assert not any(BAIT.search(x) for x in hv.ASKS + [a + ' ' + b for a, b in ns['QUESTIONS']])


def test_acts_events_and_drawings():
    """Dylan 2026-12-21, after the source account was studied reel by reel: something impossible is already happening on frame one,
    the place keeps changing, a drawing explains the hard line. Everything a script asks for exists in the page or in inserts.py."""
    import random
    S = _load('spirit_scripts', 'studio', 'spirit', 'scripts.py'); v = _load('spirit_video', 'studio', 'spirit_video.py')
    h = _rd('studio', 'animkit', 'skills', 'sims', 'spirit.html'); ins = _rd('studio', 'paint', 'inserts.py'); film = _rd('studio', 'paint', 'film.py')
    trips = [k for k, s in S.SCRIPTS.items() if s['depth'] == 'trip']
    assert len(trips) >= 10 and {'rabbit', 'giants'} <= set(trips)
    for key, s in S.SCRIPTS.items():
        n = len(s['lines'])
        for place in v.PLACES:
            for seed in range(4):
                acts, events, drawings = S.stage(key, place, random.Random(seed))
                assert acts[0][0] == 0 and [a[0] for a in acts] == sorted({a[0] for a in acts}) and len(acts) >= 3, (key, acts)
                assert len({p for _k, p, _q in acts}) >= 2 and all(p in S.ALL_PLACES and q in ('sit', 'stand', 'float', 'fall') for _k, p, q in acts), (key, acts)
                assert events or acts[0][1] in ('hole', 'lilliput'), key                      # never a quiet start
                assert all(0 <= a <= b < n and "evAt('%s'" % kind in h or kind == 'frozen' for a, b, kind in events), (key, events)
                assert all(0 < k < n and re.search(r'^def %s\(k, u, t\)' % d, ins, re.M) for k, d in drawings), (key, drawings)
                f = S.fill_acts(s, 'moon', acts)
                lines, end, dur = v.plan(f, lambda k: (v.estimate(S.spoken(f['lines'][k][1])), []))
                names = {c['name'] for c in v.shots(lines, s['turn'], end, acts, events, random.Random(seed))}
                assert len(names) >= 8, (key, names)
                for c in names: assert "nm === '%s'" % c in h or c in ('spirit',), c
        assert os.path.exists(os.path.join(REPO, 'campaigns', 'psy_station', 'captions', 'spirit-%s.txt' % key)), key
    assert all("'%s':" % p in film for p in S.ALL_PLACES)


def test_the_rabbit_hole_closes_on_itself():
    """2026-12-22: a voice yells jump, and it turns out to be theirs; the last line is the first line, so the video loops."""
    S = _load('spirit_scripts', 'studio', 'spirit', 'scripts.py'); r = S.SCRIPTS['rabbit']; t = [x for _w, x, _m in r['lines']]
    assert t[0] == t[-1] and 'jump!' in t[1] and t[15].endswith("don't jump!") and 'last word' in t[16]
    assert r['acts'][0][1] == r['acts'][-1][1] == 'hole' and r['events'] == [(12, 16, 'past')]
