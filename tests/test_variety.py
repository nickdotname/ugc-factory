"""No page looks the same day after day (src/variety.py, 2026-12-23): how often a style may come round, whose slots go where,
what a clip looks like, and which clip follows which. The studio's half needs numpy and is skipped without it."""

from __future__ import annotations

import datetime as D
import io
import json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from src import cli, variety as V
from src.config import CampaignConfig
from src.logging import StructuredLogger
from src.models import AccountPost, History, HistoryEntry, QueueItem, QueueStatus
from src.platforms import Service
from src.ports import FrozenClock, SeededRng
from src.selector import AssetLibrary, Selector

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 24, 9, 0, tzinfo=timezone.utc)
LOG = StructuredLogger({}, io.StringIO())


def _nightly():
    pytest.importorskip("numpy")
    from tests.test_nightly import N
    N["SUBJECT"].update(cli._studio_subjects()[0])          # its loader leaves out the lines that add to the table
    return N


# --- the subjects both halves read ---------------------------------------------------------------------------------

def test_booking_reads_every_subject_nightly_sets() -> None:
    """2026-12-23: booking read the SUBJECT literal only, so styles added with .update() or ['x'] had no guard."""
    subject, nights = cli._studio_subjects()
    assert nights == 7 and subject["ascii"] == "scene"
    assert subject["mazedash"] == "winner" and subject["doubling"] == "question" and subject["tripintro"] == "plot"
    assert V.read_subjects("SUBJECT = {'a': 'b'}\nSUBJECT.update(c='d', e=1)\nSUBJECT['f'] = 'g'\nOTHER.update(h='i')\n") == {"a": "b", "c": "d", "f": "g"}


# --- how often a style comes round -----------------------------------------------------------------------------------

def test_two_subjects_are_two_posts_a_week_unless_set_or_winning() -> None:
    assert V.allowance(2) == 2 and V.allowance(5) == 5
    assert V.allowance(2, weekly=1) == 1 and V.allowance(9, weekly=1, free=True) == 1        # a hand-set number always holds
    assert V.allowance(2, free=True) is None and V.allowance(0) is None                      # a winner; a menu nobody has seen yet


def test_a_winner_is_a_style_people_are_shown() -> None:
    assert V.winner([1743, 180, 1846, 1358, 1881, 4256, 6948], [200] * 9)                  # rings
    assert V.winner([700, 650, 720], [150, 160]) and not V.winner([700, 650, 720], [600])   # well past its page
    assert not V.winner([61, 80, 40], [20, 20]) and not V.winner([5000, 9000], [10])         # small numbers; too few to say


def test_only_what_a_style_still_makes_is_counted() -> None:
    recipes = [{"creative": "a", "clip": f"h{k}", "style": "physics", "knobs": {"scene": s}} for k, s in enumerate(("rings", "circle", "rings", "rings"))]
    posts = [{"creative": "a", "clip": f"h{k}", "posted": f"2026-12-{day}T20:00:00Z", "m": {"views": v}} for k, (day, v) in enumerate(((20, 1500), (21, 90), (22, 1700), (24, 3)))]
    live = {"physics": ("scene", ["rings"])}
    assert V.latest_views(posts, recipes, live, D.date(2026, 12, 24)) == {"physics": [1700.0, 1500.0]}      # circle is retired; today's post is hours old


def test_a_freed_slot_goes_to_the_style_with_most_left() -> None:
    got = V.spread({"two": V.Style(1, seen=2, allowed=2), "five": V.Style(1, seen=4, allowed=5), "six": V.Style(1, seen=1, allowed=6)})
    assert got == {"two": 0, "five": 1, "six": 2}


def test_a_new_format_keeps_its_slots_but_grows_only_with_something_new() -> None:
    """`allowed` None (three posts not counted yet), two prizes: it is not cut, and gets no second slot once both were shown."""
    old, new = V.Style(1, seen=2, allowed=2), V.Style(1, seen=2, subjects=2)
    assert V.spread({"old": old, "claw": new, "boss": V.Style(1, seen=1, allowed=5)}) == {"old": 0, "claw": 1, "boss": 2}
    assert V.spread({"old": old, "claw": new}) == {"old": 1, "claw": 1}


