"""studio/lowpoly_video.py's `engine` knob (@what.if.town): Blender's town or Remotion's animated toon town
(remotion/src/TownStory.tsx, through studio/remotion.py). Checks the dice, the props Python hands the composition, the
fallback to Blender when Remotion fails, and that every shot kind and effect in the stories is one the composition
draws. Nothing here needs node or Blender: renders are faked."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")   # the CI tests job installs only the posting core

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
R = pytest.importorskip("remotion")
L = pytest.importorskip("lowpoly_video")
K = pytest.importorskip("knobs")
TOWN = REPO / "remotion" / "src"
SONG = REPO / "studio" / "songs" / "talk"
has_song = pytest.mark.skipif(not (SONG / "stems").is_dir(), reason="the song's stems are not on this machine")


@pytest.fixture(autouse=True)
def clean_knobs(monkeypatch):
    for d in (K.FORCED, K.MENU, K.CHOSEN, K.WEIGHTS): d.clear()
    monkeypatch.delenv("CQ_REMOTION", raising=False); monkeypatch.delenv("CQ_TOWN_RES", raising=False)
    monkeypatch.delenv("CQ_TOWN_SHADOWS", raising=False)
    yield
    for d in (K.FORCED, K.MENU, K.CHOSEN, K.WEIGHTS): d.clear()


def fake_video(engine="remotion", palette="dusk"):
    """A Video with a planned story, without loading a song."""
    v = object.__new__(L.Video)
    v.n, v.seed, v.cap, v.credit, v.engine, v.palette = 300, 42, "pop", "♪ talk — close quarters", engine, palette
    v.shots = [dict(start=0, end=90, kind="walk", effect="", place=None, setting="street"),
               dict(start=90, end=180, kind="room", effect="shake", place="kitchen", setting="room"),
               dict(start=180, end=300, kind="town", effect="night blast", place=None, setting="street")]
    v.captions = [(0, "what if"), (30, "every burp"), (90, "the fifth one"), (180, "burp fifty")]
    v.all_beats = list(range(0, 300, 15)); v.downbeats = list(range(0, 300, 60))
    v.kick = np.linspace(0, 1, 300, dtype=np.float32)
    v.voices, v.vdir = [], None
    return v


class TestEngineKnob:
    def test_without_remotion_it_is_blender_and_no_knob_is_recorded(self, monkeypatch):
        monkeypatch.setattr(R, "available", lambda: False)
        K.FORCED["engine"] = "remotion"
        assert L.pick_engine(5) == "blender" and "engine" not in K.CHOSEN and "engine" not in K.MENU

    def test_with_remotion_both_are_offered_one_to_one(self, monkeypatch):
        monkeypatch.setattr(R, "available", lambda: True)
        seen = [L.pick_engine(s) for s in range(200)]
        assert set(seen) == {"blender", "remotion"} and K.MENU["engine"] == ["blender", "remotion"]
        assert 70 < seen.count("remotion") < 130
        assert K.WEIGHTS["engine"] == {"blender": 1, "remotion": 1}

    def test_the_engine_is_on_dice_of_its_own(self, monkeypatch):
        """Forcing it cannot move any other knob: it draws from its own Random, not the story's."""
        monkeypatch.setattr(R, "available", lambda: True)
        K.FORCED["engine"] = "blender"; assert L.pick_engine(3) == "blender"
        K.FORCED["engine"] = "remotion"; assert L.pick_engine(3) == "remotion"
        src = (REPO / "studio" / "lowpoly_video.py").read_text()
        assert "random.Random(seed * 7919 + 13)" in src and "random.Random(seed * 104729 + 5)" in src


