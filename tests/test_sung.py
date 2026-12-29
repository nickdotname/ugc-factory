"""No page posts just an instrumental (Dylan, 2026-12-29)."""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "studio"))
sys.path.insert(0, REPO)
import sung  # noqa: E402

from src import cli  # noqa: E402


def test_the_three_songs_without_a_vocal_are_out_everywhere_but_the_band():
    for s in ("epilogue-dismissal", "passage-waiting", "recess-rewind"):
        assert sung.why_not(s, None, "stare_lab") and not sung.why_not(s, None, "cq_producer")


def test_a_stretch_needs_singing():
    assert sung.why_not("fixation", [12.08, 41.81], "toon_edits")
    assert not sung.why_not("suspended", [9.0, 30.0], "toon_edits")
    assert not sung.why_not("no-such-song", [0, 9], "toon_edits")


def test_old_clips_are_not_booked():
    assert cli._no_singing({"song": "epilogue-dismissal", "window": [1, 9]}, "petri_dish")
    assert cli._no_singing({"song": "suspended", "window": [9.0, 30.0]}, "petri_dish") is None
    assert cli._no_singing({"song": "epilogue-dismissal"}, "cq_band") is None


def test_nightly_asks():
    with open(os.path.join(REPO, "studio", "nightly.py"), encoding="utf-8") as fh:
        src = fh.read()
    assert src.count("_sung.why_not(") == 2
