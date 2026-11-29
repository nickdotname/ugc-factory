"""studio/remotion.py, the bridge to the Remotion project in remotion/, and the `engine` knob of studio/text_video.py
that A/Bs it against the PIL drawing (docs/brain/remotion.md). Nothing here needs node: the command lines are checked
as lists, and a render is faked."""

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
T = pytest.importorskip("text_video")
K = pytest.importorskip("knobs")
SONG = REPO / "studio" / "songs" / "talk"
has_song = pytest.mark.skipif(not (SONG / "stems").is_dir(), reason="the song's stems are not on this machine")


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


class TestEngineKnob:
    def test_no_remotion_means_pil_and_no_knob_recorded(self, monkeypatch):
        monkeypatch.setattr(R, "available", lambda: False)
        K.FORCED["engine"] = "remotion"
        assert T.pick_engine(5) == "pil" and "engine" not in K.CHOSEN

    def test_with_remotion_the_engine_is_a_knob_nightly_can_force(self, monkeypatch):
        monkeypatch.setattr(R, "available", lambda: True)
        seen = {T.pick_engine(s) for s in range(40)}
        assert seen == {"pil", "remotion"} and K.MENU["engine"] == ["pil", "remotion"]
        K.FORCED["engine"] = "pil"; assert T.pick_engine(3) == "pil"
        K.FORCED["engine"] = "remotion"; assert T.pick_engine(3) == "remotion"


@has_song
class TestNotesCardProps:
    def video(self, monkeypatch, engine, look="notes", seed=5):
        monkeypatch.setattr(R, "available", lambda: True)
        for d in (K.FORCED, K.MENU, K.CHOSEN, K.WEIGHTS): d.clear()
        K.FORCED.update(engine=engine, look=look, reveal="beat")
        return T.Video(str(SONG), seed, 23.0, 35.0)

    def test_forcing_the_engine_changes_nothing_else(self, monkeypatch):
        a = self.video(monkeypatch, "pil", look="dusk"); ka = dict(K.CHOSEN)
        b = self.video(monkeypatch, "remotion", look="dusk"); kb = dict(K.CHOSEN)
        assert (a.line, a.look, a.ink, a.face, a.at) == (b.line, b.look, b.ink, b.face, b.at)
        assert {k: v for k, v in ka.items() if k != "engine"} == {k: v for k, v in kb.items() if k != "engine"}

    def test_props_are_the_same_rows_the_pil_card_sets(self, monkeypatch):
        v = self.video(monkeypatch, "remotion")
        p = v.props(); rows = p["rows"]
        assert p["n"] == v.n and len(p["kick"]) == v.n and p["notes"]["handle"] == T.HANDLE and p["align"] == "left"
        assert " ".join(r["text"] for r in rows if r["text"]).split() == v.text.replace(" / ", " ").split()
        assert all(r["at"] == 0 for r in rows if r["part"] == 0)                          # the setup is on frame 0
        pay = [r for r in rows if r["part"] == 1]
        assert pay and pay[0]["at"] == v.at and all(v.at <= r["at"] <= v.n - T.FPS for r in pay)
        assert [r["at"] for r in pay] == sorted(r["at"] for r in pay)                     # one row after another
        assert [r["y"] for r in rows] == sorted(r["y"] for r in rows)
        json.dumps(p)

    def test_a_gradient_card_carries_its_blobs_and_shadow(self, monkeypatch):
        p = self.video(monkeypatch, "remotion", look="dusk").props()
        assert p["notes"] is None and len(p["blobs"]) == len(T.LOOKS["dusk"]) and p["align"] == "center"
        assert p["x"] == sum(T.SAFE) / 2

    def test_a_failed_remotion_render_falls_back_to_pil_and_says_so(self, monkeypatch, tmp_path: Path):
        v = self.video(monkeypatch, "remotion")
        def fail(*a, **k): raise R.RemotionError("no chrome")
        drawn = []
        monkeypatch.setattr(R, "render", fail)
        monkeypatch.setattr(v, "draw", lambda tmp: drawn.append(tmp))
        monkeypatch.setattr(v, "mux", lambda tmp, out: None)
        monkeypatch.setattr(sys, "argv", ["text_video.py"])
        v.render(str(tmp_path / "o.mp4"))
        assert drawn and v.engine == "pil" and K.CHOSEN["engine"] == "pil" and v.plan()["engine"] == "pil"

    def test_a_remotion_render_skips_the_pil_drawing(self, monkeypatch, tmp_path: Path):
        v = self.video(monkeypatch, "remotion"); got = {}
        monkeypatch.setattr(R, "render", lambda comp, props, out: got.update(comp=comp, props=props, out=out))
        monkeypatch.setattr(v, "draw", lambda tmp: pytest.fail("drew with pil"))
        monkeypatch.setattr(v, "mux", lambda tmp, out: got.update(muxed=tmp))
        monkeypatch.setattr(sys, "argv", ["text_video.py"])
        v.render(str(tmp_path / "o.mp4"))
        assert got["comp"] == "NotesCard" and got["out"].endswith(".part.mp4") and got["muxed"] == got["out"]
