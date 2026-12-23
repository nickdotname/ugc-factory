"""studio/nycfeel_video.py (style `nycfeel`, nyc.daily.aesthetic): a montage of low-poly New York postcards cut on bars,
one pixel-font line over every scene (Blender, studio/planet/nycgta.py). Checked without Blender: the scene table, the
timeline, the overlay and the registration."""
import re
import sys
from pathlib import Path

import pytest

from src.descriptions import load_bank
from src.platforms import Service

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|send this|watch (till|to) the end|save this|link in bio|drop a)\b", re.I)


def test_bank_credits_the_song_and_asks_nothing():
    path = REPO / "campaigns" / "nyc_daily" / "captions" / "nycfeel.txt"
    bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
    assert len(bank) >= 8
    for d in bank:
        assert "{name}" in d.body and "@close__quarters" in d.body, d.body
        assert not BAIT.search(d.body), d.body
        assert len(re.findall(r"(?<![\w#])#\w+", d.body)) <= 5


@pytest.fixture(scope="module")
def NV():
    pytest.importorskip("numpy")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['nycfeel', '--frames', '0']
    return pytest.importorskip("nycfeel_video")


def make(NV, borough, time, seed=3, t=(30.0, 50.0), line=None):
    import knobs
    knobs.FORCED.update(borough=borough, time=time)
    if line: knobs.FORCED['line'] = line
    try:
        return NV.Video(str(REPO / "studio" / "songs" / "talk"), seed, *t)
    finally:
        for k in ('borough', 'time', 'line'): knobs.FORCED.pop(k, None)


def test_scene_table_matches_the_builder(NV):
    # read, not imported: nycgta.py needs Blender
    src = (REPO / "studio" / "planet" / "nycgta.py").read_text(encoding="utf-8")
    built = {}
    for m in re.finditer(r"@scene\('(\w+)', \(([^)]*)\), shots=\(([^)]*)\)\)", src):
        names = lambda s: tuple(re.findall(r"'(\w+)'", s or ''))
        built[m.group(1)] = (names(m.group(2)), names(m.group(3)))
    assert set(built) == set(NV.SCENES) and len(built) >= 12
    for name, (bor, shots) in NV.SCENES.items():
        assert set(bor) == set(built[name][0]), name
        assert set(shots) == set(built[name][1]), name
        assert all(s in NV.FAMILY for s in shots), name
        assert set(bor) <= set(NV.BOROUGHS)
        assert re.search(r"def build_%s\(r, tname, shot='\w+'\):\n    \"\"\"" % name, src), name
    assert sorted(NV.ORDER) == sorted(NV.SCENES)
    for b in NV.BOROUGHS:                                                            # every borough has a montage
        assert len(NV.scenes_for(b, 'rain')) >= 3, b
    assert {s for s in NV.SCENES if 'mixed' in NV.SCENES[s][0]} == set(NV.SCENES)   # mixed can show any scene
    for t in ('rain', 'clear', 'dusk', 'snow', 'morning'):                           # every time has its light and its grade
        assert "'%s': dict(" % t in src and t in NV.GRADES and t in NV.CLOCK
    # no brands, no words on screens: the builder never writes text into the world
    assert 'body.text' not in src and "'FONT'" not in src and 'TextCurve' not in src


def test_montages_vary_their_cameras(NV):
    import random as _r
    for seed in range(40):
        r = _r.Random(seed); pool = NV.scenes_for('mixed', 'rain'); sc = r.sample(pool, 5)
        sh = NV.pick_shots(sc, r); fam = [NV.FAMILY[s] for s in sh]
        assert all(a != b for a, b in zip(fam, fam[1:])), (sc, sh)                   # never the same kind of camera twice running
        assert fam.count('walk') <= 2


@pytest.mark.parametrize("borough,time", [('brooklyn', 'dusk'), ('mixed', 'rain'), ('subway', 'clear'), ('staten', 'snow'), ('manhattan', 'mixed'), ('queens', 'morning')])
def test_montage_cuts_on_bars(NV, borough, time):
    v = make(NV, borough, time)
    assert 4 <= len(v.shots) <= 6
    assert v.n / NV.FPS <= NV.MAX_SEC + 3
    import beat
    for a, b in zip(v.shots, v.shots[1:]): assert abs(a['t1'] - b['t0']) < 1e-6
    for s in v.shots:
        assert s['scene'] in NV.scenes_for(v.borough, v.time) and s['shot'] in NV.SCENES[s['scene']][1]
        assert s['time'] in NV.GRADES
        bt = beat.beat_of_time(v.song, v.t0 + s['t0'])
        assert abs(bt - 4 * round(bt / 4)) < 0.03, (s, bt)                          # every cut on a bar line
        assert s['t1'] - s['t0'] >= NV.SHOT_SEC - 0.05 or s is v.shots[-1]
    assert v.shots[0]['t0'] == 0.0
    assert v.line in NV.lines_for(v.borough, v.time)


