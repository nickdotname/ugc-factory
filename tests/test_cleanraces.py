"""algorithm.races' clean-up races (vacuum, mower, plow, poolbot, sweeper, windows, harvest): honest, close, and never the same one twice in a week."""
import datetime, importlib, os, random, re, sys
import pytest, yaml

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ('studio', os.path.join('studio', 'mathviz')): sys.path.insert(0, os.path.join(REPO, p))
import cleanrooms as C


def _rd(*p):
    with open(os.path.join(REPO, *p), encoding='utf-8') as fh: return fh.read()


def test_every_place_has_close_races_and_more_than_one_winner():
    for style, places in C.PLACES.items():
        for place in places:
            R = C.races(style, place); assert len({x[0] for x in R}) >= 2 and len({C.key(x) for x in R}) >= 5, (style, place)
            for w, second, rest, dock, steps, share, spots in R: assert len({w, second, *rest}) == 4 and .96 <= share < 1 and 1 <= spots <= 4 and set([w, second] + rest) <= set(C.NAMES)


def test_the_table_is_what_the_machines_really_do():
    for m in ('numpy', 'cv2', 'PIL', 'librosa'): pytest.importorskip(m)
    V = importlib.import_module('vacuum_video'); r = random.Random(3)
    for style in C.PLACES:
        for place in r.sample(sorted(C.PLACES[style]), 2):
            w, second, _, side, steps, share, spots = r.choice(C.races(style, place)); ok, floor, _ = V.free_map(place, style); dock = V.dock_at(ok, side)
            go = lambda p: V.rows(place, dock, 1500, style, True) if p == 'rows' else V.run(p, place, dock, 1500, random.Random(0), style=style, stop=True)
            P, S = go(w); assert len(S) - 1 == steps and S[-1] == 1 and not V.missed(floor, P, steps)[0].any()
            P, S = go(second); left, at = V.missed(floor, P, steps); assert left.any() and len(at) == spots and abs(S[steps] - share) < 1e-3


def test_no_line_up_twice_in_a_room_within_a_week_and_the_winner_changes():
    day = datetime.date(2026, 12, 25); past = [dict(style='vacuum', date='2026-12-24', knobs=dict(room='office', order='spiral-nearest-bounce-rows'), plan=dict(winner='rows'))]; last = 'rows'
    for k in range(8):
        kn = C.fresh('vacuum', dict(room='office', palette='neon', order='x', dock='left'), past, day.isoformat(), k)
        assert 'order' not in kn and kn['winner'] != last and any(x[0] == kn['winner'] and C.key(x) == kn['lineup'] for x in C.races('vacuum', 'office'))
        assert kn['lineup'] != 'bounce+nearest+rows+spiral' and kn['lineup'] not in [e['knobs'].get('lineup') for e in past]
        past.append(dict(style='vacuum', date=day.isoformat(), knobs=kn)); last = kn['winner']


def test_what_was_missed_is_only_shown_when_the_race_is_over():
    src = _rd('studio', 'vacuum_video.py'); assert 'if end and not won:' in src and 'near = end and j == self.second' in src and 'if near: self.rings' in src


def test_wired_and_no_more_posts():
    T = [t for t in yaml.safe_load(_rd('studio', 'nightly.yaml'))['targets'] if t['campaign'] == 'algo_races']; by = {t['style']: t for t in T}
    assert by['vacuum']['per_night'] == 2 and not by['vacuum'].get('paused') and by['mazerun']['per_night'] == 0
    q = yaml.safe_load(_rd('campaigns', 'algo_races', 'config.yaml')); assert sum(q['selection']['style_quota'].values()) == q['posting']['posts_per_day'] == 11 and q['selection']['style_quota']['vacuum'] == 2
    for s in ('mower', 'plow', 'poolbot', 'sweeper', 'windows', 'harvest'):
        assert by[s]['trial'] and by[s]['per_night'] == (2 if s == 'mower' else 1) and "VISUAL['%s'] = '%s_video.py'" % (s, s) in _rd('studio', 'nightly.py')
        if by[s].get('paused'): assert s not in q['selection']['style_quota']
        blocks = _rd('campaigns', 'algo_races', 'captions', s + '.txt').strip().split('\n---\n'); assert len(blocks) >= 5 and yaml.safe_load(_rd('campaigns', 'algo_races', 'keywords.yaml'))[s]
        for b in blocks: hook, credit = b.strip().split('\n'); assert '?' not in hook and not re.search(r'comment|tag ', hook) and credit.startswith('\U0001f3a7 {name} \u2013 @close__quarters #')
