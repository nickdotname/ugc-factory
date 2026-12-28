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
    F = json.loads(_rd('studio', 'whatif', name + '.json')); js = _rd('studio', 'animkit', 'skills', 'whatif', 'films', name + '.js'); R = {w['id']: w for w in json.loads(_rd('studio', 'whatif', 'reads', name, 'words.json'))}; t = 0
    for s in F['film']:
        n = s['half'] * F['beat'] / 2; assert R[s['id']]['dur'] <= n + .12, f"{s['id']}: the line is longer than its shot"
        assert os.path.exists(os.path.join(W, 'reads', name, s['id'] + '.ogg'))
        if s['id'] == F['drop_shot']: drop = t
        if s['id'] not in ('title', 'end'): assert re.search(r'\n    %s\(u, d, t\)' % s['id'], js), f"no shot {s['id']}"
        for k, i in s.get('cue', {}).items(): assert 0 <= i < len(s['words']) and 'spec.cue.' + k in js
        assert s.get('break', 0) < max(1, len(s['words'])); t += n
    assert 18 <= t <= 26 and F['drop'] - drop >= 0
    assert set(re.findall(r'spec\.cue\.(\w+)', js)) <= {k for s in F['film'] for k in s.get('cue', {})}
    assert '@close__quarters' in F['credit'] and os.path.isdir(os.path.join(REPO, 'studio', 'songs', F['song']))


@pytest.mark.parametrize('name', NAMES)
def test_captions(name):
    blocks = _rd('campaigns', 'nyc_daily', 'captions', f'whatif-{name}.txt').split('\n---\n'); assert len(blocks) >= 4
    for b in blocks: assert '{name}' in b and '@close__quarters' in b and not re.search(r'comment|tag a|follow|share this', b, re.I)
