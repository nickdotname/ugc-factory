"""@nyc.daily.aesthetic's told films (style whatif, 2026-12-28): each film's words, reading, shots and drop agree. No numpy needed."""
import glob, json, os, re
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = os.path.join(REPO, 'studio', 'whatif'); NAMES = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(W, '*.json')))


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as f: return f.read()


def test_not_a_nightly_style():
    assert not re.search(r'style:\s*whatif', _rd('studio', 'nightly.yaml'))


@pytest.mark.parametrize('name', NAMES)
def test_film(name):
    F = json.loads(_rd('studio', 'whatif', name + '.json')); js = _rd('studio', 'animkit', 'skills', 'whatif', 'films', F.get('js', name) + '.js'); R = {w['id']: w for w in (json.loads(_rd('studio', 'whatif', 'reads', name, 'words.json')) if any(s['words'] for s in F['film']) else [])}; t = 0
    for s in F['film']:
        n = s['half'] * F['beat'] / 2
        if s['words']: assert R[s['id']]['dur'] <= n + .12 and os.path.exists(os.path.join(W, 'reads', name, s['id'] + '.ogg')), f"{s['id']}: the line is longer than its shot"
        if s['id'] == F['drop_shot']: drop = t
        if s['id'] not in ('title', 'end') and 'const shots' in js: assert re.search(r'\n    %s\(u, d(, t)?\)' % s['id'], js), f"no shot {s['id']}"
        for k, i in s.get('cue', {}).items(): assert 0 <= i < len(s['words']) and 'spec.cue.' + k in js
        assert s.get('break', 0) < max(1, len(s['words'])); t += n
    assert 15 <= t <= (46 if F.get('song_cuts') else 38) and (F.get('song_cuts') or F['drop'] - drop >= 0)
    assert set(re.findall(r'spec\.cue\.(\w+)', js)) <= {k for s in F['film'] for k in s.get('cue', {})}
    assert '@close__quarters' in F['credit'] and os.path.isdir(os.path.join(REPO, 'studio', 'songs', F['song']))


@pytest.mark.parametrize('name', NAMES)
def test_captions(name):
    blocks = _rd('campaigns', 'nyc_daily', 'captions', f'whatif-{name}.txt').split('\n---\n'); assert len(blocks) >= 4
    for b in blocks: assert '{name}' in b and '@close__quarters' in b and not re.search(r'comment|tag a|follow|share this', b, re.I)


@pytest.mark.parametrize('name', NAMES)
def test_song_part(name):
    """the sung words on screen are confirmed ones, in their order; the song is only ever cut on its own beat grid"""
    F = json.loads(_rd('studio', 'whatif', name + '.json')); clean = lambda s: re.sub(r"[^a-z' ]", '', s.lower().replace('f***', 'fuck')).split()
    if F.get('sung'):
        said = [w for L, _ in F['sung'] for w, _t in L]; ok = [' '.join(clean(x['text'].replace('\n', ' '))) for x in json.loads(_rd('studio', 'lyrics_confirmed.json'))['songs'][F['song']]]; assert any(' '.join(clean(' '.join(said))) in x for x in ok)
    if F.get('song_cuts'):
        import bisect; bt = json.loads(_rd('studio', 'songs', F['song'], 'song.json'))['beat_times']; C = F['song_cuts']; mean = (bt[-1] - bt[0]) / (len(bt) - 1)
        def pos(t):
            if t < bt[0]: return (t - bt[0]) / mean                  # an intro before the first beat that was found
            i = min(max(bisect.bisect(bt, t) - 1, 0), len(bt) - 2); return i + (t - bt[i]) / (bt[i + 1] - bt[i])
        for (a0, b0), (a1, b1) in zip(C, C[1:]): d = pos(b0 + a1 - a0) - pos(b1); assert abs(d - round(d)) < .13, ('a cut is off the beat', a1, d)


def test_told_blocks():
    """a film with "cut" is told by one person: every cut exists in the readings (studio/whatif/cut.py)"""
    for n in NAMES:
        F = json.loads(_rd('studio', 'whatif', n + '.json'))
        for s in F['film']:
            for b, i, j, *_o in s.get('cut', ()):
                script, block = (b if '-' in b else F['tell'] + '-' + b).rsplit('-', 1); R = {x['id']: x for x in json.loads(_rd('studio', 'whatif', 'tell', 'out', script + '.json'))}
                assert 0 <= i <= j < len(R[block]['words']) and R[block]['heard'] > .9


def test_pigeon():
    """the pigeon's day: its shots and its finish agree on the lengths, the drop starts the fifth shot, the words are its own"""
    a, b = _rd('studio', 'pigeon', 'shots.py'), _rd('studio', 'pigeon_video.py'); g = lambda s: re.search(r'^DUR = (\[[^]]+\])', s, re.M).group(1)
    assert g(a) == g(b) and abs(sum(json.loads(g(a))) - 36) < .01 and "'myth-of-sisyphus', 40.50, 4" in b
