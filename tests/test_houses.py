"""studio/houses_video.py (what.if.town, 2026-12-24): pick one, each has a catch."""
import os, re, sys
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
import history_video as V
import houses_stories as H
import houses_video as X

PER = 60 / 122
lay = lambda st: X.lay_out(st, PER, lambda i, t: V.guess(t))


@pytest.mark.parametrize('st', sorted(H.STORIES))
def test_the_plan(st):
    p = lay(st); b = p['beats']; on = lambda t: abs(t / PER - round(t / PER)) < 1e-2
    assert 45 <= p['dur'] <= 60 and b[0]['t0'] == 0 and all(x['t1'] == y['t0'] for x, y in zip(b, b[1:])) and all(on(q['t0']) for q in b)
    assert round(p['drop'] / PER) % 16 == 0 and next(q for q in b if q['t0'] == p['drop'])['shot'] == 'd3'; assert [q['bed'] for q in p['beds']][-2:] == ['stop', 'drop'] and p['beds'][-1]['t0'] == p['drop']
    for h in 'ABCD': assert 9 <= sum(q['t1'] - q['t0'] for q in b if q.get('house') == h) <= 12, h
    assert not p['late'] and all(q['bed'] in V.BEDS for q in p['beds'])


@pytest.mark.parametrize('st', sorted(H.STORIES))
def test_the_words(st):
    s = H.STORIES[st]; t = ' '.join(l[2] for l in s['lines']); assert len(t.split()) < 90; assert not re.search(r'\b(like|share|tag|follow|subscribe)\b', t.lower()); assert t.lower().count('comment') == 1
    p = lay(st); g = V.groups(p['words']); assert g[0]['t0'] == 0 and all(len(q['t']) <= 20 for q in g)


def test_every_shot_is_staged_and_every_sound_exists():
    import sfx
    src = open(os.path.join(REPO, 'studio', 'houses', 'four_houses.py')).read(); table = src[src.index('SHOTS ='):]
    for s in H.STORIES.values():
        for n, _, _ in s['shots']: assert re.search(r'\b%s=' % n, table), n
        assert all(q[2] in sfx.NAMES for q in s['sounds'])


def test_the_mansion_can_be_solved():
    """400 rooms, and there is a way from the one who is lost to the only toilet."""
    sys.path.insert(0, os.path.join(REPO, 'studio', 'houses')); from carve import carve
    op = carve(20); near = {}
    for p in op: a, b = tuple(p); near.setdefault(a, []).append(b); near.setdefault(b, []).append(a)
    seen, todo = {(9, 5)}, [(9, 5)]
    while todo: todo += [q for q in near[todo.pop()] if q not in seen and not seen.add(q)]
    assert len(seen) == 400 and (18, 18) in seen
