"""scripts/dash_data.py: what dashboard.closequarters.vip shows is what the repo says happened."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]

def utc_today():
    """The day dash_data works in. date.today() is the machine's own day: on a New York machine the two differ from
    7pm to midnight and the 7-day follower test failed there every evening (2026-12-08)."""
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).date()


@pytest.fixture()
def dash(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    spec = importlib.util.spec_from_file_location("dash_data", REPO_ROOT / "scripts" / "dash_data.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "ROOT", str(tmp_path))
    for k in list(__import__("os").environ):
        if k.startswith("IG_TOKEN"):
            monkeypatch.delenv(k)
    (tmp_path / "accounts.yaml").write_text(
        "accounts:\n"
        "  - name: nyc_ig\n    network: instagram\n    provider: instagram\n    api_key_secret: IG_TOKEN\n"
        "    channel_id: '111'\n"
        "  - name: nickdotname_ig\n    network: instagram\n    api_key_secret: BUFFER_API_KEY\n"
        "    channel_id: '222'\n"
    )
    camp = tmp_path / "campaigns" / "nyc_daily"
    camp.mkdir(parents=True)
    (camp / "config.yaml").write_text(
        "creatives:\n  - name: talk\n    title: Talk\naccounts:\n  mode: allow\n  names: [nyc_ig]\n"
    )
    (tmp_path / "outbox").mkdir()
    return mod, tmp_path


def outbox(root: Path, pid: str, **fields) -> None:
    rec = dict(id=pid, channel_id="111", status="queued", scheduled_for="2099-01-01T15:00:00Z",
               caption="a caption", video_url="https://example.test/v.mp4")
    rec.update(fields)
    (root / "outbox" / f"{pid}.json").write_text(json.dumps(rec))


def build(mod, root: Path) -> dict:
    out = root / "data.json"
    mod.main(str(out))
    return json.loads(out.read_text())


def test_song_falls_back_to_the_sound_name(dash) -> None:
    mod, root = dash
    outbox(root, "igo-a", status="published", published_at="2026-11-23T15:00:00Z",
           scheduled_for="2026-11-23T15:00:00Z", audio_name="Full Ride – Close Quarters")
    (row,) = build(mod, root)["posts"]
    assert row["song"] == "Full Ride"
    assert row["status"] == "published"


def test_a_deleted_page_is_off_the_dashboard_with_its_posts(dash) -> None:
    """2026-12-26, Dylan: "let's remove math explainers from the dashboard". The account was deleted on Instagram; its
    files stay in the repo, and how.does.that (once called math.explainer) stays on the page."""
    mod, root = dash
    assert mod.OFF == {"math_ig"} and "math_ig" not in mod.HANDLES and mod.HANDLES["toon_ig"] == "how.does.that"
    with (root / "accounts.yaml").open("a") as f:
        f.write("  - name: math_ig\n    handle: math.explainers\n    network: instagram\n    provider: instagram\n"
                "    api_key_secret: IG_TOKEN\n    channel_id: '333'\n")
    camp = root / "campaigns" / "math_time"
    camp.mkdir()
    (camp / "config.yaml").write_text(
        "creatives:\n  - name: talk\n    title: Talk\naccounts:\n  mode: allow\n  names: [math_ig]\n")
    outbox(root, "igo-a", status="published", published_at="2026-12-23T15:00:00Z", audio_name="Talk – Close Quarters")
    outbox(root, "igo-m", channel_id="333", status="published", published_at="2026-12-23T15:00:00Z", audio_name="Talk – Close Quarters")
    data = build(mod, root)
    assert [r["id"] for r in data["posts"]] == ["igo-a"]
    assert "math_ig" not in {a["name"] for a in data["accounts"]}
    summary = json.loads((root / "d" / "summary.json").read_text())
    assert "math_ig" not in {a["name"] for a in summary["accounts"]}
    assert summary["not_counted"]["no_numbers"] == 1                    # igo-a's: the deleted page's is not in the count either


def test_a_failed_post_keeps_its_reason(dash) -> None:
    mod, root = dash
    outbox(root, "igo-f", status="failed", scheduled_for="2026-11-23T15:00:00Z", error="video too long")
    (row,) = build(mod, root)["posts"]
    assert row["status"] == "failed"
    assert row["error"] == "video too long"


def test_numbers_carry_when_they_were_read(dash) -> None:
    mod, root = dash
    outbox(root, "igo-n", status="published", published_at="2026-11-23T15:00:00Z",
           scheduled_for="2026-11-23T15:00:00Z")
    (root / "campaigns" / "nyc_daily" / "posts.json").write_text(json.dumps({"posts": {"igo-n": {
        "post_id": "igo-n", "service": "instagram", "sent_at": "2026-11-23T15:00:00Z", "account": "nyc_ig",
        "fetched_at": "2026-11-23T18:00:00Z",
        "metrics": [{"type": "views", "name": "Views", "value": 120.0, "unit": "count"}]}}}))
    data = build(mod, root)
    (row,) = data["posts"]
    assert row["m"]["views"] == 120.0
    assert row["mt"] == "2026-11-23T18:00:00Z"
    nyc = next(a for a in data["accounts"] if a["name"] == "nyc_ig")
    assert nyc["numbers_at"] == "2026-11-23T18:00:00Z"


def test_a_carousel_shows_its_first_picture(dash) -> None:
    mod, root = dash
    outbox(root, "igo-c", video_url=None, image_urls=["https://example.test/s01.jpg", "https://example.test/s02.jpg"])
    (row,) = build(mod, root)["posts"]
    assert row["image"] == "https://example.test/s01.jpg"


def test_post_metrics_keep_their_read_time_through_the_cache(tmp_path: Path) -> None:
    from datetime import datetime, timezone

    from src.attribution import load_posts, save_posts, PostCache
    from src.publishers.base import PostMetrics

    when = datetime(2026, 11, 23, 18, 0, tzinfo=timezone.utc)
    cache = PostCache().merged_with([PostMetrics(post_id="igo-x", service="instagram", fetched_at=when)])
    save_posts(tmp_path / "posts.json", cache)
    assert load_posts(tmp_path / "posts.json").posts["igo-x"].fetched_at == when
    # and a cache written before the field existed still loads
    (tmp_path / "old.json").write_text(json.dumps({"posts": {"igo-y": {"post_id": "igo-y", "service": "instagram"}}}))
    assert load_posts(tmp_path / "old.json").posts["igo-y"].fetched_at is None


def graph(mod, monkeypatch, profile: dict, stats: dict | None = None):
    """Stand in for Instagram and the bio-link worker: what each URL dash_data fetches would answer."""
    calls: list[str] = []

    def fake_get(url, token=None):
        calls.append(url)
        if url.endswith("/stats"):
            if stats is None: raise OSError("no worker")
            return json.dumps(stats).encode()
        if "graph.facebook.com" in url:
            assert token, "Instagram is only asked with a token"
            if "business_discovery" in url: return json.dumps({"business_discovery": profile}).encode()
            return json.dumps(profile).encode()
        return b"\xff\xd8not really a jpeg"

    monkeypatch.setattr(mod, "_get", fake_get)
    return calls


def test_follower_counts_are_logged_once_a_day(dash, monkeypatch: pytest.MonkeyPatch) -> None:
    from datetime import timedelta

    mod, root = dash
    monkeypatch.setenv("IG_TOKEN", "x")
    prof = {"profile_picture_url": "https://example.test/p.jpg", "followers_count": 120, "follows_count": 7, "media_count": 31}
    calls = graph(mod, monkeypatch, prof)
    outbox(root, "igo-a")
    today = utc_today().isoformat()
    week_ago = (utc_today() - timedelta(days=7)).isoformat()
    long_ago = (utc_today() - timedelta(days=120)).isoformat()
    (root / "followers.json").write_text(json.dumps({"accounts": {"nyc_ig": {
        week_ago: {"followers": 100, "follows": 7, "media": 20}, long_ago: {"followers": 1}}}}))
    data = build(mod, root)
    nyc = next(a for a in data["accounts"] if a["name"] == "nyc_ig")
    assert nyc["followers"] == 120 and nyc["media"] == 31 and nyc["follows"] == 7
    assert nyc["followers_7d"] == 20 and nyc["followers_since"] == week_ago
    assert nyc["followers_at"] == today and nyc["followers_log"] == {week_ago: 100, today: 120}
    assert nyc["pfp"].startswith("data:image/jpeg;base64,")
    log = json.loads((root / "followers.json").read_text())["accounts"]["nyc_ig"]
    assert set(log) == {week_ago, today}, "the row from 120 days ago is dropped; today's is added"
    assert log[today] == {"followers": 120, "follows": 7, "media": 31}
    # the Buffer-only account is looked up by handle through ours
    assert any("business_discovery.username%28the.loose.change%29" in u and "followers_count" in u for u in calls)
    # five minutes later nothing is fetched again and the numbers stand
    n = len(calls)
    data2 = build(mod, root)
    assert len(calls) == n, "Instagram is asked once a day"
    assert next(a for a in data2["accounts"] if a["name"] == "nyc_ig")["followers_7d"] == 20


def test_the_follower_log_is_rebuilt_from_data_json_when_the_file_is_missing(dash, monkeypatch: pytest.MonkeyPatch) -> None:
    from datetime import timedelta

    mod, root = dash
    monkeypatch.setenv("IG_TOKEN", "x")
    graph(mod, monkeypatch, {"profile_picture_url": "https://example.test/p.jpg", "followers_count": 130})
    outbox(root, "igo-a")
    y = (utc_today() - timedelta(days=1)).isoformat()
    (root / "data.json").write_text(json.dumps({"accounts": [{"name": "nyc_ig", "followers_log": {y: 125}}], "posts": []}))
    nyc = next(a for a in build(mod, root)["accounts"] if a["name"] == "nyc_ig")
    assert nyc["followers"] == 130 and nyc["followers_7d"] == 5 and nyc["followers_since"] == y
    assert json.loads((root / "followers.json").read_text())["accounts"]["nyc_ig"][y] == {"followers": 125}


def test_bio_link_taps_per_account(dash, monkeypatch: pytest.MonkeyPatch) -> None:
    from datetime import timedelta

    mod, root = dash
    (root / "site.yaml").write_text("link_base: https://links.example.test\n")
    days = [(utc_today() - timedelta(days=k)).isoformat() for k in range(6, -1, -1)]
    stats = {d: {} for d in days}
    stats[days[-1]] = {"nyc": 3, "other": 9}
    stats[days[0]] = {"nyc": 1}
    stats["week"] = {"nyc": 4, "other": 9}
    stats["last"] = {"nyc": {"at": "2026-11-26T12:00:00.000Z", "app": "instagram"}}
    graph(mod, monkeypatch, {}, stats)
    outbox(root, "igo-a")
    accs = {a["name"]: a for a in build(mod, root)["accounts"]}
    assert accs["nyc_ig"]["link"] == "/nyc" and accs["nyc_ig"]["taps7"] == 4
    assert accs["nyc_ig"]["taps"] == [1, 0, 0, 0, 0, 0, 3] and accs["nyc_ig"]["tap_last"] == "2026-11-26T12:00:00.000Z"
    assert accs["earth_ig"]["taps7"] == 0 and accs["earth_ig"]["tap_last"] is None
    # the worker unreachable: the last numbers stand rather than vanish
    graph(mod, monkeypatch, {}, None)
    outbox(root, "igo-b")
    accs = {a["name"]: a for a in build(mod, root)["accounts"]}
    assert accs["nyc_ig"]["taps7"] == 4 and accs["nyc_ig"]["link"] == "/nyc"


def test_fetches_give_a_name(dash, monkeypatch: pytest.MonkeyPatch) -> None:
    """Cloudflare refuses urllib's default User-Agent with 403, which left every page's taps blank."""
    import io

    mod, _ = dash
    asked = []
    monkeypatch.setattr(mod.urllib.request, "urlopen", lambda req, timeout=0: (asked.append(req), io.BytesIO(b"{}"))[1])
    mod._get("https://links.example.test/stats")
    mod._get("https://graph.example.test/x", "tok")
    assert all("Python" not in r.get_header("User-agent") for r in asked)
    assert asked[0].get_header("Authorization") is None and asked[1].get_header("Authorization") == "Bearer tok"


def test_a_bio_that_skips_the_counted_link_is_flagged(dash) -> None:
    mod, _ = dash
    assert mod.bio_tracked("http://listen.closequarters.vip/petri", "/petri") is True
    assert mod.bio_tracked("http://closequarters.vip", "/races") is False
    assert mod.bio_tracked("http://listen.closequarters.vip/toon", "/math") is False
    assert mod.bio_tracked(None, "/math") is None


def test_every_handle_has_a_bio_link_path(dash) -> None:
    mod, _ = dash
    assert set(mod.LINKS.values()) == set(mod.HANDLES), "one tracked path per account (link/README.md, learn.py LINK_NAMES)"
    worker = (REPO_ROOT / "link" / "worker.js").read_text()
    for path in mod.LINKS:
        assert f'"{path}"' in worker, f"/{path} is not a source in link/worker.js"


def test_posts_waiting_in_buffer_are_shown(dash) -> None:
    """queue.json forgets a pushed item at the next render; Buffer still holds it."""
    mod, root = dash
    camp = root / "campaigns" / "closequarters"
    camp.mkdir(parents=True)
    (camp / "config.yaml").write_text(
        "creatives:\n  - name: talk\n    title: Talk\naccounts:\n  mode: allow\n  names: [nickdotname_ig]\n"
    )
    (camp / "history.json").write_text(json.dumps({"entries": [
        {"creative": "talk", "hook": "hook_01", "post_ids": {"nickdotname_ig": "buf-1"}, "caption": "c"}]}))
    (camp / "backend_queue.json").write_text(json.dumps({"posts": {
        "buf-1": {"account": "nickdotname_ig", "due": "2099-01-01T15:00:00+00:00"}}}))
    (camp / "queue.json").write_text(json.dumps({"items": [
        {"id": "it-2", "status": "pending", "creative": "talk", "scheduled_for": "2099-01-02T15:00:00Z", "posts": []}]}))
    rows = {r["id"]: r for r in build(mod, root)["posts"]}
    assert rows["buf-1"]["status"] == "scheduled" and rows["buf-1"]["song"] == "Talk"
    assert rows["buf-1"]["due"] == "2099-01-01T15:00:00Z" and rows["buf-1"]["via"] == "buffer"
    assert rows["q-it-2-nickdotname_ig"]["status"] == "pending", "rendered and waiting for room is shown too"


def test_the_newest_read_wins_when_two_campaigns_cache_one_post(dash) -> None:
    """fourier.reveal posts for circle_atlas but the paused fourier_reveal still reads it once a day: its older copy,
    loaded later by name, used to hide the live campaign's fresh numbers (2026-12-23)."""
    mod, root = dash
    outbox(root, "igo-d", status="published", published_at="2026-12-22T15:00:00Z",
           scheduled_for="2026-12-22T15:00:00Z")

    def cache(camp: str, read: str, metrics: dict) -> None:
        d = root / "campaigns" / camp
        d.mkdir(parents=True, exist_ok=True)
        if not (d / "config.yaml").exists():
            (d / "config.yaml").write_text("creatives: []\n")
        (d / "posts.json").write_text(json.dumps({"posts": {"igo-d": {
            "post_id": "igo-d", "service": "instagram", "sent_at": "2026-12-22T15:00:00Z", "account": "nyc_ig",
            "fetched_at": read,
            "metrics": [{"type": k, "name": k, "value": v, "unit": "count"} for k, v in metrics.items()]}}}))

    cache("a_live", "2026-12-23T18:00:00Z", {"views": 500.0, "reach": 400.0})
    cache("z_paused", "2026-12-23T07:00:00Z", {"views": 120.0, "reach": 90.0, "skipRate": 40.0})
    (row,) = build(mod, root)["posts"]
    assert row["mt"] == "2026-12-23T18:00:00Z"
    assert row["m"]["views"] == 500.0 and row["m"]["reach"] == 400.0
    assert row["m"]["skip"] == 40.0          # a figure only the older copy has still shows


