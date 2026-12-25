#!/usr/bin/env python3
"""The robot vacuum race in 3D-lit rooms, laid on the song's grid (@algorithm.races, style `beatvac`): `vacuum` (546,778 views on one post) with
the beat under it instead of on top of it.

    python studio/beatvac_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/beatvac_video.py SONG_DIR SEED SHEET.png --frames 0,60,200
    python studio/beatvac_video.py --table                      (runs every race again and writes beatraces.json)
    python studio/beatvac_video.py SONG_DIR SEED - --speed      (prints how even the motion is, beside the live vacuum's)

One messy room from above, four rivals with a plan each, really run (studio/vacuum_video.py run()), a count that is the picture cell for cell, a
close second, and what it missed lit only when the race is over. All four drive at ONE constant speed from the first frame to the last, round
their corners (a rounded path, measured along its own length), and the song is the released master, untouched.
What the song decides is where the race lies on it, never how it is driven:
  - the speed: one floor tile (rehearsal: one diamond of the rug) takes exactly an eighth or a sixteenth of the song
  - the stretch: the song's lift comes in the last third, and the winner's last crumb goes on a bar line
  - the mess: it swells a hair on the kick and goes in with a small pop, and a soft ring of light lies under each machine on the snare
Tried and dropped (Dylan, 2026-12-25: "choppy", the sound "weird"): machines pushed by the drum hits, and a stem per machine that went quiet over
clean floor. Smooth motion and the whole song come first. Knobs: room (the subject), winner, lineup."""
import importlib.util, itertools, subprocess, types
import beatrooms as BR
from beatrooms import GW, GH
from onewait import *

# the race engine of vacuum_video.py on this style's own floor (a copy of the module: the live style keeps its grid)
_s = importlib.util.spec_from_file_location('beatvac_engine', os.path.join(HERE, 'vacuum_video.py')); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
V.GW, V.GH, V.C = GW, GH, types.SimpleNamespace(PLACES={'beatvac': BR.ROOMS})
ART = os.path.join(HERE, 'beatvac'); FINE = 4                       # places looked at per cell of road
TW, TH = 504, 567; CELL = TW / GW
AT = [(30, 340), (546, 340), (30, 984), (546, 984)]; LAB = 60
SMART, DUMB = ('edges', 'rows', 'greedy', 'nearest'), ('bounce', 'spiral'); SHARE, SPOTS = .985, 4
UNIT = {'kitchen': 4.0, 'rehearsal': 5.2}; PACE = (20.0, 30.0)          # cells in a tile (or a diamond of the rug); cells a second that look like the live vacuum
NAMES = {'bounce': 'Random bounce', 'spiral': 'Spiral', 'nearest': 'Nearest dirt', 'edges': 'Follow the edge', 'rows': 'Mapped rows', 'greedy': 'Dirtiest first'}
COL = {'blue': (64, 158, 255), 'pink': (255, 84, 142), 'green': (62, 220, 128), 'orange': (255, 164, 52)}
BACK = {'kitchen': (12, 34, 38), 'rehearsal': (24, 16, 38)}


