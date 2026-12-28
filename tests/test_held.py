"""studio/held_video.py: the real line, the real timetable, and a song that stops exactly where the train does."""
import re, sys
from pathlib import Path
import pytest
np = pytest.importorskip("numpy"); pytest.importorskip("soundfile"); pytest.importorskip("librosa")
import yaml
REPO = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(REPO / "studio"), str(REPO / "studio" / "mathviz")]
import held_video as H


@pytest.fixture(scope="module")
def ride(): return H.Ride(1)


def test_the_l_is_the_l(ride):
    tt, n = H.timetable(H.NIGHTS['L']['ends'], len(H.L))
    assert len(H.L) == 24 and n > 200 and tt[-1] == 37 and tt[ride.h] == 28 and H.L[ride.h][0] == 'Bedford Av'
    b = ride.bt; assert all(y - x >= 1 for x, y in zip(b, b[1:])) and all(x * 2 == int(x * 2) for x in b)


def test_the_clock_and_the_hold(ride):
    F = ride.spec['F']; a, z = (int(q * H.BEAT * H.FPS) + 1 for q in ride.held)
    assert F[0]['clock'] == 20 and len({f['x'] for f in F[a:z - 1]}) == 1 and F[z + 30]['x'] > F[z]['x'] and F[a]['clock'] > 0 > F[z]['clock']      # it stands still, and the clock passes zero meanwhile
    assert abs(ride.t0 + ride.held[0] * H.BEAT - H.NIGHTS['L']['resume']) < 1e-9      # the song goes on from the sample it stopped at
    on = (H.NIGHTS['L']['resume'] - H.PHASE) / H.BEAT; assert abs(on - round(on)) < .01
    assert [f['strike'] for f in F if 'strike' in f][0] == '28.7'


def test_wired_and_live():
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8")
    assert "VISUAL['held'] = 'held_video.py'; WHOLE |= {'held'}" in src and re.search(r"OWN_SOUND \|= \{[^}]*'held'", src)
    assert re.findall(r"^(?:NIGHTS = \{|          )'(\w+)': dict\(line=", (REPO / "studio" / "held_video.py").read_text(encoding="utf-8"), re.M) == [k for k, v in H.NIGHTS.items() if not v.get('soon')]      # one marked soon is never made by the nightly
    t = [x for x in yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))["targets"] if x["style"] == "held"]
    assert len(t) == 1 and t[0]["campaign"] == "nyc_daily" and not t[0].get("paused")
    cap = (REPO / "campaigns" / "nyc_daily" / "captions" / "held.txt").read_text(encoding="utf-8")
    assert len([b for b in cap.split('---') if b.strip()]) >= 4 and not re.search(r"comment|tag a|like if|follow|share", cap.lower())


@pytest.fixture(scope="module")
def seven(): return H.Pass(1)


def test_the_7_is_the_7(seven):
    """Two real trips: the 5:29 local and the 5:31 express, which passes it just before 90 St and is home first."""
    n = [s[0] for s in H.S7]; assert len(n) == 20 and not {'52 St', '69 St'} & set(n) and [k for k, _ in seven.SKIP] == ['52 St', '69 St'] and n[10:13] == ['46 St-Bliss St', '61 St-Woodside', '74 St-Broadway']
    assert seven.tl[-1] == 41.5 and seven.te[-1] == 37 and seven.lead == 2.5
    m = np.arange(3, 37, .01); gap = np.interp(m - 2, seven.te, seven.ke) - np.interp(m, seven.tl, seven.kl); at = np.interp(m[np.argmax(gap > 0)], seven.tl, range(20)); assert n.index('82 St-Jackson Hts') < at < n.index('90 St-Elmhurst Av')
    assert abs((seven.te[-1] + 2) * seven.per * H.BEAT - 20) < 1e-9 and abs(seven.HOME * H.BEAT - 21.33) < .01


def test_the_7_on_screen(seven):
    F = seven.spec['F']; names = [f['name'] for f in F]; assert [k for k in ('52 St', '61 St \u2013 Woodside', '69 St') if k in names] == ['52 St', '61 St \u2013 Woodside', '69 St']
    i = names.index('52 St'); assert '46 St \u2013 Bliss St' not in names[i:] and '61 St \u2013 Woodside' not in names[names.index('69 St'):]      # a name never comes back
    assert 'at2' not in F[0] and any(f['sing'] and f['sing'][-1][1] for f in F)
    assert not any(f['sing'] and f['say'] for f in F) and F[-1]['strike'] == '21.3'


def test_the_station_is_under_maintenance(seven):
    """Dylan, 2026-12-23: the line is "that station is under maintenance"; its words are where lines.json has them, and the gate is shut on its last s."""
    import json
    said = [w for l in json.loads((REPO / "studio" / "songs" / "subway-maintenance" / "lines.json").read_text(encoding="utf-8")) for w in l[1] if 106.4 < w[1] < 110.8]
    assert [tuple(w) for w in said] == seven.SING and ' '.join(w for w, _ in said) == 'that station is under maintenance'
    F = seven.spec['F']; hit = next(f['b'] for f in F if f.get('gate', 0) > .95); assert abs(hit - seven.SLAM) < .06 and abs(seven.RESUME + (seven.SLAM - seven.HOME) * H.BEAT - 110.8) < .03
    assert not any('gate' in f for f in F if f['b'] < seven.HOME + 4) and F[-1]['pig'][0] > F[0]['x'] and F[-1]['say'] == ['the pigeon', 'took the express']


def test_the_night_only_offers_live_films_not_made_yet():
    """Run, not read: a merge once dropped the function held_ok calls, and only the nightly would have noticed."""
    from tests.test_nightly import N
    live = [k for k, v in H.NIGHTS.items() if not v.get('soon')]; past = [dict(style='held', knobs=dict(night=k)) for k in live]
    assert N['held_nights']() == set(live) and N['held_ok']('subway-maintenance', []) and not N['held_ok']('subway-maintenance', past) and not N['held_ok']('talk', [])
    assert N['style_menu']({}, 'held')[0]['night'] == sorted(live) and N['style_menu'](dict(nightly=past), 'held')[0]['night'] == []


def test_the_7_has_its_own_captions():
    from src.cli import BANK_KNOBS
    c = (REPO / "campaigns" / "nyc_daily" / "captions" / "held-7.txt").read_text(encoding="utf-8")
    assert "night" in BANK_KNOBS and len([b for b in c.split('---') if b.strip()]) >= 4 and 'ltrain' not in c and not re.search(r"comment|tag a|like if|follow|share", c.lower())
