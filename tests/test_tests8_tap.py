"""8bit.tests `tap` (studio/mathviz/tests8.py, 2026-12-08): the play-along test is on the menu and leads it."""
import re
from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / "studio" / "mathviz" / "tests8.py").read_text(encoding="utf-8")


def test_tap_is_on_the_menu_and_leads_it():
    m = re.search(r"TEST = K.pick\('test', \[(.*?)\], _r, weights=\[(.*?)\]\)", SRC)
    names = [x.strip(" '") for x in m.group(1).split(",")]; weights = [int(x) for x in m.group(2).split(",")]
    assert len(names) == len(weights) and "tap" in names
    assert weights[names.index("tap")] == max(weights) and weights[names.index("tap")] * 2 >= sum(weights)
    assert "'tap': 28" in SRC and "'tap': Tap" in SRC and "class Tap:" in SRC


def test_tap_asks_for_hands_not_for_comments():
    body = SRC[SRC.index("class Tap:"):SRC.index("T = {'pause'")]
    assert "TAP THE TABLE ON EVERY HIT" in body and "LEVEL 3" in body
    assert not any(w in body.upper() for w in ("COMMENT", "FOLLOW", "TAG A", "SHARE", "LIKE IF"))