class TestProps:
    def test_the_props_carry_the_whole_plan(self, tmp_path: Path):
        p = json.loads(Path(R.write_props(fake_video().props(), str(tmp_path / "p.json"))).read_text())
        assert p["n"] == 300 and p["seed"] == 42 and p["palette"] == "dusk" and p["caption"] == "pop" and p["res"] == 0.75 and p["shadows"] is True
        assert [s["role"] for s in p["shots"]] == ["setup", "escalate", "payoff"]
        assert p["shots"][2]["effect"] == ["night", "blast"] and p["shots"][1]["place"] == "kitchen"
        assert [s["index"] for s in p["shots"]] == [0, 1, 2]
        assert p["captions"][0] == {"at": 0, "text": "what if"} and len(p["kick"]) == 300
        assert p["beats"][:3] == [0, 15, 30] and p["downbeats"] == [0, 60, 120, 180, 240]

    def test_render_quality_comes_from_the_environment(self, monkeypatch):
        monkeypatch.setenv("CQ_TOWN_RES", "1"); monkeypatch.setenv("CQ_TOWN_SHADOWS", "0")
        p = fake_video().props()
        assert p["res"] == 1.0 and p["shadows"] is False

    def test_every_palette_python_offers_is_drawn(self):
        look = (TOWN / "town" / "look.ts").read_text()
        block = look[look.index("export const PALETTES"):look.index("export const NIGHT")]
        assert sorted(re.findall(r"^  (\w+): \{", block, re.M)) == sorted(L.PALETTES)

    def test_every_shot_kind_and_effect_in_the_stories_is_drawn(self):
        shots = (TOWN / "town" / "shots.tsx").read_text()
        kinds = set(re.findall(r"case '(\w+)'", shots)); effects = set(re.findall(r"fx\.has\('(\w+)'\)", shots))
        effects |= {"night"} if "includes('night')" in (TOWN / "TownStory.tsx").read_text() else set()
        for title, story in L.stories().items():
            for s in story:
                assert s["kind"] in kinds, (title, s["kind"])
                for e in s["effect"].split(): assert e in effects, (title, e)

    def test_the_composition_is_registered(self):
        root = (TOWN / "Root.tsx").read_text()
        assert 'id="TownStory"' in root and L.COMP == "TownStory"


class TestFallback:
    def test_a_failed_remotion_render_is_drawn_and_recorded_as_blender(self, monkeypatch, tmp_path: Path):
        K.CHOSEN.update(engine="remotion", palette="dusk"); K.MENU.update(engine=["blender", "remotion"], palette=list(L.PALETTES))
        v = fake_video()
        def boom(comp, props, out): raise R.RemotionError("chrome crashed")
        drawn = []
        monkeypatch.setattr(R, "render", boom); monkeypatch.setattr(L.Video, "draw_blender", lambda self, part: drawn.append(part))
        v.draw(str(tmp_path / "x.part.mp4"))
        assert drawn and v.engine == "blender" and K.CHOSEN["engine"] == "blender"
        assert "palette" not in K.CHOSEN and v.palette is None

    def test_remotion_draws_and_blender_is_not_touched(self, monkeypatch, tmp_path: Path):
        seen = {}
        monkeypatch.setattr(R, "render", lambda comp, props, out: seen.update(comp=comp, props=props, out=out))
        monkeypatch.setattr(L.Video, "draw_blender", lambda self, part: pytest.fail("blender should not run"))
        v = fake_video(); v.draw(str(tmp_path / "x.part.mp4"))
        assert seen["comp"] == "TownStory" and seen["props"]["shots"][0]["kind"] == "walk" and v.engine == "remotion"

    def test_blender_videos_never_ask_remotion(self, monkeypatch, tmp_path: Path):
        drawn = []
        monkeypatch.setattr(R, "render", lambda *a: pytest.fail("remotion should not run"))
        monkeypatch.setattr(L.Video, "draw_blender", lambda self, part: drawn.append(part))
        fake_video(engine="blender", palette=None).draw(str(tmp_path / "x.part.mp4"))
        assert drawn


@has_song
class TestRealStory:
    def test_a_story_planned_on_the_song_gives_props_in_frame(self, monkeypatch):
        monkeypatch.setattr(R, "available", lambda: True)
        K.FORCED.update(story="burps", engine="remotion", voice="off")
        v = L.Video(str(SONG), 7, 23.0, 38.0)
        p = v.props()
        assert v.engine == "remotion" and p["palette"] in L.PALETTES and K.CHOSEN["palette"] == p["palette"]
        assert p["shots"][0]["start"] == 0 and p["shots"][-1]["end"] == p["n"] == 450
        assert all(a["end"] == b["start"] for a, b in zip(p["shots"], p["shots"][1:]))
        ats = [c["at"] for c in p["captions"]]
        assert ats == sorted(ats) and ats[0] == 0 and all(0 <= b < p["n"] for b in p["beats"]) and set(p["downbeats"]) <= set(p["beats"])
        assert len(p["kick"]) == p["n"]
