"""The Eater (studio/eater): the film's own promises, without drawing it"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'studio'))
from eater import film


def test_it_ends_where_it_starts():
    assert (film.broken(0.) == film.broken(film.DUR)).all()
    a, b = film.eater(0.), film.eater(film.DUR); assert np.allclose(a['p'], b['p'], atol=.03) and abs(a['size'] - b['size']) < .02 and abs(a['face'] - b['face']) < .08
    for x, y in zip(film.camera(0.), film.camera(film.DUR)): assert np.allclose(x, y, atol=.06)


def test_the_count_on_the_plate_is_the_story():
    assert film.left(0.) > 6500 and film.left(film.DROP - .05) > film.left(film.BT[8]) and film.left(film.DONE + .4) == 1 and film.left(film.BURST) == 1
    n = [film.left(t) for t in np.arange(film.DROP, film.DONE + .4, .1)]; assert all(a >= b for a, b in zip(n, n[1:]))


def test_every_bite_is_on_a_hit():
    assert len(film.WILD) == len(film.HITS) and 7 <= film.DONE - film.DROP <= 12 and (np.diff(film.HITS) > .2).all()
