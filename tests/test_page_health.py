import datetime
from scripts import page_health as ph

NOW = datetime.datetime(2026, 12, 23, tzinfo=datetime.timezone.utc)


def page(views, first_age, skip=None, watch=None, style='a', handle='x', step=.5):
    return [{'handle': handle, 'campaign': 'c', 'style': style, 'status': 'published', 'm': {'views': v, 'skip': skip, 'watch': watch},
             'posted': (NOW - datetime.timedelta(days=first_age + i * step)).isoformat().replace('+00:00', 'Z')} for i, v in enumerate(views)]


def state(posts): return ph.verdict(ph.settled({'posts': posts}, NOW)['x'])[0]


def test_states():
    assert state(page([1500] * 8, 2) + page([1500] * 8, 9)) == 'growing'
    assert state(page([1500] * 3 + [130] * 7, 2) + page([130] * 10, 9)) == 'improving'
    assert state(page([130] * 8, 2) + page([1500] * 4 + [130] * 4, 9)) == 'slipping'
    assert state(page([130] * 8, 2, skip=72, watch=3)) == 'stuck'
    assert state(page([170] * 8, 2, skip=30, watch=10)) == 'held back'
    assert state(page([12] * 8, 2, skip=70, watch=3)) == 'hardly shown'
    assert state(page([1500] * 2, 2)) == 'too few posts'


def test_young_posts_do_not_count():
    assert ph.settled({'posts': page([5], 1)}, NOW) == {}


def test_drops_only_live_formats_that_never_passed():
    q = ph.settled({'posts': page([130] * 9, 2) + page([130] * 8 + [900], 2, style='b') + page([130] * 9, 2, style='off')}, NOW)['x']
    assert ph.drops(q, {('c', 'a'), ('c', 'b')}) == [('a', 9, 130)]


def test_report_has_a_row_and_the_cut():
    txt = ph.report({'posts': page([130] * 9, 2)}, {'targets': [{'campaign': 'c', 'style': 'a', 'per_night': 1}]}, NOW)
    assert '| x | **stuck**' in txt and '@x `a`: 9 posts' in txt
