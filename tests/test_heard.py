"""sonic.dancer's `heard` (studio/heard_video.py, 2026-12-25): the walk stays inside the flat and lands on the song, and every corner of the
circle is a hit that was measured."""
import json, os, subprocess, sys
import numpy as np, pytest
pytest.importorskip('scipy')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(REPO, 'studio', 'heard'), os.path.join(REPO, 'studio')]
import timing as T, circle as C, plan
import importlib.util
_s = importlib.util.spec_from_file_location('heard_places', os.path.join(REPO, 'studio', 'heard', 'places.py')); P = importlib.util.module_from_spec(_s); _s.loader.exec_module(P)


def test_length():
    for f in T.FILMS: assert 15 <= T.FRAMES[f] / 30 <= 25


def test_the_walk_uses_the_doors():
    c = P.camera(); at = lambda y: c[np.argmin(np.abs(c[:, 1] - y))]
    assert P.door(0) == 0 and P.door(np.argmin(np.abs(c[:, 1] - 3.4)) / 30) > .9
    assert -.25 < at(3.4)[0] < .45 and -.6 < at(8.5)[0] < .8 and abs(at(12.95)[0] - P.CX) < .5
    assert abs(np.argmin(np.abs(c[:, 1] - 13.0)) / 30 - P.BAR[6]) < .15                  # through the last doorway on the drop
    assert np.linalg.norm(np.diff(c[:, :3], axis=0), axis=1).max() * 30 < 2.5             # nobody runs


def test_the_kick_is_away_in_the_kitchen_and_back_at_the_doorway():
    pytest.importorskip('soundfile'); import sound; from scipy import signal
    y, _, g = sound.master('places'); lo = signal.sosfiltfilt(signal.butter(3, [40, 110], 'band', fs=sound.SR, output='sos'), y.mean(1)); v = [np.sqrt((lo[int(t * sound.SR):int((t + .12) * sound.SR)] ** 2).mean()) for t in g[::4][:40]]
    assert max(v[20:24]) < .1 * min(v[24:40])


def test_every_corner_is_a_real_hit():
    H = T.hits(); K, S, B = C.pattern(); assert len(K) == 12
    for b, k in enumerate(K):
        assert [k[0][0], k[1][0]] == [0, 6] and k[2][0] == (11, 13, 11, 10)[b % 4]
        for s, t in k: assert abs(t - C.G[16 * b + s]) < .008
    for s in S: assert [x[0] for x in s] == [4, 12]
    assert max(abs(h['off']) for h in H['snare']) < 8


def test_a_light_is_on_the_frame_nearest_its_hit():
    for h in (1.0, 1.01, 1.02): f = next(i for i in range(60) if C.ring(i / 30, [h], .16) > 0); assert abs(f / 30 - h) <= 1 / 60 + 1e-6


def test_plan():
    p = plan.plan('film circle 64 18 x2', lambda f: 10); assert p['what'] == 'film' and len(json.loads(p['jobs'])) == 2 and p['spp'] == '18'
    assert plan.plan('stills circle 1,2; rm')['what'] == 'none' and plan.plan('hello')['what'] == 'none'


def test_only_its_own_song():
    pytest.importorskip('cv2'); assert subprocess.run([sys.executable, os.path.join(REPO, 'studio', 'heard_video.py'), os.path.join(REPO, 'studio', 'songs', 'fixation'), '1', '/tmp/x.mp4'], capture_output=True).returncode == 3
