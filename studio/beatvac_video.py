#!/usr/bin/env python3
"""Robot vacuums whose race is run by the song (@algorithm.races, style `beatvac`): `vacuum` (546,778 views on one post) with the music inside it.

    python studio/beatvac_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/beatvac_video.py SONG_DIR SEED SHEET.png --frames 0,60,200
    python studio/beatvac_video.py --table                      (runs every race again and writes beatraces.json)

What the hit had is kept: one messy room seen from above, four rivals with a plan each, really run (studio/vacuum_video.py run()), a count that
is the picture cell for cell, a close second, and what it missed lit only when the race is over. Two ways the song runs it (knob `music`):
  push    nobody has a motor: every drum hit gives all four the same push, a loud hit a long one, a soft hit a short one. No drums, nobody
          moves. The race is laid so that a stop in the drums finds the two leaders a few crumbs short, and the hit that ends it wins it.
  parts   the song's four stems, one a machine, one hop a beat for all. A part is heard as loud as its machine is eating: driving over clean
          floor it goes quiet, stuck in the open it cuts out. When the last crumb of the winner is up the whole song is back, on a bar line.
The pushes are the same for everyone, so who wins is the plan's doing; the song only sets the clock (and the seed only picks the race).
The pictures of the rooms and machines are drawn once in Blender (studio/beatvac/plates.py) and only read here: about 15 frames a second.
Knobs: room (the subject), music, winner, lineup."""
import importlib.util, itertools, subprocess, types
import beatrooms as BR
from beatrooms import GW, GH
from onewait import *

# the race engine of vacuum_video.py on this style's own floor (a copy of the module: the live style keeps its grid)
_s = importlib.util.spec_from_file_location('beatvac_engine', os.path.join(HERE, 'vacuum_video.py')); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
V.GW, V.GH, V.C = GW, GH, types.SimpleNamespace(PLACES={'beatvac': BR.ROOMS})
ART = os.path.join(HERE, 'beatvac'); SR = 44100
TW, TH = 504, 567; CELL = TW / GW
AT = [(30, 340), (546, 340), (30, 984), (546, 984)]; LAB = 60
SMART, DUMB = ('edges', 'rows', 'greedy', 'nearest'), ('bounce', 'spiral'); SHARE, SPOTS = .985, 4
NAMES = {'bounce': 'Random bounce', 'spiral': 'Spiral', 'nearest': 'Nearest dirt', 'edges': 'Follow the edge', 'rows': 'Mapped rows', 'greedy': 'Dirtiest first'}
COL = {'blue': (64, 158, 255), 'pink': (255, 84, 142), 'green': (62, 220, 128), 'orange': (255, 164, 52), 'drums': (255, 92, 104), 'bass': (172, 122, 255), 'keys': (52, 224, 200), 'vocals': (255, 202, 66)}
PARTS = {'drums': ('Drums', 'Drums'), 'bass': ('Bass', 'Bass'), 'keys': ('Other', 'Everything else'), 'vocals': ('Vocals', 'Vocals')}
BACK = {'kitchen': (12, 34, 38), 'rehearsal': (24, 16, 38)}


# ---- the races
def smart(room, side):
    ok, _, _ = V.free_map(room, 'beatvac'); dock = V.dock_at(ok, side)
    return dock, {p: V.rows(room, dock, 1500, 'beatvac', True) if p == 'rows' else V.run(p, room, dock, 1500, random.Random(0), style='beatvac', stop=True) for p in SMART}


def dumb(plan, room, dock, steps, dice): return V.run(plan, room, dock, steps, random.Random(dice), style='beatvac')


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


# ---- the song
def db(y): return 20 * math.log10(float(np.sqrt(np.mean(y ** 2))) + 1e-6) if len(y) else -120.0


def drum_hits(slug, t0, t1):
    """Every drum hit that is heard, as (second from t0, how long a push it gives): the loudest are 1, the softest
    that counts 0.4. What is more than 10 dB under them (a ghost note, a hat behind a voice) is not a hit anyone would point at, and moves nobody."""
    a = audio.load(slug, t0, t1); sd = os.path.join(audio.SONGS, slug); off = float(a['song'].get('stems_start_sec') or 0); y, sr = audio.stretch(sd, 'Drums', t0, t1, off)
    H = [(t, db(y[int(t * sr):int((t + .06) * sr)])) for t, _, _ in a['hit_times']]
    if len(H) < 12: return a, []
    ref = np.percentile([l for _, l in H], 88); return a, [(t, float(np.clip(10 ** ((l - ref) / 20 * .75), .25, 1.1))) for t, l in H if l > ref - 10.5]


