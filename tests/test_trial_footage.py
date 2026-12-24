"""New band footage can be tried on non-followers first: a clip marked `trial` in studio/lofi/index.json makes every
video built from it a trial reel, while the band account itself posts normal reels (2026-11-28)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from src import cli

REPO = Path(__file__).resolve().parents[1]


class _Cfg:
    slug = "band"


def test_trial_clips_come_from_the_recipes_plan(tmp_path, monkeypatch) -> None:
    camp = tmp_path / "band"; camp.mkdir()
    (camp / "recipes.json").write_text(json.dumps({"nightly": [
        {"creative": "wbtsa", "clip": "hook_30.mp4", "style": "cutout", "plan": {"footage": ["plaza_a1"], "trial": True}},
        {"creative": "wbtsa", "clip": "hook_31.mp4", "style": "cutout", "plan": {"footage": ["wbtsa_b1"], "trial": False}},
        {"creative": "wbtsa", "clip": "hook_32.mp4", "style": "band"},
    ]}), encoding="utf-8")
    monkeypatch.setattr(cli, "_campaign_dir", lambda slug: tmp_path / slug)
    assert cli._trial_clips(_Cfg()) == {"wbtsa": {"hook_30.mp4"}}


def _lofi(monkeypatch):
    """studio/lofi_video.py reads its song from argv when imported: give it a real one."""
    import pytest
    pytest.importorskip("numpy"); pytest.importorskip("cv2")       # studio packages: not in the posting-core CI job
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    monkeypatch.setattr(sys, "argv", ["lofi_video.py", str(REPO / "studio" / "songs" / "wont-be-the-same-again")])
    import lofi_video as LV
    return LV


def test_a_video_says_it_used_trial_footage(monkeypatch) -> None:
    LV = _lofi(monkeypatch)
    monkeypatch.setattr(LV.LIB, "index", lambda: {"clips": [{"id": "plaza_a1", "trial": True}, {"id": "wbtsa_b1"}]})
    LV.USED.clear(); LV.USED.update({"wbtsa_b1"})
    assert LV.footage_record() == {"footage": ["wbtsa_b1"], "trial": False}
    LV.USED.add("plaza_a1")
    assert LV.footage_record() == {"footage": ["plaza_a1", "wbtsa_b1"], "trial": True}


def test_the_newest_clip_of_a_person_wins_where_two_overlap(monkeypatch) -> None:
    LV = _lofi(monkeypatch)
    monkeypatch.setattr(LV, "CLIPS", {"b": [("wbtsa_b1", 80.0, 571, 10), ("plaza_b1", 111.27, 125, 10)]})
    monkeypatch.setattr(LV.LIB, "frame", lambda cid, k: cid)
    LV._cache.clear(); LV.USED.clear()
    assert LV.person("b", 115.0) == "plaza_b1" and LV.person("b", 90.0) == "wbtsa_b1"


def test_recent_renders_are_picked_first(tmp_path, monkeypatch) -> None:
    """Libraries hold days of videos made by older code: what nightly rendered in the last two days is six times likelier."""
    camp = tmp_path / "band"; camp.mkdir()
    (camp / "recipes.json").write_text(json.dumps({"nightly": [
        {"creative": "talk", "clip": "hook_01.mp4", "style": "band", "date": "2026-11-20"},
        {"creative": "talk", "clip": "hook_02.mp4", "style": "cutout", "date": "2026-11-27"},
        {"creative": "talk", "clip": "hook_03.mp4", "style": "band", "date": "2026-11-28"},
    ]}), encoding="utf-8")
    monkeypatch.setattr(cli, "_campaign_dir", lambda slug: tmp_path / slug)

    class Sel:
        favour_styles = {"cutout": 3}

    class Cfg:
        slug = "band"; selection = Sel()

    assert cli._style_boost(Cfg()) == {"talk": {"hook_02.mp4": 3.0 * cli.RECENT_FACTOR, "hook_03.mp4": cli.RECENT_FACTOR}}


def test_a_clip_can_be_muted_for_one_song_only() -> None:
    """Library names repeat across songs: 'suspended/hook_06.mp4' holds out that song's clip and no other's."""
    from src.clips import ClipRoster
    r = ClipRoster(disabled=("suspended/hook_06.mp4", "hook_99.mp4"))
    assert not r.is_enabled("hook_06.mp4", "suspended") and r.is_enabled("hook_06.mp4", "talk")
    assert not r.is_enabled("hook_99.mp4", "talk") and r.is_enabled("hook_06.mp4")


def test_a_marked_video_is_a_trial_only_on_an_account_that_has_trial_reels() -> None:
    """Dylan, 2026-12-15: only three niche pages have trial reels. The lane's mark (plan.trial) sends a trial where the
    account says so (accounts.yaml trial_lane) and an ordinary reel everywhere else."""
    import inspect
    src = inspect.getsource(cli)
    assert "account.trial_lane\n            and item.parts" in src
    from src.accounts import AccountConfig
    import pytest
    with pytest.raises(ValueError, match="trial_lane"):
        AccountConfig(name="x", network="youtube", provider="buffer", post_type="short", api_key_secret="BUFFER_API_KEY", channel_id="1", trial_lane=True)
    ok = AccountConfig(name="x", network="instagram", post_type="reel", api_key_secret="BUFFER_API_KEY", channel_id="1", trial_lane=True)
    assert ok.trial_lane and ok.trial_graduation.value == "MANUAL"          # 2026-12-23: Buffer has trial reels too

