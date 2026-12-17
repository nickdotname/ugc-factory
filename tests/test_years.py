"""studio/years_video.py (vintage.media.archive, style `years`): pre-1931 film, one year a cut, in year order."""
import re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)


@pytest.fixture(scope="module")
def YV():
    pytest.importorskip("numpy"); pytest.importorskip("cv2"); pytest.importorskip("librosa")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    return pytest.importorskip("years_video")


def test_years_in_order_and_public_domain(YV, monkeypatch):
    if len(list((REPO / "studio" / "footage" / "cache").glob("*.mp4"))) < 5: pytest.skip("no film in studio/footage/cache")
    monkeypatch.setenv("CQ_FOOTAGE_NOPULL", "1")
    YV.K.FORCED.update(tint="sepia", gate="strip", credit="persistent")
    try: v = YV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 23.0, 41.0)
    except SystemExit: pytest.skip("fewer than 5 years cached")
    finally: YV.K.FORCED.clear()
    ys = [s["year"] for s in v.segs]
    assert ys == sorted(ys) and len(set(ys)) == len(ys) and max(ys) <= 1930
    assert all(s["clip"]["theme"] == "silent" for s in v.segs)
    assert [s["f0"] for s in v.segs] == sorted(s["f0"] for s in v.segs) and v.segs[0]["f0"] == 0
    f = v.frame(v.segs[1]["f0"] + 2); assert f.shape == (YV.H, YV.W, 3)


def test_caption_bank():
    t = (REPO / "campaigns" / "vintage_archive" / "captions" / "years.txt").read_text()
    assert t.count("---") >= 2 and not BAIT.search(t)
