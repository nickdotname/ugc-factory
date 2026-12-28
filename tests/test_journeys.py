"""studio/journeys_video.py: what it says is what it works out, and every live topic has its sources."""
import os, sys

import pytest
pytest.importorskip('numpy')
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'studio'))
import journeys_video as J


def way():
    return sum(J.arc(a, b, 5)[1] for a, b in ((J.NY, J.BANDON), (J.BANDON, J.CHIKURA), (J.CHIKURA, J.TOKYO)))


def test_the_clock_is_slower_than_light_in_glass_and_not_by_much():
    light = way() / (299792.458 / 1.468)
    assert light < J.ONE_WAY < 1.5 * light


def test_about_seven_thousand_miles():
    assert 6500 < way() / 1.609344 < 7500


def test_live_topics_have_words_and_sources():
    T = J.topics()
    for t in J.LIVE:
        assert T[t]['facts'] and all(len(f) == 3 and f[2] for f in T[t]['facts']) and T[t]['limits']
        assert all(a < b for a, b, _ in T[t]['says']) and [s[0] for s in T[t]['says']] == sorted(s[0] for s in T[t]['says'])
        words = ' '.join([T[t]['title']] + [s[2] for s in T[t]['says']]).lower()
        assert not any(w in words for w in ('comment', 'tag ', 'share', 'follow'))
