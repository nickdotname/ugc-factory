"""2026-12-22: scenes with one event to wait for (cube, glass, launch, unsort) and the corrupted photograph (bytes)."""
import json, random, sys
from pathlib import Path

import pytest
import yaml

np = pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("PIL")
REPO = Path(__file__).resolve().parents[1]; STUDIO = REPO / "studio"
for p in (STUDIO / "coverviz", STUDIO / "mathviz", STUDIO): sys.path.insert(0, str(p))


def ctx(M, tempo=122.0, secs=14.0, start=44.0):
    import ink, page
    ink.CW, ink.CH = M.CELL; n = int(secs * 30); beat = start + np.arange(n) * tempo / 1800
    z = np.zeros(n)
    return page.Ctx(R=M.GRID[0], C=M.GRID[1], title="t", n=n, fps=30, dur=secs, seed=3, kick=z, snare=z, bass=z, pulse=z, beat=beat, strength=0, t0=0.0)


@pytest.mark.parametrize("tempo", [104.72, 122.0, 142.0, 179.76])
@pytest.mark.parametrize("start", [44.0, 44.03, 43.97])
def test_every_event_lands_on_a_bar_line_with_time_left_to_see_it(tempo, start):
    import cube, glass, launch
    bars = int(15.5 // (240 / tempo)); secs = bars * 240 / tempo
    for M, when in ((cube, lambda: cube.end), (glass, lambda: glass.hits[-1]), (launch, lambda: launch.go)):
        s = ctx(M, tempo, secs, start); M.setup(s); e = when()
        assert e % 4 == 0 and s.beat[0] + 6 < e < s.beat[-1] - 4, (M.FILE, e, s.beat[0], s.beat[-1])
        assert M.count(0) != M.count(s.n - 1) and M.count(s.n - 1) in ("SOLVED", "BROKEN", "LIFTOFF")


def test_the_cube_is_a_real_scramble_and_really_gets_solved():
    import cube
    s = ctx(cube); cube.setup(s)
    assert len(cube.looks) == len(cube.moves) + 1
    assert (cube.looks[-1] == np.arange(6)).all()                                  # solved: every face one colour
    now = cube.looks[0]; assert (now != np.arange(6)).mean() > .3                  # and it was scrambled
    for k, (axis, side, way) in enumerate(cube.moves):
        now = cube.turned(now, axis, side, way)
        assert (now == cube.looks[k + 1]).all()                                    # each turn on screen is the turn that was made


def test_the_sorted_painting_uses_every_mark_once_and_ends_as_the_painting():
    import unsort
    unsort.choose("sorted_great_wave", "talk"); s = ctx(unsort); unsort.setup(s); n = unsort.GRID[0] * unsort.GRID[1]
    here = unsort.sheet.copy(); assert sorted(here) == list(range(n))
    for m, p, q in unsort.swaps: here[m], here[p] = m, q
    assert (here == np.arange(n)).all() and unsort.end % 4 == 0
    assert unsort.made(s.beat[0]) < 40 and unsort.made(unsort.end) == len(unsort.swaps) > unsort.made(unsort.end - .5)


def test_the_bytes_on_screen_are_the_bytes_that_changed():
    import bytes_video as B
    v = B.Video.__new__(B.Video); clean = B.crop("great_wave")
    import cv2
    f = bytes(cv2.imencode(".jpg", clean, [cv2.IMWRITE_JPEG_QUALITY, 88])[1]); lo = B.scan_start(f); clean = B.decode(f)
    o, old, new, im, row = B.change(bytearray(f), clean, lo, clean, len(f) * .5, random.Random(1))
    assert f[o] == old != new and new != 255 and 0 < row < B.H
    t = bytearray(f); t[o] = new
    assert sum(a != b for a, b in zip(t, f)) == 1 and (B.decode(t) == im).all()    # one byte, and an ordinary decoder draws this
    assert np.abs(B.decode(t)[:max(row - 40, 1)].astype(int) - clean[:max(row - 40, 1)]).mean() < 1.5       # above the tear nothing happened
    assert "education" not in B.PHOTOS


def test_new_looks_are_live():
    ts = yaml.safe_load((STUDIO / "nightly.yaml").read_text(encoding="utf-8"))["targets"]
    t = lambda c, s: next(x for x in ts if x["campaign"] == c and x["style"] == s)
    assert t("glitch_archive", "bytes")["paused"] is False
    import cover_video as CV
    for k in ("cube", "glass", "launch"):
        assert CV.PIECES[k][2] > 0 and k not in t("ascii_art", "cover_ascii")["retire"]["scene"]
    new = [k for k in CV.PIECES if k.startswith("sorted_")]
    assert len(new) == 18 and all(CV.PIECES[k][2] > 0 and k not in t("ascii_cinema", "cover")["retire"]["scene"] for k in new)


def test_no_studio_package_hides_a_scene_module():
    """studio/ is searched before studio/coverviz: a package there with a scene's name is what the page would import (glass, 2026-12-23)."""
    packs = {p.parent.name for p in STUDIO.glob("*/__init__.py")} | {p.stem for p in STUDIO.glob("*.py")}
    hidden = sorted(p.stem for p in (STUDIO / "coverviz").glob("*.py") if p.stem in packs)
    assert hidden == []
