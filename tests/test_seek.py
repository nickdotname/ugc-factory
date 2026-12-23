"""zoom.into.art's `seek` (studio/seek_video.py, 2026-12-22): every thing is sourced, clear of the question's card, and
out of sight when its round starts."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
WORKS = json.loads((REPO / "studio" / "detail" / "seek.json").read_text(encoding="utf-8"))["works"]
WINDOW = {"proverbs": 1080 / (5649 * 1920 / 4000)}                     # the share of the picture's width on screen


def test_sets_can_be_played():
    for w in WORKS:
        assert w["src"].startswith("https://") and len({t["id"] for t in w["things"]}) == len(w["things"])
        by = {t["id"]: t for t in w["things"]}; seen = WINDOW[w["key"]]
        assert len({tuple(s) for s in w["sets"]}) == len(w["sets"]) >= 9
        for s in w["sets"]:
            assert len(set(s)) == 3
            left = by[s[0]]["x"] > 0.5
            for j, i in enumerate(s):
                x = by[i]["x"]; from_left = left == (j % 2 == 0)
                assert x > seen if from_left else x < 1 - seen, (s, i)


def test_nothing_hides_behind_the_card():
    pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("PIL")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    import seek_video as S
    for w in WORKS:
        for t in w["things"]:
            bottom = S.CARD + 66 + 94 * len(S.Video.card(t)[0])
            assert t["y"] * 1920 - 45 > bottom and t["y"] < 0.8, (t["id"], bottom)


def test_wired_and_paused():
    yaml = pytest.importorskip("yaml")
    t = next(t for t in yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))["targets"] if t.get("style") == "seek")
    assert t["campaign"] == "museum_zoom" and t["paused"] is True
