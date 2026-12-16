"""A clip is booked as a trial reel when its nightly target has a trial lane, whenever it was rendered (2026-12-16: marble,
smoke and three cover_ascii scenes rendered before their lanes went out as normal reels on physics.bounce.lab and
ascii.terminal.dreams)."""
from types import SimpleNamespace

import src.cli as cli


def test_old_stock_in_a_lane_is_booked_as_a_trial(monkeypatch):
    recipes = [dict(style='marble', creative='talk', clip='hook_01.mp4', knobs={}, plan={}),
               dict(style='physics', creative='talk', clip='hook_02.mp4', knobs={}, plan={}),
               dict(style='cover_ascii', creative='talk', clip='hook_03.mp4', knobs={'scene': 'rally'}, plan={}),
               dict(style='cover_ascii', creative='talk', clip='hook_04.mp4', knobs={'scene': 'city'}, plan={}),
               dict(style='physics', creative='full_ride', clip='hook_05.mp4', knobs={}, plan={'trial': True})]
    monkeypatch.setattr(cli, '_recipes', lambda config: recipes)
    monkeypatch.setattr(cli, '_trial_lanes', lambda c: {'marble': True, 'cover_ascii': {'scene': ['rally', 'record']}})
    got = cli._trial_clips(SimpleNamespace(slug='x'))
    assert got == {'talk': {'hook_01.mp4', 'hook_03.mp4'}, 'full_ride': {'hook_05.mp4'}}


def test_the_real_lanes_are_read():
    lanes = cli._trial_lanes('physics_sims')
    assert lanes.get('marble') is True and lanes.get('smoke') is True
    assert isinstance(cli._trial_lanes('ascii_art').get('cover_ascii'), dict)
