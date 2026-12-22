"""The two band formats of 2026-12-21: `receipt` (the Loose Change) and `bandtake` (close__quarters)."""
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
STUDIO = ROOT / "studio"
BAIT = re.compile(r"\b(follow|tag|share|save|comment|like and|link in bio|dm us)\b", re.I)


def _rd(*p):
    return ROOT.joinpath(*p).read_text(encoding="utf-8")


def _mod(name, monkeypatch):
    monkeypatch.syspath_prepend(str(STUDIO))
    spec = importlib.util.spec_from_file_location(name, STUDIO / (name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


MOMENTS = {m["id"]: m for m in json.loads(_rd("studio", "punchlines.json"))["moments"]}


def test_receipts_fit_the_roll_and_ask_for_nothing(monkeypatch):
    R = _mod("receipts", monkeypatch)
    assert len(R.RECEIPTS) >= 25 and set(R.RECEIPTS) <= set(MOMENTS)
    assert len({MOMENTS[i]["slug"] for i in R.RECEIPTS}) >= 10
    for mid, versions in R.RECEIPTS.items():
        for items in versions:
            assert 3 <= len(items) <= 4, mid
            for what, how in items:
                assert len(what) <= R.WHAT and len(how) <= R.HOW and len(what) + len(how) < R.WIDE, (mid, what)
                assert what == what.lower() and not BAIT.search(what) and "close quarters" not in what, (mid, what)


def test_the_line_lands_on_its_measured_attack(monkeypatch):
    V = _mod("receipt_video", monkeypatch)
    for mid, versions in V.R.RECEIPTS.items():
        m = MOMENTS[mid]
        words = m["line"].split()
        sung = [(w, m["hit"] + (m["t_end"] - m["hit"]) * i / len(words)) for i, w in enumerate(words)]
        p = V.plan(m, versions[0], [m["hit"] - 0.5, m["hit"]], sung)
        rows = p["rows"]
        assert p["t0"] >= 0 and abs(p["t0"] + p["hit"] - m["hit"]) < 0.002, mid
        assert [r["t"] for r in rows] == sorted(r["t"] for r in rows), mid
        assert next(r for r in rows if r["k"] == "big")["t"] == p["hit"]
        assert rows[0]["t"] < 0 and sum(r["k"] == "item" and r["t"] < 0 for r in rows) == 2      # frame 0 is already a receipt
        assert p["dur"] <= 14, (mid, p["dur"])


def test_a_skit_reacts_by_two_seconds_and_answers_on_the_line(monkeypatch):
    V = _mod("skit_video", monkeypatch)
    page = _rd("studio", "animkit", "skills", "sims", "skit.html")
    for mid, scripts in V.S.SKITS.items():
        m = MOMENTS[mid]
        for sk in scripts:
            for cam, text, by, red, blue, *more in sk["before"] + sk["after"]:
                assert (cam == "prop") == any("prop" in x for x in more) and all(x["prop"].split(":")[0] in V.S.PROPS for x in more if "prop" in x), mid
                assert cam in ("red", "blue", "two", "prop") and by in ("red", "blue") and {red, blue} <= set(V.S.ACTS)
                assert len(text) <= 26 and text == text.lower() and not BAIT.search(text), text
            p = V.plan(m, sk, [m["hit"] - 0.5 * k for k in range(28, -1, -1)])
            assert p["shots"][0]["t0"] == 0 and p["shots"][1]["cam"] != p["shots"][0]["cam"] and p["shots"][1]["t0"] <= 2.3, mid
            assert abs(p["t0"] + p["hit"] - m["hit"]) < 0.002 and p["dur"] <= 14.5
    assert all("'%s'" % a in page or " %s: '" % a in page for a in V.S.ACTS) and all("k === '%s'" % k in page for k in V.S.PROPS)
    assert len(V.S.SKITS) >= 14                                                   # one a night has to last two weeks before a joke comes back


def test_the_show_is_always_the_last_place(monkeypatch):
    import random
    B = _mod("bandtake_video", monkeypatch)
    for s in range(30):
        r = B.route(5 + s % 2, "subway", random.Random(s))
        assert r[0] == "subway" and r[-1] == "stage" and len(set(r)) == len(r) == 5 + s % 2


def test_wired_and_paused():
    n = _rd("studio", "nightly.py")
    for name in ("WHOLE", "SUBJECT", "OWN_CREDIT", "OWN_SOUND"):
        line = re.search(r"^%s = \{[^\n]*" % name, n, re.M).group(0)
        assert all("'%s'" % x in line for x in ("receipt", "bandtake", "skit")), name
    assert "'bandtake'" in re.search(r"^NEEDS_WORDS = [^\n]*", n, re.M).group(0)
    yaml = pytest.importorskip("yaml")
    ts = {t["style"]: t for t in yaml.safe_load(_rd("studio", "nightly.yaml"))["targets"] if t["style"] in ("receipt", "bandtake", "skit")}
    assert ts["receipt"]["campaign"] == "nick_studio" and ts["bandtake"]["campaign"] == "cq_band"
    for t in ts.values():
        if t.get("paused"):
            assert t["style"] not in (yaml.safe_load(_rd("campaigns", t["campaign"], "config.yaml"))["selection"].get("style_quota") or {})
    assert "|bandtake|receipt|skit)" in _rd(".github", "workflows", "studio.yml")
    for f in ("campaigns/nick_studio/captions/receipt.txt", "campaigns/nick_studio/captions/skit.txt", "campaigns/cq_band/captions/bandtake.txt"):
        blocks = _rd(*f.split("/")).split("\n---\n")
        assert len(blocks) >= 8 and all("{name}" in b and not BAIT.search(b) for b in blocks)


def test_the_skit_page_splices(monkeypatch):
    monkeypatch.syspath_prepend(str(STUDIO / "animkit" / "skills" / "sims"))
    import build_skit
    page = build_skit.page()
    for n in ("build_skit", "build_bandtake"): sys.modules.pop(n, None)
    assert "/*__" not in page and page.count("function dance(") == 1 and page.count("function playing(") == 1


def test_the_bands_take_is_in_its_own_look(monkeypatch):
    """No blox people (what.if.town's), no trip pass or game boxes (psychedelic.station's); the splice still finds its parts."""
    monkeypatch.syspath_prepend(str(STUDIO / "animkit" / "skills" / "sims"))
    import build_bandtake
    page = build_bandtake.page()
    sys.modules.pop("build_bandtake", None)
    own = _rd("studio", "animkit", "skills", "sims", "bandtake.html")
    assert "/*__TAKE" not in page and page.count("function camAt(") == 1 and "uKal" not in page and "notice(SPEC" not in page
    assert "makeSim(" in page and "avatar(" not in own
