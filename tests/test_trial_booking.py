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


def test_the_learner_ranks_trials_among_trials():
    import sys
    sys.path.insert(0, 'studio')
    import learn
    # two trials reach little, two normal reels reach a lot: inside each group the better one must rank top
    rows = [({'views': v, 'trial': t}, {}) for v, t in ((50, True), (90, True), (900, False), (2000, False))]
    score = [0.0] * 4
    for group in (False, True):
        have = [(i, r[0]['views']) for i, r in enumerate(rows) if r[0]['trial'] == group]
        for (i, _), rk in zip(have, learn.ranks([v for _, v in have])): score[i] += rk
    assert score[1] == score[3] and score[0] == score[2]


def test_a_share_of_a_proven_style_goes_out_as_trials():
    import importlib, sys
    sys.path.insert(0, 'tests')
    lane = importlib.import_module("test_nightly").N['lane']
    t = {'trial_share': 0.3}
    got = [bool(lane(t, {'caption': 'c%d' % k}, {'scene': 'x%d' % k}).get('trial')) for k in range(400)]
    assert 0.2 < sum(got) / len(got) < 0.4                                       # about the share asked for
    assert got == [bool(lane(t, {'caption': 'c%d' % k}, {'scene': 'x%d' % k}).get('trial')) for k in range(400)]   # stable per video
    assert lane({'trial_share': 0}, {'a': 1}, {}) == {'a': 1}                      # 0 keeps a target out of the default share (2026-12-19)
