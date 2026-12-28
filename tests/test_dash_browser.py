"""cqdash/index.html in a real browser at phone size. Skipped where Playwright (or its Chromium) is absent."""

from __future__ import annotations

import functools
import http.server
import json
import shutil
import threading
from pathlib import Path

import pytest

sync_api = pytest.importorskip("playwright.sync_api")
REPO = Path(__file__).resolve().parents[1]


def post(i: int, **k) -> dict:
    return {"id": f"igo-{i}", "a": "petri_ig", "t": "2026-12-20T15:00:00Z", "st": "published", "song": "Talk", "video": "https://example.test/v.mp4",
            "m": {"views": 1000 - i, "watch": 8.7, "skip": 26}, **k}


@pytest.fixture()
def site(tmp_path: Path):
    shutil.copy(REPO / "cqdash" / "index.html", tmp_path / "index.html")
    (tmp_path / "d" / "p").mkdir(parents=True)
    posts = [post(i) for i in range(150)]
    posts[3].pop("m"); posts[4]["t"] = None; posts[5] = {"id": "igo-odd", "a": "petri_ig"}      # fields go missing
    files = {
        "summary.json": {"generated": "2026-12-25T16:00:00Z", "day": "2026-12-25", "blew": posts[:3], "next": [], "accounts": [
            {"name": "petri_ig", "handle": "digital.petri.dish", "network": "instagram", "total": 677672, "counted": 134, "posts": 150, "days": [1, None, 30], "today": 30, "week": 31, "month": 31, "best": posts[0]},
            {"name": "bare_ig", "handle": "bare", "network": "instagram"}]},
        "top.json": {"posts": {p["id"]: p for p in posts}, "lists": {"instagram": {"week": [p["id"] for p in posts]}}},
        "latest.json": {"posts": posts}, "next.json": {"posts": [post(900, st="queued", m={})]},
        "p/petri_ig.json": {"posts": posts}}
    for name, data in files.items():
        (tmp_path / "d" / name).write_text(json.dumps(data))

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(tmp_path)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/", tmp_path
    srv.shutdown(); srv.server_close()


@pytest.fixture()
def phone():
    with sync_api.sync_playwright() as p:
        try: browser = p.chromium.launch()
        except Exception as e: pytest.skip(f"no Chromium: {str(e)[:80]}")
        pg = browser.new_context(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True).new_page()
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        yield pg
        browser.close()


def settle(pg) -> None:
    pg.wait_for_timeout(300)
    size = pg.evaluate("""() => ({wide: document.documentElement.scrollWidth, videos: document.querySelectorAll('video').length,
        nodes: document.querySelectorAll('*').length, small: [...document.querySelectorAll('body *')].filter(e => e.childNodes.length &&
        [...e.childNodes].some(c => c.nodeType === 3 && c.data.trim()) && e.offsetParent && parseFloat(getComputedStyle(e).fontSize) < 13).length})""")
    assert size["wide"] <= 375 and size["videos"] == 0 and size["nodes"] < 1500 and size["small"] == 0, size


def test_every_screen_on_a_phone(site, phone) -> None:
    url, root = site
    phone.goto(url); phone.wait_for_selector(".page"); settle(phone)
    assert "677,672" in phone.inner_text("#hero")
    for screen in ("#/top", "#/latest", "#/next", "#/page/petri_ig", "#/page/nobody"):
        phone.goto(url + screen); settle(phone)
    phone.goto(url + "#/page/petri_ig"); phone.wait_for_selector("#view .post")
    assert phone.locator("#view .post").count() == 20                                 # a long list comes 20 at a time
    phone.click("#view [data-more]"); phone.wait_for_timeout(100)
    assert phone.locator("#view .post").count() == 40
    phone.click("[data-net=youtube]"); phone.wait_for_timeout(200)
    assert "YouTube is not connected yet" in phone.inner_text("main")
    assert phone.errors == []


def test_one_video_at_a_time(site, phone) -> None:
    url, _ = site
    phone.goto(url + "#/page/petri_ig"); phone.wait_for_selector("#view [data-play]")
    phone.locator("#view [data-play]").first.click()
    assert phone.locator("video").count() + phone.locator("#player p:visible").count() == 1
    phone.click("[data-close]")
    assert phone.locator("video").count() == 0


def test_a_refresh_keeps_the_page_still_and_a_failed_one_keeps_the_numbers(site, phone) -> None:
    url, root = site
    phone.goto(url); phone.wait_for_selector(".page"); phone.wait_for_timeout(300)
    phone.evaluate("() => { window.row = document.querySelector('[data-k=bare_ig]'); }")
    f = root / "d" / "summary.json"; data = json.loads(f.read_text())
    data["generated"] = "2026-12-25T16:05:00Z"; data["accounts"][0]["total"] = 700000; f.write_text(json.dumps(data))
    phone.evaluate("() => refresh()")
    assert "700,000" in phone.inner_text("#hero") and phone.evaluate("() => document.contains(window.row)")
    phone.route("**/summary.json", lambda r: r.abort())
    phone.evaluate("() => refresh()")
    assert "Could not refresh" in phone.inner_text("#oops") and "700,000" in phone.inner_text("#hero")
    phone.reload(); phone.wait_for_timeout(300)
    assert "700,000" in phone.inner_text("#hero")                               # last time's numbers, not a blank page
    assert phone.errors == []
