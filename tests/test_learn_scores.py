"""learn.py's score: 0.5 is an ordinary post, trials only meet trials, public-only posts only each other (2026-12-21)."""
import json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio'))
import learn


def _post(views, trial=False, public=False, **kw):
    return dict(dict(views=views, done=None, sends=0.0, saved=0.0, fans=None, held=None, liked=0.0, trial=trial, public=public), **kw)


def test_an_ordinary_post_scores_the_middle():
    got = learn.scores([_post(v, done=v / 1000, held=v / 1000) for v in (100, 200, 300)], learn.MIX)
    assert abs(sum(got) / 3 - 0.5) < 1e-9 and got[0] < got[1] == 0.5 < got[2] <= 1


def test_trials_are_ranked_among_trials():
    got = learn.scores([_post(1000), _post(3000), _post(90, trial=True), _post(120, trial=True)], learn.MIX)
    assert got[2] == got[0] and got[3] == got[1]


def test_public_only_posts_are_ranked_on_views():
    n = learn.numbers(dict(metrics=[dict(type='views', value=1600), dict(type='reactions', value=8), dict(type='comments', value=1)]))
    assert n['public'] and not learn.numbers(dict(metrics=[dict(type='views', value=5), dict(type='reach', value=4)]))['public']
    got = learn.scores([_post(150, public=True), _post(1600, public=True), _post(9000)], learn.MIX)
    assert got[1] - got[0] >= 0.8 and got[2] == 0.5


def test_a_trial_is_known_by_the_id_history_files_it_under(tmp_path, monkeypatch):
    (tmp_path / 'outbox').mkdir()
    (tmp_path / 'outbox' / 'igo-1.json').write_text(json.dumps(dict(id='igo-1', media_id='18', trial=True)))
    (tmp_path / 'outbox' / 'igo-2.json').write_text(json.dumps(dict(id='igo-2', media_id='19', trial=False)))
    monkeypatch.setattr(learn, 'REPO', str(tmp_path))
    assert learn.trial_ids() == {'igo-1', '18'}


def test_a_verdict_needs_more_than_luck():
    assert learn.luck(5, 5, 18, 126) < learn.LUCK < learn.luck(3, 5, 40, 100)
    style = lambda n, views, over: dict(normal=dict(n=n, views=views, over=over, sends=0.0, first=5))
    board = lambda over: learn.experiments(dict(targets=[]), dict(p=dict(styles=dict(a=style(5, 1600.0, over), b=style(40, 170.0, 16)))))[0]['p']['a/normal']['verdict']
    assert board(5) == 'winning' and board(3) == 'level'


def test_a_style_that_ran_only_in_the_pages_good_days_is_no_winner():
    row = lambda st, views, age: (dict(views=views, age=age), dict(style=st))
    old = [row('b', 1600 if i % 8 == 0 else 150, 10 + i / 2) for i in range(40)]      # the page's ordinary weeks
    new = [row('a', 1700, 3 + i / 5) for i in range(6)]
    verdict = lambda rows: learn.experiments(dict(targets=[]), dict(p=dict(styles=learn.style_table(rows, [0.5] * len(rows)))))[0]['p']['a/normal']['verdict']
    good = [row('b', 1650, 3 + i / 5) for i in range(6)]                               # everything got through those days
    flat = [row('b', 150, 3 + i / 5) for i in range(6)]
    assert verdict(old + new + good) == 'level' and verdict(old + new + flat) == 'winning'
