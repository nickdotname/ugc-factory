#!/usr/bin/env python3
"""Algorithm Races (algorithm.races), style `mazedash`: four runners, four rules, one tall maze, and the lava coming up behind them.

    python studio/mazedash_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1": t0 picks the start bar)
    python studio/mazedash_video.py SONG_DIR SEED SHEET.png --frames 0,60,200,-40
    CQ_KNOBS='{"winner":"coin","palette":"jungle"}' forces knobs.

Why (2026-12-22): `race`'s mazes are the page's subject, drawn as three grey strips with a page of numbers at the end. Here the algorithms are
bodies: each one RUNS, a room a step, all at the same speed, up one maze that is taller than the phone, and the camera climbs with whoever is
highest. The lava follows. Dead ends cost what they cost; the crown changes heads; the slow ones go under; the last two cross one step apart.

What is real: every step is the rule named over the runner (walk() below runs them) in the maze on screen, and nothing helps or slows anybody.
What is chosen: who wins (knob `winner`, another one each night), the maze and how fast the lava climbs. Of the mazes tried, one is kept where the first two get out exactly one step apart, the
crown changes hands late, and the lava, which is never let touch those two, catches one or two of the others.

  left / right   one hand on the wall, always (the wall follower)
  greedy         the open way nearest the top; back out when there is none (greedy best-first, walked)
  dfs            any way not taken yet; back out when there is none (depth-first, walked)
  coin           a random way at every fork, and no memory (a random walk that only turns round at a dead end)

Frame 0 is the race already running; the finish lands on a bar line; the last frames turn into frame 0. No voice.
Knobs: winner (the subject: never one the page showed in its last three; the line-up is drawn from those it runs in), palette.
"""
import json, math, os, random, subprocess, sys, time
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
for _p in (HERE, os.path.join(HERE, 'mathviz')): sys.path.insert(0, _p)
import knobs as K
import loopend

W, H, FPS = 1080, 1920, 30
COLS, R = 6, 178                              # rooms across, px a room: a runner is a tenth of the phone wide
MX = (W - COLS * R) // 2
WALL, LIFT = 26, 34                           # a wall's thickness and how far it stands up
AIM = 985                                     # where on the phone the highest runner is held: under the standings, over the lava
SKY, DEEP = 1300, 1500                        # px drawn above the finish line and below the first row
NAME = {'left': 'LEFT HAND', 'right': 'RIGHT HAND', 'greedy': 'GREEDY', 'dfs': 'DEPTH FIRST', 'coin': 'COIN FLIP'}
LINEUPS = ['left-right-greedy-dfs', 'left-right-greedy-coin', 'left-greedy-dfs-coin', 'right-greedy-dfs-coin', 'left-right-dfs-coin']
COL = {'left': (255, 74, 92), 'right': (48, 148, 255), 'greedy': (255, 200, 36), 'dfs': (56, 214, 122), 'coin': (196, 110, 255)}      # RGB
PALETTES = {     # floor low / middle / high, wall top, wall face, lava, lava light
    'candy': ((86, 38, 104), (196, 70, 128), (255, 170, 140), (255, 236, 224), (214, 120, 150), (255, 86, 36), (255, 214, 92)),
    'jungle': ((14, 66, 70), (28, 132, 96), (160, 206, 96), (238, 246, 206), (92, 150, 92), (255, 92, 30), (255, 220, 96)),
    'ice': ((28, 44, 112), (52, 116, 196), (150, 220, 240), (244, 252, 255), (122, 168, 214), (255, 78, 60), (255, 206, 110)),
    'arcade': ((36, 22, 84), (92, 44, 168), (242, 96, 190), (120, 246, 236), (44, 128, 168), (255, 110, 20), (255, 230, 90)),
}
STEP = ((1, 0), (0, 1), (-1, 0), (0, -1))    # up, right, down, left (row 0 is the bottom)
HEAD = os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf')
_F = {}


def font(size):
    if size not in _F: _F[size] = ImageFont.truetype(HEAD, size)
    return _F[size]


