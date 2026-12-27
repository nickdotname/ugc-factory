"""A dropped format's booked slots go to a live one, and never more of them than there are videos to fill them."""
import os, sys
from datetime import datetime, timezone
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import swap_dead as S


def test_only_as_many_as_can_be_filled():
    T = [dict(campaign='c', style='good', per_night=2), dict(campaign='c', style='bad', per_night=0), dict(campaign='c', style='off', per_night=1, paused=True)]
    p = lambda i, s, st, h=20: dict(id=i, campaign='c', style=s, status=st, due='2026-12-27T%02d:00:00+00:00' % h)
    now = datetime(2026, 12, 27, 12, tzinfo=timezone.utc); q = [p('late', 'bad', 'queued', 22), p('soon', 'bad', 'queued', 13), p('a', 'bad', 'queued', 18), p('b', 'off', 'queued', 19), p('ok', 'good', 'queued'), p('film', None, 'queued')]
    assert S.swaps('c', T, q, now) == []                                                        # nothing to put there
    assert S.swaps('c', T, q + [p('s1', 'good', 'pending'), p('s2', 'good', 'pending'), p('s3', 'bad', 'pending')], now) == ['a', 'b']
    assert S.swaps('other', T, q, now) == []
