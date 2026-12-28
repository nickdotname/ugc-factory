"""Views for a page whose token may not read insights (2026-12-21: eleven pages had none), and a cache that keeps what it had."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.accounts import load_accounts
from src.attribution import PostCache
from src.publishers.base import MetricRow, PostMetrics
from pathlib import Path
from tests.test_instagram_review import NO_PERMISSION, _two_published
from tests.test_publisher_instagram import CHANNEL, FakeResponse, FakeSession, happy

ASKER = "asker-1"
PUBLIC = {"id": "media-9", "timestamp": "2026-09-14T12:00:00+0000", "view_count": 1594, "like_count": 21, "comments_count": 1}


def _publisher(tmp_path, answer):
    session = happy(FakeSession())
    session.route("GET", "/media-9/insights", NO_PERMISSION)
    session.route("GET", f"/{ASKER}", answer)
    publisher = _two_published(tmp_path, session)
    publisher.read_publicly(ASKER, "login-token", {CHANNEL: "algorithm.races"})
    return publisher, session


def test_public_views_stand_in_when_every_post_is_refused(tmp_path) -> None:
    publisher, session = _publisher(tmp_path, FakeResponse(200, {"business_discovery": {"media": {"data": [PUBLIC]}}}))
    rows = publisher.fetch_post_metrics(CHANNEL)
    assert {r.type: r.value for r in rows[0].metrics} == {"views": 1594, "reactions": 21, "comments": 1}
    assert publisher.public_figures_used[CHANNEL] == 1 and CHANNEL in publisher.insights_denied      # still flagged
    call = session.calls_to(f"/{ASKER}")[0]
    assert "business_discovery.username(algorithm.races)" in call.kwargs["params"]["fields"]
    assert call.kwargs["headers"]["Authorization"] == "Bearer login-token"


def test_a_refused_public_read_leaves_the_posts_without_numbers(tmp_path) -> None:
    publisher, _ = _publisher(tmp_path, FakeResponse(400, {"error": {"message": "Invalid user id", "code": 110}}))
    assert [r.metrics for r in publisher.fetch_post_metrics(CHANNEL)] == [(), ()]
    assert publisher.public_figures_used == {}


def test_since_reads_only_recent_posts(tmp_path) -> None:
    publisher, _ = _publisher(tmp_path, FakeResponse(200, {"business_discovery": {"media": {"data": [PUBLIC]}}}))
    ahead = datetime.now(timezone.utc) + timedelta(days=3650)
    assert publisher.fetch_post_metrics(CHANNEL, since=ahead) == []


def _post(**figures):
    return PostMetrics(post_id="p", service="instagram", metrics=tuple(MetricRow(type=k, name=k, value=v) for k, v in figures.items()))


def test_a_fetch_that_brings_less_does_not_wipe_what_was_there() -> None:
    """ascii.cinema.tty's Page link broke and the next run emptied all 59 posts."""
    cache = PostCache(posts={"p": _post(views=100, averageTimeWatched=6.5)})
    assert cache.merged_with([_post()]).posts["p"].value("views") == 100
    after = cache.merged_with([_post(views=120, reactions=3)]).posts["p"]
    assert (after.value("views"), after.value("averageTimeWatched"), after.value("reactions")) == (120, 6.5, 3)


def test_handles_match_the_dashboards() -> None:
    import ast
    root = Path(__file__).resolve().parents[1]
    src = (root / "scripts" / "dash_data.py").read_text(encoding="utf-8")
    at = src.index("HANDLES = {")
    handles = ast.literal_eval(src[at + 10:src.index("}", at) + 1])
    off = ast.literal_eval(src.split("\nOFF = ", 1)[1].split("\n", 1)[0])         # taken off the page on purpose (a deleted account)
    assert not off & set(handles)
    for a in load_accounts(root / "accounts.yaml").accounts:
        if a.provider.value == "instagram" and a.name not in off:
            assert a.handle == handles[a.name], a.name