def stems(slug, t0, dur):
    """The four parts and the master, 44.1 kHz stereo, from t0. Full quality (studio/hifi.py) where there is a separator, else the repo's small ones."""
    import soundfile as sf, hifi
    sd = os.path.join(audio.SONGS, slug); N = int(round(dur * SR))
    def read(path, start):
        i = sf.info(path); k = max(0, int(round(start * i.samplerate))); y, sr = sf.read(path, start=k, frames=int(math.ceil((dur + .2) * i.samplerate)), dtype='float32', always_2d=True)
        if y.shape[1] == 1: y = np.repeat(y, 2, 1)
        if sr != SR: x = np.arange(N) * sr / SR; y = np.stack([np.interp(x, np.arange(len(y)), y[:, c]) for c in (0, 1)], 1).astype(np.float32)
        y = y[:N]; return np.vstack([y, np.zeros((N - len(y), 2), np.float32)]) if len(y) < N else y
    master = read(os.path.join(sd, 'master.ogg'), t0); hd = None if '--frames' in sys.argv else hifi.ensure(slug, t0, t0 + dur)
    if hd:
        with open(os.path.join(hd, 'meta.json')) as fh: s0 = json.load(fh)['start']
        return master, {p: read(os.path.join(hd, f + '.flac'), t0 - s0) for p, (f, _) in PARTS.items()}, True
    with open(os.path.join(sd, 'song.json'), encoding='utf-8') as fh: s0 = float(json.load(fh).get('stems_start_sec') or 0)
    return master, {p: read(os.path.join(sd, 'stems', f + '.ogg'), t0 - s0) for p, (f, _) in PARTS.items()}, False


def glide(u): return 1 - (1 - min(max(u, 0.0), 1.0)) ** 2.6


