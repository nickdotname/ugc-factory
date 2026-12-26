"""Top-up books a full, evenly spread day (2026-12-21): which slots are open, and which clip goes in which."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from src import cli
from src.accounts import load_accounts
from src.config import load_campaign
from src.models import History, Queue
from tests.test_same_subject import _booked, _config, _item, _log

REPO = Path(cli.__file__).resolve().parents[1]
MORNING = datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc)          # 04:00 New York


def _page(config, per_day, start=12, end=23, **more):
    return config.model_copy(update={"posting": config.posting.model_copy(update={
        "posts_per_day": per_day, "start_hour": start, "end_hour": end, "slot_offset_min": 0, **more})})


def _open(config, held=(), now=MORNING):
    account = SimpleNamespace(name="ascii_ig", slot_offset_min=0)
    publisher = SimpleNamespace(scheduled_slots=lambda channel: list(held))
    return cli._open_slots(config, account, publisher, "ch", Queue(generated_at=now, items=[]), now, _log()[0])


def test_more_posts_than_the_window_holds_are_spread_not_halved(tmp_path, monkeypatch) -> None:
    """12 a day in 11 hours is a slot every 55 minutes; every second one was dropped for being under an hour from the
    last, so rotation.illusions got 6."""
    config = _page(_config(tmp_path, monkeypatch), 12)
    slots = _open(config)
    today = [s for s in slots if s.date() == slots[0].date()]
    assert len(today) == 11
    gaps = {b - a for a, b in zip(today, today[1:])}
    assert gaps == {timedelta(hours=1)}


def test_slots_stop_at_tomorrow_and_keep_clear_of_what_is_booked(tmp_path, monkeypatch) -> None:
    config = _page(_config(tmp_path, monkeypatch), 5)
    slots = _open(config)
    assert len(slots) == 10 and len({s.date() for s in slots}) == 2
    booked = [slots[0], slots[2] + timedelta(minutes=40)]
    left = _open(config, booked)
    assert slots[0] not in left and slots[2] not in left and len(left) == 8
    assert all(abs(s - b) >= timedelta(hours=1) for s in left for b in booked)


def test_a_topup_asked_for_more_days_fills_them_and_leaves_full_days_alone(tmp_path, monkeypatch) -> None:
    """2026-12-25, Dylan: Sunday held 5 posts and Monday 3 on Friday night, because a top-up only looks at tomorrow."""
    config = _page(_config(tmp_path, monkeypatch), 5)
    account = SimpleNamespace(name="ascii_ig", slot_offset_min=0)

    def ask(held, days):
        publisher = SimpleNamespace(scheduled_slots=lambda channel: list(held))
        return cli._open_slots(config, account, publisher, "ch", Queue(generated_at=MORNING, items=[]), MORNING, _log()[0], days)

    slots = ask([], 3)
    assert len(slots) == 20 and len({s.astimezone(config.zone).date() for s in slots}) == 4
    assert ask([], 1) == _open(config) == slots[:10]                      # the scheduled runs are as they were
    assert ask(slots, 3) == [] and ask(slots, 1) == []                    # and book nothing on top of days filled ahead


def test_a_full_day_stays_full_when_the_grid_changes(tmp_path, monkeypatch) -> None:
    config = _page(_config(tmp_path, monkeypatch), 3)
    noon = MORNING.replace(hour=17)
    old_grid = [noon + timedelta(minutes=90 * k + 7) for k in range(3)]                 # three already booked today
    assert {s.astimezone(config.zone).day for s in _open(config, old_grid)} == {22}


def test_a_window_past_midnight_is_one_day(tmp_path, monkeypatch) -> None:
    config = _page(_config(tmp_path, monkeypatch), 2, start=15, end=1)
    assert len(_open(config)) == 4


def test_missing_posts_come_back_over_a_week() -> None:
    """2026-12-21: 6 a day really posted of 13 asked climbs a post a day and is whole on the 28th."""
    from datetime import date
    days = [cli._ramped(13, 6.0, date(2026, 12, d)) for d in range(21, 30)]
    assert days == [6, 7, 8, 9, 10, 11, 12, 13, 13]
    assert cli._ramped(5, 5.6, date(2026, 12, 22)) == 5 and cli._ramped(4, 0, date(2026, 12, 22)) == 4       # full already; a new page
    assert cli._ramped(3, 0.2, date(2026, 12, 21)) == 1                                                       # never none


def _subjects(monkeypatch, names) -> None:
    monkeypatch.setattr(cli, "_clip_subjects", lambda cfg, subject: {"talk": names})
    monkeypatch.setattr(cli, "_style_shares", lambda slug: {})


def test_a_later_booking_does_not_block_a_slot_that_is_clear_of_it(tmp_path, monkeypatch) -> None:
    """physics.bounce.lab: rings booked for tonight blocked every slot before it, so 1 of 19 waiting clips was booked."""
    config = _page(_config(tmp_path, monkeypatch), 8)
    _subjects(monkeypatch, {"hook_01.mp4": "rings", "hook_02.mp4": "circle", "hook_03.mp4": "rings"})
    outbox = tmp_path / "outbox"
    tonight = MORNING.replace(hour=23)
    history = History(entries=[_booked(outbox, "talk", "hook_01.mp4", "igo-1", "queued", tonight)])
    noon = MORNING.replace(hour=17)
    got, at = cli._match_slots([_item("talk", "hook_03.mp4")], 5, [noon], "ascii_ig", config, history, MORNING, _log()[0], outbox)
    assert [i.id for i in got] == ["id-talk-hook_03.mp4"] and at == {got[0].id: noon}
    # and right beside it, it still waits
    got, _ = cli._match_slots([_item("talk", "hook_03.mp4")], 5, [tonight - timedelta(hours=1)], "ascii_ig", config, history,
                              MORNING, _log()[0], outbox)
    assert got == []


def test_a_clip_held_for_the_first_slot_goes_to_a_later_one(tmp_path, monkeypatch) -> None:
    config = _page(_config(tmp_path, monkeypatch), 5)
    _subjects(monkeypatch, {f"hook_0{k}.mp4": f"s{k}" for k in range(1, 7)})
    outbox = tmp_path / "outbox"
    history = History(entries=[_booked(outbox, "talk", "hook_01.mp4", "igo-1", "published", MORNING - timedelta(hours=4))])
    soon, later = MORNING + timedelta(hours=8), MORNING + timedelta(hours=24)
    got, at = cli._match_slots([_item("talk", "hook_01.mp4"), _item("talk", "hook_02.mp4")], 5, [soon, later], "ascii_ig",
                               config, history, MORNING, _log()[0], outbox)
    assert [at[i.id] for i in got] == [soon, later]
    assert [i.parts["hook"] for i in got] == ["hook_02.mp4", "hook_01.mp4"]


def test_an_empty_slot_takes_the_subject_shown_longest_ago_but_never_the_same_day(tmp_path, monkeypatch) -> None:
    """ascii.terminal.dreams went from 10 a day to 5: every scene had been shown in the last 2.4 days, 0 of 16 booked."""
    config = _page(_config(tmp_path, monkeypatch), 1)
    _subjects(monkeypatch, {f"hook_0{k}.mp4": f"s{k}" for k in range(1, 5)})                   # a 3-day hold
    outbox = tmp_path / "outbox"
    history = History(entries=[
        _booked(outbox, "talk", "hook_01.mp4", "igo-1", "published", MORNING - timedelta(days=1.2)),
        _booked(outbox, "talk", "hook_02.mp4", "igo-2", "published", MORNING - timedelta(days=2)),
        _booked(outbox, "talk", "hook_03.mp4", "igo-3", "published", MORNING - timedelta(hours=9)),
    ])
    slot = MORNING + timedelta(hours=8)
    ready = [_item("talk", h) for h in ("hook_03.mp4", "hook_01.mp4", "hook_02.mp4")]
    log, out = _log()
    got, _ = cli._match_slots(ready, 5, [slot], "ascii_ig", config, history, MORNING, log, outbox)
    assert [i.parts["hook"] for i in got] == ["hook_02.mp4"] and "same_subject_early" in out.getvalue()
    got, _ = cli._match_slots(ready[:1], 5, [slot], "ascii_ig", config, history, MORNING, log, outbox)
    assert got == [] and "slot_left_open" in out.getvalue()


def test_every_live_page_asks_for_a_day_its_window_can_hold() -> None:
    """Over this, posts_per_day says one thing and the page does another."""
    registry = load_accounts(REPO / "accounts.yaml")
    for folder in sorted((REPO / "campaigns").iterdir()):
        if folder.name.startswith("_") or not (folder / "config.yaml").is_file():
            continue
        config = load_campaign(REPO / "campaigns", folder.name)
        if config.posting.paused or not any(a.provider.value == "instagram" and config.accounts.allows(a.name) for a in registry.live):
            continue
        assert cli._slots_a_day(config) == config.posting.posts_per_day, folder.name
