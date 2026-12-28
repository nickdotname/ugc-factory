"""The page one-takes (2026-12-20): triptake (psychedelic.station), memorytake (nostalgia.hub.vhs), arcadetake
(retro.vibes.arcade). onetake's idea rebuilt in each page's own kit: the wiring, the plans (every landing a downbeat),
the pages the builders put together, the captions."""
import importlib.util, os, random, re, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STYLES = {'triptake': 'psy_station', 'memorytake': 'nostalgia', 'arcadetake': 'retro_arcade'}


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f:
        return f.read()


def _load(name, *path):
    sys.path.insert(0, os.path.join(REPO, 'studio'))
    spec = importlib.util.spec_from_file_location(name, os.path.join(REPO, *path))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def _song(bpm=122.0, off=1.35, n=400):
    per = 60.0 / bpm
    return dict(title='Talk', artist='Close Quarters', tempo=bpm, offset_sec=off, beat_times=[round(off + i * per, 4) for i in range(n)])


def test_wired_paused_and_in_the_pages_own_settings():
    n = _rd('studio', 'nightly.py')
    for st in STYLES:
        assert "VISUAL['%s'] = '%s_video.py'" % (st, st) in n
        for name in ('WHOLE', 'SUBJECT'):
            assert "'%s'" % st in re.search(r'^%s = \{[^\n]*' % name, n, re.M).group(0), (st, name)
        assert "'%s'" % st not in re.search(r'^SPEAKS = \{[^\n]*', n, re.M).group(0)
    own = re.search(r'^OWN_CREDIT = \{[^\n]*', n, re.M).group(0)
    assert "'memorytake'" in own and "'triptake'" not in own and "'arcadetake'" not in own      # as memory / tripintro / listen
    d = _rd('scripts', 'dash_data.py')
    for st in STYLES: assert "'%s': [" % st in d
    wf = _rd('.github', 'workflows', 'studio.yml')
    assert re.search(r'style: \([^)]*\btriptake\b[^)]*\bmemorytake\b[^)]*\)" studio/nightly.yaml; then\n\s+bash studio/animkit/setup.sh', wf)
    assert re.search(r'style: \([^)]*\barcadetake\b[^)]*\)" studio/nightly.yaml; then\n\s+pip install -q "bpy', wf)
    yaml = pytest.importorskip('yaml')
    t = [x for x in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if x.get('style') in STYLES]
    assert sorted((x['style'], x['campaign']) for x in t) == sorted(STYLES.items())
    for x in t:
        assert not x.get('paused') and x['per_night'] == (0 if x['style'] in ('memorytake', 'arcadetake') else 1) and 'audio' not in x and x['join'] >= 25      # memorytake off 2026-12-22: its slot is corner's
    assert [x for x in t if x['style'] == 'arcadetake'][0]['mix'] == {'grade': {'sa': 1}}      # night, golden and snow take turns since 2026-12-23 (nightly.py ALSO)


def test_no_blox_on_these_pages():
    for f in (('studio', 'animkit', 'skills', 'sims', 'triptake.html'), ('studio', 'animkit', 'skills', 'sims', 'memorytake.html'),
              ('studio', 'listen', 'take_render.py'), ('studio', 'triptake_video.py'), ('studio', 'memorytake_video.py'), ('studio', 'arcadetake_video.py')):
        src = _rd(*f).lower()
        assert 'blox/' not in src and 'skills/blox' not in src, f


def test_the_builders_put_the_pages_own_kit_in_front():
    for style, kit in (('triptake', 'trip.html'), ('memorytake', 'nostalgia.html')):
        b = _load('build_' + style, 'studio', 'animkit', 'skills', 'sims', 'build_%s.py' % style)
        page = b.page()
        assert '/*__' not in page and 'function makeSim(' in page and page.count('const SPEC = __SPEC__') == 1
        assert 'SCENE (ugc-factory): "%s"' % style in page and page.rstrip().endswith('</html>')
        assert "hat === 'santa'" in page                                                       # the duo's hats come with the kit
    page = _load('build_memorytake', 'studio', 'animkit', 'skills', 'sims', 'build_memorytake.py').page()
    assert 'l1 *= ws_; l2 *= ws_' in page and 'l1 *= ws_' not in _rd('studio', 'animkit', 'skills', 'sims', 'nostalgia.html')
    assert "'pool'" not in page.split('SCENE (ugc-factory): "memorytake"')[1] and 'school' not in page.split('SCENE (ugc-factory): "memorytake"')[1]


