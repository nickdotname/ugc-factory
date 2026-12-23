"""Engine fixes from the 2026-11-29 account review (docs/brain/log.md, 2026-11-29).

1. Library clips whose recipe nightly.yaml now retires (a knob's `retire:`, a dropped style) are not booked: render
   leaves them out and topup cancels any already queued.
2. close__quarters' style quota is a cap: a style gets its slots and no more.
3. `repeats: false` holds after the hook cooldown: history hashes are recomputed under today's dedupe_on.
4. Only text pages' recipes put `plan.caption` at the head of a caption (it is a font name on band/producer).
5. earth's caption banks split by scene; physics/earth have no stale per-song banks.
"""

from __future__ import annotations

import io
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from src import cli
from src.config import CampaignConfig
from src.descriptions import load_bank
from src.logging import StructuredLogger
from src.models import AccountPost, History, HistoryEntry, QueueItem, QueueStatus, Selection
from src.platforms import Service
from src.queue import Queue
from src.selector import AssetLibrary, Selector, tuple_hash
from src.ports import FrozenClock, SeededRng

REPO = Path(__file__).resolve().parent.parent
NOW = datetime(2026, 11, 29, 21, 0, tzinfo=timezone.utc)


def _log() -> StructuredLogger:
    return StructuredLogger({}, io.StringIO())


def _config(tmp_path: Path, monkeypatch, recipes: list[dict], nightly: list[dict] | None = None, **selection) -> CampaignConfig:
    campaigns = tmp_path / "campaigns"
    (campaigns / "fix").mkdir(parents=True)
    monkeypatch.setattr(cli, "CAMPAIGNS_DIR", campaigns)
    (campaigns / "fix" / "recipes.json").write_text(json.dumps({"nightly": recipes}), encoding="utf-8")
    yaml_path = tmp_path / "nightly.yaml"
    import yaml
    yaml_path.write_text(yaml.safe_dump({"targets": nightly or []}), encoding="utf-8")
    monkeypatch.setattr(cli, "NIGHTLY_FILE", yaml_path)
    songs = sorted({r["creative"] for r in recipes}) or ["talk"]
    return CampaignConfig.model_validate({
        "slug": "fix", "timezone": "America/New_York",
        "creatives": [{"name": s, "title": s.title(), "assets_release": f"assets-fix-{s}"} for s in songs],
        "composition": {"bodies_per_video": 0},
        "selection": {"dedupe_on": ["hook"], "repeats": False, "hook_cooldown_days": 4, "caption_cooldown_days": 0,
                      **selection},
        "buffer": {"api_key_secret": "BUFFER_API_KEY", "channel_id": "x"},
        "notify": {"webhook_secret": "DISCORD_WEBHOOK"},
    })


def _library(*hooks: str) -> AssetLibrary:
    return AssetLibrary(hooks=hooks, bodies=(), music=(), captions=("caption a\nsong", "caption b\nsong"),
                        bodies_required=False)


