"""The studio ran twice on 2026-12-24 and pages posted films twice: a night is made once a campaign (scripts/studio_once.py), and a clip whose
recipe the second run replaced is still known for a copy (scripts/print_orphans.py, src/cli.py)."""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

from src import cli, lookalike as L
from tests.test_lookalike import _film, _with_prints

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import print_orphans as P  # noqa: E402
import studio_once as O  # noqa: E402

NOW = dt.datetime(2026, 12, 24, 8, 30, tzinfo=dt.timezone.utc)


def _run(i: int, name: str, when: str = "2026-12-24T06:46:26Z", status: str = "completed", end: str | None = "success") -> dict:
    return dict(id=i, display_title=O.title(name), status=status, conclusion=end, created_at=when)


def test_the_second_run_of_a_night_stands_down() -> None:
    first = _run(1, "physics_sims")
    assert not O.go([first], 2, O.title("physics_sims"), NOW)
    assert not O.go([_run(1, "physics_sims", status="in_progress", end=None)], 2, O.title("physics_sims"), NOW)
    assert O.go([first], 1, O.title("physics_sims"), NOW)                                  # the first itself
    assert O.go([first], 2, O.title("algo_races"), NOW) and O.go([first], 2, O.title(""), NOW)   # other pages, and the plain nightly
    assert O.go([_run(1, "physics_sims", end="cancelled")], 2, O.title("physics_sims"), NOW)     # a lost night is made again
    assert O.go([_run(1, "physics_sims", when="2026-12-23T06:46:26Z")], 2, O.title("physics_sims"), NOW)


def test_a_clip_with_no_recipe_finds_its_twin() -> None:
    a, b = ("talk", "hook_22.mp4", "2026-12-24T07:17:00Z", 1, 5_813_990), ("talk", "hook_23.mp4", "2026-12-24T08:06:00Z", 2, 5_815_000)
    c, d = ("talk", "hook_24.mp4", "2026-12-25T08:06:00Z", 3, 5_814_000), ("fixation", "hook_09.mp4", "2026-12-24T08:06:00Z", 4, 5_814_000)
    lib = [a, b, c, d]
    assert P.orphans(lib, {"nightly": [{"creative": "talk", "clip": "hook_23.mp4"}]}, {"talk/hook_24.mp4": "x"}) == [a, d]
    assert P.twins(a, lib) == [b]
    assert P.is_twin(7.8697, 7.8697, .17) and not P.is_twin(7.87, 7.2, .17) and not P.is_twin(7.87, 7.87, 1.1)


def test_booking_knows_a_clip_without_a_recipe_for_a_copy(tmp_path: Path, monkeypatch) -> None:
    config = _with_prints(tmp_path, monkeypatch, {"hook_23.mp4": _film(1), "hook_24.mp4": _film(4)})
    book = tmp_path / "prints.json"
    book.write_text(json.dumps({config.slug: {"talk/hook_22.mp4": _film(1), "talk/hook_30.mp4": _film(1, noise=20)}}), encoding="utf-8")
    monkeypatch.setattr(cli, "PRINTS_FILE", book)
    prints = cli._clip_prints(config)
    lost = prints[("talk", "hook_22.mp4")]
    assert lost[0] == "" and cli._is_copy(lost, prints[("talk", "hook_23.mp4")]) and cli._is_copy(prints[("talk", "hook_23.mp4")], lost)
    assert not cli._is_copy(lost, prints[("talk", "hook_24.mp4")])
    assert L.same(_film(1), _film(1, noise=20)) and not cli._is_copy(prints[("talk", "hook_30.mp4")], prints[("talk", "hook_23.mp4")])   # only alike: its style is not known, so it goes
