import datetime as dt
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("shorts_scout", Path(__file__).parents[1] / "scripts" / "shorts_scout.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


def video(i, ch, views, length="PT20S"):
    return {"id": i, "snippet": {"title": i, "channelId": ch, "channelTitle": ch, "publishedAt": "2026-12-20T00:00:00Z"},
            "statistics": {"viewCount": str(views)}, "contentDetails": {"duration": length}}


def test_every_page_gets_its_turn_within_a_week():
    seen = {p for d in range(7) for p in S.todays(dt.date(2026, 12, 28) + dt.timedelta(days=d))}
    assert seen == set(S.NICHES) and all(len(q) == 3 for q in S.NICHES.values())


def test_the_one_that_outgrew_its_channel_leads():
    got = S.rank([video("big", "giant", 2_000_000), video("small", "tiny", 1_500_000), video("small2", "tiny", 10),
                  video("long", "film", 9_000_000, "PT4M")], {"giant": 20_000_000, "tiny": 3_000, "film": 1})
    assert [r["title"] for r in got] == ["small", "big"]


def test_durations():
    assert S.seconds("PT1M5S") == 65 and S.seconds("PT59S") == 59 and S.seconds("") == 0