class TestRetiredStock:
    RECIPES = [
        {"creative": "talk", "clip": "hook_01.mp4", "style": "psy", "knobs": {"field": "spiral", "strobe": False}},
        {"creative": "talk", "clip": "hook_02.mp4", "style": "psy", "knobs": {"field": "tunnel", "strobe": True}},
        {"creative": "talk", "clip": "hook_03.mp4", "style": "psy", "knobs": {"field": "tunnel", "strobe": False}},
        {"creative": "talk", "clip": "hook_04.mp4", "style": "collage", "knobs": {}},
        {"creative": "talk", "clip": "hook_05.mp4", "style": "band", "knobs": {"cut": "tight"}},
        {"creative": "talk", "clip": "hook_06.mp4", "style": "retro", "knobs": {"hook": "spot"}},
    ]
    NIGHTLY = [
        {"campaign": "fix", "style": "psy", "per_night": 1, "retire": {"field": ["spiral"], "strobe": ["true"]}},
        {"campaign": "fix", "style": "band", "per_night": 0},
        {"campaign": "fix", "style": "retro", "per_night": 2, "paused": True, "retire": {"hook": ["none"]}},
        {"campaign": "other", "style": "collage", "per_night": 3},
    ]

    def test_retired_knobs_and_dropped_styles_are_named(self, tmp_path, monkeypatch) -> None:
        config = _config(tmp_path, monkeypatch, self.RECIPES, self.NIGHTLY)
        retired = cli._retired_clips(config)["talk"]
        assert set(retired) == {"hook_01.mp4", "hook_02.mp4", "hook_04.mp4", "hook_05.mp4"}
        assert "field=spiral" in retired["hook_01.mp4"]
        assert "strobe=true" in retired["hook_02.mp4"]               # a recipe's True is the menu's 'true'
        assert "no longer made" in retired["hook_04.mp4"]            # collage has no target on this campaign
        assert "dropped" in retired["hook_05.mp4"]                   # band is per_night 0
        # a paused target keeps its stock; the campaign's own pause is what stops it

    def test_require_retires_clips_without_the_knob(self, tmp_path, monkeypatch) -> None:
        # nycfeel's pre-engine montages carry no `format` (2026-12-17): nightly.yaml `require: [format]` retires them
        recipes = [{"creative": "talk", "clip": "hook_07.mp4", "style": "nycfeel", "knobs": {"lead": "avenue", "borough": "bronx"}},
                   {"creative": "talk", "clip": "hook_08.mp4", "style": "nycfeel", "knobs": {"format": "montage", "lead": "avenue"}}]
        config = _config(tmp_path, monkeypatch, recipes, [{"campaign": "fix", "style": "nycfeel", "per_night": 2, "require": ["format"]}])
        retired = cli._retired_clips(config)["talk"]
        assert set(retired) == {"hook_07.mp4"} and "no format knob" in retired["hook_07.mp4"]

    def test_keep_stock_and_no_nightly_target(self, tmp_path, monkeypatch) -> None:
        nightly = [dict(self.NIGHTLY[1], keep_stock=True), self.NIGHTLY[0]]
        config = _config(tmp_path, monkeypatch, self.RECIPES, nightly)
        assert "hook_05.mp4" not in cli._retired_clips(config)["talk"]
        config = _config(tmp_path / "b", monkeypatch, self.RECIPES, [])
        assert cli._retired_clips(config) == {}                       # not a studio campaign: nothing is touched

    def test_render_pools_lose_retired_clips(self, tmp_path, monkeypatch) -> None:
        config = _config(tmp_path, monkeypatch, self.RECIPES, self.NIGHTLY)
        hooks = tuple(r["clip"] for r in self.RECIPES)
        pools = cli._without_retired({"talk": (_library(*hooks), History())}, cli._retired_clips(config))
        assert pools["talk"][0].hooks == ("hook_03.mp4", "hook_06.mp4")
        # a pool left empty sits out instead of failing the night
        assert cli._without_retired({"talk": (_library("hook_01.mp4"), History())}, cli._retired_clips(config)) == {}

    def test_topup_cancels_queued_retired_clips(self, tmp_path, monkeypatch) -> None:
        config = _config(tmp_path, monkeypatch, self.RECIPES, self.NIGHTLY)

        def item(hook: str, status: QueueStatus) -> QueueItem:
            return QueueItem(
                id=f"id-{hook}", scheduled_for=NOW, rendered_at=NOW, video_url="https://x/v.mp4", caption="c",
                parts={"hook": hook}, creative="talk",
                posts=[AccountPost(account="psy_ig", network=Service.INSTAGRAM, status=status)],
            )
        queue = Queue(generated_at=NOW, items=[item("hook_01.mp4", QueueStatus.PENDING),
                                               item("hook_03.mp4", QueueStatus.PENDING),
                                               item("hook_04.mp4", QueueStatus.PUSHED)])
        assert cli._cancel_retired(queue, config, _log()) == 1
        spiral, tunnel, booked = queue.items
        assert spiral.posts[0].status is QueueStatus.CANCELLED and "spiral" in (spiral.posts[0].last_error or "")
        assert spiral.status is QueueStatus.CANCELLED
        assert tunnel.posts[0].status is QueueStatus.PENDING
        assert booked.posts[0].status is QueueStatus.PUSHED           # already booked: the outbox item is a person's call

    def test_the_real_retire_lists_catch_the_reviewed_stock(self) -> None:
        """psychedelic.station's spiral and collage, nostalgia's school/hotel/pool tapes, tiny.code's ridges."""
        for slug, needle in (("psy_station", "field=spiral"), ("psy_station", "collage"), ("tiny_code", "program=ridges"),
                             ("cq_band", "style band")):
            config = cli.load_campaign(cli.CAMPAIGNS_DIR, slug)
            whys = {w for clips in cli._retired_clips(config).values() for w in clips.values()}
            alt = "style psy is dropped" if needle == "field=spiral" else needle      # 2026-12-18: the visualiser is dropped whole
            assert any(needle in w or alt in w for w in whys), (slug, needle)
        config = cli.load_campaign(cli.CAMPAIGNS_DIR, "nostalgia")
        assert cli._retired_clips(config)                             # liminal is per_night 0: no tape is booked


