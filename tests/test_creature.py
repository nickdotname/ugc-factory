"""The creature of @digital.petri.dish (studio/creature.py): it eats the top comment, one posted day at a time, and every meal shows."""
import datetime as dt, json, os, random, sys
import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ('studio', os.path.join('studio', 'mathviz')): sys.path.insert(0, os.path.join(REPO, p))
import creature as C


def test_the_table():
    assert len(C.THINGS) >= 40 and len(C.GROUPS) >= 9
    for n, (g, k, hue, _) in C.THINGS.items(): assert g in C.GROUPS and k in C.CHANGES and (hue is None or hue in C.HUES), n
    for g, (does, hue, _) in C.GROUPS.items(): assert all(k in C.CHANGES for k in does) and (hue is None or hue in C.HUES), g


@pytest.mark.parametrize('said,thing,group', [('a whole PIZZA \U0001f355', 'pizza', 'meals'), ('two hot peppers pls', 'hot pepper', 'spicy'), ('feed it a tractor lol', None, 'heavy'), ('my student loans', None, 'heavy'), ('pizza oven', None, 'meals'), ('a saxophne', None, 'music')])
def test_words(said, thing, group):
    m = C.meal(said); assert (m['thing'], m['group']) == (thing, group)


def test_a_word_from_nowhere_lands_in_the_same_group_every_time():
    a = C.meal('zxqvbn'); assert a == C.meal('zxqvbn') and a['by'] == 'guess' and a['group'] in C.GROUPS and C.meal('zxqvbn', 'metal')['group'] == 'metal'


@pytest.mark.parametrize('said', ['', '\U0001f355\U0001f355', '@somebody', 'look at www.x.com', 'call 555 123 4567', 'x' * 40, 'sh1t', 'f u c k', '\u30d4\u30b6'])
def test_what_is_never_shown(said):
    with pytest.raises(C.Unusable): C.meal(said)


def test_every_meal_shows_whatever_the_order():
    r = random.Random(3); names = sorted(C.THINGS)
    for _ in range(40):
        b = dict(C.START); eaten = []
        for _ in range(45):
            m = C.meal(r.choice(names)); new, says = C.eat(b, m); eaten.append(m)
            seen = [k for k in C.CHANGES if k != 'zoom' and new[k] != b[k]]; assert says and (seen or sum(abs(x - y) for x, y in zip(new['color'], b['color'])) > .05 or new['zoom'] != b['zoom']), (m, says)
            assert all(new[k] <= C.CHANGES[k][1] for k in C.CHANGES) and new['size'] <= C.BIGGEST; b = new
        assert b == C.body(eaten)


def _repo(tmp_path):
    d = tmp_path / 'campaigns' / 'petri_dish'; d.mkdir(parents=True); (tmp_path / 'outbox').mkdir(); return d


def test_a_day_waits_for_the_last_one(tmp_path):
    d = _repo(tmp_path); R = str(tmp_path); st = C.sync(R, 'petri_dish', []); one = C.coming(st); assert one == dict(day=1, meal=None, before=[])
    made = [dict(style='creature', file='a.mp4', clip='c1', creative='talk', date='2026-12-25', plan=dict(creature=dict(day=1, meal=None)))]
    st = C.sync(R, 'petri_dish', made); assert C.coming(st) is None
    (d / 'recipes.json').write_text(json.dumps(dict(nightly=made)))
    with pytest.raises(C.Unusable): C.feed(R, 'a pizza')                            # not posted: there is no top comment yet
    (d / 'history.json').write_text(json.dumps(dict(entries=[dict(item_id='i1', creative='talk', hook='c1')])))
    (tmp_path / 'outbox' / 'o.json').write_text(json.dumps(dict(id='o', status='published', published_at='2026-12-25T18:00:00+00:00', video_url='https://x/i1.mp4')))
    st = C.sync(R, 'petri_dish', made); at = lambda h: dt.datetime(2026, 12, 25, 18, tzinfo=dt.timezone.utc) + dt.timedelta(hours=h)
    assert C.coming(st, at(1)) is None; own = C.coming(st, at(9)); assert own['meal']['by'] == 'itself' and own['meal']['said'] is None and own == C.coming(st, at(10))
    C.feed(R, 'a whole pizza'); two = C.coming(C.sync(R, 'petri_dish', made), at(1)); assert two['day'] == 2 and two['meal']['said'] == 'a whole pizza' and two['before'] == []
    made.append(dict(style='creature', file='b.mp4', clip='c2', creative='talk', date='2026-12-26', plan=dict(creature=dict(day=2, meal=two['meal']))))
    st = C.sync(R, 'petri_dish', made); assert C.meals(st) == [two['meal']] and C.coming(st, at(40)) is None and C.sync(R, 'petri_dish', made) == st
    (d / 'history.json').write_text(json.dumps(dict(entries=[dict(item_id='i2', creative='talk', hook='c2')]))); (d / 'queue.json').write_text(json.dumps(dict(items=[dict(id='i2', status='cancelled')])))
    st = C.sync(R, 'petri_dish', made); assert len(st['days']) == 1 and C.coming(st, at(40))['meal'] == two['meal']            # cancelled: the same day again


def test_wired_paused_and_captioned():
    rd = lambda *p: open(os.path.join(REPO, *p), encoding='utf-8').read()
    assert "VISUAL['creature'] = 'creature_video.py'" in rd('studio', 'nightly.py') and 'creature.json' in rd('.github', 'workflows', 'studio.yml')
    t = [t for t in yaml.safe_load(rd('studio', 'nightly.yaml'))['targets'] if t['style'] == 'creature']; assert len(t) == 1 and t[0]['paused'] and not t[0]['trial'] and t[0]['campaign'] == 'petri_dish'
    assert yaml.safe_load(rd('campaigns', 'petri_dish', 'keywords.yaml'))['creature']
    for b in rd('campaigns', 'petri_dish', 'captions', 'creature.txt').strip().split('\n---\n'): hook, credit = b.strip().split('\n'); assert '?' not in hook and 'comment' not in hook and credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')


def test_everything_has_a_picture():
    for m in ('numpy', 'cv2', 'PIL', 'librosa', 'moderngl'): pytest.importorskip(m)
    import creature_video as V
    for n in C.THINGS: assert 0 < len(V.food_parts(n)) <= 60, n
    assert set(V.DREAMS) <= set(C.THINGS) and V.letters('my student loans', C.HUES['brown'])[..., 3].max() == 1
