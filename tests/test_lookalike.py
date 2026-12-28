"""A page shows what looks like the same video again only a week or more later (src/lookalike.py, Dylan 2026-12-26: the L train
film went out on nyc.daily.aesthetic on 12-24 and again on 12-26). A subject's own hold shrinks with a short menu; this does not."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from src import cli, lookalike as L
from src.config import CampaignConfig
from src.models import History
from src.publishers.instagram import InstagramPublisher
from tests.test_booking_slots import _page
from tests.test_same_subject import NOW, _booked, _config, _item, _log

DAY = timedelta(days=1)


def _film(kind: int, noise: int = 0) -> str:
    """The print of a made-up film: moving bars, a different pattern for each `kind`; `noise` is what a new seed changes."""
    rgb = bytearray()
    for f in range(L.FRAMES):
        for y in range(L.HEIGHT):
            for x in range(L.WIDTH):
                v = (x * (kind + 2) + y * (3 * kind + 1) + f) % 7 * 32
                rgb += bytes(min(255, max(0, c + noise * ((x + y) % 2))) for c in (v, 220 - v, (v * kind) % 200))
    return L.pack(bytes(rgb))


def _with_prints(tmp_path: Path, monkeypatch, prints: dict[str, str], per_day: int = 1) -> CampaignConfig:
    """A page of one style with two subjects, L and 7: the hold for a subject is a day (cli._hold_days)."""
    config = _page(_config(tmp_path, monkeypatch), per_day)
    knob = cli._studio_subjects()[0]["held"]
    rows = [{"creative": "talk", "clip": c, "style": "held", "knobs": {knob: "7" if "seven" in c else "L"}, "print": p}
            for c, p in prints.items()]
    (tmp_path / "campaigns" / "fix" / "recipes.json").write_text(json.dumps({"nightly": rows}), encoding="utf-8")
    return config


# --- the print -----------------------------------------------------------------------------------------------------

def test_a_new_seed_is_the_same_video_and_another_film_is_not() -> None:
    assert L.same(_film(1), _film(1)) and L.same(_film(1), _film(1, noise=20))
    assert not L.same(_film(1), _film(4)) and L.distance(_film(1), _film(4)) == L.distance(_film(4), _film(1))


def test_the_same_film_in_other_colours_is_not_a_copy() -> None:
    """digital.petri.dish: the sand dish is one video, the pink one another."""
    def dish(rgb, shift=0):
        return L.pack(bytes(v for f in range(L.FRAMES) for y in range(L.HEIGHT) for x in range(L.WIDTH)
                            for v in (rgb if 4 < y < 11 else (0, 0, 0) if x != (f + shift) % 9 else (90, 90, 90))))
    sand, pink, foam = (200, 150, 80), (230, 130, 160), (225, 225, 225)
    assert L.same(dish(sand), dish(sand, 3)) and L.same(dish(foam), dish(foam, 3))
    assert not L.same(dish(sand), dish(pink)) and not L.same(dish(foam), dish(sand)) and L.recoloured(dish(sand), dish(pink)) > 0.5


def test_a_print_that_cannot_be_read_is_never_a_copy() -> None:
    assert L.pack(b"") == "" and not L.same("", "") and not L.same("", _film(1)) and not L.same("not a print", _film(1))


def test_the_two_l_trains_are_one_video_and_the_7_is_another() -> None:
    """The prints of the three real posts (igo-760d4124, igo-cfc9cbf5, igo-95728183)."""
    a, b, seven = json.loads((Path(__file__).parent / "fixtures" / "held_prints.json").read_text(encoding="utf-8"))
    assert L.same(a, b) and not L.same(a, seven) and not L.same(b, seven)


# --- booking -------------------------------------------------------------------------------------------------------

def _match(config, ready, slots, history, outbox):
    got, at = cli._match_slots(ready, 9, slots, "ascii_ig", config, history, NOW, _log()[0], outbox)
    return [(i.parts["hook"], at[i.id]) for i in got]


def test_a_copy_waits_the_whole_week_where_the_subject_hold_is_a_day(tmp_path, monkeypatch) -> None:
    config = _with_prints(tmp_path, monkeypatch, {"l1.mp4": _film(1), "l2.mp4": _film(1, 20), "seven.mp4": _film(4)})
    outbox = tmp_path / "outbox"
    history = History(entries=[_booked(outbox, "talk", "l1.mp4", "igo-1", "published", NOW - 2 * DAY)])
    slots = [NOW + k * DAY for k in (0, 2, 4, 5)]
    assert _match(config, [_item("talk", "l2.mp4")], slots, history, outbox) == [("l2.mp4", NOW + 5 * DAY)]      # 12-24 -> 12-31
    assert _match(config, [_item("talk", "l2.mp4")], slots[:3], history, outbox) == []                            # the slot stays open
    assert _match(config, [_item("talk", "l2.mp4"), _item("talk", "seven.mp4")], slots[:1], history, outbox) == [("seven.mp4", NOW)]


def test_a_style_may_have_its_own_wait(tmp_path, monkeypatch) -> None:
    config = _with_prints(tmp_path, monkeypatch, {"l1.mp4": _film(1), "l2.mp4": _film(1, 20)})
    monkeypatch.setattr(cli, "_nightly_targets", lambda slug: [{"style": "held", "per_night": 1, "copies_apart": 1}])
    outbox = tmp_path / "outbox"
    history = History(entries=[_booked(outbox, "talk", "l1.mp4", "igo-1", "published", NOW - DAY)])
    assert _match(config, [_item("talk", "l2.mp4")], [NOW - DAY / 2, NOW], history, outbox) == [("l2.mp4", NOW)]


def _page_with_showings(tmp_path, monkeypatch, copies: list[float], others: list[float]):
    """The page showed its dish (l0, l1, ... all one picture) every other day with these views, and other videos with those."""
    names = [f"l{k}.mp4" for k in range(len(copies))]
    config = _with_prints(tmp_path, monkeypatch, {**{n: _film(1, k) for k, n in enumerate(names)}, "new.mp4": _film(1, 20)})
    monkeypatch.setattr(cli, "_nightly_targets", lambda slug: [{"style": "held", "per_night": 1, "copies_apart": 1}])
    outbox, entries, posts = tmp_path / "outbox", [], {}
    rows = [(n, v, NOW - (2 * (len(copies) - k)) * DAY + DAY / 2) for k, (n, v) in enumerate(zip(names, copies))]
    rows += [(f"other{k}.mp4", v, NOW - (3 + k) * DAY) for k, v in enumerate(others)]
    for k, (clip, views, when) in enumerate(rows):
        entries.append(_booked(outbox, "talk", clip, f"igo-{k}", "published", when))
        posts[f"igo-{k}"] = {"post_id": f"igo-{k}", "service": "instagram", "account": "ascii_ig", "sent_at": when.isoformat(),
                             "metrics": [{"type": "views", "name": "Views", "value": views}]}
    (tmp_path / "campaigns" / "fix" / "posts.json").write_text(json.dumps({"posts": posts}), encoding="utf-8")
    return config, History(entries=entries), outbox


@pytest.mark.parametrize("copies,days", [
    ([900, 60000, 2000, 50000], 0),       # the middle one of the last three is far over twice the usual: a day is enough
    ([60000, 50000, 1000, 900, 60000], 6),       # it was good, the last three were not: a week from its last showing, 1.5 days ago
    ([1000, 900], 0),                     # two showings say nothing yet
])
def test_a_short_wait_lasts_as_long_as_it_pays(tmp_path, monkeypatch, copies, days) -> None:
    config, history, outbox = _page_with_showings(tmp_path, monkeypatch, copies, [1000] * 9)
    slots = [NOW + k * DAY for k in range(9)]
    got = _match(config, [_item("talk", "new.mp4")], slots, history, outbox)
    assert got == [("new.mp4", NOW + days * DAY)]


def test_a_showing_too_young_to_count_is_not_counted(tmp_path, monkeypatch) -> None:
    config, history, outbox = _page_with_showings(tmp_path, monkeypatch, [60000, 50000, 40000], [1000] * 9)
    path = tmp_path / "campaigns" / "fix" / "posts.json"
    for k in (1, 2):                      # two more, a few hours old and hardly seen yet
        history = History(entries=[*history.entries, _booked(outbox, "talk", "l0.mp4", f"igo-y{k}", "published", NOW - DAY - k * DAY / 8)])
        data = json.loads(path.read_text(encoding="utf-8"))
        data["posts"][f"igo-y{k}"] = {"post_id": f"igo-y{k}", "service": "instagram", "account": "ascii_ig",
                                      "sent_at": (NOW - DAY - k * DAY / 8).isoformat(), "metrics": [{"type": "views", "name": "Views", "value": 5}]}
        path.write_text(json.dumps(data), encoding="utf-8")
    assert _match(config, [_item("talk", "new.mp4")], [NOW], history, outbox) == [("new.mp4", NOW)]


def test_only_the_dish_and_the_toys_have_their_own_wait() -> None:
    """The toys: three of them at one a day (2026-12-28), so each comes round every third day."""
    import yaml
    with open(cli.NIGHTLY_FILE, encoding="utf-8") as fh:
        rows = yaml.safe_load(fh)["targets"]
    assert [(t["campaign"], t["style"], t["copies_apart"]) for t in rows if "copies_apart" in t] == [("nostalgia", "toys", 2), ("petri_dish", "satisfy", 1)]


def test_two_copies_in_one_batch_are_kept_apart_too(tmp_path, monkeypatch) -> None:
    config = _with_prints(tmp_path, monkeypatch, {"l1.mp4": _film(1), "l2.mp4": _film(1, 20)})
    ready = [_item("talk", "l1.mp4"), _item("talk", "l2.mp4")]
    assert _match(config, ready, [NOW + k * DAY for k in range(9)], History(), tmp_path / "outbox") == [
        ("l1.mp4", NOW), ("l2.mp4", NOW + 7 * DAY)]
    got = cli._without_repeats(ready, 5, "ascii_ig", config, History(), NOW, _log()[0], tmp_path / "outbox")
    assert [i.parts["hook"] for i in got] == ["l1.mp4"]                    # the Buffer page's guard, the same rule


def test_the_same_subject_that_looks_different_is_not_a_copy(tmp_path, monkeypatch) -> None:
    config = _with_prints(tmp_path, monkeypatch, {"l1.mp4": _film(1), "l2.mp4": _film(4), "seven.mp4": _film(6)})
    outbox = tmp_path / "outbox"
    history = History(entries=[_booked(outbox, "talk", "l1.mp4", "igo-1", "published", NOW - 2 * DAY)])
    assert _match(config, [_item("talk", "l2.mp4")], [NOW], history, outbox) == [("l2.mp4", NOW)]


def test_an_older_clip_has_its_print_in_prints_json(tmp_path, monkeypatch) -> None:
    config = _with_prints(tmp_path, monkeypatch, {"l1.mp4": "", "l2.mp4": _film(1)})
    assert ("talk", "l1.mp4") not in {k for k, v in cli._clip_prints(config).items() if v[1]}
    older = tmp_path / "prints.json"
    older.write_text(json.dumps({"fix": {"talk/l1.mp4": _film(1, 9)}}), encoding="utf-8")
    monkeypatch.setattr(cli, "PRINTS_FILE", older)
    assert cli._clip_prints(config)[("talk", "l1.mp4")] == ("held L", _film(1, 9))


# --- what was booked before the rule ---------------------------------------------------------------------------------

def _publisher(outbox: Path) -> InstagramPublisher:
    return InstagramPublisher("t", _log()[0], outbox_dir=outbox, now=lambda: NOW)


def _hold(outbox: Path, pid: str, hook: str, when: datetime, status: str = "queued", made: str = "2026-11-28"):
    entry = _booked(outbox, "talk", hook, pid, status, when)
    path = outbox / f"{pid}.json"
    post = dict(json.loads(path.read_text(encoding="utf-8")), id=pid, channel_id="ch", scheduled_for=when.isoformat(),
                video_url=f"https://x/v/render-fix-{made}/{pid}.mp4")
    path.write_text(json.dumps(post), encoding="utf-8")
    return entry


def _space(config, outbox, *entries):
    pub = _publisher(outbox)
    cli._space_booked(config, SimpleNamespace(name="ascii_ig"), pub, "ch", History(entries=list(entries)), NOW, _log()[0])
    return {i["id"]: (i["status"], datetime.fromisoformat(i["scheduled_for"])) for i in pub.outbox.items()}


def test_a_booked_copy_moves_to_a_week_after_its_twin_and_the_rest_stay(tmp_path, monkeypatch) -> None:
    config = _with_prints(tmp_path, monkeypatch, {"l1.mp4": _film(1), "l2.mp4": _film(1, 20), "seven.mp4": _film(4)}, per_day=3)
    out = tmp_path / "outbox"
    rows = [_hold(out, "igo-1", "l1.mp4", NOW - 2 * DAY, "published"), _hold(out, "igo-2", "l2.mp4", NOW + DAY), _hold(out, "igo-3", "seven.mp4", NOW + 2 * DAY)]
    got = _space(config, out, *rows)
    assert got["igo-2"] == ("queued", NOW + 5 * DAY) and got["igo-3"] == ("queued", NOW + 2 * DAY)
    assert _space(config, out, *rows) == got                                 # and it is left there


def test_a_moved_copy_keeps_an_hour_clear_and_a_day_its_number(tmp_path, monkeypatch) -> None:
    config = _with_prints(tmp_path, monkeypatch, {"l1.mp4": _film(1), "l2.mp4": _film(1, 20), "seven.mp4": _film(4)}, per_day=2)
    out = tmp_path / "outbox"
    rows = [_hold(out, "igo-1", "l1.mp4", NOW - 2 * DAY, "published"), _hold(out, "igo-2", "l2.mp4", NOW + DAY),
            _hold(out, "igo-3", "seven.mp4", NOW + 5 * DAY + timedelta(minutes=20))]
    when = _space(config, out, *rows)["igo-2"][1]
    assert when >= NOW + 5 * DAY - timedelta(hours=1) and abs(when - rows[2].timestamp) >= timedelta(hours=1)
    assert when.astimezone(config.zone).date() == (NOW + 5 * DAY).astimezone(config.zone).date()


@pytest.mark.parametrize("hours, made, want", [(1, "2026-11-28", "queued"), (24, "2026-11-20", "cancelled")])
def test_one_about_to_go_out_stays_and_one_whose_video_will_be_gone_is_cancelled(tmp_path, monkeypatch, hours, made, want) -> None:
    config = _with_prints(tmp_path, monkeypatch, {"l1.mp4": _film(1), "l2.mp4": _film(1, 20)})
    out, due = tmp_path / "outbox", NOW + timedelta(hours=hours)
    got = _space(config, out, _hold(out, "igo-1", "l1.mp4", NOW - 2 * DAY, "published"), _hold(out, "igo-2", "l2.mp4", due, made=made))
    assert got["igo-2"] == (want, due)


def test_a_post_timed_by_hand_is_never_moved(tmp_path, monkeypatch) -> None:
    config = _with_prints(tmp_path, monkeypatch, {"l1.mp4": _film(1), "l2.mp4": _film(1, 20)})
    out = tmp_path / "outbox"
    mine = _hold(out, "igo-2", "l2.mp4", NOW + DAY).model_copy(update={"lineup_id": "by-hand"})
    assert _space(config, out, _hold(out, "igo-1", "l1.mp4", NOW - 2 * DAY, "published"), mine)["igo-2"] == ("queued", NOW + DAY)


# --- the render ----------------------------------------------------------------------------------------------------

def _nightly():
    pytest.importorskip("numpy")
    from tests.test_nightly import N
    N["SUBJECT"].update(cli._studio_subjects()[0])
    return N


def test_the_last_film_left_is_asked_for_by_name() -> None:
    """2026-12-24: L made, only the 7 left; a menu of one was passed over, the renderer rolled its own dice and drew the L again."""
    N = _nightly()
    rec = {"nightly": [{"style": "held", "knobs": {"night": "L"}}], "menu": {"held": {"night": ["L"]}}, "offers": {"held": {"night": ["L"]}}}
    menu = N["style_menu"](rec, "held")[0]
    assert menu["night"] == ["7"] and N["last_one"]("held", menu, {}, rec) == {"night": "7"}
    assert N["drew_other"]({"night": "7"}, {"night": "L"}, "night", ["L"])            # and if it draws the L all the same, it is dropped
    whole = {"menu": {"ascii": {"scene": ["court"]}}}                                 # a style that has only one to offer is left alone
    assert N["last_one"]("ascii", N["offered"](whole, "ascii"), {}, whole) == {}


def test_a_subject_that_comes_back_wears_something_else() -> None:
    import random
    N = _nightly()
    menu = {"palette": ["neon", "ice", "sunset"], "program": ["tiles", "flow"]}
    past = [{"style": "tinycode", "knobs": {"program": "tiles", "palette": p}} for p in ("ice", "neon")] + [{"style": "tinycode", "knobs": {"program": "flow", "palette": "sunset"}}]
    for seed in range(20):
        r = random.Random(seed)
        assert N["new_look"]("tinycode", menu, {"program": "tiles", "palette": "neon"}, past, {}, r)["palette"] == "sunset"
        assert N["new_look"]("tinycode", menu, {"program": "flow", "palette": "sunset"}, past, {}, r)["palette"] != "sunset"
        assert N["new_look"]("tinycode", menu, {"program": "rose", "palette": "neon"}, past, {}, r)["palette"] == "neon"      # new here: as chosen
        assert N["new_look"]("tinycode", menu, {"program": "tiles", "palette": "neon"}, past, {}, r, {"palette": {"sunset": 0, "ice": 1, "neon": 1}})["palette"] == "ice"


def test_every_new_look_knob_is_one_its_renderer_offers() -> None:
    N = _nightly()
    offers: dict[str, set[str]] = {}
    for path in (Path(cli.__file__).resolve().parents[1] / "campaigns").glob("*/recipes.json"):
        for style, knobs in (json.loads(path.read_text(encoding="utf-8")).get("offers") or {}).items():
            offers.setdefault(style, set()).update(knobs)
    for style, names in N["NEW_LOOK"].items():
        assert style in offers and set(names) <= offers[style], style
        assert N["RETURNS"].get(style, N["SUBJECT"].get(style)) in offers[style], style


def test_nightly_keeps_a_print_of_every_video() -> None:
    src = (Path(cli.__file__).resolve().parents[1] / "studio" / "nightly.py").read_text(encoding="utf-8")
    assert "print=_look.print_of(out)" in src and "kn = last_one(style, menu, kn, rec)" in src and "kn = new_look(" in src


def test_posts_booked_for_one_day_trade_times_until_no_test_runs_twice(tmp_path, monkeypatch) -> None:
    config = _with_prints(tmp_path, monkeypatch, {"l1.mp4": _film(1), "l2.mp4": _film(3), "seven.mp4": _film(6)}, per_day=4)
    looks = {("talk", "l1.mp4"): cli.Look(style="odd"), ("talk", "l2.mp4"): cli.Look(style="scene"), ("talk", "seven.mp4"): cli.Look(style="kick")}
    monkeypatch.setattr(cli, "_clip_looks", lambda c: dict(looks))
    out = tmp_path / "outbox"; day = NOW + 2 * DAY
    rows = [_hold(out, "igo-1", "l1.mp4", day), _hold(out, "igo-2", "l2.mp4", day + timedelta(hours=1)), _hold(out, "igo-3", "seven.mp4", day + timedelta(hours=2))]
    pub = _publisher(out); args = (SimpleNamespace(name="ascii_ig"), pub, "ch", History(entries=rows), NOW, _log()[0])
    times = lambda: {i["id"]: datetime.fromisoformat(i["scheduled_for"]) for i in pub.outbox.items()}
    before = times()
    assert cli._alternate_booked(config, *args) == [] and times() == before                             # off unless the page asks for it
    config = config.model_copy(update={"selection": config.selection.model_copy(update={"never_in_a_row": {"scene": "odd"}})})
    assert len(cli._alternate_booked(config, *args)) == 2                                               # two posts trade, the third stays
    got = times(); assert sorted(got.values()) == sorted(before.values())                              # every time is still taken
    assert sorted(got, key=lambda k: got[k])[1] == "igo-3" and cli._alternate_booked(config, *args) == []


def test_a_trade_never_brings_two_copies_within_a_week(tmp_path, monkeypatch) -> None:
    config = _with_prints(tmp_path, monkeypatch, {"l1.mp4": _film(1), "l2.mp4": _film(3), "seven.mp4": _film(6), "seven-old.mp4": _film(6, 9)}, per_day=4)
    looks = {("talk", "l1.mp4"): cli.Look(style="odd"), ("talk", "l2.mp4"): cli.Look(style="scene"), ("talk", "seven.mp4"): cli.Look(style="kick")}
    monkeypatch.setattr(cli, "_clip_looks", lambda c: dict(looks))
    config = config.model_copy(update={"selection": config.selection.model_copy(update={"never_in_a_row": {"scene": "odd"}})})
    out = tmp_path / "outbox"; day = NOW + 2 * DAY; last = day + timedelta(hours=2)
    rows = [_booked(out, "talk", "seven-old.mp4", "igo-0", "published", last - cli._COPY_SPACING),         # a week before the 7's own time, no more
            _hold(out, "igo-1", "l1.mp4", day), _hold(out, "igo-2", "l2.mp4", day + timedelta(hours=1)), _hold(out, "igo-3", "seven.mp4", last)]
    assert cli._alternate_booked(config, SimpleNamespace(name="ascii_ig"), _publisher(out), "ch", History(entries=rows), NOW, _log()[0]) == []
