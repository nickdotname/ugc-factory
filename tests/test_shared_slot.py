"""One slot shared by several styles that take turns (selection.style_quota "a|b|c": 1), and a format whose first days are booked by hand
(`posts_from:` in studio/nightly.yaml). 2026-12-28: the five races with everyday objects on algorithm.races, the toys on nostalgia.hub.vhs."""
import io, json, re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from src import cli
from src.config import CampaignConfig, SelectionConfig, load_campaign
from src.logging import StructuredLogger
from src.models import AccountPost, History, HistoryEntry, QueueItem, QueueStatus, Selection
from src.platforms import Service
from src.ports import FrozenClock, SeededRng
from src.selector import AssetLibrary, Selector, tuple_hash
from src.variety import turns

REPO = Path(__file__).resolve().parent.parent
FIVE = ("boarding", "socks", "phonebook", "crossing", "checkout"); KEY = "|".join(FIVE)
START = date(2027, 1, 2); QUIET = StructuredLogger({}, io.StringIO())


def at(day: date, hour: int = 9) -> datetime: return datetime(day.year, day.month, day.day, hour, 0, tzinfo=timezone.utc)


def setup(tmp_path, monkeypatch, clips, a_day=2, targets=None, quota=None):
    """A page with `vacuum` and the five; clips: name -> style."""
    (tmp_path / "campaigns" / "p").mkdir(parents=True); monkeypatch.setattr(cli, "CAMPAIGNS_DIR", tmp_path / "campaigns")
    (tmp_path / "campaigns" / "p" / "recipes.json").write_text(json.dumps({"nightly": [{"creative": "talk", "clip": c, "style": s} for c, s in clips.items()]}))
    monkeypatch.setattr(cli, "_nightly_targets", lambda slug: targets if targets is not None else [
        {"style": "vacuum", "per_night": 1}, *({"style": s, "per_night": 1, "posts_from": START} for s in FIVE)])
    return CampaignConfig.model_validate({
        "slug": "p", "timezone": "America/New_York", "creatives": [{"name": "talk", "title": "Talk", "assets_release": "assets-p-talk"}], "composition": {"bodies_per_video": 0},
        "posting": {"posts_per_day": a_day, "start_hour": 12, "end_hour": 23, "max_backlog_days": 1},
        "selection": {"dedupe_on": ["hook"], "repeats": False, "hook_cooldown_days": 4, "caption_cooldown_days": 0, "style_quota": quota or {"vacuum": 1, KEY: 1}},
        "buffer": {"api_key_secret": "BUFFER_API_KEY", "channel_id": "x"}, "notify": {"webhook_secret": "DISCORD_WEBHOOK"}})


def entry(clip, when, config, item=""):
    sel = Selection(hook=clip, bodies=(), music=None, caption="a")
    return HistoryEntry(tuple_hash=tuple_hash(sel, config.selection.dedupe_on), timestamp=when, item_id=item, hook=clip, bodies=(), music=None, caption="a", creative="talk", post_ids={"acc": item} if item else {})


def render(config, history, clips, now, count, carried=()):
    lib = AssetLibrary(hooks=tuple(sorted(clips)), bodies=(), music=(), captions=("a", "b", "c"), bodies_required=False)
    picks = cli._day_picks(config, Selector(config.selection, FrozenClock(now), SeededRng(1), QUIET), {"talk": (lib, history)}, {"talk": 1.0}, count, (), history, now, QUIET, carried=carried)
    return [o.selection.hook for _, o in picks]


def item(clip, when):
    return QueueItem(id=clip, creative="talk", scheduled_for=when, rendered_at=when, parts={"hook": clip}, video_url="https://x/%s" % clip, caption="a",
                     posts=[AccountPost(account="acc", network=Service.INSTAGRAM, status=QueueStatus.PENDING)])


STOCK = {**{"%s_%d.mp4" % (s, k): s for s in FIVE for k in range(4)}, **{"vacuum_%d.mp4" % k: "vacuum" for k in range(30)}}


def test_one_of_the_five_a_day_in_turn_and_none_twice_in_four_days(tmp_path, monkeypatch):
    config = setup(tmp_path, monkeypatch, STOCK); H = []; shown = []
    for d in range(15):
        now = at(START + timedelta(days=d)); got = render(config, History(entries=H), STOCK, now, 2); styles = [STOCK[c] for c in got]
        assert Counter(s in FIVE for s in styles) == {True: 1, False: 1}, styles
        shown.append(next(s for s in styles if s in FIVE)); H += [entry(c, now, config) for c in got]
    assert tuple(shown[:5]) == FIVE and shown == list(FIVE) * 3


