"""The text pages' line banks: no two lines alike, on one page or across them, and a retired line stays readable
(2026-12-22). No numpy (CI)."""
from __future__ import annotations

import itertools
import json
import re
from pathlib import Path

NOTES = Path(__file__).resolve().parent.parent / "studio" / "notes"
BANKS = {"her": "h", "him": "m", "date": "d", "college": "c", "lines": "n"}
COMMON = set("""a an the and or but so if of in on at to for from with by is are was were be been it its it's i i'm i've i'd me my you you're your he he's
him his she she's her we we're they them their that this not no do don't did didn't has have had just like one said says when what who there's there""".split())


def bank(name):
    blocks = (NOTES / (name + ".txt")).read_text(encoding="utf-8").split("\n---\n")[1:]
    return {"%s%03d" % (BANKS[name], k + 1): b.strip("\n") for k, b in enumerate(blocks) if b.strip()}


def words(text):
    return re.findall(r"[a-z0-9']+", text.lower())


def alike(a, b):
    """Shared content words over the shorter line's, and the longest run of words the two have in common."""
    a, b = (re.sub(r"(?m)^(\d+\. |- )", "", t) for t in (a, b))         # a list's numbers are not words in common
    wa, wb = words(a), words(b); ca, cb = set(wa) - COMMON, set(wb) - COMMON
    share = len(ca & cb) / max(1, min(len(ca), len(cb)))
    runs = lambda w, n: {tuple(w[k:k + n]) for k in range(len(w) - n + 1)}
    return share, bool(runs(wa, 7) & runs(wb, 7))


def test_no_two_lines_are_alike_across_the_pages():
    lines = {i: t for name in BANKS for i, t in bank(name).items()}
    bad = []
    for (i, a), (j, b) in itertools.combinations(lines.items(), 2):
        share, run = alike(a, b)
        if run or (share >= 0.65 and min(len(set(words(a)) - COMMON), len(set(words(b)) - COMMON)) >= 4):
            bad.append((i, j, round(share, 2), a, b))
    assert not bad, bad


def test_every_page_has_months_of_lines():
    for name in BANKS:
        assert len(bank(name)) >= 80, (name, len(bank(name)))


def test_a_retired_line_is_off_the_pages_and_still_readable():
    rows = [r.strip("\n").split("\n", 1) for r in (NOTES / "retired.txt").read_text(encoding="utf-8").split("\n---\n")[1:]]
    live = {i: t for name in BANKS for i, t in bank(name).items()}
    assert len(rows) == len({i for i, _ in rows}) >= 100
    for i, text in rows:
        assert i not in live and text.strip() and text.strip("\n") not in live.values(), i


def test_the_lines_do_not_repeat_the_signs_or_the_punchline_setups():
    signs = json.loads((NOTES / "signs.json").read_text(encoding="utf-8"))
    said = {" ".join(words(" ".join(p).replace("|", " "))) for v in signs.values() if isinstance(v, list) for p in v}
    said |= {" ".join(words(s)) for m in json.loads((NOTES.parent / "punchlines.json").read_text(encoding="utf-8"))["moments"]
             for v in m["setups"].values() for s in v if isinstance(s, str)}
    for name in BANKS:
        for i, t in bank(name).items():
            assert " ".join(words(t)) not in said, (i, t)
