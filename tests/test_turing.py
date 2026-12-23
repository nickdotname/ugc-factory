"""turing: a dish that dies out is never posted, and every pattern fills the frame by the time it is named (2026-12-22: a
booked 'spots' video was plain orange from 5 s to the end)."""
import os, random, sys
import pytest

for lib in ('numpy', 'cv2', 'PIL', 'librosa'): pytest.importorskip(lib)      # the unit-test job has none of them

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, 'studio', 'mathviz')); sys.path.insert(0, os.path.join(REPO, 'studio'))
import turing_video as T


def full(pattern, drops, steps):
    F, k, _name, fill = T.PATTERNS[pattern]; d = T.Dish(F, k)
    for y, x in drops: d.drop(y, x)
    d.run(420 + (fill if steps is None else steps)); return float((d.B * 3.2 > 0.47).mean())


@pytest.mark.parametrize('pattern', sorted(T.PATTERNS))
def test_a_dish_from_nine_drops_is_full_when_it_is_named(pattern):
    r = random.Random(3); drops = [(r.randint(58, 168), r.randint(14, T.GW - 15)) for _ in range(9)]
    assert full(pattern, drops, None) > 2 * T.MIN_FULL


def test_spots_grow_even_from_one_drop():
    assert full('spots', [(120, 67)], 2500) > full('spots', [(120, 67)], 0) * 3


def test_an_empty_dish_is_under_the_limit():
    assert float((T.Dish(0.03, 0.062).B * 3.2 > 0.47).mean()) < T.MIN_FULL