def test_lines_fit_and_ask_nothing(NV):
    seen = set()
    for b in NV.BOROUGHS:
        for t in NV.TIMES:
            for ln in NV.lines_for(b, t):
                seen.add(ln)
                assert ln.startswith('how ') and ln.endswith('...') and ln == ln.lower(), ln
                assert not BAIT.search(ln)
    v = make(NV, 'mixed', 'rain', line='how new york must feel at night...')
    for ln in sorted(seen, key=len)[-3:]:
        v.line = ln; v.overlay = v._overlay()
        x0, y0, x1, y1 = v.text_box
        assert x0 >= 30 and x1 <= NV.W - 30, ln                                     # fits the width
        assert NV.H * 0.15 < (y0 + y1) / 2 < NV.H * 0.27                            # the upper third, like the reference
        assert v.px >= 3                                                            # big enough pixels to read as pixels
    import numpy as np
    a = np.asarray(v.overlay)[..., 3]
    assert a[: int(NV.H * 0.12)].max() == 0 and a[int(NV.H * 0.33):].max() == 0      # only the line (under the HUD clock), nothing else


def nyc_require():
    import yaml
    cfg = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))
    return next(t for t in cfg['targets'] if t['campaign'] == 'nyc_daily' and t['style'] == 'nycfeel').get('require')


def test_registered():
    # read, not imported: importing studio/nightly.py runs the nightly job
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8")
    assert "VISUAL['nycfeel'] = 'nycfeel_video.py'" in src
    assert "'nycfeel': 'format'" in src                                           # the subject nightly freshens (pass 7: the format)
    assert re.search(r"WHOLE = \{[^}]*'nycfeel'", src)
    assert "'nycfeel': ['format', 'hood', 'event', 'borough', 'caption'" in (REPO / "scripts" / "dash_data.py").read_text(encoding="utf-8")
    assert nyc_require() == ['format']                                              # the pre-engine clips are never booked
    import yaml
    cfg = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))
    nyc = {t['style']: t for t in cfg['targets'] if t['campaign'] == 'nyc_daily'}
    assert nyc['nycfeel'].get('paused') and nyc['nycfeel'].get('experiment')    # 2026-12-17: the postcards replaced it (tests/test_postcard.py)
    assert nyc['nyc'].get('paused')                                                 # the old formats
    assert all(t.get('paused') for t in cfg['targets'] if t['campaign'] == 'nyc_daily' and t['style'] not in ('postcard', 'nycdata') and t.get('per_night'))   # 2026-12-21: nycroute retired (per_night 0); 2026-12-18: + nycroute (Dylan saw it)
    camp = yaml.safe_load((REPO / "campaigns" / "nyc_daily" / "config.yaml").read_text(encoding="utf-8"))
    assert sum(camp['selection']['style_quota'].values()) == camp['posting']['posts_per_day'] and set(camp['selection']['style_quota']) == {'postcard', 'nycdata'}      # 2026-12-22: the city's own numbers take one of the two


@pytest.mark.parametrize("borough", ['bronx', 'brooklyn', 'manhattan', 'queens', 'staten', 'subway', 'mixed'])
def test_area_cards_match_the_line(NV, borough):
    # the first live render said "how the bronx must feel in the summer..." over GREENPOINT and FLATBUSH (Brooklyn)
    names = {b: set(NV.HOODS[b]) | {n for sc in NV.SCENE_AREAS.values() for n in sc.get(b, [])} | set(NV.STATIONS.get(b, [])) for b in NV.REAL}
    anywhere = {n for v in NV.ANYWHERE.values() for n in v}
    for a in NV.REAL:                                                               # no place is in two boroughs
        for b in NV.REAL:
            if a < b: assert not (names[a] & names[b]), (a, b, names[a] & names[b])
    for seed in range(12):
        for time in ('rain', 'dusk', 'snow'):
            v = make(NV, borough, time, seed=seed)                              # (a forced lead the borough lacks moves the borough)
            for s in v.shots:
                assert s['boro'] in NV.REAL and v.borough in NV.SCENES[s['scene']][0]
                if v.borough in NV.REAL: assert s['boro'] == v.borough
                assert s['area'] in names[s['boro']] | anywhere, s
                others = set().union(*(names[b] for b in NV.REAL if b != s['boro']))
                assert s['area'] not in others, (v.borough, s)
                if s['scene'] == 'platform': assert s['station'] in NV.STATIONS[s['boro']]
            assert v.areas == [s['area'] for s in v.shots]
            plan = v.plan([0])
            assert [g['boro'] for g in plan['segments']] == [s['boro'] for s in v.shots]   # Blender names its streets and lines from it


