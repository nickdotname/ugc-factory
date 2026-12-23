"""Flowers that grow line by line (the birth-flower scenes of @ascii.terminal.dreams): the greenhouse their short programs run in.

    def plant(f):                        # in studio/coverviz/<flower>.py: every line grows one part, on its own beat
        f.stem(...); f.leaf(...); f.petal(...)

plant() is run once, before the first frame: each call notes the part, the line of the program it stands on, and the beat it
grows on. On screen that line is being typed while its part grows (page.py asks `line(i)`). Parts are real surfaces (a petal is
a sheet with a width along its length, a cup across it, a curl and a ruffled edge), drawn into a depth buffer, lit by one sun
with a shadow map, and with light coming THROUGH them, which is what makes a petal look like a petal.
y is up, x right, z away from the eye; the picture is 2 units high.
"""
import inspect, math, os, sys
import numpy as np, cv2, numba as nb
from shade import letters

CELL = (7, 12)                   # finer than the other scenes' 9 x 16: a petal's edge needs it
SUN = np.float32([-.52, .68, -.52]); SUN /= np.linalg.norm(SUN)
unit = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def ease(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)
def spring(u):
    """0 to 1, a little past, and back: how a petal comes to rest."""
    u = np.clip(u, 0, 1); return 1 - np.exp(-5 * u) * np.cos(7.5 * u) * (1 - u)


@nb.njit(cache=False, fastmath=True)
def _raster(V, T, A, Z, B, only):
    """Triangles into a depth buffer. V: screen x, y, depth; A: what to carry; B: where it lands."""
    H, W = Z.shape; m = A.shape[1]
    for t in range(T.shape[0]):
        a, b, c = T[t]; x0, y0, x1, y1, x2, y2 = V[a, 0], V[a, 1], V[b, 0], V[b, 1], V[c, 0], V[c, 1]
        q = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(q) < 1e-9: continue
        X0 = max(0, int(math.floor(min(x0, x1, x2)))); X1 = min(W - 1, int(max(x0, x1, x2)) + 1); Y0 = max(0, int(math.floor(min(y0, y1, y2)))); Y1 = min(H - 1, int(max(y0, y1, y2)) + 1)
        for y in range(Y0, Y1 + 1):
            for x in range(X0, X1 + 1):
                w1 = ((x + .5 - x0) * (y2 - y0) - (x2 - x0) * (y + .5 - y0)) / q; w2 = ((x1 - x0) * (y + .5 - y0) - (x + .5 - x0) * (y1 - y0)) / q; w0 = 1 - w1 - w2
                if w0 < -.001 or w1 < -.001 or w2 < -.001: continue
                z = w0 * V[a, 2] + w1 * V[b, 2] + w2 * V[c, 2]
                if z < Z[y, x]:
                    Z[y, x] = z
                    if not only:
                        for k in range(m): B[y, x, k] = w0 * A[a, k] + w1 * A[b, k] + w2 * A[c, k]


def sheet_tris(n, m):
    i = np.arange((n - 1) * m).reshape(n - 1, m)[:, :-1].ravel(); return np.concatenate([np.stack([i, i + 1, i + m], 1), np.stack([i + 1, i + m + 1, i + m], 1)])


def frame_of(axis, roll=0.0):
    """Two directions square to an axis."""
    a = unit(np.asarray(axis, np.float32)); h = np.float32([0, 0, 1]) if abs(a[2]) < .9 else np.float32([0, 1, 0]); r = unit(np.cross(h, a)); s = np.cross(a, r); c, q = math.cos(roll), math.sin(roll)
    return a, r * c + s * q, s * c - r * q


def curve(P, n):
    """A smooth line through a few points."""
    P = np.asarray(P, np.float32)
    if len(P) == 2: u = np.linspace(0, 1, n)[:, None]; return P[0] * (1 - u) + P[1] * u
    t = np.linspace(0, len(P) - 1, n); Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); k = np.minimum(t.astype(int), len(P) - 2); f = (t - k)[:, None]; a, b, c, d = Q[k], Q[k + 1], Q[k + 2], Q[k + 3]
    return (.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)).astype(np.float32)


def falling(P, t, seed=0):
    """Where a loose petal is t beats after it lets go, which way it looks and how it has turned: it rocks from side to side."""
    a = 1.9 * t + seed; return np.asarray(P, np.float32) + np.float32([.10 * math.sin(a) + .03 * t, -.055 * t - .030 * t * t - .02 * math.cos(2 * a), -.12]), np.float32([.7 * math.cos(a), .8, -.8 + .3 * math.sin(a)]), .8 * math.sin(a * .7) + seed


