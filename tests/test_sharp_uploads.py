"""One encode, not three: a finished clip goes through the post step with its picture untouched."""
import io, subprocess
from pathlib import Path

from src.config import VariationConfig
from src.logging import StructuredLogger
from src.models import MediaProbe
from src.variation import NEUTRAL, treatment_for


def _clip(path, size="108x192", rate=30, codec=("libx264",)):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s={size}:r={rate}:d=6", "-f", "lavfi",
                    "-i", "sine=d=6", "-c:v", *codec, "-pix_fmt", "yuv420p", "-c:a", "aac", str(path)], check=True)


def _picture(path):
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v", "-f", "md5", "-"],
                          capture_output=True, text=True, check=True).stdout


def _renderer(campaign):
    from src.render import FfmpegRenderer
    return FfmpegRenderer(campaign, StructuredLogger({}, io.StringIO()))


def test_zeroed_knobs_leave_the_picture_alone():
    zero = {k: 0 for k in ("zoom_max", "rotate_max_deg", "brightness_max", "saturation_max", "hue_max_deg", "grain_max",
                           "trim_start_max_sec", "overlay_shift_max", "speed_max", "music_tempo_max", "music_tilt_db")}
    assert NEUTRAL.leaves_picture_alone
    assert treatment_for("a", VariationConfig(enabled=True, allow_mirror=False, **zero)).leaves_picture_alone
    assert not treatment_for("a", VariationConfig(enabled=True, allow_mirror=False, **{**zero, "zoom_max": 0.05})).leaves_picture_alone


def test_a_right_clip_is_copied_and_a_wrong_one_is_not(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from src import render as R
    r = object.__new__(R.FfmpegRenderer)
    r._ffmpeg, r._ffprobe, r._log = "ffmpeg", "ffprobe", StructuredLogger({}, io.StringIO())
    r._config = SimpleNamespace(video=SimpleNamespace(width=108, height=192, fps=30, crf=17, preset="ultrafast"))
    right, slow = tmp_path / "a.mp4", tmp_path / "b.mp4"
    _clip(right); _clip(slow, rate=25)
    r._normalize(right, tmp_path / "copied.mp4", alone=True)
    assert _picture(tmp_path / "copied.mp4") == _picture(right)
    r._normalize(right, tmp_path / "joined.mp4", alone=False)
    assert _picture(tmp_path / "joined.mp4") != _picture(right)
    r._normalize(slow, tmp_path / "slow.mp4", alone=True)
    assert r.probe(tmp_path / "slow.mp4").fps == 30