class TestQuotaIsACap:
    STYLE = {"hook_01.mp4": "lofi", "hook_02.mp4": "cutout", "hook_03.mp4": "cutout", "hook_04.mp4": "producer"}

    def test_the_rest_of_the_night_never_goes_to_a_quota_style(self, tmp_path, monkeypatch) -> None:
        recipes = [{"creative": s, "clip": c, "style": st} for s in ("talk", "fixation") for c, st in self.STYLE.items()]
        config = _config(tmp_path, monkeypatch, recipes, style_quota={"lofi": 1, "cutout": 1})
        pools = {s: (_library(*self.STYLE), History()) for s in ("talk", "fixation")}
        rest = cli._beyond_quota(config, pools)
        assert all(lib.hooks == ("hook_04.mp4",) for lib, _ in rest.values())
        # close__quarters: every style it posts is in the quota, so a short style leaves its slot empty
        only_quota = {s: (_library("hook_01.mp4", "hook_02.mp4"), History()) for s in ("talk",)}
        assert cli._beyond_quota(config, only_quota) == {}

    def test_cq_band_bookings_follow_the_quota(self) -> None:
        config = cli.load_campaign(cli.CAMPAIGNS_DIR, "cq_band")
        quota = config.selection.style_quota or {}
        assert sum(quota.values()) >= config.posting.posts_per_day   # the quota is the whole day; longer, its styles take turns (cli._quota_turn, 2026-12-22)
        assert "band" not in quota


class TestRepeatsStayOff:
    def test_old_hashes_are_recomputed_after_the_rebuild(self, tmp_path, monkeypatch) -> None:
        config = _config(tmp_path, monkeypatch, [{"creative": "talk", "clip": "hook_01.mp4", "style": "band"}])
        rec = json.loads((cli.CAMPAIGNS_DIR / "fix" / "recipes.json").read_text())
        rec["since"] = (NOW - timedelta(days=10)).isoformat()
        (cli.CAMPAIGNS_DIR / "fix" / "recipes.json").write_text(json.dumps(rec))

        def entry(days_ago: int, stale: str) -> HistoryEntry:
            return HistoryEntry(tuple_hash=stale, timestamp=NOW - timedelta(days=days_ago), item_id="x",
                                hook="hook_01.mp4", bodies=(), music=None, caption="caption a\nsong", creative="talk")
        # posted 7 days ago, hashed with the caption in (an older dedupe_on): outside the 4-day cooldown
        history = History(entries=[entry(7, "caption-era-hash"), entry(20, "old-library")])
        fresh = cli._rehashed(config, history)
        want = tuple_hash(Selection(hook="hook_01.mp4", bodies=(), music=None, caption="x"), config.selection.dedupe_on)
        assert fresh.entries[0].tuple_hash == want
        assert fresh.entries[1].tuple_hash == "old-library"          # before `since`: the old library's hook_01 is another video

        selector = Selector(config.selection, FrozenClock(NOW), SeededRng(1), _log())
        lib = _library("hook_01.mp4", "hook_02.mp4")
        for seed in range(10):
            selector = Selector(config.selection, FrozenClock(NOW), SeededRng(seed), _log())
            out = selector.select_one(lib, fresh, 0)
            assert out.selection.hook == "hook_02.mp4"
        # with the stale hash the cooldown alone guarded it, and hook_01 came back
        seen = {Selector(config.selection, FrozenClock(NOW), SeededRng(s), _log()).select_one(lib, history, 0).selection.hook
                for s in range(30)}
        assert "hook_01.mp4" in seen