class Bed:
    """One frame's surfaces."""
    def __init__(self): self.V, self.T, self.C, self.X, self.N, self.k = [], [], [], [], [], 0

    def sheet(self, P, col, thin=.5, gloss=.2, word=0.):
        """A grid of points (n, m, 3) and its colours; thin: how much light comes through."""
        n, m = P.shape[:2]; du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); N = unit(np.cross(du, dv)); self.V.append(P.reshape(-1, 3)); self.N.append(N.reshape(-1, 3)); self.T.append(sheet_tris(n, m) + self.k)
        self.C.append(np.broadcast_to(np.asarray(col, np.float32), P.shape).reshape(-1, 3)); self.X.append(np.stack([np.broadcast_to(np.asarray(thin, np.float32), (n, m)), np.broadcast_to(np.asarray(gloss, np.float32), (n, m)), np.full((n, m), word, np.float32)], -1).reshape(-1, 3)); self.k += n * m

    def tube(self, L, r, col, m=9, thin=.1, gloss=.25, word=0.):
        """A round stem along the line L (n, 3) with radius r (a number or one per point)."""
        if len(L) < 2: return
        d = unit(np.gradient(L, axis=0)); h = np.float32([.13, .05, 1]); a = unit(np.cross(np.broadcast_to(h, d.shape), d)); b = np.cross(d, a); t = np.linspace(0, 2 * np.pi, m); r = np.broadcast_to(np.asarray(r, np.float32), len(L))[:, None, None]
        P = L[:, None] + r * (a[:, None] * np.cos(t)[None, :, None] + b[:, None] * np.sin(t)[None, :, None]); c = np.asarray(col, np.float32); c = np.broadcast_to(c, (len(L), 3))[:, None] if c.ndim < 3 else c
        self.sheet(P.astype(np.float32), np.broadcast_to(c, P.shape), thin, gloss, word)

    def ball(self, p, r, col, gloss=.6, stretch=(1, 1, 1), axis=(0, 1, 0), thin=.0):
        """An egg, longest along its axis when stretch says so."""
        a, x, z = frame_of(axis); t, f = np.meshgrid(np.linspace(0, np.pi, 9), np.linspace(0, 2 * np.pi, 12), indexing='ij')
        P = np.asarray(p, np.float32) + r * ((np.cos(t) * stretch[1])[..., None] * a + (np.sin(t) * np.cos(f) * stretch[0])[..., None] * x + (np.sin(t) * np.sin(f) * stretch[2])[..., None] * z); self.sheet(P.astype(np.float32), col, thin, gloss)


def petal(P, axis, turn, L, W, lean, curl=.4, cup=.25, tip=.5, ruffle=.0, waves=5, base=.0, twist=0.0, fat=.55, n=22, m=13, seed=0, notch=0.0):
    """The sheet of one petal. P, axis: where it grows and which way the flower looks; turn: where round the flower; L, W: length
    and half width; lean: the angle from the axis it leaves at (0 closed, 1.57 flat); curl: how much further it bends along its
    length; cup: how hollow; tip: 0 round, 1 pointed; fat: where along it is widest; notch: how deep the tip is cut.
    -> points (n, m, 3), u along (0..1), v across (-1..1)."""
    a, x, y = frame_of(axis); out = x * math.cos(turn) + y * math.sin(turn); side = np.cross(a, out); u = np.linspace(0, 1, n); v = np.linspace(-1, 1, m); th = lean + curl * (u - .15); ds = L / (n - 1)
    r = base + np.concatenate([[0], np.cumsum(np.sin(th[:-1]) * ds)]); h = np.concatenate([[0], np.cumsum(np.cos(th[:-1]) * ds)])
    e = math.log(.5) / math.log(fat); s = np.sin(np.pi * np.clip(u, 1e-4, 1) ** e); w = W * np.maximum(s, 0) ** (.62 + .5 * tip); w = np.maximum(w, W * .16 * (1 - u) ** 2); w = np.where(u > .85, w * (1 - .0 * tip), w)
    U, V = np.meshgrid(u, v, indexing='ij'); w2 = w[:, None]; k = cup * w2 * V ** 2 + ruffle * U ** 2 * np.abs(V) ** 1.5 * np.sin(waves * np.pi * U + 2.1 * seed + 1.7 * np.sign(V)) * W
    fwd = out[None] * np.cos(th)[:, None] - a[None] * np.sin(th)[:, None]                  # square to the sheet, toward the inside
    cen = np.asarray(P, np.float32) + out * r[:, None] + a * h[:, None]; across = side[None, None] * (V * w2)[..., None]
    al = (np.sin(th)[:, None] * out + np.cos(th)[:, None] * a)[:, None]; back = -notch * L * (1 - np.abs(V)) ** 1.5 * U ** 6
    tw = twist * U * V * w2; return (cen[:, None] + across - fwd[:, None] * (k + tw)[..., None] + al * back[..., None]).astype(np.float32), U, V


