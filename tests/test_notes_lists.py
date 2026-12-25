"""The notes pages' role lists (2026-12-21): the banks carry them, nightly gives them a share, and the card sets them
flush left inside the safe band. No numpy for the bank and nightly halves (CI)."""
from __future__ import annotations

import random
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
BANKS = {"date": "d", "college": "c", "her": "h", "him": "m"}
LIST = re.compile(r"\A[^\n]+\n\n(?:[^\n]+\n){2,}[^\n]+\Z")
BAIT = re.compile(r"\b(comment|tag (a|your|someone)|like (this|if)|follow|share this|send this|save this|link in bio|which one are you)\b", re.I)


def blocks(name):
    return [b.strip("\n") for b in (REPO / "studio" / "notes" / (name + ".txt")).read_text(encoding="utf-8").split("\n---\n")[1:]]


def test_banks_have_lists_no_repeats_and_no_bait():
    seen = {}
    for name in list(BANKS) + ["lines"]:
        for b in blocks(name):
            if not b.strip(): continue
            assert not BAIT.search(b), b
            key = " ".join(re.findall(r"[a-z0-9']+", b.lower()))
            assert key not in seen, (name, seen.get(key), b); seen[key] = name
    # 2026-12-24: the role lists are retired with the rest of the joke lines
    assert not any("?" in b.replace('?"', "") for b in blocks("him")[-40:])           # no questions put to the viewer


def test_every_line_has_a_throwaway_caption_and_reads_like_a_text():
    import json
    caps = json.loads((REPO / "studio" / "notes" / "captions.json").read_text(encoding="utf-8"))
    for name, pre in dict(BANKS, lines="n").items():
        ids = ["%s%03d" % (pre, k + 1) for k, b in enumerate(blocks(name)) if b.strip()]
        assert len(ids) >= 30 and all(caps.get(i) and len(caps[i]) <= 60 for i in ids), name
        assert not any(b.rstrip().endswith(".") or b[:1].isupper() for b in blocks(name) if b.strip()), name


def test_nightly_still_picks_a_fresh_line():
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8")
    ns = {"re": re, "os": __import__("os"), "HERE": str(REPO / "studio"), "BANKED": {"notes_date": ("date.txt", "d")}}
    a = src.index("def fresh_line("); exec(src[a:src.index("def punch_moments(", a)], ns)
    ids = ["d%03d" % (k + 1) for k, b in enumerate(blocks("date")) if b.strip()]
    assert ns["fresh_line"]("notes_date", ids[:-1], random.Random(1)) == ids[-1]
    assert ns["fresh_line"]("notes_date", [], random.Random(2)) in ids


@pytest.mark.parametrize("name", sorted(BANKS))
def test_lists_fit_the_card(name):
    pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("PIL")
    import text_video as T
    for b in blocks(name):
        if not LIST.search(b): continue
        assert T.roster(b) and T.kind_of(b) == "list"
        for face in T.FACES:
            v = object.__new__(T.Video); v.text, v.face, v.roster, v.written = b, face, T.roster(b), True
            v.head, v.tail, v.gap = T.beats(b)
            f, rows, ys, size = v.layout()
            assert size >= 48 and ys[0] - size > T.SAFE_Y[0] - 40 and ys[-1] <= T.SAFE_Y[1], (b, size, ys[-1])
            for r in rows:
                w = f.getlength(r) + f.getlength(getattr(r, "lead", ""))
                assert w <= T.SAFE_X[1] - T.SAFE_X[0] + 2, r
