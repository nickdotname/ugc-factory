"""studio/sides_video.py (@close__quarters, style `sides`): "pick a side", a crowd split in two, each half jumping only on
the hits of its own stem. What is checked here is that the picture tells the truth about the song: every jump is a hit
found in that side's stem, the two sides take turns, the tally counts the jumps drawn. One picture is drawn where
Blender's Python module is installed. And the trial lane (studio/nightly.py `lane`), which the same PR added."""
import importlib.util
import os
import re
import sys
from pathlib import Path

import pytest

from src.descriptions import load_bank
from src.platforms import Service

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|which side are you)\b", re.I)


def test_sides_bank_is_honest():
    path = REPO / "campaigns" / "cq_band" / "captions" / "sides.txt"
    bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
    assert len(bank) >= 8
    for d in bank:
        assert "{name} – Close Quarters" in d.body
        assert not BAIT.search(d.body) and "?" not in d.body, d.body
        assert len(re.findall(r"(?<![\w#])#\w+", d.body)) <= 5


@pytest.fixture(scope="module")
def SV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    sys.argv = ['sides', '--frames', '0']
    return pytest.importorskip("sides_video")


@pytest.fixture(scope="module")
def vid(SV):
    return SV.Video(str(REPO / "studio" / "songs" / "fixation"), 7, 40.0, 55.0)


def test_lines_fit_and_do_not_beg(SV):
    for bank in (SV.OPEN, SV.RULE, SV.MID, SV.END):
        for s in bank:
            rows = SV.Video.wrap(s, 20 if len(s) <= 20 else 24).split('\n')
            assert len(rows) <= 2 and max(map(len, rows)) <= 24, s
            assert not BAIT.search(s), s


def test_jumps_keep_their_distance(SV):
    hits = [(0.0, 1.0), (0.1, 0.9), (0.2, 0.2), (0.5, 0.8), (0.55, 0.3), (1.0, 0.35)]
    got = SV.jumps(hits)
    assert [t for t, _ in got] == [0.0, 0.5]                    # 0.1 is inside the gap, 0.2 and 1.0 are too quiet
    ts = [t for t, _ in SV.jumps([(k * 0.11, 1.0) for k in range(40)])]
    assert all(b - a >= SV.GAP - 1e-9 for a, b in zip(ts, ts[1:]))


def test_apart_is_zero_for_the_same_hits_and_one_for_turns(SV):
    a = [(k * 0.5, 1.0) for k in range(10)]
    assert SV.apart(a, a) == 0.0
    assert SV.apart(a, [(t + 0.25, s) for t, s in a]) == 1.0
    assert SV.apart(a[:3], a) == 0.0                            # too few hits to be a side


def test_every_jump_is_a_hit_in_that_sides_stem(SV, vid):
    assert set(vid.names) <= set(SV.STEMS) and len(set(vid.names)) == 2 and '|'.join(sorted(vid.names)) in {'|'.join(sorted(p.split('|'))) for p in SV.PAIRS}
    assert vid.score[vid.pair] >= 0.4
    for k, name in enumerate(vid.names):
        hits = [int(round(t * SV.FPS)) for t, _ in vid.hits[name]]
        before = [f for f, _ in vid.jump[k] if f < vid.f_all]
        assert len(before) >= 6
        assert all(f in hits for f in before), name            # nothing invented
        assert all(vid.flash[k][f] > 0.5 for f in before)       # and the side is lit when it jumps


def test_the_end_is_everybody_on_the_beat(SV, vid):
    assert vid.f_rule < vid.f_mid <= vid.f_all < vid.n and vid.n - vid.f_all >= 2.5 * SV.FPS
    ends = [[f for f, _ in vid.jump[k] if f >= vid.f_all] for k in range(2)]
    assert ends[0] == ends[1] and len(ends[0]) >= 3 and set(ends[0]) <= set(vid.beats)
    p = vid.frame_plan(ends[0][1] + 2)
    assert p['all'] == 1 and p['hop'][0][0] >= 0 and p['hop'][1][0] >= 0 and min(p['flash']) > 0.5


def test_the_tally_counts_the_jumps_drawn(vid):
    for k in range(2):
        assert vid.count(k, -1) == 0 and vid.count(k, vid.n) == len(vid.jump[k])
        assert all(vid.count(k, f) - vid.count(k, f - 1) >= 1 for f, _ in vid.jump[k])


