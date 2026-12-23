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


def test_it_waits_for_dylan():
    t = [t for t in yaml.safe_load((REPO / "studio/nightly.yaml").read_text())["targets"] if t["style"] == "slice"]
    assert len(t) == 1 and t[0]["campaign"] == "nyc_daily" and t[0]["paused"] is True
