"""fourier.reveal's long format (studio/reveal_video.py knob `length`, 2026-12-19): the 30-45 s doubling ladder, the
60-day subject rule and the class rotation in studio/nightly.py, the caption bank written for it."""
import json, re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio|guess in)\b", re.I)


def test_shapes_hold_two_classes_and_enough_subjects_for_sixty_days():
    d = json.loads((REPO / "studio" / "reveal" / "shapes.json").read_text())
    live = {n: v["kind"] for n, v in d["shapes"].items() if n not in d["drop"]}
    assert set(live.values()) == {"country", "state"}
    assert len(live) >= 2 * 60                                   # two a night, none twice in 60 days
    assert all(len(v["pts"]) >= 6 for v in d["shapes"].values())


def test_caption_bank_for_long_videos():
    text = (REPO / "campaigns" / "circle_atlas" / "captions" / "reveal-long.txt").read_text()
    blocks = [b.strip() for b in text.split("\n---\n") if b.strip()]
    assert len(blocks) >= 15 and len({b.splitlines()[0] for b in blocks}) == len(blocks)
    for b in blocks:
        first, second = b.splitlines()
        assert second.startswith("🎧 {name} – @close__quarters #") and not BAIT.search(first), b
    from src.cli import BANK_KNOBS
    assert "length" in BANK_KNOBS                                # a long clip takes its caption from reveal-long.txt


def test_nightly_target_and_whole():
    yaml = pytest.importorskip("yaml")
    cfg = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text())
    t = [x for x in cfg["targets"] if x.get("style") == "reveal"]
    assert len(t) == 1 and t[0]["campaign"] == "circle_atlas"
    assert t[0]["join"] == 45 and t[0]["per_night"] == 1         # 2026-12-19: join 24 -> 45 (a long video is 30-45 s)
    src = (REPO / "studio" / "nightly.py").read_text()
    assert re.search(r"^WHOLE = \{[^\n]*'reveal'", src, re.M)    # never tightened to 6-20 s: the renderer times itself


@pytest.fixture(scope="module")
def N():
    pytest.importorskip("numpy"); pytest.importorskip("yaml")
    sys.path.insert(0, str(REPO / "tests"))
    return pytest.importorskip("test_nightly").N


def test_no_subject_twice_in_sixty_days(N):
    es = [dict(date="2026-10-10", style="reveal", knobs=dict(country="Chile")),
          dict(date="2026-10-21", style="reveal", knobs=dict(country="Peru")),
          dict(date="2026-12-18", style="morph", knobs=dict(country="Italy")),
          dict(date="2026-12-18", style="reveal", knobs=dict(country="Iran"))]
    assert N["REPEAT_DAYS"]["reveal"] == 60
    assert N["shown_within"](es, "reveal", "country", "2026-12-19", 60) == ["Peru", "Iran"]


def test_classes_take_turns(N):
    kinds = N["reveal_shapes"]()
    assert kinds["Texas"] == "state" and kinds["Peru"] == "country" and "Iceland" not in kinds
    opts = ["Peru", "Chad", "Texas", "Ohio"]
    assert N["same_kind"](kinds, opts, ["Peru"]) == ["Chad"]                    # a country last: the next is a state
    assert N["same_kind"](kinds, opts, ["Peru", "Texas"]) == ["Ohio"]
    assert N["same_kind"](kinds, opts, ["Texas", "Ohio", "Peru"]) == []         # no state left: countries stay open
    assert N["same_kind"](kinds, opts, []) == []


@pytest.fixture(scope="module")
def RV():
    for m in ("numpy", "cv2", "librosa", "soundfile", "PIL"): pytest.importorskip(m)
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    return pytest.importorskip("reveal_video")


def test_long_plan_fills_on_a_downbeat(RV):
    import numpy as np
    spb = 0.5; beats = [(b + 3, (b * spb + 0.2) * RV.FPS) for b in range(100)]          # the song's beat 3 is 0.2 s in
    n = 46 * RV.FPS; kicks = [f for b, f in beats if b % 4 == 0]
    cuts, end = RV.long_plan(beats, kicks, np.ones(n), n)
    by_frame = {int(round(f)): b for b, f in beats}
    assert len(cuts) == len(RV.LADDER) + 1 == 10 and cuts[0] == 0 and cuts == sorted(set(cuts))
    assert by_frame[cuts[-1]] % 4 == 0                                               # the fill is on a downbeat
    assert all(c in by_frame for c in cuts[1:])                                      # every stage starts on a beat
    assert 30 * RV.FPS <= end <= 45 * RV.FPS
    assert abs((end - cuts[-1]) / RV.FPS - (RV.Video.FLOOD + RV.HOLD + 0.3)) < 0.05  # the filled shape is held ~2.5 s
    assert RV.long_plan(beats[:40], kicks, np.ones(n), 20 * RV.FPS) is None          # 20 s of song: no long video
    assert RV.LADDER == [1, 2, 4, 8, 16, 32, 64, 128, 256]


def test_long_video_on_a_real_song(RV):
    def make(**kn):
        RV.K.FORCED.update(kn)
        try: return RV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 40.0, 60.0)
        finally: RV.K.FORCED.clear()
    v = make(length="long", country="Paraguay")
    assert v.length == "long" and [s[2] for s in v.stages] == RV.LADDER and 30 * RV.FPS <= v.n <= 45 * RV.FPS
    errs = [v.err[N] for N in RV.LADDER]
    assert errs == sorted(errs, reverse=True) and errs[-1] < 0.1 and v.promise in RV.LADDER   # the readout only falls
    assert v.credit == "" and v.song_line == "Talk — Close Quarters" and v.series >= 1
    a, b = v.draw(0), make(length="long", country="Paraguay").draw(0)
    assert a.shape == (RV.H, RV.W, 3) and (a == b).all()
    ghost = (abs(a[500:1300].astype(int) - v.bg.astype(int)).sum(2) > 12).mean()    # frame 0 already shows the outline
    assert ghost > 0.002
    s = make(length="short", country="Paraguay")
    assert s.length == "short" and s.n < 14 * RV.FPS and s.ladder[0] == 3 and s.credit                 # the old format, unchanged


def test_mid_is_long_without_the_ghost_or_the_tail(RV):
    RV.K.FORCED.update(length="mid", country="Italy")
    try: v = RV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 40.0, 60.0)
    finally: RV.K.FORCED.clear()
    assert v.length == "mid" and [s[2] for s in v.stages] == RV.MID_LADDER and 14 * RV.FPS <= v.n <= 22 * RV.FPS
    a = v.draw(0); lit = (abs(a[500:1300].astype(int) - v.bg.astype(int)).sum(2) > 12).mean()
    RV.K.FORCED.update(length="long", country="Italy")
    try: g = RV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 40.0, 60.0).draw(0)
    finally: RV.K.FORCED.clear()
    assert (a != g).any() and lit < (abs(g[500:1300].astype(int) - v.bg.astype(int)).sum(2) > 12).mean()       # no outline to read on frame 0