def cup(P, axis, r0, r1, h, flare=.3, frill=.0, waves=12, seed=0, n=14, m=49):
    """A crown: a round wall from radius r0 to r1, h high, its edge turned out and frilled. -> points, u up, angle round."""
    a, x, y = frame_of(axis); u = np.linspace(0, 1, n)[:, None]; t = np.linspace(0, 2 * np.pi, m)[None]; r = r0 + (r1 - r0) * u ** .7 + flare * h * u ** 5
    r = r * (1 + frill * u ** 3 * (np.sin(waves * t + seed) + .5 * np.sin((2 * waves + 1) * t))); z = h * (u + frill * .5 * u ** 4 * np.sin(waves * t + 1 + seed)); U = np.broadcast_to(u, r.shape)
    return (np.asarray(P, np.float32) + r[..., None] * (np.cos(t)[..., None] * x + np.sin(t)[..., None] * y) + z[..., None] * a).astype(np.float32), U, np.broadcast_to(t, r.shape)


def strap(L, w, fold=.35, face=(0, 0, -1), n=11):
    """A long leaf along the line L, w wide (a number or one per point), folded a little down its middle. -> points, v across."""
    d = unit(np.gradient(L, axis=0)); a = unit(np.cross(d, np.broadcast_to(np.float32(face), d.shape))); b = np.cross(a, d); v = np.linspace(-1, 1, n)[None, :, None]; w = np.broadcast_to(np.asarray(w, np.float32), len(L))[:, None, None]
    return (L[:, None] + a[:, None] * v * w + b[:, None] * fold * w * np.abs(v)).astype(np.float32), np.broadcast_to(v[..., 0], (len(L), n))


def heart(P, up, face, L, n=9, m=48, bend=.25, teeth=.03):
    """A heart-shaped leaf: its stalk joins at P, its tip points along `up`, its top side looks along `face`. -> points, 0 at the stalk to 1 at the edge, angle."""
    a = unit(np.asarray(up, np.float32)); f = unit(np.asarray(face, np.float32) - a * float(np.dot(face, a))); r = np.cross(a, f); t = np.linspace(0, 2 * np.pi, m)[None]; s = np.linspace(0, 1, n)[:, None]
    X = .62 * np.sin(t) ** 3; Y = -(13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)) / 17 * .55 + .30; k = L * s * (1 + teeth * np.abs(np.sin(11 * t)) * s ** 8); x, y = X * k, Y * k
    z = -bend * (y ** 2 / L) + .55 * np.abs(x) * (1 - .5 * s); return (np.asarray(P, np.float32) + x[..., None] * r + y[..., None] * a + z[..., None] * f).astype(np.float32), np.broadcast_to(s, x.shape), np.broadcast_to(t, x.shape)


def upto(L, g):
    """The first part of a line, as long as it has grown."""
    k = max(2, int(math.ceil(g * (len(L) - 1))) + 1); return L[:k]


