"""A new style's first video does not wait behind a full backlog, in render or at top-up (2026-12-22: rotation.illusions'
hollow and spinodd sat in the library while 12 older clips were carried over for 9 slots)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from src import cli
from src.config import CampaignConfig
from src.models import History, HistoryEntry, QueueItem

NOW = datetime(2026, 12, 22, 17, 0, tzinfo=timezone.utc)
CLIPS = {"hook_01.mp4": "illusion", "hook_02.mp4": "illusion", "hook_03.mp4": "hollow", "hook_04.mp4": "hollow", "hook_05.mp4": "waiting"}
HOOKS = {"talk": tuple(CLIPS)}


@pytest.fixture()
def config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> CampaignConfig:
    (tmp_path / "campaigns" / "page").mkdir(parents=True)
    monkeypatch.setattr(cli, "CAMPAIGNS_DIR", tmp_path / "campaigns")
    (tmp_path / "campaigns" / "page" / "recipes.json").write_text(json.dumps({"nightly": [
        {"creative": "talk", "clip": c, "style": s, "knobs": {}} for c, s in CLIPS.items()]}), encoding="utf-8")
    nightly = tmp_path / "nightly.yaml"
    nightly.write_text("targets:\n- {campaign: page, style: illusion, per_night: 4}\n- {campaign: page, style: hollow, per_night: 1}\n"
                       "- {campaign: page, style: waiting, per_night: 1, paused: true}\n", encoding="utf-8")
    monkeypatch.setattr(cli, "NIGHTLY_FILE", nightly)
    return CampaignConfig.model_validate({
        "slug": "page", "timezone": "America/New_York", "creatives": [{"name": "talk"}],
        "composition": {"bodies_per_video": 0},
        "selection": {"dedupe_on": ["hook"], "style_quota": {"illusion": 4, "hollow": 2, "waiting": 1}},
        "buffer": {"api_key_secret": "BUFFER_API_KEY", "channel_id": "x"}, "notify": {"webhook_secret": "DISCORD_WEBHOOK"},
    })


def item(id_: str, clip: str, hour: int = 0) -> QueueItem:
    return QueueItem(id=id_, scheduled_for=NOW + timedelta(hours=hour), rendered_at=NOW, video_url="https://x/v.mp4",
                     caption="c", creative="talk", parts={"hook": clip})


def rendered(*items: QueueItem) -> History:
    return History(entries=[HistoryEntry(tuple_hash=i.id, timestamp=NOW, item_id=i.id, hook=i.parts["hook"], bodies=(), music=None,
                                         caption="c", creative="talk") for i in items])


def test_render_makes_a_style_nobody_has_seen_even_with_a_full_backlog(config) -> None:
    old = item("a", "hook_01.mp4")
    assert cli._debuts_to_make(config, rendered(old), [old], HOOKS) == ["hollow"]           # not `waiting`: its target is paused
    new = item("b", "hook_03.mp4")
    assert cli._debuts_to_make(config, rendered(old, new), [old, new], HOOKS) == []          # one is on its way
    assert cli._debuts_to_make(config, rendered(old), [old], {"talk": ("hook_01.mp4",)}) == []   # nothing in the library


def test_the_quota_is_filled_from_the_debut_first(config) -> None:
    full = cli._debuts_first(config, ["hollow"]).selection.style_quota
    assert list(full or {}) == ["hollow", "illusion", "waiting"] and (full or {})["hollow"] == 2
    assert (cli._debuts_first(config, ["hollow"], one_each=True).selection.style_quota or {})["hollow"] == 1
    assert cli._debuts_first(config, []) is config


def test_top_up_books_one_of_the_new_style_before_the_backlog(config) -> None:
    ready = [item("a", "hook_01.mp4", 1), item("b", "hook_02.mp4", 2), item("c", "hook_03.mp4", 3), item("d", "hook_04.mp4", 4)]
    old, shown = item("y", "hook_02.mp4"), item("z", "hook_04.mp4")
    assert [i.id for i in cli._debut_items_first(ready, config, rendered(*ready, old))] == ["c", "a", "b", "d"]
    # hollow already went out once: back to the usual order
    assert [i.id for i in cli._debut_items_first(ready[:3], config, rendered(*ready[:3], old, shown))] == ["a", "b", "c"]


def test_a_serial_goes_ahead_of_the_backlog_every_time(config, tmp_path: Path) -> None:
    f = tmp_path / "nightly.yaml"
    f.write_text(f.read_text(encoding="utf-8").replace("style: hollow, per_night: 1", "style: hollow, per_night: 1, first: true"), encoding="utf-8")
    old, one, two = item("a", "hook_01.mp4"), item("b", "hook_03.mp4"), item("c", "hook_04.mp4", 1)
    assert cli._debuts_to_make(config, rendered(old, one), [old], HOOKS) == ["hollow"]           # one was posted, the next is in the library
    assert cli._debuts_to_make(config, rendered(old, one, two), [old], HOOKS) == []              # nothing new to make
    assert [i.id for i in cli._debut_items_first([old, two], config, rendered(item("d", "hook_02.mp4"), old, one, two))] == ["c", "a"]
