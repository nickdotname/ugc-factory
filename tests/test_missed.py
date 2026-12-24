"""studio/missed_video.py (@8bit.tests, style `missed`): the treat is where the plan says, it can be followed, and the wiring."""
import re, sys
from pathlib import Path
import pytest, yaml

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
BAIT = re.compile(r"\b(comment|tag|follow|link in bio|save|like|share|send)\b|%", re.I)


def MV():
    for m in ("numpy", "cv2", "scipy", "soundfile", "librosa"): pytest.importorskip(m)
    sys.argv = ["missed"]
    import missed_video
    return missed_video


def test_lengths_and_games():
    M = MV()
    for bpm in (90, 110, 122, 142, 162):
        g = 60 / bpm; b = M.beats(g); tot = b[0] + 4 * b[1] + sum(b[2:]); assert 25 <= tot * g <= 35.5 and tot % 4 == 0, bpm
        for n in (3, 4, 5):
            mv, s = M.game(n, g, b[1], n); ends = [e for _a, e, _m, _l in mv]
            assert all(sorted(m) == sorted(m.values()) for _a, _e, m, _l in mv)       # a swap: nothing appears or goes missing
            assert ends[-1] == 4 * b[1] and all(e % 1 in (0, .5) for e in ends) and M.where(mv, s) != s
            quick = [min((e - a) * g for a, e, _m, l in mv if l == k) for k in (1, 2, 3, 4)]; assert quick[0] > quick[1] >= quick[2] >= quick[3] >= .24


@pytest.mark.parametrize("count", ["3", "4", "5"])
def test_the_treat_can_be_followed_to_the_answer(count):
    """Follow the container by eye: from one frame to the next, whichever one is nearest to where it was heading. That must end on the answer."""
    M = MV(); import numpy as np
    for seed in (5, 6, 7, 8):
        M.K.FORCED.update(count=count, miss="stage")
        try: v = M.Video(str(REPO / "studio" / "songs" / "talk"), seed, 60.)
        finally: M.K.FORCED.clear()
        now = np.array(v.places(0)[v.start][:2], float); was = now.copy()
        for f in range(int(v.R * v.g * M.FPS)):
            pts = np.array([p[:2] for p in v.places(f / M.FPS / v.g).values()], float); d = np.hypot(*(pts - pts[:, None]).transpose(2, 0, 1)); assert d[d > 0].min() > 15, (seed, f)      # no two in one spot
            nxt = pts[np.argmin(np.hypot(*(pts - (2 * now - was)).T))]; was, now = now, nxt
        assert abs(now[0] - v.xs[v.answer]) < 1 and v.plan()["answer"] == v.answer + 1
        assert v.Q <= v.R and v.places(v.Q)[v.start][0] == v.xs[v.answer]
        a, b = v.small(int((v.Q + 1) * v.g * M.FPS)), v.small(int((v.R - 1) * v.g * M.FPS)); assert np.abs(a[320:400] - b[320:400]).mean() < 1      # the numbers hold still
        assert v.miss == "stage" and v.S < v.a0 < v.a1 < v.Q                          # they come and go during the game


def test_wired_paused_and_no_bait():
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8"); assert "VISUAL['missed'] = 'missed_video.py'" in src and "missed='act'" in src
    t = [x for x in yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))["targets"] if x["style"] == "missed"]; assert len(t) == 1 and t[0]["campaign"] == "pixel_tests"
    blocks = [b.strip() for b in (REPO / "campaigns/pixel_tests/captions/missed.txt").read_text(encoding="utf-8").split("---") if b.strip()]
    assert len(blocks) >= 6 and all("🎧 {name}" in b for b in blocks) and not any(BAIT.search(b.splitlines()[0]) for b in blocks)
    M = MV(); assert not any(BAIT.search(w) for d in (M.ACTS, M.CHANGES) for r in d.values() for w in r) and all(len(w) * 24 < 275 for w in M.TREATS.values())
