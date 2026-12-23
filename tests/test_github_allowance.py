"""GitHub's hourly API allowance: spend less of it, and wait for it where a job has the time.

2026-12-22 11:47: a second render inside the hour failed on 19 pages with "GitHub rate limit exhausted". Each clip of
each library was one API call, about 2,900 a run.
"""

from __future__ import annotations

import io
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

from src.assets import GitHubReleasesStore
from src.errors import MediaStoreError
from src.logging import StructuredLogger
from src.ports import FrozenClock

from tests.fakes import FakeResponse, FakeSession

NOW = datetime(2026, 12, 22, 11, 50, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parent.parent
LINK = "https://github.com/owner/repo/releases/download/assets-demo/hook_01.mp4"


def store(session: FakeSession, slept: list[float] | None = None, wait: float = 0) -> GitHubReleasesStore:
    return GitHubReleasesStore(
        "owner/repo", "ghp_faketoken", StructuredLogger({}, io.StringIO()), FrozenClock(NOW),
        session=session, sleep=(slept if slept is not None else []).append, rate_wait_sec=wait,
    )


def release(size: int) -> dict:
    return {"id": 9, "tag_name": "assets-demo", "upload_url": "https://uploads.github.com/x/assets{?name,label}",
            "assets": [{"id": 1, "name": "hook_01.mp4", "size": size, "browser_download_url": LINK}]}


def spent(reset_in: int) -> FakeResponse:
    return FakeResponse(403, headers={"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": str(int(NOW.timestamp()) + reset_in)})


def test_clips_come_from_the_public_link_without_the_token(tmp_path):
    s = FakeSession().route("GET", "/releases/tags/", FakeResponse(200, release(5))).route("GET", LINK, FakeResponse(200, content=b"video"))
    store(s).download_assets("assets-demo", tmp_path)
    assert (tmp_path / "hook_01.mp4").read_bytes() == b"video"
    assert len(s.calls_to("api.github.com")) == 1            # the library's list, and nothing per clip
    assert "Authorization" not in (s.calls_to(LINK)[0].kwargs.get("headers") or {})


@pytest.mark.parametrize("bad", [FakeResponse(404), FakeResponse(200, content=b"vid")], ids=["refused", "cut short"])
def test_a_bad_public_download_falls_back_to_the_api(tmp_path, bad):
    s = (FakeSession().route("GET", "/releases/tags/", FakeResponse(200, release(5)))
         .route("GET", "/releases/assets/1", FakeResponse(200, content=b"video")).route("GET", LINK, bad))
    store(s).download_assets("assets-demo", tmp_path)
    assert (tmp_path / "hook_01.mp4").read_bytes() == b"video"
    assert not list(tmp_path.glob("*.part"))


def test_a_job_with_time_waits_for_the_reset(tmp_path):
    answers = [spent(600), FakeResponse(200, release(5))]
    s = FakeSession().route("GET", "/releases/tags/", lambda _r: answers.pop(0)).route("GET", LINK, FakeResponse(200, content=b"video"))
    slept: list[float] = []
    store(s, slept, wait=3600).download_assets("assets-demo", tmp_path)
    assert len(slept) == 1 and 600 < slept[0] < 660


@pytest.mark.parametrize("wait", [0, 300])
def test_it_never_sleeps_unasked_or_past_the_cap(tmp_path, wait):
    slept: list[float] = []
    with pytest.raises(MediaStoreError, match="rate limit"):
        store(FakeSession().route("GET", "/releases/tags/", spent(600)), slept, wait=wait).download_assets("assets-demo", tmp_path)
    assert slept == []


def test_a_second_try_keeps_its_headers_and_sends_the_whole_file(tmp_path):
    video = tmp_path / "a.mp4"; video.write_bytes(b"video")
    seen: list[tuple[str, bytes]] = []

    def upload(call):
        seen.append((call.kwargs["headers"].get("Content-Type"), call.kwargs["data"].read()))
        return FakeResponse(502) if len(seen) == 1 else FakeResponse(201, {"browser_download_url": "https://x/a.mp4"})

    s = FakeSession().route("GET", "/releases/tags/", FakeResponse(200, release(5))).route("POST", "uploads.github.com", upload)
    store(s).publish("assets-demo", [video])
    assert seen == [("video/mp4", b"video")] * 2


def test_only_render_waits():
    waits = {p.stem for p in (ROOT / ".github/workflows").glob("*.yml") if "UGC_RATE_WAIT_SEC" in p.read_text()}
    assert waits == {"render"}
    job = yaml.safe_load((ROOT / ".github/workflows/render.yml").read_text())["jobs"]["render"]
    env = next(s for s in job["steps"] if s.get("name") == "Render batch")["env"]
    assert int(env["UGC_RATE_WAIT_SEC"]) / 60 < job["timeout-minutes"] - 20      # room to render after the wait
