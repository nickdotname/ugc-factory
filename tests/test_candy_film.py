"""What's really inside popping candy: what the film says, checked without drawing it"""
import json, os, sys
import numpy as np, pytest
S = os.path.join(os.path.dirname(__file__), '..', 'studio'); sys.path.insert(0, S)
from whats import candy_film as C, lists as L


def test_the_counter_only_goes_up_and_ends_where_nobody_has_seen():
    n = [C.count(i / 30) for i in range(C.N)]; assert n[0] == 0 and all(a <= b for a, b in zip(n, n[1:])) and max(n) == 56
    assert L.THINGS['candy']['start'] / 2 ** 56 < 1e-19          # the smallest thing a quark could still hide (2014)


def test_sizes_fit_what_is_named():
    z = lambda n: L.THINGS['candy']['start'] / 2 ** n; assert 1.06e-9 < z(22) < 1.3e-9 and 2.3e-10 < z(24) < 3.3e-10 and 1e-10 < z(25) < 2e-10 and 4e-15 < z(40) < 5.5e-15 and 1.6e-15 < z(41) < 2.4e-15


def test_sugar_is_sugar():
    d = json.load(open(os.path.join(S, 'whats', 'sucrose.json'))); assert {e: d['el'].count(e) for e in 'CHO'} == dict(C=12, H=22, O=11) and len(d['bonds']) == 46


def test_every_label_has_time():
    w = [C.says(i / 30) for i in range(C.N)]; runs = 1 + sum(a != b for a, b in zip(w, w[1:])); assert runs <= 16


def test_only_confirmed_words():
    if not os.path.exists(os.path.join(S, 'songs', 'subway-maintenance', 'lines.json')): pytest.skip('no song folder here')
    pytest.importorskip('librosa'); import candy_video as V; assert len(V.sung()) == len(V.SUNG)