@pytest.mark.parametrize('style', ['triptake', 'memorytake'])
def test_every_place_in_the_plan_is_built(style):
    m = _load(style + '_video', 'studio', style + '_video.py'); page = _rd('studio', 'animkit', 'skills', 'sims', style + '.html')
    for w in m.WORLDS: assert re.search(r'^  %s[(:]' % w, page, re.M), w
    for s in m.STUNTS: assert s == 'push' or "'%s'" % s in page, s          # push is the default path


@pytest.mark.parametrize('bpm', [80.0, 122.0, 150.0])
def test_the_plans_land_every_stunt_on_a_downbeat(bpm):
    song = _song(bpm); bt = song['beat_times']; down = None
    PT = _load('pagetake', 'studio', 'pagetake.py')
    for style in ('triptake', 'memorytake'):
        m = _load(style + '_video', 'studio', style + '_video.py'); routes = set()
        for seed in range(30):
            r = random.Random(seed); n = r.choice([5, 6])
            if style == 'memorytake':
                opening = r.choice(m.OPEN); route = m.day_route(n, opening, r)
                assert route == sorted(route, key=m.ORDER.index) and 'pool' not in route
                p = PT.plan(song, 40.0, n, r, opening, m.WORLDS, m.STUNTS, forced_route=route)
            else:
                opening = r.choice(sorted(w for w in m.WORLDS if not m.WORLDS[w].get('last')))
                p = PT.plan(song, 40.0, n, r, opening, m.WORLDS, m.STUNTS)
            sc = p['scenes']; names = [s['name'] for s in sc]; routes.add(tuple(names))
            assert names[0] == opening and len(set(names)) == len(names) >= 4
            assert 15.0 - 1e-6 <= p['dur'] <= 25.0 + 1e-6
            down = {round(bt[i] - p['start'], 3) for i in range(0, len(bt), 4)}
            for a, b in zip(sc, sc[1:]):
                assert b['t0'] in down and a['t1'] == b['t0'] and b['stunt'] in m.STUNTS
                assert not (b['stunt'] == 'orbit' and m.WORLDS[a['name']].get('tight'))
            if style == 'triptake' and 'street' in names: assert names[-1] == 'street'
        assert len(routes) >= (10 if style == 'memorytake' else 20), style   # the day keeps its order: fewer routes


def test_arcadetake_places_are_the_pages_sets():
    for mod in ('numpy', 'cv2', 'soundfile', 'PIL'): pytest.importorskip(mod)
    m = _load('arcadetake_video', 'studio', 'arcadetake_video.py')
    sets = re.search(r'^SETS = \{[^\n]*', _rd('studio', 'listen', 'rooms.py'), re.M).group(0)
    for k, pl in m.PLACES.items():
        assert "'%s':" % pl['set'] in sets, k
        assert len(pl['duo']) == 2 and len(pl['cam']) == 3 and pl['name'].isupper()
    assert m.WORLDS['rooftop'].get('last') and set(m.STUNTS) == {'whip', 'push', 'roll', 'loop', 'orbit'}
    src = _rd('studio', 'listen', 'take_render.py')
    for s in m.STUNTS: assert "'%s'" % s in src
    assert "hat='santa'" in src and "hat='elf'" in src


def test_the_captions_are_a_hook_and_the_pages_credit_with_no_bait():
    bait = re.compile(r'\b(comment|tag a|tag your|follow|link in bio|save this|like this|like if|share this|send this)\b', re.I)
    for style, camp in STYLES.items():
        blocks = [x.strip() for x in _rd('campaigns', camp, 'captions', style + '.txt').split('\n---\n')]
        assert len(blocks) >= 12
        hooks = set()
        for blk in blocks:
            hook, credit = blk.split('\n')
            assert credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')
            assert not bait.search(hook) and not hook.endswith('?') and hook not in hooks; hooks.add(hook)
