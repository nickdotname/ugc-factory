#!/usr/bin/env python3
"""Four robot vacuums, four ideas, the same messy room: which one finishes first? (@algorithm.races, style `vacuum`), and the engine under
`mower` (mower_video.py) and `plow` (plow_video.py).

    python studio/vacuum_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/vacuum_video.py SONG_DIR SEED SHEET.png --frames 0,60,200
    python studio/vacuum_video.py --table                      (runs every race again and writes cleanraces.json, all three styles)

The problem is a thing people own. Every machine has the same size and speed and starts at the same dock in the same place; only the plan
differs, and each plan is really run, step by step, on a grid of floor cells:
  bounce   drive straight, hit something, turn a random way (the first home robots)
  spiral   wind outwards until it hits something, drive off, spiral again
  edges    hug the wall, then what it has already cleaned, round and round inwards
  nearest  always the closest dirt it can reach (breadth-first search), and nothing else
  greedy   whichever way has the most dirt right now; the closest dirt when there is none beside it
  rows     lanes there and back, the shortest way to the nearest dirt when one ends (boustrophedon + breadth-first search);
           this one has a map, so it picks the best of six ways to lay the lanes
"N%" is the share of the reachable floor cleaned so far. The winner reaches 100% on a bar line; the others show how far they got.
Only races with a close second (96% or more, at most four spots missed) are shown: studio/cleanrooms.py, cleanraces.json.

2026-12-24 (484K views in 15 hours, top comment "Tf. Nearest dirt was done first"): the result was right and looked wrong. The picture used to
show a slightly wider clean track than the one that was counted, so the last crumb could not be seen. Now the picture IS the count, cell for
cell, and once the race is over what each loser missed lights up, with a ring and "missed one" on the runner-up. Never before the end.
Knobs: room (the subject), winner, lineup, palette."""
from collections import deque
import cleanrooms as C
from cleanrooms import GW, GH
from onewait import *

PALS = {'arcade': [(60, 240, 176), (255, 88, 210), (255, 170, 60), (90, 168, 255)], 'candy': [(255, 122, 194), (83, 214, 255), (255, 214, 90), (169, 139, 255)], 'neon': [(47, 168, 255), (255, 77, 109), (55, 224, 141), (255, 194, 61)]}
Q = 3; CELL = 10                                           # the machine's radius in cells, a cell in px
CLOSE, SPOTS = .96, 4                                      # a race worth showing: how close the second is, and in how many places it fell short
_yy, _xx = np.mgrid[-Q:Q + 1, -Q:Q + 1]; DISC = np.argwhere(_yy * _yy + _xx * _xx <= Q * Q + 1) - Q
ROOMS = C.PLACES['vacuum']


def under(x, y):
    """The cells under a machine whose middle is at (x, y)."""
    c = DISC + (int(round(y)), int(round(x))); return c[(c[:, 0] >= 0) & (c[:, 0] < GH) & (c[:, 1] >= 0) & (c[:, 1] < GW)]


def free_map(room, style='vacuum'):
    """Which cells the machine's middle can be in, and which cells of floor can be reached at all."""
    solid = np.zeros((GH, GW), np.uint8)
    for x, y, w, h, _ in C.PLACES[style][room]: solid[y:y + h, x:x + w] = 1
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * Q + 1, 2 * Q + 1)); pad = cv2.copyMakeBorder(solid, Q, Q, Q, Q, cv2.BORDER_CONSTANT, value=1)
    ok = cv2.dilate(pad, disc)[Q:-Q, Q:-Q] == 0; ok[:Q] = ok[-Q:] = False; ok[:, :Q] = ok[:, -Q:] = False
    n, lab = cv2.connectedComponents(ok.astype(np.uint8), connectivity=4); big = 1 + int(np.argmax([(lab == k).sum() for k in range(1, n)])); ok = lab == big
    return ok, cv2.dilate(ok.astype(np.uint8), disc) > 0, solid > 0


def dock_at(ok, side):
    ys, xs = np.nonzero(ok); k = int(np.argmax(ys * 3 - np.abs(xs - {'left': 0, 'middle': 24, 'right': GW}[side]) * .25)); return int(xs[k]), int(ys[k])


def missed(floor, path, steps):
    """What of the floor is still dirty after so many steps: the cells, and the separate spots as (x, y, half width, half height, cells), biggest first."""
    clean = np.zeros((GH, GW), bool)
    for p in path[:steps + 1]: c = under(*p); clean[c[:, 0], c[:, 1]] = True
    left = floor & ~clean; n, lab, st, mid = cv2.connectedComponentsWithStats(left.astype(np.uint8), connectivity=8)
    return left, sorted(((st[k][0] + st[k][2] / 2 - .5, st[k][1] + st[k][3] / 2 - .5, st[k][2] / 2, st[k][3] / 2, int(st[k][4])) for k in range(1, n)), key=lambda s: -s[4])


