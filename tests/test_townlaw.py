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
    for blk in _rd('campaigns', 'lowpoly_stories', 'captions', 'townlaw.txt').split('\n---\n'):
        hook, credit = blk.strip().split('\n'); assert '{name}' in credit and not re.search(r'comment|tag a|follow|like if|share this', hook, re.I)


@pytest.mark.parametrize('story', T.READY())
def test_a_ready_story_builds(story):
    per = 60 / 122; sp, voices, sounds, hush = T.build(story, '/tmp', None, per); acts = set(re.findall(r'^  (\w+)\(sh, s, u, d', _rd('studio', 'animkit', 'skills', 'blox', 'law_actions.js'), re.M))
    assert 22 <= sp['dur'] <= 42 and sp['shots'][0]['t0'] == 0 and abs(sp['shots'][-1]['t1'] - sp['dur']) < .02
    assert all(abs(a['t1'] - b['t0']) < .15 and a['t1'] > a['t0'] for a, b in zip(sp['shots'], sp['shots'][1:])) and {s['do'] for s in sp['shots']} <= acts
    assert L.STORIES[story]['beats'][0][1].lower().startswith('in this town') and len({s['do'] for s in sp['shots']}) >= 10
    import sfx; assert {x[0] for x in sounds} <= set(sfx.NAMES)
    if story == 'hiccups':                                    # every hop of the opening lands on a beat, and so does each launch
        on = lambda x: abs((x - T.LEAD) / per - round((x - T.LEAD) / per)) < .02
        assert all(on(h) for h in sp['shots'][0]['hops']) and all(on(s['t0'] + s['ev']) for s in sp['shots'] if s['do'] in ('hic', 'boo', 'impact'))


def test_every_script_follows_the_rules():
    assert len(L.STORIES) >= 5
    for name, st in L.STORIES.items():
        text = ' '.join(b[1] for b in st['beats']); assert len(text.split()) <= 120 and st['beats'][0][1].startswith('In this town,')
        assert not re.search(r'roblox|minecraft|comment|follow|pounds|weigh', text, re.I)
        if st.get('draft'): assert {s[0] for b in st['beats'] for s in b[2]} <= set(st['draft']), name       # every picture a draft asks for is described


def test_the_numbers_on_screen():
    assert L.feet(1) == '1 FT' and L.feet(10) == '512 FT' and L.feet(12) == '2,048 FT' and L.feet(17) == '12 MILES'
    assert 2 ** 30 / 5280 < 238900 < 2 ** 31 / 5280 and L.feet(32) == '406,720 MILES'          # 32 is the first jump past the Moon
