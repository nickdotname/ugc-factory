"""rotation.illusions, kind 'motion' (studio/illusion_video.py): a shape hidden in a field of coloured strokes, seen
only when it moves — "pause the video and it's gone." The three properties that make it work, locked in:
  1. a single frame is pure noise (one density everywhere; colour independent of the figure), so a pause reveals nothing;
  2. in motion the figure's strokes move as one while the rest shimmer at random (high coherence vs low);
  3. the built-in freeze holds the field still, so the figure vanishes on screen.
Needs the studio packages (numpy/cv2); the posting-core CI job skips it."""

import os
import sys

import pytest

pytest.importorskip("numpy")
pytest.importorskip("cv2")
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio'))
sys.path.insert(0, os.path.join(REPO, 'studio', 'mathviz'))
sys.argv = ['illusion', '--frames', '0']
IV = pytest.importorskip("illusion_video")


def _coherence(dd):
    """0 = displacements point every which way, 1 = all the same direction."""
    n = np.linalg.norm(dd, axis=1); m = n > 1e-6
    if m.sum() < 5: return 0.0
    return float(np.linalg.norm((dd[m] / n[m, None]).mean(0)))


@pytest.fixture(scope="module")
def vid():
    K = IV.K                                      # knobs reads CQ_KNOBS once at import; set the forced knobs directly
    saved = dict(K.FORCED)
    K.FORCED = {'kind': 'motion', 'hidden': 'cat'}
    try:
        return IV.Video(os.path.join(REPO, 'studio', 'songs', 'notta-problem'), 4, 30.0, 44.0)
    finally:
        K.FORCED = saved                          # don't leak the force into other test files in the same run


def test_a_still_frame_is_uniform_noise(vid):
    # strokes are scattered at one density; inside the hidden figure the density matches outside, so a paused frame
    # cannot be segmented by density — and colour is assigned independently of the figure, so not by colour either.
    pos = vid.mb + vid._motion_off(60)
    msk = IV.fig_mask(vid.hidden)
    yy = np.clip(pos[:, 1], 0, IV.H - 1).astype(int); xx = np.clip(pos[:, 0], 0, IV.W - 1).astype(int)
    inside = msk[yy, xx]
    # fraction of strokes inside the mask vs the mask's share of the stroke region (y 300..1480, x 30..W-30): one density
    # everywhere means these match, so a still frame can't be segmented by where the strokes are.
    mask_share = msk[300:1480, 30:IV.W - 30].mean()
    assert abs(inside.mean() - mask_share) < 0.04, (inside.mean(), mask_share)
    # colour distribution inside the figure matches outside (can't tell the figure by colour in a still)
    ci = {tuple(c) for c in vid.mcol[inside]}; co = {tuple(c) for c in vid.mcol[~inside]}
    assert ci == co


def test_the_figure_moves_coherently_and_the_rest_shimmer(vid):
    d = vid._motion_off(60) - vid._motion_off(59)              # a moving frame
    assert _coherence(d[vid.mfig]) > 0.9                       # the figure's strokes move as one
    assert _coherence(d[~vid.mfig]) < 0.3                      # the rest point every which way


def test_the_freeze_holds_the_field_still(vid):
    f0, f1 = vid.mfreeze
    d = vid._motion_off(f0 + 5) - vid._motion_off(f0 + 4)      # inside the built-in pause
    assert np.abs(d).max() < 1e-3                              # nothing moves, so the figure is gone


def test_every_hidden_figure_builds_a_nonempty_mask():
    for name in IV.MOTION_FIGS:
        assert IV.fig_mask(name).sum() > 5000, name           # a real silhouette, not a speck


def test_motion_is_a_registered_kind_with_odds():
    assert 'motion' in IV.KINDS
    assert len(IV.KIND_WEIGHTS) == len(IV.KINDS)              # weights stay aligned with kinds
    assert 'motion' in IV.NO_PALETTE                          # it draws in its own colours
