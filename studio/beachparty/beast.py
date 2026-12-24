"""The shore folk of `beachparty`: one species in three sizes, made here from nothing but numbers.
What every size has: a one-piece gumdrop body with no neck, eyes set wide at the edges of the face, long paddle arms, a ribbed fan standing across the
head whose ribs glow, and the same fan, small, for a tail. tiny (a bud of 3 ribs), mid (5), giant (9, folded flat it passes for a rock).
numpy only. A body is posed by bending its spine; everything else hangs on the skin. Forward is +Y, up +Z, height of the body 1."""
import numpy as np

SKIN, EYE, MOUTH, CREST, GLOW = range(5)
KINDS = {
    'tiny': dict(prof=[(0, .30), (.22, .385), (.5, .40), (.74, .385), (1, .30)], eye=.120, eye_s=.60, eye_a=31, mouth_s=.435, mouth_w=.30, arm=.40, armr=.062, leg=.07, foot=.095, ribs=3, fan=.36, span=52, tail=.38),
    'mid':  dict(prof=[(0, .27), (.24, .345), (.5, .29), (.76, .315), (1, .25)], eye=.084, eye_s=.735, eye_a=34, mouth_s=.61, mouth_w=.33, arm=.70, armr=.052, leg=.13, foot=.095, ribs=5, fan=.33, span=66, tail=.42),
    'stout': dict(prof=[(0, .34), (.24, .425), (.5, .37), (.76, .36), (1, .27)], eye=.082, eye_s=.72, eye_a=33, mouth_s=.58, mouth_w=.36, arm=.66, armr=.060, leg=.10, foot=.11, ribs=5, fan=.30, span=74, tail=.42),
    'lean': dict(prof=[(0, .21), (.22, .275), (.5, .235), (.78, .275), (1, .21)], eye=.080, eye_s=.77, eye_a=36, mouth_s=.655, mouth_w=.34, arm=.74, armr=.043, leg=.18, foot=.085, ribs=5, fan=.37, span=58, tail=.42),
    'giant': dict(prof=[(0, .36), (.22, .43), (.45, .385), (.62, .345), (.82, .30), (1, .225)], eye=.056, eye_s=.775, eye_a=35, mouth_s=.665, mouth_w=.40, arm=.70, armr=.078, leg=.08, foot=.13, ribs=9, fan=.36, span=78, tail=.4),
}
REST = dict(z=0., side=0., fwd=0., twist=0., squash=0., hip=0., lean=.12, sway=0., gaze=(0., 0.), lid=.12, open=.35, smile=.05, armL=(.5, .1, .25), armR=(.5, .1, .25), footL=(0., 0., 0.), footR=(0., 0., 0.), fold=0.)


def smooth(x, a, b): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def grid_faces(n, m, off, wrap=False):
    """Quads of an n x m sheet of points (rows x columns); `wrap` closes the columns."""
    i, j = np.meshgrid(np.arange(n - 1), np.arange(m if wrap else m - 1), indexing='ij'); k = (j + 1) % m
    return (np.stack([i * m + j, i * m + k, (i + 1) * m + k, (i + 1) * m + j], -1).reshape(-1, 4) + off)


