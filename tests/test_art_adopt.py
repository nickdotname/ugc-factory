"""studio/art.py adopt (2026-12-08): pictures in the release that no index lists are looked up again and recorded."""
import sys
from pathlib import Path

import pytest

pytest.importorskip("numpy"); pytest.importorskip("cv2")
STUDIO = Path(__file__).resolve().parents[1] / "studio"
sys.path.insert(0, str(STUDIO))


def test_orphans_are_adopted_and_blocked_ones_are_not(monkeypatch):
    import art
    rec = {"7": dict(title="Water Lilies", artist="Claude Monet", date="1906", check="painting"),
           "8": dict(title="A Battle", artist="Someone", date="1700", check="painting"),
           "9": None}
    def fake(src, oid):
        r = rec[oid]
        return None if r is None else dict(key="%s:%s" % (src, oid), kind="painting", museum="M", licence="CC0", page="p", **r)
    monkeypatch.setattr(art, "by_id", fake)
    idx = dict(works=[dict(key="cleveland:1", asset="cleveland_1.jpg")])
    assets = {"cleveland_1.jpg": "1", "aic_7.jpg": "2", "aic_8.jpg": "3", "nga_9.jpg": "4", "notes.txt": "5"}
    added = art.adopt(idx, assets=assets, size=lambda name: (3000, 2400))
    assert [e["key"] for e in added] == ["aic:7"]                       # the battle is blocked, the unknown one skipped
    e = idx["works"][-1]
    assert e["asset"] == "aic_7.jpg" and (e["w"], e["h"]) == (3000, 2400) and e["year"] == 1906 and "check" not in e
    assert art.adopt(idx, assets=assets, size=lambda name: (1, 1)) == []  # nothing left to adopt


def test_painting_queries_ask_one_museum_for_paintings():
    import json
    q = json.loads((STUDIO / "art" / "queries.json").read_text(encoding="utf-8"))
    assert sum(1 for x in q if x.startswith("cleveland>painting:")) >= 10 and sum(1 for x in q if x.startswith("aic>")) >= 20


def test_a_spent_allowance_is_waited_out_until_it_comes_back():
    """2026-12-09: the hour's allowance was spent, and ten one-minute waits gave up 20 minutes before it returned."""
    import art
    class Refused:
        def __init__(self, **h): self.headers = h
    assert art._wait(Refused(**{'X-RateLimit-Remaining': '0', 'X-RateLimit-Reset': '2000'}), now=1000) == 1005
    assert art._wait(Refused(**{'X-RateLimit-Remaining': '0', 'X-RateLimit-Reset': '99999'}), now=1000) == 3660   # an hour at most
    assert art._wait(Refused(**{'X-RateLimit-Remaining': '0', 'X-RateLimit-Reset': '900'}), now=1000) == 5        # already back
    assert art._wait(Refused(**{'Retry-After': '30'})) == 32
    assert art._wait(Refused()) == 60                                                                             # some other refusal
