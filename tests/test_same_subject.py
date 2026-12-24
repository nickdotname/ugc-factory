"""Top-up never books a clip whose subject (studio/nightly.py SUBJECT) the account showed or holds within REPEAT_NIGHTS.

2026-11-29: ascii.terminal.dreams was booked two court videos from one night, hours apart, after a court on 11-26.
nightly.py now keeps one night's renders apart; this is the guard at booking, whatever made the clips."""

from __future__ import annotations

import io
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src import cli
from src.config import CampaignConfig
from src.logging import StructuredLogger
from src.models import AccountPost, History, HistoryEntry, QueueItem, QueueStatus
from src.platforms import Service

NOW = datetime(2026, 11, 29, 21, 0, tzinfo=timezone.utc)
RECIPES = [
    {"creative": "talk", "clip": "hook_01.mp4", "style": "ascii", "knobs": {"scene": "court", "layout": "code"}},
    {"creative": "talk", "clip": "hook_02.mp4", "style": "ascii", "knobs": {"scene": "court"}},
    {"creative": "talk", "clip": "hook_03.mp4", "style": "ascii", "knobs": {"scene": "galaxy"}},
    {"creative": "prologue", "clip": "hook_06.mp4", "style": "ascii", "knobs": {"scene": "court"}},
    {"creative": "prologue", "clip": "hook_07.mp4", "style": "earth", "knobs": {"scene": "flights"}},   # earth has no SUBJECT
] + [  # eight more scenes in the library: ten to rotate through at 1 a day, so the window is the full REPEAT_NIGHTS
    {"creative": "prologue", "clip": f"hook_{20 + k}.mp4", "style": "ascii", "knobs": {"scene": f"scene{k}"}} for k in range(8)
]


def _log() -> tuple[StructuredLogger, io.StringIO]:
    out = io.StringIO()
    return StructuredLogger({}, out), out


def _config(tmp_path: Path, monkeypatch) -> CampaignConfig:
    campaigns = tmp_path / "campaigns"
    (campaigns / "fix").mkdir(parents=True)
    monkeypatch.setattr(cli, "CAMPAIGNS_DIR", campaigns)
    (campaigns / "fix" / "recipes.json").write_text(json.dumps({"nightly": RECIPES}), encoding="utf-8")
    return CampaignConfig.model_validate({
        "slug": "fix", "timezone": "America/New_York",
        "creatives": [{"name": s, "title": s.title(), "assets_release": f"assets-fix-{s}"} for s in ("talk", "prologue")],
        "composition": {"bodies_per_video": 0},
        "buffer": {"api_key_secret": "BUFFER_API_KEY", "channel_id": "x"},
        "notify": {"webhook_secret": "DISCORD_WEBHOOK"},
    })


def _item(creative: str, hook: str, account: str = "ascii_ig") -> QueueItem:
    return QueueItem(
        id=f"id-{creative}-{hook}", scheduled_for=NOW, rendered_at=NOW, video_url="https://x/v.mp4", caption="c",
        parts={"hook": hook}, creative=creative,
        posts=[AccountPost(account=account, network=Service.INSTAGRAM, status=QueueStatus.PENDING)],
    )


def _booked(outbox: Path, creative: str, hook: str, pid: str, status: str, when: datetime, account: str = "ascii_ig") -> HistoryEntry:
    outbox.mkdir(exist_ok=True)
    key = "published_at" if status == "published" else "scheduled_for"
    (outbox / f"{pid}.json").write_text(json.dumps({"id": pid, "status": status, key: when.isoformat()}, indent=2), encoding="utf-8")
    return HistoryEntry(tuple_hash=pid, timestamp=when - timedelta(days=1), item_id=pid, hook=hook, bodies=(), music=None,
                        caption="c", creative=creative, post_ids={account: pid})


def test_the_real_rule_is_nightlys() -> None:
    subject, nights = cli._studio_subjects()
    assert subject["ascii"] == "scene" and subject["math"] == "topic" and nights == 7