def test_the_daily_show_is_on_the_dashboard_before_and_after_it_goes_out(dash) -> None:
    """Dylan, 2026-12-25: "I don't see the new loose change post on for today on the dashboard". An episode goes to Buffer
    by hand, so only its log knows it; days 1 to 3 had numbers but no song, and were dropped as the old account's posts."""
    mod, root = dash
    show = root / "studio" / "show"
    show.mkdir(parents=True)
    said = "Day 4.\n\n\U0001f3a7 Hair of the Dog by @close__quarters, off EDUCATION #claymation"
    (show / "posts.json").write_text(json.dumps([
        dict(id="buf-3", account="nickdotname_ig", due="2026-12-25T01:00:00+00:00", video="https://e.test/3.mp4", caption=said),
        dict(id="buf-4", account="nickdotname_ig", due="2099-01-01T01:00:00+00:00", video="https://e.test/4.mp4", caption=said),
        dict(id="buf-5", account="nickdotname_ig", campaign="nick_studio", song="Talk", due="2099-01-02T01:00:00+00:00",
             video="https://e.test/5.mp4", caption="no song named"),
    ]))
    (root / "campaigns" / "nyc_daily" / "posts.json").write_text(json.dumps({"posts": {
        "buf-3": dict(account="nickdotname_ig", sent_at="2026-12-25T01:01:46Z", fetched_at="2026-12-25T07:00:00Z",
                      metrics=[dict(type="views", value=171)]),
        "old": dict(account="nickdotname_ig", sent_at="2026-10-01T01:00:00Z", metrics=[]),       # before it was our page
    }}))
    rows = {r["id"]: r for r in build(mod, root)["posts"]}
    assert set(rows) == {"buf-3", "buf-4", "buf-5"}
    assert rows["buf-3"]["status"] == "published" and rows["buf-3"]["m"]["views"] == 171
    assert rows["buf-3"]["posted"].startswith("2026-12-25T01:01:46") and rows["buf-3"]["song"] == "Hair of the Dog"
    assert rows["buf-4"]["status"] == "scheduled" and rows["buf-4"]["posted"] is None
    assert rows["buf-4"]["campaign"] == "nick_studio" and rows["buf-5"]["song"] == "Talk"