def test_a_style_with_nothing_new_is_passed_over_and_nobody_comes_back_early(tmp_path, monkeypatch):
    clips = {"boarding_0.mp4": "boarding", "boarding_1.mp4": "boarding", "socks_0.mp4": "socks", **{"vacuum_%d.mp4" % k: "vacuum" for k in range(30)}}
    config = setup(tmp_path, monkeypatch, clips); H = []; out = []
    for d in range(6):
        now = at(START + timedelta(days=d)); got = render(config, History(entries=H), clips, now, 2); H += [entry(c, now, config) for c in got]; out.append([clips[c] for c in got if clips[c] in FIVE])
    days = [k for k, v in enumerate(out) if v == ["boarding"]]
    assert out[0] == ["boarding"] and out[1] == ["socks"] and len(days) == 2 and days[1] - days[0] >= 4 and all(len(v) <= 1 for v in out)


def test_one_that_is_made_and_waits_is_the_slots_turn(tmp_path, monkeypatch):
    config = setup(tmp_path, monkeypatch, STOCK); now = at(START); H = [entry("boarding_0.mp4", now - timedelta(hours=3), config)]
    assert all(STOCK[c] == "vacuum" for c in render(config, History(entries=H), STOCK, now, 2, carried=[item("boarding_0.mp4", now)]))


def test_nothing_is_made_or_counted_for_a_day_before_the_first(tmp_path, monkeypatch):
    config = setup(tmp_path, monkeypatch, STOCK)
    for day, n in ((date(2026, 12, 30), 1), (date(2026, 12, 31), 1), (date(2027, 1, 1), 2)):      # a render fills the day after it
        now = at(day); assert cli._made_a_day(config, cli._filled_until(config, now)) == n
        got = [STOCK[c] for c in render(config, History(entries=[]), STOCK, now, n)]; assert [s in FIVE for s in got].count(True) == n - 1, (day, got)
    single = setup(tmp_path / "b", monkeypatch, {"t.mp4": "toys"}, 3, [{"style": "toys", "per_night": 1, "posts_from": START}, {"style": "corner", "per_night": 1}], {"corner": 2, "toys": 1})
    assert cli._made_a_day(single, date(2027, 1, 1)) == 2 and cli._made_a_day(single, START) == 3
    assert cli._debut_styles(single, History(entries=[]), today=at(date(2026, 12, 30))) == ["corner"] and "toys" in cli._debut_styles(single, History(entries=[]), today=at(date(2027, 1, 1)))
    assert render(single, History(entries=[]), {"t.mp4": "toys"}, at(date(2026, 12, 30)), 1) == []


def match(config, tmp_path, items, slots, history=(), now=at(date(2027, 1, 1))):
    out, booked = cli._match_slots(items, 20, slots, "acc", config, History(entries=list(history)), now, QUIET, tmp_path / "outbox")
    return {i.id: booked[i.id] for i in out}


def test_booking_keeps_the_first_day_the_one_a_day_and_the_four_days(tmp_path, monkeypatch):
    config = setup(tmp_path, monkeypatch, STOCK); slot = lambda day, h: datetime(2027, 1, day, h, 26, tzinfo=config.zone); slots = [slot(d, h) for d in (1, 2, 3, 4, 5) for h in (12, 14, 22)]
    items = [item(c, slots[0]) for c in ("boarding_0.mp4", "socks_0.mp4", "boarding_1.mp4", "vacuum_0.mp4", "vacuum_1.mp4")]
    got = match(config, tmp_path, items, slots)
    assert got["vacuum_0.mp4"].day == got["vacuum_1.mp4"].day == 1 and got["boarding_0.mp4"] == slot(2, 12) and got["socks_0.mp4"] == slot(3, 12) and "boarding_1.mp4" not in got
    late = match(config, tmp_path, [item("boarding_1.mp4", slots[0])], [slot(d, 12) for d in (3, 5, 6)], [entry("boarding_0.mp4", slot(2, 12), config, "x1")])
    assert late["boarding_1.mp4"] == slot(6, 12)
    assert match(config, tmp_path, [item("socks_0.mp4", slots[0])], [slot(2, 14), slot(3, 14)], [entry("boarding_0.mp4", slot(2, 12), config, "x1")])["socks_0.mp4"] == slot(3, 14)


