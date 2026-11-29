"""An account never shows the same seconds of the same clip twice (studio/used.py), 2026-11-28: on rocket.league.lit
every post whose footage an earlier one had shown got 7-17 views, every post of unseen footage 136-381."""

import json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "studio"))
import used  # noqa: E402


def test_a_renderer_record_comes_in_one_shape():
    assert used.of_recipe({"clips": ["a.mp4"]}) == {"footage": ["a.mp4"]}
    assert used.of_recipe({"footage": ["k1"], "segments": [["k2", 1, 4.5]]}) == {"footage": ["k1", "k2"], "segments": [["k2", 1.0, 4.5]]}
    assert used.of_recipe({"knobs": {}}) == {}


def test_shown_stretches_are_skipped(tmp_path, monkeypatch):
    entries = [{"footage": ["whole.mp4"]}, {"footage": ["part.mp4"], "segments": [["part.mp4", 10.0, 14.0]]}]
    p = used.write(entries, str(tmp_path / "u.json")); monkeypatch.setenv("CQ_USED", p); U = used.load()
    assert used.seen(U, "whole.mp4") and used.overlap(U, "whole.mp4", 0, 5) == 5
    assert used.free(U, "whole.mp4", 0, 60, 4) is None                     # shown with no stretch recorded: all of it
    assert used.overlap(U, "part.mp4", 12, 20) == 2.0
    assert used.free(U, "part.mp4", 8, 30, 5) == (14.0, 19.0)               # the first unseen 5 s
    assert used.free(U, "new.mp4", 0, 10, 4) == (0, 4) and not used.seen(U, "new.mp4")


def test_no_record_means_nothing_is_shown(monkeypatch):
    monkeypatch.delenv("CQ_USED", raising=False)
    assert used.load() == {} and not used.seen({}, "x")
