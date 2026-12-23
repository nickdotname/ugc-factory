"""algorithm.races `mazedash`: the rules do what their names say, and the race that is kept is close and honest."""
import os, re, sys
import pytest

for lib in ('numpy', 'cv2', 'PIL', 'yaml'): pytest.importorskip(lib)
import numpy as np, yaml
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(REPO, 'studio', 'mathviz'), os.path.join(REPO, 'studio')]
import mazedash_video as M


def ok(o, way, rows):
    """Every step goes through an open side into the next room."""
    for a, b in zip(way, way[1:]):
        d = M.STEP.index((b[0] - a[0], b[1] - a[1])); assert (a, d) in o


@pytest.mark.parametrize('kind', sorted(M.NAME))
def test_each_rule_only_walks_through_open_ways(kind):
    for s in range(12):
        o = M.carve(22, s); w = M.walk(o, 22, kind, (0, 2), s, 90); ok(o, w, 22); assert w[-1][0] == 22 or len(w) == 91


def test_the_left_hand_stays_on_the_wall_and_the_right_hand_mirrors_it():
    for kind, side in (('left', -1), ('right', 1)):
        o = M.carve(22, 4); w = M.walk(o, 22, kind, (0, 2), 1, 80); d = 0
        for a, b in zip(w, w[1:]):
            e = M.STEP.index((b[0] - a[0], b[1] - a[1])); turn = (e - d) % 4
            for t in range(4):
                x = (d + side * (1 - t)) % 4                    # the hand's side first, then ahead, then the other side, then back
                if (a, x) in o: assert x == e; break
            d = e


def test_depth_first_and_greedy_never_enter_a_room_twice_except_to_back_out():
    for kind in ('dfs', 'greedy'):
        w = M.walk(M.carve(22, 9), 22, kind, (0, 1), 3, 400); stack, seen = [w[0]], {w[0]}
        for p in w[1:]:
            if p in seen: stack.pop(); assert stack[-1] == p
            else: seen.add(p); stack.append(p)


def test_the_race_kept_is_one_step_apart_and_the_lava_never_touches_the_first_two():
    line = ['left', 'right', 'greedy', 'dfs']; m = M.choose(line, 7, 58, tries=3000); assert m
    a, b = m['rank'][:2]; assert m['ends'][b] - m['ends'][a] == 1 and m['ends'][a] == m['n'] and m['dead'] and not {a, b} & set(m['dead'])
    assert (np.diff(m['lava']) >= -1e-9).all()
    for j in (a, b): assert all(m['ways'][j][min(i, len(m['ways'][j]) - 1)][0] - .35 >= m['lava'][i] for i in range(m['n'] + 1))
    for j, w in enumerate(m['ways']): ok(m['open'], w, m['rows'])


def test_it_waits_for_dylan_and_has_its_words():
    with open(os.path.join(REPO, 'studio', 'nightly.yaml'), encoding='utf-8') as fh: t = [t for t in yaml.safe_load(fh)['targets'] if t['style'] == 'mazedash']
    assert len(t) == 1 and t[0]['campaign'] == 'algo_races' and t[0]['per_night'] == 1
    with open(os.path.join(REPO, 'campaigns', 'algo_races', 'captions', 'mazedash.txt'), encoding='utf-8') as fh: blocks = [b for b in fh.read().split('\n---\n') if b.strip()]
    assert len(blocks) >= 6 and all('{name}' in b and '@close__quarters' in b for b in blocks)
    assert not re.search(r'\b(comment|tag a|like if|follow for)\b', ' '.join(blocks), re.I)
