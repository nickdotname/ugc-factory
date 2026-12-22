#!/usr/bin/env python3
"""Four robot vacuums, four of five ideas, the same messy room: which one finishes first? (@algorithm.races, style `vacuum`).

    python studio/vacuum_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/vacuum_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

The page's shown posts are races on one problem that starts at once (paths 16 of 25, sorts 5 of 27). Here the problem is a
thing people own. Every robot has the same size and speed and starts at the same dock in the same room (same furniture, same
crumbs); only the plan differs, and each plan is really run, step by step, on a grid of floor cells:
  bounce   drive straight, hit something, turn a random way (the first home robots)
  spiral   wind outwards until it hits something, drive off, spiral again
  edges    hug the wall, then what it has already cleaned, round and round inwards
  nearest  always the closest dirt it can reach (breadth-first search), and nothing else
  rows     lanes there and back, the shortest way to the nearest dirt when one ends (boustrophedon + breadth-first search);
           this robot has a map, so it picks the best of six ways to lay the lanes
"N%" is the share of the reachable floor cleaned so far. The winner reaches 100% on a bar line; the others show how far they got.
Measured over all 6 rooms and 3 docks: following the edge wins whenever it runs, without it the map does. Two of the four
line-ups leave the edge robot out, so the winner is not the same every time.
Knobs: room (the subject), dock, palette, order."""
from collections import deque
from onewait import *

PALS = {'arcade': [(60, 240, 176), (255, 88, 210), (255, 170, 60), (90, 168, 255)], 'candy': [(255, 122, 194), (83, 214, 255), (255, 214, 90), (169, 139, 255)], 'neon': [(47, 168, 255), (255, 77, 109), (55, 224, 141), (255, 194, 61)]}
GW, GH = 48, 46; Q = 3; CELL = 10                         # the room in cells, the robot's radius in cells, a cell in px
ROOMS = {   # furniture as (x, y, w, h, kind): what the robots have to go round
    'living': [(0, 8, 9, 22, 'sofa'), (17, 12, 13, 11, 'table'), (40, 0, 8, 7, 'plant'), (31, 38, 17, 8, 'tv')],
    'bedroom': [(14, 0, 21, 21, 'bed'), (0, 0, 7, 7, 'box'), (42, 26, 6, 16, 'box')],
    'kitchen': [(0, 0, 48, 6, 'box'), (16, 18, 16, 12, 'table'), (0, 36, 8, 10, 'box')],
    'hall': [(0, 0, 10, 8, 'plant'), (38, 0, 10, 8, 'plant')],
    'office': [(26, 0, 22, 9, 'tv'), (0, 0, 7, 22, 'box'), (26, 24, 8, 8, 'plant')],
    'studio': [(0, 0, 18, 17, 'bed'), (39, 14, 9, 18, 'sofa'), (18, 28, 9, 9, 'table')]}
NAMES = {'bounce': ('Random bounce', 'hit something, turn'), 'spiral': ('Spiral', 'wind out, move on'), 'nearest': ('Nearest dirt', 'whatever is closest'), 'edges': ('Follow the edge', 'round and inwards'), 'rows': ('Rows, mapped', 'up, down, next lane')}
WOOD, RUG = (150, 118, 92), (92, 84, 118)


def free_map(room):
    """Which cells the robot's middle can be in, and which cells of floor can be reached at all."""
    solid = np.zeros((GH, GW), np.uint8)
    for x, y, w, h, _ in ROOMS[room]: solid[y:y + h, x:x + w] = 1
    disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * Q + 1, 2 * Q + 1)); pad = cv2.copyMakeBorder(solid, Q, Q, Q, Q, cv2.BORDER_CONSTANT, value=1)
    ok = cv2.dilate(pad, disc)[Q:-Q, Q:-Q] == 0; ok[:Q] = ok[-Q:] = False; ok[:, :Q] = ok[:, -Q:] = False
    n, lab = cv2.connectedComponents(ok.astype(np.uint8), connectivity=4); big = 1 + int(np.argmax([(lab == k).sum() for k in range(1, n)])); ok = lab == big
    return ok, cv2.dilate(ok.astype(np.uint8), disc) > 0, solid > 0