# ---------------------------------------------------------------- the maze and the rules
def carve(rows, seed, loops=0.06):
    """Which ways are open: a set of (room, direction). Row `rows` is the way out: every room of the top row opens onto it."""
    r = random.Random(seed); o = set(); seen = {(0, COLS // 2)}; st = [(0, COLS // 2)]
    def open_(p, d):
        q = (p[0] + STEP[d][0], p[1] + STEP[d][1]); o.add((p, d)); o.add((q, (d + 2) % 4)); return q
    while st:
        p = st[-1] if r.random() < 0.82 else st[r.randrange(len(st))]
        nb = [d for d, (dy, dx) in enumerate(STEP) if 0 <= p[0] + dy < rows and 0 <= p[1] + dx < COLS and (p[0] + dy, p[1] + dx) not in seen]
        if not nb: st.remove(p); continue
        q = open_(p, r.choice(nb)); seen.add(q); st.append(q)
    for _ in range(int(rows * COLS * loops)):
        p = (r.randrange(rows - 1), r.randrange(COLS)); d = r.choice((0, 1))
        if p[1] + STEP[d][1] < COLS: open_(p, d)
    for c in r.sample(range(COLS), 4): o.add(((rows - 1, c), 0))         # four gaps in the roof
    return o


def walk(o, rows, kind, start, seed, most):
    """The rooms a rule goes through, one a step, until it is out (row == rows) or `most` steps are used."""
    r = random.Random(seed); p = start; d = 0; way = [p]; seen = {p}; back = []
    go = lambda a, e: (a[0] + STEP[e][0], a[1] + STEP[e][1])
    while p[0] < rows and len(way) <= most:
        ways = [e for e in range(4) if (p, e) in o]
        if kind in ('left', 'right'):
            e = next((d + t) % 4 for t in ((-1, 0, 1, 2) if kind == 'left' else (1, 0, -1, 2)) if (p, (d + t) % 4) in o)
        elif kind == 'coin':
            on = [e for e in ways if e != (d + 2) % 4] or ways; e = r.choice(on)
        else:
            new = [e for e in ways if go(p, e) not in seen]
            if new:
                e = r.choice(new) if kind == 'dfs' else min(new, key=lambda e: (-go(p, e)[0], r.random())); back.append(p)
            elif back:
                q = back.pop(); e = next(e for e in ways if go(p, e) == q)
            else: e = r.choice(ways)
        d = e; p = go(p, e); seen.add(p); way.append(p)
    return way


def lead(hs, n):
    """Who wears the crown after each step: the highest, and it only moves when somebody is a whole room higher."""
    on, out = 0, []
    for s in range(n + 1):
        top = max(range(len(hs)), key=lambda k: hs[k][s])
        if hs[top][s] > hs[on][s]: on = top
        out.append(on)
    return out


def choose(lineup, seed, steps, winner, seconds=150.0, tries=15000):
    """The maze (see the top of the file). steps: about how many the winner should need. Only mazes that `winner` really wins count; when `tries`
    mazes hold fewer than five of those it goes on looking (a rule that seldom wins, the coin most of all), up to ten times as long."""
    r = random.Random(seed); want = lineup.index(winner); best = None; t0 = time.time(); found = 0
    starts = [(0, c) for c in r.sample(range(COLS), len(lineup))]
    for q_ in range(tries * 10):
        if q_ >= tries and found >= 5 or time.time() - t0 > seconds and best: break
        rows = r.randint(20, 27); s = r.randrange(1 << 30); o = carve(rows, s)
        ways = [walk(o, rows, k, st, s + j, int(steps * 1.25)) for j, (k, st) in enumerate(zip(lineup, starts))]
        ends = [len(w) - 1 if w[-1][0] == rows else 10 ** 6 for w in ways]; rank = sorted(range(len(lineup)), key=lambda j: ends[j]); n = ends[rank[0]]
        if rank[0] != want or ends[rank[1]] - n != 1 or not 0.82 * steps <= n <= 1.12 * steps: continue
        hs = [[w[min(i, len(w) - 1)][0] for i in range(n + 1)] for w in ways]; crown = lead(hs, n)
        swaps = [i for i in range(1, n + 1) if crown[i] != crown[i - 1]]
        rest = rank[2:]; got = None
        # the lava: as high as it can stand without ever touching the first two (what is ahead of them included), never sinking, eased
        room = np.minimum.accumulate(np.minimum(hs[rank[0]], hs[rank[1]])[::-1])[::-1] - 0.95
        lv = np.array([room[max(0, i - 4):i + 1].mean() for i in range(n + 1)]); lv = np.minimum(lv, -2.4 + 1.7 * rows / n * np.arange(n + 1)); dead = {}
        for j in rest:
            hit = next((i for i in range(n + 1) if lv[i] > hs[j][i] - 0.35), None)
            if hit is not None: dead[j] = hit
        if dead: got = (lv, dead)
        if got is None: continue
        found += 1
        lv, dead = got; far = float(np.mean([max(0.0, max(h[i] for h in hs) - lv[i] - 6.0) for i in range(n // 5, n + 1)])); when = sorted(dead.values())
        score = min(len(swaps), 7) * 0.5 + sum(1 for i in swaps if i > 0.7 * n) * 1.0 + (crown[int(n * 0.85)] != rank[0]) * 3 + len(dead) * 0.6 - 1.8 * far - 12 * max(0.0, 0.38 - when[0] / n) \
            + (abs(ways[rank[0]][n][1] - ways[rank[1]][n][1]) > 0) * 3      # side by side at the line, not one behind the other
        if best is None or score > best[0]: best = (score, dict(rows=rows, open=o, ways=ways, n=n, rank=rank, ends=ends, crown=crown, swaps=swaps, lava=lv, dead=dead))
    return best and best[1]


# ---------------------------------------------------------------- the video
class Video:
    def __init__(self, song_dir, seed, t0):
        import race3d
        r = random.Random(seed * 7919 + 31); self.seed = seed; self.song_dir = song_dir
        self.winner = K.pick('winner', sorted(NAME), r); self.lineup = r.choice([l for l in LINEUPS if self.winner in l.split('-')]).split('-'); self.pal = PALETTES[K.pick('palette', sorted(PALETTES), r)]
        c = self.c = race3d.Clock(song_dir, t0, seconds=17.0, intro=0, hold_s=2.6); self.n, self.end = c.n, c.end; self.kick, self.snare = c.kick, c.snare
        self.credit = c.credit
        secs = self.end / FPS; m = self.m = choose(self.lineup, seed, steps=int(secs * 4.3), winner=self.winner)
        if not m: print('not rendered: no maze with a close finish'); sys.exit(3)
        b = c.bpos; w = 1 + 0.55 * self.kick + 0.35 * self.snare; w *= 0.75 + 0.25 * np.clip(b / 4, 0, 1)
        q = np.clip((b - (c.land - 2.5)) / 2.5, 0, 1); w *= 1 - 0.76 * q * q * (3 - 2 * q); w[self.end + 1:] = 0; w[0] = 0
        self.s = np.cumsum(w) / max(1e-9, np.cumsum(w)[self.end]) * m['n']
        self.world(); self.motion()

    # ---- the maze, painted once
    def yof(self, row): return SKY + (self.m['rows'] - 1 - row) * R + R / 2                 # the middle of a row, in world px
    def xof(self, col): return MX + col * R + R / 2

    def world(self):
        rows = self.m['rows']; WH = SKY + rows * R + DEEP; low, mid, high, top, face, _, _ = (np.array(c, np.float32) for c in self.pal)
        u = np.clip(1 - (np.arange(WH, dtype=np.float32) - SKY) / (rows * R), 0, 1)[:, None]                                         # 0 at the bottom, 1 at the finish
        g = np.where(u < .5, low + (mid - low) * u * 2, mid + (high - mid) * (u * 2 - 1))[:, None, :]
        f = np.repeat(g, W, 1)
        yy, xx = np.mgrid[0:WH, 0:W]; chk = (((yy - SKY) // (R // 2) + (xx - MX) // (R // 2)) % 2).astype(np.float32)
        ns = cv2.resize(np.random.default_rng(self.seed).normal(0, 1, (WH // 6, W // 6)).astype(np.float32), (W, WH), interpolation=cv2.INTER_CUBIC)
        f *= (0.93 + 0.12 * chk + 0.022 * ns)[..., None]
        line = SKY - 12; sq = 45                                                             # the finish: a chequered band, and daylight past it
        v = (np.arange(line - 2 * sq) / float(line))[:, None, None]; ray = np.arctan2(xx[:line - 2 * sq] - W / 2, line + 260.0 - yy[:line - 2 * sq])          # out: open sky, and light coming up from the finish
        f[:line - 2 * sq] = np.array((58, 168, 255), np.float32) * (1 - v) + np.array((255, 246, 214), np.float32) * v + (18 * (np.sin(ray * 26) > 0) * (0.4 + 0.6 * v[..., 0]))[..., None]
        band = (((yy[line - 2 * sq:line] - line) // sq + xx[line - 2 * sq:line] // sq) % 2)[..., None]; f[line - 2 * sq:line] = np.where(band, 250, 24)
        tops = np.zeros((WH, W), np.uint8); faces = tops.copy(); o = self.m['open']; h = WALL // 2
        def bar(x0, y0, x1, y1):
            cv2.rectangle(tops, (int(x0 - h), int(y0 - h - LIFT)), (int(x1 + h), int(y1 + h - LIFT)), 255, -1); cv2.rectangle(faces, (int(x0 - h), int(y1 + h - LIFT)), (int(x1 + h), int(y1 + h)), 255, -1)
        for row in range(rows):
            for c in range(COLS):
                x, y = self.xof(c), self.yof(row)
                if ((row, c), 0) not in o: bar(x - R / 2, y - R / 2, x + R / 2, y - R / 2)
                if c < COLS - 1 and ((row, c), 1) not in o: bar(x + R / 2, y - R / 2, x + R / 2, y + R / 2)
                if row == 0: bar(x - R / 2, y + R / 2, x + R / 2, y + R / 2)
        for x in (MX, W - MX): bar(x, SKY, x, SKY + rows * R)
        faces[tops > 0] = 0
        sh = cv2.GaussianBlur(np.maximum(tops, faces), (0, 0), 11); sh = np.roll(np.roll(sh, 26, 0), 12, 1).astype(np.float32) / 255; f *= (1 - 0.42 * sh)[..., None]
        wl = np.zeros_like(f); wl[faces > 0] = face
        edge = cv2.morphologyEx(tops, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)); wl[tops > 0] = top; wl[(edge > 0) & (tops > 0)] = np.minimum(255, top * 1.06)
        wl *= (0.97 + 0.03 * ns)[..., None] * (0.80 + 0.20 * u)[..., None]
        self.floor0 = np.clip(f, 0, 255).astype(np.uint8); self.walls = np.clip(wl, 0, 255).astype(np.uint8); self.wm = np.maximum(tops, faces); self.WH = WH

    # ---- where everybody is, every frame
    def motion(self):
        m = self.m; k = len(self.lineup); n = self.n; self.pos = np.zeros((k, n, 2)); self.dir = np.zeros((k, n, 2)); self.alive = np.ones((k, n), bool); self.dead_f = {}
        off = [(-19, -15), (19, -15), (-19, 17), (19, 17)]                                    # each keeps to its own side of a corridor, so four can share one
        for j in range(k):
            pts = np.array([(self.xof(c), self.yof(row)) for row, c in m['ways'][j]], float); last = len(pts) - 1
            if pts[-1][1] < SKY: pts = np.vstack([pts] + [pts[-1] - (0, R * q) for q in range(1, 5)])                             # out: on up into the daylight
            run = self.s.copy(); e_ = np.arange(n - self.end) / FPS; run[self.end:] = m['n'] + (0.75 if j == m['rank'][0] else 1.0) * (1 - np.exp(-e_ * 2.6))      # over the line, and there they stop
            a = np.minimum(run, len(pts) - 1.001); i0 = a.astype(int); u = (a - i0)[:, None]; P = lambda q: pts[np.clip(q, 0, len(pts) - 1)]
            p = P(i0) * (1 - u) + P(i0 + 1) * u; corner = np.minimum(u, 1 - u) < 0.24                                                # corners cut a little
            for e in np.nonzero(corner[:, 0])[0]:
                v = float(u[e, 0]); q = i0[e] + (1 if v > .5 else 0); t = (v - 1 if v > .5 else v) / 0.24; A, B, C = P(q - 1), P(q), P(q + 1); s_ = (t + 1) / 2
                p[e] = (1 - s_) ** 2 * (B + (A - B) * 0.24) + 2 * s_ * (1 - s_) * B + s_ ** 2 * (B + (C - B) * 0.24)
            self.pos[j] = p + off[j]; d = np.gradient(p, axis=0); self.dir[j] = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-3)
            if j in m['dead']:
                f = int(np.searchsorted(self.s, m['dead'][j])); self.dead_f[j] = f; self.alive[j, f:] = False
        self.lava = self.yof(0) + R / 2 - (np.interp(self.s, np.arange(m['n'] + 1), m['lava']) + 0.5) * R + 6                                                    # world px of the surface
        self.lava[self.end:] = self.lava[self.end] - np.arange(n - self.end) * 1.2
        self.turns = [[int(np.searchsorted(self.s, i)) for i in range(1, min(len(w) - 1, m['n'])) if w[i + 1] == w[i - 1]] for w in m['ways']]        # dead ends
        y = np.zeros(n); cy = None
        for i in range(n):                                                                       # the camera: on the highest, never past the finish, ahead of them
            tgt = min(self.pos[j, i, 1] for j in range(k) if self.alive[j, i]) - AIM
            tgt = max(tgt, SKY - 1090); cy = tgt if cy is None else cy + (tgt - cy) * (0.10 if tgt < cy else 0.035); y[i] = cy
        self.cam = np.clip(y, 0, self.WH - H)
        self.place = np.zeros((k, n), int); on = sorted(range(k), key=lambda j: self.pos[j, 0, 1])
        for i in range(n):                                                                         # the standings: a place changes hands when somebody is clearly higher
            f = min(i, self.end); key = lambda j: self.pos[j, f, 1] if self.alive[j, f] else 1e6 - self.dead_f[j]
            for q_ in list(range(k - 1)) + list(range(k - 1)):
                if key(on[q_ + 1]) < key(on[q_]) - (40 if f < self.end else 0): on[q_], on[q_ + 1] = on[q_ + 1], on[q_]
            for q_, j in enumerate(on): self.place[j, i] = q_
        self.crown = np.argmin(self.place, 0)
        ker = np.hanning(13)[1:-1]; ker /= ker.sum(); self.slot = np.stack([np.convolve(np.pad(self.place[j].astype(float), 5, 'edge'), ker, 'valid') for j in range(k)])       # the standings slide, they do not jump
        ev = [(i, NAME[self.lineup[self.crown[i]]] + ' takes the lead', self.lineup[self.crown[i]]) for i in range(1, self.end - 4) if self.crown[i] != self.crown[i - 1]]
        ev += [(f, NAME[self.lineup[j]] + ' is out', self.lineup[j]) for j, f in self.dead_f.items()]; self.events = sorted(ev)
        self.zoom = np.ones(n); q = np.clip((np.arange(n) - (self.end - 26)) / 26.0, 0, 1); self.zoom += 0.30 * q * q * (3 - 2 * q); q = np.clip((np.arange(n) - self.end - 6) / 20.0, 0, 1); self.zoom -= 0.30 * q * q * (3 - 2 * q)
        self.rewind()

    def rewind(self): self.floor = self.floor0.copy(); self.at = -1; self.bits = []

    def stamp(self, i):
        """Everything that is left behind up to frame i: the coloured track of every runner on the floor."""
        for f in range(self.at + 1, i + 1):
            for j, nm in enumerate(self.lineup):
                if self.alive[j, f] and f % 2 == 0:
                    x, y = self.pos[j, f]; cv2.circle(self.floor, (int(x), int(y + 14)), 10, COL[nm], -1, cv2.LINE_AA)
        self.at = max(self.at, i)

    # ---- a runner
    def runner(self, nm, d, phase, face=0):
        """RGBA, 224 x 248: body, eyes looking where it goes, feet, and what its rule carries."""
        S = 2; im = Image.new('RGBA', (190 * S, 210 * S), (0, 0, 0, 0)); g = ImageDraw.Draw(im); X, Y = 95 * S, 112 * S; c = COL[nm]; dk = tuple(int(v * .58) for v in c); lt = tuple(int(v + (255 - v) * .42) for v in c)
        el = lambda x, y, a, b, col: g.ellipse((X + (x - a) * S, Y + (y - b) * S, X + (x + a) * S, Y + (y + b) * S), fill=col)
        hop = abs(math.sin(phase * math.pi)); lift = 11 * hop; sq = 1 + 0.10 * (hop - .5); st = 13 * math.sin(phase * math.pi * 2)
        el(0, 46, 40 - 6 * hop, 11, (0, 0, 0, 80))
        el(-17, 38 + min(0, st) * .8, 13, 10, dk + (255,)); el(17, 38 + min(0, -st) * .8, 13, 10, dk + (255,))
        el(0, -lift, 44 / sq + 4, 44 * sq + 4, (20, 14, 30, 255)); el(0, -lift, 44 / sq, 44 * sq, c + (255,)); el(-12, -16 - lift, 19, 13, lt + (150,))
        hand = {'left': -1, 'right': 1}.get(nm)
        for sd in (-1, 1):                                                                       # arms; the wall followers hold one out, in a big white glove
            big = hand == sd; ax = sd * (60 if big else 44); ay = (-6 if big else 12 + st * .6 * sd) - lift
            g.line((X + sd * 34 * S, Y + (2 - lift) * S, X + ax * S, Y + ay * S), fill=dk + (255,), width=11 * S); el(ax, ay, 17 if big else 9, 17 if big else 9, (20, 14, 30, 255)); el(ax, ay, 14 if big else 7, 14 if big else 7, (255, 255, 255, 255) if big else c + (255,))
        ex, ey = float(d[0]) * 13, float(d[1]) * 9 - 7 - lift
        for sd in (-1, 1):
            el(ex + sd * 15, ey, 14, 16, (255, 255, 255, 255)); el(ex + sd * 15 + float(d[0]) * 5, ey + float(d[1]) * 5, 7, 8, (18, 14, 28, 255)); el(ex + sd * 15 + float(d[0]) * 5 - 2, ey + float(d[1]) * 5 - 3, 2.4, 2.4, (255, 255, 255, 255))
        mx, my = ex, ey + 25
        if face: el(mx, my, 10, 11, (60, 12, 30, 255))                                           # a dead end, or the finish
        else: g.arc((X + (mx - 9) * S, Y + (my - 9) * S, X + (mx + 9) * S, Y + (my + 5) * S), 15, 165, fill=(40, 14, 30, 255), width=4 * S)
        t = -46 - lift
        if nm == 'coin': el(0, t - 6, 19, 19 * abs(math.cos(phase * 1.3)) + 2, (150, 104, 0, 255)); el(0, t - 6, 15, 15 * abs(math.cos(phase * 1.3)) + 1, (255, 214, 70, 255))
        if nm == 'dfs': g.pieslice((X - 33 * S, Y + (t - 14) * S, X + 33 * S, Y + (t + 38) * S), 180, 360, fill=(250, 180, 40, 255)); el(0, t + 4, 10, 10, (255, 255, 230, 255))
        if nm == 'greedy': g.polygon([(X + x * S, Y + (t + y) * S) for x, y in ((-9, 8), (9, 8), (9, -8), (19, -8), (0, -28), (-19, -8), (-9, -8))], fill=(255, 255, 255, 255), outline=(20, 14, 30, 255))
        return np.asarray(im.resize((224, 248), Image.LANCZOS))

    @staticmethod
    def put(img, sp, x, y, a=1.0):
        h, w = sp.shape[:2]; x0, y0 = int(round(x - w / 2)), int(round(y - h / 2)); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(img.shape[1], x0 + w), min(img.shape[0], y0 + h)
        if X1 <= X0 or Y1 <= Y0: return
        s = sp[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0].astype(np.float32); m = s[..., 3:] / 255 * a; r = img[Y0:Y1, X0:X1]; r[:] = (r * (1 - m) + s[..., :3] * m).astype(np.uint8)

    def word(self, text, size, col, stroke=8, back=(16, 10, 26)):
        key = ('w', text, size, col, stroke)
        if key not in _F:
            f = font(size); w = int(f.getlength(text)) + 2 * stroke + 16; im = Image.new('RGBA', (w, int(size * 1.35) + 2 * stroke), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((w / 2, im.height / 2), text, font=f, fill=col + (255,), anchor='mm', stroke_width=stroke, stroke_fill=back + (255,)); _F[key] = np.asarray(im)
        return _F[key]

    def crown_sprite(self):
        if 'crown' not in _F:
            im = Image.new('RGBA', (152, 120), (0, 0, 0, 0)); g = ImageDraw.Draw(im); pts = [(14, 104), (6, 30), (46, 62), (76, 10), (106, 62), (146, 30), (138, 104)]
            g.polygon(pts, fill=(255, 208, 40, 255), outline=(60, 30, 0, 255), width=7)
            for x, y in ((6, 30), (76, 10), (146, 30)): g.ellipse((x - 9, y - 9, x + 9, y + 9), fill=(255, 244, 170, 255))
            _F['crown'] = np.asarray(im.resize((76, 60), Image.LANCZOS))
        return _F['crown']

    # ---- the frame
    def goo(self, img, i, cy):
        """The lava: a boiling surface with a hot rim, light on what is just above it, and bubbles."""
        y = self.lava[i] - cy
        if y > H + 200: return
        _, _, _, _, _, lv, hot = (np.array(c, np.float32) for c in self.pal); x = np.arange(W, dtype=np.float32); t = i / FPS
        e = y + 13 * np.sin(x / 71 + t * 2.7) + 8 * np.sin(x / 31 - t * 3.9) - 26 * self.kick[i] * np.sin(x / 150 + i * .1) ** 2
        y0 = int(max(0, y - 340)); yy = np.arange(y0, H, dtype=np.float32)[:, None]; d = yy - e[None, :]; r = img[y0:].astype(np.float32)
        glow = np.exp(-np.clip(-d, 0, None) / 105) * (0.50 + 0.25 * self.kick[i]); r += (lv * 0.95)[None, None] * glow[..., None]
        flow = 0.5 + 0.5 * np.sin(x[None, :] / 57 + 1.7 * np.sin(yy / 43 + t * 1.1) + t * .9) * np.sin(yy / 38 - t * 1.6 + 1.3 * np.sin(x[None, :] / 83))
        body = lv * (0.70 + 0.30 * flow[..., None]) + (hot - lv) * (np.clip(flow - 0.72, 0, 1) * 2.6)[..., None]; body = body + (hot - body) * np.exp(-np.clip(d, 0, None) / 13)[..., None]
        m = np.clip(d + .5, 0, 1)[..., None]; img[y0:] = np.clip(r * (1 - m) + body * m, 0, 255).astype(np.uint8)
        q = np.random.default_rng(9)
        for b in range(16):
            ph = (t * (0.5 + q.random() * .7) + q.random()) % 1; bx = q.random() * W; by = y + 240 * (1 - ph) - 10; rad = int(8 + 20 * q.random() * ph)
            if by < H: cv2.circle(img, (int(bx), int(by)), rad, tuple(int(v) for v in hot), 4, cv2.LINE_AA)

    def scene(self, i):
        cy = float(self.cam[i]); y0 = int(cy); self.stamp(i) if i > self.at else None
        img = self.floor[y0:y0 + H].copy(); k = len(self.lineup); order = sorted(range(k), key=lambda j: self.pos[j, i, 1]); tags = []
        for j in order:
            nm = self.lineup[j]; x, y = self.pos[j, i]; y -= y0
            if not self.alive[j, i] or not -150 < y < H + 150: continue
            d = self.dir[j, i]; hit = next((f for f in self.turns[j] if 0 <= i - f < 15), None); won = i >= self.end and j == self.m['rank'][0]
            sp = self.runner(nm, d, float(self.s[i]) * 1.5 + j * .3 + (max(0, i - self.end) * .16), 1 if hit is not None or won else 0)
            if hit is None and i < self.end:                                                    # dust kicked up behind
                for q in range(3): a = ((i * 3 + q * 7 + j * 5) % 21) / 21; cv2.circle(img, (int(x - d[0] * (34 + 46 * a)), int(y + 34 - d[1] * (34 + 46 * a))), int(5 + 11 * a), (255, 246, 230), 2, cv2.LINE_AA)
            self.put(img, sp, x, y - 12); tags.append((j, x, y, hit))
        wm = self.wm[y0:y0 + H]; cv2.copyTo(self.walls[y0:y0 + H], wm, img)
        self.goo(img, i, cy)
        for j, f in self.dead_f.items():                                                         # under: a splash, and OUT
            a = (i - f) / 26.0
            if 0 <= a < 1:
                x, y = self.pos[j, f]; y = self.lava[i] - y0; c = COL[self.lineup[j]]
                for q in range(16): th = math.pi * (q + .5) / 16; v = 250 + 90 * ((q * 7) % 5) / 4; cv2.circle(img, (int(x - math.cos(th) * v * a), int(y - math.sin(th) * v * 1.5 * a + 420 * a * a)), int(15 * (1 - a) + 3), c if q % 2 else tuple(self.pal[6]), -1, cv2.LINE_AA)
                pop = min(1.0, a * 6); self.put(img, self.word(NAME[self.lineup[j]] + ' IS OUT', 58, c), min(max(x, 330), W - 330), y - 150 - 60 * a, pop * (1 - max(0, a - .8) * 5))
        used = []; last = max([t[3] for t in tags if t[3] is not None] or [-1])
        for j, x, y, hit in tags:
            if y > self.lava[i] - y0 - 30: used.append((-999, -999)); continue                       # going under: its name goes with it
            tx, ty = min(max(x, 120), W - 120), y - 106
            while any(abs(tx - a_) < 200 and abs(ty - b_) < 34 for a_, b_ in used): ty -= 36                  # two in one corridor: their names one over the other
            used.append((tx, ty)); self.put(img, self.word(NAME[self.lineup[j]], 30, COL[self.lineup[j]], 6), tx, ty)
            if hit is not None and hit == last and i < self.end and not any(abs(x - x_) < 190 and 0 < y_ - y < 230 for _j, x_, y_, _h in tags):       # not over somebody else's name
                last = -2; a = (i - hit) / 15.0; self.put(img, self.word('DEAD END', 44, (255, 255, 255), 8), min(max(x, 160), W - 160), y + 96 + 14 * a, min(1, 3 - 3 * a))
        lead_ = [t for t in tags if t[0] == (self.crown[i] if i < self.end else self.m['rank'][0])]
        if lead_:
            j, x, y, _ = lead_[0]; f = i
            while f > 0 and self.crown[f - 1] == self.crown[i]: f -= 1
            pop = 1 + 0.9 * math.exp(-(i - f) / 4.0) * (f > 0); sp = self.crown_sprite(); sp = sp if pop < 1.03 else cv2.resize(sp, None, fx=pop, fy=pop, interpolation=cv2.INTER_LINEAR); self.put(img, sp, x, next((b_ for (j_, *_r), (a_, b_) in zip(tags, used) if j_ == j), y - 106) - 48 - 6 * float(self.kick[i]))
        z = float(self.zoom[i]) + 0.012 * float(self.kick[i])
        if z > 1.001:
            a_, b_ = (self.pos[q, min(i, self.end)] for q in self.m['rank'][:2]); fx, fy = W / 2, H / 2
            if i > self.end - 40:                                                               # closing in on the two of them, both kept in the picture
                l_, r_ = sorted((a_[0], b_[0])); z = min(z, max(1.0, 860 / max(r_ - l_, 1))); g_ = max(z - 1, 1e-3); lo, hi = (r_ * z - 970) / g_, (l_ * z - 110) / g_
                fx, fy = (min(max((l_ + r_) / 2, lo), hi) if lo <= hi else (l_ + r_) / 2), a_[1] - y0; fx = min(max(fx, 0), W)      # never past the edge: it smeared the outer column
            img = cv2.warpAffine(img, np.float32([[z, 0, fx * (1 - z)], [0, z, fy * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        return img

    def hud(self, img, i):
        shade = np.clip((620 - np.arange(620, dtype=np.float32)) / 620, 0, 1)[:, None, None] * (.30 if self.cam[i] > SKY else .12); img[:620] = (img[:620] * (1 - shade)).astype(np.uint8)
        done = i >= self.end; m = self.m; big = 'who gets out first?' if not done else NAME[self.lineup[m['rank'][0]]] + ' WINS'
        a = 0 if not done else i - self.end; col = (255, 255, 255) if not done else COL[self.lineup[m['rank'][0]]]
        sp = self.word(big, 70 if not done else 92, col, 10); pop = 1 + (0.5 * math.exp(-a / 3.0) if done else 0.03 * float(self.kick[i])); pop = min(pop, max(1.0, 1050 / sp.shape[1])); self.put(img, cv2.resize(sp, None, fx=pop, fy=pop), W / 2, 320)
        ev = next((e for e in reversed(self.events) if 0 <= i - e[0] < 34), None)
        if done: self.put(img, self.word('by one step', 54, (255, 236, 190), 7), W / 2, 404)
        elif ev: a_ = i - ev[0]; q = 1 + .45 * math.exp(-a_ / 3.0); self.put(img, cv2.resize(self.word(ev[1], 44, COL[ev[2]], 8), None, fx=q, fy=q), W / 2, 402)
        else: self.put(img, self.word('4 rules. 1 maze. same speed.', 38, (255, 236, 190), 7), W / 2, 402)
        for j in sorted(range(len(self.lineup)), key=lambda j: self.place[j, i], reverse=True):      # the standings, changing places as they do
            al = self.alive[j, i]; x = 150 + 260 * float(self.slot[j, i]); c = COL[self.lineup[j]] if al else (92, 88, 100)
            cv2.rectangle(img, (int(x - 116), 458), (int(x + 116), 526), (18, 12, 28), -1); cv2.rectangle(img, (int(x - 112), 462), (int(x - 62), 522), c, -1)
            self.put(img, self.word(str(self.place[j, i] + 1) if al else 'x', 36, (255, 255, 255), 4), x - 87, 491); self.put(img, self.word(NAME[self.lineup[j]], 22, c if al else (150, 146, 158), 0), x + 25, 492)
        if i < self.end + 12: self.put(img, self.word(self.credit.replace('\u266a ', ''), 28, (255, 255, 255), 5), W / 2, 1478)

    def photo(self, img, a):
        """The picture taken on the line, dropped onto the lava: black and white but for the two of them, one step apart."""
        if not hasattr(self, '_ph'):
            j = self.m['rank'][0]; keep = self.floor, self.at; z = self.zoom[self.end]; self.zoom[self.end] = 1.0; k0, self.kick[self.end] = self.kick[self.end], 0; sc = self.scene(self.end); self.zoom[self.end] = z; self.kick[self.end] = k0; self.floor, self.at = keep
            x, y = self.pos[j, self.end]; y -= int(self.cam[self.end]); x2 = self.pos[self.m['rank'][1], self.end, 0]; mid = (x + x2) / 2 if abs(x - x2) < 560 else x; x0 = int(min(max(mid - 330, 0), W - 660)); y0 = int(min(max(y - 190, 540), H - 440)); crop = sc[y0:y0 + 440, x0:x0 + 660]
            hsv = cv2.cvtColor(crop, cv2.COLOR_RGB2HSV); vivid = np.zeros(crop.shape[:2], np.float32)
            for q in self.m['rank'][:2]: px, py = self.pos[q, self.end]; cv2.circle(vivid, (int(px - x0), int(py - int(self.cam[self.end]) - y0 - 6)), 62, 1.0, -1, cv2.LINE_AA)
            g = cv2.cvtColor(cv2.cvtColor(crop, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB).astype(np.float32); pic = g * (1 - vivid[..., None]) + crop * vivid[..., None]
            card = np.full((580, 720, 4), 255, np.uint8); card[30:470, 30:690, :3] = pic.astype(np.uint8); w_ = self.word('PHOTO FINISH', 54, (30, 22, 40), 0, (255, 255, 255)); self.put(card[..., :3], w_, 360, 525)
            pad = np.zeros((760, 860, 4), np.uint8); pad[90:670, 70:790] = card; self._ph = cv2.warpAffine(pad, cv2.getRotationMatrix2D((430, 380), 5, .88), (860, 760), flags=cv2.INTER_LINEAR)
        q = 1 + 0.9 * math.exp(-a / 3.2); sp = cv2.resize(self._ph, None, fx=q, fy=q) if q > 1.01 else self._ph; self.put(img, sp, W / 2, 1285 + 6 * math.sin(a / 9.0), min(1.0, a / 3.0))

    def frame(self, i):
        img = self.scene(i)
        if i >= self.end:                                                                        # the photo: a white flash, then confetti
            a = i - self.end
            if a < 7: img = np.clip(img.astype(np.float32) + 255 * (1 - a / 7.0) ** 2, 0, 255).astype(np.uint8)
            q = np.random.default_rng(self.seed)
            for b in range(90):
                x, v, ph, c = q.random() * W, 500 + 700 * q.random(), q.random() * 6, COL[self.lineup[b % len(self.lineup)]]; y = -80 - 900 * q.random() + v * a / FPS * 1.6
                if -40 < y < H: cv2.ellipse(img, (int(x + 40 * math.sin(ph + a * .2)), int(y)), (15, int(3 + 10 * abs(math.sin(ph + a * .4)))), ph * 60, 0, 360, c, -1, cv2.LINE_AA)
        if i >= self.end + 12: self.photo(img, i - self.end - 12)
        self.hud(img, i)
        if i == 0: self.first = img.astype(np.float32)
        if i >= self.n - 9 and hasattr(self, 'first'): img = loopend.turn(img, self.first, (i - (self.n - 9) + 1) / 10.0)
        return img

    def record(self):
        m = self.m; nm = lambda js: [self.lineup[j] for j in js]
        return dict(K.record(), own_credit=True, plan=dict(lineup=self.lineup, t0=round(self.c.ts, 3), t1=round(self.c.te, 3), land=self.end, rows=m['rows'], steps={self.lineup[j]: (e if e < 10 ** 6 else None) for j, e in enumerate(m['ends'])},
                    order=nm(m['rank'][:2]), caught=nm(sorted(m['dead'], key=m['dead'].get)), lead_changes=sum(1 for e in self.events if 'lead' in e[1])))

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; fs = [min(f, self.n - 1) if f >= 0 else self.n + f for f in fs]; self.frame(0); ims = [Image.fromarray(self.frame(f)).resize((432, 768), Image.LANCZOS) for f in fs]
            c = min(5, len(ims)); s = Image.new('RGB', (432 * c, 768 * ((len(ims) + c - 1) // c)))
            for j, im in enumerate(ims): s.paste(im, (432 * (j % c), 768 * (j // c)))
            s.save(out); print('sheet', out, json.dumps(self.record()['plan']), 'n', self.n, 'end', self.end); return
        tmp = out[:-4] + '.part.mp4'; d = self.n / FPS
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-ss', '%.4f' % self.c.ts, '-t', '%.4f' % d, '-i', os.path.join(self.song_dir, 'master.ogg'),
                              '-map', '0:v', '-map', '1:a', '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.3' % (d - 0.3), '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', '10M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        self.rewind()
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close()
        if p.wait(): sys.exit('encode failed')
        os.replace(tmp, out)
        with open(out[:-4] + '.json', 'w', encoding='utf-8') as fh: json.dump(self.record(), fh, ensure_ascii=False)
        print('done', out, self.record()['plan'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); Video(sys.argv[1], int(sys.argv[2]), float(w.split(',')[0]) if w else 30.0).render(sys.argv[3])
