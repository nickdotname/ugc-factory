"""glitch.archive.exe: it opens on a frame that reads, and its NASA films show no named astronaut in close-up (2026-12-22)."""
import os, sys
import pytest

for lib in ('numpy', 'cv2', 'PIL', 'librosa'): pytest.importorskip(lib)      # the unit-test job has none of them
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(REPO, 'studio', 'mathviz'), os.path.join(REPO, 'studio')]
G = pytest.importorskip('glitch_video')


def score(frame):
    p = G.Plan.__new__(G.Plan); p._read = lambda *a: [frame]; return p.readable({}, 0)


def test_smoke_in_the_dark_ranks_far_under_a_bright_frame():
    r = np.random.default_rng(2); dark = (r.random((160, 90, 3)) * 40).astype(np.uint8)
    launch = np.zeros((160, 90, 3), np.uint8); launch[:90] = (150, 200, 220); launch[90:] = (20, 90, 200); launch[60:110, 30:60] = 30
    assert score(launch) > 4 * score(dark) and score(np.full((160, 90, 3), 252, np.uint8)) < 0.05


def test_the_films_with_astronauts_in_close_up_are_out():
    for t in ('NASA Astronaut Olympics on the International Space Station', 'The Final Space Shuttle Crew', 'Apollo 11 Productions'):
        assert G.SKIP_TITLE.search(t)
    assert not G.SKIP_TITLE.search('Artemis II Launch') and not G.SKIP_TITLE.search('Saturn V launch')
