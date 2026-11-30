"""physics.bounce.lab `escape` scene, mode zoom: the plan (smashes, camera, honest count) and the antialiased ring field."""

from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")
pytest.importorskip("soundfile")

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "studio"))
pv = pytest.importorskip("physics_video")


def _hits(seconds=15.0, beat=0.25):
    fps = pv.FPS
    hits = [int(round((0.4 + beat * k) * fps)) for k in range(int((seconds - 0.4) / beat))]
    strength = {h: (1.0 if k % 4 == 0 else 0.4) + 0.01 * (k % 7) for k, h in enumerate(hits)}
    return hits, strength, int(seconds * fps)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_zoom_plan_smashes_and_pulls_back(seed) -> None:
    hits, strength, n = _hits()
    N, s = 5000, 2.4
    pl = pv.zoom_plan(hits, strength, n, N, s, random.Random(seed))
    esc, walls, zs, Rs, chain = pl["esc"], pl["walls"], pl["zs"], pl["Rs"], pl["chain"]
    assert esc[-1] == pl["kf"] and len(walls) == len(esc) == len(zs) == len(Rs)
    assert all(b > a for a, b in zip(walls, walls[1:])), "every escape breaks at least one ring"
    assert walls[-1] <= N - 2
    assert all(b <= a + 1e-12 for a, b in zip(zs, zs[1:])), "the camera never zooms in"
    assert all(r <= 470 + 1e-6 for r in Rs), "the wall stays on screen"
    assert len(chain) >= 2
    # a smash breaks tens to hundreds of rings, more than the ordinary escapes around it
    gained = {esc[j]: walls[j + 1] - walls[j] for j in range(len(esc) - 1)}
    big = [gained[k] for k in chain if k in gained]
    assert max(big) >= 100 and min(big) >= 10, big
    late = [g for k, g in gained.items() if k not in chain and hits[k] > hits[pl["kf"]] * 0.5]
    assert max(big) > 2 * (sorted(late)[len(late) // 2] if late else 0)
    # the record's edge is off screen (past the sides and the top) until the last escape, which takes most rings
    edge = (pv.ZOOM_IN + s * (N - 1)) * zs[-1]
    assert edge > max(pv.W / 2, pv.CY) + 60
    assert N - walls[-1] > N / 2
    assert zs[-1] < 0.25, "by the end the camera has pulled well back"


def test_profile_lines_are_sharp_when_apart_and_smooth_when_packed() -> None:
    sheen = np.ones(6000)
    mips = pv.ring_mips(sheen)
    r = (np.arange(4 * 1000) + 0.5) / 4
    # 4 px apart: peaks at the rings, near black between
    p = pv.ring_profile(r, 1.0, 90.0, 4.0, mips, 0.45)
    sel = (r > 200) & (r < 600)
    assert p[sel].max() > 6 * np.percentile(p[sel], 20)
    # under a pixel apart: a flat texture (no moire), whatever the zoom
    for z in (0.3, 0.21, 0.13, 0.05, 0.011):
        p = pv.ring_profile(r, z, 90.0, 2.4, mips, 0.45)
        inner, outer = (90 + 2.4 * 6000) * z, 90 * z
        band = (r > outer + 5) & (r < min(inner - 5, 900))
        if band.sum() > 20:
            v = p[band]
            assert v.std() / v.mean() < 0.03, (z, v.std() / v.mean())


def test_profile_does_not_shimmer_while_the_camera_pulls_back() -> None:
    rng = np.random.default_rng(3)
    mips = pv.ring_mips(0.3 + 0.7 * rng.random(8000))
    r = (np.arange(4 * 900) + 0.5) / 4
    zs = np.geomspace(1.0, 0.03, 400)                     # a slow pull back, through the pixel-spacing crossover
    prev, jumps = None, []
    for z in zs:
        p = pv.ring_profile(r, z, 90.0, 2.4, mips, 0.45)
        # shimmer is the brightness of a patch flickering: 16 px patches (64 profile rows), frame to frame
        small = p[: len(p) // 64 * 64].reshape(-1, 64).mean(1)
        if prev is not None:
            inside = small > 0.02
            jumps.append(np.abs(small - prev)[inside & (prev > 0.02)].mean() / max(1e-6, small[inside].mean()))
        prev = small
    jumps = np.array(jumps)
    # frame to frame the scaled-down picture changes a little, never in a flash
    assert jumps.max() < 0.12, jumps.max()
    assert np.median(jumps) < 0.05, np.median(jumps)
