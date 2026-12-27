"""Vacuum League (algorithm.races, style `league`): real results, posted races only, in order."""
import importlib, json, os, sys
import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ('studio', os.path.join('studio', 'mathviz')): sys.path.insert(0, os.path.join(REPO, p))
import vacuumleague as L


def made(x, n): c = dict(rows=100, greedy=99, bounce=60, spiral=50); return dict(date='2026-12-25', creative='talk', file='f%d.mp4' % n, clip='hook_%02d.mp4' % n, style='league', plan=dict(league=dict({k: x[k] for k in ('season', 'day', 'room', 'dock')}, cells=c, points=L.points(c, x['day']))))


def put(p, o): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(o), encoding='utf-8')


def test_a_race_counts_once_it_is_posted_and_the_next_waits_for_it(tmp_path):
    camp = tmp_path / 'campaigns' / 'c'; put(camp / 'queue.json', dict(items=[])); hist = []; nightly = []
    s = L.sync(str(tmp_path), 'c', nightly)
    for n in range(1, 10):
        x = L.coming(s); assert (x['season'], x['day']) == ((1, n) if n <= 7 else (2, n - 7)) and len(x['before']) == (n - 1) % 7
        nightly.append(made(x, n)); s = L.sync(str(tmp_path), 'c', nightly); assert L.waiting(s) and L.coming(s) is None and s['races'][-1]['posted'] is None
        hist.append(dict(creative='talk', hook='hook_%02d.mp4' % n, item_id='item-%d-' % n)); put(camp / 'history.json', dict(entries=hist)); put(tmp_path / 'outbox' / ('o%d.json' % n), dict(id='o%d' % n, status='queued', video_url='https://x/item-%d-.mp4' % n))
        s = L.sync(str(tmp_path), 'c', nightly); assert L.coming(s) is None                                   # booked is not posted
        put(tmp_path / 'outbox' / ('o%d.json' % n), dict(id='o%d' % n, status='published', published_at='t%d' % n, video_url='https://x/item-%d-.mp4' % n)); s = L.sync(str(tmp_path), 'c', nightly); assert s['races'][-1]['posted'] == 't%d' % n
    assert [x['day'] for x in s['races']] == [1, 2, 3, 4, 5, 6, 7, 1, 2] and L.table(L.posted(s, 1))[0] == ('rows', 24, 7)


def test_a_cancelled_race_is_made_again_and_a_video_that_never_reached_the_library_is_not_a_race(tmp_path):
    camp = tmp_path / 'campaigns' / 'c'; put(camp / 'queue.json', dict(items=[dict(id='i1', status='cancelled')])); put(camp / 'history.json', dict(entries=[dict(creative='talk', hook='hook_01.mp4', item_id='i1')]))
    x = L.coming(dict(races=[])); lost = dict(made(x, 3), clip=None); s = L.sync(str(tmp_path), 'c', [lost]); assert s['races'] == []
    s = L.sync(str(tmp_path), 'c', [made(x, 1)]); assert s['races'] == [] and s['void'] == ['f1.mp4'] and L.coming(L.sync(str(tmp_path), 'c', [made(x, 1)])) == x


def test_points_and_rooms():
    assert L.points(dict(rows=9, greedy=9, bounce=2, spiral=1), 1) == dict(rows=3, greedy=3, bounce=1, spiral=0) and L.points(dict(rows=9, greedy=8, bounce=2, spiral=1), 7)['rows'] == 6
    assert len({L.race_of(1 + k // 7, 1 + k % 7)['room'] for k in range(12)}) == 12 and L.race_of(1, 3) == L.race_of(1, 3)


def test_the_result_does_not_depend_on_the_song_or_the_seed(monkeypatch):
    for m in ('numpy', 'cv2', 'PIL', 'librosa'): pytest.importorskip(m)
    V = importlib.import_module('league_video'); monkeypatch.delenv('CQ_LEAGUE', raising=False)
    a = V.Video(os.path.join(REPO, 'studio', 'songs', 'talk'), 5, 23, 45); b = V.Video(os.path.join(REPO, 'studio', 'songs', 'notta-problem'), 77, 42, 66)
    assert a.facts['league'] == b.facts['league'] and max(a.facts['league']['cells'].values()) == int(a.floor.sum()) and 15 <= a.n / 30 <= 18


def test_wired():
    with open(os.path.join(REPO, 'studio', 'nightly.yaml'), encoding='utf-8') as fh: t, = [t for t in yaml.safe_load(fh)['targets'] if t['style'] == 'league']
    assert t['campaign'] == 'algo_races' and t['per_night'] == 0 and t['first'] is True and t['trial'] is False
    with open(os.path.join(REPO, 'campaigns', 'algo_races', 'config.yaml'), encoding='utf-8') as fh: c = yaml.safe_load(fh)
    assert c['posting']['posts_per_day'] == sum(c['selection']['style_quota'].values()) and 'league' not in c['selection']['style_quota']      # off since 2026-12-27
