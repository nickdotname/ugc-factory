"""lyricworld (2026-12-19): the song's lyrics built into the blox town. The wiring, the shot plan and the page."""
import importlib.util, json, os, re, subprocess, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SONG = os.path.join(REPO, 'studio', 'songs', 'wont-be-the-same-again')


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f:
        return f.read()


def _mod():
    sys.path.insert(0, os.path.join(REPO, 'studio'))
    spec = importlib.util.spec_from_file_location('lyricworld_video', os.path.join(REPO, 'studio', 'lyricworld_video.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


def _plan(m, t0=42.02, t1=65.37, order=None):
    pytest.importorskip('numpy'); pytest.importorskip('soundfile')
    with open(os.path.join(SONG, 'song.json'), encoding='utf-8') as f: song = json.load(f)
    return m.plan(SONG, song, t0, t1, order or m.STAGINGS, 'red')


def test_wired_but_not_live():
    n = _rd('studio', 'nightly.py')
    assert "VISUAL['lyricworld'] = 'lyricworld_video.py'" in n and "'lyricworld'" in re.search(r'^NEEDS_WORDS = [^\n]*', n, re.M).group(0)
    for name in ('WHOLE', 'OWN_CREDIT'):
        assert "'lyricworld'" in re.search(r'^%s = \{[^\n]*' % name, n, re.M).group(0)
    assert "'lyricworld'" not in re.search(r'^SPEAKS = \{[^\n]*', n, re.M).group(0)      # the song is the sound: no voice-over
    assert "'lyricworld'" in re.search(r'^OWN_SOUND = \{[^\n]*', n, re.M).group(0)    # never made instrumental: the words are the sung ones
    yaml = pytest.importorskip('yaml')
    ts = [x for x in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if x.get('style') == 'lyricworld']
    assert {t['campaign'] for t in ts} == {'lowpoly_stories', 'cq_band'}
    assert all(t.get('paused') is True and t['per_night'] == 1 for t in ts)            # live only after Dylan has seen a sample
    for camp in ('lowpoly_stories', 'cq_band'):
        assert 'lyricworld' not in (yaml.safe_load(_rd('campaigns', camp, 'config.yaml'))['selection'].get('style_quota') or {})
    assert "'lyricworld': ['open', 'palette', 'light']" in _rd('scripts', 'dash_data.py')
    assert all('lyricworld' in l for l in _rd('.github', 'workflows', 'studio.yml').splitlines() if 'tubes|blox' in l)


def test_captions_credit_the_song_and_ask_for_nothing():
    for camp in ('lowpoly_stories', 'cq_band'):
        blocks = [b.strip() for b in _rd('campaigns', camp, 'captions', 'lyricworld.txt').split('\n---\n')]
        assert len(blocks) >= 4
        for b in blocks:
            hook, credit = b.split('\n')
            assert credit.startswith('\U0001F3A7 {name} \u2013 @close__quarters #')
            assert not re.search(r'comment|tag a|follow|like if|share this|\?', hook, re.I)


def test_rows_fit_their_place():
    m = _mod()
    assert m.rows_for(['WON\'T', 'BE', 'THE', 'SAME', 'AGAIN'], 8) == [["WON'T", 'BE'], ['THE', 'SAME'], ['AGAIN']]
    assert m.rows_for(['HEAVYWEIGHT'], 8) is None and m.rows_for(['HEAVYWEIGHT'], 13) == [['HEAVYWEIGHT']]
    assert m.clean('"Yeah,') == 'YEAH' and m.clean("don\u2019t.") == "DON'T" and m.clean('...') == ''
    assert len(m.STAGINGS) >= 8 and set(m.MAXROW) == set(m.STAGINGS)


def test_plan_follows_the_sung_lines():
    m = _mod(); start, sp = _plan(m)
    shots = sp['shots']
    assert m.MIN_LEN <= sp['dur'] <= m.MAX_LEN and sp['fin']['t0'] <= sp['dur'] - 3.0
    assert shots[0]['t0'] == 0 and all(abs(a['t1'] - b['t0']) < 1e-6 for a, b in zip(shots, shots[1:]))
    assert all(a['st'] != b['st'] for a, b in zip(shots, shots[1:]))                    # never the same staging twice running
    assert len({s['st'] for s in shots}) >= 7 and shots[0]['st'] == m.STAGINGS[0]
    import sync_check
    sung = {(m.clean(w), round(t - start, 3)) for _, ws in sync_check.load_lines(SONG) for w, t in ws}
    for s in shots:
        ws = [w for row in s['rows'] for w in row]
        assert 1 <= len(s['rows']) <= 3 and all(sum(len(w['w']) for w in r) + len(r) - 1 <= m.MAXROW[s['st']] for r in s['rows'])
        assert all((w['w'], w['t']) in sung for w in ws)                                # the real words at their real times
        assert s['t0'] <= ws[0]['t'] <= s['t0'] + 0.3 or s is shots[0]                  # the cut is on the line's first word
        assert s['slot'] in (0, 1) and sum(w['k'] for w in ws) <= 2
    assert [w['w'] for w in sp['fin']['title'][-1]] == ['CLOSE', 'QUARTERS']


def test_no_lyrics_is_a_skip_not_a_failure():
    pytest.importorskip('numpy'); pytest.importorskip('soundfile')
    cmd = [sys.executable, os.path.join(REPO, 'studio', 'lyricworld_video.py'), SONG, '5', '/tmp/lyricworld-none.mp4']
    r = subprocess.run(cmd, env=dict(os.environ, CQ_LYRICS='none', CQ_WINDOW='42,65'), capture_output=True, text=True)
    assert r.returncode == 3 and 'not rendered' in r.stdout
    r = subprocess.run(cmd, env=dict(os.environ, CQ_WINDOW='0.0,9.0'), capture_output=True, text=True)        # before the first line
    assert r.returncode == 3 and 'not rendered' in r.stdout


def test_the_page_shares_the_story_kit_and_no_game_assets():
    sys.path.insert(0, os.path.join(REPO, 'studio', 'animkit', 'skills', 'blox'))
    spec = importlib.util.spec_from_file_location('build_lyrics', os.path.join(REPO, 'studio', 'animkit', 'skills', 'blox', 'build_lyrics.py'))
    b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
    html = b.page()
    assert b.MARK not in html and html.count('function avatar(') == 1 and html.count('const SPEC = __SPEC__') == 1
    assert "addSet('town'" not in html                                                  # the kit only, not the story's sets
    m = _mod()
    for st in m.STAGINGS: assert "'%s0'" % st in html or "('%s')" % st in html or st in html
    assert not re.search(r'minecraft|mojang|roblox\.com|\.png|\.jpg|https?://', _rd('studio', 'animkit', 'skills', 'blox', 'lyrics.html'), re.I)
