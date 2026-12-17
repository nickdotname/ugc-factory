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


def test_registered():
    # read, not imported: importing studio/nightly.py runs the nightly job
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8")
    assert "VISUAL['nycfeel'] = 'nycfeel_video.py'" in src
    assert "'nycfeel': 'lead'" in src                                             # the subject nightly freshens
    assert re.search(r"WHOLE = \{[^}]*'nycfeel'", src)
    assert "'nycfeel': ['lead', 'borough', 'time', 'line']" in (REPO / "scripts" / "dash_data.py").read_text(encoding="utf-8")
    import yaml
    cfg = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))
    nyc = {t['style']: t for t in cfg['targets'] if t['campaign'] == 'nyc_daily'}
    assert not nyc['nycfeel'].get('paused') and nyc['nycfeel'].get('experiment')    # live since 2026-12-16 (Dylan: "ready to go")
    assert nyc['nyc'].get('paused')                                                 # the old formats it replaced
    assert all(t.get('paused') for t in cfg['targets'] if t['campaign'] == 'nyc_daily' and t['style'] != 'nycfeel')
    camp = yaml.safe_load((REPO / "campaigns" / "nyc_daily" / "config.yaml").read_text(encoding="utf-8"))
    assert camp['selection']['style_quota'] == {'nycfeel': camp['posting']['posts_per_day']}