class TestFontNamesAreNotCards:
    def test_only_text_styles_carry_a_card(self, tmp_path, monkeypatch) -> None:
        config = _config(tmp_path, monkeypatch, [
            {"creative": "talk", "clip": "hook_00.mp4", "style": "notes_her", "plan": {"caption": "be so serious"}},
            {"creative": "talk", "clip": "hook_01.mp4", "style": "producer", "plan": {"caption": "inter"}},
            {"creative": "talk", "clip": "hook_02.mp4", "style": "band", "plan": {"caption": "anton"}},
        ])
        assert cli._clip_cards(config) == {"talk": {"hook_00.mp4": "be so serious"}}


class TestCaptionBanks:
    def test_earth_banks_split_by_scene(self, tmp_path, monkeypatch) -> None:
        config = _config(tmp_path, monkeypatch, [
            {"creative": "talk", "clip": "hook_01.mp4", "style": "earth", "knobs": {"scene": "quakes"}},
            {"creative": "talk", "clip": "hook_02.mp4", "style": "earth", "knobs": {"scene": "nowhere"}},
            {"creative": "talk", "clip": "hook_03.mp4", "style": "fluid", "knobs": {}},
        ])
        cdir = cli.CAMPAIGNS_DIR / "fix"
        (cdir / "captions").mkdir()
        (cdir / "captions" / "earth-quakes.txt").write_text("a quake line\nsong\n")
        assert cli._clip_banks(config, cdir) == {"talk": {"hook_01.mp4": "earth-quakes", "hook_02.mp4": "earth",
                                                          "hook_03.mp4": "fluid"}}

    def test_every_earth_scene_has_its_own_bank_and_says_only_its_thing(self) -> None:
        cdir = REPO / "campaigns" / "earth_data"
        menu = json.loads((cdir / "recipes.json").read_text())["menu"]["earth"]["scene"]
        others = {"flights": ("orbit", "quake", "satellite"), "quakes": ("orbit", "flight", "plane", "satellite"),
                  "satellites": ("quake", "flight", "plane"), "iss": ("quake", "flight", "plane")}
        for scene in menu:
            path = cdir / "captions" / f"earth-{scene}.txt"
            bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
            assert len(bank) >= 8, scene
            for d in bank:
                first = d.body.split("\n")[0].lower()
                assert not any(re.search(r"\b" + w + r"s?\b", first) for w in others.get(scene, ("quake", "flight", "plane") if scene == "fires" else ("quake", "flight", "plane", "satellite"))), (scene, first)
        neutral = (cdir / "captions.txt").read_text().lower()
        assert "space station" not in neutral and "a city, a time" not in neutral

    @pytest.mark.parametrize("slug", ["physics_sims", "earth_data"])
    def test_no_stale_per_song_banks(self, slug: str) -> None:
        assert not list((REPO / "campaigns" / slug / "creatives").glob("*/captions.txt"))
