"""nyclight's sun (studio/sunclock.py) against published New York times, its facts, and the wiring of nyclight and unmosh."""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
import sunclock as S  # noqa: E402  (standard library only)

# sunrise-sunset.org, New York, December 2026 (read 2026-12-21)
PUBLISHED = {1: ("7:00:44", "4:29:16"), 7: ("7:06:32", "4:28:26"), 14: ("7:12:15", "4:29:13"), 21: ("7:16:35", "4:31:49"),
             22: ("7:17:04", "4:32:20"), 25: ("7:18:20", "4:34:05"), 31: ("7:19:55", "4:38:25")}


def _sec(t): h, m, s = (int(x) for x in t.split(":")); return h * 3600 + m * 60 + s


def test_the_sun_matches_the_published_times():
    for day, (up, down) in PUBLISHED.items():
        d = dt.date(2026, 12, day); a, b = S.sunrise(d), S.sunset(d)
        assert abs(a.hour * 3600 + a.minute * 60 + a.second - _sec(up)) <= 30, day
        assert abs(b.hour * 3600 + b.minute * 60 + b.second - 12 * 3600 - _sec(down)) <= 30, day


def test_facts_hold_all_year():
    for k in range(366):
        day = dt.date(2026, 12, 22) + dt.timedelta(days=k); f = dict(S.facts(day)); now = S.minutes(S.sunset(day))
        assert len(f) >= 1 and "light" in f
        if "week" in f:
            n = int(f["week"].split()[0]); was = S.minutes(S.sunset(day - dt.timedelta(days=7)))
            assert now - was == (n if "later" in f["week"] else -n), day
        if "back" in f:
            n = int(f["back"].split()[0]); hour = int(re.search(r"(\d+):00", f["back"]).group(1)) + 12
            assert S.minutes(S.sunset(day + dt.timedelta(days=n))) >= hour * 60 > S.minutes(S.sunset(day + dt.timedelta(days=n - 1))), day
    assert dict(S.facts(dt.date(2026, 12, 22)))["back"] == "30 days until a 5:00 sunset"
    assert "week" not in dict(S.facts(dt.date(2027, 3, 16)))            # the clocks changed on 3-14


def test_other_cities_are_kept_out():
    import footage
    assert not footage.fits({"theme": "nyc_now", "title": "stunning aerial view of philadelphia skyline", "source": "pexels"})
    assert footage.fits({"theme": "nyc_now", "title": "manhattan bridge", "source": "pexels"})


def test_both_formats_are_wired_and_paused():
    yaml = pytest.importorskip("yaml")
    ts = {t["style"]: t for t in yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))["targets"]}
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8")
    for style, camp in (("nyclight", "nyc_daily"), ("unmosh", "glitch_archive"), ("fog_date", "notes_date"), ("fog_college", "notes_college"), ("fog_him", "notes_him")):
        assert ts[style]["campaign"] == camp and ts[style]["paused"] is True
        assert (style.startswith("fog_") or "VISUAL['%s'] = '%s_video.py'" % (style, style) in src) and (REPO / "studio" / (style + "_video.py")).exists()
        text = (REPO / "campaigns" / camp / "captions" / (style + ".txt")).read_text(encoding="utf-8")
        assert text.count("{name}") >= 5 and not re.search(r"\b(comment|follow|tag|save|share|link in bio)\b", text, re.I)


def test_four_shots_on_downbeats():
    pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("PIL"); pytest.importorskip("librosa")
    import nyclight_video as N
    c = N.cuts([1.4 * k for k in range(1, 20)], 0, 18.0)
    assert len(c) == 4 and all(b - a >= N.MIN_SHOT for a, b in c) and c[0][0] == 0
    assert all(line == line.lower() and "?" not in line for v in N.CLOSERS.values() for line in v)


def test_fog_lines_are_short_and_fit_the_glass():
    import json
    bank = json.loads((REPO / "studio" / "notes" / "fog.json").read_text(encoding="utf-8"))
    for page in ("date", "college", "him"):
        assert len(bank[page]) >= 12 and len({tuple(r) for r in bank[page]}) == len(bank[page])
        for a, b in bank[page]:
            assert len((a + " " + b).split()) <= 14 and a == a.lower() and b == b.lower() and "?" not in a + b
    pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("PIL"); pytest.importorskip("librosa")
    import fog_video as F
    F.PAGE = "him"
    for hand in F.HANDS:
        F.K.FORCED.clear(); F.K.FORCED.update(fog="him10", hand=hand)
        v = F.Video(str(REPO / "studio" / "songs" / "talk"), 3, 20.0, 32.0)
        F.K.FORCED.clear()
        assert v.size >= 120 and 2.0 <= v.done <= 3.3 and 5.0 <= v.n / F.FPS <= 9.5
        assert all(F.X0 - v.size <= g[1] <= F.X1 for g in v.glyphs)
        assert abs(v.mask(0.0) - v.mask((v.n - 1) / F.FPS)).mean() < 0.02          # the breath brings back frame 0
