"""The formats of the 2026-12-21 review (detail, math3d, portrait, the `shapes` maths topic): what they claim is true, the
stops are inside the pictures, and nothing is live before Dylan has seen a sample."""
import json, re, sys
from pathlib import Path
import pytest, yaml

REPO = Path(__file__).resolve().parent.parent
for p in ('studio', 'studio/mathviz', 'studio/csviz'): sys.path.insert(0, str(REPO / p))
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|save this|link in bio)\b", re.I)


def test_new_formats_wait_for_a_sample():
    cfg = yaml.safe_load((REPO / 'studio' / 'nightly.yaml').read_text())
    for style, camp in (('detail', 'museum_zoom'), ('math3d', 'toon_edits'), ('portrait', 'circle_atlas')):
        ts = [t for t in cfg['targets'] if t['style'] == style]
        assert len(ts) == 1 and ts[0]['campaign'] == camp and ts[0]['per_night'] == 1
        bank = (REPO / 'campaigns' / camp / 'captions' / (style + '.txt')).read_text()
        assert bank.count('---') >= 3 and not BAIT.search(bank)
    if any(t['style'] == 'math3d' and not t.get('paused') for t in cfg['targets']):
        assert 'math3d' in (REPO / '.github' / 'workflows' / 'studio.yml').read_text()


def test_every_detail_is_sourced_and_inside_its_painting():
    works = json.loads((REPO / 'studio' / 'detail' / 'works.json').read_text())['works']
    assert len(works) >= 7 and len({w['key'] for w in works}) == len(works)
    for w in works:
        assert w['src'].startswith('https://') and w['file'].endswith('.jpg') and w['museum'] and w['date'] and not BAIT.search(w['hook'])
        assert 3 <= len(w['stops']) <= 4 and len(w['hook']) <= 48
        for s in w['stops']:
            assert 5 < len(s['say']) <= 54 and not BAIT.search(s['say'])
            if 'turn' not in s: assert 0 < s['x'] < 1 and 0 < s['y'] < 1 and 0.02 < s['w'] <= 0.7


def test_detail_stops_land_on_bars():
    pytest.importorskip('numpy'); pytest.importorskip('cv2'); pytest.importorskip('librosa')
    import detail_video as D
    beats = [(b, b * 15.0) for b in range(40)]                      # 120 bpm at 30 fps: a bar every 60 frames
    cuts = D.timeline(beats, 440, 3)
    assert len(cuts) == 4 and cuts == sorted(set(cuts)) and all(c % 60 == 0 for c in cuts) and cuts[-1] < 440 - 60


def test_math3d_claims_hold():
    import math3d_video as M
    for t, d in M.TOPICS.items():
        M.check(t)
        assert len(d['says']) == 3 and len(d['hook']) <= 42 and not BAIT.search(d['hook'] + d['note'])
    m, dur = M.marks([(b, b * 0.5) for b in range(1, 60)])
    assert m == sorted(set(m)) and len(m) == 4 and all(t % 0.5 == 0 for t in m) and m[0] == 2.0 and m[2] == 8.0 and 12 < dur < 15      # bars where one is near, beats elsewhere
    html = (REPO / 'studio' / 'animkit' / 'skills' / 'math3d' / 'solid.html').read_text()
    assert all(re.search(r'^  %s\(\) \{' % t, html, re.M) for t in M.TOPICS)


def test_portraits_have_their_line_art():
    for w in json.loads((REPO / 'studio' / 'csviz' / 'portraits.json').read_text()):
        f = REPO / 'studio' / 'csviz' / 'faces' / w['key'].replace(':', '_')
        assert Path(str(f) + '.png').exists() and Path(str(f) + '_crop.jpg').exists() and w['who'] and w['museum']
