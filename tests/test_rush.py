"""studio/rush_video.py (@physics.bounce.lab): a neon Geometry-Dash runner. The level is built from the song's own kick
frames — a flip on every one — and the geometry is solved so the cube clears every obstacle. The caption bank is honest
and free of engagement bait; the render part needs the studio's packages (the posting-core CI job skips it)."""

from __future__ import annotations

import math
import os
import re
import sys
from pathlib import Path

import pytest

from src.descriptions import load_bank
from src.platforms import Service

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this)\b", re.I)


def test_rush_bank_is_honest() -> None:
    path = REPO / "campaigns" / "physics_sims" / "captions" / "rush.txt"
    bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
    assert len(bank) >= 8
    for d in bank:
        assert "{name} – @close__quarters" in d.body
        assert not BAIT.search(d.body), d.body
        assert len(re.findall(r"(?<![\w#])#\w+", d.body)) <= 5


def _cube_poly(v, i):
    import numpy as np, rush_video as R
    yoff, ang = v._yoff(i); cy = R.GY - R.S / 2 - yoff
    c, s = math.cos(ang), math.sin(ang); hs = R.S / 2
    corners = np.array([[-hs, -hs], [hs, -hs], [hs, hs], [-hs, hs]], np.float32)
    Rot = np.array([[c, -s], [s, c]], np.float32)
    return (corners @ Rot.T + [R.X0, cy]).astype(np.float32)


def _obstacle_poly(v, cx, kind):
    import numpy as np, rush_video as R
    heights = {'spike': R.HJ * 0.42, 'low': R.HJ * 0.31, 'block': R.HJ * 0.40}
    h, hw = heights[kind], v.SPIKE_W
    if kind == 'block':
        return np.array([[cx - hw, R.GY], [cx + hw, R.GY], [cx + hw, R.GY - h], [cx - hw, R.GY - h]], np.float32)
    return np.array([[cx - hw, R.GY], [cx + hw, R.GY], [cx, R.GY - h]], np.float32)


def test_rush_lands_on_the_beat_and_never_clips() -> None:
    pytest.importorskip("numpy")
    pytest.importorskip("soundfile")
    cv2 = pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['rush', '--frames', '0']                   # sheet mode guard (no narration/mux side effects on import path)
    R = pytest.importorskip("rush_video")
    songs_dir = REPO / "studio" / "songs"
    songs = sorted(d.name for d in songs_dir.iterdir() if (d / "song.json").exists())[:2]
    if not songs:
        pytest.skip("no song fixtures with stems available")

    checked = 0
    for song in songs:
        for seed in range(4):
            try:
                v = R.Video(str(songs_dir / song), seed, 30.0, 44.0)
            except SystemExit:
                continue                                    # a stretch with no usable beat grid (exit 3): fine
            assert len(v.jumps) >= 2, (song, seed)
            assert v.Tair < v.eff                            # the flip lands before the next beat, so the cube is grounded for it
            last = -10 ** 9
            for fj, fo, kind in v.jumps:
                assert fo == fj + v.Tair // 2               # the obstacle arrives at the top of the arc
                assert kind in ('spike', 'low', 'block')
                assert fj - last >= v.eff - 1               # never two flips closer than a beat
                last = fj
            # the guarantee: the cube's rotated square never overlaps any obstacle, on any frame of any jump
            for fj, fo, kind in v.jumps:
                for i in range(max(0, fj - 2), min(v.n, fj + v.Tair + 3)):
                    cx = R.X0 + (fo - i) * v.sx
                    if abs(cx - R.X0) > 400:
                        continue
                    area, _ = cv2.intersectConvexConvex(_cube_poly(v, i), _obstacle_poly(v, cx, kind))
                    assert area <= 1.0, f"cube clips {kind} at frame {i} ({song}/{seed}): {area:.1f}px^2"
            # a frame renders to the right shape
            fr = v.frame(v.jumps[0][0])
            assert fr.shape == (R.H, R.W, 3) and fr.dtype.name == 'uint8'
            checked += 1
    assert checked >= 1
