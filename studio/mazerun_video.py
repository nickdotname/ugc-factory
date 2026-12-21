#!/usr/bin/env python3
"""Algorithm Races (algorithm.races), style `mazerun`: four algorithms, one maze, one way out (2026-12-21 review).

    python studio/mazerun_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1": t0 picks the start bar)
    python studio/mazerun_video.py SONG_DIR SEED SHEET.png --frames 0,200,400
    CQ_KNOBS='{"lineup":"bfs-dfs-astar-wall"}' forces knobs.

Why: `race`'s mazes were the page's best subject (1,431 median, n=18, against 213 for sorting) but drawn as three
strips 90 px high, with the result a page of text. Here the whole screen is one maze. It is one quarter-maze turned
four times about the middle, so every algorithm searches exactly the same maze from its own corner and nobody has an
easier side; the exit is the middle. One step each a tick. First to the middle wins, on a bar line near the end.

What is real: every lit cell is a step the named algorithm took (search() below runs them). What is chosen: the maze.
Of the seeds tried, one is kept where the first two arrive close together and the lead changes hands on the way, and
the winner is drawn first from the line-up, so A* does not win every night. The bars are how close each one's best
cell is to the exit, by the shortest way through the maze.

Knobs: lineup (the subject), palette, size (the quarter's side in cells). No voice, no end card over the result (OWN_CREDIT).
"""
import collections, heapq, json, math, os, random, sys
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, 'mathviz'), os.path.join(HERE, 'csviz')): sys.path.insert(0, p)
import knobs as K
import core
from core import W, H, FPS, C
import fight_video as FV

NAME = {'bfs': 'Breadth-First', 'dfs': 'Depth-First', 'astar': 'A*', 'greedy': 'Greedy', 'wall': 'Wall Follower', 'both': 'Coin Flip'}
LINE = {'bfs': 'tries every path at once', 'dfs': 'follows one path to its end', 'astar': 'steps so far + distance left', 'greedy': 'always towards the exit',
        'wall': 'left hand on the wall', 'both': 'picks an open path at random'}
LINEUPS = ['bfs-dfs-astar-greedy', 'bfs-dfs-astar-wall', 'dfs-greedy-wall-astar', 'bfs-greedy-wall-both', 'dfs-both-astar-greedy', 'bfs-dfs-wall-both']
PALETTES = FV.PALETTES
INTRO, PX, Y0 = 4, 860, 430                    # beats before GO; the maze's side in pixels; its top
WALL, FLOOR = (62, 74, 104), (15, 19, 29)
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


