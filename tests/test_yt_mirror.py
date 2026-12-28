"""What the YouTube mirror picks: the page's best, never twice, never two of a kind in a row, nothing below the bar."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import yt_mirror as ym  # noqa: E402

NOW = datetime(2026, 12, 27, 12, tzinfo=timezone.utc)


def _post(i, views, style='a', hours=48, **kw):
    return dict(dict(id='p%d' % i, handle='page', status='published', posted=(NOW - timedelta(hours=hours)).isoformat(), style=style,
                     song='Talk', caption='line %d\n🎧 Talk – @close__quarters #one #two #three #four' % i, video='https://x/%d.mp4' % i, m=dict(views=views)), **kw)


def test_the_best_unsent_ones_come_first():
    posts = [_post(i, 500) for i in range(6)] + [_post(10, 9000), _post(11, 90000), _post(12, 99999, hours=3), _post(13, 80000), _post(14, 70000, caption='🎧 only a credit')]
    assert [p['id'] for p in ym.candidates(posts, 'page', {'p13'}, NOW)] == ['p11', 'p10']
    assert ym.candidates(posts, 'other', set(), NOW) == []


def test_not_two_of_a_kind_in_a_row():
    good = [_post(1, 9, 'a'), _post(2, 8, 'b')]
    assert ym.pick(good, 'a', set())['id'] == 'p2'
    assert ym.pick(good[:1], 'a', set())['id'] == 'p1'
    assert ym.pick(good[:1], None, {'line 1'}) is None


def test_words_and_slots():
    title, text = ym.words(_post(1, 9))
    assert title == 'Line 1' and '@' not in text and '#four' not in text and 'Talk by Close Quarters' in text
    slots = ym.free_slots([], NOW)                                       # 7 am in New York
    assert [s.hour for s in slots] == [12, 19, 12, 19]
    assert len(ym.free_slots([slots[0]], NOW)) == 3
