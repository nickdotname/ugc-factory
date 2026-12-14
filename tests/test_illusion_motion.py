"""rotation.illusions, kind 'motion' (studio/illusion_video.py, rig in studio/gallop.py): "pause the video and the dog
disappears". Built from measurements of the reel it copies (2026-12-14): the ground is ONE texture of coloured strokes
sliding sideways at a constant speed, and where a galloping animal is a second, identical texture shows that never
moves. These tests measure the finished frames the way the reel was measured:
  1. the ground slides by MOTION_SPEED px a frame, smoothly, the same amount everywhere (no flicker);
  2. inside the animal nothing moves;
  3. a still cannot be segmented: the same colours and the same number of strokes per area inside the animal and out;
  4. the animal gallops: its outline changes through the stride, and every limb is thicker than a stroke.
Needs the studio packages (numpy/cv2); the posting-core CI job skips it."""

import os
import sys

import pytest

pytest.importorskip("numpy")
cv2 = pytest.importorskip("cv2")
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio'))
sys.path.insert(0, os.path.join(REPO, 'studio', 'mathviz'))
sys.argv = ['illusion', '--frames', '0']
IV = pytest.importorskip("illusion_video")
import gallop


@pytest.fixture(scope="module")
def vid():
    K = IV.K
    saved = dict(K.FORCED)
    K.FORCED = {'kind': 'motion', 'hidden': 'dog'}
    try:
        return IV.Video(os.path.join(REPO, 'studio', 'songs', 'notta-problem'), 4, 30.0, 44.0)
    finally:
        K.FORCED = saved


def _flow(vid, i):
    g = [cv2.cvtColor(vid.frame(j)[vid.fy0:vid.fy0 + vid.fh], cv2.COLOR_RGB2GRAY) for j in (i, i + 1)]
    return cv2.calcOpticalFlowFarneback(g[0], g[1], None, 0.5, 4, 25, 3, 7, 1.5, 0)


def test_the_ground_slides_and_the_animal_stands_still(vid):
    fl = _flow(vid, 60); m = vid.motion_mask(60).astype(np.uint8)
    inside = cv2.erode(m, np.ones((41, 41), np.uint8)) > 0; outside = cv2.dilate(m, np.ones((41, 41), np.uint8)) == 0
    assert inside.sum() > 20000
    assert abs(float(np.median(fl[..., 0][outside])) + IV.MOTION_SPEED) < 1.0       # the ground: one steady slide to the left
    assert float(fl[..., 0][outside].std()) < 2.0                                   # the same everywhere: a slide, not a flicker
    assert abs(float(np.median(fl[..., 1][outside]))) < 0.5
    assert abs(float(np.median(fl[..., 0][inside]))) < 1.5                          # the animal's strokes do not move


def test_a_still_cannot_be_segmented(vid):
    pts, col, still = vid.motion_strokes(90); m = vid.motion_mask(90)
    assert 0.08 < m.mean() < 0.45                                                   # a big animal, not a speck, not the field
    assert set(col[still]) == set(col[~still]) == set(range(len(IV.MOTION_COLS)))   # the same colours in and out
    on = (pts[:, 1, 0] >= 0) & (pts[:, 1, 0] < IV.W) & (pts[:, 1, 1] >= 0) & (pts[:, 1, 1] < vid.fh)   # strokes whose middle is in the field
    per_px_in = (still & on).sum() / m.sum(); per_px_out = (~still & on).sum() / (~m).sum()
    assert abs(per_px_in / per_px_out - 1) < 0.12                                   # and the same number of strokes per area
    lens = np.linalg.norm(pts[:, 2] - pts[:, 0], axis=1)
    assert abs(lens[still].mean() / lens[~still].mean() - 1) < 0.05


def test_every_stroke_slides_or_stays(vid):
    a = vid.motion_strokes(40); b = vid.motion_strokes(41)
    rows = lambda p: {tuple(np.round(r, 2)) for r in p[:, 1]}                       # each stroke's middle point
    assert rows(b[0][b[2]]) & rows(a[0][a[2]])                                      # still strokes are where they were
    slid = {(round(x - IV.MOTION_SPEED, 2), y) for x, y in rows(a[0][~a[2]])}
    assert len(slid & rows(b[0][~b[2]])) > 0.8 * (~a[2]).sum()                      # sliding ones moved exactly one step


def test_the_animal_gallops(vid):
    a = vid.motion_mask(0); b = vid.motion_mask(vid.stride // 2)
    assert (a != b).mean() > 0.04                                                   # stretched out vs gathered: a different outline
    assert np.array_equal(vid.motion_mask(3), vid.motion_mask(3 + vid.stride))      # and it loops stride after stride
    wide = lambda m: np.ptp(np.where(m.any(0))[0])
    assert wide(a) > wide(b) * 1.08                                                 # longer in the air than gathered


def test_every_animal_is_a_solid_running_body():
    for name in gallop.NAMES:
        for ph in (0.0, 0.25, 0.5, 0.75):
            m = gallop.mask(name, ph, 1080, 1000, 510, 520, 1.3)
            assert 0.07 < m.mean() < 0.45, (name, ph, float(m.mean()))
            n, _lab = cv2.connectedComponents(m.astype(np.uint8))
            assert n == 2, (name, ph, n)                                            # one body, nothing floating
            core = cv2.erode(m.astype(np.uint8), np.ones((15, 15), np.uint8))
            assert core.sum() > 0.5 * m.sum(), (name, ph)                           # limbs thick enough to hold strokes


def test_motion_is_a_registered_kind():
    assert 'motion' in IV.KINDS
    assert len(IV.KIND_WEIGHTS) == len(IV.KINDS)
    assert 'motion' in IV.NO_PALETTE
    assert set(IV.MOTION_FIGS) == set(gallop.NAMES)