def run(plan, room, dock, steps, rnd, lanes=((0, -1), 1)):
    """Where the robot's middle is after each step (about one cell a step), and the share of the floor clean after it."""
    ok, floor, _ = free_map(room); clean = np.zeros((GH, GW), bool); yy, xx = np.mgrid[-Q:Q + 1, -Q:Q + 1]; D = np.argwhere(yy * yy + xx * xx <= Q * Q + 1) - Q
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
    return np.array([dock] + P), np.array([0.0] + S)


def rows(room, dock, steps):
    """The mapped robot: it knows the room, so it tries lanes up-and-down and side-to-side, both ways, and drives the shortest."""
    R = [run('rows', room, dock, steps, random.Random(0), (h, l)) for h in ((0, -1), (1, 0), (-1, 0)) for l in (1, -1)]
    return min(R, key=lambda q: int(np.argmax(q[1] >= .9995)) if (q[1] >= .9995).any() else 10 ** 6)


class Video(Base):
    STYLE, SECS = 'vacuum', (12, 18)

    def plan(self, r):
        self.room = K.pick('room', sorted(ROOMS), r); self.pal = PALS[K.pick('palette', sorted(PALS), r)]; order = K.pick('order', ['bounce-spiral-edges-rows', 'rows-bounce-nearest-spiral', 'nearest-edges-spiral-bounce', 'spiral-nearest-bounce-rows'], r).split('-')
        ok, self.floor, self.solid = free_map(self.room); ys, xs = np.nonzero(ok); side = K.pick('dock', ['left', 'middle', 'right'], r); k = int(np.argmax(ys * 3 - np.abs(xs - {'left': 0, 'middle': 24, 'right': GW}[side]) * .25)); dock = (int(xs[k]), int(ys[k])); self.dock = dock
        self.plans = order; self.runs = [rows(self.room, dock, 2600) if p == 'rows' else run(p, self.room, dock, 2600, random.Random(self.seed * 5 + j)) for j, p in enumerate(order)]
        ends = [int(np.argmax(S >= .9995)) if (S >= .9995).any() else 10 ** 6 for _, S in self.runs]; self.win = int(np.argmin(ends)); assert ends[self.win] < 10 ** 5
        self.speed = ends[self.win] / float(self.land)                                    # steps a frame: the winner is done on the bar line; all the same
        self.facts = dict(winner=order[self.win], steps=ends[self.win], at_the_line={p: round(float(S[ends[self.win]]), 3) for p, (_, S) in zip(order, self.runs)})
        rng = random.Random(self.seed + 4); self.at = [(48, 372), (556, 372), (48, 916), (556, 916)]; rw, rh = GW * CELL, GH * CELL; self.wh = (rw, rh)
        # the room, clean and dirty, drawn once; every robot gets the same one
        yy, xx = np.mgrid[0:rh, 0:rw].astype(np.float32); pl = (yy // 26).astype(int); c = np.empty((rh, rw, 3), np.float32); c[:] = WOOD; tone = np.random.default_rng(self.seed).uniform(.9, 1.1, 64); c *= tone[(pl * 7 + ((xx + (pl % 3) * 97) // 170).astype(int)) % 64][..., None]
        c *= (1 - .3 * ((yy % 26) < 1.2))[..., None] * (1 + .03 * noise(rh, rw, 1.2, 3))[..., None]
        rg = (int(rw * .28), int(rh * .2), int(rw * .74), int(rh * .62)); cv2.rectangle(c, rg[:2], rg[2:], RUG, -1); cv2.rectangle(c, (rg[0] + 10, rg[1] + 10), (rg[2] - 10, rg[3] - 10), tuple(v * 1.3 for v in RUG), 3)
        self.cleaned = np.clip(c * 1.16 + 14, 0, 255).astype(np.uint8); d = c * .58
        dust = np.clip(.35 + .3 * noise(rh, rw, 14, 5) + .2 * noise(rh, rw, 2, 6), 0, 1)[..., None]; d = d * (1 - .4 * dust) + np.array((122, 116, 106), np.float32) * .4 * dust
        for _ in range(560):
            x, y = rng.randrange(rw), rng.randrange(rh); cv2.circle(d, (x, y), rng.choice([1, 2, 2, 3, 4]), rng.choice([(226, 190, 120), (196, 120, 70), (238, 232, 214), (120, 84, 54), (214, 70, 60)]), -1, cv2.LINE_AA)
        self.dirty = np.clip(d, 0, 255).astype(np.uint8); self.furn = np.zeros((rh, rw, 4), np.float32)
        for x, y, w, h, kind in ROOMS[self.room]: self.piece(x * CELL, y * CELL, w * CELL, h * CELL, kind)
        a = self.furn[..., 3]; self.fsh = cv2.warpAffine(cv2.GaussianBlur(a, (0, 0), 6), np.float32([[1, 0, 7], [0, 1, 9]]), (rw, rh))[..., None] * .45; self.rewind()

    def piece(self, x, y, w, h, kind):
        f = self.furn; A = lambda x0, y0, x1, y1, c: cv2.rectangle(f, (int(x0), int(y0)), (int(x1) - 1, int(y1) - 1), tuple(c) + (1.0,), -1)
        if kind == 'sofa':
            A(x, y, x + w, y + h, (52, 98, 108)); A(x + w * .3, y + 14, x + w - 5, y + h / 2 - 2, (86, 146, 154)); A(x + w * .3, y + h / 2 + 2, x + w - 5, y + h - 14, (86, 146, 154))
        elif kind == 'bed':
            A(x, y, x + w, y + h, (96, 66, 50)); A(x + 7, y + 7, x + w - 7, y + h - 7, (232, 228, 220)); A(x + 7, y + h * .42, x + w - 7, y + h - 7, (92, 116, 188))
            for k in (0, 1): A(x + 20 + k * (w / 2 - 10), y + 18, x + w / 2 - 14 + k * (w / 2 - 10), y + 58, (250, 250, 250))
        elif kind == 'plant':
            A(x, y, x + w, y + h, (92, 60, 44)); c = (int(x + w / 2), int(y + h / 2))
            for k in range(9): a = k * .7; cv2.ellipse(f, (int(c[0] + 15 * math.cos(a)), int(c[1] + 13 * math.sin(a))), (19, 8), math.degrees(a), 0, 360, ((62, 132, 74) if k % 2 else (92, 170, 92)) + (1.0,), -1, cv2.LINE_AA)
        elif kind == 'tv': A(x, y, x + w, y + h, (70, 56, 50)); A(x + 10, y + h * .4, x + w - 10, y + h * .62, (22, 24, 32)); A(x + 14, y + h * .44, x + w - 14, y + h * .5, (90, 170, 230))
        else: A(x, y, x + w, y + h, (112, 78, 56) if kind == 'box' else (172, 126, 84)); A(x + 5, y + 5, x + w - 5, y + h - 5, (142, 102, 72) if kind == 'box' else (198, 152, 104))

    def rewind(self): self.masks = [np.zeros((self.wh[1], self.wh[0]), np.uint8) for _ in range(4)]; self.sw = [0] * 4

    def picture(self, i):
        o = np.empty((H, W, 3), np.uint8); o[:] = (16, 18, 26); s = min(i, self.land) * self.speed; end = i >= self.land; rw, rh = self.wh; words = []
        for j, (P, S) in enumerate(self.runs):
            k = int(s)
            for q in range(self.sw[j], k + 1):
                p = P[q]; cv2.circle(self.masks[j], (int((p[0] + .5) * CELL * 8), int((p[1] + .5) * CELL * 8)), int((Q + .62) * CELL * 8), 255, -1, cv2.LINE_AA, 3)
            self.sw[j] = max(self.sw[j], k + 1); m = cv2.merge([self.masks[j]] * 3); R = cv2.add(cv2.multiply(self.cleaned, m, scale=1 / 255), cv2.multiply(self.dirty, 255 - m, scale=1 / 255)).astype(np.float32)
            R *= 1 - self.fsh; a = self.furn[..., 3:]; R = R * (1 - a) + self.furn[..., :3] * a; col = self.pal[j]
            p = P[k] + (P[min(k + 1, len(P) - 1)] - P[k]) * (s - k); c = (int((p[0] + .5) * CELL), int((p[1] + .5) * CELL)); v = P[min(k + 2, len(P) - 1)] - P[max(0, k - 2)]; h = math.atan2(v[1], v[0]) if np.hypot(*v) > .1 else -1.57
            rr = int(Q * CELL * 1.02); cv2.circle(R, (c[0] + 4, c[1] + 6), rr, (18, 16, 18), -1, cv2.LINE_AA); cv2.circle(R, c, rr, (240, 242, 246), -1, cv2.LINE_AA); cv2.circle(R, c, rr - 5, tuple(col), -1, cv2.LINE_AA)
            cv2.circle(R, c, 9, (30, 32, 40), -1, cv2.LINE_AA); cv2.circle(R, (int(c[0] + math.cos(h) * (rr - 9)), int(c[1] + math.sin(h) * (rr - 9))), 5, (255, 255, 255), -1, cv2.LINE_AA)
            won = end and j == self.win; dim = .42 if end and not won else 1.0; x, y = self.at[j]; w2 = 476
            tile = cv2.resize(np.clip(R * dim, 0, 255).astype(np.uint8), (w2, int(rh * w2 / rw)), interpolation=cv2.INTER_AREA) if w2 != rw else np.clip(R * dim, 0, 255).astype(np.uint8)
            b = 7 if won else 3; cv2.rectangle(o, (x - b, y + 62 - b), (x + w2 + b - 1, y + 62 + tile.shape[0] + b - 1), tuple(col) if (won or not end) else mix(col, (16, 18, 26), .6), -1); o[y + 62:y + 62 + tile.shape[0], x:x + w2] = tile
            pc = float(S[k]); words.append((j, x, y, w2, '100%' if won else '%d%%' % min(99, int(pc * 100)), col, won, end))
        im = Image.fromarray(o); d = ImageDraw.Draw(im)
        for j, x, y, w2, pc, col, won, en in words:
            nm, _ = NAMES[self.plans[j]]; c = tuple(col) if won or not en else mix(col, (120, 120, 130), .5); d.text((x, y + 28), nm, font=fit(nm, HEAD, 35, 330), fill=c, anchor='lm'); d.text((x + w2, y + 27), pc, font=font(HEAD, 46), fill=(255, 255, 255) if won or not en else (170, 172, 182), anchor='rm')
            if won: d.rounded_rectangle((x + w2 / 2 - 118, y + 236, x + w2 / 2 + 118, y + 334), 22, fill=tuple(col)); d.text((x + w2 / 2, y + 284), '1st', font=font(HEAD, 74), fill=(14, 16, 22), anchor='mm')
        t = 'same room. same speed.\nwhich vacuum finishes first?' if not end else '%s wins.\nthe rest still have crumbs.' % NAMES[self.plans[self.win]][0].lower().capitalize()
        return self.type(np.asarray(im), [(t, HEAD, 52, (255, 255, 255), W / 2, 298)], credit=(170, 174, 188), cy=1476)


if __name__ == '__main__': main(Video)
