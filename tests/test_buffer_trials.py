"""Trial reels through Buffer for @the.loose.change (2026-12-23, Dylan: only the daily show on the page's grid while it
runs, the other videos as trials). A trial never goes out as a normal reel, and the show never as a trial."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from src import cli
from src.accounts import AccountConfig, load_accounts
from src.config import PostingConfig, PostType, load_campaign
from src.errors import InvalidPostError
from src.logging import StructuredLogger
from src.models import HistoryEntry, Queue, QueueItem, QueueStatus
from src.publishers.base import PublishedPost, PublishRequest
from src.publishers.buffer import BufferPublisher
from src.queue import append_history, ensure_posts, load_history, post_for, upcoming_slots

from tests.fakes import FakeResponse

REPO = Path(__file__).resolve().parents[1]
UTC = timezone.utc
NOW = datetime(2026, 12, 28, 14, 0, tzinfo=UTC)                       # 9 am in New York


def quiet() -> StructuredLogger:
    return StructuredLogger({}, io.StringIO())


class Buffer:
    """A session that answers as Buffer does, and keeps what it was asked."""

    def __init__(self, keeps_trial: bool = True, refuses: str = "", queued: tuple[str, ...] = ()) -> None:
        self.keeps_trial, self.refuses, self.queued = keeps_trial, refuses, queued
        self.created: list[dict] = []
        self.docs: list[str] = []
        self.deleted: list[str] = []

    def request(self, method, url, json=None, **kw):                  # noqa: A002 - requests' own name
        doc, given = json["query"], json["variables"].get("input")
        if "deletePost" in doc:
            self.deleted.append(given["id"])
            return FakeResponse(200, {"data": {"deletePost": {"__typename": "DeletePostSuccess", "id": given["id"]}}})
        if "createPost" not in doc:
            nodes = [{"node": {"id": f"q{i}", "dueAt": d, "status": "scheduled"}} for i, d in enumerate(self.queued)]
            return FakeResponse(200, {"data": {"posts": {"edges": nodes}}})
        self.created.append(given)
        self.docs.append(doc)
        if self.refuses:
            return FakeResponse(200, {"data": {"createPost": {"__typename": "InvalidInputError", "message": self.refuses}}})
        post = {"id": f"p{len(self.created)}", "dueAt": given["dueAt"], "status": "scheduled", "schedulingType": "automatic"}
        kept = given["metadata"]["instagram"].get("trialReelGraduationStrategy")
        if "trialReelGraduationStrategy" in doc:
            post["metadata"] = {"trialReelGraduationStrategy": kept if self.keeps_trial else None}
        return FakeResponse(200, {"data": {"createPost": {"__typename": "PostActionSuccess", "post": post}}})


def publisher(session: Buffer) -> BufferPublisher:
    return BufferPublisher("k", quiet(), organization_id="o", session=session, sleep=lambda _s: None)  # type: ignore[arg-type]


def ask(**kw) -> PublishRequest:
    return PublishRequest(**{**dict(channel_id="chan-1234", text="t", video_url="https://x/v.mp4", scheduled_for=NOW), **kw})


# ---- the request

@pytest.mark.parametrize("ours, theirs", [("MANUAL", "manual"), (None, "manual"), ("SS_PERFORMANCE", "automatic")])
def test_a_trial_carries_the_strategy_and_stays_out_of_the_feed(ours, theirs) -> None:
    s = Buffer()
    publisher(s).create_post(ask(trial=True, trial_graduation=ours))
    sent = s.created[0]["metadata"]["instagram"]
    assert sent == {"type": "reel", "shouldShareToFeed": False, "trialReelGraduationStrategy": theirs}


def test_an_ordinary_reel_is_sent_exactly_as_before() -> None:
    s = Buffer()
    publisher(s).create_post(ask())
    assert s.created[0]["metadata"]["instagram"] == {"type": "reel", "shouldShareToFeed": True}
    assert "trial" not in s.docs[0].lower(), "a change to Buffer's trial fields must never stop the show"


def test_a_trial_buffer_did_not_keep_is_taken_back() -> None:
    s = Buffer(keeps_trial=False)
    with pytest.raises(InvalidPostError, match="without its trial setting"):
        publisher(s).create_post(ask(trial=True))
    assert s.deleted == ["p1"] and len(s.created) == 1


def test_a_refused_trial_is_not_sent_again_as_a_normal_reel() -> None:
    s = Buffer(refuses="Trial reels are not available")
    with pytest.raises(InvalidPostError):
        publisher(s).create_post(ask(trial=True, trial_optional=True))
    assert len(s.created) == 1


def test_only_a_reel_can_be_a_trial() -> None:
    with pytest.raises(InvalidPostError, match="Reel"):
        publisher(Buffer()).create_post(ask(trial=True, post_type=PostType.POST))
    with pytest.raises(ValueError, match="trial_lane"):
        AccountConfig(name="x", network="tiktok", post_type="post", api_key_secret="BUFFER_API_KEY", channel_id="1", trial_lane=True)


def test_the_schema_check_names_what_is_missing() -> None:
    named = lambda n: {"kind": "ENUM", "name": n, "ofType": None}     # noqa: E731
    must = {"kind": "NON_NULL", "name": None, "ofType": {"kind": "SCALAR", "name": "Boolean"}}
    good = {"input": {"inputFields": [{"name": "type", "type": must}, {"name": "shouldShareToFeed", "type": must},
                                      {"name": "trialReelGraduationStrategy", "type": named("InstagramTrialReelGraduationStrategy")}]},
            "strategy": {"enumValues": [{"name": "automatic"}, {"name": "manual"}]},
            "output": {"fields": [{"name": n} for n in ("type", "shouldShareToFeed", "trialReelGraduationStrategy")]}}
    p = publisher(Buffer())
    p._gql = lambda *a: good                                          # type: ignore[method-assign]
    assert p.trial_schema_problems() == []
    p._gql = lambda *a: {}                                            # type: ignore[method-assign]
    assert len(p.trial_schema_problems()) >= 4


# ---- the top-up, with the real account, campaign and nightly targets

@pytest.fixture
def push(tmp_path, monkeypatch):
    config = load_campaign(REPO / "campaigns", "nick_studio")
    account = load_accounts(REPO / "accounts.yaml").by_name("nickdotname_ig")
    assert account is not None
    monkeypatch.setattr(cli, "_postable_url", lambda url, config: url)

    def run(session: Buffer, style: str = "sides", due: datetime = NOW + timedelta(hours=8, minutes=30)):
        monkeypatch.setattr(cli, "_recipes", lambda c: [dict(style=style, creative="talk", clip="hook_09.mp4", knobs={}, plan={})])
        item = QueueItem(id="item-0001", scheduled_for=due, video_url="https://x/v.mp4", caption="c",
                         parts={"hook": "hook_09.mp4"}, creative="talk")
        ensure_posts(item, [(account.name, account.network)])
        queue = Queue(generated_at=NOW, items=[item])
        history = tmp_path / "history.json"
        history.unlink(missing_ok=True)
        append_history(history, [HistoryEntry(tuple_hash="h", timestamp=NOW, item_id="item-0001", hook="hook_09.mp4",
                                              bodies=(), music=None, caption="c", creative="talk")])
        class Clock:
            def now(self): return NOW
        class Quiet:
            def __getattr__(self, _): return lambda *a, **k: None
        cli._push_to_account([item], account, publisher(session), "chan-1234", config, queue, tmp_path / "queue.json",
                             history, Clock(), Quiet(), quiet(), Quiet())
        return post_for(item, account.name), load_history(history).entries[0]
    return run


@pytest.mark.parametrize("style", ["sides", "skit"])
def test_the_page_s_other_videos_are_booked_as_trials(push, style) -> None:
    s = Buffer()
    post, entry = push(s, style)
    assert s.created[0]["metadata"]["instagram"]["trialReelGraduationStrategy"] == "manual"
    assert post.status is QueueStatus.PUSHED and entry.trial_post_ids == ("p1",)


def test_a_refused_trial_fails_and_nothing_else_is_sent(push) -> None:
    s = Buffer(refuses="Instagram did not publish this trial Reel because the account does not meet its follower requirement.")
    post, entry = push(s)
    assert post.status is QueueStatus.FAILED and len(s.created) == 1 and not entry.post_ids


@pytest.mark.parametrize("hour, minute", [(23, 0), (0, 0), (1, 0), (2, 30), (3, 0)])   # UTC: 6, 7, 8, 9:30 and 10 pm ET
def test_a_slot_near_the_show_is_moved(push, hour, minute) -> None:
    s = Buffer()
    push(s, due=datetime(2026, 12, 28 if hour > 20 else 29, hour, minute, tzinfo=UTC))
    at = datetime.fromisoformat(s.created[0]["dueAt"]).astimezone(load_campaign(REPO / "campaigns", "nick_studio").zone)
    assert (at.hour, at.minute) == (17, 30)


# ---- the settings

def test_every_target_and_slot_of_the_page() -> None:
    targets = [t for t in yaml.safe_load((REPO / "studio/nightly.yaml").read_text(encoding="utf-8"))["targets"] if t["campaign"] == "nick_studio"]
    assert all(t.get("trial") is True for t in targets), "only the show may be a regular reel here while it runs"
    assert {t["style"]: t["per_night"] for t in targets if t["per_night"] and not t.get("paused")} == {"skit": 1}   # 2026-12-27: sides off
    account = load_accounts(REPO / "accounts.yaml").by_name("nickdotname_ig")
    assert account.trial_lane and account.trial_graduation.value == "MANUAL", "SS_PERFORMANCE puts a good trial on the grid"
    config = load_campaign(REPO / "campaigns", "nick_studio")
    p = config.posting
    assert p.posts_per_day == 1 and p.keep_clear_at == "20:00"
    slots = upcoming_slots(NOW, 5, p.start_hour, p.end_hour, p.posts_per_day, config.zone, offset_min=p.slot_offset_min)
    assert slots and all(p.is_clear(s) for s in slots)
    assert len(cli._free_slots(config, account, NOW, [], 3)) == 3


def test_keep_clear_reads_both_sides_and_midnight() -> None:
    p = PostingConfig(keep_clear_at="23:00", keep_clear_min=120)
    at = lambda h, m=0: datetime(2026, 12, 28, h, m)                  # noqa: E731
    assert not p.is_clear(at(21)) and not p.is_clear(at(0, 30)) and not p.is_clear(at(1))
    assert p.is_clear(at(20, 59)) and p.is_clear(at(1, 1)) and PostingConfig().is_clear(at(20))


def test_history_grows_no_field_where_there_are_no_trials() -> None:
    base = dict(tuple_hash="h", timestamp=NOW, item_id="i", hook="a.mp4", bodies=(), music=None, caption="c")
    assert "trial_post_ids" not in json.loads(HistoryEntry(**base).model_dump_json())
    kept = HistoryEntry(**base, trial_post_ids=("p1",)).model_dump_json()
    assert HistoryEntry.model_validate_json(kept).trial_post_ids == ("p1",)


# ---- the show

def test_the_show_stays_a_regular_reel(tmp_path) -> None:
    """studio/post_file.py as post_file.yml runs it for an episode, with nothing leaving the machine: the release upload
    and Buffer are stood in for, and what Buffer would have been sent is written down."""
    video, out = tmp_path / "day.mp4", tmp_path / "sent.json"
    video.write_bytes(b"x")
    stand_in = tmp_path / "run_show.py"
    stand_in.write_text(f"""