def test_the_key_is_checked_and_a_plain_quota_is_left_alone(tmp_path, monkeypatch):
    for bad in ({"a|": 1}, {"a|b": 1, "b": 1}, {"a|a": 1}, {"a|b": 0}):
        with pytest.raises(ValueError, match="style_quota"): SelectionConfig(style_quota=bad)
    config = setup(tmp_path, monkeypatch, STOCK, quota={"vacuum": 1, "socks": 1}, targets=[])
    assert cli._shared_turn(config, History(entries=[]), {}, at(START)) is config
    assert turns(["a", "b", "c"], {"a": "2027-01-02", "c": "2027-01-01"}) == ["b", "c", "a"]


def test_the_toys_go_round_from_where_the_hand_booked_ones_stopped(tmp_path, monkeypatch):
    toys = ("water", "bands", "marble"); clips = {"%s_%d.mp4" % (t, k): "toys" for t in toys for k in range(5)}
    config = setup(tmp_path, monkeypatch, clips, 1, [{"style": "toys", "per_night": 1, "posts_from": START, "shown": list(toys)}], {"toys": 1})
    rec = {"nightly": [{"creative": "talk", "clip": c, "style": "toys", "knobs": {"toy": c.split("_")[0]}} for c in clips]}; (tmp_path / "campaigns" / "p" / "recipes.json").write_text(json.dumps(rec))
    H = []; out = []
    for d in range(9):
        now = at(START + timedelta(days=d)); got, = render(config, History(entries=H), clips, now, 1); H.append(entry(got, now, config)); out.append(got.split("_")[0])
    assert out == list(toys) * 3


def nightly():
    """studio/nightly.py's own functions, without running the job."""
    import datetime as dt; from src import variety
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8"); env = {"datetime": dt, "_variety": variety}
    exec(re.search(r"^MAKE_AHEAD.*?(?=^def tonight_counts)", src, re.S | re.M).group(0), env); return env["resting"]


def test_the_night_makes_one_of_the_five_from_three_nights_before(tmp_path):
    rest = nightly(); T = [{"style": s, "per_night": 1, "posts_from": START} for s in FIVE] + [{"style": "vacuum", "per_night": 2}]; rec = {"nightly": []}; made = []
    assert rest(T, rec, {KEY: 1}, "2026-12-29") == set(FIVE)
    for d in range(10):
        day = (date(2026, 12, 30) + timedelta(days=d)).isoformat(); on = set(FIVE) - rest(T, rec, {KEY: 1}, day); assert len(on) == 1; made += on
        if d != 3: rec["nightly"].append({"style": made[-1], "date": day})                  # the fourth night's video failed
    assert made[:3] == list(FIVE[:3]) and made[3] == made[4] == "crossing" and made[5] == "checkout" and made[6] == "boarding"


def test_the_two_pages_as_they_are_set():
    T = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))["targets"]
    races, toys = load_campaign(REPO / "campaigns", "algo_races"), load_campaign(REPO / "campaigns", "nostalgia")
    assert races.selection.style_quota[KEY] == 1 and sum(races.selection.style_quota.values()) == races.posting.posts_per_day == 11 == cli._slots_a_day(races)
    assert toys.selection.style_quota == {"inside": 1, "corner": 1, "toys": 1} and toys.posting.posts_per_day == 3
    for camp, style in [("algo_races", s) for s in FIVE] + [("nostalgia", "toys")]:
        t, = [t for t in T if t["campaign"] == camp and t["style"] == style]; assert not t.get("paused") and t["per_night"] == 1 and t["posts_from"] == START and t["shown"]
    for config, before, after in ((races, 10, 11), (toys, 2, 3)): assert cli._made_a_day(config, date(2027, 1, 1)) == before and cli._made_a_day(config, START) == after
    quotas = [k for f in (REPO / "campaigns").glob("*/config.yaml") for k in ((yaml.safe_load(f.read_text(encoding="utf-8")).get("selection") or {}).get("style_quota") or {}) if "|" in k]; assert quotas == [KEY]
