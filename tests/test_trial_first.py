"""2026-12-27, Dylan: a page with 200 followers posts trial reels, and a trial that broke out is named when it slows down."""
import json, os, sys
from datetime import datetime, timezone
from types import SimpleNamespace as N
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, 'scripts'))
import trial_watch as T
from src import cli


def test_two_hundred_followers_means_trials(tmp_path):
    f = tmp_path / 'f.json'; f.write_text(json.dumps({'accounts': {'big': {'2026-12-25': {'followers': 190}, '2026-12-26': {'followers': 200}}, 'small': {'2026-12-26': {'followers': 199}}, 'off': {'2026-12-26': {'followers': 900}}}}))
    A = [N(name=n, trial_lane=n != 'off', channel_id=c, channel_id_secret=None) for n, c in (('big', '1'), ('small', '2'), ('off', '3'))]
    go = cli._trial_first(A, {}, f)
    assert go({'channel_id': '1'}) and not go({'channel_id': '2'}) and not go({'channel_id': '3'})
    assert not go({'channel_id': '1', 'about': 'episode 2'}) and not go({'channel_id': '1', 'image_urls': ['x']})
    assert not cli._trial_first(A, {}, tmp_path / 'none.json')({'channel_id': '1'})


def test_share_when_it_slows_down():
    t = '2026-12-27T%02d:00:00+00:00'; go = lambda *v: T.state(t % 0, [[t % (3 * (i + 1)), x] for i, x in enumerate(v)], 1000)
    assert go(300, 900) is None                       # an ordinary one
    assert go(2000, 9000, 20000) == 'climbing'
    assert go(2000, 14000, 18000) == 'share'
    p = dict(id='a', account='x', posted=t % 0, trial=True, m={'views': 14000}, mt=t % 6, what='w', style='s', caption='c'); D = dict(posts=[p] + [dict(p, id=str(i), trial=False, m={'views': 900}) for i in range(5)], accounts=[dict(name='x', handle='page')])
    k = T.update(D, {}, datetime(2026, 12, 27, 7, tzinfo=timezone.utc)); p.update(m={'views': 15000}, mt=t % 9); k = T.update(D, k, datetime(2026, 12, 27, 10, tzinfo=timezone.utc))
    assert [o['state'] for o in k['now']] == ['share'] and T.update(D, k, datetime(2027, 1, 2, tzinfo=timezone.utc))['now'] == []