class Beast:
    def __init__(self, kind='mid', fine=1.0, stick=False):
        self.k = KINDS[kind]; self.kind = kind; self.fine = fine; self.stick = stick; p = np.array(self.k['prof'])
        xs = np.linspace(0, 1, 101); r = np.interp(xs, p[:, 0], p[:, 1]); r = np.convolve(np.pad(r, 12, 'edge'), np.hanning(25) / np.hanning(25).sum(), 'valid'); self.rx, self.rr = xs, r
        self.nb = int(34 * fine), int(40 * fine); u = np.linspace(.0, np.pi, self.nb[0]); self.s = (1 - np.cos(u)) / 2; self.rad = np.sin(u) ** .72 * np.interp(self.s, xs, r); self.th = np.linspace(0, 2 * np.pi, self.nb[1], endpoint=False)
        self.build(REST, first=True)

    # ---- the spine
    def spine(self, s, q):
        s = np.asarray(s, float); n = 33; g = np.linspace(0, 1, n); w = g ** 1.1; a, f = q['side'] * w, q['fwd'] * w; d = np.stack([np.sin(a), np.sin(f) * np.cos(a), np.cos(a) * np.cos(f)], -1); st = 1 - q['squash']
        P = np.concatenate([[[0, 0, 0]], np.cumsum((d[1:] + d[:-1]) / 2, 0) / (n - 1)]) * st; at = lambda v: np.stack([np.interp(s, g, v[:, c]) for c in range(3)], -1); up = unit(at(d)); tw = q['twist'] * (s - .15)
        x0 = np.stack([np.cos(tw), np.sin(tw), 0 * tw], -1); x = unit(x0 - (x0 * up).sum(-1, keepdims=True) * up); y = np.cross(up, x); base = np.array([q['hip'], 0, q['z'] + self.k['leg'] + .02]); return at(P) + base, x, y, up

    def skin(self, s, th, q, out=0.0):
        """Point on the body at height share s and angle th (90 deg = face), its outward normal and up."""
        s, th = np.broadcast_arrays(np.asarray(s, float), np.asarray(th, float)); c, x, y, up = self.spine(s, q); u = np.arccos(np.clip(1 - 2 * s, -1, 1)); r = (np.sin(u) ** .72 * np.interp(s, self.rx, self.rr))[..., None] * (1 + .55 * q['squash'])
        n = np.cos(th)[..., None] * x + np.sin(th)[..., None] * y; return c + n * (r + out), n, up

    # ---- parts
    def add(self, V, F, mat, m1=0.0, m2=0.0, rest=None):
        if self.first: self.F.append(F + self.nv); self.M.append(np.full(len(F), mat, np.int32)); self.A1.append(np.broadcast_to(np.asarray(m1, np.float32), len(V)).copy()); self.A2.append(np.broadcast_to(np.asarray(m2, np.float32), len(V)).copy()); self.R.append(V if rest is None else rest)
        elif mat == EYE: self.A1.append(np.asarray(m1, np.float32)); self.eyes.append((self.nv, len(V)))
        self.V.append(V); self.nv += len(V)

    def tube(self, C, side, rw, rt, mat=SKIN, m1=0.0, m2=0.0, seg=14):
        """A limb along points C: half width rw along `side`, half thickness rt."""
        n = len(C); T = unit(np.gradient(C, axis=0)); X = unit(side - (side * T).sum(-1, keepdims=True) * T); Y = np.cross(T, X); a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
        V = C[:, None] + np.cos(a)[None, :, None] * X[:, None] * rw[:, None, None] + np.sin(a)[None, :, None] * Y[:, None] * rt[:, None, None]; V = V.reshape(-1, 3)
        self.add(V, grid_faces(n, seg, 0, True) if self.first else None, mat, np.repeat(np.broadcast_to(m1, n), seg), np.repeat(np.broadcast_to(m2, n), seg))

    def ball(self, c, X, Y, Z, r, mat, m1=None, nu=14, nv=20, cap=None):
        u = np.linspace(0, cap or np.pi, nu); v = np.linspace(0, 2 * np.pi, nv, endpoint=False); d = np.stack([np.sin(u)[:, None] * np.cos(v), np.sin(u)[:, None] * np.sin(v), np.repeat(np.cos(u)[:, None], nv, 1)], -1).reshape(-1, 3); r = np.broadcast_to(r, 3)
        self.add(c + d[:, :1] * r[0] * X + d[:, 1:2] * r[1] * Y + d[:, 2:] * r[2] * Z, grid_faces(nu, nv, 0, True)[:, ::-1] if self.first else None, mat, 0.0 if m1 is None else m1(d)); return d

    def fan(self, root, X, up, nor, ribs, L, span, base, lean, cup=.10, thick=.018):
        """The ribbed fan. lean: 0 stands along up, pi/2 lies back along -nor."""
        nt, nr = max(ribs * 10 + 1, 21), 12; a = np.linspace(-1, 1, nt); rho = np.linspace(0, 1, nr); sp = np.radians(span); A, Rr = np.meshgrid(a, rho, indexing='ij'); fr = .5 + .5 * np.cos(A * ribs * np.pi + (0 if ribs % 2 else np.pi)); edge = .84 + .16 * fr ** .6
        ln = lean + cup * 2 * Rr; Lr = L * edge * (.97 + .03 * np.cos(A * np.pi)); out = (np.sin(A * sp))[..., None] * X + np.cos(A * sp)[..., None] * (np.cos(ln)[..., None] * up - np.sin(ln)[..., None] * nor); side = np.cos(ln)[..., None] * nor + np.sin(ln)[..., None] * up
        P = root + (A * base)[..., None] * X - ((A ** 2) * base * .55)[..., None] * up + (Rr * Lr)[..., None] * out; pl = (fr - .5) * L * .11 * np.sqrt(Rr); t = thick * (1.15 - Rr * .8) * L / .33
        m1, m2 = fr.ravel(), Rr.ravel(); F = grid_faces(nt, nr, 0) if self.first else None
        self.add((P + (pl + t)[..., None] * side).reshape(-1, 3), None if F is None else F[:, ::-1], CREST, m1, m2); self.add((P + (pl - t)[..., None] * side).reshape(-1, 3), F, CREST, m1, m2)
        if self.first:      # close the rim
            o = self.nv - 2 * nt * nr; rim = [i * nr + nr - 1 for i in range(nt)]; ring = np.array(list(range(nr)) + rim[1:] + [(nt - 1) * nr + j for j in range(nr - 2, -1, -1)]); f = np.stack([ring[:-1], ring[1:], ring[1:] + nt * nr, ring[:-1] + nt * nr], -1) + o; self.F.append(f); self.M.append(np.full(len(f), CREST, np.int32))

    # ---- all of it
    def build(self, pose, first=False):
        q = {**REST, **pose}; k = self.k; self.first = first; self.nv = 0; self.V = []; self.A1 = []; self.eyes = []
        if first: self.F, self.M, self.A2, self.R = [], [], [], []
        S, T = np.meshgrid(self.s, self.th, indexing='ij'); P, N, _ = self.skin(S, T, q); front = np.sin(T); belly = smooth(front + .25 * np.cos(np.pi * (S - .34) / .8), .55, .82) * smooth(S, .02, .10) * (1 - smooth(S, k['mouth_s'] - .19, k['mouth_s'] - .08))
        ang = np.radians(k['eye_a'] + 9); blush = sum(np.exp(-(((np.angle(np.exp(1j * (T - np.pi / 2 - z * ang)))) / .19) ** 2 + ((S - (k['eye_s'] - k['eye'] * 1.75)) / .038) ** 2)) for z in (-1, 1))
        self.add(P.reshape(-1, 3), grid_faces(*self.nb, 0, True)[:, ::-1] if first else None, SKIN, belly.ravel(), blush.ravel())
        # eyes, set wide, with lids of skin
        gx, gz = q['gaze']; re = k['eye']
        for z in (-1, 1):
            p, n, up = self.skin(k['eye_s'], np.pi / 2 - z * np.radians(k['eye_a']), q); fw = unit(n + .55 * self.spine(.7, q)[2]); X = unit(np.cross(fw, up)); U = np.cross(X, fw); c = p - n * re * .36; g = unit(fw + gx * X + gz * U + 0 * z); gl = np.array([(g * X).sum(), (g * U).sum(), (g * fw).sum()])
            self.ball(c, X, U, fw, (re, re * 1.1, re), EYE, lambda d: d @ gl, 26, 30)
            lid = q['lid']      # the cap comes down over the front from the top
            Zc = unit(U * (.62 - .24 * lid) - fw * (1 - 1.67 * lid) + z * X * .30); Yc = np.cross(Zc, X); self.ball(c, X, Yc, Zc, re * 1.09, SKIN, None, 14, 26, cap=np.pi * .52)
        # mouth: a patch lying on the skin
        nu, nw = 25, 9; u, w = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nw), indexing='ij'); sh = np.sqrt(np.clip(1 - u ** 2, 0, 1)); o = .012 + q['open'] * .10 * (1 if self.kind != 'giant' else .8); s = k['mouth_s'] + q['smile'] * u ** 2 * 1.2 - q['smile'] * .4 + (w - .75) * o * sh * .5 * (1 + .5 * (w < 0)); th = np.pi / 2 - u * k['mouth_w']
        a, n, up = self.skin(s, th, q, .004); self.add(a.reshape(-1, 3), grid_faces(nu, nw, 0)[:, ::-1] if first else None, MOUTH, w.ravel(), np.abs(u).ravel())
        # fan and tail
        p, x, y, up = self.spine(.965, q); fo = q['fold']; self.fan(p + up * (.012 - .05 * fo) - y * .03 * (1 - fo) + y * .20 * fo, x, up, y, k['ribs'], k['fan'], k['span'], .11 if self.kind != 'giant' else .15, q['lean'] + fo * 1.52, .10 + .22 * fo)
        x2 = unit(x * np.cos(q['sway']) + np.cross(up, x) * np.sin(q['sway']) * .2); pt, n, up2 = self.skin(.20, -np.pi / 2, q); xt = unit(np.cross(n, up2)); up3 = unit(up2 * .75 + n * .9 + xt * np.sin(q['sway']) * .7); self.fan(pt - n * .02, unit(xt - (xt * up3).sum() * up3), up3, unit(np.cross(up3, xt)), 3, k['fan'] * k['tail'] * 1.15, 46, .03, .0)
        # arms: (raise, forward, bend); raise 0 hangs, 1 is level, 2 is straight up
        for z, arm in ((-1, q['armL']), (1, q['armR'])):
            ra, fo_, be = arm[:3]; p, n, up = self.skin(.56 if self.kind != 'tiny' else .47, 0 if z > 0 else np.pi, q); y = self.spine(.56, q)[2]; a = ra * np.pi / 2; d = unit(np.sin(a) * n * (1 + 0 * z) - np.cos(a) * up + fo_ * y); L = k['arm']; p0 = p - n * k['armr'] * .9
            bendto = unit(up * (.8 if ra < 1.5 else .15) + y * .55 - n * (.0 if ra < 1.5 else .7)); el = p0 + d * L * .52; d2 = unit(d * (1 - be) + bendto * be); h = el + d2 * L * .55; t = np.linspace(0, 1, 18)[:, None]; C = (1 - t) ** 2 * p0 + 2 * t * (1 - t) * (el + (el - (p0 + h) / 2) * .55) + t ** 2 * h; t = t[:, 0]
            pad = smooth(t, .60, .86); end = np.sqrt(np.clip(1 - ((t - .84) / .162).clip(0, 1) ** 2, 0, 1)); r = k['armr'] * (1.35 - .5 * smooth(t, 0, .3) + .02); side = unit(np.cross(d2, y) + 1e-3) if ra > .3 else y
            self.tube(C, np.repeat(side[None], len(C), 0), (r * (1 + 1.0 * pad)) * end, r * (1 - .38 * pad) * end, SKIN, 0.0, 0.0); 
            if z > 0 and self.stick: e = C[-3]; s_ = unit(np.cross(side, d2) * .3 + d2 * .9 + side * .3); q_ = np.linspace(-.10, .34, 6)[:, None]; self.tube(e + s_ * q_, np.repeat(side[None], 6, 0), np.array([0, .018, .018, .018, .018, 0]), np.array([0, .018, .018, .018, .018, 0]), GLOW, 1.0, 0.0, 8)
        # legs: feet stay where they are put
        for z, ft in ((-1, q['footL']), (1, q['footR'])):
            rf = k['foot']; bx = np.interp(.12, self.rx, self.rr) * .62 * z; foot = np.array([bx * 1.12 + ft[0], .03 + ft[1], ft[2] + rf * .5]); hip = self.spine(.10, q)[0] + self.spine(.10, q)[1] * bx * .8; t = np.linspace(0, 1, 7)[:, None]; C = hip * (1 - t) + foot * t; w = np.full(7, rf * .80)
            self.tube(C, np.repeat(np.array([[1., 0, 0]]), 7, 0), w, w, SKIN, 0.0, 0.0, 14); self.ball(foot + [0, rf * .45, 0], np.array([1., 0, 0]), np.array([0, 1., 0]), np.array([0, 0, 1.]), (rf, rf * 1.4, rf * .55), SKIN, None, 10, 16)
        V = np.concatenate(self.V).astype(np.float32)
        if first: self.faces = np.concatenate(self.F); self.mats = np.concatenate(self.M); self.a1 = np.concatenate(self.A1); self.a2 = np.concatenate(self.A2); self.rest = V.copy(); self.a_now = self.a1.copy()
        else:
            for (o, n), a in zip(self.eyes, [x for x in self.A1]): self.a_now[o:o + n] = a
        self.now = V; return V

    def crown(self, q):
        """Where somebody on its head stands, and which way is up there."""
        p, x, y, up = self.spine(.985, {**REST, **q}); return p + y * .035 + up * .012, x, y, up


