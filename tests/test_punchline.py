"""The song as the punchline (2026-12-21): studio/punchlines.json (the moments and their setups), the renderer
studio/punchline_video.py and its wiring. The data tests need no numpy (CI); the render and sync tests skip without it."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
STUDIO = REPO / "studio"
PAGES = {"her": "notes_her", "him": "notes_him", "date": "notes_date", "college": "notes_college"}
INSTRUMENTAL = {"recess-rewind", "passage-waiting", "epilogue-dismissal"}
BAIT = re.compile(r"\b(comment|tag a|tag your|tag someone|like this|like if|double tap|save this|share this|send this|follow|link in bio|stream|"
                  r"subscribe|drop a|let me know|who else|tell me)\b", re.I)
EXPLICIT = re.compile(r"\b(fuck\w*|shit\w*|bitch\w*|ass|pussy|dick|hoes?|whores?|naked|laid|condom|sex|high|smok\w*|bowl|pills?|drugs?|"
                      r"eighth|bong|weed|hazy|dilated|cracked|suck\w*)\b", re.I)
LEAD = 0.04                                         # studio/sync_check.py LEAD: lines.json times are shown this much early


def _json(*p):
    with open(os.path.join(REPO, *p), encoding="utf-8") as f:
        return json.load(f)


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding="utf-8") as f:
        return f.read()


DATA = _json("studio", "punchlines.json")
MOMENTS = DATA["moments"]


def _words(slug):
    return [(w, t) for _, ws in _json("studio", "songs", slug, "lines.json") for w, t in ws]


def test_every_moment_is_well_formed():
    ids = [m["id"] for m in MOMENTS]
    assert len(ids) == len(set(ids)) and len(ids) >= 30
    per = {}
    for m in MOMENTS:
        assert m["slug"] not in INSTRUMENTAL and (STUDIO / "songs" / m["slug"] / "lines.json").exists()
        per[m["slug"]] = per.get(m["slug"], 0) + 1
        assert m["id"].startswith(m["slug"] + ".")
        t0, t1 = m["window"]
        assert t0 < m["hit"] < m["t_end"] < t1 and 0 <= t0
        assert 4.5 <= t1 - t0 <= 13.0, m["id"]                        # 2-3 s of setup, the line, 1.5 s after it
        assert m["t_end"] - m["t"] <= 8.0, m["id"]
        assert isinstance(m["explicit"], bool) and m["note"].strip()
        assert set(m["setups"]) <= set(PAGES) and len(m["setups"]) >= 2, m["id"]
        assert all(1 <= len(v) <= 4 for v in m["setups"].values())
        assert 1.0 <= float(m.get("min_cue", 2.2)) <= 4.0
    assert set(per) == {p.name for p in (STUDIO / "songs").iterdir() if (p / "lines.json").exists()} - INSTRUMENTAL
    assert all(2 <= n <= 4 for n in per.values()), per
    for page in PAGES:                                                # every page has lines from most of the album
        assert len({m["slug"] for m in MOMENTS if page in m["setups"]}) >= 8, page


def test_the_line_is_exactly_what_is_sung_then():
    for m in MOMENTS:
        sung = [w for w, t in _words(m["slug"]) if m["t"] - 0.001 <= t < m["t_end"] - 0.001]
        assert " ".join(sung) == m["line"], (m["id"], sung)
        first = next(t for w, t in _words(m["slug"]) if abs(t - m["t"]) < 0.001)
        assert abs(m["hit"] - (first + LEAD)) <= 0.1, m["id"]          # the measured attack is the word's own


def test_explicit_audio_is_marked():
    for m in MOMENTS:
        heard = " ".join(w for w, t in _words(m["slug"]) if m["hit"] - 4.0 <= t < m["window"][1])
        if EXPLICIT.search(heard):
            assert m["explicit"], (m["id"], EXPLICIT.search(heard).group(0))


def test_only_lines_that_measure_in_sync():
    for m in MOMENTS:
        s = m["sync"]
        assert s["median_ms"] <= 60 and abs(s["first_word_ms"]) <= 100, m["id"]
        conf = _json("studio", "songs", m["slug"], "song.json").get("line_conf") or []
        assert all(conf[k] >= 0.5 for k in s["lines"] if k < len(conf)), m["id"]


def test_setups_ask_for_nothing_and_name_no_band_or_song():
    titles = {s: _json("studio", "songs", s, "song.json")["title"].lower().replace("prologue: ", "") for s in {m["slug"] for m in MOMENTS}}
    long_titles = [t for t in titles.values() if " " in t]
    for m in MOMENTS:
        for page, setups in m["setups"].items():
            for s in setups:
                low = s.lower()
                assert s.strip() and len(s) <= 120 and s == s.lower(), (m["id"], s)
                assert len(s.split()) <= 9, (m["id"], s)                 # read by the time the line lands (2-3 s in)
                assert not BAIT.search(s), (m["id"], s)
                assert not re.search(r"close quarters|education|\bcq\b|@", low), (m["id"], s)
                assert not re.search(r"\b%s\b" % re.escape(titles[m["slug"]]), low), (m["id"], s)
                assert not any(t in low for t in long_titles), (m["id"], s)
                if page == "him":
                    assert "?" not in s, s                            # grip.tape.thoughts puts no questions to the viewer


def test_wired_and_live():
    n = _rd("studio", "nightly.py")
    assert "PUNCH = {'punch_her': 'her', 'punch_him': 'him', 'punch_date': 'date', 'punch_college': 'college'}" in n
    for name in ("OWN_CREDIT", "OWN_SOUND"):
        line = re.search(r"^%s = \{[^\n]*" % name, n, re.M).group(0)
        assert all("'punch_%s'" % p in line for p in PAGES), name
    for p in PAGES:
        assert (STUDIO / ("punch_%s_video.py" % p)).exists()
    yaml = pytest.importorskip("yaml")
    ts = [t for t in yaml.safe_load(_rd("studio", "nightly.yaml"))["targets"] if str(t.get("style", "")).startswith("punch_")]
    assert {(t["campaign"], t["style"]) for t in ts} == {(c, "punch_" + p) for p, c in PAGES.items()}
    assert not any(t.get("paused") for t in ts)                       # live 2026-12-21 (Dylan saw the samples: "these are all great")
    assert "notes_app" not in {t["campaign"] for t in ts}             # moth.ate.my.notes is restricted
    assert all("'punch_%s': ['moment'" % p in _rd("scripts", "dash_data.py") for p in PAGES)
    assert all('"punch_%s"' % p in _rd("src", "cli.py") for p in PAGES)


def test_captions_are_a_credit_and_real_hashtags():
    from src.descriptions import load_bank
    from src.platforms import Service
    for p, camp in PAGES.items():
        path = REPO / "campaigns" / camp / "captions" / ("punch_%s.txt" % p)
        bank = load_bank(path.read_text(encoding="utf-8"), Service.INSTAGRAM, source=str(path))
        assert len(bank) >= 5
        for d in bank:
            assert "\n" not in d.body and d.body.startswith("\U0001F3A7 {name} \u2013 @close__quarters #")
            assert 3 <= len(re.findall(r"(?<![\w#])#\w+", d.body)) <= 4 and not BAIT.search(d.body)


def _mod():
    pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("PIL")
    sys.path.insert(0, str(STUDIO)); sys.path.insert(0, str(STUDIO / "mathviz"))
    import punchline_video
    return punchline_video


def test_kind_and_cue():
    P = _mod()
    assert P.kind_of("pov: you worked a double") == "pov"
    assert P.kind_of("my parents: why are you broke\nme:") == "reply"
    assert P.kind_of("reasons i cancelled plans:\n1. tired\n2. broke\n3.") == "list"
    assert P.kind_of("me walking into my 9am at 9:40") == "me"
    assert P.kind_of("it ended before it even had a name") == "statement"
    m = dict(hit=50.0, min_cue=3.3)
    assert P.cue_for("one two", m) == 3.3 and P.cue_for("one two", dict(hit=50.0)) == 1.8
    assert P.cue_for(" ".join(["w"] * 30), dict(hit=50.0)) == 3.0 and P.cue_for("a b", dict(hit=1.5)) == 1.5


@pytest.mark.parametrize("page", sorted(PAGES))
def test_a_sheet_renders_for_every_page(page, tmp_path):
    _mod()
    out = tmp_path / "s.png"
    r = subprocess.run([sys.executable, str(STUDIO / ("punch_%s_video.py" % page)), str(STUDIO / "songs" / "talk"), "11", str(out), "--frames", "5,200"],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0 and out.exists(), r.stderr[-800:]
    assert "Close Quarters" not in r.stdout.split("'line'")[0]