def test_a_page_is_never_short_of_posts_for_it() -> None:
    """Everything over its allowance: the slots go back, the least over first, and the day is as full as before."""
    rows = {"a": V.Style(2, seen=14, allowed=2), "b": V.Style(1, seen=7, allowed=5), "c": V.Style(1, seen=7, allowed=6)}
    assert V.spread(rows) == {"a": 2, "b": 1, "c": 1}
    import itertools
    for seen, allowed, stock, hard in itertools.product((0, 3, 20), (None, 0, 2, 9), (None, 1, 4), (False, True)):
        rows = {"x": V.Style(2, seen=seen, allowed=allowed, stock=stock, hard=hard), "y": V.Style(1, seen=4, allowed=3), "z": V.Style(1, seen=0, allowed=1, extra=False)}
        got = V.spread(rows)
        assert sum(got.values()) == 4 and got["z"] <= 1 and (stock is None or got["x"] <= stock)


def test_a_hand_set_week_holds_while_anything_else_is_left() -> None:
    rows = {"scene": V.Style(1, seen=1, allowed=1, hard=True), "b": V.Style(1, seen=9, allowed=2), "c": V.Style(1, seen=9, allowed=2)}
    assert V.spread(rows)["scene"] == 0 and sum(V.spread(rows).values()) == 3
    assert V.spread({"scene": rows["scene"]}) == {"scene": 1}                      # nothing else at all: better than an empty day
    assert V.spread({**rows, "scene": V.Style(1, seen=0, allowed=1, hard=True)})["scene"] == 1


def test_a_one_off_never_gets_an_extra_slot() -> None:
    assert V.spread({"a": V.Style(1, seen=2, allowed=2), "film": V.Style(1, extra=False), "b": V.Style(1, seen=0, allowed=9)}) == {"a": 0, "film": 1, "b": 2}


def test_every_page_makes_as_many_as_its_per_night_says_whatever_it_showed() -> None:
    """The real yaml, the real menus: tonight, and with every style shown twenty times this week."""
    N = _nightly()
    cfg = yaml.safe_load((ROOT / "studio" / "nightly.yaml").read_text(encoding="utf-8"))
    weights = json.loads((ROOT / "studio" / "weights.json").read_text(encoding="utf-8"))["campaigns"]
    posts = json.loads((ROOT / "cqdash" / "data.json").read_text(encoding="utf-8"))["posts"]
    for camp in sorted({t["campaign"] for t in cfg["targets"]}):
        path = ROOT / "campaigns" / camp / "recipes.json"
        if not path.exists():
            continue
        rec = json.loads(path.read_text(encoding="utf-8"))
        ts = [t for t in cfg["targets"] if t["campaign"] == camp]
        quota = (yaml.safe_load((ROOT / "campaigns" / camp / "config.yaml").read_text(encoding="utf-8")).get("selection") or {}).get("style_quota") or {}
        want = Counter()
        for t in ts:
            if not t.get("paused"):
                want[t["style"]] += int(t.get("per_night") or 0)
        clips = [e for e in rec.get("nightly", []) if e.get("clip")]
        busy = [{"creative": e["creative"], "hook": e["clip"], "timestamp": "2026-12-24T09:00:00Z"} for e in clips[-60:]] * 5
        for history in ([], busy):
            for day in ("2026-12-24", "2027-01-02"):              # before and after a format's first day (posts_from), one of the styles that share a slot
                got = N["tonight_counts"](ts, rec, history, [p for p in posts if p.get("campaign") == camp], weights.get(camp) or {}, day, quota)["counts"]
                off = N["resting"](ts, rec, {k: n for k, n in quota.items() if "|" in k}, day)
                assert all(got[s] == 0 for s in off if s in got) and sum(got.values()) == sum(want[s] for s in got if s not in off), camp
                assert all(got[s] <= want[s] + 2 for s in got), camp


def test_a_story_told_leaves_its_slot_to_the_others() -> None:
    """A style whose subjects stay off the page for weeks (REPEAT_DAYS) makes nothing once all were shown: another makes it."""
    N = _nightly()
    ts = [{"style": "carts", "per_night": 1, "campaign": "retro_arcade"}, {"style": "boss", "per_night": 1, "campaign": "retro_arcade"}]
    rec = {"menu": {"carts": {"play": ["a", "b"]}, "boss": {"boss": list("abcde")}},
           "nightly": [{"style": "carts", "date": "2026-12-20", "knobs": {"play": p}} for p in "ab"]}
    assert N["tonight_counts"](ts, rec, [], [], {}, "2026-12-24")["counts"] == {"carts": 0, "boss": 2}
    rec["nightly"].pop()
    assert N["tonight_counts"](ts, rec, [], [], {}, "2026-12-24")["counts"] == {"carts": 1, "boss": 1}


