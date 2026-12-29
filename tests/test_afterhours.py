"""after closing (studio/afterhours): the film's own promises, without drawing it"""
import os, sys
import numpy as np
import pytest
S = os.path.join(os.path.dirname(__file__), '..', 'studio'); sys.path.insert(0, S)
from afterhours import film
import afterhours_video as V


def test_it_ends_where_it_starts():
    a, b = film.wave(0.), film.wave(film.DUR)
    for k in ('uAe', 'uR', 'uK', 'uDim', 'uRide', 'uYc'): assert abs(a[k] - b[k]) < 2e-2, k
    (o, F), (p, G) = film.boat(0.), film.boat(film.DUR); assert np.allclose(o, p, atol=.01) and np.allclose(F, G, atol=.01)


def test_the_story_is_silent_while_they_sing():
    for (a, b, _, _), (c, _, _, _) in zip(V.SAY, V.SAY[1:]): assert a < b <= c
    assert V.SAY[0][0] == 0 and V.SAY[-1][1] <= film.DUR and not [x for x in V.SAY if x[1] > film.SONG_IN and x[0] < film.SPLASH] and 7 <= film.SPLASH - film.DROP <= 12


def test_the_boat_is_in_one_piece():
    for t in np.linspace(0, film.DUR, 60): F = film.boat(t)[1]; assert np.allclose(F @ F.T, np.eye(3), atol=1e-6) and np.linalg.det(F) > 0


def test_only_confirmed_words():
    if not os.path.exists(os.path.join(S, 'songs', V.SONG, 'lines.json')): pytest.skip('no song folder here')
    for a, b, ws in V.sung(): assert a < b and film.SONG_IN < a and all(x[1] <= y[1] for x, y in zip(ws, ws[1:]))
