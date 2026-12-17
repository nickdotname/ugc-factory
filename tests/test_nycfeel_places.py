"""studio/nycfeel_places.py: every neighbourhood's lines, stations, els and names belong to its borough (Dylan,
2026-12-17: "Bruh is Greenpoint even the Bronx tho?")."""
import sys
import pytest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "studio"))
import nycfeel_places as PL  # noqa: E402


def test_lines_and_stations_belong_to_the_borough():
    assert len(PL.H) >= 30
    for k, h in PL.H.items():
        assert h['boro'] in PL.BORO_LINES, k
        for st, ln in h['stations']:
            assert ln in PL.BORO_LINES[h['boro']], (k, st, ln)                       # no G in Manhattan, no 7 in Brooklyn
            assert ln in PL.STATION_LINES[st].split(), (k, st, ln)                    # the station is on that line
            assert ln in PL.LINE_COL
        if h['el']:
            street, ln = h['el']
            assert ln in PL.ELS[h['boro']].get(street, '').split(), (k, h['el'])       # the el really runs over that street
        if h['boro'] == 'staten':
            assert all(ln == 'SIR' for _s, ln in h['stations']) and not h['el']


def test_every_borough_has_neighbourhoods_and_names_are_unique():
    for b in PL.BORO_LINES:
        assert len([k for k, h in PL.H.items() if h['boro'] == b]) >= 4, b
    names = [h['name'] for h in PL.H.values()]
    assert len(names) == len(set(names))
    for b in PL.BORO_LINES:                                                           # a station name shown on a card is in one borough only
        mine = {s for h in PL.H.values() if h['boro'] == b for s, _l in h['stations']}
        other = {s for h in PL.H.values() if h['boro'] != b for s, _l in h['stations']}
        assert not (mine & other), (b, mine & other)


def test_scenes_fit_the_place():
    for k, h in PL.H.items():
        if 'el' in h['scenes'] or 'train' in h['scenes']: assert h['el'], k            # no el where there is none
        if 'platform' in h['scenes']: assert h['stations'], k
        if 'boardwalk' in h['scenes']: assert k in ('coney', 'brighton', 'rockaway', 'midland'), k
        if 'plaza' in h['scenes']: assert k == 'midtown'
        if 'chinatown' in h['scenes']: assert k in ('chinatown', 'flushing', 'sunsetpark'), k
        if 'bridge' in h['scenes']: assert k in ('dumbo', 'heights'), k
        assert h['kinds'] and h['shops'] and h['avenues'] and h['sides']
    for k in ('woodside', 'corona', 'pelhambay', 'kingsbridge', 'rockaway', 'brighton', 'coney'):
        assert 'platform' not in PL.H[k]['scenes']                                      # every station there is up on the el


def test_mocap_clips_are_baked_and_credited():
    import json
    np = pytest.importorskip("numpy")
    anim = REPO / "studio" / "planet" / "peds" / "anim"
    idx = json.loads((anim / "index.json").read_text())
    kinds = {v['kind'] for v in idx.values()}
    assert {'walk', 'idle', 'talk'} <= kinds and sum(v['kind'] == 'walk' for v in idx.values()) >= 6
    credits = (anim / "CREDITS.md").read_text()
    assert "mocap.cs.cmu.edu" in credits and "NSF" in credits
    for name, v in idx.items():
        d = np.load(anim / (name + ".npz"))
        n = len(d['rot']); assert d['rot'].shape == (n, 5, 4) and d['dir'].shape == (n, 14, 3) and d['root'].shape == (n, 3)
        assert np.allclose(np.linalg.norm(d['dir'].astype(float), axis=-1), 1, atol=0.01)
        assert v['cmu'] in credits
        if v['kind'] == 'walk':
            assert 1 <= int(d['cycles']) <= 2 and 1.0 < float(d['dist']) < 2.5      # a gait cycle is 1-2.5 hip heights long
            assert 0.7 * FPS_OK(d) <= n / int(d['cycles']) <= 1.6 * FPS_OK(d)            # and lasts 0.7-1.6 s


def FPS_OK(d):
    return int(d['fps'])
