#!/usr/bin/env python3
"""Algorithm Races (algorithm.races), style `mazerun`: four algorithms, one maze, one way out (2026-12-21 review).

    python studio/mazerun_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1": t0 picks the start bar)
    python studio/mazerun_video.py SONG_DIR SEED SHEET.png --frames 0,200,400
    CQ_KNOBS='{"lineup":"bfs-dfs-astar-wall"}' forces knobs.

Why: `race`'s mazes were the page's best subject (1,431 median, n=18, against 213 for sorting) but drawn as three
strips 90 px high, with the result a page of text. Here the whole screen is one maze, a lit 3D one since the second
pass that day (studio/animkit/skills/arena/arena.html: walls with height, four lights, a camera that closes in). It is one quarter-maze turned
four times about the middle, so every algorithm searches exactly the same maze from its own corner and nobody has an
easier side; the exit is the middle. One step each a tick. First to the middle wins, on a bar line near the end.

What is real: every lit cell is a step the named algorithm took (search() below runs them). What is chosen: the maze.
Of the seeds tried, one is kept where the first two arrive close together and the lead changes hands on the way, and
the winner is drawn first from the line-up, so A* does not win every night. The per cent is how close each
one's best cell is to the exit, by the shortest way through the maze.

Knobs: lineup (the subject), palette, size (the quarter's side in cells). No voice.
"""
import collections, heapq, json, math, os, random, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import knobs as K

NAME = {'bfs': 'Breadth-First', 'dfs': 'Depth-First', 'astar': 'A*', 'greedy': 'Greedy', 'wall': 'Wall Follower', 'both': 'Coin Flip'}
LINE = {'bfs': 'tries every path at once', 'dfs': 'follows one path to its end', 'astar': 'steps so far + distance left', 'greedy': 'always towards the exit',
        'wall': 'left hand on the wall', 'both': 'picks an open path at random'}
LINEUPS = ['bfs-dfs-astar-greedy', 'bfs-dfs-astar-wall', 'dfs-greedy-wall-astar', 'bfs-greedy-wall-both', 'dfs-both-astar-greedy', 'bfs-dfs-wall-both']
STEP = ((0, 1), (1, 0), (0, -1), (-1, 0))


def carve(q, seed, loops=0.03):
    """A q x q quarter (q odd, True = wall), carved depth-first with a few extra openings; way out at (q-1, q-2)."""
    r = random.Random(seed); g = np.ones((q, q), bool); st = [(1, 1)]; g[1, 1] = False
    while st:
        y, x = st[-1]; nb = [(y + 2 * dy, x + 2 * dx, dy, dx) for dy, dx in STEP if 0 < y + 2 * dy < q - 1 and 0 < x + 2 * dx < q - 1 and g[y + 2 * dy, x + 2 * dx]]
        if not nb: st.pop(); continue
        ny, nx, dy, dx = r.choice(nb); g[y + dy, x + dx] = g[ny, nx] = False; st.append((ny, nx))
    for _ in range(int(q * q * loops)):
        y, x = r.randrange(1, q - 1), r.randrange(1, q - 1)
        if (y % 2) != (x % 2): g[y, x] = False
    return g


def whole(quarter):
    """The full maze: the quarter in each corner, turned 90 degrees a time, a 3-cell cross between them, the exit in the
    middle. N = 2q + 3."""
    q = len(quarter); n = 2 * q + 3; g = np.ones((n, n), bool); one = np.ones((n, n), bool)
    one[:q, :q] = quarter
    one[q - 1, q - 2] = one[q, q - 2] = one[q, q - 1] = one[q, q] = False           # the quarter's last corridor, into the middle
    for k in range(4): g &= np.rot90(one, -k)
    g[q:q + 3, q:q + 3] = False
    return g