def draw_bed(bed, R, C, room, eye=5.2, fov=2.0, look=(0, 0), k=2, warm=(1.0, .93, .80), sky=(.36, .50, .95), light=1.0, back=.75):
    """The bed, lit, over a background `room` (R*3*k, C*2*k, 3). -> (picture, depth, where the stem's word goes)."""
    H, W = R * 3 * k, C * 2 * k; aspect = (C * CELL[0]) / (R * CELL[1] * 1.0); Z = np.full((H, W), 1e9, np.float64); B = np.zeros((H, W, 9), np.float32); img = room.copy()
    if bed.k:
        V = np.concatenate(bed.V); T = np.concatenate(bed.T).astype(np.int64); A = np.concatenate([np.concatenate(bed.N), np.concatenate(bed.C), np.concatenate(bed.X)], 1).astype(np.float32)
        s = eye / (eye + V[:, 2]); S = np.stack([(.5 + (V[:, 0] - look[0]) * s / (fov * aspect)) * W, (.5 - (V[:, 1] - look[1]) * s / fov) * H, V[:, 2]], 1).astype(np.float64); _raster(S, T, A, Z, B, False)
        a, x, y = frame_of(SUN); n = 300; M = np.full((n, n), 1e9, np.float64); q = lambda P: np.stack([(P @ x / 3.2 + .5) * n, (P @ y / 3.2 + .5) * n, -(P @ a)], -1); _raster(q(V).astype(np.float64), T, A, M, B[:1, :1], True)
        on = Z < 1e8; yy, xx = np.nonzero(on); z = Z[on]; s = eye / (eye + z); P = np.stack([(xx + .5) / W * fov * aspect - fov * aspect / 2, fov / 2 - (yy + .5) / H * fov, z], -1); P[:, 0] = P[:, 0] / s + look[0]; P[:, 1] = P[:, 1] / s + look[1]
        N = unit(B[on][:, :3]); col = B[on][:, 3:6]; thin = B[on][:, 6:7]; gl = B[on][:, 7:8]; see = unit(np.float32([look[0], look[1], -eye]) - P); face = np.sign((N * see).sum(1, keepdims=True)); N = N * np.where(face == 0, 1, face)
        m = q(P + N * .012); sh = np.zeros(len(P), np.float32)
        for dx, dy in ((0, 0), (1.3, .4), (-.4, 1.3), (-1.3, -.4), (.4, -1.3)): i, j = np.clip((m[:, 1] + dy).astype(int), 0, n - 1), np.clip((m[:, 0] + dx).astype(int), 0, n - 1); sh += M[i, j] > m[:, 2] - .03
        sh = (sh / 5)[:, None]; d = (N @ SUN)[:, None]; lit = np.clip(d, 0, 1) * sh; thru = np.clip(-d, 0, 1) * thin * (.6 + .4 * sh)
        d_ = np.where(on, Z, 1.2).astype(np.float32); ao = np.clip(1 - 5.5 * np.maximum(0, d_ - cv2.GaussianBlur(d_, (0, 0), 5 * k)), .38, 1)[on][:, None]         # creases go dark
        d2 = cv2.erode(d_, np.ones((3 * k, 2 * k), np.uint8)); ink = np.clip((d_ - d2 - .035) / .05, 0, 1)[on][:, None]; ao = ao * (1 - .72 * ink)                    # and a dark line lies along the edge of whatever is in front
        up = (.5 + .5 * N[:, 1:2]); rim = np.clip(1 - np.abs((N * see).sum(1, keepdims=True)), 0, 1) ** 3; hv = unit(SUN + see); sp = np.clip((N * hv).sum(1, keepdims=True), 0, 1) ** 26 * gl * sh
        w = np.float32(warm); f = np.float32(sky); c = col * (w * (1.25 * lit + back * thru) * light + f * (.13 + .22 * up) * ao) + col ** .5 * rim * f * .30 * ao + sp * w * .7; img[on] = c * (.45 + .55 * ao)
    Z = np.where(Z < 1e8, Z + eye, np.inf); return img, Z, B[..., 8]


def project(P, eye=5.2, fov=2.0, look=(0, 0), R=80, C=154):
    """Which letter cell (row, column) a point falls in."""
    s = eye / (eye + P[2]); asp = (C * CELL[0]) / (R * CELL[1] * 1.0); return int((.5 - (P[1] - look[1]) * s / fov) * R), int((.5 + (P[0] - look[0]) * s / (fov * asp)) * C)