def test_a_hand_set_week_holds_from_the_day_after() -> None:
    N = _nightly()
    ts = [{"style": "arcade3d", "per_night": 1, "weekly": 1}, {"style": "boss", "per_night": 1}]
    rec = {"nightly": [{"style": "arcade3d", "creative": "talk", "clip": "hook_01.mp4"}]}
    def made(day):
        h = [{"creative": "talk", "hook": "hook_01.mp4", "timestamp": day + "T09:34:00Z"}]
        return N["tonight_counts"](ts, rec, h, [], {}, "2026-12-24")["counts"]
    assert made("2026-12-23") == made("2026-12-18") == {"arcade3d": 0, "boss": 2} and made("2026-12-17") == {"arcade3d": 1, "boss": 1}


def test_every_page_with_a_full_quota_still_fills_its_day() -> None:
    for camp in ("retro_arcade", "psy_station"):
        c = yaml.safe_load((ROOT / "campaigns" / camp / "config.yaml").read_text(encoding="utf-8"))
        assert sum(c["selection"]["style_quota"].values()) >= c["posting"]["posts_per_day"], camp


# --- subjects --------------------------------------------------------------------------------------------------------

def test_a_subject_rests_a_week_where_the_menu_allows() -> None:
    N = _nightly()
    menu = {"boss": list("abcde")}
    assert N["window_of"]({"per_night": 1}, menu, {}, "boss", 7) == 4                  # five bosses, one a night: all the others first
    assert N["window_of"]({"per_night": 1}, {"boss": list("abcdefghijkl")}, {}, "boss", 7) == 7


def test_a_trip_is_asked_for_by_plot_and_changes_place() -> None:
    """2026-12-23: `message` listed only the last trip's place's three lines, so 'Pop quiz' ran three nights in a row, two
    dinners came in one night and a finished video was thrown away for drawing another place's line."""
    import random
    N = _nightly()
    where = N["trip_plots"]()
    menu, _ = N["style_menu"]({"menu": {"tripintro": {"message": ["x", "y", "z"], "plot": ["gravy", "grace"], "place": ["dinner", "home"]}}}, "tripintro")
    assert "message" not in menu and set(menu["plot"]) == set(where) and len(where) >= 20
    shown: list[str] = []
    for k in range(20):
        r = random.Random(k)
        kn = N["freshen"]("tripintro", menu, {"plot": "gravy", "place": "home"}, shown[-14:], {}, r, first=False)
        kn = N["trip_place"](kn, menu, shown[-14:], {}, r)
        assert kn["place"] == where[kn["plot"]] and kn["plot"] not in shown[-14:]
        assert not shown or where[shown[-1]] != kn["place"]
        shown.append(kn["plot"])


def test_a_statue_does_not_come_back_in_the_same_world() -> None:
    import random
    N = _nightly()
    menu = {"open": list("abc"), "grade": ["x", "y"]}
    entries = [{"style": "holo", "knobs": {"open": "a", "grade": "x"}}, {"style": "harmo", "knobs": {"open": "c"}}, {"style": "holo", "knobs": {"open": "b", "grade": "y"}}]
    assert N["rotate"]("holo", menu, {"open": "b", "grade": "y", "figure": "sage"}, entries, {}, random.Random(1)) == {"open": "c", "grade": "x", "figure": "sage"}
    assert N["rotate"]("boss", menu, {"open": "b"}, entries, {}, random.Random(1)) == {"open": "b"}


# --- what a clip looks like ------------------------------------------------------------------------------------------

def test_colour_families() -> None:
    def of(*px): return V.colour_of(bytes(v for p in px for v in p) * 50)
    assert of((90, 30, 160)) == "purple dark" and of((0, 70, 10)) == "green dark" and of((250, 250, 250)) == "grey bright"
    assert of((255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)).startswith("mixed") and V.colour_of(b"") == ""
    assert V.same_colour("purple dark", "purple mid") and not V.same_colour("grey dark", "grey bright") and not V.same_colour("", "")


