"""studio/hose_video.py (rubberhose.radio, style `hose`): our own rubber-hose band, drawn in code."""
import re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)


@pytest.fixture(scope="module")
def HV():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("cv2")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    return pytest.importorskip("hose_video")


def test_frames_move_on_the_beat(HV):
    import numpy as np
    HV.K.FORCED.update(tint="sepia", stage="hills", lead="drum", credit="persistent")
    try: v = HV.Video(str(REPO / "studio" / "songs" / "talk"), 5, 23.0, 41.0)
    finally: HV.K.FORCED.clear()
    assert 10 * HV.FPS <= v.n <= 18 * HV.FPS
    a, b = v.frame(40), v.frame(48); assert a.shape == (HV.H, HV.W, 3)
    assert np.abs(a.astype(int) - b.astype(int)).mean() > 2               # something moves inside a beat
    import math; h0, sq0, _ = v.bounce(int(math.ceil(v.bf[3]))); assert h0 < 0.1 and sq0 > 0.5      # on the beat: down and squashed
    end = v.frame(v.n - HV.FADE - 2); assert end.mean() < 80                # the iris has closed on the card


def test_caption_bank():
    t = (REPO / "campaigns" / "toon_edits" / "captions" / "hose.txt").read_text()
    assert t.count("---") >= 2 and not BAIT.search(t)
