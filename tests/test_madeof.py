"""zoom.into.art's `madeof` (studio/madeof_video.py, 2026-12-24): the numbers on the jars are the grains that were poured."""
import ctypes, json, os, pathlib, random, sys
import pytest

np = pytest.importorskip("numpy"); pytest.importorskip("cv2")
REPO = pathlib.Path(__file__).resolve().parent.parent; D = REPO / "studio" / "madeof"
sys.path.insert(0, str(D)); sys.path.insert(0, str(REPO / "studio"))
import colours as C
WORKS = json.loads((D / "works.json").read_text(encoding="utf-8"))["works"]


def test_enough_pictures_and_all_of_them_free():
    assert len(WORKS) >= 8 and len({w["key"] for w in WORKS}) == len(WORKS)
    for w in WORKS:
        assert w["source"].startswith("https://commons.wikimedia.org/wiki/File:") and w["licence"].startswith("Public domain")
        assert (D / "scans" / (w["key"] + ".jpg")).exists() and (D / "plates" / (w["key"] + ".jpg")).exists()
        for p in ("black", "white"): assert (D / "plates" / f"{w['room']}_{p}.jpg").exists()
        assert w["say"] and w["left"] and len(w["colours"]) == 5
        assert sorted(sum((c["of"] for c in w["colours"]), [])) == list(range(len(w["centres"])))         # every centre in one group


@pytest.mark.parametrize("w", WORKS, ids=lambda w: w["key"])
def test_shares_add_up_and_are_the_scans(w):
    _, lab = C.labels(w); pct, count = C.shares(lab, 5)
    assert sum(round(p * 10) for p in pct) == 1000 and count.sum() == lab.size > 300000
    assert pct == pytest.approx(w["shares"], abs=.11)                                                    # what the docs say
    assert all(abs(p - 100 * c / lab.size) < .1 for p, c in zip(pct, count))


def test_the_grains_poured_are_the_numbers_on_the_jars():
    """Drawn, not planned: just before the drop every grain lies in its jar, and the counts there are the labels' shares."""
    pytest.importorskip("librosa"); pytest.importorskip("soundfile")
    import madeof_video as M
    v = M.Video(str(REPO / "studio" / "songs" / "talk"), 5, 30.0, 56.0)
    v.picture(v.land - 3); n = v.landed
    assert n.sum() == v.N and list(n) == list(v.count) and not v.on.any()
    for j in range(5):
        assert abs(100 * n[j] / v.N - v.pct[j]) < .1
        assert v.heap(j, v.land / 30 - .1, n[j])[0] == pytest.approx(n[j] / v.N * M.G.FULL)                # the jar's height is the share
    v.picture(0); assert v.on.all() and not v.landed.any()
    v.picture(v.n - 12); assert v.on.all()                                                               # and all of it goes back
    assert 14 <= v.n / 30 <= 20.5


def test_every_song_gives_14_to_20_seconds():
    pytest.importorskip("soundfile"); import madeof_video as M
    for p in (REPO / "studio" / "songs").glob("*/song.json"):
        spb = 60 / json.loads(p.read_text())["tempo"]; v = M.Video.__new__(M.Video); s = v.lead(spb) * spb + v.AFTER
        assert 13.5 <= s <= 20.5, (p.parent.name, s)


def test_target_is_paused_and_wired():
    import yaml
    t = next(t for t in yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text())["targets"] if t.get("style") == "madeof")
    assert t["campaign"] == "museum_zoom" and t["paused"] is True
    src = (REPO / "studio" / "nightly.py").read_text(); assert "'madeof': 'madeof_video.py'" in src or "VISUAL['madeof']" in src
