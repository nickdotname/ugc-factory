"""studio/follow_video.py (@8bit.tests, style `follow`): the one can be followed to the answer; and oddone's `choir`."""
import math, re, sys
from pathlib import Path
import pytest, yaml

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
BAIT = re.compile(r"\b(comment|tag|follow|link in bio|save|like|share|send)\b|%", re.I)
SONG = str(REPO / "studio" / "songs" / "talk")


def mod(name):
    for m in ("numpy", "cv2", "scipy", "soundfile", "librosa"): pytest.importorskip(m)
    sys.argv = [name]; return pytest.importorskip(name)


@pytest.mark.parametrize("bpm", [90, 110, 122, 142, 157])
def test_the_one_can_be_followed_to_the_answer(bpm):
    """By eye: from frame to frame, whichever creature is nearest to where the one was heading. It must end on the answer."""
    F = mod("follow_video"); g = 60 / bpm; g *= 2 if g < .4 else 1; v = F.Video.__new__(F.Video); grid = sorted(F.at(p) for p in F.shapes()["grid"])
    for seed in range(4):
        v.steps = F.dance(g, seed); assert v.steps, (bpm, seed); assert v.steps[0][0] == 0 and v.steps[-1][1] == F.DANCE and all(a[1] == b[0] and a[3] == b[2] for a, b in zip(v.steps, v.steps[1:]))
        assert sorted(v.steps[0][2]) == grid == sorted(v.steps[-1][3])                 # all twelve, on the numbered places
        now = was = v.spots(F.INTRO)[0]
        for f in range(int(F.INTRO * g * 30), int((F.INTRO + F.DANCE) * g * 30) + 2):
            S = v.spots(f / 30 / g); assert min(F.apart(a[0] - b[0], a[1] - b[1]) for i, a in enumerate(S) for b in S[:i]) > .95 * F.NEAR; aim = (2 * now[0] - was[0], 2 * now[1] - was[1]); was, now = now, min(S, key=lambda p: math.dist(p, aim))
        assert math.dist(now, v.steps[-1][3][0]) < 1


def test_the_crowd_is_one_picture_and_no_answer_is_given():
    F = mod("follow_video"); gl = pytest.importorskip("moderngl")
    import gl as G
    if not G.available(): pytest.skip("no EGL here")
    import numpy as np
    F.K.FORCED.update(thing="disco", cast="hippo", room="butter")
    try: v = F.Video(SONG, 5, 60.)
    finally: F.K.FORCED.clear()
    assert 18 <= v.T <= 35 and v.plan()["answer"] == v.answer + 1 and math.dist(v.grid[v.answer], v.spots(F.INTRO + F.DANCE)[0]) < 1
    f = lambda b: v.frame(int(b * v.g * F.FPS)).astype(float); b = F.INTRO + F.DANCE + 2; a = f(b); v.steps = [(p, q, [x[k] for k in (1, 0, *range(2, 12))], [y[k] for k in (1, 0, *range(2, 12))], w) for p, q, x, y, w in v.steps]
    assert np.abs(f(b) - a).max() == 0 and np.abs(f(F.INTRO + F.DANCE + F.ASK + 5) - a).max() > 0      # another one as "the one": the same picture
    assert not any(BAIT.search(t[0]) for t in F.THINGS.values())


@pytest.mark.parametrize("slip", ["shut", "late", "part"])
def test_choir_has_exactly_one_wrong_mouth(slip):
    O = mod("oddone_video"); O.K.FORCED.update(kind="choir", slip=slip, palette="neon")
    try: v = O.Video(SONG, 4, 52., 66.)
    finally: O.K.FORCED.clear()
    assert v.sung and v.slip == slip and len(v.tune) > 15
    M = {(r, c): [v.mouth(r, c, i) > 0 for i in range(v.n)] for r in range(O.ROWS) for c in range(O.COLS)}; opens = {k: sum(b and not a for a, b in zip([False] + m, m)) for k, m in M.items()}
    if slip == "shut": assert [k for k, n in opens.items() if n == 0] == [v.odd] and min(n for k, n in opens.items() if k != v.odd) >= 5
    elif slip == "late": assert len({tuple(m) for k, m in M.items() if k != v.odd}) == 1 and M[v.odd] == [M[0, 0][(i - v.lag) % v.n] for i in range(v.n)] != M[0, 0]
    else:
        blue = {k: m for k, m in M.items() if v.col[k[0]][k[1]] == O.CHOIR[1]}; assert v.odd in blue and len({tuple(m) for k, m in blue.items() if k != v.odd}) == 1
        y = next(m for k, m in M.items() if v.col[k[0]][k[1]] == O.CHOIR[0]); x = next(m for k, m in blue.items() if k != v.odd); assert M[v.odd] == y != x and sum(p != q for p, q in zip(x, y)) > .2 * v.n
    assert (v.small(0)[O.GY:] == v.small(v.n)[O.GY:])[: O.ROWS * O.CELL].mean() > .97 and all((len(t) * 6 - 1) * 3 <= O.LW and not BAIT.search(t) for t in v.claim)
    assert O.KINDS.count("choir") == 0      # off the menu until the dice ask for it


def test_wired_and_no_bait():
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8"); assert "VISUAL['follow'] = 'follow_video.py'" in src and "follow='thing'" in src
    T = yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))["targets"]; t = [x for x in T if x["style"] == "follow"]; assert len(t) == 1 and t[0]["campaign"] == "pixel_tests"
    assert "choir" in next(x for x in T if x["style"] == "oddone")["dice"]["kind"]
    blocks = [b.strip() for b in (REPO / "campaigns/pixel_tests/captions/follow.txt").read_text(encoding="utf-8").split("---") if b.strip()]
    assert len(blocks) >= 6 and all("🎧 {name}" in b for b in blocks) and not any(BAIT.search(b.splitlines()[0]) for b in blocks)