import json, runpy, subprocess, sys
sys.path.insert(0, {str(REPO)!r})
from src.publishers import buffer
from src.publishers.base import PublishedPost
def create(self, r):
    open({str(out)!r}, "w").write(r.model_dump_json())
    return PublishedPost(post_id="show-1", scheduled_for=r.scheduled_for)
buffer.BufferPublisher.create_post = create
subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a, 0)
sys.argv = ["post_file.py", "--campaign", "nick_studio", "--video", {str(video)!r}, "--song", "talk", "--caption", "Day 2",
            "--at", "2099-12-24T20:00:00-05:00"]
runpy.run_path({str(REPO / "studio" / "post_file.py")!r}, run_name="__main__")
""")
    done = subprocess.run([sys.executable, str(stand_in)], capture_output=True, text=True, env={**os.environ, "BUFFER_API_KEY": "k"})
    assert done.returncode == 0, done.stderr
    request = PublishRequest.model_validate_json(out.read_text())
    assert request.trial is False and request.share_to_feed is True
    s = Buffer()
    publisher(s).create_post(request)
    assert s.created[0]["metadata"]["instagram"] == {"type": "reel", "shouldShareToFeed": True}


@pytest.mark.parametrize("trial", ["yes", ""])
def test_a_trial_by_hand_on_a_direct_page_may_go_out_as_a_normal_reel(tmp_path, trial) -> None:
    """2026-12-26: eye.trick.lab has no trial reels, and a fish video sent by post_file.yml as a trial failed at its slot,
    because only the nightly's posts asked for the fallback (trial_optional)."""
    video, held = tmp_path / "fish.mp4", tmp_path / "held.json"
    video.write_bytes(b"x")
    stand_in = tmp_path / "run_file.py"
    stand_in.write_text(f"""
import json, os, runpy, subprocess, sys
subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a, 0)
real = json.dump
json.dump = lambda o, fh, **k: real(o, open({str(held)!r}, "w"), **k)
import builtins
opened = builtins.open
builtins.open = lambda p, *a, **k: opened(os.devnull, "w") if "outbox" in str(p) else opened(p, *a, **k)
sys.argv = ["post_file.py", "--campaign", "stare_lab", "--video", {str(video)!r}, "--song", "prologue", "--caption", "x",
            "--at", "2099-12-24T20:00:00-05:00", "--trial", {trial!r}]
runpy.run_path({str(REPO / "studio" / "post_file.py")!r}, run_name="__main__")
""")
    done = subprocess.run([sys.executable, str(stand_in)], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    item = json.loads(held.read_text())
    assert item["trial"] is item["trial_optional"] is bool(trial)