# ---- the races
def road(P, ok, soft=0.0, r=1.5, w=2.0):
    """The way a machine really drives: its cells joined up, every corner rounded, as places FINE to a cell measured along the road itself, so equal
    steps are equal distances. The rounding stays within half a cell of the corner, so on the grid it passes over the same cells. Where the plan
    doubles back on its own track the machine swings round to a side that is free, as a car would, instead of flipping over on the spot."""
    P = np.asarray(P, float); keep = np.r_[True, np.abs(np.diff(P, axis=0)).sum(1) > 1e-9]; P = P[keep]; d = np.diff(P, axis=0); u = d / np.linalg.norm(d, axis=1, keepdims=True); V_ = np.r_[0, 1 + np.nonzero(np.abs(np.diff(u, axis=0)).sum(1) > 1e-6)[0], len(P) - 1]; C_ = [P[V_[0]]]; free = lambda q: 0 <= int(round(q[1])) < GH and 0 <= int(round(q[0])) < GW and ok[int(round(q[1])), int(round(q[0]))]
    for k in range(1, len(V_) - 1):
        a, p, b = C_[-1], P[V_[k]], P[V_[k + 1]]; C_.append(p); la, lb = np.linalg.norm(p - a), np.linalg.norm(b - p)
        if min(la, lb) < 1e-6: continue
        i, o = (p - a) / la, (b - p) / lb
        if i @ o > -.6: continue
        n = np.array([-i[1], i[0]]); side = np.sign(n @ o) if abs(n @ o) > .05 else 1.0; m = min(lb * .9, 4.0)
        for z in (side, -side):
            if m > 1.5 and free(p + n * z * w) and free(p + n * z * w - i): C_ += [p + n * z * w, p + n * z * w - i * .8, p + o * m]; break
    C_ = [np.asarray(c, float) for c in C_ + [P[V_[-1]]]]; C_ = [C_[0]] + [c for c, q in zip(C_[1:], C_) if np.linalg.norm(c - q) > 1e-6]; out = [C_[0]]
    for a, p, b in zip(C_, C_[1:], C_[2:]):
        la, lb = np.linalg.norm(a - p), np.linalg.norm(b - p); off = np.abs((a - p) / la + (b - p) / lb).max() / 4; q = min(r, la / 2, lb / 2, .34 / max(off, 1e-6)); A, B = p + (a - p) / la * q, p + (b - p) / lb * q; t = np.linspace(0, 1, 13)[:, None]; out += list((1 - t) ** 2 * A + 2 * t * (1 - t) * p + t * t * B)
    out = np.array(out + [C_[-1]]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]
    if soft:                                                                     # the tight zigzags of a machine picking up scraps, eased
        t = np.arange(0, L[-1], .05); X = np.stack([np.interp(t, L, out[:, k]) for k in (0, 1)], 1).astype(np.float64); g = np.exp(-.5 * (np.arange(-60, 61) * .05 / soft) ** 2); g /= g.sum(); X = np.stack([np.convolve(np.pad(X[:, k], 60, 'edge'), g, 'valid') for k in (0, 1)], 1); out = np.vstack([out[:1], X, out[-1:]])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]; keep = np.r_[True, np.diff(L) > 1e-9]; at = np.arange(0, L[-1] + 1e-9, 1 / FINE); at = np.r_[at, L[-1]] if L[-1] - at[-1] > 1e-6 else at
    return np.stack([np.interp(at, L[keep], out[keep][:, k]) for k in (0, 1)], 1)


def drive(plan, room, dock, steps, dice=0):
    """The road and the share of the floor clean at every place of it."""
    P, _ = V.rows(room, dock, 1500, 'beatvac', True) if plan == 'rows' else V.run(plan, room, dock, steps, random.Random(dice), style='beatvac', stop=True)
    ok, floor, _ = V.free_map(room, 'beatvac')
    for soft in (.9, .7, .5, .3, 0):                                           # as soft a road as still picks up everything the plan does
        Q_ = road(P, ok, soft); clean = np.zeros((GH, GW), bool); S = []; last = None
        for p in Q_:
            k = (int(round(p[0])), int(round(p[1])))
            if k != last: c = V.under(*p); clean[c[:, 0], c[:, 1]] = True; share = float(clean[floor].mean()); last = k
            S.append(share)
        if plan in DUMB or S[-1] >= 1: break
    n = S.index(1.0) + 1 if S[-1] >= 1 else len(S); return Q_[:n], np.array(S[:n])


def smart(room, side): dock = V.dock_at(V.free_map(room, 'beatvac')[0], side); return dock, {p: drive(p, room, dock, 1500) for p in SMART}


def table():
    out = {}
    for room in BR.ROOMS:
        floor = V.free_map(room, 'beatvac')[1]; out[room] = []
        for side in ('left', 'middle', 'right'):
            dock, R = smart(room, side); end = {p: len(S) - 1 for p, (_, S) in R.items() if S[-1] >= 1}
            for w, p in itertools.permutations(end, 2):
                if end[p] <= end[w]: continue
                share = float(R[p][1][end[w]]); spots = len(V.missed(floor, R[p][0], end[w])[1])
                if share < SHARE or not 1 <= spots <= SPOTS: continue
                for rest in [list(DUMB)] + [[q, b] for q in end if q not in (w, p) and end[q] > end[w] and float(R[q][1][end[w]]) < share for b in DUMB]: out[room].append([w, p, rest, side, end[w], round(share, 4), spots])
        print(room, len(out[room]), sorted({(x[0], x[1], x[3], x[4]) for x in out[room]}))
    return out


