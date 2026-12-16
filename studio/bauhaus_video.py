#!/usr/bin/env python3
"""Bauhaus: flat Swiss/Bauhaus generative motion graphics, and the few lines of Python that draw them. For
@tiny.code.loops (Dylan's @okazzsp reference, 2026-12-16).

    python studio/bauhaus_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]     (CQ_WINDOW="t0,t1")

The picture fills the whole frame; over it, an editor panel holds the program that draws it (4-6 lines, the first
`from bauhaus import *`), and that program is exec'd every frame: what is shown is what runs. In scope: b (the song's
beat position, from its measured beat grid), e (b with every beat eased: a hold, then a quick turn, so everything moves
ON the beat), k (the kick, 0..1), PAL (the palette), and the helpers below (grid, cyl, block, dot, circle, tile, sym,
route, pack, pop). Every look is periodic in beats (most repeat every bar), so a clip cut on a bar loops.

Looks (`look` knob):
  cylinders  the hero (after @okazzsp's 381K-view reel): a checkerboard of grey cylinders with coloured ends, each a
             real orthographic 3D cylinder (Lambert-shaded body from its exact surface normal, flat cap) turning a
             quarter turn about the vertical on every beat; neighbours are a quarter turn apart, so half show their
             side while the others face you. One continuous rhythm, a perfect 4-beat loop, a strong 3D read from flat
             shading on black.
  blocks     an isometric field of square columns rising and falling in a ripple from the middle, a step a beat.
  dots       a Swiss dot grid on paper; rings of colour run out from the centre, a ring a beat.
  pack       circle packing: ~400 flat circles pop in from the middle outwards, 24 a beat, until the frame is full.
  tiles      Bauhaus tiles (quarter circles, halves, diamonds, rings), each turning a quarter on the beat in a wave.
  routes     thick rounded lines routing over a dotted grid, every line stepping one cell a beat.
  symbols    neon outline symbols (o, square, x, +, diamond) in a grid, changing in a wave from the middle.
Knobs: look, palette.
"""
import json, math, os, random, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import polish as _polish

