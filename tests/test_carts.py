"""studio/carts_video.py: every invented game plays from first beat to last, each in its own size, and none borrows a name."""
import re, sys
from pathlib import Path
import pytest
np = pytest.importorskip("numpy"); pytest.importorskip("cv2")
import yaml
REPO = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(REPO / "studio"), str(REPO / "studio" / "mathviz")]
import importlib
from carts import kit
GAMES = re.findall(r"'(\w+)'", re.search(r"^GAMES = \[(.*)\]", (REPO / "studio" / "carts_video.py").read_text(encoding="utf-8"), re.M).group(1))


@pytest.mark.parametrize("name", GAMES)
@pytest.mark.parametrize("beat", [.38, .66])
def test_it_plays(name, beat):
    G = importlib.import_module("carts." + name).Game; clock = kit.Clock([k * beat for k in range(120)], 0, G.TICKS); g = G(clock, 7, "Song - Close Quarters")
    assert G.TICKS % 4 == 0 and abs(clock.n / kit.FPS - G.TICKS * beat) < .05
    seen = [g.draw(clock.beat(i), i) for i in np.linspace(0, clock.n - 1, 14).astype(int)]
    for a in seen: assert a.dtype == np.uint8 and a.shape == (G.H, G.W, 3) and G.H * 9 == G.W * 16
    for a, b in zip(seen, seen[1:]): assert (a != b).any(2).mean() > .004
    for s, b, loud in g.SFX: assert 0 <= b < G.TICKS and len(kit.blip(s)) and 0 < loud <= 1.2


def test_a_loop_that_closes_itself():
    for name in GAMES:
        G = importlib.import_module("carts." + name).Game
        if name in ("park", "hold", "trip"):
            clock = kit.Clock([k * .5 for k in range(120)], 0, G.TICKS); g = G(clock, 3, "x"); a, z = g.draw(0, 0), g.draw(clock.beat(clock.n - 1), clock.n - 1)
            assert G.FADE == 0 and (np.abs(a.astype(int) - z).max(2) > 60).mean() < .16, name


def test_a_fast_song_counts_every_second_beat():
    c = kit.Clock([k * .333 for k in range(200)], 0, 40); assert abs(c.spb - .666) < 1e-6 and c.beat(0) == 0


def test_a_long_title_takes_turns_with_the_band():
    s = "Won't Be the Same Again - Close Quarters"; assert [kit.credit(s, 27, b) for b in (0, 4)] == s.split(' - ') and kit.credit('Talk - Close Quarters', 27, 9) == 'Talk - Close Quarters'


def test_the_last_frames_are_kept():
    assert "'-shortest'" not in (REPO / "studio" / "carts_video.py").read_text(encoding="utf-8")      # the sound ends a hair early, and it cut up to 4 frames off the loop


def test_wired_and_paused():
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8"); assert "VISUAL['carts'] = 'carts_video.py'; WHOLE |= {'carts'}" in src and "'carts': 60" in src and "carts='play'" in src
    t = [x for x in yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))["targets"] if x["style"] == "carts"]; assert len(t) == 1 and t[0]["campaign"] == "retro_arcade"
    words = "".join(p.read_text(encoding="utf-8") for p in (REPO / "studio" / "carts").glob("*.py")).lower()
    for name in [""] + ["-" + g for g in GAMES]:
        cap = (REPO / "campaigns" / "retro_arcade" / "captions" / ("carts%s.txt" % name)).read_text(encoding="utf-8"); assert len([b for b in cap.split("---") if b.strip()]) >= 4 and "{name}" in cap; words += cap.lower()
    assert not re.search(r"nintendo|sega\b|atari|playdate|simcity|tetris|mario\b|sonic\b|game ?boy|tag a|comment \"|like if", words)