def test_a_subject_shown_or_queued_in_the_window_is_held_back(tmp_path, monkeypatch) -> None:
    config = _config(tmp_path, monkeypatch)
    outbox = tmp_path / "outbox"
    history = History(entries=[_booked(outbox, "talk", "hook_01.mp4", "igo-1", "published", NOW - timedelta(days=1))])
    ready = [_item("prologue", "hook_06.mp4"), _item("talk", "hook_03.mp4"), _item("talk", "nope.mp4"), _item("prologue", "hook_07.mp4")]
    log, out = _log()
    got = cli._without_repeats(ready, 10, "ascii_ig", config, history, NOW, log, outbox)
    assert [i.parts["hook"] for i in got] == ["hook_03.mp4", "nope.mp4", "hook_07.mp4"]   # court out; no recipe / no SUBJECT pass
    assert "same_subject_held_back" in out.getvalue() and "igo-1" in out.getvalue()
    # a queued post, however far ahead, holds its subject too
    history = History(entries=[_booked(outbox, "talk", "hook_03.mp4", "igo-2", "queued", NOW + timedelta(days=2))])
    got = cli._without_repeats([_item("talk", "hook_03.mp4")], 5, "ascii_ig", config, history, NOW, log, outbox)
    assert got == []


def test_two_of_one_subject_in_one_batch_book_only_the_first(tmp_path, monkeypatch) -> None:
    config = _config(tmp_path, monkeypatch)
    ready = [_item("talk", "hook_02.mp4"), _item("prologue", "hook_06.mp4"), _item("talk", "hook_03.mp4")]
    got = cli._without_repeats(ready, 5, "ascii_ig", config, History(), NOW, _log()[0], tmp_path / "outbox")
    assert [i.id for i in got] == ["id-talk-hook_02.mp4", "id-talk-hook_03.mp4"]
    # `need` counts what is booked, not what is looked at
    got = cli._without_repeats(ready, 1, "ascii_ig", config, History(), NOW, _log()[0], tmp_path / "outbox")
    assert [i.id for i in got] == ["id-talk-hook_02.mp4"]


def test_old_cancelled_and_other_accounts_posts_hold_nothing(tmp_path, monkeypatch) -> None:
    config = _config(tmp_path, monkeypatch)
    outbox = tmp_path / "outbox"
    history = History(entries=[
        _booked(outbox, "talk", "hook_01.mp4", "igo-old", "published", NOW - timedelta(days=4)),
        _booked(outbox, "talk", "hook_02.mp4", "igo-cx", "cancelled", NOW + timedelta(hours=3)),
        _booked(outbox, "talk", "hook_02.mp4", "igo-fail", "failed", NOW - timedelta(hours=3)),
        _booked(outbox, "talk", "hook_01.mp4", "igo-else", "published", NOW - timedelta(hours=3), account="other_ig"),
    ])
    got = cli._without_repeats([_item("prologue", "hook_06.mp4")], 5, "ascii_ig", config, history, NOW, _log()[0], outbox)
    assert len(got) == 1


def test_a_buffer_post_goes_by_when_it_was_booked(tmp_path, monkeypatch) -> None:
    config = _config(tmp_path, monkeypatch)
    entry = HistoryEntry(tuple_hash="b", timestamp=NOW - timedelta(days=1), item_id="b", hook="hook_01.mp4", bodies=(),
                         music=None, caption="c", creative="talk", post_ids={"ascii_ig": "buffer-123"})
    got = cli._without_repeats([_item("prologue", "hook_06.mp4")], 5, "ascii_ig", config, History(entries=[entry]), NOW,
                               _log()[0], tmp_path / "outbox")
    assert got == []


def test_topup_books_through_the_guard() -> None:
    src = (Path(cli.__file__)).read_text(encoding="utf-8")
    assert "to_push = _without_repeats(ready, need, account.name, config, load_history(history_path), clock.now(), alog,\n" in src
    assert "slots=slots)" in src


