"""The grid cover (src/cover.py): render picks each video's strongest settled frame after the opener and before the
payoff; topup sends it as Instagram's thumb_offset unless the campaign fixes its own."""

from __future__ import annotations

import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

from src import cli, cover
from src.config import CampaignConfig
from src.models import QueueItem, Variant

W, H = cover.SAMPLE_W, cover.SAMPLE_H


def flat(level: int) -> bytes:
    return bytes([level]) * (W * H * 3)


def picture(seed: int = 0) -> bytes:
    """A busy, colourful frame: stripes of red and blue with a moving edge."""
    out = bytearray()
    for y in range(H):
        for x in range(W):
            on = ((x + y + seed) // 3) % 2
            out += bytes((220, 40, 40) if on else (30, 60, 200))
    return bytes(out)


def video(frames: list[bytes]) -> bytes:
    return b"".join(frames)


def test_black_white_and_flat_frames_score_nothing() -> None:
    assert cover.frame_score(flat(0)) == 0
    assert cover.frame_score(flat(255)) == 0
    assert cover.frame_score(flat(120)) < cover.MIN_SCORE
    assert cover.frame_score(picture()) > 4 * cover.MIN_SCORE


def test_a_short_buffer_scores_nothing() -> None:
    assert cover.frame_score(b"\x80" * 10) == 0


def test_the_cover_is_never_in_the_opener() -> None:
    # 10 s at 2 fps: the picture only in the first second (the opener), then a dull grey frame with a little detail.
    dull = bytearray(flat(90))
    for i in range(0, len(dull), 97):
        dull[i] = 160
    frames = [picture()] * 2 + [bytes(dull)] * 18
    ms = cover.pick_cover(video(frames), 10.0)
    assert ms is None or ms >= cover.SKIP_HEAD_SEC * 1000


def test_the_cover_is_the_settled_picture_not_a_lone_frame() -> None:
    # 20 s: one busy frame alone at 4 s (a cut), a settled picture from 6 s to 9 s, grey otherwise.
    frames = [flat(60)] * 40
    frames[8] = picture()
    for i in range(12, 19):
        frames[i] = picture(i)
    ms = cover.pick_cover(video(frames), 20.0)
    assert ms is not None and 6500 <= ms <= 9000


def test_the_cover_never_gives_away_the_ending() -> None:
    # The best picture is the reveal in the last third; the cover stays before it.
    frames = [flat(60)] * 20
    for i in range(3, 9):
        frames[i] = picture(1)
    for i in range(14, 20):
        frames[i] = picture(2) if i % 2 else picture(5)
    ms = cover.pick_cover(video(frames), 10.0)
    assert ms is not None and ms <= cover.LAST_FRACTION * 10_000


def test_a_blank_video_keeps_frame_0() -> None:
    assert cover.pick_cover(video([flat(0)] * 20), 10.0) is None
    assert cover.pick_cover(b"", 10.0) is None
    assert cover.pick_cover(video([picture()] * 4), 0) is None


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_the_renderer_decodes_and_picks(tmp_path: Path) -> None:
    from src.render import FfmpegRenderer

    out = tmp_path / "v.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=black:s=180x320:d=3",
         "-f", "lavfi", "-i", "testsrc2=s=180x320:d=7", "-filter_complex", "[0][1]concat=n=2:v=1", "-r", "10", str(out)],
        check=True,
    )
    r = FfmpegRenderer.__new__(FfmpegRenderer)
    r._ffmpeg, r._log = "ffmpeg", None
    ms = r.cover_ms(out, 10.0)
    assert ms is not None and 3000 <= ms <= 6000           # past the black, before the last 40%
    assert r.cover_ms(tmp_path / "missing.mp4", 10.0) is None


def _config(cover_at_sec: float | None) -> CampaignConfig:
    posting = {} if cover_at_sec is None else {"cover_at_sec": cover_at_sec}
    return CampaignConfig.model_validate({
        "slug": "c", "timezone": "America/New_York", "posting": posting,
        "buffer": {"api_key_secret": "BUFFER_API_KEY", "channel_id": "x"},
        "notify": {"webhook_secret": "DISCORD_WEBHOOK"},
    })


def _item(cover_at_ms: int | None) -> QueueItem:
    return QueueItem(id="i", scheduled_for=datetime(2026, 12, 8, tzinfo=timezone.utc), video_url="https://x/v.mp4",
                     caption="c", parts={"hook": "hook_01.mp4"}, cover_at_ms=cover_at_ms)


def test_topup_sends_the_campaigns_cover_then_the_versions_then_the_videos() -> None:
    assert cli._cover_ms(_config(1), _item(4000), Variant(cover_at_ms=3000)) == 1000
    assert cli._cover_ms(_config(0), _item(4000), None) == 0           # frame 0 by design (cq_band, psy, what.if.town)
    assert cli._cover_ms(_config(None), _item(4000), Variant(cover_at_ms=3000)) == 3000
    assert cli._cover_ms(_config(None), _item(4000), Variant()) == 4000
    assert cli._cover_ms(_config(None), _item(None), None) is None


def test_a_style_can_have_its_own_cover(monkeypatch) -> None:
    base = _config(0); config = base.model_copy(update={"posting": base.posting.model_copy(update={"cover_styles": {"harmo": 6.0}})})
    monkeypatch.setattr(cli, "_clip_styles", lambda c: {_item(None).creative: {"hook_01.mp4": "harmo"}})
    assert cli._cover_ms(config, _item(4000), None) == 6000
    monkeypatch.setattr(cli, "_clip_styles", lambda c: {_item(None).creative: {"hook_01.mp4": "mind"}})
    assert cli._cover_ms(config, _item(4000), None) == 0


def test_old_queue_files_still_load() -> None:
    item = QueueItem.model_validate({"id": "i", "scheduled_for": "2026-12-08T00:00:00Z", "video_url": "u",
                                     "caption": "c", "parts": {}})
    assert item.cover_at_ms is None and Variant().cover_at_ms is None
