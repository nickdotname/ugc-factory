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
    for x in t: assert x['campaign'] == 'psy_station' and not x.get('paused') and x['per_night'] == 1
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
    assert sh[0] == dict(t0=0.0, name='wide', push=0.06) and sh[-1]['name'] == 'end' and sh[-1]['t0'] == end
    assert [x['t0'] for x in sh] == sorted(x['t0'] for x in sh)
    turn = lines[s['turn']]
    assert any(x['name'] == 'spiritx' and abs(x['t0'] - (turn['t0'] - .12)) < .01 for x in sh)
    for l in lines:
        if l['who'] != 'SPIRIT': assert any(x['name'] == l['who'] and x['t0'] <= l['t0'] for x in sh)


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