def test_a_finished_video_keeps_its_colour(tmp_path) -> None:
    pytest.importorskip("numpy")
    import shutil, subprocess, sys
    if not shutil.which("ffmpeg"):
        pytest.skip("no ffmpeg")
    out = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=0x0a5a14:s=108x192:d=1:r=10", "-pix_fmt", "yuv420p", str(out)], check=True)
    sys.path.insert(0, str(ROOT / "studio"))
    import look
    assert look.colour(str(out)).startswith("green") and look.colour(str(tmp_path / "none.mp4")) == ""
    assert "colour=_look.colour(out)" in (ROOT / "studio" / "nightly.py").read_text(encoding="utf-8")


def test_the_cast_of_a_clip() -> None:
    assert V.cast_of("dolls", {}) == "dolls" and V.cast_of(None, {}) == ""
    assert V.cast_of({"look": {"sims": "dolls"}}, {"look": "sims"}) == "dolls" and V.cast_of({"look": {"sims": "dolls"}}, {"look": "stick"}) == ""
    cfg = yaml.safe_load((ROOT / "studio" / "nightly.yaml").read_text(encoding="utf-8"))
    psy = [t for t in cfg["targets"] if t["campaign"] == "psy_station" and not t.get("paused") and t.get("per_night")]
    dolls = sum(t["per_night"] for t in psy if t.get("cast") == "dolls")
    assert 2 * dolls <= sum(t["per_night"] for t in psy)                            # or two in a row could not be helped


# --- booking ---------------------------------------------------------------------------------------------------------

def _page(tmp_path: Path, monkeypatch, recipes, targets, quota=None, per_day=4, variety=None) -> CampaignConfig:
    campaigns = tmp_path / "campaigns"
    (campaigns / "fix").mkdir(parents=True)
    monkeypatch.setattr(cli, "CAMPAIGNS_DIR", campaigns)
    (campaigns / "fix" / "recipes.json").write_text(json.dumps({"nightly": recipes, **({"variety": variety} if variety else {})}), encoding="utf-8")
    monkeypatch.setattr(cli, "_nightly_targets", lambda slug: targets)
    return CampaignConfig.model_validate({
        "slug": "fix", "timezone": "America/New_York", "creatives": [{"name": "talk", "title": "Talk", "assets_release": "assets-fix-talk"}],
        "composition": {"bodies_per_video": 0}, "posting": {"posts_per_day": per_day},
        "selection": {"dedupe_on": ["hook"], "repeats": False, "hook_cooldown_days": 4, "caption_cooldown_days": 0, **({"style_quota": quota} if quota else {})},
        "buffer": {"api_key_secret": "BUFFER_API_KEY", "channel_id": "x"}, "notify": {"webhook_secret": "DISCORD_WEBHOOK"},
    })


def _clip(k: int, style: str, colour: str = "", **knobs: str) -> dict:
    return {"creative": "talk", "clip": f"hook_{k:02d}.mp4", "style": style, "knobs": knobs, "colour": colour, "date": "2026-12-23"}


def _item(k: int) -> QueueItem:
    return QueueItem(id=f"i{k}", scheduled_for=NOW, rendered_at=NOW, video_url="https://x/v.mp4", caption="c", parts={"hook": f"hook_{k:02d}.mp4"}, creative="talk",
                     posts=[AccountPost(account="a", network=Service.INSTAGRAM, status=QueueStatus.PENDING)])


def _entry(k: int, when: datetime, pid: str = "p") -> HistoryEntry:
    return HistoryEntry(tuple_hash=f"{k}{when}", timestamp=when, item_id=pid, hook=f"hook_{k:02d}.mp4", bodies=(), music=None, caption="c", creative="talk", post_ids={"a": f"{pid}{k}"})


def _order(items, config, history, n=None, now=NOW) -> list[int]:
    slots = [NOW + timedelta(hours=8 + k) for k in range(n or len(items))]
    out, booked = cli._match_slots(items, 20, slots, "a", config, history, now, LOG, Path("/nowhere"))
    return [int(i.id[1:]) for i in sorted(out, key=lambda i: booked[i.id])]


