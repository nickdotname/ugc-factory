"""what.if.town's town-law stories (style townlaw, 2026-12-23): the wiring, the timing, the arithmetic."""
import os, re, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
import townlaw_stories as L, townlaw_video as T


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f: return f.read()


def test_wired_and_paused():
    n = _rd('studio', 'nightly.py'); assert "VISUAL['townlaw'] = 'townlaw_video.py'" in n
    for name in ('STORY', 'WHOLE', 'SPEAKS', 'OWN_CREDIT', 'SUBJECT'): assert "'townlaw'" in re.search(r'^%s = \{[^\n]*' % name, n, re.M).group(0)
    yaml = pytest.importorskip('yaml'); t = [x for x in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if x.get('style') == 'townlaw']
    assert len(t) == 1 and t[0]['paused'] is True and t[0]['campaign'] == 'lowpoly_stories'
    assert 'townlaw' not in yaml.safe_load(_rd('campaigns', 'lowpoly_stories', 'config.yaml'))['selection']['style_quota']
    for bank in ['townlaw'] + ['townlaw-' + k for k in T.READY()]: blocks = _rd('campaigns', 'lowpoly_stories', 'captions', bank + '.txt').split('\n---\n'); assert len(blocks) >= 4
    for blk in [b for bank in ['townlaw'] + ['townlaw-' + k for k in T.READY()] for b in _rd('campaigns', 'lowpoly_stories', 'captions', bank + '.txt').split('\n---\n')]:
        hook, credit = blk.strip().split('\n'); assert '{name}' in credit and not re.search(r'comment|tag a|follow|like if|share this', hook, re.I)


@pytest.mark.parametrize('story', T.READY())
def test_a_ready_story_builds(story):
    per = 60 / 122; sp, voices, sounds, hush = T.build(story, '/tmp', None, per); acts = set(re.findall(r'^  (\w+)\(sh, s, u, d', _rd('studio', 'animkit', 'skills', 'blox', 'law_actions.js'), re.M))
    assert 18 <= sp['dur'] <= 42 and sp['shots'][0]['t0'] == 0 and abs(sp['shots'][-1]['t1'] - sp['dur']) < .02
    assert all(abs(a['t1'] - b['t0']) < .2 and a['t1'] > a['t0'] for a, b in zip(sp['shots'], sp['shots'][1:])) and {s['do'] for s in sp['shots']} <= acts
    assert L.STORIES[story]['beats'][0][1].lower().startswith('in this town') and len({s['do'] for s in sp['shots']}) >= 10
    import sfx; assert {x[0] for x in sounds} <= set(sfx.NAMES)
    if story == 'hiccups':                                    # every hop of the opening lands on a beat, and so does each launch
        on = lambda x: abs((x - T.LEAD) / per - round((x - T.LEAD) / per)) < .02
        assert all(on(h) for h in sp['shots'][0]['hops']) and all(on(s['t0'] + s['ev']) for s in sp['shots'] if s['do'] in ('hic', 'boo', 'impact'))


def test_drummer_is_on_the_record():
    pytest.importorskip("numpy"); pytest.importorskip("soundfile")
    import json; d = os.path.join(REPO, 'studio', 'songs', 'myth-of-sisyphus'); sp = T.build('drummer', '/tmp', None, .4387)[0]; cue = L.STORIES['drummer']['cue']
    hits = [h[0] for h in T.drum_hits(d, cue[0] - 6, cue[2] + 3)]
    assert max(h for h in hits if h < cue[0] + .1) > cue[0] - .1 and not [h for h in hits if cue[0] + .1 < h < cue[1] - .06 and h not in (116.535, 120.097, 123.21)]
    assert min(abs(h - cue[1]) for h in hits) < .03 and min(abs(h - cue[2]) for h in hits) < .03 and len([h for h in hits if cue[1] - .03 <= h < cue[2] - .05]) >= 7
    roll = next(s for s in sp['shots'] if s['do'] == 'roll'); assert abs(roll['t0'] - sp['quiet'][1]) < .2 and roll['t0'] < sp['quiet'][2] < roll['t1']
    assert 'hiccups' not in T.READY('talk') and L.STORIES['hiccups']['shown'] and 'drummer' in T.READY('myth-of-sisyphus') and json.load(open(os.path.join(d, 'song.json')))['title'] == 'Myth of Sisyphus'


def test_every_script_follows_the_rules():
    assert len(L.STORIES) >= 5
    for name, st in L.STORIES.items():
        text = ' '.join(b[1] for b in st['beats']); assert len(text.split()) <= 120 and st['beats'][0][1].startswith('In this town,')
        assert not re.search(r'roblox|minecraft|comment|follow|pounds|weigh', text, re.I)
        if st.get('draft'): assert {s[0] for b in st['beats'] for s in b[2]} <= set(st['draft']), name       # every picture a draft asks for is described


def test_the_numbers_on_screen():
    assert L.feet(1) == '1 FT' and L.feet(10) == '512 FT' and L.feet(12) == '2,048 FT' and L.feet(17) == '12 MILES'
    assert 2 ** 30 / 5280 < 238900 < 2 ** 31 / 5280 and L.feet(32) == '406,720 MILES'          # 32 is the first jump past the Moon


def test_every_pose_face_place_and_light_the_actions_name_exists():
    """A film once died at its sixth second on a pose nobody had drawn."""
    page, acts = _rd('studio', 'animkit', 'skills', 'blox', 'law.html'), _rd('studio', 'animkit', 'skills', 'blox', 'law_actions.js')
    block = lambda a, b: page[page.index(a):page.index(b, page.index(a))]
    poses = set(re.findall(r'^  (\w+): \(', block('const POSE = {', '};\nconst zero'), re.M)); faces = set(re.findall(r"'(\w+)'", block('const F2 = {}', 'F2[m]'))); places = set(re.findall(r"addPlace\('(\w+)'", page)); lights = set(re.findall(r'^  (\w+): \{ sky', page, re.M))
    used = lambda key: {w for e in re.findall(key + r": ([^,}]*(?:\[[^\]]*\][^,}]*)*)", acts) for w in re.findall(r"'([a-z0-9]+)'", re.sub(r"(===|!==) '\w+'", '', e))} - {'n', 'red'}
    assert used('pose') <= poses, used('pose') - poses
    assert used('face') <= faces, used('face') - faces
    assert set(re.findall(r"place\('(\w+)'", acts)) <= places and set(re.findall(r"place\([^,]+, '(\w+)'", acts)) <= lights


def test_the_capturer_writes_limited_range():
    """its screenshots are full-range JPEG, and ffmpeg keeps that unless it is told: a phone may then show it with crushed blacks"""
    s = _rd('studio', 'animkit', 'kit', 'shoot.mjs')
    assert 'in_range=pc:out_range=tv' in s and "'-color_range', 'tv'" in s and "'-colorspace', 'bt709'" in s