class Scene:
    """Everything round a flower: when it opens (the bar line where the song lifts most), its night, its light, its letters."""
    def __init__(self, s, plant, word, beats=24):
        self.s, self.word = s, word; b = s.beat; first = math.ceil(b[0] - .2); lines = [x for x in range(int(math.ceil((first + beats - 5) / 4)) * 4, int(b[-1]) - 7, 4)]
        self.full = lines[0] if lines else first + beats
        if lines and s.lift is not None: self.full = max(lines, key=lambda x: s.lift(x) - .03 * abs(x - first - beats))
        self.first = self.full - beats; self.p = Plant(s, self.first, self.full, plant)
        y, x = np.mgrid[0:s.R * 6, 0:s.C * 4].astype(np.float32); self.x, self.y = (x / (s.C * 4) - .5) * 2.25, (.5 - y / (s.R * 6)) * 2; r = np.random.default_rng(s.seed); self.flakes = r.random((90, 5)); self.r = r

    def grown(self, p, i, take=2.0): return float(ease((self.s.beat[i] - p['beat']) / take))
    def opened(self, beat, i, take=2.2): return float(spring((self.s.beat[i] - beat) / take))
    def rise(self, i, low=.30):
        """How far the whole plant still has to come up."""
        return np.float32([0, -low * (1 - ease((self.s.beat[i] - self.first + 1.5) / 9)), 0])
    def wind(self, i, k=0.0): return .030 * math.sin(.9 * i / self.s.fps + k) + .014 * math.sin(2.3 * i / self.s.fps + 2 * k)

    def letters(self, i, bed, room, exposure=1.12, heart=(0, .25), snow=0.0, dew=(), tint=(1, 1, 1), **kw):
        """The bed as letters: the stem spells the flower, light runs outward from its heart when it is open, snow and dew on top."""
        s = self.s; b = s.beat[i]; img, Z, W = draw_bed(bed, s.R, s.C, room, **kw); after = b - self.full
        if after > 0:                                                   # one wave of light through every letter, from the heart out
            d = np.hypot(self.x - heart[0], self.y - heart[1]); img = img * (1 + 1.5 * np.exp(-((d - after * .62) / .13) ** 2) * math.exp(-after / 2.2) + .35 * math.exp(-after / 1.6))[..., None]
        img = cv2.resize(img, (s.C * 2, s.R * 3), interpolation=cv2.INTER_AREA); z = cv2.resize(np.where(np.isfinite(Z), Z, 9).astype(np.float32), (s.C * 2, s.R * 3), interpolation=cv2.INTER_NEAREST); z = np.where(z > 8.5, np.inf, z)
        ch, col = letters(img, z, cell=CELL, exposure=exposure, black=.07, floor=.20); w = cv2.resize((W > .5).astype(np.float32), (s.C, s.R), interpolation=cv2.INTER_AREA) > .45
        row = (s.R - 1 - np.arange(s.R)) % len(self.word); L = np.array(list(self.word))[row][:, None]; ch = np.where(w, L, ch); col = np.where(w[..., None], np.minimum(col * 1.25 + 14, 255), col)
        if snow:
            t = i / s.fps
            for q in self.flakes[:int(90 * snow)]:
                deep = .4 + .6 * q[2]; x = (q[0] + .02 * math.sin(t * (1 + q[3]) + 6 * q[4])) % 1; y = (q[1] + t * (.035 + .055 * deep)) % 1; r, c = int(y * s.R), int(x * s.C); front = deep > .8
                if front or not np.isfinite(z[min(r * 3 + 1, s.R * 3 - 1), c * 2]): ch[r, c] = '*' if deep > .8 else '.' if deep < .6 else '+'; col[r, c] = np.float32((205, 220, 255)) * (.6 + .4 * deep)
        for k, P in enumerate(dew):                                       # a drop catches the light, and lets it go
            g = max(0.0, math.sin(1.7 * i / s.fps + 2.4 * k)) ** 6; r, c = project(P, R=s.R, C=s.C)
            if g > .15 and 1 < r < s.R - 2 and 1 < c < s.C - 2:
                ch[r, c] = '*'; col[r, c] = 255
                if g > .6:
                    for dr, dc, l in ((0, 1, '-'), (0, -1, '-'), (1, 0, '|'), (-1, 0, '|')): ch[r + dr, c + dc] = l; col[r + dr, c + dc] = (190, 225, 255)
        return ch, col


class Plant:
    """The parts plant() asks for, each on its beat."""
    def __init__(self, s, first, full, prog):
        src = inspect.getsource(sys.modules[prog.__module__]).split('\n'); k = next(j for j, l in enumerate(src) if l.startswith('# ---')) + 2      # the panel's first line
        self.s, self.first, self.full, self.parts, self.start = s, first, full, [], k; prog(self)
        for p in self.parts: p['beat'] = first + p['beat']

    def __getattr__(self, kind):
        if kind.startswith('_'): raise AttributeError(kind)
        def put(at, *a, **kw): self.parts.append(dict(kind=kind, beat=at, a=a, kw=kw, line=sys._getframe(1).f_lineno - self.start))
        return put

    def running(self, b):
        """(the line being typed at beat b, how far it is typed)."""
        q = [p for p in self.parts if p['beat'] <= b]; p = max(q, key=lambda p: (p['beat'], p['line'])) if q else self.parts[0]; nxt = min([x['beat'] for x in self.parts if x['beat'] > p['beat']] or [p['beat'] + 1])
        return p['line'], float(np.clip((b - p['beat']) / max(.25, min(1.0, nxt - p['beat']) * .7), 0, 1))
