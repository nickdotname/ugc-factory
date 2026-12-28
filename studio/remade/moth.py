"""IT EATS THE LIGHT: a maze of small lamps, a moth that eats them, and bats that can only go where it is dark. Everything is decided here first.

The rule that makes it a game: a bat will not enter a lit place. Every lamp the moth eats feeds it and opens the dark behind it, so it is always
building the bats' road. One big lamp stands unlit in the maze; the moth gets there as the song drops, and then everything is lit.
Real paths: the moth and each bat move one place a step, along the maze, by their own rules; whole games are tried until one has the bats
closest at the end without a catch."""
import collections, math, random
import numpy as np

NX, NY, PITCH = 10, 11, 4                                                      # places across and down, cells from one place to the next (a wall is 1 cell, a way 3)
GW, GH, C = NX * PITCH + 1, NY * PITCH + 1, 24.0


def maze(seed, lamp):
    """A maze with loops and no dead ends (the lamp's place keeps one way in). Returns {place: set of places}."""
    r = random.Random(seed); link = collections.defaultdict(set); near = lambda p: [(p[0] + a, p[1] + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= p[0] + a < NX and 0 <= p[1] + b < NY]; st = [(0, 0)]; seen = {(0, 0), lamp}
    while st:
        p = st[-1]; o = [q for q in near(p) if q not in seen]
        if not o: st.pop(); continue
        q = r.choice(o); link[p].add(q); link[q].add(p); seen.add(q); st.append(q)
    for p in sorted(link):
        if len(link[p]) < 2: o = [q for q in near(p) if q not in link[p] and q != lamp]; q = r.choice(o); link[p].add(q); link[q].add(p)
    for _ in range(9): p = r.choice(sorted(link)); o = [q for q in near(p) if q not in link[p] and q != lamp]; [(link[p].add(q), link[q].add(p)) for q in o[:1]]
    q = r.choice([q for q in near(lamp) if q in link]); link[lamp].add(q); link[q].add(lamp); return link


def cells(link):
    g = np.ones((GH, GW), np.uint8)
    for (x, y), o in link.items():
        g[y * PITCH + 1:y * PITCH + 4, x * PITCH + 1:x * PITCH + 4] = 0
        for a, b in o: x0, x1, y0, y1 = min(x, a), max(x, a), min(y, b), max(y, b); g[y0 * PITCH + 1:y1 * PITCH + 4, x0 * PITCH + 1:x1 * PITCH + 4] = 0
    return g


def far(link, a, ok=None):
    """Steps from a to everywhere, through places for which ok is true."""
    d = {a: 0}; q = collections.deque([a])
    while q:
        p = q.popleft()
        for o in link[p]:
            if o not in d and (ok is None or ok(o)): d[o] = d[p] + 1; q.append(o)
    return d


def game(link, lamp, start, roosts, n, r):
    """One whole game of n steps up to the lamp. Returns the places of the moth and of each bat, step by step, or None if it was caught or did not get there."""
    D = far(link, lamp); eaten = {start: 0}; m = [start]; bats = [[b] for b in roosts]; last = None
    for k in range(1, n + 1):
        p = m[-1]; left = n - k + 1; o = [q for q in link[p] if D[q] <= left - 1 and (q != lamp or left == 1) and (D[q] - left + 1) % 2 in (0, 1)]; o = [q for q in o if all(q != b[-1] for b in bats)]
        if not o: return None
        def want(q): return (2.2 if q not in eaten else 0) - (1.6 if q == last else 0) - .9 * sum(max(0, 2.2 - abs(q[0] - b[-1][0]) - abs(q[1] - b[-1][1])) for b in bats) + r.random() * 1.5 - (.12 * D[q] if left < 14 else 0) - (.8 * min(far_new(link, q, eaten), 6) / 6 if q in eaten else 0)
        q = max(o, key=want); last = p; m.append(q)
        if q != lamp: eaten.setdefault(q, k)
        for i, b in enumerate(bats):
            h = b[-1]; dark = lambda o: o in eaten and eaten[o] < k - 1
            if k < 6 + 5 * i or (k + i) % 5 == 0: b.append(h); continue                         # they wake one after another, and are a little slower than it
            d = far(link, q, lambda o: dark(o) or o == h) if h in link else {}; go = [o for o in link[h] if dark(o) and o in d and all(o != c[-1] for c in bats if c is not b)]; b.append(min(go, key=lambda o: d[o] + (.6 * r.random())) if go else h)
            if b[-1] == q or (b[-1] == p and h == q): return None
    return (m, bats, eaten) if m[-1] == lamp else None


def far_new(link, p, eaten):
    q = collections.deque([(p, 0)]); s = {p}
    while q:
        a, d = q.popleft()
        if a not in eaten: return d
        for o in link[a]:
            if o not in s: s.add(o); q.append((o, d + 1))
    return 9


def find(seed, n, tries=9000):
    best = None; r = random.Random(seed)
    for t in range(tries):
        if t % 60 == 0: lamp = (r.randint(5, 8), r.randint(2, 4)); link = maze(seed * 100 + t, lamp); start = (r.randint(1, 3), NY - r.randint(2, 3)); roosts = [(r.randint(0, 2), r.randint(4, 6)), (r.randint(5, NX - 1), r.randint(7, NY - 1)), (r.randint(3, 8), r.randint(0, 3))]
        if start in roosts or lamp in roosts or any(abs(b[0] - lamp[0]) + abs(b[1] - lamp[1]) < 3 or abs(b[0] - start[0]) + abs(b[1] - start[1]) < 3 for b in roosts) or len(set(roosts)) < 3: continue
        g = game(link, lamp, start, roosts, n, r)
        if not g: continue
        m, bats, eaten = g; gap = lambda k: min([far(link, m[k]).get(b[k], 99) for b in bats]); end = np.mean([min(6, gap(k)) for k in range(n - 6, n)]); mid = np.mean([min(8, gap(k)) for k in range(14, n - 8, 3)]); moved = sum(b[0] != b[-1] for b in bats); wk = np.mean([next((k for k in range(len(b)) if b[k] != b[0]), n) for b in bats]) / n; s = len(eaten) * .07 - 2.2 * end - .5 * mid + 1.6 * moved - 5 * wk
        if best is None or s > best[0]: best = (s, link, lamp, m, bats, eaten, dict(eaten=len(eaten), end=round(float(end), 1), mid=round(float(mid), 1), wake=round(float(wk), 2), awake=moved, tries=t))
    if best is None: raise SystemExit(3)
    return best[1:]


def flee(link, lamp, m, bats, k, r):
    """After the lamp: k more steps. The bats run from it, it runs after the nearest."""
    m, bats = list(m), [list(b) for b in bats]
    for _ in range(k):
        d = far(link, m[-1])
        for b in bats: b.append(max(list(link[b[-1]]) + [b[-1]], key=lambda o: d.get(o, 0) + .3 * r.random()))
        t = min(bats, key=lambda b: d.get(b[-1], 99))[-1]; e = far(link, t); m.append(min(link[m[-1]], key=lambda o: e.get(o, 99)))
    return m, bats