def jolt(P, step, n):
    """The largest change of speed a viewer sees from one frame to the next, as a share of the speed, over n frames driven `step` places each."""
    s = np.minimum(np.arange(n + 1) * step, len(P) - 1); X = np.stack([np.interp(s, np.arange(len(P)), P[:, k]) for k in (0, 1)], 1); v = np.linalg.norm(np.diff(X, axis=0), axis=1); return float(np.abs(np.diff(v)).max() * FINE / step)


def db(y): return 20 * math.log10(float(np.sqrt(np.mean(y ** 2))) + 1e-6) if len(y) else -120.0


class Video(Base):
    STYLE, SECS, AFTER = 'beatvac', (13.5, 20.0), 3.0
    HOOK = 'same room. four robots.\nwhich one finishes first?'

    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir, self.seed = song_dir, seed; r = random.Random(seed); self.first = None
        self.room = K.pick('room', sorted(BR.ROOMS), r); self.race(r, t0, t1); self.beat(); self.art(); self.rewind()

    def race(self, r, t0, t1):
        """Which race, and where on the song: a bar line for the last crumb, the lift in the last third, a tile to an eighth or a sixteenth."""
        self.ok, self.floor, self.solid = V.free_map(self.room, 'beatvac'); R = BR.races(self.room); key = lambda x: '+'.join(sorted(x[:2] + x[2]))
        want = {k: K.FORCED[k] for k in ('winner', 'lineup') if K.FORCED.get(k)}; R = [x for x in R if want.get('winner') in (None, x[0]) and want.get('lineup') in (None, key(x))] or R
        sd = os.path.join(audio.SONGS, self.slug)
        with open(os.path.join(sd, 'song.json'), encoding='utf-8') as fh: song = json.load(fh)
        y, sr = audio.read(os.path.join(sd, 'master.ogg'), t0, t1); T = 60 / song['tempo']; lev = lambda a, b: db(y[max(0, int((a - t0) * sr)):int((b - t0) * sr)]); docks = {s: smart(self.room, s) for s in sorted({x[3] for x in R})}; bars = [audio.time_of_beat(song, 4 * k) for k in range(int(audio.beat_of_time(song, t0) // 4), int(audio.beat_of_time(song, t1) // 4) + 1)]; best = None
        for x in R:
            for part in (2, 4):
                v = UNIT[self.room] / (T / part); secs = x[4] / FINE / v
                if not PACE[0] <= v <= PACE[1] or not self.SECS[0] <= secs <= self.SECS[1]: continue
                for e in bars:
                    if e - secs < t0 or e + self.AFTER + TAIL / FPS > t1: continue
                    for l in bars:
                        if not e - .4 * secs <= l <= e - .12 * secs: continue
                        a = max(lev(e - secs, l - 5), lev(l - 5, l - .1)); up = lev(l, e + 2) - a; score = min(up, 7) - .5 * max(0, -19 - lev(e - secs, l)) - 6 * max(jolt(docks[x[3]][1][q][0], v * FINE / FPS, int(x[4] / v / FINE * FPS)) for q in (x[0], x[1], *x[2]) if q in SMART) + .8 * r.random()
                        if best is None or score > best[0]: best = (score, x, v, part, e, l, up)
        if best is None: print('not rendered: no bar line to land on (%s)' % self.slug); sys.exit(3)
        _, x, v, part, e, l, up = best; w, p, rest, side, E, share, spots = x; K.pick('winner', [w], r); K.pick('lineup', [key(x)], r); self.step = v * FINE / FPS; self.land = int(E / self.step); self.end = E      # places a frame, the same number all race long
        self.t0 = e - self.land / FPS; self.n = self.land + int(self.AFTER * FPS) + TAIL; self.t1 = self.t0 + self.n / FPS; self.song = song; self.credit = '\u266a %s \u00b7 %s' % (song.get('title', self.slug), song.get('artist', 'Close Quarters'))
        dock, S = docks[side]; runs = {q: S[q] if q in SMART else max((drive(q, self.room, dock, E // FINE + 40, d) for d in r.sample(range(1000), 60)), key=lambda z: -16 * jolt(z[0], self.step, self.land) - 6 * abs(float(z[1][min(E, len(z[1]) - 1)]) - .7)) for q in (w, p, *rest)}
        order = [w, p] + rest; r.shuffle(order); self.plans = order; self.runs = [runs[q] for q in order]; self.win, self.second = order.index(w), order.index(p); self.skins = r.sample(['blue', 'pink', 'green', 'orange'], 4); self.col = [COL[c] for c in self.skins]
        self.over = [V.missed(self.floor, P, E) for P, _ in self.runs]; sh = [float(S[min(E, len(S) - 1)]) for _, S in self.runs]; assert max(range(4), key=lambda j: sh[j] if j != self.win else -1) == self.second and sh[self.win] == 1
        self.facts = dict(winner=w, second=p, dock=side, cells=round(E / FINE, 1), speed=round(v, 3), tile='1/%d' % (4 * part), at_the_line={q: round(z, 3) for q, z in zip(order, sh)}, missed=spots, jolt=round(max(jolt(P, self.step, self.land) for P, _ in self.runs), 2), lift_at=round(l - self.t0, 2), lift_db=round(up, 1))

    def way(self, i): return max(0.0, self.end - (self.land - min(i, self.land)) * self.step)          # how far everyone has driven: a straight line

    def beat(self):
        """Kicks and snares as frames, each as strong as it is loud in this stretch."""
        a = audio.load(self.slug, self.t0, self.t1); sd = os.path.join(audio.SONGS, self.slug); y, sr = audio.stretch(sd, 'Drums', self.t0, self.t1, float(self.song.get('stems_start_sec') or 0)); H_ = [(t, k, db(y[int(t * sr):int((t + .06) * sr)])) for t, k, _ in a['hit_times'] if k != 'hat']
        ref = np.percentile([q for *_, q in H_], 88) if H_ else 0; self.kicks, self.snares = ([(int(round(t * FPS)), float(np.clip(10 ** ((q - ref) / 20 * .8), .15, 1))) for t, k, q in H_ if k == kind and q > ref - 20] for kind in ('kick', 'snare'))

    @staticmethod
    def env(hits, i, shape): return max([w * shape[i - f] for f, w in hits if 0 <= i - f < len(shape)] + [0.0])

    # ---- the pictures
    def art(self):
        rd = lambda n: cv2.resize(cv2.cvtColor(cv2.imread(os.path.join(ART, n)), cv2.COLOR_BGR2RGB), (TW, TH), interpolation=cv2.INTER_AREA)
        def grade(a, k, sat): a = a.astype(np.float32); g = a.mean(2, keepdims=True); return np.clip((g + (a - g) * sat) * k, 0, 255)      # a clean floor shines a little, a dirty one does not
        a, b = rd(self.room + '_clean.jpg'), rd(self.room + '_dirty.jpg'); self.clean, self.dirty = grade(a, 1.12, 1.15), grade(b, .97, 1.12)
        hard = cv2.resize(self.solid.astype(np.uint8), (TW, TH), interpolation=cv2.INTER_NEAREST) > 0; same = cv2.GaussianBlur(np.abs(a.astype(np.float32) - b).max(2), (0, 0), 2) < 12; same = cv2.morphologyEx((hard & same).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) > 0
        self.dirty[same & hard] = self.clean[same & hard]                     # the furniture never changes; the floor showing in the corners of a round table does
        with open(os.path.join(ART, self.room + '.json')) as fh: self.crumbs = json.load(fh)
        self.plain_to_see()
        # whose every pixel is: its own cell, or the cell the crumb over it lies in (a crumb goes whole, with the count, never cut in half)
        yy, xx = np.mgrid[0:TH, 0:TW]; own = np.minimum((yy / CELL).astype(np.int32), GH - 1) * GW + np.minimum((xx / CELL).astype(np.int32), GW - 1)
        F = np.argwhere(self.floor); far = np.argwhere(~self.floor); near = F[np.argmin(((far[:, None] - F[None]) ** 2).sum(2), 1)]; self.to = np.arange(GW * GH); self.to[far[:, 0] * GW + far[:, 1]] = near[:, 0] * GW + near[:, 1]      # a corner nobody can reach (never counted) goes with the floor beside it
        own = own.astype(np.float32); self.on = {}
        for k, (x, y, s, *c) in enumerate(self.crumbs):
            cell = int(self.to[min(int(y), GH - 1) * GW + min(int(x), GW - 1)]); cv2.circle(own, (int(x * CELL * 8), int(y * CELL * 8)), int((s * CELL + 1.4) * 8), float(cell), -1, cv2.LINE_8, 3); self.on.setdefault(cell, []).append(k)
        self.own = self.to[own.astype(np.int32)]; z = self.solid.astype(np.uint8); self.hard = cv2.resize(z, (TW, TH), interpolation=cv2.INTER_NEAREST) > 0
        self.swell()
        self.body = []
        for c in self.skins: s = cv2.cvtColor(cv2.imread(os.path.join(ART, 'robot_%s.png' % c), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA).astype(np.float32); s[..., :3] *= s[..., 3:] / 255; self.body.append(cv2.GaussianBlur(s, (0, 0), 1.7))
        u = np.hypot(*np.mgrid[-110:111, -110:111]) / 110; self.pool = (np.clip(1 - u, 0, 1) ** 1.7)[..., None].astype(np.float32)
        m = np.zeros((TH, TW), np.uint8); im = Image.fromarray(m); ImageDraw.Draw(im).rounded_rectangle((0, 0, TW - 1, TH - 1), 20, fill=255); self.corner = np.asarray(im).astype(np.float32)[..., None] / 255
        bg = np.empty((H, W, 3), np.float32); bg[:] = BACK[self.room]; v = np.hypot((np.arange(W)[None] - W / 2) / W, (np.arange(H)[:, None] - H * .5) / H); self.bg = np.clip(bg * (1.45 - 1.1 * v[..., None]), 0, 255).astype(np.uint8)

    def plain_to_see(self):
        """Where the race is decided (the winner's last spot, the ones the runner-up misses) the mess is a whole loop or a whole popcorn, not a grain:
        a floor that looks done at 99% is what people argued with under the first race. The same bit lies there for all four, from frame 0."""
        L = self.crumbs; big = [c for c in L if c[2] > .62 and (self.room == 'kitchen' or c[3:] == [255, 232, 180])]; free = [c for c in big if all(o is c or math.hypot(o[0] - c[0], o[1] - c[1]) > o[2] + c[2] + .1 for o in L) and 1.5 < c[0] < GW - 1.5 and 1.5 < c[1] < GH - 1.5]
        cut = lambda c: self.dirty[int(c[1] * CELL) - 14:int(c[1] * CELL) + 15, int(c[0] * CELL) - 14:int(c[0] * CELL) + 15]; free = sorted(free, key=lambda c: -float(cut(c).mean()))[:12]; r = random.Random(self.seed)
        P, E = self.runs[self.win][0], int(self.end - 12 * self.step)
        for left, spots in (V.missed(self.floor, P, E), self.over[self.second]):
            for sx, sy, *_ in spots:
                cells = np.argwhere(left); cells = cells[np.abs(cells - (sy, sx)).max(1) <= 4]
                if any(any(int(c[0]) == x and int(c[1]) == y for y, x in cells) for c in big): continue
                y, x = cells[np.argmin(np.hypot(*(cells - (sy, sx)).T))]; c = r.choice(free); q = cut(c).copy(); X0, Y0 = int((x + .5) * CELL) - 14, int((y + .5) * CELL) - 14; yy, xx = np.mgrid[-14:15, -14:15]; m = np.clip(c[2] * CELL + .8 - np.hypot(xx, yy), 0, 1)[..., None]
                sh = cv2.warpAffine(cv2.GaussianBlur(m[..., 0].astype(np.float32), (0, 0), 1.6), np.float32([[1, 0, 2], [0, 1, 2.5]]), (29, 29))[..., None]; a, b, d, e = max(0, Y0), min(TH, Y0 + 29), max(0, X0), min(TW, X0 + 29); k = np.s_[a - Y0:b - Y0, d - X0:e - X0]
                D = self.dirty[a:b, d:e]; D[:] = D * (1 - .45 * sh[k]) * (1 - m[k]) + q[k] * m[k]; L.append([x + .5, y + .5, c[2], *c[3:]])

    def swell(self):
        """The dirty floor with every crumb a hair bigger, in four sizes: what it goes through on a kick."""
        yy, xx = np.mgrid[0:TH, 0:TW].astype(np.float32); self.floors = [self.dirty]
        for z in (1.05, 1.1, 1.15, 1.2):
            mx, my = xx.copy(), yy.copy()
            for x, y, s, *_ in self.crumbs:
                cx, cy = x * CELL, y * CELL; q = s * CELL * z + .5; a, b, c, d = max(0, int(cy - q)), min(TH, int(cy + q) + 2), max(0, int(cx - q)), min(TW, int(cx + q) + 2); X_, Y_ = xx[a:b, c:d], yy[a:b, c:d]; m = np.hypot(X_ - cx, Y_ - cy) <= q; mx[a:b, c:d][m] = (cx + (X_ - cx) / z)[m]; my[a:b, c:d][m] = (cy + (Y_ - cy) / z)[m]
            f = cv2.remap(self.dirty, mx, my, cv2.INTER_LINEAR); f[self.hard] = np.where((np.abs(self.dirty - self.clean).max(2) < 1)[self.hard][:, None], self.dirty[self.hard], f[self.hard]); self.floors.append(f)

    def rewind(self):
        self.done = [np.zeros(GW * GH, bool) for _ in range(4)]; self.sw = [0] * 4; self.dir = [-math.pi / 2] * 4; self.fly = [[] for _ in range(4)]; self.at_i = -1

    def tick(self, i):
        """The race moved on to frame i."""
        s = self.way(i); rng = random.Random(i)
        for j, (P, S) in enumerate(self.runs):
            k = min(int(s + 1e-6), len(P) - 1); self.fly[j] = [(a + 1, *q) for a, *q in self.fly[j] if a < 6]
            for q in range(self.sw[j], k + 1):
                c = V.under(*P[q]); ids = c[:, 0] * GW + c[:, 1]; new = ids[~self.done[j][ids]]; new = new[self.floor.ravel()[new]]; self.done[j][ids] = True
                for g in new if i else ():
                    for t in self.on.get(int(g), ()): self.fly[j].append((0, t, rng.uniform(0, 6.3), rng.uniform(3, 8)))
            self.sw[j] = max(self.sw[j], k + 1); v = P[min(k + 6, len(P) - 1)] - P[max(0, k - 2)]
            if np.hypot(*v) > .3 and i < self.land: d = (math.atan2(v[1], v[0]) - self.dir[j] + math.pi) % (2 * math.pi) - math.pi; self.dir[j] += d * (.34 if i else 1)

    def where(self, j, i): s = self.way(i); P = self.runs[j][0]; k = min(int(s), len(P) - 1); p = P[k] + (P[min(k + 1, len(P) - 1)] - P[k]) * (s - int(s)); return (float(p[0]) + .5) * CELL, (float(p[1]) + .5) * CELL

    def tile(self, j, i, u):
        end = i >= self.land; h = self.env(self.kicks, i, (.7, 1, .8, .5, .25)) * 4 * (not end); k = min(3, int(h)); f = h - k; dirt = self.floors[0] if h < .05 else self.floors[k] * (1 - f) + self.floors[k + 1] * f
        m = self.done[j][self.own].astype(np.float32); m = cv2.GaussianBlur(m, (0, 0), .8)[..., None]; R = dirt * (1 - m) + self.clean * m; x, y = self.where(j, i); col = np.float32(self.col[j]); won = end and j == self.win
        if end and not won: g = self.left(j); near = j == self.second; R *= 1 - (.5 if near else .62) * u; R = R * (1 - g * u) + (self.dirty * .5 + np.float32((255, 214, 64)) * .55) * g * u
        X0, Y0 = int(x) - 110, int(y) - 110; a, b, c, d = max(0, X0), max(0, Y0), min(TW, X0 + 221), min(TH, Y0 + 221)
        if not end or won:                                                       # a soft light under it, and a ring in that light on the snare
            sn = self.env(self.snares, i, (.4, .75, 1, .85, .65, .45, .28, .14, .05)); yy, xx = np.mgrid[b:d, a:c].astype(np.float32); q = R[b:d, a:c]; rr = np.hypot(xx - x, yy - y); lit = np.clip(1 - rr / 74, 0, 1) ** 1.6 * (.16 + .2 * sn) + np.exp(-((rr - 43) / 5) ** 2) * .22 * sn; q += lit[..., None] * (q * .25 + col * .55)
        air, sh = [], np.ones((TH, TW), np.float32)
        for age, t, ang, far in self.fly[j]:                                     # a small pop, and in
            cx, cy, s, *cc = self.crumbs[t]; f = (age + 1) / 7.0; px, py = cx * CELL, cy * CELL; up = math.sin(math.pi * min(1, f * 1.4)) * far; qx, qy = px + math.cos(ang) * up, py + math.sin(ang) * up; qx += (x - qx) * f * f; qy += (y - qy) * f * f; air.append((int(qx * 8), int(qy * 8), max(1.2, s * CELL * (1.15 - .75 * f)), s, cc)); cv2.circle(sh, (int((qx + 2) * 8), int((qy + 3) * 8)), int(air[-1][2] * 8), .7, -1, cv2.LINE_AA, 3)
        if air: R *= sh[..., None]
        for qx, qy, rr, s, cc in air:
            cv2.circle(R, (qx, qy), int(rr * 8), tuple(float(v) for v in cc), -1, cv2.LINE_AA, 3)
            if self.room == 'kitchen' and s > .55: cv2.circle(R, (qx, qy), int(rr * 2.8), tuple(v * .62 for v in cc), -1, cv2.LINE_AA, 3)
        self.put(R, j, x, y, self.dir[j], 1 - .45 * u if not won else 1.0); return R

    def left(self, j): m = np.zeros(GW * GH, bool); l = self.over[j][0]; m[(np.argwhere(l) * (GW, 1)).sum(1)] = True; return (cv2.GaussianBlur(m[self.own].astype(np.float32), (0, 0), .8) * ~self.hard)[..., None]

    def put(self, R, j, x, y, h, k):
        spr = self.body[j]; N = spr.shape[0]; f = 7 * CELL / N * 1.02; a = h + math.pi / 2; c, s = math.cos(a) * f, math.sin(a) * f; r = 50; x0, y0, x1, y1 = max(0, int(x) - r), max(0, int(y) - r), min(TW, int(x) + r), min(TH, int(y) + r); m = N / 2
        for dx, dy, sh in ((5, 7, True), (0, 0, False)):
            M = np.float32([[c, -s, x + dx - x0 - m * c + m * s], [s, c, y + dy - y0 - m * s - m * c]]); im = cv2.warpAffine(spr, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR); al = im[..., 3:] / 255; q = R[y0:y1, x0:x1]
            if sh: al = cv2.GaussianBlur(al, (0, 0), 2.5)[..., None]; q *= 1 - .55 * al; continue
            rgb = im[..., :3] * k
            q[:] = q * (1 - al) + rgb

    def picture(self, i):
        for t in range(self.at_i + 1, i + 1): self.tick(t)
        self.at_i = max(self.at_i, i); o = self.bg.copy(); end = i >= self.land; u = ease((i - self.land) / 9.0) if end else 0.0
        for j in range(4):
            x, y = AT[j]; y += LAB; won = end and j == self.win; c = tuple(self.col[j]) if won or not end else mix(self.col[j], BACK[self.room], .6); b = 9 if won else 3
            im = Image.fromarray(o[y - 12:y + TH + 12, x - 12:x + TW + 12]); ImageDraw.Draw(im).rounded_rectangle((12 - b, 12 - b, TW + 11 + b, TH + 11 + b), 20 + b, fill=c); o[y - 12:y + TH + 12, x - 12:x + TW + 12] = np.asarray(im)
            q = o[y:y + TH, x:x + TW]; q[:] = np.clip(q * (1 - self.corner) + self.tile(j, i, u) * self.corner, 0, 255)
        im = Image.fromarray(o); d = ImageDraw.Draw(im); s = int(self.way(i) + 1e-6)
        for j in range(4):
            x, y = AT[j]; won = end and j == self.win; near = end and j == self.second; S = self.runs[j][1]; pc = '100%' if won else '%d%%' % min(99, int(float(S[min(s, len(S) - 1)]) * 100)); c = self.col[j] if won or near or not end else mix(self.col[j], (112, 110, 124), .5)
            d.text((x + 4, y + 28), self.label(j), font=fit(self.label(j), HEAD, 34, 330), fill=tuple(c), anchor='lm'); d.text((x + TW - 4, y + 27), pc, font=font(HEAD, 46), fill=(255, 255, 255) if won or near or not end else (170, 170, 184), anchor='rm')
            if won: cx, cy = x + TW / 2, y + LAB + TH * .55; d.rounded_rectangle((cx - 122, cy - 54, cx + 122, cy + 54), 26, fill=tuple(self.col[j])); d.text((cx, cy), '1st', font=font(HEAD, 80), fill=(14, 16, 22), anchor='mm')
            if near: self.rings(d, x, y + LAB, i - self.land)
        return self.type(np.asarray(im), [(self.headline(end), HEAD, 54, (255, 255, 255), W / 2, 248)], credit=(196, 196, 208), cy=1652)

    def label(self, j): return NAMES[self.plans[j]]

    def headline(self, end):
        if not end: return self.HOOK
        n = len(self.over[self.second][1]); return '%s wins.\n%s missed %s.' % (self.label(self.win), self.label(self.second).lower(), 'one spot' if n == 1 else '%d spots' % n)

    def rings(self, d, x, y, k):
        """A ring closes on every spot the runner-up missed."""
        Y = (255, 224, 72); u = ease((k - 10) / 8.0)
        if u <= 0: return
        at = []
        for sx, sy, hw, hh, _ in self.over[self.second][1]:
            z = 1 + 1.6 * (1 - u); cx, cy = x + (sx + .5) * CELL, y + (sy + .5) * CELL; rx, ry = max(26, hw * CELL + 13) * z, max(26, hh * CELL + 13) * z; at.append((cx, cy, rx, ry)); q = min(rx, ry)
            for g, c, t in ((0, (20, 20, 24), 11), (2, Y, 7)): d.rounded_rectangle((cx - rx + g, cy - ry + g, cx + rx - g, cy + ry - g), q - g, outline=c, width=t)
        if u < 1: return
        n = len(at); t = 'missed one' if n == 1 else 'missed %d' % n; ft = font(HEAD, 34); w = ft.getlength(t) + 30; cx, cy, rx, ry = at[0]; best = None
        for bx, by in ((cx, cy + ry + 36), (cx, cy - ry - 36), (cx + rx + w / 2 + 8, cy), (cx - rx - w / 2 - 8, cy), (x + TW / 2, y + TH / 2)):
            bx = min(max(bx, x + w / 2 + 8), x + TW - w / 2 - 8); by = min(max(by, y + 32), y + TH - 32); hit = sum(max(0, w / 2 + q[2] + 4 - abs(bx - q[0])) * max(0, 29 + q[3] - abs(by - q[1])) for q in at)
            if best is None or hit < best[0] - .5: best = (hit, bx, by)
        _, bx, by = best; d.rounded_rectangle((bx - w / 2, by - 25, bx + w / 2, by + 25), 13, fill=Y); d.text((bx, by), t, font=ft, fill=(22, 20, 10), anchor='mm')

    def render(self, out):
        """Base.render (the cut of the master every style of this page has), without its fades: the released song, sample for sample, only encoded."""
        if '--speed' in sys.argv: return self.even()
        keep = audio.audio_clip
        def whole(slug, t0, t1, to): subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', '%.4f' % t0, '-t', '%.4f' % (t1 - t0), '-i', os.path.join(audio.SONGS, slug, 'master.ogg'), '-c:a', 'aac', '-b:a', '256k', to], check=True)
        audio.audio_clip = whole
        try: super().render(out)
        finally: audio.audio_clip = keep

    def even(self):
        """How far each machine moves from one frame to the next, in px, here and in the live style (its own code, same measure)."""
        def say(name, X):
            v = np.linalg.norm(np.diff(X, axis=0), axis=1); a = np.abs(np.diff(v)); print('%-28s px a frame: mean %.2f min %.2f max %.2f | change of speed between frames: max %.2f px (%.0f%%), 99%% %.2f, over 10%%: %d of %d' % (name, v.mean(), v.min(), v.max(), a.max(), 100 * a.max() / v.max(), np.percentile(a, 99), (a > .1 * v.max()).sum(), len(a)))
        for j in range(4): say('beatvac ' + self.plans[j], np.array([self.where(j, i) for i in range(self.land + 1)]))
        import vacuum_video as L; K.FORCED.clear(); l = L.Video(os.path.join(audio.SONGS, 'wont-be-the-same-again'), 756342, 42.02, 65.37); f = 476 / (L.GW * L.CELL) * L.CELL
        for j, (P, _) in enumerate(l.runs):
            X = []
            for i in range(l.land + 1): s = i * l.speed; k = min(int(s), len(P) - 1); X.append((P[k] + (P[min(k + 1, len(P) - 1)] - P[k]) * (s - int(s))) * f)
            say('live vacuum ' + l.plans[j], np.array(X))


if __name__ == '__main__':
    if sys.argv[1:] == ['--table']:
        t = table()
        with open(os.path.join(HERE, 'beatraces.json'), 'w', encoding='utf-8') as fh: json.dump(t, fh, separators=(',', ':'))
    else: main(Video)
