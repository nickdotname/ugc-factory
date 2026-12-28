"""The last frames of a loop with words on it: never two headlines on top of each other (2026-12-22)."""
import os, sys
import pytest

for lib in ('numpy', 'cv2', 'PIL', 'librosa'): pytest.importorskip(lib)
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); STUDIO = os.path.join(os.path.dirname(HERE), 'studio')
sys.path[:0] = [os.path.join(STUDIO, 'mathviz'), STUDIO]
import loopend


def test_every_pixel_is_one_picture_or_the_other():
    a, b = np.zeros((1920, 1080, 3), np.uint8), np.full((1920, 1080, 3), 255, np.uint8); shares = []
    for j in range(1, 10):
        o = loopend.turn(a, b.astype(np.float32), j / 10.0); shares.append((o == 255).mean())
        assert ((o > 0) & (o < 255)).mean() < 0.02
    assert shares == sorted(shares) and shares[0] < 0.1 and shares[-1] > 0.9
    assert (loopend.turn(a, b, 0.0) == 0).all() and (loopend.turn(a, b, 1.0) == 255).all()


def test_where_the_two_agree_nothing_shows():
    a = np.random.default_rng(1).integers(0, 255, (320, 180, 3), dtype=np.uint8)
    assert (loopend.turn(a, a.astype(np.float32), 0.4) == a).all()


@pytest.mark.parametrize('name', ['onewait', 'fight_video', 'detail_video', 'kickgame_video', 'reveal_video', 'harmo_video', 'mathviz/kit'])
def test_the_formats_with_a_headline_use_it(name):
    with open(os.path.join(STUDIO, name + '.py'), encoding='utf-8') as fh: assert 'loopend.turn(' in fh.read()
