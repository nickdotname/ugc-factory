"""studio/race2_video.py (algorithm.races, style `race2`): the pi and primes races; every number on screen computed."""
import importlib, os, re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)


@pytest.fixture(scope="module")
def scenes():
    pytest.importorskip("numpy"); pytest.importorskip("librosa"); pytest.importorskip("cv2")
    os.environ.update(CQ_MATH_SONG="talk", CQ_MATH_B0="64", CQ_MATH_SEED="3", CQ_MATH_BEATS="24")
    sys.path.insert(0, str(REPO / "studio")); sys.path.insert(0, str(REPO / "studio" / "mathviz"))
    try: return importlib.import_module("pi"), importlib.import_module("primes")
    finally:
        for k in ("CQ_MATH_SONG", "CQ_MATH_B0", "CQ_MATH_SEED", "CQ_MATH_BEATS"): os.environ.pop(k, None)


def test_pi_race_is_true(scenes):
    pi, _ = scenes
    assert pi.FIRST["archimedes"] == 8 and pi.TR["polys"][8] == 1536
    assert pi.FIRST["nilakantha"] == 46 and pi.FIRST["leibniz"] is None
    assert pi.PLACE == {"archimedes": 1, "nilakantha": 2}
    assert abs(pi.FIN["nilakantha"] - pi.NILA_AT) < 1e-9 and pi.NILA_AT % 4 == 0      # lands on a bar line
    half = (pi.FIN['archimedes'] - pi.RACE0) / (pi.NILA_AT - pi.RACE0)
    assert abs(half - 0.5) < 1e-9 and pi.steps_at(pi.FIN['archimedes'] + 1e-6) == 8   # first place half way, not a beat after GO
    f = pi.frame(200); assert f.shape == (1920, 1080, 3)


def test_primes_race_is_true(scenes):
    _, pr = scenes
    assert len(pr.PRIMES) == 78
    n = {k: len(v) for k, v in pr.TR.items()}
    assert n["sieve"] < n["root"] < n["naive"] and pr.PLACE == {"sieve": 1, "root": 2}
    for nm in pr.NAMES:                                      # every method ends knowing exactly the primes
        s, _ = pr.state(nm, len(pr.TR[nm])); assert sorted(int(i) for i in (s == 2).nonzero()[0]) == pr.PRIMES
    f = pr.frame(200); assert f.shape == (1920, 1080, 3)


def test_caption_bank():
    t = (REPO / "campaigns" / "algo_races" / "captions" / "race2.txt").read_text()
    assert t.count("---") >= 2 and not BAIT.search(t)