def search(g, start, goal, kind, seed=0):
    """(cells in the order the algorithm steps on them, the route it ends with). Runs on the quarter in the top left."""
    h = lambda p: abs(p[0] - goal[0]) + abs(p[1] - goal[1]); r = random.Random(seed)
    nb = lambda p: [(p[0] + dy, p[1] + dx) for dy, dx in STEP if 0 <= p[0] + dy < len(g) and 0 <= p[1] + dx < len(g) and not g[p[0] + dy, p[1] + dx]]
    prev = {start: None}; order = []
    if kind == 'wall':                                                              # left hand on the wall, a walker
        p, d = start, 0; order = [p]
        while p != goal and len(order) < 40 * len(g) ** 2:
            for t in (-1, 0, 1, 2):
                dy, dx = STEP[(d + t) % 4]; w = (p[0] + dy, p[1] + dx)
                if 0 <= w[0] < len(g) and 0 <= w[1] < len(g) and not g[w]:
                    d = (d + t) % 4; prev.setdefault(w, p); p = w; order.append(p); break
        route, seen = [], {}
        for c in order:                                                            # its walk with the loops cut out
            if c in seen: route = route[:seen[c] + 1]; seen = {v: j for j, v in enumerate(route)}
            else: seen[c] = len(route); route.append(c)
        return order, route
    if kind in ('astar', 'greedy'):
        cost = {start: 0}; pq = [(h(start), 0, start)]; seen = set(); t = 0
        while pq:
            _, _, p = heapq.heappop(pq)
            if p in seen: continue
            seen.add(p); order.append(p)
            if p == goal: break
            for w in nb(p):
                k = cost[p] + 1
                if k < cost.get(w, 1 << 30): cost[w] = k; prev[w] = p; t -= 1; heapq.heappush(pq, (h(w) + (k if kind == 'astar' else 0), t, w))
    else:
        dq = collections.deque([start])
        while dq:
            if kind == 'bfs': p = dq.popleft()
            elif kind == 'dfs': p = dq.pop()
            else: j = r.randrange(len(dq)); p = dq[j]; del dq[j]
            order.append(p)
            if p == goal: break
            ws = nb(p); r.shuffle(ws) if kind == 'dfs' else None
            for w in ws:
                if w not in prev: prev[w] = p; dq.append(w)
    route = []; p = goal
    while p is not None: route.append(p); p = prev.get(p)
    return order, route[::-1]


def turned(p, k, n):
    """A cell of the top-left quarter, in quarter k (turned clockwise k times about the middle)."""
    y, x = p
    for _ in range(k): y, x = x, n - 1 - y
    return [int(y), int(x)]


def left(g, goal):
    """Steps to the exit from every cell, the shortest way."""
    d = np.full(g.shape, -1, int); d[goal] = 0; dq = collections.deque([goal])
    while dq:
        p = dq.popleft()
        for dy, dx in STEP:
            w = (p[0] + dy, p[1] + dx)
            if 0 <= w[0] < len(g) and 0 <= w[1] < len(g) and not g[w] and d[w] < 0: d[w] = d[p] + 1; dq.append(w)
    return d


def draw_lots(lineup, q, seed, tries=260):
    """The maze: the winner is drawn from the line-up, then the seed where he wins by least, the lead changing hands."""
    r = random.Random(seed); want = r.choice(lineup); best = None
    start, goal = (1, 1), (q, q)
    for t in range(tries):
        s = r.randrange(1 << 30); g = whole(carve(q, s)); part = g.copy(); part[:, q + 1:] = True; part[q + 1:, :] = True; d = left(part, goal)
        if d[start] < 2.2 * q: continue                                             # too straight a way out
        runs = {nm: search(part, start, goal, nm, s) for nm in lineup}; steps = {nm: len(v[0]) for nm, v in runs.items()}
        a, b = sorted(lineup, key=lambda nm: steps[nm])[:2]; n = steps[a]
        if steps[a] == steps[b] or n < 4 * q: continue
        near = {nm: np.minimum.accumulate([d[p] for p in v[0][:n]]) for nm, v in runs.items()}
        pad = {nm: np.pad(v, (0, n - len(v)), 'edge') for nm, v in near.items()}; lead = np.argmin(np.stack([pad[nm] for nm in lineup]), 0)
        swaps = len([1 for x, y in zip(lead, lead[1:]) if x != y]); late = lineup[int(lead[int(n * 0.8)])] != a
        score = (a == want) * 3 + min(swaps, 6) * 0.35 + late * 1.2 - 3.0 * min(1.0, (steps[b] - n) / n)
        if best is None or score > best[0]: best = (score, g, runs, near, d, steps, swaps)
    return best[1:]


def plan(song_dir, seed, t0):
    import race3d as R
    r = random.Random(seed * 7919 + 13); lineup = K.pick('lineup', LINEUPS, r).split('-'); pal = K.pick('palette', sorted(R.PALETTES), r)
    q = int(K.pick('size', ['17', '21'], r, weights=[1, 1])); g, runs, near, dist, steps, swaps = draw_lots(lineup, q, seed); n = len(g)
    order = sorted(lineup, key=lambda nm: steps[nm]); total = steps[order[0]]; d0 = int(dist[1, 1]); c = R.Clock(song_dir, t0); sp = c.spec(seed, pal); lanes = []
    for j, nm in enumerate(lineup):
        cells = runs[nm][0][:total]
        lanes.append(dict(name=NAME[nm].upper(), line=LINE[nm], cells=[turned(p, j, n) for p in cells], pct=[round(100 * (1 - int(v) / d0)) for v in near[nm]], won=nm == order[0],
                          route=[turned(p, j, n) for p in runs[nm][1]] if nm == order[0] else []))
    sp.update(mode='maze', maze=[''.join('#' if v else '.' for v in row) for row in g], lanes=lanes, steps=total, tick=c.ticks(total))
    return sp, c.ts, dict(lineup=lineup, order=order, steps=steps, lead_changes=swaps)


if __name__ == '__main__':
    import race3d; race3d.cli(plan)