def test_dolls_are_never_booked_next_to_dolls_while_something_else_waits(tmp_path, monkeypatch) -> None:
    targets = [{"style": "trip", "cast": "dolls", "per_night": 2}, {"style": "spirit", "cast": "dolls", "per_night": 1}, {"style": "holo", "per_night": 1}, {"style": "harmo", "per_night": 1}]
    recipes = [_clip(1, "trip"), _clip(2, "trip"), _clip(3, "spirit"), _clip(4, "holo"), _clip(5, "harmo"), _clip(9, "spirit")]
    config = _page(tmp_path, monkeypatch, recipes, targets)
    got = _order([_item(k) for k in (1, 2, 3, 4, 5)], config, History())
    assert sorted(got) == [1, 2, 3, 4, 5]                                            # nothing left out
    assert all(not ({a, b} <= {1, 2, 3}) for a, b in zip(got, got[1:]))
    # dolls went out an hour before the first slot, so the first slot is somebody else's
    assert _order([_item(k) for k in (1, 2, 4, 5)], config, History(entries=[_entry(9, NOW + timedelta(hours=7))]))[0] in (4, 5)
    assert _order([_item(1), _item(2)], config, History()) == [1, 2]                 # only dolls left: they still go out


def test_two_posts_in_a_row_are_not_one_colour(tmp_path, monkeypatch) -> None:
    recipes = [_clip(1, "a", "purple dark"), _clip(2, "b", "purple mid"), _clip(3, "c", "green dark"), _clip(4, "d", "orange mid")]
    config = _page(tmp_path, monkeypatch, recipes, [])
    assert _order([_item(k) for k in (1, 2, 3, 4)], config, History()) == [1, 3, 2, 4]


def test_a_style_at_its_week_waits_and_is_not_counted_as_tomorrows(tmp_path, monkeypatch) -> None:
    from types import SimpleNamespace
    recipes = [_clip(1, "scene", skill="car"), _clip(2, "scene", skill="fire"), _clip(3, "boss", boss="clock")]
    config = _page(tmp_path, monkeypatch, recipes, [{"style": "scene", "weekly": 1, "per_night": 1}, {"style": "boss", "per_night": 1}])
    history = History(entries=[_entry(1, NOW - timedelta(days=2))])
    assert _order([_item(2), _item(3)], config, history, now=NOW - timedelta(hours=12)) == [3]      # a later top-up may bring something better
    assert _order([_item(2), _item(3)], config, history) == [3, 2]                                  # the last call: a post beats an empty slot
    assert cli._held_carried([_item(2), _item(3)], [SimpleNamespace(name="a")], config, history, NOW, LOG) == 1
    assert _order([_item(2), _item(3)], config, History(entries=[_entry(1, NOW - timedelta(days=8))])) == [2, 3]


def _day(config, history, clips, count, carried=()):
    selector = Selector(config.selection, FrozenClock(NOW), SeededRng(7), LOG)
    pools = {"talk": (AssetLibrary(hooks=tuple(f"hook_{k:02d}.mp4" for k in clips), bodies=(), music=(), captions=tuple(f"line {k}" for k in range(40)), bodies_required=False), history)}
    return sorted(int(o.selection.hook[5:7]) for _, o in cli._day_picks(config, selector, pools, {"talk": 1.0}, count, [], history, NOW, LOG, carried=[_item(k) for k in carried]))


def test_render_gives_a_tired_styles_slot_to_the_others_and_fills_the_day(tmp_path, monkeypatch) -> None:
    recipes = [_clip(1, "car", skill="a"), _clip(2, "car", skill="b"), _clip(3, "car", skill="a"), _clip(4, "boss", boss="x"), _clip(5, "boss", boss="y"), _clip(6, "brick", palette="p")]
    targets = [{"style": s, "per_night": 1} for s in ("car", "boss", "brick")]
    note = {"date": "2026-12-24", "allowed": {"car": 2, "boss": 5, "brick": 3}, "extra": ["boss", "brick", "car"]}
    config = _page(tmp_path, monkeypatch, recipes, targets, {"car": 1, "boss": 1, "brick": 1}, 3, note)
    tired = History(entries=[_entry(1, NOW - timedelta(days=2)), _entry(2, NOW - timedelta(days=1))])
    assert _day(config, tired, range(1, 7), 3) == [4, 5, 6]
    assert _day(config, tired, (1, 2, 3, 4, 6), 3) == [3, 4, 6]                      # no second boss in the library: the car goes out after all
    assert 1 <= len(set(_day(config, History(), range(1, 7), 3)) & {1, 2, 3}) <= 1


