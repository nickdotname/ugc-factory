"""8bit.tests `tap` (studio/mathviz/tests8.py, 2026-12-08): the play-along test is on the menu and leads it."""
import re
from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / "studio" / "mathviz" / "tests8.py").read_text(encoding="utf-8")


def test_tap_is_on_the_menu_and_leads_it():
    m = re.search(r"TEST = K.pick\('test', \[(.*?)\], _r, weights=\[(.*?)\]\)", SRC)
    names = [x.strip(" '") for x in m.group(1).split(",")]; weights = [int(x) for x in m.group(2).split(",")]
    assert len(names) == len(weights) and "tap" in names
    assert weights[names.index("tap")] == max(weights)
    assert (weights[names.index("tap")] + weights[names.index("code")]) * 2 >= sum(weights)      # the two play-along tests are over half (code: 2026-12-10)
    assert "'tap': 28" in SRC and "'tap': Tap" in SRC and "class Tap:" in SRC


def test_tap_asks_for_hands_not_for_comments():
    body = SRC[SRC.index("class Tap:"):SRC.index("T = {'pause'")]
    assert "TAP THE TABLE ON EVERY HIT" in body and "LEVEL 3" in body
    assert not any(w in body.upper() for w in ("COMMENT", "FOLLOW", "TAG A", "SHARE", "LIKE IF"))


def test_code_is_a_keypad_you_type_on_the_beat():
    """2026-12-10 (TYPE THE CODE): on the menu, three levels that say what they are, 17 keys, and it asks for thumbs."""
    assert "'code': 28" in SRC and "'code': Code" in SRC
    body = SRC[SRC.index("class Code:"):SRC.index("T = {'pause'")]
    assert "TYPE THE CODE" in body and "TAP THE KEYS ON THE BEAT" in body and "FROM MEMORY" in body and "TWICE AS FAST" in body
    plan = eval(re.search(r"PLAN = (\(\(.*?\)\))\s", body).group(1))
    assert [p[1] for p in plan] == [4, 5, 8] and [p[4] for p in plan] == [False, True, True] and plan[2][3] == 0.5
    for start, n, first, gap, hidden in plan:                                           # each level's keys end before the next begins, the last before the end card
        assert start < first and first + (n - 1) * gap < start + 8
    assert "or self.rounds[:1]" in body                                                 # the frames before beat 1 are level 1 (the first full render died on frame 0)
    assert "if d != code[-1]" in body                                                   # never the same key twice running: a double press cannot be seen
    assert not any(w in body.upper() for w in ("COMMENT", "FOLLOW", "TAG A", "SHARE", "LIKE IF"))
