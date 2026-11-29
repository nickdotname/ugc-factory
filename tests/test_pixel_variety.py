"""The pixel worlds vary per seed (2026-11-29: every court was the same clay court from the same corner, 7,656 voxels
each time, so a court every few days read as a rerun). Each scene's vary() picks its own look; the engine adds the
camera's corner and zoom, and writes the picks into the video's plan (not the knob menu)."""

import pytest

pytest.importorskip("numpy")

import importlib, os, random, sys

import numpy as np

STUDIO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio')
sys.path.insert(0, os.path.join(STUDIO, 'pixelviz')); sys.path.insert(0, STUDIO)


def looks(scene, n=40):
    sc = importlib.import_module(scene)
    out = []
    for seed in range(n):
        r = random.Random(seed * 7919 + 17)
        out.append(tuple(sorted(sc.vary(lambda name, opts: r.choice(list(opts))).items())))
    return out


@pytest.mark.parametrize('scene', ['court', 'bridge', 'hoops', 'subway'])
def test_every_pixel_world_has_a_look_per_seed(scene):
    got = looks(scene)
    assert len(set(got)) >= 8, scene                        # forty seeds, many different worlds


def test_the_court_surface_changes_the_picture():
    court = importlib.import_module('court')
    means = {}
    for surf in sorted(court.SURFACES):
        court.LOOK = dict(surface=surf, rally='baseline', kit='0', crowd='4', indoor=surf == 'indoor')
        w = court.build(np.random.default_rng(1))
        top = w.mat[:, :, court.CLAY_Z] != 0
        means[surf] = tuple(np.round(w.col[:, :, court.CLAY_Z][top].mean(0)))
    assert len(set(means.values())) == 4, means
    court.LOOK = {}


def test_every_rally_puts_each_shot_on_a_hit():
    court = importlib.import_module('court')
    hits = np.arange(10, 400, 15)
    E = dict(kicks=hits, snares=np.array([], int), beats=[], n=420)
    for rally in court.RALLIES:
        court.LOOK = dict(surface='clay', rally=rally, kit='2', crowd='2')
        court.setup(E, np.random.default_rng(0))
        assert [s[0] for s in E['shots']] == list(hits), rally
        assert len(E['players']) == (4 if rally == 'doubles' else 2)
        for i in (0, 100, 300):
            x, y = court.player_at(E, 0, i); assert 4 <= x <= 60 and 4 <= y <= 40
        assert court.ball(E, 50) is not None
    court.LOOK = {}


def test_lettering_is_never_mirrored():
    """The subway's station name would read backwards from the other corner."""
    assert importlib.import_module('subway').MIRROR is False
    src = open(os.path.join(STUDIO, 'pixelviz', 'engine.py')).read()
    assert "getattr(self.SC, 'MIRROR', True)" in src and "plan=dict(looks=self.looks)" in src