def test_the_plan_names_two_stems_and_their_colours(SV, vid):
    plan = vid.plan([0, 100])
    assert [s['stem'] for s in plan['sides']] == [SV.STEMS[n] for n in vid.names]
    assert plan['sides'][0]['colour'] != plan['sides'][1]['colour'] and (plan['w'], plan['h']) == (270, 480)
    assert all(set(f) == {'i', 'u', 'flash', 'hop', 'all', 'kick'} for f in plan['frames'])


@pytest.mark.skipif(importlib.util.find_spec("bpy") is None, reason="Blender's Python module is not installed")
def test_a_lit_side_is_brighter_than_the_dark_one(SV, vid, tmp_path):
    import numpy as np
    f = next(f for f, _ in vid.jump[0] if f < vid.f_all and vid.flash[1][f + 1] < 0.15)       # the left side lit, the right dark
    vid._sheet = [f + 1]; vid.blender([f + 1]); vid.wait()
    img, _ = vid.layer(f + 1); crowd = img[200:330]
    assert crowd[:, :125].mean() > 1.5 * crowd[:, 145:].mean()


# ---- the trial lane

def _nightly():
    import importlib; sys.path.insert(0, str(REPO / "tests"))
    return importlib.import_module("test_nightly").N


def test_the_trial_lane_marks_a_whole_target_or_only_some_options():
    lane = _nightly()['lane']
    assert lane({'trial': True}, None, {}) == {'trial': True}
    assert lane({'trial': True}, {'caption': 'x'}, {}) == {'caption': 'x', 'trial': True}
    t = {'trial': {'program': ['julia', 'sort']}}
    assert lane(t, {'a': 1}, {'program': 'sort'}) == {'a': 1, 'trial': True}
    assert lane(t, {'a': 1}, {'program': 'seeds'}) == {'a': 1}
    assert lane({}, None, {'program': 'sort'}) is None and lane({'trial': False}, {'a': 1}, {}) == {'a': 1}


def test_the_real_trial_lanes():
    import yaml
    cfg = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))
    acc = {a['name']: a for a in yaml.safe_load((REPO / "accounts.yaml").read_text(encoding="utf-8"))['accounts']}
    lanes = {(t['campaign'], t['style']): t for t in cfg['targets'] if t.get('trial')}
    assert {('tiny_code', 'tinycode'), ('physics_sims', 'marble'), ('physics_sims', 'smoke')} <= set(lanes)
    # 2026-12-15 (Dylan: "trial reels for all the accounts"): every experimental style on every page starts as a trial
    assert {('illusions', 'depth'), ('illusions', 'angle'), ('illusions', 'ghost'), ('petri_dish', 'turing'), ('petri_dish', 'ebru'),
            ('stare_lab', 'measure'), ('lowpoly_stories', 'planet')} <= set(lanes)
    # Dylan, 2026-12-15: only physics bounce, ascii terminal and tiny code have trial reels (and the two band accounts,
    # which post nothing else). A lane marker on any other page changes nothing until its account is given `trial_lane`.
    assert {a_['name'] for a_ in acc.values() if a_.get('trial_lane')} == {'physics_ig', 'ascii_ig', 'tinycode_ig'}
    assert ('ascii_art', 'cover_ascii') in lanes and lanes[('ascii_art', 'cover_ascii')]['mix']['scene']['|'.join(lanes[('ascii_art', 'cover_ascii')]['trial']['scene'])] == 2
    band = {a_['name'] for a_ in acc.values() if a_.get('trial_reels')}
    assert band == {'close_quarters_ig', 'dylancantor23_ig'}                # the only accounts where a refused trial is never posted normally
    for (camp, style), t in lanes.items():
        conf = yaml.safe_load((REPO / "campaigns" / camp / "config.yaml").read_text(encoding="utf-8"))
        for name in conf['accounts']['names']:                 # a trial reel needs the direct Instagram route, and joins the profile on its numbers
            assert acc[name]['provider'] == 'instagram' and acc[name].get('trial_graduation') == 'SS_PERFORMANCE', name
        if isinstance(t['trial'], dict):
            for knob, opts in t['trial'].items(): assert opts and knob in (t.get('mix') or {}), (camp, knob)
    tiny = lanes[('tiny_code', 'tinycode')]; conf = yaml.safe_load((REPO / "campaigns" / "tiny_code" / "config.yaml").read_text(encoding="utf-8"))
    assert tiny['per_night'] == conf['posting']['posts_per_day'] == 7
    assert tiny['mix']['program']['|'.join(tiny['trial']['program'])] == 2