def run(plan, room, dock, steps, rnd, lanes=((0, -1), 1), style='vacuum', stop=False):
    """Where the robot's middle is after each step (about one cell a step), and the share of the floor clean after it."""
    ok, floor, _ = free_map(room, style); clean = np.zeros((GH, GW), bool); D = DISC
    x, y = map(float, dock); P = []; S = []; total = int(floor.sum()); a = -math.pi / 2 + .4; r = 0.0; path = deque()
    can = lambda u, v: 0 <= int(round(v)) < GH and 0 <= int(round(u)) < GW and ok[int(round(v)), int(round(u))]
    def sweep():
        cy, cx = int(round(y)), int(round(x)); c = D + (cy, cx); c = c[(c[:, 0] >= 0) & (c[:, 0] < GH) & (c[:, 1] >= 0) & (c[:, 1] < GW)]; clean[c[:, 0], c[:, 1]] = True
    def gain(u, v): c = D + (v, u); c = c[(c[:, 0] >= 0) & (c[:, 0] < GH) & (c[:, 1] >= 0) & (c[:, 1] < GW)]; return int((~clean[c[:, 0], c[:, 1]] & floor[c[:, 0], c[:, 1]]).sum())
    def nearest():
        """Breadth-first search to the nearest place with dirt under it."""
        s = (int(round(x)), int(round(y))); prev = {s: None}; q = deque([s])
        while q:
            c = q.popleft()
            if c != s and gain(*c) >= (1 if (floor & ~clean).sum() < 60 else 4):
                out = []
                while c != s: out.append(c); c = prev[c]
                return out[::-1]
            for dx, dy in ((0, -1), (0, 1), (1, 0), (-1, 0)):
                e = (c[0] + dx, c[1] + dy)
                if e not in prev and can(*e): prev[e] = c; q.append(e)
        return []
    head, lane = lanes; sweep()
    for _ in range(steps):
        if plan in ('bounce', 'spiral'):
            if plan == 'spiral': r += .62 / max(3.0, r); a += 1 / max(1.5, r) if r < 16 else 0
            u, v = x + math.cos(a), y + math.sin(a); t = 0
            while not can(u, v) and t < 60:
                a = rnd.uniform(0, 2 * math.pi); u, v = x + math.cos(a), y + math.sin(a); t += 1
                if plan == 'spiral': r = 40.0 if r < 16 else r; back = rnd.randrange(14, 40); path = deque([back])
            if plan == 'spiral' and path:
                path[0] -= 1
                if path[0] <= 0: path.clear(); r = 1.5
            if can(u, v): x, y = u, v
        elif (floor & ~clean).any():
            if not path:
                cx, cy = int(round(x)), int(round(y)); opts = []
                if plan == 'nearest': pass                                      # no idea but one: whatever dirt is closest
                elif plan == 'greedy':                                          # the way with the most dirt; straight on when two are level
                    g, _, d = max((gain(cx + d[0], cy + d[1]) if can(cx + d[0], cy + d[1]) else -1, d == head, d) for d in ((0, -1), (0, 1), (1, 0), (-1, 0)))
                    if g > 2: opts = [(cx + d[0], cy + d[1])]; head = d
                elif plan == 'rows':
                    if can(cx + head[0], cy + head[1]) and gain(cx + head[0], cy + head[1]) > 0: opts = [(cx + head[0], cy + head[1])]
                    else:                                                       # the lane ends: one robot-width over, and back
                        for d in (lane, -lane):
                            ax = (abs(head[1]) * d, abs(head[0]) * d); side = [(cx + ax[0] * k, cy + ax[1] * k) for k in range(1, 2 * Q + 1)]
                            while side and not all(can(*c) for c in side): side.pop()                      # a narrower step beside a wall
                            if side and gain(*side[-1]) > 2: opts = side; head = (-head[0], -head[1]); lane = d; break
                else:                                                           # edges: straight on while there is dirt, keeping the wall (or what is clean) on the left
                    L = (head[1], -head[0]); Rr = (-head[1], head[0])
                    for h in (L, head, Rr):
                        c = (cx + h[0] * 1, cy + h[1] * 1); f = (cx + h[0] * Q, cy + h[1] * Q)
                        if can(*c) and gain(*c) >= (Q + 1 if h is L else 2): opts = [c]; head = h; break
                path.extend(opts or nearest())
                if not opts and path: c = path[-1]; b = path[-2] if len(path) > 1 else (cx, cy); head = (c[0] - b[0], c[1] - b[1]) if plan == 'edges' else head
            if path: x, y = map(float, path.popleft())
        sweep(); P.append((x, y)); S.append(clean[floor].sum() / total)
        if stop and S[-1] >= 1: break
    return np.array([dock] + P), np.array([0.0] + S)


def rows(room, dock, steps, style='vacuum', stop=False):
    """The mapped robot: it knows the room, so it tries lanes up-and-down and side-to-side, both ways, and drives the shortest."""
    R = [run('rows', room, dock, steps, random.Random(0), (h, l), style, stop) for h in ((0, -1), (1, 0), (-1, 0)) for l in (1, -1)]
    return min(R, key=lambda q: int(np.argmax(q[1] >= 1)) if (q[1] >= 1).any() else 10 ** 6)



def table():
    """Every race worth showing, really run: two that could win and a close second, with two that never do."""
    out = {}
    for style in C.PLACES:
        out[style] = {}
        for room in sorted(C.PLACES[style]):
            ok, floor, _ = free_map(room, style); L = []
            for side in ('left', 'middle', 'right'):
                dock = dock_at(ok, side)
                R = {p: rows(room, dock, 1500, style, True) if p == 'rows' else run(p, room, dock, 1500, random.Random(0), style=style, stop=True) for p in ('edges', 'rows', 'greedy', 'nearest')}
                end = {p: len(S) - 1 for p, (_, S) in R.items() if S[-1] >= 1}
                for w in end:
                    for p in end:
                        if end[p] <= end[w]: continue
                        share = float(R[p][1][end[w]]); spots = missed(floor, R[p][0], end[w])[1]
                        if share < CLOSE or len(spots) > SPOTS: continue
                        for rest in (['bounce', 'spiral'], *[sorted([q, b]) for q in end if q not in (w, p) and end[q] > end[p] for b in ('bounce', 'spiral')]): L.append([w, p, rest, side, end[w], round(share, 4), len(spots)])
            out[style][room] = L; print(style, room, len(L), sorted({x[0] for x in L}), len({C.key(x) for x in L}), sorted({x[4] for x in L})[:1], flush=True)
    return out


# ---- drawing: floors, messes and things, all seen from above (rh x rw px)
def tint(h, w, col): o = np.empty((h, w, 3), np.float32); o[:] = col; return o


def grain(img, seed, a=.03, s=1.2): h, w = img.shape[:2]; return img * (1 + a * noise(h, w, s, seed))[..., None]