def test_hold_is_measured_from_the_slot_not_from_now(tmp_path, monkeypatch) -> None:
    """2026-12-07: ascii.terminal.dreams posts 5 a day from 6 scenes (a 1-day hold). The 09:00 top-up measured the day
    back from 09:00, so all five scenes posted the evening before were held for tonight's slots, a full day after
    them: 0 of 8 booked. Each clip's window now ends at the slot it goes out at."""
    config = _config(tmp_path, monkeypatch)
    subj = {f"hook_0{k}.mp4": f"s{k}" for k in range(1, 7)}
    monkeypatch.setattr(cli, "_clip_subjects", lambda cfg, subject: {"talk": subj})
    config = config.model_copy(update={"posting": config.posting.model_copy(update={"posts_per_day": 5})})
    outbox = tmp_path / "outbox"
    morning = NOW.replace(hour=9)
    evening = morning.replace(hour=17, minute=50) - timedelta(days=1)                # yesterday's five slots
    yesterday = [evening + timedelta(hours=2 * k, minutes=2) for k in range(5)]       # posted 2 min after each
    hist = History(entries=[_booked(outbox, "talk", f"hook_0{k + 1}.mp4", f"igo-{k}", "published", yesterday[k])
                            for k in range(5)])
    ready = [_item("talk", f"hook_0{k}.mp4") for k in range(1, 6)]
    # measured from now (no slots): every scene of the last day is held
    assert cli._without_repeats(ready, 5, "ascii_ig", config, hist, morning, _log()[0], outbox) == []
    # measured from tonight's slots, a day after each: all five book, in order
    tonight = [t + timedelta(days=1) - timedelta(minutes=2) for t in yesterday]
    got = cli._without_repeats(ready, 5, "ascii_ig", config, hist, morning, _log()[0], outbox, slots=tonight)
    assert [i.parts["hook"] for i in got] == [f"hook_0{k}.mp4" for k in range(1, 6)]
    # a slot well inside the day still holds
    early = [morning + timedelta(hours=1)] * 5
    assert cli._without_repeats(ready, 5, "ascii_ig", config, hist, morning, _log()[0], outbox, slots=early) == []


def test_with_few_subjects_the_window_shrinks_so_posts_still_go_out(tmp_path, monkeypatch) -> None:
    """2026-11-30: 2 race topics at 3 a day under a 3-day hold booked nothing. With two subjects at 3 a day a subject
    waits a third of a day: never back to back, but the day still fills."""
    config = _config(tmp_path, monkeypatch)
    monkeypatch.setattr(cli, "_clip_subjects", lambda cfg, subject: {"talk": {"hook_01.mp4": "a", "hook_02.mp4": "b", "hook_03.mp4": "a", "hook_04.mp4": "b"}})
    config = config.model_copy(update={"posting": config.posting.model_copy(update={"posts_per_day": 3})})
    outbox = tmp_path / "outbox"
    hist = History(entries=[_booked(outbox, "talk", "hook_01.mp4", "igo-1", "published", NOW - timedelta(hours=12))])
    got = cli._without_repeats([_item("talk", h) for h in ("hook_03.mp4", "hook_02.mp4", "hook_04.mp4")], 3, "ascii_ig",
                               config, hist, NOW, _log()[0], outbox)
    assert [i.parts["hook"] for i in got] == ["hook_03.mp4", "hook_02.mp4"]   # a, b; the second b waits its turn


def test_retired_subjects_do_not_stretch_the_window(tmp_path, monkeypatch) -> None:
    """2026-12-01: glitch.archive.exe makes only space and rocket now, but recipes.json still had five retired sources;
    seven subjects at 2 a day meant a 3-day hold on both live ones, and every clip was held: nothing booked."""
    config = _config(tmp_path, monkeypatch)
    live = {"hook_01.mp4": "space", "hook_02.mp4": "rocket", "hook_03.mp4": "space"}
    old = {f"old_{k}.mp4": f"retired{k}" for k in range(5)}
    monkeypatch.setattr(cli, "_clip_subjects", lambda cfg, subject: {"talk": {**live, **old}})
    monkeypatch.setattr(cli, "_retired_clips", lambda cfg: {"talk": {k: "retired" for k in old}})
    config = config.model_copy(update={"posting": config.posting.model_copy(update={"posts_per_day": 2})})
    outbox = tmp_path / "outbox"
    hist = History(entries=[_booked(outbox, "talk", "hook_01.mp4", "igo-1", "published", NOW - timedelta(days=1))])
    got = cli._without_repeats([_item("talk", "hook_03.mp4"), _item("talk", "hook_02.mp4")], 2, "ascii_ig",
                               config, hist, NOW, _log()[0], outbox)
    assert [i.parts["hook"] for i in got] == ["hook_03.mp4", "hook_02.mp4"]   # space a day ago is out of a half-day window


