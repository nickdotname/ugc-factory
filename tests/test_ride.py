"""The text pages' ride (studio/ride_video.py, 2026-12-22): the bank, the wiring, the timing against the beat, the type."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
PAGES = {"her": "notes_her", "him": "notes_him", "date": "notes_date", "college": "notes_college"}
BANK = json.loads((REPO / "studio" / "notes" / "ride.json").read_text(encoding="utf-8"))
BAIT = re.compile(r"\b(comment|tag a|tag your|follow|share this|send this|save this|link in bio|double tap)\b", re.I)


def test_the_bank_is_whole():
    seen = set()
    things = re.search(r"^THINGS = \[(.*)\]", (REPO / "studio" / "ride" / "world.py").read_text(encoding="utf-8"), re.M).group(1)
    for page in PAGES:
        assert len(BANK[page]) >= 3
        for s in BANK[page]:
            assert set(s) == {"gauge", "values", "say", "punch"} and len(s["values"]) == len(s["say"]) + 2, s
            assert s["punch"] not in seen and not BAIT.search(json.dumps(s)); seen.add(s["punch"])
            for row in s["say"] + [s["punch"]]:
                text, _, thing = row.partition("|")
                assert len(text.split("/")) <= 3 and max(len(q.strip()) for q in text.split("/")) <= 18, row
                assert not thing or "'%s'" % thing in things, row


def test_wired_and_paused():
    yaml = pytest.importorskip("yaml")
    ts = {t["style"]: t for t in yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))["targets"] if t.get("style")}
    for page, camp in PAGES.items():
        t = ts["ride_" + page]
        assert t["campaign"] == camp and t["paused"] is True and (REPO / "studio" / ("ride_%s_video.py" % page)).exists()
        assert (REPO / "campaigns" / camp / "captions" / ("ride_%s.txt" % page)).read_text(encoding="utf-8").count("{name}") >= 4


def test_every_hit_is_on_a_beat_and_the_type_is_whole():
    pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("PIL"); pytest.importorskip("fontTools"); pytest.importorskip("moderngl")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    import knobs as K, ride_video as V
    from ride import letters as L, world as WD
    for slug in ("talk", "notta-problem", "suspended"):
        for page in PAGES:
            V.PAGE = page
            for key in V.bank(page):
                K.FORCED.clear(); K.FORCED["script"] = key
                v = V.Video(str(REPO / "studio" / "songs" / slug), 3, 30.0, 44.0); c = v.clock
                beats = [c.at(c.b0 + k) - c.t0 for k in range(120)]
                for h in v.hits + [v.crash, v.punch]: assert min(abs(h - b) for b in beats) < 1e-3
                gaps = [b - a for a, b in zip([0.0] + v.hits, v.hits)]
                assert min(gaps) >= .6 and v.end - v.punch >= 2.4 and 8 <= v.n / V.FPS <= 20, (slug, key, v.n / V.FPS)
    K.FORCED.clear()
    for page, cls in WD.PLACES.items():                                    # every letter used is in the page's font, and its triangles cover it
        text = "".join(r.partition("|")[0] for s in BANK[page] for r in s["say"] + [s["punch"]])
        for ch in set(text) - set(" /"):
            for outer, holes in L.groups(L.rings(cls.font, ch)):
                pts, tri = L.ears(outer, holes); want = L.area(outer) + sum(L.area(h) for h in holes)
                got = sum(abs(L._cross(pts[a], pts[b], pts[c])) / 2 for a, b, c in tri)
                assert abs(got / want - 1) < .04, (cls.font, ch, got / want)
