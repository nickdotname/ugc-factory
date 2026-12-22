"""studio/spot_video.py (zoom.into.art, style `spot`): spot the difference; every change visible and kept apart."""
import re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)


@pytest.fixture(scope="module")
def SV():
    pytest.importorskip("numpy"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    return pytest.importorskip("spot_video")


def test_changes_are_visible_and_apart(SV):
    import numpy as np, math
    rng = np.random.RandomState(1)
    cv2 = __import__("cv2"); img = np.full((400, 700, 3), 200, np.uint8)  # a busy picture: many small coloured shapes
    for _ in range(900):
        c = tuple(int(v) for v in rng.randint(0, 255, 3)); p = (int(rng.randint(700)), int(rng.randint(400)))
        if rng.rand() < 0.5: cv2.circle(img, p, int(rng.randint(3, 12)), c, -1)
        else: cv2.rectangle(img, p, (p[0] + int(rng.randint(4, 20)), p[1] + int(rng.randint(4, 20))), c, -1)
    ch, out = SV.plan_changes(img, 3, rng)
    assert len(ch) == 3
    for x, y, s, op in ch:
        d = np.abs(out[y:y + s, x:x + s].astype(float) - img[y:y + s, x:x + s].astype(float)).mean()
        assert d >= SV.MIN_CHANGE * 0.6, op                                # visible (later changes can share a patch's edge)
    for a in ch:
        for b in ch:
            if a is not b: assert math.hypot(a[0] - b[0], a[1] - b[1]) >= 2.2 * a[2] - 1
    assert len({op for *_r, op in ch}) >= 2                                # not three of the same kind


def test_renders_when_a_work_is_cached(SV, monkeypatch):
    if not any((REPO / "studio" / "art" / "cache").glob("*.jpg")): pytest.skip("no art in studio/art/cache")
    pytest.importorskip("librosa")
    monkeypatch.setenv("CQ_ART_NOPULL", "1"); monkeypatch.setattr(SV, "shown", lambda *a: set())
    SV.K.FORCED.update(count="3", frame="gilt", credit="persistent")
    try: v = SV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 23.0, 43.0)
    except SystemExit: pytest.skip("no wide work cached")
    finally: SV.K.FORCED.clear()
    f = v.frame(v.hunt_end + 8); assert f.shape == (SV.H, SV.W, 3)
    assert v.hunt_end < v.name_at <= v.n - 1.5 * SV.FPS


def test_the_answer_is_never_drawn():
    src = (REPO / "studio" / "spot_video.py").read_text()          # 2026-12-21: puzzle formats do not show the answer at the end
    assert "ring_at" not in src and "RING" not in src and "cv2.ellipse" not in src


def test_caption_bank():
    t = (REPO / "campaigns" / "museum_zoom" / "captions" / "spot.txt").read_text()
    assert t.count("---") >= 2 and not BAIT.search(t)
