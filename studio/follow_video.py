#!/usr/bin/env python3
"""8bit.tests, style `follow`: twelve round clay creatures that look exactly alike, and one of them has just swallowed something.

    python studio/follow_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1")
    python studio/follow_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

WATCH WHO EATS THE DISCO BALL: one creature, close, swallows it. It takes its place among eleven others, and they change formation on
the song's bars, quicker as it goes. WHO ATE IT? with the numbers 1 to 12, held, never answered. Then all of them look away, and all of
them burp glitter (or go red) at once: every one looks guilty, so it tells nothing.

Real 3D: shaders/chum.glsl ray-marches one creature (gl.py, no GPU needed). In the crowd every creature is the same picture, so
nothing can give one away. The game is honest: `dance` plans the paths, `Video.spots` is where they stand at any beat, and a plan is
only taken if no two come closer than NEAR and nobody moves faster than FAST. The answer is in the plan, for us.

Knobs: thing (the subject: disco, chilli), cast (hippo, toad), room."""
import json, math, os, random, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K

W, H, FPS, N = 1080, 1920, 30, 12
THINGS = {'disco': ('THE DISCO BALL', 0.), 'chilli': ('THE HOT CHILLI', 1.)}
CASTS = {'hippo': (0., (.70, .60, .95), (.98, .82, .93)), 'toad': (1., (.46, .78, .40), (.98, .92, .66))}
ROOMS = {'butter': ((255, 214, 110), (244, 168, 74)), 'coral': ((255, 170, 150), (228, 104, 104)), 'sky': ((168, 214, 250), (92, 150, 224))}
CX, CY, HX, HY = 540, 1015, 380, 425                 # the dance floor on the screen: its middle and half its size
NEAR, FAST = 138., 1250.                            # pixels (`apart`), and pixels a second
INTRO, DANCE, ASK, END = 8, 24, 8, 8                # beats
STEPS = [(4, 'go'), (2, 'go'), (2, 'swap'), (2, 'go'), (2, 'swap'), (2, 'go'), (1, 'swap'), (1, 'swap'), (1, 'swap'), (1, 'swap'), (1, 'swap'), (1, 'swap'), (4, 'home')]


# ------------------------------------------------------------ the dance
def shapes():
    """{name: twelve places, -1..1}: every formation leaves room between neighbours."""
    rows = lambda ns, dx=.84, sh=0.: [((c - (n - 1) / 2) * dx + (sh if r % 2 else -sh), -1 + 2 * r / (len(ns) - 1)) for r, n in enumerate(ns) for c in range(n)]
    ring = [(math.sin(2 * math.pi * k / 9), -math.cos(2 * math.pi * k / 9)) for k in range(9)] + [(.38 * math.sin(2 * math.pi * k / 3 + .5), -.36 * math.cos(2 * math.pi * k / 3 + .5)) for k in range(3)]
    return {'grid': rows([3, 3, 3, 3], .9), 'ring': ring, 'diamond': rows([1, 2, 3, 3, 2, 1], .9), 'brick': rows([3, 3, 3, 3], .8, .2), 'glass': rows([3, 2, 1, 1, 2, 3], .9), 'tree': rows([1, 2, 2, 3, 4], .66), 'cross': [(x, y) for x in (-.33, .33) for y in (-1, -.6, .6, 1)] + [(x, 0) for x in (-1, -.36, .36, 1)]}


def apart(dx, dy):
    """How far apart two look: one in front hides more of one behind it than of one beside it."""
    return math.hypot(dx, dy / 1.1)


def at(p): return CX + HX * p[0], CY + HY * p[1]


def path(a, b, way, u):
    """Between two places: straight, or round the middle of the two when they change places (way 1)."""
    u = min(1., max(0., u)); u = u * u * (3 - 2 * u); x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u; k = way * .42 * math.sin(math.pi * u); return x - (b[1] - a[1]) * k, y + (b[0] - a[0]) * k