W, H, FPS = 1080, 1920, 30
MONO = next(p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', os.path.join(REPO, 'fonts', 'DejaVuSansMono.ttf')) if os.path.exists(p))
SH = 4; ONE = 1 << SH                        # cv2 sub-pixel bits: shapes land on 1/16 px

PALETTES = {                                 # (colours, paper, ink)
    'bauhaus': ([(228, 58, 44), (244, 192, 40), (30, 92, 190), (20, 20, 22), (236, 120, 160)], (241, 235, 221), (20, 20, 22)),
    'swiss': ([(228, 0, 43), (0, 87, 184), (255, 199, 44), (0, 168, 120), (34, 34, 34)], (244, 244, 240), (24, 24, 24)),
    'okazz': ([(0, 128, 128), (236, 80, 110), (245, 205, 50), (110, 200, 210), (40, 40, 48)], (246, 246, 246), (40, 40, 48)),
    'neon': ([(255, 70, 110), (60, 200, 255), (255, 210, 60), (120, 255, 140), (190, 120, 255)], (10, 10, 14), (235, 235, 240)),
}

PROGRAMS = {
    'cylinders': """from bauhaus import *
for i, j in grid(5, 9):
    a = 90 * (e + (i + j) % 2)
    cyl(i, j, a, PAL[(i + 2 * j) % 4])""",
    'blocks': """from bauhaus import *
for i, j in iso(9):
    d = hypot(i - 4, j - 4) - e
    h = 1.6 + cos(d * pi / 2)
    block(i, j, h, PAL[(i + j) % 4])""",
    'dots': """from bauhaus import *
for i, j in grid(9, 16):
    d = hypot(i - 4, j - 7.5) / 1.5 - e
    s = .55 + .45 * cos(d * pi / 2)
    dot(i, j, s, PAL[int(d) % 5])""",
    'pack': """from bauhaus import *
for n, (x, y, r) in enumerate(pack()):
    g = pop(4 * (b - n / 24))
    circle(x, y, r * g, PAL[n % 5])""",
    'tiles': """from bauhaus import *
for i, j in grid(6, 11):
    n = (i * 7 + j * 5) % 6
    q = round(e - (i + j) / 6, 2)
    tile(i, j, n, 90 * q, PAL[n % 5])""",
    'routes': """from bauhaus import *
for n, path in enumerate(walks(16)):
    p = path[int(e):int(e) + 6]
    route(p, e % 1, PAL[n % 5])""",
    'symbols': """from bauhaus import *
for i, j in grid(10, 18):
    n = int(e - hypot(i - 4.5, j - 8.5) / 3)
    sym(i, j, (n + i * j) % 5, PAL[n % 5])""",
}
DARK = {'cylinders', 'symbols'}              # looks drawn on black whatever the palette


def ease(x):
    """Cubic in-out: a hold, a quick move, a hold."""
    x = np.clip(x, 0, 1)
    return np.where(x < .5, 4 * x ** 3, 1 - (-2 * x + 2) ** 3 / 2)


def eased(b):
    f = math.floor(b); return f + float(ease(b - f))


def pop(x):
    """0 before, an overshooting grow over x in 0..1, then 1 (easeOutBack)."""
    x = min(max(x, 0.0), 1.0); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2 if x > 0 else 0.0


class Pen:
    """The helpers a program calls. Coordinates: grid cells (i, j) or canvas pixels (x, y), canvas = the whole frame."""
    def __init__(self, img, pal, paper, ink, dark, seed):
        self.img = img; self.pal = pal; self.paper = paper; self.ink = ink; self.dark = dark; self.seed = seed
        self.u = 200.0; self.ox = 0.0; self.oy = 0.0; self._pack = None; self._walks = {}

    # --- layout
    def grid(self, nx, ny):
        """Cells of an nx x ny grid, square, centred on the frame (it bleeds off the long side)."""
        self.u = W / nx; self.ox = 0.0; self.oy = (H - ny * self.u) / 2
        return [(i, j) for j in range(ny) for i in range(nx)]

    def c(self, i, j):
        return self.ox + (i + .5) * self.u, self.oy + (j + .5) * self.u

    def iso(self, n):
        """An n x n isometric field, back to front."""
        self.n_iso = n; self.u = W / (n + 1.2)
        return [(i, j) for s in range(2 * n - 1) for i in range(n) for j in range(n) if i + j == s]

    # --- primitives
    @staticmethod
    def P(pts):
        return np.round(np.asarray(pts, np.float64) * ONE).astype(np.int32)

    def poly(self, pts, col):
        cv2.fillPoly(self.img, [self.P(pts)], tuple(int(v) for v in col), cv2.LINE_AA, SH)

    def circle(self, x, y, r, col):
        if r <= 0.3: return
        cv2.circle(self.img, (int(round(x * ONE)), int(round(y * ONE))), int(round(r * ONE)), tuple(int(v) for v in col), -1, cv2.LINE_AA, SH)

    def ring(self, x, y, r, w, col):
        if r <= 0.3: return
        cv2.circle(self.img, (int(round(x * ONE)), int(round(y * ONE))), int(round(r * ONE)), tuple(int(v) for v in col), max(1, int(round(w))), cv2.LINE_AA, SH)

    def line(self, pts, w, col):
        cv2.polylines(self.img, [self.P(pts)], False, tuple(int(v) for v in col), max(1, int(round(w))), cv2.LINE_AA, SH)
        for x, y in (pts[0], pts[-1]): self.circle(x, y, w / 2, col)      # round caps

    # --- the looks' helpers
    def dot(self, i, j, s, col):
        x, y = self.c(i, j); self.circle(x, y, .36 * self.u * s, col)

    def cyl(self, i, j, a, cap, cap2=None, elev=26.0):
        """A grey cylinder on its side at cell (i, j), its axis turned a degrees about the vertical, seen in
        orthographic projection from elev degrees above: body shaded from its exact surface normal, the facing end
        a flat disc in `cap` (the far end, when it comes round, in cap2, by default the next palette colour)."""
        x0, y0 = self.c(i, j); u = self.u
        r, h = .3 * u, .44 * u
        al = math.radians(elev); ar = math.radians(a)
        A = np.array([math.cos(ar), 0.0, math.sin(ar)])
        vc = np.array([0.0, math.sin(al), math.cos(al)])                         # towards the camera
        U = np.array([0.0, math.cos(al), -math.sin(al)])
        proj = lambda v: np.stack([v[..., 0], -(v[..., 1] * U[1] + v[..., 2] * U[2])], -1)
        e1 = np.array([0.0, 1.0, 0.0]); e2 = np.cross(A, e1)
        th = np.linspace(0, 2 * np.pi, 72, endpoint=False)
        ring = r * (np.cos(th)[:, None] * e1 + np.sin(th)[:, None] * e2)
        c2 = np.array([x0, y0])
        ends = [proj(ring + s * h * A) + c2 for s in (1, -1)]
        hull = cv2.convexHull(np.concatenate(ends).astype(np.float32))[:, 0]
        L = np.array([-0.45, 0.75, 0.5]); L /= np.linalg.norm(L)
        # body: shade depends only on the offset w across the projected axis (orthographic): n = w s + sqrt(1-w^2) v
        s = np.cross(A, vc); sn = np.linalg.norm(s)
        xa, ya = np.floor(hull.min(0)).astype(int) - 2; xb, yb = np.ceil(hull.max(0)).astype(int) + 3
        xa, ya = max(xa, 0), max(ya, 0); xb, yb = min(xb, W), min(yb, H)
        if xa >= xb or ya >= yb: return
        m = np.zeros((yb - ya, xb - xa), np.uint8)
        cv2.fillPoly(m, [self.P(hull - [xa, ya])], 255, cv2.LINE_AA, SH)
        if sn > 1e-3:
            s = s / sn; vp = vc - (vc @ A) * A; vp /= np.linalg.norm(vp)
            s2 = proj(s); s2 = s2 / (np.linalg.norm(s2) + 1e-9)
            gx = np.arange(xa, xb) - x0; gy = np.arange(ya, yb) - y0
            w = np.clip((gx[None, :] * s2[0] + gy[:, None] * s2[1]) / r, -1, 1)
            ndl = w * (s @ L) + np.sqrt(1 - w * w) * (vp @ L)
            shade = .30 + .62 * np.clip(ndl, 0, 1) + .10 * np.clip(ndl, 0, 1) ** 24
        else:
            shade = np.full(m.shape, .6)
        grey = 150.0 if self.dark else 128.0
        body = (grey * shade)[..., None] * np.array([1.0, 1.0, 1.04])
        al_ = (m.astype(np.float32) / 255)[..., None]
        patch = self.img[ya:yb, xa:xb].astype(np.float32)
        self.img[ya:yb, xa:xb] = np.clip(patch * (1 - al_) + body * al_, 0, 255).astype(np.uint8)
        # the end facing us
        f = A @ vc
        if abs(f) > 0.02:
            k = 0 if f > 0 else 1
            if cap2 is None: cap2 = self.pal[(self.pal.index(tuple(cap)) + 1) % len(self.pal)] if tuple(cap) in self.pal else cap
            col = np.array(cap if k == 0 else cap2, np.float64)
            nd = max(0.0, (A if k == 0 else -A) @ L)
            self.poly(ends[k], np.clip(col * (.62 + .45 * nd), 0, 255))

    def block(self, i, j, hgt, col):
        """An isometric square column at (i, j), hgt cells tall: lit top, mid left face, dark right face."""
        n = self.n_iso; u = self.u
        cx = W / 2 + (i - j) * u * .5; base = H / 2 + (i + j - (n - 1)) * u * .29 + .9 * u
        top = base - hgt * u * .58
        T = [(cx, top - u * .29), (cx + u * .5, top), (cx, top + u * .29), (cx - u * .5, top)]
        Lf = [(cx - u * .5, top), (cx, top + u * .29), (cx, base + u * .29), (cx - u * .5, base)]
        Rf = [(cx + u * .5, top), (cx, top + u * .29), (cx, base + u * .29), (cx + u * .5, base)]
        c = np.array(col, np.float64)
        self.poly([T[0], T[1], Rf[3], Rf[2], Lf[3], T[3]], c * .4)   # silhouette underlay: the seams read as edges
        self.poly(Lf, c * .78); self.poly(Rf, c * .55); self.poly(T, np.clip(c * 1.0 + 40, 0, 255))

    def tile(self, i, j, kind, ang, col):
        """A Bauhaus tile: a square of one colour and a figure in another, the figure turned ang degrees (clipped to
        the tile)."""
        u = self.u; x0, y0 = self.ox + i * u, self.oy + j * u
        xa, ya = int(math.floor(x0)), int(math.floor(y0)); xb, yb = int(math.ceil(x0 + u)), int(math.ceil(y0 + u))
        if yb <= 0 or ya >= H: return
        n = len(self.pal); bg = self.pal[(self.pal.index(tuple(col)) + 2) % n] if tuple(col) in self.pal else self.ink
        sub = np.zeros((yb - ya, xb - xa, 3), np.uint8); sub[:] = bg
        pen = Pen(sub, self.pal, self.paper, self.ink, self.dark, self.seed)
        cx, cy = x0 + u / 2 - xa, y0 + u / 2 - ya; t = math.radians(ang)
        R = lambda pts: [(cx + (px * math.cos(t) - py * math.sin(t)) * u, cy + (px * math.sin(t) + py * math.cos(t)) * u) for px, py in pts]
        arc = lambda ox_, oy_, rr, a0, a1: [(ox_ + rr * math.cos(q), oy_ + rr * math.sin(q)) for q in np.linspace(a0, a1, 40)]
        if kind == 0: pen.poly(R([(-.5, -.5)] + arc(-.5, -.5, 1.0, 0, np.pi / 2)), col)                      # quarter circle
        elif kind == 1: pen.poly(R(arc(0, -.5, .5, 0, np.pi)), col)                                         # half circle
        elif kind == 2: pen.poly(R([(0, -.42), (.42, 0), (0, .42), (-.42, 0)]), col)                       # diamond
        elif kind == 3: pen.circle(cx, cy, .38 * u, col); pen.circle(cx, cy, .16 * u, bg)                  # ring
        elif kind == 4: pen.poly(R([(-.5, -.5), (.5, -.5), (-.5, .5)]), col)                                # triangle
        else: pen.poly(R(arc(-.5, 0, .5, -np.pi / 2, np.pi / 2)), col); pen.poly(R(arc(.5, 0, .5, np.pi / 2, 3 * np.pi / 2)), col)   # two halves
        ya2, yb2 = max(ya, 0), min(yb, H); xa2, xb2 = max(xa, 0), min(xb, W)
        self.img[ya2:yb2, xa2:xb2] = sub[ya2 - ya:yb2 - ya, xa2 - xa:xb2 - xa]

    def sym(self, i, j, kind, col):
        x, y = self.c(i, j); r = .3 * self.u; w = max(2.0, .07 * self.u)
        if kind == 0: self.ring(x, y, r, w, col)
        elif kind == 1: self.line([(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r), (x - r, y - r)], w, col)
        elif kind == 2: self.line([(x - r, y - r), (x + r, y + r)], w, col); self.line([(x - r, y + r), (x + r, y - r)], w, col)
        elif kind == 3: self.line([(x - r, y), (x + r, y)], w, col); self.line([(x, y - r), (x, y + r)], w, col)
        else: self.line([(x, y - r * 1.2), (x + r * 1.2, y), (x, y + r * 1.2), (x - r * 1.2, y), (x, y - r * 1.2)], w, col)

    def pack(self):
        """~400 circles packed into the frame (largest first, seeded), ordered from the middle outwards."""
        if self._pack is None:
            rng = np.random.default_rng(self.seed)
            radii = np.sort(np.concatenate([rng.uniform(70, 130, 14), rng.uniform(36, 70, 70), rng.uniform(14, 36, 600)]))[::-1]
            placed = []
            P = np.zeros((0, 3))
            for r in radii:
                cand = np.stack([rng.uniform(r, W - r, 300), rng.uniform(r, H - r, 300)], 1)
                if len(P):
                    d = np.sqrt(((cand[:, None, :] - P[None, :, :2]) ** 2).sum(-1)) - P[None, :, 2] - r - 6
                    ok = (d > 0).all(1)
                    if not ok.any(): continue
                    cand = cand[ok]
                x, y = cand[0]; P = np.vstack([P, [x, y, r]])
            o = np.argsort(np.hypot(P[:, 0] - W / 2, P[:, 1] - H / 2) + rng.uniform(0, 60, len(P)))
            self._pack = [tuple(map(float, p)) for p in P[o]]
        return self._pack

    def walks(self, n):
        """n long random walks on a 9 x 16 cell grid (mostly straight, turning now and then, staying inside)."""
        if n not in self._walks:
            rng = random.Random(self.seed); nx, ny = 9, 16; out = []
            for _ in range(n):
                x, y = rng.randrange(nx), rng.randrange(ny); d = rng.choice([(1, 0), (-1, 0), (0, 1), (0, -1)]); p = [(x, y)]
                for _s in range(600):
                    if rng.random() < .3 or not (0 <= x + d[0] < nx and 0 <= y + d[1] < ny):
                        opts = [q for q in ((d[1], d[0]), (-d[1], -d[0])) if 0 <= x + q[0] < nx and 0 <= y + q[1] < ny]
                        d = rng.choice(opts) if opts else (-d[0], -d[1])
                    x, y = x + d[0], y + d[1]; p.append((x, y))
                out.append(p)
            self._walks[n] = out
        self.u = W / 9; self.ox = 0.0; self.oy = (H - 16 * self.u) / 2
        return self._walks[n]

    def route(self, p, f, col):
        """A thick rounded line along cells p, its tail and head f of a cell along (it moves one cell a beat)."""
        pts = [self.c(x, y) for x, y in p]
        if len(pts) < 3: return
        lerp = lambda a, b_, t: (a[0] + (b_[0] - a[0]) * t, a[1] + (b_[1] - a[1]) * t)
        pts = [lerp(pts[0], pts[1], f)] + pts[1:-1] + [lerp(pts[-2], pts[-1], f)]
        self.line(pts, .34 * self.u, col)


NS_BASE = {k: getattr(np, k) for k in ('hypot', 'sin', 'cos', 'pi', 'sqrt')}
NS_BASE.update(round=round, int=int, range=range, enumerate=enumerate, abs=abs, pop=pop)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1; self.seed = seed
        r = random.Random(seed)
        self.look = K.pick('look', sorted(PROGRAMS), r, weights=[4 if p == 'cylinders' else 1 for p in sorted(PROGRAMS)])
        self.pal_name = K.pick('palette', sorted(PALETTES), r)
        cols, paper, ink = PALETTES[self.pal_name]
        dark = self.look in DARK or self.pal_name == 'neon'
        if dark and paper[0] > 128: paper, ink = (10, 10, 14), (235, 235, 240)
        if self.look == 'cylinders': paper = (8, 8, 10)
        if self.look == 'symbols' and self.pal_name != 'neon': cols = PALETTES['neon'][0]
        lum = lambda c: .3 * c[0] + .59 * c[1] + .11 * c[2]
        if dark: cols = [c for c in cols if lum(c) > 70]                 # a near-black colour would vanish on black
        cols = (list(cols) * 3)[:5]
        self.cols, self.paper, self.ink, self.dark = [tuple(c) for c in cols], paper, ink, dark
        self.code = PROGRAMS[self.look]; self.compiled = compile(self.code.replace('from bauhaus import *', 'pass'), self.look, 'exec')
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']; self.song = a['song']
        self.kick = audio.hits(a['kicks'], n, 6.0)
        bb = np.array([audio.beat_of_time(self.song, t0 + i / FPS) for i in range(n)])
        self.b = bb - math.floor(bb[0])                                  # beats since the bar line before the clip: whole numbers are beats
        self.beat_frames = [int(round(f)) for _, f in a['beats'] if 0 <= f < n]
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — close quarters' % song.get('title', self.slug).lower()
        self.lines = self.code.split('\n')
        self.f_code = ImageFont.truetype(MONO, 34); self.f_ui = ImageFont.truetype(MONO, 24); self.f_credit = ImageFont.truetype(MONO, 28)
        mp = os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf')
        self.f_head = ImageFont.truetype(mp, 36) if os.path.exists(mp) else self.f_credit
        self.pen = Pen(None, self.cols, self.paper, self.ink, self.dark, seed)
        self.typed_until = int(0.6 * FPS)                                   # the program types itself in over 0.6 s
        self._editor = {}

    def canvas(self, i):
        return self.canvas_at(float(self.b[i]), float(self.kick[i]))

    def canvas_at(self, b, k=0.0):
        """The program run once at beat position b (and kick k): the picture, no editor."""
        img = np.empty((H, W, 3), np.uint8); img[:] = self.paper
        self.pen.img = img
        ns = dict(NS_BASE, b=b, e=eased(b), k=k, PAL=self.cols)
        for name in ('grid', 'iso', 'cyl', 'block', 'dot', 'circle', 'tile', 'sym', 'route', 'pack', 'walks'):
            ns[name] = getattr(self.pen, name)
        if self.look == 'routes':                                           # a faint dot at every cell
            self.pen.walks(16); u = self.pen.u
            for y in range(16):
                for x in range(9):
                    cx, cy = self.pen.c(x, y); self.pen.circle(cx, cy, 2.2, np.array(self.paper) * .82)
        exec(self.compiled, ns)
        return img

    def draw_editor(self, chars, flash):
        key = (chars, flash)
        if key in self._editor: return self._editor[key]
        if len(self._editor) > 64: self._editor.clear()
        lh = 46; im = Image.new('RGBA', (W - 80, lh * len(self.lines) + 30), (16, 18, 24, 236)); d = ImageDraw.Draw(im)
        left = chars; kw = {'for', 'in', 'from', 'import'}
        for j, line in enumerate(self.lines):
            d.text((12, 15 + j * lh), '%d' % (j + 1), font=self.f_code, fill=(70, 76, 90))
            show = line[:max(0, left)]; left -= len(line) + 1; x = 52
            for tok in re.findall(r"\d*\.?\d+|[A-Za-z_]+|\s+|.", show):
                col = (230, 232, 240)
                if tok[:1].isdigit() or tok[:1] == '.' and tok[1:2].isdigit(): col = (255, 184, 108)
                elif tok in kw: col = (255, 121, 198)
                elif tok in ('b', 'e', 'k', 'PAL'): col = (255, 121, 198)
                elif tok in NS_BASE or tok in ('grid', 'iso', 'cyl', 'block', 'dot', 'circle', 'tile', 'sym', 'route', 'pack', 'walks', 'bauhaus'): col = (130, 200, 255)
                if tok == 'e' and flash:                                     # the beat moves this variable: light it
                    d.rounded_rectangle((x - 3, 11 + j * lh, x + self.f_code.getlength(tok) + 3, 11 + j * lh + lh - 6), 6, fill=(255, 121, 198)); col = (16, 18, 24)
                d.text((x, 15 + j * lh), tok, font=self.f_code, fill=col); x += self.f_code.getlength(tok)
            if show != line:
                d.rectangle((x + 2, 17 + j * lh, x + 18, 17 + j * lh + lh - 12), fill=(230, 232, 240)); break
        self._editor[key] = im; return im

    def frame(self, i):
        im = Image.fromarray(self.canvas(i))
        chars = len(self.code) + 1 if i >= self.typed_until else int(len(self.code) * i / self.typed_until)
        b = float(self.b[i]); flash = (b - math.floor(b)) < 0.12
        e = self.draw_editor(chars, flash)
        d = ImageDraw.Draw(im, 'RGBA')
        d.rounded_rectangle((32, 262, W - 32, 318), 14, fill=(16, 18, 24, 236))
        d.text((52, 290), '%d lines of python. this draws it.' % len(self.lines), font=self.f_head, fill=(235, 236, 242), anchor='lm')
        im.paste(e, (40, 330), e)
        d.rounded_rectangle((32, 1420, W - 32, 1500), 14, fill=(16, 18, 24, 236))
        d.text((52, 1442), '%s.py · %d chars · running' % (self.look, len(self.code)), font=self.f_ui,
               fill=(126, 231, 135) if (i // 15) % 2 == 0 else (80, 160, 95), anchor='lm')
        d.text((W - 160, 1442), 'beat %6.2f' % b, font=self.f_ui, fill=(140, 144, 156), anchor='rm')
        if self.credit: d.text((52, 1478), self.credit, font=self.f_credit, fill=(225, 225, 232), anchor='lm')
        return np.asarray(im.convert('RGB'))

    def plan(self):
        return dict(look=self.look, palette=self.pal_name, chars=len(self.code), lines=len(self.lines),
                    beats=[round(float(self.b[0]), 3), round(float(self.b[-1]), 3)])

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.plan()); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = self.plan()
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


Video.frame = _polish.wrap(Video.frame, 'bauhaus')
_credit.attach(Video, 'bauhaus')

if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 45.0)
    Video(song_dir, seed, t0, t1).render(out)