def test_render_does_not_count_a_held_carried_clip_as_tomorrows(tmp_path, monkeypatch) -> None:
    """2026-12-05: the.loose.change's one carried clip was the layout it posted the day before. Top-up held it, render
    counted it as carried and made nothing, and the account went two days without a post."""
    from types import SimpleNamespace
    config = _config(tmp_path, monkeypatch)
    entry = HistoryEntry(tuple_hash="b", timestamp=NOW - timedelta(days=1), item_id="b", hook="hook_01.mp4", bodies=(),
                         music=None, caption="c", creative="talk", post_ids={"ascii_ig": "buffer-123"})   # court, yesterday
    history = History(entries=[entry])
    acct = [SimpleNamespace(name="ascii_ig")]
    held = _item("talk", "hook_02.mp4")                                      # court again: held
    fresh = _item("talk", "hook_03.mp4")                                     # galaxy: books
    bare = _item("prologue", "hook_06.mp4"); bare.posts = []                 # court, no account record yet (top-up adds it)
    assert cli._held_carried([held, fresh, bare], acct, config, history, NOW, _log()[0]) == 2
    assert cli._held_carried([fresh], acct, config, history, NOW, _log()[0]) == 0
    assert cli._held_carried([held], [], config, history, NOW, _log()[0]) == 0   # no fan-out accounts: unchanged
    src = (Path(cli.__file__)).read_text(encoding="utf-8")
    assert "room = max(0, target - (len(carried) - stuck))" in src


def test_cinema_has_no_subject_hold():
    """ascii.cinema.tty's look is cosmetic (frozen) and its footage never repeats (studio/used.py): no subject hold
    (2026-12-06: the look hold booked 0 of 3 rendered clips and the account went 28 h without a post)."""
    import ast, pathlib
    src = (pathlib.Path(__file__).resolve().parents[1] / "studio" / "nightly.py").read_text(encoding="utf-8")
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "SUBJECT":
            assert "cinema" not in ast.literal_eval(node.value)
            break
    else:
        raise AssertionError("SUBJECT not found")


def test_each_style_rotates_its_own_subjects(tmp_path, monkeypatch) -> None:
    """2026-12-21: physics.bounce.lab's 2 ring/circle scenes were counted with ~20 subjects of its other styles, so a
    rings video waited the full 3 days (10 rendered rings piled up). Two scenes of one style at its share of the page
    rotate within the day; the other style's many subjects keep their own, longer wait."""
    config = _config(tmp_path, monkeypatch)
    subj = {"hook_01.mp4": "physics scene=rings", "hook_02.mp4": "physics scene=circle", "hook_03.mp4": "physics scene=rings"}
    subj.update({f"hook_{10 + k}.mp4": f"marble animal=a{k}" for k in range(20)})
    monkeypatch.setattr(cli, "_clip_subjects", lambda cfg, subject: {"talk": subj})
    monkeypatch.setattr(cli, "_style_shares", lambda slug: {"physics": 0.5, "marble": 0.5})
    config = config.model_copy(update={"posting": config.posting.model_copy(update={"posts_per_day": 8})})
    outbox = tmp_path / "outbox"
    hist = History(entries=[
        _booked(outbox, "talk", "hook_01.mp4", "igo-1", "published", NOW - timedelta(hours=12)),
        _booked(outbox, "talk", "hook_10.mp4", "igo-2", "published", NOW - timedelta(hours=12)),
    ])
    ready = [_item("talk", h) for h in ("hook_03.mp4", "hook_10.mp4", "hook_11.mp4")]
    got = cli._without_repeats(ready, 3, "ascii_ig", config, hist, NOW, _log()[0], outbox)
    # rings 12 h ago is past its 6 h window (2 scenes at 4 a day); marble a0 12 h ago is inside its 3-day one
    assert [i.parts["hook"] for i in got] == ["hook_03.mp4", "hook_11.mp4"]


def test_style_shares_follow_nightly_per_night(monkeypatch) -> None:
    monkeypatch.setattr(cli, "_nightly_targets", lambda slug: [
        {"style": "physics", "per_night": 3}, {"style": "stopit", "per_night": 6}, {"style": "fluid", "per_night": 0},
        {"style": "physics", "per_night": 1, "paused": True}, {"style": "tubes", "per_night": 3}])
    assert cli._style_shares("x") == {"physics": 0.25, "stopit": 0.5, "tubes": 0.25}
    monkeypatch.setattr(cli, "_nightly_targets", lambda slug: [])
    assert cli._style_shares("x") == {}
