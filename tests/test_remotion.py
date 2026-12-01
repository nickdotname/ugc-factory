"""studio/remotion.py, the bridge to the Remotion project in remotion/ (docs/brain/remotion.md). Nothing here needs
node: the command lines are checked as lists, and a render is faked. (The text pages' `engine` knob that A/B'd it
against the PIL drawing is gone: since 2026-12-01 they are still cards only, tests/test_text_static.py.)"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")   # the CI tests job installs only the posting core

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
R = pytest.importorskip("remotion")
K = pytest.importorskip("knobs")


@pytest.fixture(autouse=True)
def clean_knobs(monkeypatch):
    for d in (K.FORCED, K.MENU, K.CHOSEN, K.WEIGHTS): d.clear()
    monkeypatch.delenv("CQ_REMOTION", raising=False); monkeypatch.delenv("CQ_CHROME", raising=False)
    monkeypatch.delenv("CQ_CRF", raising=False); monkeypatch.delenv("CQ_PRESET", raising=False)
    yield
    for d in (K.FORCED, K.MENU, K.CHOSEN, K.WEIGHTS): d.clear()


class TestProps:
    def test_numpy_values_become_plain_json(self, tmp_path: Path):
        p = R.write_props({"n": np.int64(270), "kick": np.array([0.0, 0.5], np.float32), "x": np.float64(510.0), "rows": [{"text": "a"}]},
                          str(tmp_path / "props.json"))
        assert json.loads(Path(p).read_text()) == {"n": 270, "kick": [0.0, 0.5], "x": 510.0, "rows": [{"text": "a"}]}

    def test_anything_else_is_refused(self, tmp_path: Path):
        with pytest.raises(TypeError): R.write_props({"x": object()}, str(tmp_path / "p.json"))


class TestCommandLines:
    def test_render_is_h264_crf18_silent_from_the_bundle(self):
        cmd = R.render_cmd("/b", "NotesCard", "/p.json", "/o.mp4")
        assert cmd[:7] == ["npx", "--no-install", "remotion", "render", "/b", "NotesCard", "/o.mp4"]
        for flag in ("--props=/p.json", "--codec=h264", "--crf=18", "--pixel-format=yuv420p", "--muted"):
            assert flag in cmd
        assert not any(c.startswith("--browser-executable") for c in cmd)

    def test_the_pipeline_quality_and_a_local_chrome_are_passed_on(self, monkeypatch):
        monkeypatch.setenv("CQ_CRF", "23"); monkeypatch.setenv("CQ_PRESET", "medium"); monkeypatch.setenv("CQ_CHROME", "/usr/bin/google-chrome")
        cmd = R.render_cmd("/b", "NotesCard", "/p.json", "/o.mp4")
        assert "--crf=23" in cmd and "--x264-preset=medium" in cmd and "--browser-executable=/usr/bin/google-chrome" in cmd

    def test_a_still_is_one_frame_as_png(self):
        cmd = R.still_cmd("/b", "NotesCard", "/p.json", 140, "/f.png")
        assert cmd[:7] == ["npx", "--no-install", "remotion", "still", "/b", "NotesCard", "/f.png"]
        assert "--frame=140" in cmd and "--image-format=png" in cmd

    def test_the_bundle_serves_the_repos_fonts(self):
        cmd = R.bundle_cmd("/out")
        assert cmd[cmd.index("--public-dir") + 1] == R.FONTS and os.path.isfile(os.path.join(R.FONTS, "Figtree.ttf"))


class TestAvailable:
    def test_off_switch(self, monkeypatch):
        monkeypatch.setenv("CQ_REMOTION", "0"); assert not R.available()

    def test_no_node(self, monkeypatch):
        monkeypatch.setattr(R.shutil, "which", lambda name: None); assert not R.available()

    def test_no_packages(self, monkeypatch, tmp_path: Path):
        monkeypatch.setattr(R.shutil, "which", lambda name: "/usr/bin/" + name); monkeypatch.setattr(R, "ROOT", str(tmp_path))
        assert not R.available()
        (tmp_path / "node_modules" / "@remotion" / "cli").mkdir(parents=True)
        assert R.available()

    def test_render_without_remotion_raises_the_fallback_error(self, monkeypatch, tmp_path: Path):
        monkeypatch.setattr(R, "available", lambda: False)
        with pytest.raises(R.RemotionError): R.render("NotesCard", {}, str(tmp_path / "o.mp4"))

    def test_a_failed_render_raises_the_fallback_error(self, monkeypatch):
        monkeypatch.setattr(R.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a[0], 1, "", "chrome crashed"))
        with pytest.raises(R.RemotionError, match="chrome crashed"): R._run(["npx", "--no-install", "remotion", "render"])

    def test_a_missing_npx_raises_the_fallback_error(self, monkeypatch):
        def boom(*a, **k): raise FileNotFoundError("npx")
        monkeypatch.setattr(R.subprocess, "run", boom)
        with pytest.raises(R.RemotionError): R._run(["npx", "--no-install", "remotion", "still"])