class Video(Base):
    STYLE, SECS, AFTER = 'beatvac', (14.0, 17.6), 3.0
    HOOKS = {'push': 'they only move on the drums.\nwhich one finishes first?', 'parts': 'each vacuum plays one part.\nno dirt, no sound.'}

    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir, self.seed = song_dir, seed; r = random.Random(seed); self.first = None
        self.music = K.pick('music', ['parts', 'push'], r); self.room = K.pick('room', sorted(BR.ROOMS), r)
        if t1 - t0 < self.SECS[0] + 2.5: print('not rendered: %.1f s is too short' % (t1 - t0)); sys.exit(3)
        (self.clock_push if self.music == 'push' else self.clock_parts)(t0, t1)
        s = self.a['song']; self.credit = '\u266a %s \u00b7 %s' % (s.get('title', self.slug), s.get('artist', 'Close Quarters'))
        self.n = self.land + int(self.AFTER * FPS) + TAIL; self.t1 = self.t0 + self.n / FPS
        self.race(r); self.art(); self.rewind()

    # ---- when they move: self.hits = [(frame, push)], the race ends on self.land, the first frame of a push
    def clock_push(self, t0, t1):
        a, H = drum_hits(self.slug, t0, t1 + 4); song = a['song']; best = None
        on = lambda t, m: abs(audio.beat_of_time(song, t0 + t) / m - round(audio.beat_of_time(song, t0 + t) / m)) * m < .12
        for i, (s, w) in enumerate(H):
            if w < .55 or s > 4 or not on(s, 1): continue
            for j in range(i + 24, len(H)):
                e, v = H[j]; gap = e - H[j - 1][0]
                if not self.SECS[0] <= e - s <= self.SECS[1] or v < .5 or not on(e, 1): continue
                holes = sorted((H[k + 1][0] - H[k][0] for k in range(i, j - 1)), reverse=True)[0]
                score = 2 * min(gap, 2.7) + 1.2 * on(e, 4) + v + .5 * w - 1.5 * max(0, holes - 1.0) - .15 * s
                if best is None or score > best[0]: best = (score, i, j, gap)
        if best is None: print('not rendered: no drum hit to land on (%s)' % self.slug); sys.exit(3)
        _, i, j, self.gap = best; self.t0 = t0 + H[i][0] - 1 / FPS; self.a = a; z = H[i][0] - 1 / FPS
        self.hits = [(int(round((t - z) * FPS)), w, t - z) for t, w in H[i:]]; self.land = int(round((H[j][0] - z) * FPS)); self.span = 8.0

    def clock_parts(self, t0, t1):
        a = self.a = audio.load(self.slug, t0, t1 + 4); song = a['song']; B = [(b, t0 + f / FPS) for b, f in a['beats']]
        a0 = next(k for k, (b, _) in enumerate(B) if b % 4 == 0); ends = [k for k, (b, t) in enumerate(B) if b % 4 == 0 and self.SECS[0] <= t - B[a0][1] <= self.SECS[1]]
        if not ends: print('not rendered: no bar line to land on (%s)' % self.slug); sys.exit(3)
        step = 1 if 60 / song['tempo'] > .33 else 2; e = ends[-1]; self.t0 = B[a0][1] - 1 / FPS
        self.hits = [(int(round((t - self.t0) * FPS)), 1.0, t - self.t0) for _, t in B[a0::step]]; self.land = int(round((B[e][1] - self.t0) * FPS)); self.span = .8 * step * 60 / song['tempo'] * FPS; self.gap = 0

    def laid(self, i):
        """The push given up to frame i: the same for all four."""
        return sum(w * glide((i - f + 1) / self.span) for f, w, _ in self.hits if f <= i)

    def race(self, r):
        self.ok, self.floor, self.solid = V.free_map(self.room, 'beatvac'); R = BR.races(self.room); docks = {s: smart(self.room, s) for s in sorted({x[3] for x in R})}
        total = self.laid(self.land); self.dist = [self.laid(i) / total for i in range(self.land + 1)]                         # 0..1 of the winner's way, frame by frame
        T = [(x, dice) for x in R for dice in r.sample(range(1000), 8)]
        key = lambda x: '+'.join(sorted(x[:2] + x[2])); best = None; self.table = {}; parts = self.music == 'parts'
        if parts: self.levels()                                              # every race is heard, and one of the best to listen to is taken; `winner` and `lineup` are written down after
        else: win = K.pick('winner', sorted({x[0] for x in R}), r); T = [q for q in T if q[0][0] == win]; line = K.pick('lineup', sorted({key(x) for x, _ in T}), r); T = [q for q in T if key(q[0]) == line]
        for x, dice in T:
            w, p, rest, side, E, share, spots = x; dock, S = docks[side]; runs = {}
            for q in (w, p, *rest):
                k = (q, side, E, dice)
                if q in SMART: runs[q] = S[q]
                else: runs[q] = self.table.setdefault(k, dumb(q, self.room, dock, E + 3, dice))
            score, who = self.heard(runs, w, E, r) if parts else (share * 40 - spots + 2 * abs(float(runs[rest[0]][1][min(E, len(runs[rest[0]][1]) - 1)]) - .5) + r.random(), None)
            if best is None or score > best[0]: best = (score, x, dice, runs, who)
        score, x, dice, runs, who = best; w, p, rest, side, E, share, spots = x
        if parts: K.pick('winner', [w], r); K.pick('lineup', [key(x)], r)
        order = [w, p] + rest; r.shuffle(order); self.plans = order; self.runs = [runs[q] for q in order]; self.win, self.second, self.end = order.index(w), order.index(p), E
        self.skins = [who[q] for q in order] if who else r.sample(['blue', 'pink', 'green', 'orange'], 4); self.col = [COL[c] for c in self.skins]
        self.over = [V.missed(self.floor, P, E) for P, _ in self.runs]; sh = [float(S[min(E, len(S) - 1)]) for _, S in self.runs]; assert max(range(4), key=lambda j: sh[j] if j != self.win else -1) == self.second and sh[self.win] == 1
        self.facts = dict(winner=w, second=p, dock=side, dice=dice, steps=E, at_the_line={q: round(v, 3) for q, v in zip(order, sh)}, missed=spots, music=self.music, stop=round(self.gap, 2), pushes=sum(f <= self.land for f, _, _ in self.hits), **({'parts': dict(zip(order, self.skins))} if who else {}))
        if self.music == 'parts': self.gains = [self.eaten(runs[q], E) for q in order]

    # ---- parts: how loud each machine plays
    def levels(self):
        """Each part's own loudness on every hop (power), to know what is left when some of them stop."""
        sd = os.path.join(audio.SONGS, self.slug); off = float(self.a['song'].get('stems_start_sec') or 0); F = [t for f, _, t in self.hits if f <= self.land]; self.pw = {}
        for p, (f, _) in PARTS.items():
            y, sr = audio.stretch(sd, f, self.t0, self.t0 + F[-1] + .1, off); self.pw[p] = np.array([float(np.mean(y[int(a * sr):int(b * sr)] ** 2)) for a, b in zip(F, F[1:])])

    def eaten(self, run, E):
        """0..1 for every hop: the dirt taken against what a hop over untouched floor takes. A tenth is still heard, a third is full."""
        S = run[1]; ev = [f for f, _, _ in self.hits if f < self.land]; s = [int(self.dist[f - 1] * E) if f else 0 for f in ev] + [E]; at = lambda k: float(S[min(k, len(S) - 1)])
        got = np.array([(at(b) - at(a)) * self.floor.sum() / max(1.0, (b - a) * 7.0) for a, b in zip(s, s[1:])]); g = np.clip((got - .04) / .3, 0, 1) ** .5; return np.where(got < .06, 0, g)

    def heard(self, runs, w, E, r):
        """The best way to hand out the parts for this race, and how good it is to listen to."""
        G = {q: self.eaten(runs[q], E) for q in runs}; full = float(np.median(sum(self.pw.values()))); hop = self.hits[1][2] - self.hits[0][2]; best = None
        for pm in itertools.permutations(PARTS):
            who = dict(zip(runs, pm)); L = sum(G[q] ** 2 * self.pw[who[q]] for q in runs); quiet = 10 * np.log10(L / full + 1e-9) < -15; run = m = 0
            for v in quiet: run = run + 1 if v else 0; m = max(m, run)
            inv = {p: G[q] for q, p in who.items()}; vo, dr = inv['vocals'], inv['drums']; early = max([sum(vo[k:k + 2] < .1) / 2 for k in range(3, 8)] + [sum(dr[k:k + 2] < .1) / 2 for k in range(3, 8)])
            out = lambda g: max((len(k) for k in ''.join('x' if v < .1 else ' ' for v in g).split()), default=0) * hop
            score = -6 * max(0, m * hop - .7) - .4 * m + 2.2 * early + 2 * min(np.mean(dr > .5), .75) + 2.5 * min(np.mean(vo > .5), .6) - max(0, out(vo) - 2) - max(0, out(dr[:-6]) - 1.6) + .05 * sum(np.abs(np.diff((vo > .3).astype(int)))) + .05 * sum(np.abs(np.diff((dr > .3).astype(int)))) + .3 * (who[w] in ('drums', 'vocals')) + r.random()
            if best is None or score > best[0]: best = (score, who)
        return best

    def score_sheet(self): return '\n'.join('%-16s %-8s %s' % (PARTS[p][1], NAMES[q].split()[0], ''.join('%d' % min(9, int(v * 9.99)) if v else '.' for v in g)) for p, q, g in zip(self.skins, self.plans, self.gains))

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
        self.body = []
        for c in self.skins: s = cv2.cvtColor(cv2.imread(os.path.join(ART, 'robot_%s.png' % c), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA).astype(np.float32); s[..., :3] *= s[..., 3:] / 255; self.body.append(cv2.GaussianBlur(s, (0, 0), 1.2))
        u = np.hypot(*np.mgrid[-110:111, -110:111]) / 110; self.pool = (np.clip(1 - u, 0, 1) ** 1.7)[..., None].astype(np.float32)
        m = np.zeros((TH, TW), np.uint8); im = Image.fromarray(m); ImageDraw.Draw(im).rounded_rectangle((0, 0, TW - 1, TH - 1), 20, fill=255); self.corner = np.asarray(im).astype(np.float32)[..., None] / 255
        bg = np.empty((H, W, 3), np.float32); bg[:] = BACK[self.room]; v = np.hypot((np.arange(W)[None] - W / 2) / W, (np.arange(H)[:, None] - H * .5) / H); self.bg = np.clip(bg * (1.45 - 1.1 * v[..., None]), 0, 255).astype(np.uint8)

    def plain_to_see(self):
        """Where the race is decided (the winner's last spot, the ones the runner-up misses) the mess is a whole loop or a whole popcorn, not a grain:
        a floor that looks done at 99% is what people argued with under the first race. The same bit lies there for all four, from frame 0."""
        L = self.crumbs; big = [c for c in L if c[2] > .62 and (self.room == 'kitchen' or c[3:] == [255, 232, 180])]; free = [c for c in big if all(o is c or math.hypot(o[0] - c[0], o[1] - c[1]) > o[2] + c[2] + .1 for o in L) and 1.5 < c[0] < GW - 1.5 and 1.5 < c[1] < GH - 1.5]
        cut = lambda c: self.dirty[int(c[1] * CELL) - 14:int(c[1] * CELL) + 15, int(c[0] * CELL) - 14:int(c[0] * CELL) + 15]; free = sorted(free, key=lambda c: -float(cut(c).mean()))[:12]; r = random.Random(self.seed)
        P, E = self.runs[self.win][0], int(self.dist[self.land - 1] * self.end)
        for left, spots in (V.missed(self.floor, P, E), self.over[self.second]):
            for sx, sy, *_ in spots:
                cells = np.argwhere(left); cells = cells[np.abs(cells - (sy, sx)).max(1) <= 4]
                if any(any(int(c[0]) == x and int(c[1]) == y for y, x in cells) for c in big): continue
                y, x = cells[np.argmin(np.hypot(*(cells - (sy, sx)).T))]; c = r.choice(free); q = cut(c).copy(); X0, Y0 = int((x + .5) * CELL) - 14, int((y + .5) * CELL) - 14; yy, xx = np.mgrid[-14:15, -14:15]; m = np.clip(c[2] * CELL + .8 - np.hypot(xx, yy), 0, 1)[..., None]
                sh = cv2.warpAffine(cv2.GaussianBlur(m[..., 0].astype(np.float32), (0, 0), 1.6), np.float32([[1, 0, 2], [0, 1, 2.5]]), (29, 29))[..., None]; a, b, d, e = max(0, Y0), min(TH, Y0 + 29), max(0, X0), min(TW, X0 + 29); k = np.s_[a - Y0:b - Y0, d - X0:e - X0]
                D = self.dirty[a:b, d:e]; D[:] = D * (1 - .45 * sh[k]) * (1 - m[k]) + q[k] * m[k]; L.append([x + .5, y + .5, c[2], *c[3:]])

    def rewind(self):
        self.done = [np.zeros(GW * GH, bool) for _ in range(4)]; self.hot = [np.zeros((GH, GW), np.float32) for _ in range(4)]; self.sw = [0] * 4; self.dir = [-math.pi / 2] * 4; self.fly = [[] for _ in range(4)]; self.dim = [1.0] * 4; self.at_i = -1

    def pulse(self, i, own=None):
        """1 on the frame of a hit, gone in a fifth of a second."""
        return max([w * .62 ** (i - f) for f, w, _ in self.hits if 0 <= i - f < 8] + [0])

    def throb(self, j, i):
        """How hard machine j beats on frame i: with the hits, and in `parts` with its own part too."""
        p = self.pulse(i); return p if self.music == 'push' else max(.75 * p, .9 * min(1.0, float(self.env[self.skins[j]][min(i, len(self.env['drums']) - 1)])) ** 2)

    def hop(self, i): return max(0, sum(f <= i for f, _, _ in self.hits if f < self.land) - 1)
    def loud(self, j, i): return 1.0 if self.music == 'push' or i >= self.land else float(self.gains[j][min(self.hop(i), len(self.gains[j]) - 1)])

    def tick(self, i):
        """The race moved on to frame i."""
        s = self.dist[min(i, self.land)] * self.end + 1e-6; rng = random.Random(i)
        for j, (P, S) in enumerate(self.runs):
            k = min(int(s), len(P) - 1); self.hot[j] *= .74; self.fly[j] = [(a + 1, *q) for a, *q in self.fly[j] if a < 7]
            for q in range(self.sw[j], k + 1):
                c = V.under(*P[q]); ids = c[:, 0] * GW + c[:, 1]; new = ids[~self.done[j][ids]]; new = new[self.floor.ravel()[new]]; self.done[j][ids] = True
                if i: self.hot[j].ravel()[new] = 1
                for g in new if i else ():
                    for t in self.on.get(int(g), ()): self.fly[j].append((0, t, rng.uniform(0, 6.3), rng.uniform(8, 24)))
            self.sw[j] = max(self.sw[j], k + 1); v = P[min(k + 3, len(P) - 1)] - P[max(0, k - 1)]
            if np.hypot(*v) > .5 and i < self.land: d = (math.atan2(v[1], v[0]) - self.dir[j] + math.pi) % (2 * math.pi) - math.pi; self.dir[j] += d * (.45 if i else 1)
            g = self.loud(j, i); self.dim[j] += ((.62 if g < .1 else 1.0) - self.dim[j]) * .4

    def where(self, j, i): s = self.dist[min(i, self.land)] * self.end; P = self.runs[j][0]; k = min(int(s), len(P) - 1); p = P[k] + (P[min(k + 1, len(P) - 1)] - P[k]) * (s - int(s)); return (float(p[0]) + .5) * CELL, (float(p[1]) + .5) * CELL

    def tile(self, j, i, u):
        m = self.done[j][self.own].astype(np.float32); m = cv2.GaussianBlur(m, (0, 0), .8)[..., None]; R = self.dirty * (1 - m) + self.clean * m; x, y = self.where(j, i); col = np.float32(self.col[j]); end = i >= self.land; won = end and j == self.win
        if self.hot[j].max() > .02: h = cv2.resize(self.hot[j], (TW, TH), interpolation=cv2.INTER_LINEAR)[..., None]; h[self.hard] = 0; R += h * (R * .22 + col * .16)
        if end and not won: g = self.left(j); near = j == self.second; R *= 1 - (.5 if near else .62) * u; R = R * (1 - g * u) + (self.dirty * .5 + np.float32((255, 214, 64)) * .55) * g * u
        on = self.loud(j, i); pu = self.throb(j, i) * (on > .1); X0, Y0 = int(x) - 110, int(y) - 110; a, b, c, d = max(0, X0), max(0, Y0), min(TW, X0 + 221), min(TH, Y0 + 221)
        if not end or won: lit = self.pool[b - Y0:d - Y0, a - X0:c - X0]; q = R[b:d, a:c]; q += lit * (q * .5 + col * .22) * (.12 * on + .95 * pu)          # its light on the floor jumps with the hit
        air, sh = [], np.ones((TH, TW), np.float32)
        for age, t, ang, far in self.fly[j]:                                     # the crumbs jump, then go in
            cx, cy, s, *cc = self.crumbs[t]; f = age / 7.0; px, py = cx * CELL, cy * CELL; k = f * f; up = math.sin(math.pi * min(1, f * 1.5)) * far; qx, qy = px + math.cos(ang) * up, py + math.sin(ang) * up; qx += (x - qx) * k; qy += (y - qy) * k; air.append((int(qx * 8), int(qy * 8), max(1.5, s * CELL * (1.35 - .8 * f)), s, cc)); cv2.circle(sh, (int((qx + 3) * 8), int((qy + 3 + .3 * up) * 8)), int(air[-1][2] * 8), .62, -1, cv2.LINE_AA, 3)
        if air: R *= sh[..., None]
        for qx, qy, rr, s, cc in air:
            cv2.circle(R, (qx, qy), int(rr * 8), tuple(float(min(255, v * 1.08 + 8)) for v in cc), -1, cv2.LINE_AA, 3)
            if self.room == 'kitchen' and s > .55: cv2.circle(R, (qx, qy), int(rr * 2.8), tuple(v * .62 for v in cc), -1, cv2.LINE_AA, 3)
        self.put(R, j, x, y, self.dir[j] + (2 * math.pi * ease((i - self.land) / 24) if won else 0), 1 + .13 * pu, on, 1 - .45 * u if not won else 1.0)
        return R * self.dim[j] if self.dim[j] < .995 else R

    def left(self, j): m = np.zeros(GW * GH, bool); l = self.over[j][0]; m[(np.argwhere(l) * (GW, 1)).sum(1)] = True; return (cv2.GaussianBlur(m[self.own].astype(np.float32), (0, 0), .8) * ~self.hard)[..., None]

    def put(self, R, j, x, y, h, z, on, k):
        spr = self.body[j]; N = spr.shape[0]; f = 7 * CELL / N * z * 1.02; a = h + math.pi / 2; c, s = math.cos(a) * f, math.sin(a) * f; r = 50; x0, y0, x1, y1 = max(0, int(x) - r), max(0, int(y) - r), min(TW, int(x) + r), min(TH, int(y) + r); m = N / 2
        for dx, dy, sh in ((5, 7, True), (0, 0, False)):
            M = np.float32([[c, -s, x + dx - x0 - m * c + m * s], [s, c, y + dy - y0 - m * s - m * c]]); im = cv2.warpAffine(spr, M, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA); al = im[..., 3:] / 255; q = R[y0:y1, x0:x1]
            if sh: al = cv2.GaussianBlur(al, (0, 0), 2.5)[..., None]; q *= 1 - .55 * al; continue
            rgb = im[..., :3] * k
            if on < .1: rgb = rgb.mean(2, keepdims=True) * .62 + rgb * .12                      # not playing: its lights are off
            q[:] = q * (1 - al) + rgb

    def picture(self, i):
        for t in range(self.at_i + 1, i + 1): self.tick(t)
        self.at_i = max(self.at_i, i); o = self.bg.copy(); end = i >= self.land; u = ease((i - self.land) / 9.0) if end else 0.0; pu = self.pulse(i)
        for j in range(4):
            x, y = AT[j]; y += LAB; won = end and j == self.win; on = self.loud(j, i); c = np.float32(self.col[j]) * ((.55 + .45 * min(1, on * (.55 + pu))) if not end or won else .4); b = 9 if won else 3 + int(round(3 * pu * (on > .1) * (not end)))
            im = Image.fromarray(o[y - 12:y + TH + 12, x - 12:x + TW + 12]); ImageDraw.Draw(im).rounded_rectangle((12 - b, 12 - b, TW + 11 + b, TH + 11 + b), 20 + b, fill=tuple(int(v) for v in c)); o[y - 12:y + TH + 12, x - 12:x + TW + 12] = np.asarray(im)
            q = o[y:y + TH, x:x + TW]; q[:] = np.clip(q * (1 - self.corner) + self.tile(j, i, u) * self.corner, 0, 255)
        im = Image.fromarray(o); d = ImageDraw.Draw(im); s = int(self.dist[min(i, self.land)] * self.end + 1e-6)
        for j in range(4):
            x, y = AT[j]; won = end and j == self.win; near = end and j == self.second; S = self.runs[j][1]; on = self.loud(j, i); pc = '100%' if won else '%d%%' % min(99, int(float(S[min(s, len(S) - 1)]) * 100)); grey = (112, 110, 124); c = self.col[j] if won or near or (not end and on >= .1) else mix(self.col[j], grey, .75 if not end else .5)
            d.text((x + 4, y + 28), self.label(j), font=fit(self.label(j), HEAD, 34, 300), fill=tuple(c), anchor='lm'); d.text((x + TW - 4, y + 27), pc, font=font(HEAD, 46), fill=(255, 255, 255) if won or near or not end else (170, 170, 184), anchor='rm')
            if self.music == 'parts' and not end: self.meter(d, x + TW - 172, y + 44, j, i, c)
            if won: z = 1 + .1 * pu; cx, cy = x + TW / 2, y + LAB + TH * .55; d.rounded_rectangle((cx - 122 * z, cy - 54 * z, cx + 122 * z, cy + 54 * z), 26, fill=tuple(self.col[j])); d.text((cx, cy), '1st', font=font(HEAD, int(80 * z)), fill=(14, 16, 22), anchor='mm')
            if near: self.rings(d, x, y + LAB, i - self.land, pu)
        return self.type(np.asarray(im), [(self.headline(end, i), HEAD, 54, (255, 255, 255), W / 2, 248)], credit=(196, 196, 208), cy=1652)

    def meter(self, d, x, y, j, i, c):
        """The part, heard: three bars from its own stem."""
        lv = float(self.env[self.skins[j]][min(i, len(self.env['drums']) - 1)]) * self.loud(j, i)
        for k, q in enumerate((.7, 1.0, .8)): h = 5 + 27 * min(1, lv * q * (1 + .25 * math.sin(i * 1.3 + k * 2.1 + j))); d.rounded_rectangle((x + k * 13, y - h, x + k * 13 + 8, y), 3, fill=tuple(c))

    @property
    def env(self): return {p: self.a_at[f.lower()] for p, (f, _) in PARTS.items()}

    @property
    def a_at(self):
        if not hasattr(self, '_a'): self._a = audio.load(self.slug, self.t0, self.t1)
        return self._a

    def label(self, j): return PARTS[self.skins[j]][1] if self.music == 'parts' else NAMES[self.plans[j]]

    def headline(self, end, i=0):
        if not end: return 'no drums.\nnobody moves.' if self.gap > 1.8 and self.land - i <= (self.gap - .55) * FPS else self.HOOKS[self.music]
        A, B = self.label(self.win).capitalize(), self.label(self.second).lower(); n = len(self.over[self.second][1]); m = 'one spot' if n == 1 else '%d spots' % n
        return '%s first.\n%s missed %s.' % (A, B, m) if self.music == 'parts' else '%s wins.\n%s missed %s.' % (A, B, m)

    def rings(self, d, x, y, k, pu):
        """A ring closes on every spot the runner-up missed, and beats with the song."""
        Y = (255, 224, 72); u = ease((k - 10) / 8.0)
        if u <= 0: return
        at = []
        for sx, sy, hw, hh, _ in self.over[self.second][1]:
            z = 1 + 1.6 * (1 - u) + .16 * pu; cx, cy = x + (sx + .5) * CELL, y + (sy + .5) * CELL; rx, ry = max(26, hw * CELL + 13) * z, max(26, hh * CELL + 13) * z; at.append((cx, cy, rx, ry)); q = min(rx, ry)
            for g, c, t in ((0, (20, 20, 24), 11), (2, Y, 7)): d.rounded_rectangle((cx - rx + g, cy - ry + g, cx + rx - g, cy + ry - g), q - g, outline=c, width=t)
        if u < 1: return
        n = len(at); t = 'missed one' if n == 1 else 'missed %d' % n; ft = font(HEAD, 34); w = ft.getlength(t) + 30; cx, cy, rx, ry = at[0]; best = None
        for bx, by in ((cx, cy + ry + 36), (cx, cy - ry - 36), (cx + rx + w / 2 + 8, cy), (cx - rx - w / 2 - 8, cy), (x + TW / 2, y + TH / 2)):
            bx = min(max(bx, x + w / 2 + 8), x + TW - w / 2 - 8); by = min(max(by, y + 32), y + TH - 32); hit = sum(max(0, w / 2 + q[2] + 4 - abs(bx - q[0])) * max(0, 29 + q[3] - abs(by - q[1])) for q in at)
            if best is None or hit < best[0] - .5: best = (hit, bx, by)
        _, bx, by = best; d.rounded_rectangle((bx - w / 2, by - 25, bx + w / 2, by + 25), 13, fill=Y); d.text((bx, by), t, font=ft, fill=(22, 20, 10), anchor='mm')

    # ---- the sound
    def sound(self, wav):
        """-13 LUFS, one gain for the whole clip. push: the song as released. parts: the four stems as loud as their machines eat, the master from the finish on."""
        import soundfile as sf
        dur = self.n / FPS; N = int(round(dur * SR)); self.hd = None
        if self.music == 'push': subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', '%.4f' % self.t0, '-t', '%.4f' % dur, '-i', os.path.join(self.song_dir, 'master.ogg'), '-ar', str(SR), '-ac', '2', wav], check=True); y, _ = sf.read(wav, dtype='float32', always_2d=True)
        else:
            master, st, self.hd = stems(self.slug, self.t0, dur); ev = [t for f, _, t in self.hits if f < self.land]; end = next(t for f, _, t in self.hits if f == self.land); y = np.zeros((N, 2), np.float32); f = int(.012 * SR); x = np.arange(N)
            def line(pts): return np.interp(x, [p[0] for p in pts], [p[1] for p in pts]).astype(np.float32)[:, None]
            for j, p in enumerate(self.skins):
                pts = [(0, float(self.gains[j][0]))]
                for t, a, b in zip(ev[1:], self.gains[j], self.gains[j][1:]): pts += [(int(t * SR) - f, float(a)), (int(t * SR), float(b))]
                y += st[p] * line(pts + [(int(end * SR) - f, float(self.gains[j][-1])), (int(end * SR), 0.0)])
            lv = np.sqrt(np.maximum(0, cv2.blur((y.astype(np.float64) ** 2).mean(1, keepdims=True), (1, int(.5 * SR))))) + 1e-5; ref = float(np.percentile(lv, 80)); y *= np.clip((ref / lv) ** .4, .8, 1.9).astype(np.float32)          # a part alone comes a little forward
            y += master * line([(0, 0.0), (int(end * SR) - f, 0.0), (int(end * SR), 1.0)])
        a, b = int(.01 * SR), int(.35 * SR); y[:a] *= np.linspace(0, 1, a)[:, None]; y[-b:] *= np.linspace(1, 0, b)[:, None]; sf.write(wav, y, SR, subtype='FLOAT')
        I = self.lufs(wav); y *= 10 ** ((-13.0 - I) / 20); pk = np.abs(y); lim = .84
        if pk.max() > lim: g = np.minimum(1, lim / np.maximum(pk.max(1), 1e-6)); w = int(.004 * SR); g = -cv2.dilate(-g.astype(np.float32)[:, None], np.ones((1, 1))) if 0 else cv2.erode(g.astype(np.float32)[:, None], np.ones((2 * w + 1, 1))); g = cv2.blur(g, (1, 2 * w + 1)); y *= g
        sf.write(wav, y, SR, subtype='FLOAT'); return self.lufs(wav)

    @staticmethod
    def lufs(wav):
        e = subprocess.run(['ffmpeg', '-hide_banner', '-i', wav, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr; return float(e.rsplit('I:', 1)[1].split('LUFS')[0])

    def record(self): rec = super().record(); rec['sound'] = 'master' if self.music == 'push' else 'stems' if self.hd else 'stems (draft)'; return rec

    def render(self, out):
        if '--frames' in sys.argv: return super().render(out)
        wav = out[:-4] + '.wav'; I = self.sound(wav); print('sound %.1f LUFS' % I)
        if self.music == 'parts' and not self.hd and not os.environ.get('CQ_DRAFT'): os.remove(wav); print('not rendered: no full-quality stems (studio/hifi.py)'); sys.exit(3)
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '10M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '20M'), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-t', '%.4f' % (self.n / FPS), tmp], stdin=subprocess.PIPE)
        self.rewind()
        for i in range(self.n):
            p.stdin.write(np.ascontiguousarray(self.frame(i)).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); os.remove(wav) if p.wait() == 0 else sys.exit('encode failed'); os.replace(tmp, out)
        with open(out[:-4] + '.json', 'w') as fh: json.dump(self.record(), fh, ensure_ascii=False)
        print('done', out, K.record()['knobs'], self.facts)


if __name__ == '__main__':
    if sys.argv[1:] == ['--table']:
        t = table()
        with open(os.path.join(HERE, 'beatraces.json'), 'w', encoding='utf-8') as fh: json.dump(t, fh, separators=(',', ':'))
    else: main(Video)
