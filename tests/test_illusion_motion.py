"""rotation.illusions, kind 'motion' (studio/illusion_video.py): an animal that GALLOPS, hidden in a field of coloured
strokes, seen only because it moves — "pause the video and it's gone." The properties that make it work, locked in:
  1. a single frame is noise — strokes sit at one density, and colour is independent of the animal, so a pause reveals
     nothing;
  2. the animal is animated — its running pose changes frame to frame (legs cycle), so in motion it RUNS, it doesn't
     just sit and shimmer;
  3. the reveal is motion-defined — the strokes inside the animal re-randomise their tilt each frame (the patch boils)
     while the rest hold still;
  4. the built-in freeze stops the gallop, so the animal vanishes.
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


@pytest.fixture(scope="module")
def vid():
    K = IV.K
    saved = dict(K.FORCED)
    K.FORCED = {'kind': 'motion', 'hidden': 'horse'}
    try:
        return IV.Video(os.path.join(REPO, 'studio', 'songs', 'notta-problem'), 4, 30.0, 44.0)
    finally:
        K.FORCED = saved


def test_a_still_frame_cannot_be_segmented(vid):
    # strokes are scattered at one density and colour is assigned independently of the animal, so a paused frame shows
    # the same colours inside the animal as outside — it can't be told apart.
    _frozen, phase = vid._run_phase(60)
    inside = IV.run_mask('horse', phase)[vid.myi, vid.mxi]
    assert 0.02 < inside.mean() < 0.3                                  # the animal is a real patch, not everything
    assert {tuple(c) for c in vid.mcol[inside]} == {tuple(c) for c in vid.mcol[~inside]}


def test_the_animal_actually_runs(vid):
    # the running pose changes over time — legs cycle — so in motion it reads as a gallop, not a static shape shimmering.
    _f0, p0 = vid._run_phase(60)
    _f1, p1 = vid._run_phase(60 + vid.stride // 3)
    a = IV.run_mask('horse', p0); b = IV.run_mask('horse', p1)
    assert a.sum() > 20000 and b.sum() > 20000                         # a real silhouette
    assert (a != b).sum() > 3000                                       # the pose genuinely moved between the two frames


def test_the_freeze_stops_the_gallop(vid):
    f0, f1 = vid.mfreeze
    frozen0, ph0 = vid._run_phase(f0 + 3)
    frozen1, ph1 = vid._run_phase(f0 + 10)
    assert frozen0 and frozen1                                         # inside the freeze window
    assert ph0 == ph1                                                  # the gallop phase is held, so the animal doesn't move -> it's gone
    assert not vid._run_phase(f1 + 2)[0]                               # and it runs again after


def test_every_hidden_animal_is_a_real_running_silhouette():
    for name in IV.MOTION_FIGS:
        m = IV.run_mask(name, 0.25)
        assert 20000 < m.sum() < IV.H * IV.W * 0.4, (name, int(m.sum()))   # a real animal, not a speck or the whole frame


def test_motion_is_a_registered_kind():
    assert 'motion' in IV.KINDS
    assert len(IV.KIND_WEIGHTS) == len(IV.KINDS)
    assert 'motion' in IV.NO_PALETTE
    assert set(IV.MOTION_FIGS) == {'horse', 'dog', 'deer', 'cat', 'wolf', 'fox'}
