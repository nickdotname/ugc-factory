"""studio/slice_video.py (nyc.daily.aesthetic): the trip round the block, planned without drawing it."""
import json, random, sys
from pathlib import Path

import pytest, yaml

REPO = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(REPO / "studio"))
import slice_video as S


def test_every_order_has_its_stops_once():
    for el in (None, "7"):
        for seed in range(60):
            first = random.Random(seed).choice(S.STREET); g = S.order(random.Random(seed), el, first)
            assert len(g) == S.LEGS and g[0] == "steal" and g[1] == first and len(set(g)) == len(g)
            assert ("train" in g) == bool(el) and g[6:8] == ["tank", "laundry"]


def test_an_el_only_where_one_runs():
    import nycfeel_places as P
    for k, b in S.BLOCKS.items():
        assert len(set(b["streets"])) == 4
        if b["el"]: assert b["el"] in P.BORO_LINES[b["boro"]]


@pytest.mark.parametrize("slug", ["talk", "prologue", "fixation"])
def test_it_ends_inside_the_song_and_lands_on_beats(slug):
    pytest.importorskip("soundfile"); pytest.importorskip("librosa")
    d = REPO / "studio" / "songs" / slug; song = json.loads((d / "song.json").read_text()); import soundfile as sf
    for t0 in (0, 40, 9999):
        ts, at, dur = S.clock(song, t0, str(d)); assert len(at) == S.LEGS + 1 and all(1.3 < b - a < 2.6 for a, b in zip(at, at[1:]))
        assert 15 < dur < 28 and ts + dur <= sf.info(str(d / "master.ogg")).duration + .01


def test_the_page_draws_every_gag_the_plan_can_ask_for():
    page = (REPO / "studio/animkit/skills/slice/slice.html").read_text()
    for g in S.STREET + ["steal", "train", "tank", "laundry"]: assert "K.%s = " % g in page


def test_live_in_the_postcards_slot():
    t = [t for t in yaml.safe_load((REPO / "studio/nightly.yaml").read_text())["targets"] if t["style"] == "slice"]
    assert len(t) == 1 and t[0]["campaign"] == "nyc_daily" and not t[0]["paused"] and t[0]["per_night"] == 1
    c = yaml.safe_load((REPO / "campaigns/nyc_daily/config.yaml").read_text())
    assert c["selection"]["style_quota"] == {"held": 1, "nycdata": 1, "slice": 1} and c["posting"]["posts_per_day"] == 2


def test_never_the_same_block_two_nights_running():
    sys.path.insert(0, str(REPO / "tests")); from test_nightly import N                                  # nightly.py's functions, without running the night
    assert N["SUBJECT"]["slice"] == "block"
    menu = {"block": sorted(S.BLOCKS)}; t = {"per_night": 1}; n = N["window_of"](t, menu, {}, "block"); assert n == 3
    for seed in range(20):
        r = random.Random(seed); past = []
        for _ in range(30):
            past.append(N["freshen"]("slice", menu, {"block": r.choice(menu["block"])}, past[-n:], {}, r)["block"])
        assert all(past[i] not in past[max(0, i - n):i] for i in range(len(past)))
    from src import cli                                         # and booking holds a block back, whatever is in stock
    subject, nights = cli._studio_subjects(); assert subject["slice"] == "block" and nights == 3
    clips = {"talk": {"hook_%d.mp4" % i: "slice block=" + b for i, b in enumerate(menu["block"])}}
    from src.config import load_campaign
    assert cli._hold_days(load_campaign(REPO / "campaigns", "nyc_daily"), clips, nights)["slice"] >= 2