def test_what_is_waiting_counts_as_part_of_the_day(tmp_path, monkeypatch) -> None:
    recipes = [_clip(k, s) for k, s in ((1, "trip"), (2, "trip"), (3, "holo"), (4, "harmo"), (5, "trip"), (6, "holo"))]
    targets = [{"style": s, "per_night": n} for s, n in (("trip", 2), ("holo", 1), ("harmo", 1))]
    config = _page(tmp_path, monkeypatch, recipes, targets, {"trip": 2, "holo": 1, "harmo": 1}, 4)
    waiting = History(entries=[_entry(5, NOW - timedelta(days=1)), _entry(2, NOW - timedelta(days=1))])
    assert _day(config, waiting, range(1, 7), 2, carried=(2, 5)) in ([3, 4], [4, 6])       # both trips are there already
    # more waiting of a style than its share, and nothing else in the library: the day is still filled
    assert _day(config, waiting, (1, 2, 4, 5), 2, carried=(2, 5)) == [1, 4]


def test_render_prefers_a_subject_that_has_rested(tmp_path, monkeypatch) -> None:
    recipes = [_clip(1, "boss", boss="x"), _clip(2, "boss", boss="x"), _clip(3, "boss", boss="y"), _clip(4, "boss", boss="x")]
    config = _page(tmp_path, monkeypatch, recipes, [{"style": "boss", "per_night": 1}], {"boss": 1}, 1)
    history = History(entries=[_entry(1, NOW - timedelta(days=5))])
    assert _day(config, history, (1, 2, 3, 4), 1) == [3]
    assert _day(config, history, (1, 2), 1) == [2]                                   # nothing rested: the day is still filled
    config = _page(tmp_path / "b", monkeypatch, recipes, [{"style": "boss", "per_night": 1}], None, 1)
    assert _day(config, history, (1, 2, 3, 4), 1) == [3]                             # the same without a quota


def test_the_share_of_posts_that_come_back() -> None:
    d = D.date(2026, 12, 1)
    keys = [(d + timedelta(days=k), v) for k, v in enumerate("abab" + "c")]
    assert V.returns(keys, 3) == pytest.approx(2 / 5) and V.returns(keys, 1) == 0 and V.returns([(d, "")], 7) is None


# --- never one style twice in a row (2026-12-27) ---------------------------------------------------------------------

def test_a_day_of_one_test_is_mixed_with_the_others() -> None:
    from src.variety import alternate
    anywhere = lambda k, slot: True
    day = ["tap", "missed", "odd", "odd", "odd", "follow", "odd", "missed"]            # @8bit.tests, 2026-12-27
    got = [day[k] for k in alternate(day, anywhere)]
    assert sorted(got) == sorted(day) and all(a != b for a, b in zip(got, got[1:]))
    assert alternate(["a", "b", "a", "b"], anywhere) == [0, 1, 2, 3]                    # a day that is fine is left alone
    assert alternate(["a", "a", "a"], anywhere) == [0, 1, 2]                            # nothing to mix it with
    assert alternate(["a", "a", "b"], lambda k, slot: k == slot) == [0, 1, 2]           # none of them may move
    assert alternate(["", "", "a"], anywhere) == [0, 1, 2]                              # posts made by hand are next to anything


def test_booking_puts_the_style_first_where_the_page_asks_for_it(tmp_path, monkeypatch) -> None:
    recipes = [_clip(1, "odd", "purple dark"), _clip(2, "odd", "green dark"), _clip(3, "scene", "blue dark"), _clip(4, "kick", "purple mid"), _clip(5, "missed", "purple mid")]
    config = _page(tmp_path, monkeypatch, recipes, [])
    mixed = config.model_copy(update={"selection": config.selection.model_copy(update={"never_in_a_row": {"scene": "odd"}})})
    assert _order([_item(k) for k in (1, 2, 3, 4, 5)], config, History())[:2] == [1, 3]              # to the old order these are two different things
    got = _order([_item(k) for k in (1, 2, 3, 4, 5)], mixed, History())
    assert sorted(got) == [1, 2, 3, 4, 5] and all(not {a, b} <= {1, 2, 3} for a, b in zip(got, got[1:]))
