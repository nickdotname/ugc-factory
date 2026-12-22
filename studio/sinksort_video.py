#!/usr/bin/env python3
"""Algorithm Races (algorithm.races), style `sinksort`: SORT OR SINK (2026-12-21).

    python studio/sinksort_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1")
    python studio/sinksort_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

Four sorting algorithms, the same shuffled numbers, each on a stone slab over lava. Every step (one comparison, swap or
write) lowers all four slabs by the same amount; whoever finishes is lifted out, and the step budget runs out on a bar
line with one of them still unsorted. Replaces the look of `race`'s sorts (four flat strips, 213 median, n=22).

Real: the steps are the traces in studio/mathviz/sorts.py's algorithms, run on the same list; the number under each
name is how much of the disorder (inversions) it has cleared. Chosen: the shuffle and the budget. Of the shuffles tried,
one is kept where third place gets out with few steps to spare and the lead changes; the budget lies between third's
count and last's, so last truly did not finish in it.
Knobs: lineup (the subject), palette, bars. No voice (Dylan)."""
import ast, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K

NAME = {'bubble': 'BUBBLE SORT', 'cocktail': 'COCKTAIL SHAKER', 'insertion': 'INSERTION SORT', 'selection': 'SELECTION SORT', 'quick': 'QUICKSORT', 'merge': 'MERGE SORT', 'heap': 'HEAPSORT', 'shell': 'SHELL SORT'}
LINEUPS = ['insertion-selection-heap-cocktail', 'quick-merge-shell-heap', 'bubble-insertion-heap-selection', 'shell-merge-insertion-selection', 'quick-heap-shell-insertion', 'bubble-cocktail-selection-heap']


def algorithms():
    """The step generators of studio/mathviz/sorts.py, without running that file (it renders on import)."""
    src = open(os.path.join(HERE, 'mathviz', 'sorts.py'), encoding='utf-8'); tree = ast.parse(src.read()); src.close()
    keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in NAME]
    ns = {'random': random}; exec(compile(ast.Module(keep, []), 'sorts.py', 'exec'), ns); return {k: ns[k] for k in NAME}


def play(ops, vals):
    """The array after every step."""
    a = list(vals); out = [list(a)]
    for k, i, j in ops:
        if k == 'swap': a[i], a[j] = a[j], a[i]
        elif k == 'set': a[i] = j
        out.append(list(a))
    return out


def cleared(a, first):
    inv = lambda v: sum(v[i] > v[j] for i in range(len(v)) for j in range(i + 1, len(v)))
    return 100 * (1 - inv(a) / first) if first else 100.0


def draw_lots(lineup, n, seed, tries=140):
    r = random.Random(seed); A = algorithms(); best = None; want = r.choice(lineup)              # who drowns is drawn first, so it is not always the same one
    for _ in range(tries):
        v = list(range(1, n + 1)); r.shuffle(v); ops = {k: list(A[k](v)) for k in lineup}; c = {k: len(ops[k]) for k in lineup}
        o = sorted(lineup, key=c.get); third, last = c[o[2]], c[o[3]]
        if last - third < 6 or len(set(c.values())) < 4: continue                                   # no shared places
        near = (third - c[o[1]]) / third; edge = (last - third) / last
        score = 2.0 * (o[3] == want) - 2.2 * near - 2.0 * abs(edge - 0.08) - 0.5 * (third - c[o[0]]) / third
        if best is None or score > best[0]: best = (score, v, ops, o, third + max(2, min(5, (last - third) // 2)))
    if best is None: raise SystemExit(3)
    return best[1:]


def plan(song_dir, seed, t0):
    import race3d as R
    r = random.Random(seed * 7919 + 5); lineup = K.pick('lineup', LINEUPS, r).split('-'); pal = K.pick('palette', sorted(R.PALETTES), r)
    n = int(K.pick('bars', ['20', '24'], r)); vals, ops, order, budget = draw_lots(lineup, n, seed)
    c = R.Clock(song_dir, t0); sp = c.spec(seed, pal); lanes = []
    for k in lineup:
        st = play(ops[k][:budget], vals); f0 = sum(vals[i] > vals[j] for i in range(n) for j in range(i + 1, n))
        lanes.append(dict(name=NAME[k], ops=[[{'cmp': 0, 'swap': 1, 'set': 2}[a], i, j] for a, i, j in ops[k][:budget]], steps=len(ops[k]), done=len(ops[k]) <= budget, place=order.index(k) + 1, pct=[round(cleared(s, f0)) for s in st]))
    lead = [max(range(4), key=lambda j: (lanes[j]['pct'][min(t, len(lanes[j]['pct']) - 1)], -j)) for t in range(budget + 1)]
    sp.update(mode='sort', vals=vals, lanes=lanes, budget=budget, tick=c.ticks(budget))
    return sp, c.ts, dict(lineup=lineup, order=order, steps={k: len(ops[k]) for k in lineup}, budget=budget, lead_changes=sum(a != b for a, b in zip(lead, lead[1:])))


if __name__ == '__main__':
    import race3d; race3d.cli(plan)