def dance(g, seed):
    """[(first beat, last beat, places before, places after, way)], one row per step; index = creature, places in screen pixels. Creature 0 is
    the one. Takes the first plan in which nobody comes too near or goes too fast, and in which it really travels."""
    import numpy as np; from scipy.optimize import linear_sum_assignment
    r = random.Random(seed * 613 + 9); nr = np.random.default_rng(seed * 7 + 1); S = {k: [at(p) for p in v] for k, v in shapes().items()}; names = [k for k in S if k != 'grid']
    def fair(a, b, way, sec):
        P = np.array([[path(p, q, way, u) for p, q in zip(a, b)] for u in np.linspace(0, 1, 25)]); d = P[:, :, None] - P[:, None]; d = np.hypot(d[..., 0], d[..., 1] / 1.1); d[:, range(N), range(N)] = 9e9
        return d.min() >= NEAR and np.hypot(*np.diff(P, axis=0).transpose(2, 0, 1)).max() * 24 / sec <= FAST
    for _ in range(60):
        order = r.sample(names, 3 + 1); now = list(S['grid']); r.shuffle(now); out = []; b = 0; k = 0; moved = 0; good = True
        for n, what in STEPS:
            for t in range(400):
                if what == 'swap':                                                   # pairs of neighbours change places, going round each other
                    left = list(range(N)); r.shuffle(left); to = list(now); pairs = 0
                    if t < 300: left.remove(0); left.insert(0, 0)                      # the one is usually in it
                    while left and pairs < 3:
                        i = left.pop(0); near = sorted(left, key=lambda j: math.dist(now[i], now[j]))[:3]
                        if near: j = r.choice(near); left.remove(j); to[i], to[j] = now[j], now[i]; pairs += 1
                    way = 1
                else:
                    T = S['grid'] if what == 'home' else S[order[k]]; c = np.array([[math.dist(p, q) for q in T] for p in now]); c = c + nr.uniform(0, 520 if n > 2 else 380, c.shape); _i, j = linear_sum_assignment(c); to = [T[q] for q in j]; way = 0
                if fair(now, to, way, n * g * .9): break
            else: good = False; break
            k += what == 'go'; moved += math.dist(now[0], to[0]); out.append((b, b + n, now, to, way)); b += n; now = to
        if good and moved > 2300 and math.dist(out[0][2][0], now[0]) > 200: return out
    return None


