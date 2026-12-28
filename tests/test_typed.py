"""The text pages' typed formats (studio/typed_video.py, 2026-12-22): the bank, the wiring, and the timing against the beat."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
PAGES = {"her": "notes_her", "him": "notes_him", "date": "notes_date", "college": "notes_college"}
BANK = json.loads((REPO / "studio" / "notes" / "typed.json").read_text(encoding="utf-8"))
BAIT = re.compile(r"\b(comment|tag a|tag your|follow|share this|send this|save this|link in bio|double tap)\b", re.I)


def test_the_bank_is_whole_and_never_repeats():
    seen = set()
    for page in PAGES:
        assert len(BANK["unsent"][page]) >= 5 and len(BANK["edit"][page]) >= 4
        for s in BANK["unsent"][page]:
            assert set(s) == {"who", "them", "drafts", "sent", "reply"} and len(s["drafts"]) == 2
            assert max(map(len, s["drafts"])) <= 44 and len(s["sent"]) <= 34, s
        for s in BANK["edit"][page]:
            assert len(s["rows"]) == 5 and s["title"] != s["turn"]
            assert all(re.fullmatch(r"[^\[\]>]*\[[^\[\]>]+>[^\[\]>]*\][^\[\]>]*", r) for r in s["rows"]), s
        for s in BANK["unsent"][page] + BANK["edit"][page]:
            text = json.dumps(s); assert text not in seen and not BAIT.search(text); seen.add(text)


def test_wired_and_paused():
    yaml = pytest.importorskip("yaml")
    ts = {t["style"]: t for t in yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))["targets"] if t.get("style")}
    for form in ("unsent", "edit"):
        for page, camp in PAGES.items():
            t = ts["%s_%s" % (form, page)]; assert t["campaign"] == camp and t["per_night"] == 0      # 2026-12-24: still cards only
            assert (REPO / "studio" / ("%s_%s_video.py" % (form, page))).exists()
            assert (REPO / "campaigns" / camp / "captions" / ("%s_%s.txt" % (form, page))).read_text(encoding="utf-8").count("{name}") >= 5


@pytest.mark.parametrize("form", ["unsent", "edit"])
def test_timing_and_fit(form):
    pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("PIL")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    import knobs as K, typed_video as V
    V.FORM = form
    for slug in ("talk", "notta-problem", "suspended"):
        for page in PAGES:
            V.PAGE = page
            for key in V.bank(form, page):
                K.FORCED.clear(); K.FORCED["script"] = key
                v = V.Video(str(REPO / "studio" / "songs" / slug), 3, 30.0, 44.0); c = v.clock
                beats = [c.at(c.b0 + k) - c.t0 for k in range(80)]
                hit = v.send if form == "unsent" else v.moves[-1]["cut"]
                assert min(abs(hit - b) for b in beats) < 1e-3 and 9 <= v.n / V.FPS <= 24, (slug, key, v.n / V.FPS)
                if form == "unsent":
                    assert v.chat_state(0)[1] > 0                               # frame 0: an answer is already being typed
                    assert 474 + sum(v.tall(v.s[k], v.size()) + 30 for k in ("them", "sent", "reply")) <= 1124, key
                else:
                    assert v.cells() and v.foot <= 1450, key
                    assert v.note_state(0) == (("old", 0, False),) * 6 and all(s[0] == "new" for s in v.note_state(v.n - 1))
    K.FORCED.clear()