class Run(FV.Fight):
    """The maze race on fight's stage: the same clock, sound, finish and output (studio/fight_video.py)."""
    def __init__(self, song_dir, seed, t0):
        self.song_dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir)); r = random.Random(seed * 7919 + 13)
        self.lineup = K.pick('lineup', LINEUPS, r).split('-'); self.palette = K.pick('palette', sorted(PALETTES), r)
        self.q = int(K.pick('size', ['25', '31'], r, weights=[2, 1]))
        self.g, runs, near, self.dist, self.steps, self.swaps = draw_lots(self.lineup, self.q, seed)
        self.runs = [runs[nm] for nm in self.lineup]; self.near = [near[nm] for nm in self.lineup]
        self.cols = [np.array(c, np.float32) for c in PALETTES[self.palette]]
        self.order = sorted(range(4), key=lambda j: self.steps[self.lineup[j]]); self.win = self.order[0]; self.total = self.steps[self.lineup[self.win]]
        self.clock(song_dir, t0)
        b = self.bpos; w = 1 + 1.2 * self.kick + 0.7 * self.snare + 1.0 * np.exp(-6 * np.mod(b, 4.0))
        u = np.clip((b - INTRO) / max(1, self.land - INTRO), 0, 1); w *= np.clip((b - INTRO), 0, 1) * (b < self.land) * (1.25 - 0.55 * u)   # the last stretch slows
        cum = np.cumsum(w); cum /= max(cum[-1], 1e-9); self.tick = np.floor(cum * self.total).astype(int); self.tick[b >= self.land] = self.total
        n = len(self.g); self.cell = PX // n; self.px = self.cell * n; self.ax0 = (W - self.px) // 2; self.ay0 = Y0
        fr = self.frame; self.vig = np.repeat(np.clip(fr.vig * 255, 0, 255).astype(np.uint8), 3, 2)
        gr = [cv2.resize(fr.grain[k, ..., 0], (W, H), interpolation=cv2.INTER_NEAREST) for k in range(4)]
        self.grain_p = [np.repeat(np.clip(x, 0, 255).astype(np.uint8)[..., None], 3, 2) for x in gr]; self.grain_n = [np.repeat(np.clip(-x, 0, 255).astype(np.uint8)[..., None], 3, 2) for x in gr]

    def clock(self, song_dir, t0):
        import soundfile as sf
        audio = FV.audio; song = self.song = FV._json(os.path.join(song_dir, 'song.json')); spb = 60.0 / song['tempo']; self.race, self.hold = FV.lengths(spb)
        self.land = INTRO + self.race; nb = self.beats = self.land + self.hold; dur = sf.info(os.path.join(song_dir, 'master.ogg')).duration
        last = math.floor((audio.beat_of_time(song, dur) - nb - 1) / 4) * 4; b0 = max(0, min(int(math.ceil(audio.beat_of_time(song, t0) / 4.0 - 1e-6) * 4), last))
        self.b0 = b0; self.ts = audio.time_of_beat(song, b0); self.te = audio.time_of_beat(song, b0 + nb); self.nf = int(round((self.te - self.ts) * FPS))
        self.bpos = np.array([audio.beat_of_time(song, self.ts + i / FPS) - b0 for i in range(self.nf)])
        a = audio.load(self.slug, self.ts, self.te)
        self.kick = audio.hits(a['kicks'], self.nf, 8.0) if len(a.get('kicks', [])) else np.zeros(self.nf)
        self.snare = audio.hits(a['snares'], self.nf, 9.0) if len(a.get('snares', [])) else np.zeros(self.nf)
        self.credit = FV.credit(song_dir); self.frame = core.Frame(1)

    def turned(self, p, k):
        """A cell of the top-left quarter, in quarter k (turned clockwise k times about the middle)."""
        y, x = p; n = len(self.g)
        for _ in range(k): y, x = x, n - 1 - y
        return y, x

    def maze(self, i):
        n = len(self.g); b = float(self.bpos[i]); done = b >= self.land; T = int(self.tick[i])
        img = np.empty((n, n, 3), np.float32); img[:] = FLOOR; q = self.q
        for j, (ys, xs) in enumerate(((slice(0, q + 1),) * 2, (slice(0, q + 1), slice(q + 2, n)), (slice(q + 2, n),) * 2, (slice(q + 2, n), slice(0, q + 1)))): img[ys, xs] += self.cols[j] * 0.10   # each corner in its colour, from frame 0
        for j, (order, route) in enumerate(self.runs):
            m = min(T, len(order)); fade = 0.35 if done and j != self.win else 1.0
            for k in range(m):
                p = self.turned(order[k], j); img[p] = np.maximum(img[p] if img[p].sum() > 160 else 0, self.cols[j] * (0.42 + 0.58 * math.exp(-(m - k) / 26.0)) * fade)
        if done:
            route = self.runs[self.win][1]; m = int(min(1.0, (b - self.land) / 1.0) * len(route))
            for p in route[:m]: img[self.turned(p, self.win)] = (255, 255, 255)
        img[self.g] = np.array(WALL, np.float32) * (1 + 0.35 * float(self.kick[i]))
        return img

    def picture(self, i):
        fr = self.frame; c = fr.begin(); b = float(self.bpos[i]); done = b >= self.land; T = int(self.tick[i]); kick = float(self.kick[i])
        fr.surf.flush(); big = cv2.resize(np.clip(self.maze(i)[..., ::-1], 0, 255).astype(np.uint8), (self.px, self.px), interpolation=cv2.INTER_NEAREST)
        fr.a[self.ay0:self.ay0 + self.px, self.ax0:self.ax0 + self.px, :3] = big; fr.surf.mark_dirty()
        at = lambda p: (self.ax0 + (p[1] + 0.5) * self.cell, self.ay0 + (p[0] + 0.5) * self.cell)
        X, Y = at((self.q + 1, self.q + 1)); rad = self.cell * (1.9 + 0.35 * kick); col = tuple(int(v) for v in self.cols[self.win]) if done else C['yellow']
        c.arc(X, Y, rad, 0, 2 * math.pi); core.fill(c, col); c.arc(X, Y, rad + 7 + 5 * math.sin(b * math.pi) ** 2, 0, 2 * math.pi); core.stroke(c, col, 4)
        for j, (order, _) in enumerate(self.runs):                                 # each one's head
            hx, hy = at(self.turned(order[min(max(T - 1, 0), len(order) - 1)], j)); cj = tuple(int(v) for v in self.cols[j]); a = 1.0 if not done or j == self.win else 0.4
            if not T: c.arc(hx, hy, self.cell * 1.7 + 9 * math.sin(b * math.pi) ** 2, 0, 2 * math.pi); core.stroke(c, cj, 6)
            c.arc(hx, hy, self.cell * 0.95, 0, 2 * math.pi); core.fill(c, C['white'], a); c.arc(hx, hy, self.cell * 0.95, 0, 2 * math.pi); core.stroke(c, cj, 5)
        core.text(c, 'the same maze, four ways', W / 2, 262, 'sans', 34, C['grey'])
        core.text(c, 'who reaches the middle first?', W / 2, 330, 'bold', 64, C['white'], scale=1 + 0.02 * kick)
        core.text(c, '\u266a', 110, 394, 'sym', 24, C['grey'], 0.95, 'l'); core.text(c, self.credit[2:], 138, 394, 'sans', 24, C['grey'], 0.95, 'l')
        core.text(c, 'STEP %04d' % T, 970, 394, 'mono', 24, C['grey'], 0.95, 'r')
        # the standings: a bar each in its own corner's order (the two on the left are the maze's left corners)
        d0 = float(self.dist[1, 1]); now = [self.near[j][min(max(T - 1, 0), len(self.near[j]) - 1)] if T else d0 for j in range(4)]
        lead = min(range(4), key=lambda j: now[j]); top = self.ay0 + self.px + 26; cw, ch = 423, 92
        for j, slot in enumerate((0, 1, 3, 2)):
            cj = tuple(int(v) for v in self.cols[j]); x = 110 + (slot % 2) * (cw + 14); y = top + (slot // 2) * (ch + 12); hot = (j == self.win) if done else (T > 0 and j == lead); a = 1.0 if not done or hot else 0.45
            core.rrect(c, x, y, cw, ch, 14); core.fill(c, core.mixc((20, 25, 37), cj, 0.20 if hot else 0.0), 0.97)
            if hot: core.rrect(c, x, y, cw, ch, 14); core.stroke(c, cj, 3.5)
            core.text(c, NAME[self.lineup[j]], x + 18, y + 30, 'bold', 34, C['white'], a, 'l')
            place = {0: '1st', 1: '2nd', 2: '3rd', 3: '4th'}[sorted(range(4), key=lambda v: (now[v], self.steps[self.lineup[v]])).index(j)]
            if T: core.text(c, place if not done or j == self.win else '%d to go' % now[j], x + cw - 16, y + 30, 'bold', 30, cj, a, 'r')
            if not T: core.text(c, LINE[self.lineup[j]], x + 18, y + 66, 'sans', 24, C['grey'], 1.0, 'l'); continue
            core.rrect(c, x + 18, y + 58, cw - 36, 16, 8); core.fill(c, (36, 43, 62)); u = 1 - now[j] / d0
            if u > 0.02: core.rrect(c, x + 18, y + 58, max(16, (cw - 36) * u), 16, 8); core.fill(c, cj, a)
        mx, my = W / 2, self.ay0 + self.px * 0.27
        if INTRO <= b < INTRO + 0.9:
            e = core.out_back((b - INTRO) / 0.3); core.text(c, 'GO', mx, my, 'bold', 170, C['yellow'], 1 - core.out_cubic((b - INTRO - 0.5) / 0.4), scale=max(0.05, e))
        if done:
            e = core.out_back((b - self.land) / 0.35); s = NAME[self.lineup[self.win]] + ' wins'; sz = 76
            while core.text_w(s, 'bold', sz) > 640: sz -= 2
            core.rrect(c, mx - 360, my - 66, 720, 132, 30); core.fill(c, (8, 10, 16), 0.9 * min(1, e)); core.text(c, s, mx, my, 'bold', sz, tuple(int(v) for v in self.cols[self.win]), min(1, e), scale=max(0.05, e))
        out = self.finish(i); tail = self.nf - i
        if tail <= 9:
            if not hasattr(self, '_f0'): self._f0 = self.picture(0).astype(np.float32)
            a = (10 - tail) / 10.0; out = (out.astype(np.float32) * (1 - a) + self._f0 * a).astype(np.uint8)
        return out

    def plan(self):
        return dict(t0=self.ts, t1=self.te, beats=self.beats, land=self.land, lineup=self.lineup, winner=self.lineup[self.win], steps=self.steps, lead_changes=self.swaps, shares=self.steps)


if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); v = Run(song_dir, seed, float(w.split(',')[0]) if w else 23.0)
    if '--frames' in sys.argv: v.sheet(out, sys.argv[sys.argv.index('--frames') + 1].split(','))
    else: v.video(out)
