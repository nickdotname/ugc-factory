"""Algorithms Fight (algorithm.races, style `fight`): the simulation, apart from any drawing or audio so it can be
tested on its own.

Several algorithms start on one grid at once and claim cells. The rules, the same for everyone:

  * a round gives every algorithm exactly one claim (the order rotates each round, so nobody always goes first);
  * a claimed cell is owned for good: nobody can take it, walk through it or claim past it (collisions block);
  * every claim touches the claimer's own territory (4-neighbours), so a territory is always one connected piece;
  * moving over your own ground costs nothing, but a walker (random walk, Levy flight) only gets MOVES moves to find
    a free cell for a claim; one that runs out loses that claim.

So the outcome comes from the strategy and the start, never from speed. What each one does (STRATEGIES):

  bfs       first-in first-out from the start: claims everything one step away, then two steps... (a diamond)
  dfs       randomised depth-first search on a two-cell lattice: carves maze corridors (corridor cell + room cell,
            two claims a move), backs up along its stack when stuck; the walls between its corridors stay unclaimed
  walk      a random walk: a random neighbour every move, own ground or free; it claims the free cells it lands on
  open      greedy: steps to the free neighbour with the most free cells around it (9 x 9), backs up when stuck
  astar     A* toward the middle of the arena (f = g + Manhattan distance, ties to the smaller h); once the middle is reached (or taken)
            it claims the free cells nearest the middle first
  spiral    sweeps outward ring by ring (octagonal rings), each ring clockwise from twelve o'clock
  frontier  frontier-based exploration: claims a free neighbour if it has one, else hops to the nearest frontier cell
  voronoi   claims first the cells most clearly closer to its own start than to any rival's (its Voronoi cell)
  wall      a wall follower: left hand on the wall (arena edge, rivals and its own trail count as wall), backs up its
            trail when boxed in
  levy      a Levy flight: straight dashes in random directions, lengths heavy-tailed (Pareto, alpha 1.5)

Everything is decided by the seed: `run(...)` returns the owner of every cell, the round it was claimed in, and each
algorithm's position after every round.
"""
import heapq, math, random
from collections import deque

import numpy as np

STRATEGIES = ['bfs', 'dfs', 'walk', 'open', 'astar', 'spiral', 'frontier', 'voronoi', 'wall', 'levy']
NAME = {'bfs': 'BFS Flood', 'dfs': 'DFS Maze', 'walk': 'Random Walk', 'open': 'Most Open', 'astar': 'A* to Centre',
        'spiral': 'Spiral', 'frontier': 'Frontier Hop', 'voronoi': 'Voronoi', 'wall': 'Wall Follower', 'levy': 'Lévy Flight'}
LINE = {'bfs': 'grows one step out at a time',
        'dfs': 'digs deep, backs up when stuck',
        'walk': 'random steps, keeps what it lands on',
        'open': 'heads for the most open space',
        'astar': 'beelines to the middle, grows from it',
        'spiral': 'sweeps outward, ring by ring, clockwise',
        'frontier': 'fills nearby, hops to the nearest gap',
        'voronoi': "takes what's closer to it than anyone",
        'wall': 'left hand on the wall, always',
        'levy': 'long random dashes, then short ones'}
WALKERS = {'dfs', 'walk', 'open', 'frontier', 'wall', 'levy'}       # the ones with a head worth drawing
MOVES = 1500
D4 = ((-1, 0), (0, 1), (1, 0), (0, -1))                              # up, right, down, left (clockwise)


