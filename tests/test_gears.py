"""fourier.reveal's `gears` and zoom.into.art's `artstory` (2026-12-27): the drawing is what the gears would draw, the story is sourced, both wait for Dylan."""
import json, math, pathlib, sys
import pytest, yaml

REPO = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(REPO / "studio"))


def test_the_line_closes_when_it_says_and_not_before():
    np = pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("cairocffi"); pytest.importorskip("soundfile"); import gears_video as G
    for key, holes in G.GEARS.items():
        F = G.Film.__new__(G.Film); F.w = w = int(key); laps = G.laps_of(w); assert len(holes) <= 3 and laps * G.N % w == 0
        for h in holes:
            p = np.array(F.pen(2 * math.pi * np.arange(laps + 1), h)); d = np.hypot(*(p - p[:, :1])); assert d[-1] < 1e-6 and d[1:-1].min() > 5
        t = np.linspace(0, 2 * math.pi * laps, 200001); x, y = F.pen(t, holes[0]); r = np.hypot(x - G.CX, y - G.CY); tops = ((r[1:-1] > r[:-2]) & (r[1:-1] >= r[2:])).sum() + 1; assert tops == G.N // math.gcd(G.N, w)


def test_every_story_has_its_source_and_one_turn():
    for w in json.loads((REPO / "studio/artstory/works.json").read_text())["works"]:
        assert w["src"] and w["facts"] and 6 <= len(w["stops"]) <= 9 and sum(bool(s.get("turn")) for s in w["stops"]) == 1 and w["stops"][-1].get("whole")
        assert all(len(line) <= 34 for s in w["stops"] for line in s["say"].split("\n")); assert w["artist"] not in " ".join(s["say"] for s in w["stops"])      # the name comes last


def test_wired():
    T = {t.get("style"): t for t in yaml.safe_load((REPO / "studio/nightly.yaml").read_text())["targets"]}
    for style, camp in (("gears", "circle_atlas"), ("artstory", "museum_zoom")):
        assert T[style]["campaign"] == camp and T[style]["paused"] == (style == "artstory") and (style == "gears") == (style in yaml.safe_load((REPO / "campaigns" / camp / "config.yaml").read_text())["selection"]["style_quota"])    # gears live 2026-12-27 (Dylan)
        assert len((REPO / "campaigns" / camp / "captions" / (style + ".txt")).read_text().split("\n---\n")) >= 5 and yaml.safe_load((REPO / "campaigns" / camp / "keywords.yaml").read_text())[style]
        assert "VISUAL['%s'] = '%s_video.py'" % (style, style) in (REPO / "studio/nightly.py").read_text() and style in json.loads((REPO / "studio/reply_context.json").read_text())