def test_lines_fit_the_time(NV):
    for b in NV.BOROUGHS:
        assert not [l for l in NV.lines_for(b, 'snow') if 'summer' in l]
        for t in ('dusk', 'morning'): assert not [l for l in NV.lines_for(b, t) if 'at night' in l or '2am' in l]
    for s in NV.SEASON['snow']: assert s not in NV.scenes_for('mixed', 'snow')
    # the street names, el lines and stations Blender draws exist for every borough and station the montage can pick
    src = (REPO / "studio" / "planet" / "nycgta.py").read_text(encoding="utf-8")
    for st in {s for v in NV.STATIONS.values() for s in v}: assert "'%s': (" % st in src, st


def test_new_scenes_are_in_the_pools(NV):
    for sc in ('laundromat', 'pizza', 'diner', 'boardwalk', 'stoop'):
        assert sc in NV.SCENES and sc in NV.ORDER
        assert any(sc in NV.scenes_for(b, 'rain') for b in ('brooklyn', 'queens', 'staten'))
    for b in NV.BOROUGHS: assert len(NV.scenes_for(b, 'snow')) >= (3 if b == 'subway' else 4), b


def test_camera_check_finds_blockers():
    sys.path.insert(0, str(REPO / "studio" / "planet"))
    import math
    import camcheck as C
    # a fake world: an infinite wall at y = wy, and a pole (a vertical cylinder) at px, py of radius pr
    def world(wy=None, pole=None, box=None):
        def cast(o, d, dist):
            hits = []
            if wy is not None and abs(d[1]) > 1e-9:
                t = (wy - o[1]) / d[1]
                if 0 < t < dist: hits.append(t)
            if pole is not None:
                px, py, pr = pole; ox, oy = o[0] - px, o[1] - py; a = d[0] ** 2 + d[1] ** 2; b = 2 * (ox * d[0] + oy * d[1]); c = ox * ox + oy * oy - pr * pr
                disc = b * b - 4 * a * c
                if a > 1e-12 and disc >= 0:
                    t = (-b - math.sqrt(disc)) / (2 * a)
                    if 0 < t < dist: hits.append(t)
            if box is not None:                                                  # an axis-aligned box (a parked truck)
                (x0, y0, z0), (x1, y1, z1) = box; tmin, tmax = 0.0, dist
                for k, (lo, hi) in enumerate(((x0, x1), (y0, y1), (z0, z1))):
                    if abs(d[k]) < 1e-12:
                        if not lo <= o[k] <= hi: tmin = 1e9
                        continue
                    ta, tb = (lo - o[k]) / d[k], (hi - o[k]) / d[k]; tmin = max(tmin, min(ta, tb)); tmax = min(tmax, max(ta, tb))
                if tmin <= tmax and tmin < dist: hits.append(tmin)
            return min(hits) if hits else None
        return cast
    fov, asp = math.radians(66), 360 / 640
    cam = lambda t: ((0.0, 0.0, 1.7), (0.0, 20.0, 1.5))
    walker = lambda t: (0.0, 4.0, 1.2)
    ok, _ = C.blocked(cam, [0, 1, 2], world(wy=60.0), fov, asp, subject=walker)
    assert not ok                                                                   # an open street
    bad, _ = C.blocked(cam, [0, 1, 2], world(wy=60.0, pole=(0.05, 2.0, 0.12)), fov, asp, subject=walker)
    assert bad                                                                      # a lamp post between the camera and the walker
    bad, _ = C.blocked(cam, [0, 1, 2], world(wy=60.0, pole=(0.3, 1.0, 0.1)), fov, asp)
    assert bad                                                                      # a pole right in front of the lens, no subject
    bad, _ = C.blocked(cam, [0, 1, 2], world(box=((-1.3, 1.2, 0.0), (1.3, 7.0, 3.9))), fov, asp)
    assert bad                                                                      # a truck filling the frame
    ok, _ = C.blocked(cam, [0, 1, 2], world(wy=60.0, pole=(4.0, 30.0, 0.12)), fov, asp, subject=walker)
    assert not ok                                                                   # a lamp post far off to the side is fine
    flash = lambda t: world(wy=60.0, pole=(0.3, 1.0, 0.1)) if t == 0 else world(wy=60.0)
    n = []
    for t in (0, 1, 2, 3):
        loc, look = cam(t); n.append((C.score(loc, look, None, flash(t), fov, asp), C.pole(loc, look, flash(t), fov, asp)))
    assert not C.judge(n)[0]                                                        # a pole flashing past in one moment is fine