# ------------------------------------------------------------------ dances: b = beats; the low point of every step is on the beat
def tri(b): return 1 - np.abs((b % 1) * 2 - 1)
def dip(b): return .5 + .5 * np.cos(2 * np.pi * b)                 # 1 on the beat
def hop(b): x = b % 1; return 4 * x * (1 - x)                      # 0 on the beat, in the air between
def wob(b, n=2): return np.sin(np.pi * b * 2 / n)
def snap(b): x = b % 1; return np.exp(-6 * x) * 1.0 + smooth(x, .72, 1.0)      # hits on the beat


def dance(name, b, e=1.0):
    """The pose of a dance at beat b, e = how hard."""
    d, h, s = dip(b), hop(b), np.cos(np.pi * b); face = dict(open=.45 + .4 * h * e, lid=.10 + .10 * d, smile=.055, gaze=(0, .12)); c = dict(sway=.9 * s * e, lean=.10 + .20 * e * np.sin(2 * np.pi * b - 1.0), **face)
    if name == 'jump': u = .5 + .5 * h; c.update(z=.20 * h * e, squash=.13 * d * e, armL=(1.55 + .35 * u, .15, .18), armR=(1.55 + .35 * u, .15, .18), footL=(0, -.05 * h * e, .20 * h * e), footR=(0, -.05 * h * e, .20 * h * e), fwd=-.10 * h)
    elif name == 'sway': c.update(side=.34 * s * e, hip=-.07 * s * e, z=-.03 * d, squash=.05 * d, armL=(1.82, .1, .1 + .1 * s), armR=(1.82, .1, .1 - .1 * s), footL=(0, 0, .05 * max(0, s) * e), footR=(0, 0, .05 * max(0, -s) * e))
    elif name == 'pump': k = snap(b); c.update(squash=.10 * d * e, z=-.02 * d, side=-.10 * s * e, twist=.35 * s * e, armR=(1.35 + .60 * k, .25, .55 - .5 * k), armL=(.45, .2, .75), footL=(0, 0, .05 * h * (np.floor(b) % 2)), footR=(0, 0, .05 * h * (1 - np.floor(b) % 2)))
    elif name == 'twist': c.update(twist=.95 * s * e, side=.10 * np.sin(np.pi * b) * e, squash=.09 * d * e, armL=(.95, .25 + .35 * s, .55), armR=(.95, .25 - .35 * s, .55), hip=.05 * np.sin(np.pi * b))
    elif name == 'clap': k = snap(b); c.update(squash=.07 * d * e, side=.12 * s * e, armL=(1.62 + .32 * k, .22, .30 + .15 * k), armR=(1.62 + .32 * k, .22, .30 + .15 * k), hip=.04 * s)
    elif name == 'bow': c.update(fwd=.42 * d * e - .12, squash=.05 * d, armL=(.75 - .3 * d, -.4 * d + .2, .3), armR=(.75 - .3 * d, -.4 * d + .2, .3), z=-.02 * d, lean=.1 + .45 * e * np.cos(2 * np.pi * b - 1.2))
    elif name == 'swim': c.update(armL=(1.05 + .75 * s, .45, .30), armR=(1.05 - .75 * s, .45, .30), side=-.16 * s * e, twist=.30 * s * e, squash=.07 * d * e, footL=(0, .05, .07 * max(0, -s)), footR=(0, .05, .07 * max(0, s)))
    elif name == 'kick': r = np.floor(b) % 2; c.update(z=.07 * h * e, squash=.07 * d * e, side=(.13 if r else -.13) * h * e, footL=(-.10 * h * r, .20 * h * r * e, .16 * h * r * e), footR=(.10 * h * (1 - r), .20 * h * (1 - r) * e, .16 * h * (1 - r) * e), armL=(1.0 + .3 * s, .1, .4), armR=(1.0 - .3 * s, .1, .4))
    elif name == 'carry': c.update(armL=(1.88, .12, .10), armR=(1.88, .12, .10), squash=.09 * d * e, side=.05 * s, fwd=.10, gaze=(0, .6), z=.0, lean=.62)
    elif name == 'wave': u = max(0., np.cos(2 * np.pi * b / 4)) ** 2; c.update(z=.16 * u, squash=.06 * d * (1 - u), armL=(.55 + 1.35 * u, .15, .35 * (1 - u) + .05), armR=(.55 + 1.35 * u, .15, .35 * (1 - u) + .05), footL=(0, 0, .16 * u), footR=(0, 0, .16 * u), fwd=-.12 * u, open=.3 + .6 * u)
    return c


DANCES = ('jump', 'sway', 'pump', 'twist', 'clap', 'bow', 'swim', 'kick')