def boards(h, w, col, seed, step=26):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); pl = (yy // step).astype(int); tone = np.random.default_rng(seed).uniform(.9, 1.1, 64)
    c = tint(h, w, col) * tone[(pl * 7 + ((xx + (pl % 3) * 97) // 170).astype(int)) % 64][..., None]; return grain(c * (1 - .3 * ((yy % step) < 1.2))[..., None], 3)


def tiles(h, w, a, b, step, seed, line=.8):
    yy, xx = np.mgrid[0:h, 0:w]; k = ((yy // step + xx // step) % 2)[..., None]; c = np.where(k, np.float32(a), np.float32(b)).astype(np.float32)
    c *= np.random.default_rng(seed).uniform(.96, 1.04, (h // step + 1, w // step + 1)).astype(np.float32)[yy // step, xx // step][..., None]
    return grain(c * np.where((yy % step < 2) | (xx % step < 2), line, 1.0)[..., None], seed, .015)


def rug(c, col):
    h, w = c.shape[:2]; r = (int(w * .28), int(h * .2), int(w * .74), int(h * .62)); cv2.rectangle(c, r[:2], r[2:], col, -1); cv2.rectangle(c, (r[0] + 10, r[1] + 10), (r[2] - 10, r[3] - 10), tuple(v * 1.3 for v in col), 3)


def dusty(c, k, dust, a):
    h, w = c.shape[:2]; m = np.clip(.42 + .3 * noise(h, w, 14, 5) + .18 * noise(h, w, 2, 6), 0, 1)[..., None] * a; return c * k * (1 - m) + np.float32(dust) * m


def spread(rng, n, h, w):
    """n places, one in every patch of floor, so that no dirty cell is ever without its crumb."""
    s = max(8, int(math.sqrt(h * w / n))); return [(x + rng.randrange(s), y + rng.randrange(s)) for y in range(0, h, s) for x in range(0, w, s)]


def bit(d, x, y, a, l, t, col): cv2.line(d, (int(x), int(y)), (int(x + l * math.cos(a)), int(y + l * math.sin(a))), tuple(map(float, col)), t, cv2.LINE_AA)


def shaded(d, draw):
    """Something lying on the floor: its shadow first, two px down."""
    draw(2, 3, True); draw(0, 0, False)


BRICKS = [(236, 66, 60), (255, 200, 40), (52, 132, 240), (60, 190, 96), (255, 130, 40), (240, 240, 244)]


def mess(kind, d, rng):
    h, w = d.shape[:2]
    if kind == 'crumbs':
        for x, y in spread(rng, 900, h, w): cv2.circle(d, (x, y), rng.choice([1, 2, 2, 3, 4]), rng.choice([(226, 190, 120), (196, 120, 70), (238, 232, 214), (120, 84, 54), (214, 70, 60)]), -1, cv2.LINE_AA)
    elif kind == 'toys':
        for x, y in spread(rng, 900, h, w): cv2.circle(d, (x, y), rng.choice([1, 2, 2]), rng.choice(BRICKS), -1, cv2.LINE_AA)
        for x, y in spread(rng, 330, h, w):
            a = rng.uniform(0, 3.2); c = rng.choice(BRICKS); s = rng.choice([5, 6, 8]); k = rng.random()
            if k < .5:                                                              # a building brick with its studs
                L = rng.choice([1, 1.8]); box = lambda ox, oy: cv2.boxPoints(((x + ox, y + oy), (2 * s * L, 2 * s), math.degrees(a))).astype(np.int32)
                cv2.fillConvexPoly(d, box(2, 3), (26, 24, 34), cv2.LINE_AA); cv2.fillConvexPoly(d, box(0, 0), c, cv2.LINE_AA)
                for q in ((-1, 1) if L > 1 else (0,)): cv2.circle(d, (int(x + q * s * .8 * math.cos(a)), int(y + q * s * .8 * math.sin(a))), max(2, s // 2), tuple(min(255, v * 1.25 + 14) for v in c), -1, cv2.LINE_AA)
            elif k < .75: bit(d, x + 2, y + 3, a, 20, 5, (26, 24, 34)); bit(d, x, y, a, 20, 5, c); bit(d, x + 20 * math.cos(a), y + 20 * math.sin(a), a, 4, 3, (250, 236, 214))     # a crayon
            else: cv2.circle(d, (x + 2, y + 3), s, (26, 24, 34), -1, cv2.LINE_AA); cv2.circle(d, (x, y), s, c, -1, cv2.LINE_AA); cv2.circle(d, (x - 2, y - 2), max(1, s // 3), (255, 255, 255), -1, cv2.LINE_AA)
    elif kind == 'confetti':
        P = [(255, 80, 150), (255, 214, 70), (70, 210, 255), (120, 240, 150), (190, 130, 255), (255, 250, 240)]
        for _ in range(7): cv2.ellipse(d, (rng.randrange(w), rng.randrange(h)), (rng.randrange(26, 50), rng.randrange(18, 34)), rng.randrange(180), 0, 360, (92, 26, 50), -1, cv2.LINE_AA)     # spilled punch
        for x, y in spread(rng, 2000, h, w): a = rng.uniform(0, 3.2); bit(d, x, y, a, rng.choice([3, 5, 6]), rng.choice([3, 4]), rng.choice(P))
        for x, y in spread(rng, 40, h, w):                                          # streamers and paper cups on their side
            c = rng.choice(P); a = rng.uniform(0, 6.3)
            if rng.random() < .5: pts = np.array([[x + 5 * k * math.cos(a) + 7 * math.sin(k * 1.1) * math.sin(a), y + 5 * k * math.sin(a) - 7 * math.sin(k * 1.1) * math.cos(a)] for k in range(12)]); cv2.polylines(d, [pts.astype(np.int32)], False, c, 3, cv2.LINE_AA)
            else:
                n = (-math.sin(a), math.cos(a)); q = lambda o: np.array([[x + o + n[0] * 8, y + o + n[1] * 8], [x + o - n[0] * 8, y + o - n[1] * 8], [x + o + 24 * math.cos(a) - n[0] * 11, y + o + 24 * math.sin(a) - n[1] * 11], [x + o + 24 * math.cos(a) + n[0] * 11, y + o + 24 * math.sin(a) + n[1] * 11]]).astype(np.int32)
                cv2.fillConvexPoly(d, q(3), (18, 14, 24), cv2.LINE_AA); cv2.fillConvexPoly(d, q(0), (226, 52, 60), cv2.LINE_AA); cv2.ellipse(d, (int(x + 24 * math.cos(a)), int(y + 24 * math.sin(a))), (4, 11), math.degrees(a), 0, 360, (250, 246, 240), -1, cv2.LINE_AA)
    elif kind == 'fur':
        P = [(236, 214, 184), (214, 150, 90), (250, 246, 238), (150, 104, 70)]
        for x, y in spread(rng, 1500, h, w): a = rng.uniform(0, 6.3); cv2.ellipse(d, (x, y), (rng.randrange(5, 12), rng.randrange(4, 9)), math.degrees(a), 0, rng.randrange(110, 220), rng.choice(P), 1, cv2.LINE_AA)
        for x, y in spread(rng, 90, h, w):                                          # a tuft
            c = rng.choice(P[:3])
            for _ in range(16): a = rng.uniform(0, 6.3); cv2.ellipse(d, (int(x + rng.gauss(0, 5)), int(y + rng.gauss(0, 4))), (rng.randrange(6, 13), rng.randrange(4, 9)), math.degrees(a), 0, rng.randrange(120, 260), c, 1, cv2.LINE_AA)
        for x, y in spread(rng, 26, h, w):                                          # muddy paws
            a = rng.uniform(0, 6.3); m = (70, 48, 34); cv2.circle(d, (x, y), 6, m, -1, cv2.LINE_AA)
            for t in (-.9, -.3, .3, .9): cv2.circle(d, (int(x + 10 * math.cos(a + t)), int(y + 10 * math.sin(a + t))), 3, m, -1, cv2.LINE_AA)
        for x, y in spread(rng, 60, h, w): cv2.circle(d, (x, y), 4, (150, 78, 40), -1, cv2.LINE_AA)       # kibble
    elif kind == 'hair':
        P = [(44, 30, 26), (112, 62, 34), (206, 156, 84), (178, 66, 36), (60, 42, 36), (228, 92, 160)]
        for x, y in spread(rng, 1500, h, w): a = rng.uniform(0, 6.3); cv2.ellipse(d, (x, y), (rng.randrange(5, 13), rng.randrange(3, 8)), math.degrees(a), 0, rng.randrange(90, 200), rng.choice(P), 1, cv2.LINE_AA)
        for x, y in spread(rng, 230, h, w):                                         # a lock: a sheaf of strands with one bend
            c = rng.choice(P); a = rng.uniform(0, 360); R = rng.randrange(9, 17); s = rng.randrange(80, 170)
            for k in range(6): cv2.ellipse(d, (x, y), (R + k, max(3, R // 2 + k)), a, k * 5, s - k * 6, tuple(min(255, v * (.85 + .1 * k)) for v in c), 2, cv2.LINE_AA)
    elif kind == 'sawdust':
        hp = np.zeros((h, w), np.float32)
        for x, y in spread(rng, 22, h, w): cv2.circle(hp, (x, y), rng.randrange(16, 42), 1.0, -1)
        hp = cv2.GaussianBlur(hp, (0, 0), 9) * (1 + .3 * noise(h, w, 3, 8)); m = np.clip(hp, 0, 1)[..., None]; lit = np.clip(relief(hp * 40, .06), .6, 1.35)[..., None]
        d[:] = d * (1 - m) + np.float32((226, 178, 112)) * lit * m
        for x, y in spread(rng, 3600, h, w): cv2.circle(d, (x, y), rng.choice([1, 1, 2]), rng.choice([(240, 200, 136), (206, 156, 92), (250, 222, 170), (170, 120, 66)]), -1, cv2.LINE_AA)
        for x, y in spread(rng, 210, h, w): cv2.ellipse(d, (x, y), (8, 6), rng.randrange(360), 0, rng.randrange(150, 300), rng.choice([(252, 222, 168), (214, 160, 96)]), 3, cv2.LINE_AA)     # shavings
    elif kind == 'flour':
        cx, cy = w * .42, h * .74; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); an = np.arctan2(yy - cy, xx - cx); r = np.hypot(xx - cx, yy - cy)
        ray = np.interp(an.ravel(), np.linspace(-math.pi, math.pi, 90), np.random.default_rng(4).uniform(.55, 1.25, 90)).reshape(h, w).astype(np.float32)
        m = np.clip(.52 + .85 * np.exp(-(r / (150 * ray)) ** 2) + .16 * noise(h, w, 10, 9) + .07 * noise(h, w, 2, 10), 0, .97)[..., None]; d[:] = d * (1 - m) + np.float32((250, 246, 236)) * np.clip(1 + .05 * noise(h, w, 3, 11), .85, 1.05)[..., None] * m
        for x, y in spread(rng, 900, h, w): cv2.circle(d, (x, y), rng.choice([1, 2, 3]), rng.choice([(255, 253, 246), (232, 222, 200), (206, 190, 160)]), -1, cv2.LINE_AA)
        p = np.array([(-30, -22), (24, -26), (32, 14), (12, 26), (-26, 22)]) + (int(cx), int(cy)); cv2.fillPoly(d, [(p + 4).astype(np.int32)], (120, 96, 76), cv2.LINE_AA); cv2.fillPoly(d, [p.astype(np.int32)], (206, 164, 112), cv2.LINE_AA); cv2.polylines(d, [p.astype(np.int32)], True, (150, 110, 70), 2, cv2.LINE_AA)     # the burst bag
        for _ in range(6): x, y = rng.randrange(w), rng.randrange(h); cv2.circle(d, (x, y), 9, (244, 238, 220), -1, cv2.LINE_AA); cv2.circle(d, (x, y), 5, (255, 186, 40), -1, cv2.LINE_AA)      # and an egg or six


LOOK = {   # floor, mess, how dark the dirty floor is, the dust on it
    'kids': (lambda h, w, s: grain(tint(h, w, (120, 150, 196)), s, .07, 1.0), 'toys', .55, (96, 92, 110), .5),
    'party': (lambda h, w, s: boards(h, w, (128, 84, 66), s, 32), 'confetti', .5, (60, 40, 60), .5),
    'pets': (lambda h, w, s: boards(h, w, (166, 132, 100), s, 30), 'fur', .56, (168, 146, 122), .55),
    'salon': (lambda h, w, s: tiles(h, w, (238, 232, 230), (188, 196, 204), 60, s), 'hair', .7, (150, 140, 136), .5),
    'workshop': (lambda h, w, s: grain(grain(tint(h, w, (126, 130, 138)), s, .05, 16), s + 1, .04), 'sawdust', .62, (188, 146, 94), .85),
    'flour': (lambda h, w, s: tiles(h, w, (186, 96, 70), (166, 80, 58), 48, s), 'flour', .8, (214, 200, 180), .4)}
WOOD, RUG = (150, 118, 92), (92, 84, 118)


RUGS = [(196, 52, 58), (36, 74, 150), (30, 110, 92), (110, 58, 150)]


class Video(Base):
    STYLE, SECS, AFTER = 'vacuum', (14.6, 17.7), 3
    HOOK, WHICH, LEFT = 'same room. same speed.', 'which vacuum finishes first?', 'spot'
    BG = (16, 18, 26); LOOKS = ''

    def plan(self, r):
        S0 = self.STYLE; self.under = K.pick('floor', ['plain', 'name'], r, weights=[2, 1]); self.room = K.pick('room', sorted(C.PLACES[S0]), r); self.pal = PALS[K.pick('palette', sorted(PALS), r)]
        R = C.races(S0, self.room); win = K.pick('winner', sorted({x[0] for x in R}), r); R = [x for x in R if x[0] == win]
        line = K.pick('lineup', sorted({C.key(x) for x in R}), r); race = r.choice([x for x in R if C.key(x) == line and x[6] == min(y[6] for y in R if C.key(y) == line)])     # of its docks, the one with the fewest spots missed
        ok, self.floor, self.solid = free_map(self.room, S0); dock = dock_at(ok, race[3]); order = race[:2] + race[2]; r.shuffle(order); self.plans = order; need = race[4] + 4
        self.runs = [rows(self.room, dock, 1500, S0, True) if p == 'rows' else run(p, self.room, dock, need, random.Random(self.seed * 5 + j), style=S0, stop=True) for j, p in enumerate(order)]
        ends = [len(S) - 1 if S[-1] >= 1 else 10 ** 6 for _, S in self.runs]; self.win = int(np.argmin(ends)); assert order[self.win] == win and sorted(ends)[1] > ends[self.win]
        E = self.end = ends[self.win]; self.speed = E / float(self.land)                    # steps a frame: the winner is done on the bar line; all the same
        self.over = [missed(self.floor, P, E) for P, _ in self.runs]; share = [float(S[min(E, len(S) - 1)]) for _, S in self.runs]; self.second = max((j for j in range(4) if j != self.win), key=lambda j: share[j])
        self.facts = dict(winner=win, second=order[self.second], dock=race[3], steps=E, at_the_line={p: round(s, 3) for p, s in zip(order, share)}, missed=len(self.over[self.second][1]))
        self.place(random.Random(self.seed + 4))

    def place(self, rng):
        """The room drawn, once, for all four."""
        S0 = self.LOOKS or self.STYLE; self.at = [(48, 372), (556, 372), (48, 916), (556, 916)]; rw, rh = GW * CELL, GH * CELL; self.wh = (rw, rh); self.furn = np.zeros((rh, rw, 4), np.float32)
        self.grounds(rh, rw, rng)
        for x, y, w, h, kind in C.PLACES[S0][self.room]: self.piece(x * CELL, y * CELL, w * CELL, h * CELL, kind)
        a = self.furn[..., 3]; self.fsh = cv2.warpAffine(cv2.GaussianBlur(a, (0, 0), 6), np.float32([[1, 0, 7], [0, 1, 9]]), (rw, rh))[..., None] * .45; self.body = [self.machine(c) for c in self.pal]
        F = np.argwhere(self.floor); out = np.argwhere(~self.floor); self.edge = out, F[np.argmin(((out[:, None] - F[None]) ** 2).sum(2), 1)]          # a corner nobody can reach (never counted) goes with the floor next to it
        self.rewind()

    def grounds(self, rh, rw, rng):
        """The floor clean and dirty, drawn once; every machine gets the same one."""
        if self.room in LOOK: f, kind, k, dust, a = LOOK[self.room]; c = f(rh, rw, self.seed)
        else: c = boards(rh, rw, WOOD, self.seed); rug(c, RUG); kind, k, dust, a = 'crumbs', .5, (122, 116, 106), .4
        plain = c; c = self.printed(c); self.cleaned = np.clip(c * 1.12 + 10, 0, 255).astype(np.uint8); c = plain; d = np.ascontiguousarray(dusty(c, k, dust, a)).astype(np.float32); mess(kind, d, rng); self.dirty = np.clip(d, 0, 255).astype(np.uint8)

    def printed(self, c):
        """Knob `floor`: `name` puts a carpet with the band's name on it under the mess, in the biggest place with no furniture; it is read as the
        floor gets clean, and the dirt hides all of it until then."""
        if getattr(self, 'under', 'plain') != 'name': return c
        free = self.solid == 0; h = np.zeros(GW, int); best = (0, 0, 0, 0, 0)
        for y in range(GH):                                                       # the largest free rectangle, weighed for a wide one
            h = np.where(free[y], h + 1, 0)
            for x in range(GW):
                m = 10 ** 6
                for x1 in range(x, GW):
                    m = min(m, h[x1])
                    if m < 8: break
                    w = x1 - x + 1; q = min(w, m * 2.4) * min(m, w * .8)
                    if q > best[0]: best = (q, x, y - m + 1, w, m)
        _, x, y, w, m = best; x0, y0, x1, y1 = [int(v * CELL) for v in (x + .8, y + .8, x + w - .8, y + m - .8)]; ink, ground = (255, 236, 196), RUGS[self.seed % len(RUGS)]; im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        d.rectangle((x0, y0, x1, y1), fill=ground); d.rectangle((x0 + 7, y0 + 7, x1 - 7, y1 - 7), outline=ink, width=4); bw, bh = x1 - x0 - 34, y1 - y0 - 30; rows_ = ['CLOSE', 'QUARTERS']; sz = 400
        while sz > 20:
            f = font(HEAD, sz); B = [f.getbbox(t) for t in rows_]; hs = [b[3] - b[1] for b in B]
            if max(b[2] - b[0] for b in B) <= bw and sum(hs) + .22 * sz <= bh: break
            sz -= 4
        f1 = f; big = 400                                                         # the short word as wide as the long one, when there is height for it
        while big > sz and (font(HEAD, big).getbbox('CLOSE')[2] > font(HEAD, sz).getbbox('QUARTERS')[2] or (font(HEAD, big).getbbox('CLOSE')[3] - font(HEAD, big).getbbox('CLOSE')[1]) + hs[1] + .22 * sz > bh): big -= 4
        f0 = font(HEAD, big); b0 = f0.getbbox('CLOSE'); h0 = b0[3] - b0[1]; tot = h0 + hs[1] + .22 * sz; top = (y0 + y1) / 2 - tot / 2; cx = (x0 + x1) / 2
        d.text((cx, top + h0 / 2), 'CLOSE', font=f0, fill=ink, anchor='mm'); d.text((cx, top + h0 + .22 * sz + hs[1] / 2), 'QUARTERS', font=f1, fill=ink, anchor='mm')
        o = np.asarray(im).astype(np.float32); wv = 1 + .05 * noise(o.shape[0], o.shape[1], .8, 5)[..., None]; k = np.zeros(o.shape[:2] + (1,), np.float32); k[y0:y1, x0:x1] = 1; self.rugbox = (x0, y0, x1, y1); return o * (1 + (wv - 1) * k)

    def rect(self, x0, y0, x1, y1, c): cv2.rectangle(self.furn, (int(x0), int(y0)), (int(x1) - 1, int(y1) - 1), tuple(map(float, c)) + (1.0,), -1)
    def blob(self, x, y, rx, ry, c, a=0): cv2.ellipse(self.furn, (int(x), int(y)), (int(rx), int(ry)), a, 0, 360, tuple(map(float, c)) + (1.0,), -1, cv2.LINE_AA)

    def piece(self, x, y, w, h, kind):
        A, O = self.rect, self.blob; mx, my = x + w / 2, y + h / 2
        if kind in ('sofa', 'sofar'):
            b = .3 if kind == 'sofa' else 0; A(x, y, x + w, y + h, (52, 98, 108)); A(x + w * b + 5 * (b == 0), y + 14, x + w * (b + .7) - 5, my - 2, (86, 146, 154)); A(x + w * b + 5 * (b == 0), my + 2, x + w * (b + .7) - 5, y + h - 14, (86, 146, 154))
        elif kind == 'sofah':
            A(x, y, x + w, y + h, (92, 44, 110))
            for k in range(3): A(x + 14 + k * (w - 28) / 3, y + h * .32, x + 10 + (k + 1) * (w - 28) / 3, y + h - 5, (146, 82, 168))
        elif kind == 'bed':
            A(x, y, x + w, y + h, (96, 66, 50)); A(x + 7, y + 7, x + w - 7, y + h - 7, (232, 228, 220)); A(x + 7, y + h * .42, x + w - 7, y + h - 7, (92, 116, 188))
            for k in (0, 1): A(x + 20 + k * (w / 2 - 10), y + 18, x + w / 2 - 14 + k * (w / 2 - 10), y + 58, (250, 250, 250))
        elif kind == 'kidbed':
            A(x, y, x + w, y + h, (240, 236, 226)); A(x + 7, y + 7, x + w - 7, y + h - 7, (250, 250, 250)); A(x + 28, y + 16, x + w - 28, y + 56, (255, 224, 120)); A(x + 7, y + h * .36, x + w - 7, y + h - 7, (255, 132, 110))
            for k in range(9): O(x + 28 + (k % 3) * 45, y + h * .36 + 28 + (k // 3) * 40, 9, 9, (255, 236, 200))
        elif kind == 'shelf':
            A(x, y, x + w, y + h, (236, 226, 206))
            for k in range(11): A(x + 8 + k * 12.4, y + 10, x + 18 + k * 12.4, y + h - 9, BRICKS[(k * 5) % 6])
        elif kind == 'roundtable': O(mx, my, w / 2, h / 2, (255, 206, 92)); O(mx, my, w / 2 - 7, h / 2 - 7, (255, 224, 140)); A(mx - 24, my - 16, mx + 12, my + 12, (255, 255, 255)); O(mx - 6, my - 2, 8, 6, (90, 170, 240))
        elif kind == 'bar':
            A(x, y, x + w, y + h, (58, 40, 40)); A(x + 5, y + 5, x + w - 5, y + h - 5, (88, 60, 56))
            for k in range(8): O(x + 22 + (k % 4) * 45, y + 26 + (k // 4) * 38, 10, 10, (240, 240, 244)); O(x + 22 + (k % 4) * 45, y + 26 + (k // 4) * 38, 7, 7, ((226, 52, 60), (255, 196, 60), (90, 200, 255))[k % 3])
        elif kind == 'speaker': A(x, y, x + w, y + h, (26, 24, 32)); O(mx, my - 8, w * .34, w * .34, (62, 58, 76)); O(mx, my - 8, w * .2, w * .2, (20, 18, 26)); O(mx, my - 8, w * .08, w * .08, (150, 90, 240))
        elif kind == 'petbed': O(mx, my, w / 2, h / 2, (120, 84, 72)); O(mx, my, w / 2 - 15, h / 2 - 14, (222, 200, 176)); O(mx + 6, my, 26, 20, (214, 146, 84)); O(mx + 28, my - 12, 13, 12, (222, 156, 94)); O(mx - 22, my + 10, 15, 6, (190, 124, 66), 30)       # the dog slept through all of it
        elif kind == 'cattree': A(x, y, x + w, y + h, (196, 170, 140)); O(mx, my, w * .36, h * .36, (150, 124, 98)); O(mx, my, w * .25, h * .25, (222, 200, 172)); O(x + 20, y + 20, 11, 11, (120, 96, 74))
        elif kind == 'mirrors':
            A(x, y, x + w, y + h, (52, 46, 54)); A(x + 6, y + h - 14, x + w - 6, y + h - 6, (96, 84, 92))
            for k in range(5): A(x + 24 + k * 92, y + 7, x + 88 + k * 92, y + 28, (176, 212, 224)); O(x + 100 + k * 92, y + 20, 7, 7, ((240, 120, 170), (120, 200, 190))[k % 2])
        elif kind == 'chair': O(mx, my, w / 2, h / 2, (170, 174, 182)); O(mx, my, w / 2 - 4, h / 2 - 4, (112, 116, 124)); A(x + 14, y + 16, x + w - 14, y + h - 10, (150, 32, 52)); A(x + 14, y + 10, x + w - 14, y + 22, (188, 52, 72))
        elif kind == 'basin': A(x, y, x + w, y + h, (60, 54, 62)); O(mx + 14, my, 38, 30, (244, 246, 250)); O(mx + 14, my, 28, 20, (206, 216, 226)); A(x + 8, y + 18, x + 36, y + h - 18, (170, 44, 64))
        elif kind == 'bench':
            A(x, y, x + w, y + h, (134, 92, 56)); A(x + 5, y + 5, x + w - 5, y + h - 5, (176, 128, 80)); A(x + 24, y + 22, x + 96, y + 32, (180, 186, 196)); A(x + 96, y + 18, x + 124, y + 38, (214, 60, 50)); O(x + 180, y + 40, 17, 17, (70, 76, 88)); A(x + 230, y + 18, x + 286, y + 60, (226, 190, 130))
        elif kind == 'saw': A(x, y, x + w, y + h, (64, 72, 84)); A(x + 6, y + 6, x + w - 6, y + h - 6, (146, 154, 166)); A(mx - 3, y + 26, mx + 3, y + h - 26, (24, 26, 32)); A(mx - 1, y + 32, mx + 1, y + h - 32, (240, 244, 250)); A(x + 14, y + 6, x + 22, y + h - 6, (255, 180, 50))
        elif kind == 'planks':
            for k in range(5): A(x + k * w / 5, y, x + (k + 1) * w / 5 - 2, y + h - (k % 3) * 7, ((214, 170, 110), (196, 148, 90), (224, 184, 126))[k % 3])
        elif kind in ('counter', 'island'):
            A(x, y, x + w, y + h, (196, 200, 204)); A(x + 5, y + 5, x + w - 5, y + h - 5, (236, 236, 232))
            if kind == 'counter':
                A(x + 60, y + 12, x + 150, y + h - 10, (170, 178, 186)); A(x + 300, y + 8, x + 390, y + h - 8, (34, 34, 40))
                for k in range(4): O(x + 322 + (k % 2) * 46, y + 20 + (k // 2) * 20, 8, 7, (86, 86, 96))
            else: O(x + 60, my, 30, 30, (96, 150, 170)); O(x + 60, my, 23, 23, (250, 240, 214)); A(x + 112, my - 26, x + 176, my + 26, (188, 136, 84)); O(x + 144, my, 17, 12, (244, 224, 178))
        elif kind == 'fridge': A(x, y, x + w, y + h, (196, 204, 212)); A(x + 5, y + 5, x + w - 5, y + h - 5, (224, 230, 236)); A(x + 5, y + h * .4, x + w - 5, y + h * .4 + 3, (150, 158, 168))
        elif kind == 'plant':
            A(x, y, x + w, y + h, (92, 60, 44))
            for k in range(9): a = k * .7; O(mx + 15 * math.cos(a), my + 13 * math.sin(a), 19, 8, (62, 132, 74) if k % 2 else (92, 170, 92), math.degrees(a))
        elif kind == 'tv': A(x, y, x + w, y + h, (70, 56, 50)); A(x + 10, y + h * .4, x + w - 10, y + h * .62, (22, 24, 32)); A(x + 14, y + h * .44, x + w - 14, y + h * .5, (90, 170, 230))
        else: A(x, y, x + w, y + h, (112, 78, 56) if kind == 'box' else (172, 126, 84)); A(x + 5, y + 5, x + w - 5, y + h - 5, (142, 102, 72) if kind == 'box' else (198, 152, 104))

    # ---- the machine: RGBA facing up, drawn four times too big
    N, Z = 84, 4
    def canvas(self): return np.zeros((self.N * self.Z, self.N * self.Z, 4), np.uint8)
    def bar(self, s, x0, y0, x1, y1, c, rad=3):
        z = self.Z; m = self.N / 2; im = Image.fromarray(s); ImageDraw.Draw(im).rounded_rectangle([(m + x0) * z, (m + y0) * z, (m + x1) * z, (m + y1) * z], rad * z, fill=tuple(int(v) for v in c) + (255,)); s[:] = np.asarray(im)
    def dot(self, s, x, y, r, c): cv2.circle(s, (int((self.N / 2 + x) * self.Z), int((self.N / 2 + y) * self.Z)), int(r * self.Z), tuple(int(v) for v in c) + (255,), -1, cv2.LINE_AA)

    def machine(self, col):
        s = self.canvas(); self.dot(s, 0, 0, 31, (244, 246, 250)); self.dot(s, 0, 0, 26, col); self.dot(s, 0, 2, 11, (30, 32, 40)); self.dot(s, 0, 2, 6, (74, 78, 92)); self.dot(s, 0, -19, 4.5, (255, 255, 255)); self.bar(s, -14, -31, 14, -27, (52, 56, 68), 2); return s

    def put(self, R, spr, x, y, h):
        """The machine at (x, y) px, facing h, with its shadow."""
        z = self.Z; m = self.N * z / 2.0; a = h + math.pi / 2; c, s = math.cos(a) / z, math.sin(a) / z; H0, W0 = R.shape[:2]; n = int(self.N * .75)
        x0, y0, x1, y1 = max(0, int(x) - n), max(0, int(y) - n), min(W0, int(x) + n), min(H0, int(y) + n)
        for dx, dy, sh in ((4, 6, True), (0, 0, False)):
            M = np.float32([[c, -s, x + dx - x0 - m * c + m * s], [s, c, y + dy - y0 - m * s - m * c]]); im = cv2.warpAffine(cv2.GaussianBlur(spr, (0, 0), z / 2.2), M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR).astype(np.float32); al = im[..., 3:] / 255
            R[y0:y1, x0:x1] = R[y0:y1, x0:x1] * (1 - .45 * al) if sh else R[y0:y1, x0:x1] * (1 - al) + im[..., :3]                   # the sprite's own colours are already times its alpha

    def rewind(self): self.done = [np.zeros((GH, GW), np.float32) for _ in range(4)]; self.way = [np.zeros((GH, GW), np.float32) for _ in range(4)]; self.sw = [0] * 4; self.dir = [-math.pi / 2] * 4

    def mask(self, cells):
        """Cells to px: the count itself, with round corners. A cell that is not done is never painted done."""
        rw, rh = self.wh; m = cv2.resize(cells, (rw, rh), interpolation=cv2.INTER_LINEAR); m = np.clip((m - .5) * 5 + .5, 0, 1); return m[..., None]

    def ground(self, j, m): return self.dirty * (1 - m) + self.cleaned * m
    def over_ground(self, R, j, x, y, h): pass

    def picture(self, i):
        o = np.empty((H, W, 3), np.uint8); o[:] = self.BG; s = min(i, self.land) * self.speed; end = i >= self.land; rw, rh = self.wh; words = []; u = ease((i - self.land) / 9.0) if end else 0.0; w2 = 476; th = int(rh * w2 / rw); f = w2 / rw
        for j, (P, S) in enumerate(self.runs):
            k = min(int(s), len(P) - 1)
            for q in range(self.sw[j], k + 1):
                c = under(*P[q]); self.done[j][c[:, 0], c[:, 1]] = 1; v = P[min(q + 1, len(P) - 1)] - P[max(0, q - 1)]; self.way[j][c[:, 0], c[:, 1]] = 1 if v[1] - .3 * v[0] < 0 else -1
            (oy, ox), (ny, nx) = self.edge[0].T, self.edge[1].T
            for g in (self.done[j], self.way[j]): g[oy, ox] = g[ny, nx]
            self.sw[j] = max(self.sw[j], k + 1); R = self.ground(j, self.mask(self.done[j])); R = R * (1 - self.fsh); a = self.furn[..., 3:]; R = (R * (1 - a) + self.furn[..., :3] * a).astype(np.float32); col = self.pal[j]
            p = P[k] + (P[min(k + 1, len(P) - 1)] - P[k]) * (s - int(s)); x, y = (float(p[0]) + .5) * CELL, (float(p[1]) + .5) * CELL; v = P[min(k + 4, len(P) - 1)] - P[max(0, k - 2)]
            if np.hypot(*v) > .5 and not end: d = (math.atan2(v[1], v[0]) - self.dir[j] + math.pi) % (2 * math.pi) - math.pi; self.dir[j] += d * (.34 if i else 1)
            self.over_ground(R, j, x, y, self.dir[j]); self.put(R, self.body[j], x, y, self.dir[j]); won = end and j == self.win
            if end and not won:                                                       # what it missed, lit: only now that the race is over
                left, spots = self.over[j]; near = j == self.second; g = self.mask(left.astype(np.float32)); R *= 1 - (.5 if near else .62) * u
                R = R * (1 - g * u) + (np.float32(self.dirty) * .45 + np.float32((255, 214, 64)) * .6) * g * u
            ax, ay = self.at[j]; tile = cv2.resize(np.clip(R, 0, 255).astype(np.uint8), (w2, th), interpolation=cv2.INTER_AREA) if w2 != rw else np.clip(R, 0, 255).astype(np.uint8)
            b = 7 if won else 3; cv2.rectangle(o, (ax - b, ay + 62 - b), (ax + w2 + b - 1, ay + 62 + th + b - 1), tuple(col) if (won or not end) else mix(col, self.BG, .6), -1); o[ay + 62:ay + 62 + th, ax:ax + w2] = tile
            words.append((j, ax, ay, '100%' if won else '%d%%' % min(99, int(float(S[k]) * 100)), col, won))
        im = Image.fromarray(o); d = ImageDraw.Draw(im)
        for j, x, y, pc, col, won in words:
            nm = self.label(j); near = end and j == self.second; c = tuple(col) if won or near or not end else mix(col, (120, 120, 130), .5); d.text((x, y + 28), nm, font=fit(nm, HEAD, 35, 330), fill=c, anchor='lm'); d.text((x + w2, y + 27), pc, font=font(HEAD, 46), fill=(255, 255, 255) if won or near or not end else (170, 172, 182), anchor='rm')
            if won and getattr(self, 'under', 'plain') == 'name' and hasattr(self, 'rugbox'): y = y + 62 + (8 if (self.rugbox[1] + self.rugbox[3]) / 2 > rh / 2 else th - 106) - 236
            if won: d.rounded_rectangle((x + w2 / 2 - 118, y + 236, x + w2 / 2 + 118, y + 334), 22, fill=tuple(col)); d.text((x + w2 / 2, y + 284), '1st', font=font(HEAD, 74), fill=(14, 16, 22), anchor='mm')
            if near: self.rings(d, x, y + 62, f, th, w2, i - self.land)
        self.extra(im, d, i); return self.type(np.asarray(im), [(self.headline(end), HEAD, 52, (255, 255, 255), W / 2, 298)], credit=(255, 255, 255), cy=self.FOOT, face='DejaVuSans-Bold.ttf', size=36)

    FOOT = 1476; NAMED = '@close__quarters'                              # 2026-12-27: the cleaning races' credit, white and 36 px (was grey, 26): 1.1M views in five days, nobody could read whose song it was
    def label(self, j): return C.name(self.STYLE, self.plans[j])
    def extra(self, im, d, i): pass                                     # the league's table (league_video.py)

    def headline(self, end):
        A = self.label(self.win).lower().capitalize(); B = self.label(self.second).lower(); n = len(self.over[self.second][1])
        return self.HOOK + '\n' + self.WHICH if not end else '%s wins.\n%s missed %s.' % (A, B, 'one ' + self.LEFT if n == 1 else '%d %s' % (n, self.LEFT + ('es' if self.LEFT.endswith('ch') else 's')))

    def rings(self, d, x, y, f, th, w2, k):
        """A ring closes on every spot the runner-up missed; the label sits by the biggest."""
        spots = self.over[self.second][1]; Y = (255, 224, 72); u = ease((k - 12) / 9.0)
        if u <= 0: return
        at = []
        for sx, sy, hw, hh, _ in spots:
            z = 1 + 1.6 * (1 - u); cx, cy = x + (sx + .5) * CELL * f, y + (sy + .5) * CELL * f; rx, ry = max(24, hw * CELL * f + 12) * z, max(24, hh * CELL * f + 12) * z; at.append((cx, cy, rx, ry)); q = min(rx, ry)
            for g, c, t in ((0, (20, 20, 24), 10), (2, Y, 6)): d.rounded_rectangle((cx - rx + g, cy - ry + g, cx + rx - g, cy + ry - g), q - g, outline=c, width=t)
        if u < 1: return
        t = 'missed one' if len(spots) == 1 else 'missed %d' % len(spots); ft = font(HEAD, 32); w = ft.getlength(t) + 28; cx, cy, rx, ry = at[0]
        best = None
        for bx, by in ((cx, cy + ry + 32), (cx, cy - ry - 32), (cx + rx + w / 2 + 6, cy), (cx - rx - w / 2 - 6, cy), (x + w2 / 2, y + th / 2)):
            bx = min(max(bx, x + w / 2 + 8), x + w2 - w / 2 - 8); by = min(max(by, y + 30), y + th - 30)
            hit = sum(max(0, w / 2 + q[2] + 4 - abs(bx - q[0])) * max(0, 27 + q[3] - abs(by - q[1])) for q in at)
            if best is None or hit < best[0] - .5: best = (hit, bx, by)
        _, bx, by = best; d.rounded_rectangle((bx - w / 2, by - 23, bx + w / 2, by + 23), 12, fill=Y); d.text((bx, by), t, font=ft, fill=(22, 20, 10), anchor='mm')

    def rings(self, d, x, y, f, th, w2, k):
        """A ring closes on every spot the runner-up missed; the label sits by the biggest."""
        spots = self.over[self.second][1]; Y = (255, 224, 72); u = ease((k - 12) / 9.0)
        if u <= 0: return
        at = []
        for sx, sy, hw, hh, _ in spots:
            z = 1 + 1.6 * (1 - u); cx, cy = x + (sx + .5) * CELL * f, y + (sy + .5) * CELL * f; rx, ry = max(24, hw * CELL * f + 12) * z, max(24, hh * CELL * f + 12) * z; at.append((cx, cy, rx, ry)); q = min(rx, ry)
            for g, c, t in ((0, (20, 20, 24), 10), (2, Y, 6)): d.rounded_rectangle((cx - rx + g, cy - ry + g, cx + rx - g, cy + ry - g), q - g, outline=c, width=t)
        if u < 1: return
        t = 'missed one' if len(spots) == 1 else 'missed %d' % len(spots); ft = font(HEAD, 32); w = ft.getlength(t) + 28; cx, cy, rx, ry = at[0]
        best = None
        for bx, by in ((cx, cy + ry + 32), (cx, cy - ry - 32), (cx + rx + w / 2 + 6, cy), (cx - rx - w / 2 - 6, cy), (x + w2 / 2, y + th / 2)):
            bx = min(max(bx, x + w / 2 + 8), x + w2 - w / 2 - 8); by = min(max(by, y + 30), y + th - 30)
            hit = sum(max(0, w / 2 + q[2] + 4 - abs(bx - q[0])) * max(0, 27 + q[3] - abs(by - q[1])) for q in at)
            if best is None or hit < best[0] - .5: best = (hit, bx, by)
        _, bx, by = best; d.rounded_rectangle((bx - w / 2, by - 23, bx + w / 2, by + 23), 12, fill=Y); d.text((bx, by), t, font=ft, fill=(22, 20, 10), anchor='mm')

if __name__ == '__main__':
    if sys.argv[1:] == ['--table']:
        t = table()                                                       # first: an open file is an empty one while this runs
        with open(os.path.join(HERE, 'cleanraces.json'), 'w', encoding='utf-8') as fh: json.dump(t, fh, separators=(',', ':'))
    else: main(Video)
