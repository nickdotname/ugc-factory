"""studio/songcity_video.py (dylancantor23, style `songcity`): every claim on screen is read from the project file."""
import json, os, random, re, sys
from pathlib import Path
import pytest
REPO = Path(__file__).resolve().parents[1]
for p in ('studio', 'studio/mathviz'): sys.path.insert(0, str(REPO / p))
C = pytest.importorskip('songcity_video')

SONGS = REPO / 'studio' / 'songs'


def _plan(slug, seed=3, want=60.0): return C.plan(str(SONGS / slug), seed, want)


@pytest.mark.parametrize('slug', ['talk', 'prologue'])
def test_buildings_windows_and_counts_are_the_projects(slug):
    spec, t0 = _plan(slug); P = json.loads((SONGS / slug / 'project_hits.json').read_text()); spb = 60 / P['tempo']
    on = [t for t in P['tracks'] if t['on'] and (t.get('notes') or t.get('hits'))]
    assert spec['tracks'] == len(spec['builds']) == len(on)
    assert [b['name'] for b in spec['builds']] == [C.clean(t['name']) for t in on]
    b0 = round((t0 - P['offset_sec']) / (4 * spb * P['scale'])); n = spec['bars']
    evs = [[(e[0], 1) for e in (t.get('notes') or t['hits'])] for t in on]
    assert spec['played'] == sum(1 for ev in evs for x, _ in ev if b0 * 4 <= x < (b0 + n) * 4 - 1e-3)
    for b, ev in zip(spec['builds'], evs):                       # every window is a hit of that very track, at its own time
        beats = [x for x, _ in ev]; assert b['total'] == len(beats)
        for floor, step, t, _v in b['hits']:
            beat = t / (spb * P['scale']) + b0 * 4; assert min(abs(beat - x) for x in beats) < 0.01
            assert (floor, step) == divmod(int(t / spec['bar'] * 16 + 0.35), 16)
    for s in spec['stages']: assert s['n'] == sum(1 for t in on if C.DISTRICT.get(t['role']) == s['q'])


def test_parts_come_in_one_after_another_and_each_is_playing():
    import breakdown_video as B
    spec, t0 = _plan('talk'); lv = B.levels(str(SONGS / 'talk')); bars = [s['bar'] for s in spec['stages']] + [spec['allbar'], spec['bars']]
    assert spec['stages'][0]['q'] == 'DRUMS' and bars == sorted(set(bars)) and 14 <= spec['dur'] <= 23
    for s, end in zip(spec['stages'], bars[1:]): assert B.playing(lv, C.STEM[s['q']], t0 + s['bar'] * spec['bar'], t0 + end * spec['bar'])


def test_a_song_without_a_project_or_with_thin_parts_is_left_out():
    assert _plan('silver-and-gold') is None and C.choose(str(SONGS / 'full-ride'), 40.0) is None


def test_no_words_claim_who_made_it():
    words = ' '.join(sum(C.ASKS.values(), [])) + (REPO / 'campaigns/cq_producer/captions/songcity.txt').read_text()
    assert not re.search(r'\b(I|we|my|our)\b (made|built|wrote|coded|played|mixed)', words, re.I)
    assert '2025' not in C.clean('46-Audio 12 [2025-04-22 164541] (Freeze)') and C.clean('46-Audio 12 [2025-04-22 164541] (Freeze)') == '46-Audio 12'


def test_live_in_producers_place_as_trial_reels():
    import yaml
    rd = lambda p: yaml.safe_load((REPO / p).read_text())
    targets = {x['style']: x for x in rd('studio/nightly.yaml')['targets'] if x['campaign'] == 'cq_producer'}
    t = targets['songcity']; assert not t['paused'] and t['per_night'] == 1 and t['trial'] is True and targets['producer']['per_night'] == 0
    c = rd('campaigns/cq_producer/config.yaml'); q = c['selection']['style_quota']
    assert q == {'breakdown': 1, 'sides': 1, 'songcity': 1} and sum(q.values()) == c['posting']['posts_per_day'] == 3
    wf = (REPO / '.github/workflows/studio.yml').read_text(); assert wf.count('songcity') >= 2        # the 3D kit and the separator