# ------------------------------------------------------------ the video
class Video:
    def __init__(self, song_dir, seed, t0):
        import numpy as np, cv2, soundfile as sf, beat as A, gl
        from PIL import ImageFont
        self.np, self.cv2 = np, cv2; r = random.Random(seed * 7919 + 23); self.seed = seed; self.thing = K.pick('thing', list(THINGS), r); self.cast = K.pick('cast', list(CASTS), r); self.room = K.pick('room', list(ROOMS), r)
        with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as f: song = json.load(f)
        self.master = os.path.join(song_dir, 'master.ogg'); end = sf.info(self.master).duration; g = 60 / song['tempo']; self.m = 2 if g < .4 else 1; self.g = g = g * self.m; self.nb = INTRO + DANCE + ASK + END
        b0 = 4 * math.ceil(A.beat_of_time(song, t0) / 4 - 1e-6)
        while b0 > 0 and A.time_of_beat(song, b0 + self.nb * self.m) > end - .2: b0 -= 4
        if A.time_of_beat(song, b0 + self.nb * self.m) > end: print('not rendered: the song is too short'); sys.exit(3)
        self.t0 = A.time_of_beat(song, b0); self.T = self.nb * g; self.t1 = self.t0 + self.T; self.n = int(round(self.T * FPS)); self.steps = dance(g, seed)
        if self.steps is None: print('not rendered: no fair dance at this tempo'); sys.exit(3)
        grid = [at(p) for p in shapes()['grid']]; self.answer = min(range(N), key=lambda j: math.dist(grid[j], self.steps[-1][3][0])); self.grid = grid
        self.credit = '\u266a %s \u2014 %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')); self.font = lambda s: ImageFont.truetype(os.path.join(REPO, 'fonts', 'TitanOne-Regular.ttf'), s); self._t = {}; self._s = {}
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); a, b = (np.array(c, np.float32) for c in ROOMS[self.room]); d = np.clip(np.hypot((xx - 430) / 900, (yy - 620) / 1250), 0, 1)[..., None] ** 1.3; self.bg = a * (1 - d) + b * d; self.bg += np.random.default_rng(seed).normal(0, 1.2, (H, W, 1))
        src = open(os.path.join(HERE, 'shaders', 'chum.glsl'), encoding='utf-8').read(); self.gl = gl; ss = float(os.environ.get('CQ_SS', '1.5')); self.near = gl.Shader(src, (1080, 1180), ss=min(ss, 1.25)); self.far = gl.Shader(src, (330, 330), ss=ss * 1.2)
        k, skin, belly = CASTS[self.cast]; [s.set(uCast=k, uSkin=skin, uBelly=belly, uObjKind=THINGS[self.thing][1], uPitch=.16) for s in (self.near, self.far)]

    def beat(self, i): return i / FPS / self.g

    def spots(self, b):
        """Where the twelve stand on screen at beat b (creature 0 is the one)."""
        q = b - INTRO
        for a, e, p, t, way in self.steps:
            if q < e: return [path(x, y, way, (q - a) / ((e - a) * .9)) for x, y in zip(p, t)]
        return list(self.steps[-1][3])

    def draw(self, sh, **u):
        """One creature: rgb and how much of each pixel it covers."""
        np, cv2 = self.np, self.cv2; key = (id(sh),) + tuple(sorted((k, tuple(round(float(x), 3) for x in np.ravel(v))) for k, v in u.items()))
        if key in self._s: return self._s[key]
        sh.set(**u); sh.fbo.use(); sh.vao.render(sh._mgl.TRIANGLE_STRIP); a = np.frombuffer(sh.fbo.read(components=4, dtype='f2'), np.float16).reshape(sh.h, sh.w, 4)[::-1].astype(np.float32); a = cv2.resize(a, (sh.W, sh.H), interpolation=cv2.INTER_AREA)
        if len(self._s) > 24: self._s.clear()
        self._s[key] = a; return a

    def put(self, c, a, x, y, k=1.):
        """Picture a (premultiplied), its middle at (x, y), k times its size."""
        np, cv2 = self.np, self.cv2; h, w = a.shape[:2]; M = np.array([[k, 0, x - w * k / 2], [0, k, y - h * k / 2]], np.float32); x0, y0 = max(0, int(x - w * k / 2) - 1), max(0, int(y - h * k / 2) - 1); x1, y1 = min(W, int(x + w * k / 2) + 2), min(H, int(y + h * k / 2) + 2)
        if x1 <= x0 or y1 <= y0: return
        M[:, 2] -= (x0, y0); s = cv2.warpAffine(a, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR if k > .7 else cv2.INTER_AREA); d = c[y0:y1, x0:x1]; d *= 1 - s[..., 3:]; d += s[..., :3] * 255

    def shadow(self, c, x, y, w, k=.42):
        np = self.np; h = w * .30; x0, y0, x1, y1 = max(0, int(x - w)), max(0, int(y - h)), min(W, int(x + w)), min(H, int(y + h))
        if x1 <= x0 or y1 <= y0: return
        yy, xx = np.mgrid[y0:y1, x0:x1]; d = np.clip(1 - np.hypot((xx - x) / w, (yy - y) / h), 0, 1) ** 1.2; c[y0:y1, x0:x1] *= 1 - k * d[..., None] * np.array((.75, 1., 1.05), np.float32)

    def text(self, c, s, y, size, col=(255, 255, 255), ink=(70, 34, 62), x=W / 2):
        from PIL import Image, ImageDraw
        np = self.np; key = (s, size, col)
        if key not in self._t:
            f = self.font(size); w = f.getlength(s)
            while w > 980: size -= 4; f = self.font(size); w = f.getlength(s)
            o = max(4, size // 9); im = Image.new('RGBA', (int(w) + 4 * o, int(size * 1.5) + 4 * o), ink + (0,)); d = ImageDraw.Draw(im); d.text((2 * o, 2 * o + o), s, font=f, fill=ink, stroke_width=o, stroke_fill=ink); d.text((2 * o, 2 * o), s, font=f, fill=col, stroke_width=o, stroke_fill=ink); d.text((2 * o, 2 * o), s, font=f, fill=col); self._t[key] = np.asarray(im, np.float32)
        a = self._t[key]; h, w = a.shape[:2]; x0, y0 = int(x - w / 2), int(y - h / 2); d = c[max(0, y0):y0 + h, max(0, x0):x0 + w]; a = a[:d.shape[0], :d.shape[1]]; k = a[..., 3:] / 255; d *= 1 - k; d += a[..., :3] * k

    # ---- what they do. One set of numbers for all twelve in the crowd: they are the same picture
    def crowd_pose(self, b):
        f = b % 1; hop = math.sin(math.pi * min(1, f / .62)) if INTRO <= b < INTRO + DANCE or b < INTRO else 0; sq = .16 * math.exp(-((f - .74) / .11) ** 2) - .07 * hop + .10 * math.exp(-(f / .10) ** 2)
        p = dict(uYaw=.24 * math.sin(math.pi * b) if b < INTRO + DANCE else 0., uSquash=sq, uMouth=0., uLook=(0., 0.), uLid=.30, uArm=.35 * hop, uGulp=-1., uGlow=0., uHeat=0., uTime=b, uView=1.22, uAt=(0., -.02), uObj=(0., 0., 0., 0.)); e = b - INTRO - DANCE - ASK
        if INTRO + DANCE <= b < INTRO + DANCE + ASK: p.update(uSquash=.03 * math.sin(math.pi * b) ** 2, uLid=1. if (b * self.g) % 2.6 < .12 else .30)
        if e >= 0:                                                                   # they look away together, then it comes up in all of them
            s = lambda a, z: min(1., max(0., (e - a) / (z - a))); up = s(3.6, 4.1) * (1 - s(6.6, 7.2)); p.update(uSquash=.03 * math.sin(math.pi * b) ** 2 + .14 * s(3., 3.6) * (1 - s(3.6, 3.9)), uLook=(.62 * s(0, .4) * (1 - s(1.4, 1.8)) - .62 * s(1.4, 1.8) * (1 - s(3., 3.4)), .15), uLid=.30 - .22 * s(0, .4) - .1 * up, uMouth=up * (.62 + .05 * math.sin(20 * e)), uArm=.8 * up)
            if self.thing == 'disco': p['uGlow'] = up
            else: p['uHeat'] = s(2.4, 4.) * (1 - s(7., 7.8))
        return p, hop

    def hero_pose(self, b):
        """Close up, beats 0 to 5: the mouth is open on frame 0, the thing goes in on beat 2, down it goes on 3, a burp of light on 4."""
        s = lambda a, z: min(1., max(0., (b - a) / (z - a))); e = lambda v: v * v * (3 - 2 * v); inn = e(s(1.2, 2.)); op = 1 - e(s(1.9, 2.25)) + .32 * math.sin(math.pi * s(4., 4.8)); y = .20 + .10 * math.sin(math.pi * b) * (1 - inn)
        chew = .16 * math.exp(-((b - 2.3) / .14) ** 2) - .06 * math.exp(-((b - 2.8) / .2) ** 2) + .10 * math.exp(-((b - 4.) / .12) ** 2); size = (.34 if self.thing == 'disco' else .30) * (1 if b < 1.9 else 0)
        return dict(uYaw=-.34 * (1 - s(2.2, 3.2)), uSquash=chew, uMouth=max(0., op), uLook=(.45 * (1 - s(2, 2.4)), .12), uLid=.06 + .5 * e(s(2.1, 2.5)) * (1 - s(3.6, 3.9)) + .24 * s(4.6, 5.2), uArm=.8 * (1 - s(2.2, 3.)), uGulp=s(2.5, 3.7) if b >= 2.5 else -1., uGlow=.9 * math.sin(math.pi * s(4., 4.8)) if self.thing == 'disco' else 0., uHeat=math.sin(math.pi * s(2.8, 5.2)) if self.thing == 'chilli' else 0., uTime=b, uView=1.45, uAt=(.10 * (1 - s(2, 3)), .02),
                    uObj=(.50 * (1 - inn), y * (1 - inn) + .04 * inn, 1.24 - .82 * inn, size))

    def glitter(self, c, x, y, u, k, seed):
        """Bright chips (or steam) from a mouth at (x, y), u from 0 to 1."""
        np, cv2 = self.np, self.cv2; r = random.Random(seed)
        for _ in range(int(26 * k)):
            a = r.uniform(-2.7, -.45); v = r.uniform(120, 330) * k; q = min(1, u * r.uniform(.8, 1.3)); px, py = x + math.cos(a) * v * q, y + math.sin(a) * v * q + (260 * k * q * q if self.thing == 'disco' else -60 * k * q); z = (1 - q) * (13 if self.thing == 'disco' else 30) * k + 1; col = r.choice(((255, 90, 160), (90, 210, 255), (255, 230, 90), (150, 255, 150), (255, 255, 255))) if self.thing == 'disco' else (255, 250, 245)
            if self.thing == 'disco': t = u * 9 + r.random() * 6; cv2.fillConvexPoly(c, np.array([(px + z * math.cos(t + d), py + z * math.sin(t + d) * .7) for d in (0, 1.57, 3.14, 4.71)], np.int32), col, cv2.LINE_AA)
            elif 0 < px < W - 1 and 0 < py < H - 1: s = int(z * 1.4) + 2; x0, y0 = max(0, int(px) - s), max(0, int(py) - s); d = c[y0:int(py) + s, x0:int(px) + s]; yy, xx = np.mgrid[y0:y0 + d.shape[0], x0:x0 + d.shape[1]]; m = np.clip(1 - np.hypot(xx - px, yy - py) / s, 0, 1)[..., None] * .75 * (1 - q) * min(1, 5 * q); d *= 1 - m; d += m * np.array(col, np.float32)

    def frame(self, i):
        np = self.np; b = self.beat(i); c = self.bg.copy(); e = b - INTRO - DANCE - ASK; home = self.steps[0][2]; u = min(1., max(0., (b - 5.1) / 1.4)); u = u * u * (3 - 2 * u)
        size = lambda y: .82 + .12 * (y - CY) / HY                                  # a little bigger towards the front
        if b < INTRO:                                                                # the one alone, then it takes its place while the others drop in
            hx, hy = home[0]; x = 540 + (hx - 540) * u; y = 1010 + (hy - 1010) * u; k = 1.; crowd, hop = self.crowd_pose(b); r = random.Random(self.seed + 4)
            if b >= 5.1:
                a = self.draw(self.far, **crowd); rest = [(p, 5.6 + 1.6 * r.random()) for p in home[1:]]; todo = [(p[1], p[0], p[1], min(1., max(0., (b - t) / .7)), 0) for p, t in rest if b > t]
            else: todo = []
            if u < 1:
                k = 1 + ((330 / 1.22) / (1180 / 1.45) * size(hy) - 1) * u; pose = self.hero_pose(b)
                if b >= 5.1: pose = {q: (tuple(np.array(v) * (1 - u) + np.array(crowd[q]) * u) if isinstance(v, tuple) else v if q in ('uView', 'uTime') else -1. if q == 'uGulp' else v * (1 - u) + crowd[q] * u) for q, v in pose.items()}
                hero = self.draw(self.near, **pose); todo.append((y + 1, x, y, 1., k))
            else: todo.append((hy, hx, hy, 1., 0))
            for _z, px, py, d, big in sorted(todo):
                if big: self.shadow(c, px, py + 440 * big, 330 * big); self.put(c, hero, px, py, big)
                else: s = size(py); drop = (1 - d * d) * 900; self.shadow(c, px, py + 118 * s, 96 * s, .42 * d); self.put(c, a, px, py - drop, s)
            if self.thing == 'disco' and 4. <= b < 5.: self.glitter(c, 540, 930, b - 4., 1.5, 3)
            if self.thing == 'chilli' and 3.2 <= b < 5.1: [self.glitter(c, 540 + d * 90, 760, (b - 3.2) / 1.9, 1.1, 5 + d) for d in (-1, 1)]
        else:
            p, hop = self.crowd_pose(b); a = self.draw(self.far, **p); S = self.spots(b)
            for x, y in sorted(S, key=lambda q: q[1]): s = size(y); self.shadow(c, x, y + 118 * s, (96 - 18 * hop) * s, .42 - .12 * hop); self.put(c, a, x, y - 26 * hop * s, s)
            if e < 0 and b >= INTRO + DANCE or 0 <= e < 7.6:
                for j, (x, y) in enumerate(self.grid): s = size(y); self.text(c, str(j + 1), y + 108 * s, 56, (255, 226, 96), x=x)
            if 0 <= e and 4. <= e < 6.6:
                for j, (x, y) in enumerate(self.grid): self.glitter(c, x, y - 12, (e - 4.) / 2.6, .62, 40 + j)
        T, _ = THINGS[self.thing]
        if b < 4.4: self.text(c, 'WATCH WHO EATS', 268, 92); self.text(c, T, 378, 104, (255, 226, 96))
        elif b < INTRO + DANCE: self.text(c, 'NOW DON\'T', 268, 92); self.text(c, 'LOSE THIS ONE' if b < INTRO else 'LOSE IT', 378, 104, (255, 226, 96))
        elif e < 0: self.text(c, 'WHO ATE', 268, 92); self.text(c, T + '?', 378, 104, (255, 226, 96))
        elif e < 3.6: self.text(c, 'NOBODY SAW', 268, 92); self.text(c, 'ANYTHING', 378, 104, (255, 226, 96))
        else: self.text(c, 'OK, THEY ALL', 268, 92); self.text(c, 'LOOK GUILTY', 378, 104, (255, 226, 96))
        self.text(c, self.credit, 1628, 32); return np.clip(c, 0, 255).astype(np.uint8)

    def sound(self):
        """The song from t0, with three small noises of its own: the gulp, and the burps."""
        import soundfile as sf
        np = self.np; sr = sf.info(self.master).samplerate; y, _ = sf.read(self.master, start=int(round(self.t0 * sr)), frames=int(round(self.T * sr)), dtype='float32', always_2d=True); y = y.copy()
        def add(b, s): a = int(b * self.g * sr); s = s[:len(y) - a]; y[a:a + len(s)] += s[:, None]
        t = np.arange(int(.30 * sr)) / sr; f = 420 * np.exp(-t * 7) + 90; add(2.5, (.30 * np.sin(2 * np.pi * np.cumsum(f) / sr) * np.minimum(1, t / .01) * np.exp(-t * 9)).astype(np.float32))
        def burp(sec, f0, v): t = np.arange(int(sec * sr)) / sr; f = f0 * (1 + .25 * np.sin(2 * np.pi * 3 * t)) * (1 - .3 * t / sec); p = np.cumsum(f) / sr; return (v * np.tanh(3 * (2 * (p % 1) - 1)) * (.6 + .4 * np.sin(2 * np.pi * 27 * t)) * np.sin(np.pi * np.clip(t / sec, 0, 1)) ** .5).astype(np.float32)
        from scipy.signal import butter, sosfilt
        low = butter(2, 900, 'low', fs=sr, output='sos')
        if self.thing == 'disco': add(4., sosfilt(low, burp(.38, 92, .16)).astype(np.float32))
        [add(INTRO + DANCE + ASK + 4. + .07 * j, sosfilt(low, burp(.5, 70 + 17 * j, .06)).astype(np.float32)) for j in range(6)]
        fi, fo = int(.008 * sr), int(.012 * sr); y[:fi] *= np.linspace(0, 1, fi)[:, None]; y[-fo:] *= np.linspace(1, 0, fo)[:, None]; return np.clip(y, -1, 1), sr

    def plan(self):
        s = lambda b: round(b * self.g, 3); return dict(caption='who ate ' + THINGS[self.thing][0].lower(), t0=round(self.t0, 3), t1=round(self.t1, 3), answer=self.answer + 1, moves=[s(INTRO + e) for _a, e, *_ in self.steps], question=[s(INTRO + DANCE), s(INTRO + DANCE + ASK)])

    def render(self, out):
        if '--frames' in sys.argv:
            from PIL import Image
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; cols = min(5, len(fs)); sheet = Image.new('RGB', (360 * cols, 640 * (-(-len(fs) // cols))))
            for j, f in enumerate(fs): sheet.paste(Image.fromarray(self.frame(f)).resize((360, 640), Image.LANCZOS), ((j % cols) * 360, (j // cols) * 640))
            sheet.save(out); print('sheet', out, self.n, 'frames', self.plan()); return
        import soundfile as sf
        y, sr = self.sound(); wav, tmp = out[:-4] + '.b.wav', out[:-4] + '.part.mp4'; sf.write(wav, y, sr)
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'), '-maxrate', os.environ.get('CQ_MAXRATE', '8M'),
                              '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); bad = p.wait(); os.remove(wav)
        if bad: sys.exit('ffmpeg failed')
        os.replace(tmp, out); rec = K.record(); rec['plan'] = self.plan(); rec['own_credit'] = True
        with open(out[:-4] + '.json', 'w') as f: json.dump(rec, f)
        print('done', out, rec['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); Video(sys.argv[1], int(sys.argv[2]), float(w.split(',')[0]) if w else 60.0).render(sys.argv[3])
