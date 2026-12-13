"""The two ASCII pages (ascii.terminal.dreams / cover_ascii and ascii.cinema.tty / cover) share one cover-scene pool, so
scene-freshness has to cross the accounts or the same scene lands on both the same day (2026-12-13 bug). These lock in
studio/nightly.py's sibling_scenes + SCENE_SIBLINGS, loaded the way test_nightly.py loads nightly's definitions."""

import datetime
import json
import random

import pytest

pytest.importorskip("numpy")

from tests.test_nightly import N  # noqa: E402  (reuses the ast loader that pulls nightly's top-level defs)


def test_the_two_ascii_pages_are_each_other_s_scene_siblings():
    assert N['SCENE_SIBLINGS']['ascii_art'] == ['ascii_cinema']
    assert N['SCENE_SIBLINGS']['ascii_cinema'] == ['ascii_art']


def test_sibling_scenes_returns_today_and_yesterday_only(tmp_path):
    N['REPO'] = str(tmp_path)
    today = datetime.date(2026, 12, 13)
    night = [
        {'date': (today - datetime.timedelta(days=5)).isoformat(), 'knobs': {'scene': 'tunnel'}},   # too old
        {'date': (today - datetime.timedelta(days=1)).isoformat(), 'knobs': {'scene': 'record'}},   # yesterday
        {'date': today.isoformat(), 'knobs': {'scene': 'dragon'}},                                   # today
        {'date': today.isoformat(), 'knobs': {'scene': 'rally'}},                                    # today
        {'date': today.isoformat(), 'style': 'ascii'},                                               # no scene knob: ignored
    ]
    d = tmp_path / 'campaigns' / 'ascii_cinema'
    d.mkdir(parents=True)
    (d / 'recipes.json').write_text(json.dumps({'nightly': night}))
    got = set(N['sibling_scenes']('ascii_art', today.isoformat()))
    assert got == {'record', 'dragon', 'rally'}
    assert 'tunnel' not in got                                   # the 5-day-old scene is fair game again


def test_sibling_scenes_is_empty_for_a_page_with_no_sibling(tmp_path):
    N['REPO'] = str(tmp_path)
    assert N['sibling_scenes']('physics_sims', '2026-12-13') == []
    assert N['sibling_scenes']('ascii_art', '2026-12-13') == []  # sibling has no recipes.json here


def test_freshen_moves_the_scene_off_a_siblings_recent_pick():
    # 'cover' (ascii.cinema.tty) freshens on 'scene' (SUBJECT['cover'] == 'scene'); when the sibling's recent scenes are
    # folded into `recent`, freshen must not hand back one of them, even if the knob came in set to it.
    menu = {'scene': ['lighthouse', 'record', 'station', 'rally', 'dragon', 'tunnel', 'saturn', 'crossing']}
    sibling_recent = ['dragon', 'rally']                         # what ascii.terminal.dreams showed today
    for seed in range(30):
        out = N['freshen']('cover', menu, {'scene': 'dragon'}, list(sibling_recent), {}, random.Random(seed), first=True)
        assert out['scene'] not in sibling_recent, out['scene']
