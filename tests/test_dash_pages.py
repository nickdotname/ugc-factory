"""scripts/dash_pages.py: the small files the dashboard loads, above all the all-time number."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from tests.test_dash_data import build, dash, outbox  # noqa: F401  (dash is a fixture)


def ago(days: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat().replace("+00:00", "Z")


def numbers(root: Path, campaign: str, posts: dict) -> None:
    """posts: id -> (account, views, days since it went out, days since the figure was read)."""
    folder = root / "campaigns" / campaign
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / "config.yaml").exists():
        (folder / "config.yaml").write_text("creatives: []\n")
    (folder / "posts.json").write_text(json.dumps({"posts": {pid: {
        "post_id": pid, "account": a, "sent_at": ago(out), "fetched_at": ago(read),
        "metrics": [] if v is None else [{"type": "views", "value": v}]} for pid, (a, v, out, read) in posts.items()}}))


def summary(root: Path) -> dict:
    return json.loads((root / "d" / "summary.json").read_text())


def page(root: Path, name: str) -> dict:
    return next(a for a in summary(root)["accounts"] if a["name"] == name)


def test_all_time_is_the_newest_figure_of_every_post_ever(dash) -> None:
    mod, root = dash
    numbers(root, "nyc_daily", {"igo-old": ("nyc_ig", 1000, 200, 0.1), "igo-new": ("nyc_ig", 50, 1, 0.1),
                                "igo-none": ("nyc_ig", None, 1, 0.1)})
    numbers(root, "a_paused_one", {"igo-new": ("nyc_ig", 20, 1, 3)})          # the same post, an older read: not added
    data = build(mod, root)
    assert "igo-old" not in {p["id"] for p in data["posts"]}                  # data.json: the last 60 days
    a = page(root, "nyc_ig")
    assert (a["total"], a["posts"], a["counted"]) == (1050, 3, 2)
    assert summary(root)["not_counted"]["no_numbers"] == 1
    posts = json.loads((root / "d" / "p" / "nyc_ig.json").read_text())["posts"]
    assert {p["id"] for p in posts} == {"igo-old", "igo-new", "igo-none"}


def test_clubs_is_left_out_and_our_posts_in_its_cache_are_not(dash) -> None:
    mod, root = dash
    numbers(root, "clubs", {"igo-ours": ("nyc_ig", 70, 5, 0.1), "buf-1": ("nickdotname_ig", 900, 5, 0.1)})
    outbox(root, "igo-ours", status="published", published_at=ago(5), scheduled_for=ago(5))
    build(mod, root)
    assert page(root, "nyc_ig")["total"] == 70
    assert page(root, "nickdotname_ig")["total"] == 0
    assert summary(root)["not_counted"]["before"] == [1, 900]


def test_a_youtube_channel_shows_up_once_it_is_an_account(dash) -> None:
    mod, root = dash
    build(mod, root)
    assert {a["network"] for a in summary(root)["accounts"]} == {"instagram"}      # nothing invented
    with open(root / "accounts.yaml", "a") as f:
        f.write("  - name: rotation_yt\n    handle: rotation.illusions\n    network: youtube\n    provider: youtube\n    channel_id: UC1\n"
                "  - name: nickdotname_yt\n    network: youtube\n    channel_id: old\n")
    numbers(root, "nyc_daily", {"yto-1": ("rotation_yt", 12, 1, 0.1)})
    outbox(root, "yto-1", channel_id="UC1", status="published", published_at=ago(1), scheduled_for=ago(1), video_id="abc")
    data = build(mod, root)
    yt = [a for a in summary(root)["accounts"] if a["network"] == "youtube"]
    assert [(a["name"], a["handle"], a["total"]) for a in yt] == [("rotation_yt", "rotation.illusions", 12)]
    assert yt[0]["best"]["link"] == "https://www.youtube.com/shorts/abc"
    assert not [p for p in data["posts"] if p["account"] == "rotation_yt"]         # data.json stays Instagram's


def test_views_per_day_and_first_numbers_that_come_late(dash) -> None:
    mod, root = dash
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import dash_pages as dp
    from datetime import date
    log: dict = {}
    dp.log_views(log, {"a": 100}, [], "2026-12-01")
    dp.log_views(log, {"a": 150}, [], "2026-12-02")
    dp.log_views(log, {"a": 160}, [], "2026-12-03")
    dp.log_views(log, {"a": 1170}, [("a", "2026-12-02", 1000)], "2026-12-03")     # a post of the 2nd, first read on the 3rd
    assert dp.gains(log["a"], date(2026, 12, 3), 4) == [None, None, 1050, 20]
    dp.log_views(log, {"b": 500}, [("b", "2026-12-01", 480)], "2026-12-03")        # a page nobody could read until now
    assert dp.gains(log["b"], date(2026, 12, 3), 3) == [480, None, 20]


def test_a_quiet_run_rewrites_nothing(dash) -> None:
    mod, root = dash
    numbers(root, "nyc_daily", {"igo-1": ("nyc_ig", 5, 1, 0.1)})
    build(mod, root)
    before = {p: p.stat().st_mtime_ns for p in root.rglob("*.json")}
    build(mod, root)
    assert {p: p.stat().st_mtime_ns for p in root.rglob("*.json")} == before


def test_links_are_asked_for_once_and_a_deleted_post_does_not_block_the_rest(dash, monkeypatch: pytest.MonkeyPatch) -> None:
    mod, root = dash
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import dash_links as dl
    monkeypatch.setenv("IG_TOKEN", "t")
    for pid, media in (("igo-a", "1"), ("igo-gone", "2")):
        outbox(root, pid, status="published", published_at=ago(1), media_id=media)
    asked = []

    def fake(url, token=None):
        asked.append(url)
        if "2" in url.split("ids=")[1].split("&")[0]:
            raise OSError("does not exist")
        return json.dumps({"1": {"permalink": "https://www.instagram.com/reel/X/"}}).encode()

    monkeypatch.setattr(dl, "_get", fake)
    posts = [dict(id=i, account="nyc_ig", status="published", m={"views": 3}) for i in ("igo-a", "igo-gone")]
    accounts = [dict(name="nyc_ig", provider="instagram", channel_id="111", api_key_secret="IG_TOKEN")]
    dl.fetch(str(root), str(root), accounts, posts)
    store = json.loads((root / "links.json").read_text())
    assert store["links"] == {"igo-a": "https://www.instagram.com/reel/X/", "igo-gone": ""}
    n = len(asked)
    dl.fetch(str(root), str(root), accounts, posts)
    assert len(asked) == n and '"t"' not in json.dumps(store)
