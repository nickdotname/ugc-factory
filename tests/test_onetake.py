"""The one-take music video (style onetake, 2026-12-19): the wiring, the plan (routes, stunts, downbeats), the captions."""
import importlib.util, json, os, random, re, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f:
        return f.read()


def _mod():
    sys.path.insert(0, os.path.join(REPO, 'studio'))
    spec = importlib.util.spec_from_file_location('onetake_video', os.path.join(REPO, 'studio', 'onetake_video.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def _song(bpm=122.0, off=1.35, n=400):
    per = 60.0 / bpm
    return dict(title='Talk', artist='Close Quarters', tempo=bpm, offset_sec=off, beat_times=[round(off + i * per, 4) for i in range(n)])


def test_onetake_is_wired_but_not_live():
    n = _rd('studio', 'nightly.py')
    assert "VISUAL['onetake'] = 'onetake_video.py'" in n
    for name in ('WHOLE', 'OWN_CREDIT', 'SUBJECT'):
        assert "'onetake'" in re.search(r'^%s = \{[^\n]*' % name, n, re.M).group(0)
    assert "'onetake'" not in re.search(r'^SPEAKS = \{[^\n]*', n, re.M).group(0)          # the song is the only voice
    assert "'onetake': ['open', 'palette', 'pace', 'look']" in _rd('scripts', 'dash_data.py')
    assert re.search(r'style: \([^)]*\bonetake\b[^)]*\)" studio/nightly.yaml; then\n\s+bash studio/animkit/setup.sh', _rd('.github', 'workflows', 'studio.yml'))
    assert "'objects/Reflector.js'" in _rd('studio', 'animkit', 'kit', 'anim.py')            # the wet ground's mirror is copied into the render folder
    yaml = pytest.importorskip('yaml')
    t = {x['campaign']: x for x in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if x.get('style') == 'onetake'}
    assert set(t) == {'cq_band', 'nick_studio', 'lowpoly_stories', 'retro_arcade', 'nostalgia', 'psy_station', 'ascii_art', 'glitch_archive'}
    assert all(t[c].get('paused') is True and t[c]['per_night'] == 1 for c in ('cq_band', 'nick_studio'))   # live only after Dylan has seen a sample there
    assert not t['lowpoly_stories'].get('paused') and t['lowpoly_stories']['per_night'] == 1                # what.if.town: Dylan 2026-12-20
    q = yaml.safe_load(_rd('campaigns', 'lowpoly_stories', 'config.yaml'))['selection']['style_quota']
    assert q.get('onetake') == 1 and 'lowpoly' not in q
    assert t['cq_band'].get('trial') is True                                                # close__quarters posts trial reels only


def test_every_world_named_in_the_plan_is_built_by_the_page():
    o = _mod(); page = _rd('studio', 'animkit', 'skills', 'blox', 'onetake.html')
    assert len(o.WORLDS) >= 10
    for w in o.WORLDS: assert re.search(r'^  %s\(g\) \{' % w, page, re.M), w
    for s in o.STUNTS: assert "'%s'" % s in page, s
    assert "hat: 'santa'" in page and "hat: 'elf'" in page                                   # the performers are the duo
    assert 'SPEC.credit' in page and 't > ' not in page.split('getElementById(\'credit\')')[-1].split('\n')[0]   # the credit from the first frame


@pytest.mark.parametrize('bpm', [78.0, 96.0, 122.0, 150.0])
def test_the_plan_lands_every_stunt_on_a_downbeat(bpm):
    o = _mod(); song = _song(bpm); bt = song['beat_times']
    routes = set()
    for seed in range(40):
        r = random.Random(seed); opening = r.choice(sorted(o.WORLDS)); n = r.choice([5, 6])
        p = o.plan(song, 40.0, n, r, opening)
        sc = p['scenes']; names = [s['name'] for s in sc]; routes.add(tuple(names))
        assert len(sc) == n and len(set(names)) == n and names[0] == opening
        assert o.MIN_S - 1e-6 <= p['dur'] <= o.MAX_S + 1e-6
        down = {round(bt[i] - p['start'], 3) for i in range(0, len(bt), 4)}
        assert p['start'] >= 40.0 - 0.02 and sc[0]['t0'] == 0
        for a, b in zip(sc, sc[1:]):
            assert b['t0'] in down and a['t1'] == b['t0']                                   # the camera lands on a bar line
            assert b['stunt'] in o.STUNTS and 0.25 <= b['sd'] <= 1.0 + 1e-9
            assert b['t0'] - b['sd'] - a['t0'] >= 0.9                                       # and holds on the duo before it is thrown again
            assert not (b['stunt'] == 'orbit' and o.WORLDS[a['name']].get('tight'))
        st = [s['stunt'] for s in sc[1:]]
        assert all(x != y for x, y in zip(st, st[1:])) and len(set(st)) >= min(len(st), 4)   # a different stunt each time
        if 'stage' in names[1:]: assert names[-1] == 'stage'
        assert p['beats'][0] == 0 and all(x < y for x, y in zip(p['beats'], p['beats'][1:]))
        ts = o.snap_times(p); assert len(ts) == 2 * n - 1 and ts == sorted(ts) and len(o.snap_times(p, True)) == 4 * n - 2
    assert len(routes) >= 38                                                                # two videos travel through different worlds


def test_a_song_without_a_beat_grid_and_a_window_near_the_end_still_plan():
    o = _mod()
    p = o.plan(dict(tempo=100.0, offset_sec=0.5), 30.0, 5, random.Random(3), 'reef')
    assert 15 <= p['dur'] <= 25 and len(p['beats']) > 20
    song = _song(n=120); p = o.plan(song, song['beat_times'][-3], 6, random.Random(4), 'moon')
    assert p['start'] + p['dur'] <= song['beat_times'][-1] + 1e-6
    p = o.plan(_song(), 40.0, 6, random.Random(1), 'subway', ['subway', 'moon', 'stage'], ['loop'])
    assert [s['name'] for s in p['scenes']] == ['subway', 'moon', 'stage'] and [s['stunt'] for s in p['scenes'][1:]] == ['loop', 'loop']


def test_the_captions_are_a_hook_and_the_credit_with_no_bait():
    for camp, who in (('cq_band', 'Close Quarters'), ('nick_studio', '@close__quarters'), ('lowpoly_stories', None)):
        blocks = [x.strip() for x in _rd('campaigns', camp, 'captions', 'onetake.txt').split('\n---\n')]
        assert len(blocks) >= 5
        for blk in blocks:
            hook, credit = blk.split('\n')
            if who:
                assert credit.startswith('{name} \u2013 ' + who + ' \u00b7 EDUCATION out now')
            else:                                                                            # what.if.town's own credit form
                assert credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters')
            assert not re.search(r'comment|tag a|follow|like if|share this|\?$', hook, re.I)


def test_the_sheet_closes_what_it_opens(tmp_path):
    Image = pytest.importorskip('PIL.Image')
    o = _mod(); fs = []
    for i in range(3):
        f = str(tmp_path / ('f%d.png' % i)); im = Image.new('RGB', (108, 192), (40 * i, 0, 0)); im.save(f); im.close(); fs.append(f)
    out = str(tmp_path / 'sheet.png'); o.sheet(fs, ['a', 'b', 'c'], out, cols=2)
    with Image.open(out) as im: assert im.size == (540, 960)


# ---- the looks (2026-12-20): the same flight on other pages, in their own style

def _looks():
    sys.path.insert(0, os.path.join(REPO, 'studio'))
    spec = importlib.util.spec_from_file_location('onetake_looks', os.path.join(REPO, 'studio', 'onetake_looks.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def test_each_page_gets_its_own_look_paused_and_forced():
    yaml = pytest.importorskip('yaml')
    L = _looks()
    assert set(L.PAGE) == {'blox', 'ps2', 'vhs', 'trip', 'ascii', 'glitch'} and L.POST <= set(L.PAGE)
    t = {x['campaign']: x for x in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if x.get('style') == 'onetake'}
    for look, (page, camp) in L.FOR.items():
        x = t[camp]
        assert x.get('paused') is True and x['per_night'] == 1                            # until Dylan has seen the samples
        assert x.get('mix') == {'look': {look: 1}}                                         # always the page's own look
        q = (yaml.safe_load(_rd('campaigns', camp, 'config.yaml')).get('selection') or {}).get('style_quota') or {}
        assert 'onetake' not in q                                                          # slots come when Dylan approves
        assert page in _rd('docs', 'brain', 'accounts.md')
    assert not t['lowpoly_stories'].get('mix') and not t['cq_band'].get('mix')              # what.if.town and the band keep blox


def test_a_look_is_never_dice_and_its_worlds_exist():
    o = _mod(); L = _looks(); page = _rd('studio', 'animkit', 'skills', 'blox', 'onetake.html')
    src = _rd('studio', 'onetake_video.py')
    assert "K.FORCED.get('look')" in src and "K.pick('look', [look], r)" in src           # one-option menu: the learner leaves it alone
    for look, ws in L.WORLDS.items():
        assert set(ws) <= set(o.WORLDS) and len(ws) >= 6, look
    assert not [w for w in o.pool_for('blox') if o.WORLDS[w].get('liminal')]               # what.if.town's routes are unchanged
    assert set(L.LIMINAL) == {w for w in o.WORLDS if o.WORLDS[w].get('liminal')}
    for k in ('aspect', 'fogk', 'snap', 'lens'): assert 'SPEC.' + k in page, k
    assert "LOOK === 'trip'" in page and 'uKal' in page                                     # trip.html's perception pass
    song = _song()
    for seed in range(20):
        r = random.Random(seed); pool = o.pool_for('vhs'); opening = r.choice(pool)
        p = o.plan(song, 40.0, r.choice([5, 6]), r, opening, pool=pool)
        assert all(s['name'] in pool for s in p['scenes'])


def test_the_new_captions_keep_each_pages_credit_and_no_bait():
    L = _looks()
    for look, (page, camp) in L.FOR.items():
        blocks = [x.strip() for x in _rd('campaigns', camp, 'captions', 'onetake.txt').split('\n---\n')]
        assert len(blocks) >= 5
        for blk in blocks:
            hook, credit = blk.split('\n')
            assert credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')
            assert len(re.findall(r'#\w+', credit)) <= 5
            assert not re.search(r'comment|tag a|follow|like if|share|link in bio|save|\?$', hook, re.I)


def _plan():
    return dict(start=40.0, dur=1.0, scenes=[dict(name='mall', t0=0.0, t1=0.5), dict(name='pool', t0=0.5, t1=1.0, stunt='push', sd=0.3, side=1)])


@pytest.mark.parametrize('look', ['ps2', 'vhs', 'glitch'])
def test_the_frame_passes_keep_the_screen_size(look):
    np = pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('PIL')
    L = _looks(); fin = L.finisher(look, _plan(), dict(credit_text='\u266a Talk \u2014 Close Quarters'), 5, None)
    rng = np.random.default_rng(1); a = (rng.random((1920, 1080, 3)) * 255).astype(np.uint8)
    outs = [fin(a, i) for i in range(0, 30, 3)]                                             # holds, the stunt, the landing
    for o in outs: assert o.shape == (1920, 1080, 3) and o.dtype == np.uint8
    assert L.heat(_plan(), 0.35) > 0.5 and L.heat(_plan(), 0.1) == 0 and L.landing(_plan(), 0.52) is not None
    if look == 'vhs': assert fin.stamp(0.1).endswith(' PM') and fin.clock[1] > fin.clock[0]           # the camcorder clock moves on at every world


def test_the_ascii_look_is_the_terminal_pages_own_layout():
    src = _rd('studio', 'coverviz', 'flight.py')
    assert 'from shade import letters' in src and '# ---' in src and 'CELL, GRID = (9, 16), (60, 120)' in src
    assert "'@ascii.terminal.dreams'" in _rd('studio', 'onetake_looks.py')
    assert "sat=1.1, contrast=1.05, haze=((255, 190, 120), 0.10)" in _rd('studio', 'listen_video.py')  # the ps2 look copies the retro page's `sa` grade