# ---- arenas ---------------------------------------------------------------------------------------------------------
def arena(shape, n, seed):
    """Open cells (True) of an n x n arena: circle, square, ring, maze (a square with walls) or rocks (a circle with
    boulders)."""
    yy, xx = np.mgrid[0:n, 0:n]; c = (n - 1) / 2.0; r = np.hypot(yy - c, xx - c)
    R = n / 2.0 - 0.5
    if shape == 'square': return np.ones((n, n), bool)
    disc = r <= R
    if shape == 'circle': return disc
    if shape == 'ring': return disc & (r >= R * 0.34)
    rng = random.Random(seed * 31 + 7)
    if shape == 'rocks':
        m = disc.copy()
        for _ in range(rng.randint(9, 14)):
            a = rng.uniform(0, 2 * math.pi); d = rng.uniform(0.0, 0.85) * R; rr = rng.uniform(0.035, 0.08) * n
            cy, cx = c + d * math.sin(a), c + d * math.cos(a)
            m &= np.hypot(yy - cy, xx - cx) > rr
        return m
    if shape == 'maze':                     # a coarse maze of rooms, plenty of extra doors: walls to work round, never a dead arena
        k = 8; cell = n / k; t = max(2, int(round(n / 90)))
        walls = np.zeros((n, n), bool)
        h = [[True] * k for _ in range(k + 1)]; v = [[True] * (k + 1) for _ in range(k)]      # h[i][j]: wall above room (i, j)
        seen = {(0, 0)}; st = [(0, 0)]
        while st:
            i, j = st[-1]; nb = [(i + di, j + dj) for di, dj in D4 if 0 <= i + di < k and 0 <= j + dj < k and (i + di, j + dj) not in seen]
            if not nb: st.pop(); continue
            a, b = rng.choice(nb); seen.add((a, b)); st.append((a, b))
            if a != i: h[max(a, i)][j] = False
            else: v[i][max(b, j)] = False
        for i in range(1, k):
            for j in range(k):
                if h[i][j] and rng.random() < 0.45: h[i][j] = False
        for i in range(k):
            for j in range(1, k):
                if v[i][j] and rng.random() < 0.45: v[i][j] = False
        for i in range(1, k):
            y = int(round(i * cell))
            for j in range(k):
                if h[i][j]: walls[y - t // 2:y - t // 2 + t, int(round(j * cell)):int(round((j + 1) * cell)) + t // 2 + 1] = True
        for i in range(k):
            for j in range(1, k):
                x = int(round(j * cell))
                if v[i][j]: walls[int(round(i * cell)):int(round((i + 1) * cell)) + t // 2 + 1, x - t // 2:x - t // 2 + t] = True
        return ~walls
    raise ValueError(shape)


def largest(open_):
    """Only the largest connected piece of open ground (a rock ring can wall off a cell or two nobody could reach)."""
    h, w = open_.shape; lab = np.zeros(open_.shape, np.int32); best, size, cur = 0, 0, 0
    for y0, x0 in zip(*np.nonzero(open_)):
        if lab[y0, x0]: continue
        cur += 1; lab[y0, x0] = cur; st = [(y0, x0)]; m = 0
        while st:
            y, x = st.pop(); m += 1
            for dy, dx in D4:
                q = (y + dy, x + dx)
                if 0 <= q[0] < h and 0 <= q[1] < w and open_[q] and not lab[q]: lab[q] = cur; st.append(q)
        if m > size: best, size = cur, m
    return lab == best


def starts(open_, k, layout, seed):
    """k start cells on open ground: corners (on a ring at 45-degree steps, k spread evenly from a diagonal), cross (from
    twelve o'clock) or scatter (random, far apart). Each is moved to the nearest open cell."""
    n = open_.shape[0]; c = (n - 1) / 2.0; rng = random.Random(seed * 17 + 3)
    if layout == 'scatter':                 # far apart, but never hard against the edge or a wall (8 cells of room all round)
        room = open_.copy()
        for _ in range(8): room[1:] &= room[:-1].copy(); room[:-1] &= room[1:].copy(); room[:, 1:] &= room[:, :-1].copy(); room[:, :-1] &= room[:, 1:].copy()
        yy, xx = np.mgrid[0:n, 0:n]; room &= np.hypot(yy - c, xx - c) <= n * 0.40
        oy, ox = np.nonzero(room if room.sum() > 4 * k else open_); best = None
        for _ in range(60):
            idx = [rng.randrange(len(oy)) for _ in range(k)]; P = [(oy[i], ox[i]) for i in idx]
            d = min(math.hypot(a[0] - b[0], a[1] - b[1]) for i, a in enumerate(P) for b in P[i + 1:])
            if best is None or d > best[0]: best = (d, P)
        pts = best[1]
    else:
        a0 = -math.pi * 3 / 4 if layout == 'corners' else -math.pi / 2
        rad = n * (0.30 if layout == 'corners' else 0.32)
        pts = [(c + rad * math.sin(a0 + 2 * math.pi * j / k), c + rad * math.cos(a0 + 2 * math.pi * j / k)) for j in range(k)]
    oy, ox = np.nonzero(open_)
    out = []
    for y, x in pts:
        d = (oy - y) ** 2 + (ox - x) ** 2
        for p in out: d = np.where((oy == p[0]) & (ox == p[1]), 1e18, d)
        i = int(np.argmin(d)); out.append((int(oy[i]), int(ox[i])))
    return out


# ---- the competitors ------------------------------------------------------------------------------------------------
class Board:
    def __init__(self, open_):
        self.open = open_; self.h, self.w = open_.shape; self.n = max(self.h, self.w)
        self.owner = np.full(open_.shape, -1, np.int16); self.round = np.full(open_.shape, -1, np.int32)
    def free(self, y, x): return 0 <= y < self.h and 0 <= x < self.w and self.open[y, x] and self.owner[y, x] < 0
    def mine(self, y, x, k): return 0 <= y < self.h and 0 <= x < self.w and self.owner[y, x] == k
    def nbrs(self, y, x):
        for dy, dx in D4:
            yield y + dy, x + dx


class Algo:
    """One competitor. claim() takes one free cell next to its territory (or returns None) and moves its head."""
    def __init__(self, k, kind, start, board, ctx, rng):
        self.k, self.kind, self.b, self.ctx, self.rng = k, kind, board, ctx, rng
        self.head = start; self.start = start
        self.cells = 0
    def take(self, y, x, rnd):
        b = self.b; assert b.owner[y, x] < 0 and b.open[y, x]
        b.owner[y, x] = self.k; b.round[y, x] = rnd; self.cells += 1; self.head = (y, x); self.after(y, x)
        return (y, x)
    def after(self, y, x): pass
    def first(self, rnd): return self.take(*self.start, rnd)


class Priority(Algo):
    """Claims the frontier cell (free, next to its territory) with the lowest priority: bfs, astar, spiral, voronoi."""
    def __init__(self, *a):
        super().__init__(*a); self.heap = []; self.queued = np.zeros(self.b.open.shape, bool); self.t = 0
        self.g = {self.start: 0}; self.mode = 0
        n = self.b.n; c = self.ctx['centre']; self.goal = c
    def prio(self, y, x, g):
        sy, sx = self.start
        if self.kind == 'bfs': return (g, self.t)
        if self.kind == 'spiral':
            dy, dx = abs(y - sy), abs(x - sx); d8 = max(dy, dx) + (math.sqrt(2) - 1) * min(dy, dx)
            ang = math.atan2(x - sx, -(y - sy)) % (2 * math.pi)        # 0 at twelve o'clock, growing clockwise on screen
            return (int(d8), ang)
        if self.kind == 'voronoi':
            own = math.hypot(y - sy, x - sx); riv = min(math.hypot(y - ry, x - rx) for ry, rx in self.ctx['rivals'][self.k])
            return (own - riv, own)
        if self.kind == 'astar':
            gy, gx = self.goal
            if self.mode == 0: h = abs(y - gy) + abs(x - gx); return (g + h, h)      # Manhattan: exact on an open 4-grid
            return (math.hypot(y - gy, x - gx), 0)
        raise ValueError(self.kind)
    def after(self, y, x):
        g = self.g.get((y, x), 0)
        if self.kind == 'astar' and self.mode == 0 and (y, x) == self.goal: self.switch()
        for q in self.b.nbrs(y, x):
            if self.b.free(*q) and not self.queued[q]:
                self.queued[q] = True; self.t += 1; self.g[q] = g + 1; heapq.heappush(self.heap, (self.prio(q[0], q[1], g + 1), self.t, q))
    def switch(self):
        """A*: the middle is reached (or someone else has it): from now on, the free cells nearest the middle first."""
        self.mode = 1; self.heap = [(self.prio(q[0], q[1], 0), t, q) for _, t, q in self.heap]; heapq.heapify(self.heap)
    def claim(self, rnd):
        if self.kind == 'astar' and self.mode == 0 and self.b.owner[self.goal] >= 0 and self.b.owner[self.goal] != self.k: self.switch()
        while self.heap:
            _, _, q = heapq.heappop(self.heap)
            if self.b.free(*q): return self.take(*q, rnd)
        return None


class DFS(Algo):
    """Randomised depth-first carving on the lattice of cells an even number of steps from the start: a move claims the
    cell between (one claim) and the room beyond (the next claim)."""
    def __init__(self, *a):
        super().__init__(*a); self.stack = [self.start]; self.pending = None
    def claim(self, rnd):
        b = self.b
        if self.pending is not None:
            q, self.pending = self.pending, None
            if b.free(*q): self.stack.append(q); return self.take(*q, rnd)
        while self.stack:
            y, x = self.stack[-1]
            opts = [(y + dy, x + dx, y + 2 * dy, x + 2 * dx) for dy, dx in D4 if b.free(y + dy, x + dx) and b.free(y + 2 * dy, x + 2 * dx)]
            if not opts: self.stack.pop(); continue                    # dead end: back up (a stack pop, no claim spent)
            my, mx, ry, rx = self.rng.choice(opts); self.pending = (ry, rx)
            return self.take(my, mx, rnd)
        return None


class Open(Algo):
    """Greedy: of its head's free neighbours, the one with the most free cells in the 9 x 9 square around it; backs up
    its trail when boxed in."""
    R = 4
    def __init__(self, *a):
        super().__init__(*a); self.stack = [self.start]
    def room(self, y, x):
        b = self.b; r = self.R; y0, x0 = max(0, y - r), max(0, x - r)
        return int((b.open[y0:y + r + 1, x0:x + r + 1] & (b.owner[y0:y + r + 1, x0:x + r + 1] < 0)).sum())
    def claim(self, rnd):
        while self.stack:
            y, x = self.stack[-1]
            opts = [q for q in self.b.nbrs(y, x) if self.b.free(*q)]
            if not opts: self.stack.pop(); continue
            sc = [(self.room(*q), self.rng.random(), q) for q in opts]; q = max(sc)[2]
            self.stack.append(q); return self.take(*q, rnd)
        return None


class Wall(Algo):
    """Left-hand rule: turn left if it can, else straight, else right; arena edge, rivals and its own trail are all
    wall. Boxed in, it backs up its trail (free) to the last place with a way on, keeping the heading it came in with."""
    def __init__(self, *a):
        super().__init__(*a); self.stack = [(self.start, 0)]; self.d = self.rng.randrange(4)
    def claim(self, rnd):
        b = self.b
        while self.stack:
            y, x = self.stack[-1][0]
            for turn in (-1, 0, 1, 2):                                   # left, straight, right, then turn round
                nd = (self.d + turn) % 4; q = (y + D4[nd][0], x + D4[nd][1])
                if b.free(*q):
                    self.d = nd; self.stack.append((q, nd)); return self.take(*q, rnd)
            self.stack.pop()                                             # boxed in: back up (free), facing the way it came
            if self.stack: self.d = self.stack[-1][1]; self.head = self.stack[-1][0]
        return None


class Frontier(Algo):
    """Frontier-based exploration: a random free neighbour of its head if there is one, else a hop (over its own
    ground) to the frontier cell nearest the head."""
    def __init__(self, *a):
        super().__init__(*a); self.front = set()
    def after(self, y, x):
        self.front.discard((y, x))
        for q in self.b.nbrs(y, x):
            if self.b.free(*q): self.front.add(q)
    def claim(self, rnd):
        y, x = self.head; opts = [q for q in self.b.nbrs(y, x) if self.b.free(*q)]
        if opts: return self.take(*self.rng.choice(opts), rnd)
        self.front = {q for q in self.front if self.b.free(*q)}
        if not self.front: return None
        F = np.array(sorted(self.front)); d = (F[:, 0] - y) ** 2 + (F[:, 1] - x) ** 2
        q = tuple(int(v) for v in F[int(np.argmin(d))]); return self.take(*q, rnd)


class Walk(Algo):
    """A random walk: each move to a random neighbour that is free or its own (moves over its own ground are free, up
    to MOVES a claim); the free cell it lands on is claimed."""
    def claim(self, rnd):
        b = self.b; y, x = self.head; own, op, h, w, k, rr = b.owner, b.open, b.h, b.w, self.k, self.rng.random
        for _ in range(MOVES):
            opts = [(y + dy, x + dx) for dy, dx in D4 if 0 <= y + dy < h and 0 <= x + dx < w and op[y + dy, x + dx] and own[y + dy, x + dx] in (-1, k)]
            if not opts: return None
            y, x = opts[int(rr() * len(opts))]
            if own[y, x] < 0: return self.take(y, x, rnd)
        self.head = (y, x); return None


class Levy(Algo):
    """A Levy flight: a random direction, a length drawn from a Pareto distribution (alpha 1.5, at least 1, at most the
    arena), walked cell by cell in a straight line; free cells on the way are claimed (one a claim), its own ground is
    crossed for free (up to MOVES a claim), a wall or a rival ends the dash."""
    ALPHA = 1.5
    def __init__(self, *a):
        super().__init__(*a); self.dash = None
    def new(self):
        a = self.rng.uniform(0, 2 * math.pi); L = min(self.b.n, int((1 - self.rng.random()) ** (-1 / self.ALPHA)))
        self.dash = [self.head[0] + 0.5, self.head[1] + 0.5, math.sin(a), math.cos(a), max(1, L)]
    def claim(self, rnd):
        b = self.b
        for _ in range(MOVES):
            if self.dash is None or self.dash[4] <= 0: self.new()
            fy, fx, sy, sx, left = self.dash; cy, cx = self.head
            # the next cell along the line (step until it changes cell; a diagonal crossing goes through a side cell)
            while True:
                fy += sy * 0.5; fx += sx * 0.5; q = (int(math.floor(fy)), int(math.floor(fx)))
                if q != (cy, cx): break
            if q[0] != cy and q[1] != cx:                               # moved diagonally: go through a 4-neighbour
                side = (q[0], cx) if (b.free(q[0], cx) or b.mine(q[0], cx, self.k)) else (cy, q[1])
                q, fy, fx = side, side[0] + 0.5, side[1] + 0.5
            self.dash = [fy, fx, sy, sx, left - 1]
            if b.free(*q): return self.take(*q, rnd)
            if b.mine(q[0], q[1], self.k): self.head = q; continue
            self.dash = None                                            # wall or rival: this dash is over
        return None


KIND = {'bfs': Priority, 'astar': Priority, 'spiral': Priority, 'voronoi': Priority, 'dfs': DFS, 'open': Open,
        'wall': Wall, 'frontier': Frontier, 'walk': Walk, 'levy': Levy}


class Result:
    def __init__(self, **kw): self.__dict__.update(kw)
    def counts(self, rnd):
        """Cells each competitor owns after round rnd (inclusive)."""
        m = (self.round >= 0) & (self.round <= rnd)
        return np.bincount(self.owner[m].astype(np.int64), minlength=len(self.lineup))[:len(self.lineup)]
    def shares(self, rnd):
        """Each competitor's share of the arena's open cells (0..1) after round rnd; they sum to the claimed share."""
        return self.counts(rnd) / float(self.open.sum())


def run(lineup, shape='circle', n=200, layout='corners', seed=1, max_rounds=None, open_=None, start_cells=None):
    """Play the whole fight. Returns a Result: open, owner (-1 unclaimed), round (claim round or -1), heads[r][k]
    (each competitor's head after round r), rounds (the last round anything was claimed), starts, lineup."""
    op = largest(arena(shape, n, seed)) if open_ is None else open_
    b = Board(op); hh, ww = op.shape
    st = start_cells or starts(op, len(lineup), layout, seed)
    oy, ox = np.nonzero(op); c = (float(oy.mean()), float(ox.mean()))
    d = (oy - (hh - 1) / 2.0) ** 2 + (ox - (ww - 1) / 2.0) ** 2; centre = (int(oy[np.argmin(d)]), int(ox[np.argmin(d)]))
    ctx = dict(centre=centre, rivals={k: [s for j, s in enumerate(st) if j != k] for k in range(len(lineup))})
    algos = [KIND[kind](k, kind, st[k], b, ctx, random.Random(seed * 1000 + k * 77 + 5)) for k, kind in enumerate(lineup)]
    heads = []
    for a in algos: a.first(0)
    heads.append([a.head for a in algos])
    total = int(op.sum()); cap = max_rounds or total; quiet = 0; last = 0; rnd = 0
    done = [False] * len(algos); missed = [False] * len(algos)
    while rnd < cap:
        rnd += 1; got = 0; m = len(algos)
        for j in range(m):
            i = (j + rnd) % m
            if done[i]: continue
            if algos[i].claim(rnd) is not None: got += 1
            else: missed[i] = True
        heads.append([a.head for a in algos])
        if got: last = rnd; quiet = 0
        else:
            quiet += 1
            if quiet > 40: break
        if rnd % 25 == 0:                       # a competitor with no free cell next to its ground can never claim again
            for i in range(m):
                if missed[i] and not done[i]: done[i] = not _reachable(b, i); missed[i] = False
            if all(done): break
    return Result(open=op, owner=b.owner, round=b.round, heads=np.array(heads[:last + 1], np.int16), rounds=last,
                  starts=st, lineup=list(lineup), centre=centre)


def _reachable(b, k):
    """Is any free cell next to competitor k's territory?"""
    free = b.open & (b.owner < 0); own = b.owner == k
    nb = np.zeros_like(own)
    nb[1:] |= own[:-1]; nb[:-1] |= own[1:]; nb[:, 1:] |= own[:, :-1]; nb[:, :-1] |= own[:, 1:]
    return bool((free & nb).any())