# ---------------------------------------------------------------------------------------- pass 7: formats (2026-12-17)
def make_fmt(NV, fmt, seed=3, t=(30.0, 50.0), **kn):
    import knobs
    knobs.FORCED.update(format=fmt, **kn); old = NV.LIVE; NV.LIVE = list(NV.FORMATS)
    try:
        return NV.Video(str(REPO / "studio" / "songs" / "talk"), seed, *t)
    finally:
        NV.LIVE = old
        for k in ['format'] + list(kn): knobs.FORCED.pop(k, None)
        knobs.EXCLUDE.clear()


def test_go_live_keeps_todays_montage(NV):
    assert NV.LIVE == ['montage']                                                     # until Dylan approves the samples
    assert set(NV.FORMATS) >= {'montage', 'oneplace', 'seasons', 'route', 'mission', 'cutscene', 'pov', 'map'}
    assert len([f for f in NV.FORMATS if f != 'montage']) >= 5
    v = make(NV, 'brooklyn', 'rain')
    assert v.fmt == 'montage'


@pytest.mark.parametrize("fmt", ['oneplace', 'seasons', 'route', 'mission', 'cutscene', 'pov', 'map'])
def test_formats_build_true_places(NV, fmt):
    import beat
    import nycfeel_places as PL
    seen = set()
    for seed in range(8):
        v = make_fmt(NV, fmt, seed=seed)
        h = PL.H[v.hood]; seen.add(v.hood)
        assert v.fmt == fmt and v.hud == NV.HUDS[fmt]
        assert 12.0 <= v.n / NV.FPS <= NV.MAX_SEC + 3
        for s in v.shots:
            assert s['scene'] in NV.SCENES and s['shot'] in NV.SCENES[s['scene']][1], s
            assert s['scene'] in h['scenes'], (v.hood, s['scene'])                    # only scenes true to the neighbourhood
            assert s['boro'] == h['boro'] and s['hood']['key'] == v.hood
            assert s['time'] in NV.GRADES
            bt = beat.beat_of_time(v.song, v.t0 + s['t0']); assert abs(bt - 4 * round(bt / 4)) < 0.03   # cuts on bars
            if s['scene'] == 'platform':
                assert (s['station'], s['bullet'][0]) in h['stations']
                assert s['area'] == s['station']
            elif s['area']: assert s['area'] == h['name']
        assert not BAIT.search(v.caption) and v.caption == v.caption.lower()
        if v.line_name: assert v.line_name in PL.BORO_LINES[h['boro']]
        if fmt in ('oneplace', 'seasons', 'cutscene'):                                  # one place: the same layout in every stretch
            assert len({s['scene'] for s in v.shots}) == 1 and len({s.get('layout') for s in v.shots}) == 1
        if fmt == 'route': assert len(v.shots) == 1
        if fmt == 'mission': assert v.mission and v.mission['title'] and '{' not in v.mission['goal']
        if fmt == 'cutscene': assert v.script and all('{' not in t for _w, t in v.script)
    assert len(seen) >= 3                                                               # seeds spread over neighbourhoods


def test_page_never_repeats_a_combination(NV, tmp_path, monkeypatch):
    import datetime as dt, json as js
    today = dt.date.today()
    keys = {'nycfeel|%s|oneplace|%s|none|-' % ((today - dt.timedelta(days=d)).isoformat(), h): 1 for d, h in ((1, 'bushwick'), (2, 'harlem'), (5, 'astoria'))}
    p = tmp_path / 'used.json'; p.write_text(js.dumps({'keys': keys, 'segments': {}}))
    monkeypatch.setenv('CQ_USED', str(p))
    for seed in range(10):
        v = make_fmt(NV, 'oneplace', seed=seed, hood='bushwick')                       # asked for a neighbourhood shown yesterday
        assert v.hood not in ('bushwick', 'harlem', 'astoria')


def test_records_what_it_showed(NV):
    import knobs
    v = make_fmt(NV, 'mission', seed=4)
    rec = knobs.record()['knobs']
    assert rec['format'] == 'mission' and rec['hood'] == v.hood and rec['event'] == v.event
