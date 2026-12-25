"""'the comments are the mayor' (style mayor, what.if.town, 2026-12-24): the wiring, the read, noon on the drop, the laws."""
import os, re, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
import mayor_days as D, mayor_video as M, townlaw_video as T

PER = 60 / 136.77
READY = [k for k, v in D.STORIES.items() if not v.get('draft')]


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f: return f.read()


KIT = _rd('studio', 'animkit', 'skills', 'blox', 'mayor_kit.js'); PAGE = _rd('studio', 'animkit', 'skills', 'blox', 'law.html')
block = lambda a, b, s=KIT: s[s.index(a):s.index(b, s.index(a))]


def spoken(st):
    """The day as it will be built, with the kept read's own times and no sound files."""
    todo = iter(M.lines(st['read'])) if st.get('read') else None
    def speak(text, **k):
        a, b, ws = next(todo); return 'x.wav', b - a, ws
    return T.build(st, '/tmp', speak if todo else None, PER)


def test_wired_and_paused():
    n = _rd('studio', 'nightly.py'); assert "VISUAL['mayor'] = 'mayor_video.py'" in n
    for name in ('STORY', 'WHOLE', 'SPEAKS', 'OWN_CREDIT', 'SUBJECT'): assert "'mayor'" in re.search(r'^%s = \{[^\n]*' % name, n, re.M).group(0)
    yaml = pytest.importorskip('yaml'); t = [x for x in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if x.get('style') == 'mayor']
    assert len(t) == 1 and t[0]['paused'] is True and 'mayor' not in yaml.safe_load(_rd('campaigns', 'lowpoly_stories', 'config.yaml'))['selection']['style_quota']
    for bank in ['mayor'] + ['mayor-' + k for k in READY]:
        blocks = _rd('campaigns', 'lowpoly_stories', 'captions', bank + '.txt').strip().split('\n---\n'); assert len(blocks) >= 4
        for b in blocks: hook, credit = b.strip().split('\n'); assert '{name}' in credit and not re.search(r'comment|tag a|follow|like if|share this', hook, re.I)


def test_the_read_says_what_day_one_says():
    ls = M.lines('ep1'); said = [b for b in D.STORIES['ep1']['beats'] if not b[3].get('mute')]; assert len(ls) == len(said) == 9
    for (a, b, ws), beat in zip(ls, said):
        assert [re.sub(r'\W', '', w[0]).lower() for w in ws] == [re.sub(r'\W', '', w).lower() for w in T.BV.clean(beat[1]).split()]
        assert 0 <= ws[0][1] < .1 and ws[-1][2] <= b - a + .01 and not any('[' in w[0] for w in ws)
    assert [b[0] for b in said] == ['blue', 'red'] * 4 + ['blue']


@pytest.mark.parametrize('day', list(D.STORIES))
def test_a_day_builds_and_noon_is_the_drop(day):
    st = D.STORIES[day]; sp, voices, sounds, hush = spoken(st); noon = sp['quiet'][0]
    assert abs(sp['song_t0'] + noon - st['cue'][0]) < .01                                       # the second the law starts is the second of the drop
    assert 18 <= sp['dur'] <= 34 and (day != 'ep1' or 26 <= sp['dur'] <= 30.05)
    assert all(abs(a['t1'] - b['t0']) < .2 and a['t1'] > a['t0'] for a, b in zip(sp['shots'], sp['shots'][1:]))
    n = [s for s in sp['shots'] if s['do'] == 'noon']; assert len(n) == 1 and n[0]['t0'] < noon + st['strikes'][0] - .5 and n[0]['t1'] > noon + 1.5       # one take, through it
    assert all(w['c'] in ('red', 'blue') for w in sp['words']) and max(w['t1'] for w in sp['words'] if w['t0'] < noon) <= noon + st['strikes'][0] + .01      # nobody talks over the clock
    assert sp['shots'][-1]['do'] == 'stamp' and sp['cards'][0]['lines'] == ['TOP COMMENT', '*IS THE LAW', 'TOMORROW'] and sp['shots'][-1]['t1'] - sp['shots'][-1]['t0'] >= 2.5
    import sfx; assert {x[0] for x in sounds} <= set(sfx.NAMES)
    bits = set(re.findall(r'^  (\w+)\(x, [zy]', block('const BITS = {', '\n};'), re.M)); shots = set(re.findall(r'^  (\w+)\(sh, s, u, d', KIT, re.M))
    for s in sp['shots']:
        assert s['do'] in shots and s.get('law', 'none') in list(D.LAWS) + ['none']
        for b in s.get('who', []): assert b[0] in bits and (len(b) < 5 or b[4].get('law', 'none') in list(D.LAWS) + ['none'])
        once = [b[0] for b in s.get('who', []) if b[0] != 'man']; assert len(once) == len(set(once)), once


def test_the_strikes_are_on_the_record():
    pytest.importorskip('numpy'); hits = [h[0] for h in T.drum_hits(os.path.join(REPO, 'studio', 'songs', 'myth-of-sisyphus'), 36, 46)]
    for s in D.STRIKES + [0]: assert min(abs(h - D.DROP - s) for h in hits) < .03, s


def test_every_law_is_drawn_and_written_down():
    kit = set(re.findall(r'^  (\w+): \{', block('const LAWS = {', '\n};'), re.M)) - {'none'}; assert kit == set(D.LAWS) and len(kit) >= 10
    doc = _rd('docs', 'brain', 'playbooks', 'mayor-day.md')
    for k in kit: assert '| `%s` |' % k in doc and all(D.LAWS[k])


def test_every_pose_and_face_exists():
    pose = lambda s: set(re.findall(r'(?:^  |\}\), |, )(\w+): \([^)]*\) => \(\{', s, re.M)); poses = pose(block('const POSE = {', '};\nconst zero', PAGE)) | pose(block('Object.assign(POSE, {', '});\nconst band'))
    faces = set(re.findall(r"'(\w+)'", block('const F2 = {}', 'F2[m]', PAGE)))
    used = lambda key: {w for e in re.findall(r'\b' + key + r"(?:: | = )([^,};]*(?:\[[^\]]*\][^,};]*)*)", KIT) for w in re.findall(r"'([a-z0-9]+)'", re.sub(r"(===|!==) '\w+'", '', e))} - {'red', 'blue'}
    assert used('pose') <= poses, used('pose') - poses
    assert used('face') <= faces, used('face') - faces


def test_no_names_no_party_nothing_copied():
    text = ' '.join(b[1] for st in D.STORIES.values() for b in st['beats']) + ' '.join(re.findall(r"(?:signM\(\w+, |signTex\()'([^']*)'", KIT))
    assert not re.search(r'roblox|minecraft|democrat|republican|labour|tory|trump|biden|follow|tag a', text, re.I) and all(len(' '.join(b[1] for b in st['beats']).split()) <= 60 for st in D.STORIES.values())
