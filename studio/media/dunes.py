"""A desert at noon. It breathes. On the drop whoever is asleep under it turns over, and it was a blanket all along; the caravan holds on.

Real: the blanket is 260 x 440 points kept at their distances (position based dynamics, media/sheet.c), dragged by friction over a body of fourteen
capsules that breathes and then rolls from one side to the other. The ripples are printed on the blanket, so they bunch and stretch with it."""
import ctypes, hashlib, math, os, subprocess, tempfile
import numpy as np, cv2
from .base import *

NX, NY, BX, BY = 260, 440, 7.4, 12.6; MW, MH = 592, 1008; _L = None


def lib():
    global _L
    if _L is None:
        src = os.path.join(HERE, 'sheet.c'); so = os.path.join(tempfile.gettempdir(), 'sheet-%s.so' % hashlib.md5(open(src, 'rb').read()).hexdigest()[:12])
        if not os.path.exists(so): t = '%s.%d' % (so, os.getpid()); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', src, '-o', t, '-lm'], check=True); os.replace(t, so)
        _L = ctypes.CDLL(so); _L.dune.restype = ctypes.c_float; _L.dune.argtypes = [ctypes.c_float] * 2
    return _L


def ptr(a): return a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))


def body(turn, br, knee=0.):
    """The sleeper: capsules, lying on one side (turn 0) or the other (1). br: breath, 0..1. Rests on the ground whatever the angle."""
    k = 1 - .45 * math.sin(math.pi * turn); c = []; r = 1 + .10 * br
    c += [((.15, 4.75, -.05), (.05, 4.55, .05), .88), ((0, 3.2, -.85), (0, 3.2, .85), .78), ((0, 3.0, -.40), (0, .9, -.30), .82 * r), ((0, 3.0, .40), (0, .9, .30), .82 * r), ((0, -.4, -.50), (0, -.4, .50), .84)]
    for s in (-1, 1):
        kx = (2.15 + .15 * s) * k; c += [((.1, -.5, .48 * s), (kx, -2.0, .46 * s), .56), ((kx, -2.0, .46 * s), (.55 + .3 * s, -4.3, .34 * s), .42), ((.55 + .3 * s, -4.3, .34 * s), (1.15 + .3 * s, -4.75, .3 * s), .30)]
        c += [((.1, 3.1, .95 * s), (1.2 * k, 1.9, .85 * s), .36), ((1.2 * k, 1.9, .85 * s), (1.75, 3.4 - .3 * s, .35 * s), .28)]
    a = math.pi * turn; C, S = math.cos(a), math.sin(a); f = lambda p: (p[0] * C + p[2] * S, p[1], -p[0] * S + p[2] * C); o = [(f(a_), f(b_), r_) for a_, b_, r_ in c]; lo = min(min(a_[2], b_[2]) - r_ for a_, b_, r_ in o)
    return np.array([[a_[0] - .3, a_[1] - .2, a_[2] - lo, b_[0] - .3, b_[1] - .2, b_[2] - lo, r_] for a_, b_, r_ in o], np.float32)


CAMEL = [np.array(p, np.float32) for p in ([(-.9, .95), (-.75, 1.25), (-.45, 1.3), (-.2, 1.72), (.1, 1.3), (.55, 1.22), (.8, 1.05), (1.0, 1.2), (1.12, 1.7), (1.2, 1.92), (1.55, 1.82), (1.52, 1.66), (1.3, 1.62), (1.22, 1.1), (.95, .78), (.6, .72), (-.6, .72)],)]


class Dunes(World):
    SHADER = 'dunes.glsl'; SCALE = .85; SAY = ('is the desert\nmoving?', 'shh. somebody\'s\nasleep'); INK = ('#ffffff', '#7a3a10')
    PALS = {'apricot': ('#e8955a', '#2fa3c0', '#c2401f'), 'white': ('#efd3a6', '#58b7b0', '#1c6e78'), 'rose': ('#e5805c', '#7cc7c0', '#8a1f3a')}
    def plan(self, r):
        self.pal = self.v.knob('sand', sorted(self.PALS)); L = lib(); xs, ys = np.linspace(-BX, BX, NX), np.linspace(-BY, BY, NY); X, Y = np.meshgrid(xs, ys); Z = np.array([[L.dune(x, y) for x in xs] for y in ys]) + .02; self.X0 = np.stack([X, Y, Z], -1).astype(np.float32); self.p = self.X0.copy(); self.p[1:-1, 1:-1, 2] += 4.2 * np.exp(-((X[1:-1, 1:-1] / 3.2) ** 4 + (Y[1:-1, 1:-1] / 6.4) ** 6)); self.q_ = self.p.copy()
        # a blanket is bigger than what it covers: its lengths are those of a tent over the sleeper, so it hangs in folds
        P = self.X0.copy(); P[..., 2] += 4.6 * np.exp(-((X / 3.0) ** 2 + (Y / 6.4) ** 4)); d = lambda a, b: np.linalg.norm(a - b, axis=-1); R = np.zeros((NY, NX, 4), np.float32); R[:, :-1, 0] = d(P[:, 1:], P[:, :-1]); R[:, -1, 0] = R[:, -2, 0]; R[:-1, :, 1] = d(P[1:], P[:-1]); R[-1, :, 1] = R[-2, :, 1]; R[..., 2] = np.hypot(R[..., 0], R[..., 1]); self.R = np.ascontiguousarray(R)
        self.caps = body(0, 0); self.m = np.zeros((MH, MW, 4), np.float32); self.g = np.random.default_rng(self.v.seed)
        for k in range(150): self.go(0, 0, 1)
        self.see()
    def go(self, turn, br, sub=3):
        L = lib(); new = body(turn, br); old = self.caps
        for s in range(sub):
            a, b = old + (new - old) * (s / sub), old + (new - old) * ((s + 1) / sub); C = np.concatenate([b, a[:, :6]], 1).astype(np.float32); C = np.ascontiguousarray(C); L.step(ptr(self.p), ptr(self.q_), ptr(self.R), NX, NY, ptr(C), len(C), 14, ctypes.c_float(.0042), ctypes.c_float(.965), ctypes.c_float(.45))
        self.caps = new
    def see(self):
        lib().above(ptr(self.p), NX, NY, *[ctypes.c_float(x) for x in (-BX, -BY, BX, BY)], ptr(self.m), MW, MH); m = self.m; bad = m[..., 0] < -8
        if bad.any(): m[bad, 0] = cv2.blur(np.where(bad, 0, m[..., 0]), (9, 9))[bad]
        self.up = np.ascontiguousarray(m[::-1])
    def step(self, i):
        t = i / FPS; d = t - self.v.land / FPS; b = self.beat(t); br = .5 - .5 * math.cos(b * math.pi / 2); amp = 1.5 + 3.0 * ease(t / (self.v.land / FPS)) if d < 0 else 2.6; turn = ease((d + .06) / 1.5); self.go(turn, br * amp + .5 * (d > -.4 and d < 0)); self.see()
    def cam(self, t):
        L = self.v.land / FPS; u = min(1, t / L); d = t - L; a = ease((d + .75) / 1.5); lo = np.array([-2.6 + 1.9 * u, -11.6 + 3.0 * u, 3.1 + .25 * math.sin(t * .6)]); la = np.array([1.0 - .8 * u, 1.5, 1.45]); hi = np.array([-2.0 + .16 * d, -14.4 + .25 * d, 8.6]); ha = np.array([-.35, -1.5, .75]); return lo + (hi - lo) * a, la + (ha - la) * a, 1.45 + .50 * a
    def look(self, t):
        ro, at, f = self.cam(t); P = self.PALS[self.pal]; return dict(uMap=self.up, uBox=(-BX, -BY, BX, BY), uRo=tuple(ro), uAt=tuple(at), uF=f, uSkin=lin('#a9623f'), uFeet=(-.75, -6.5, ease((t - self.v.land / FPS - .35) / 1.1), .5 + .5 * math.sin(self.beat(t) * math.pi)), uSand=lin(P[0]), uSky2=lin(P[1]), uSun=(-.66, .34, .46))
    def height(self, x, y):
        if abs(x) >= BX * .97 or abs(y) >= BY * .97: return lib().dune(x, y) + .02
        return float(self.m[min(MH - 1, int((y + BY) / (2 * BY) * MH)), min(MW - 1, int((x + BX) / (2 * BX) * MW)), 0])
    def after(self, img, i):
        """The caravan: seven camels a hand high, walking over the blanket along a line drawn on it, each with its shadow."""
        t = i / FPS; ro, at, f = self.cam(t); w = at - ro; w = w / np.linalg.norm(w); u = np.cross(w, (0, 0, 1)); u /= np.linalg.norm(u); v = np.cross(u, w); L = np.array((-.66, .34, .46)); L /= np.linalg.norm(L); img = np.ascontiguousarray(img, np.float32); col = np.array(lin(self.PALS[self.pal][2])) ** (1 / 2.2) * 255; b = self.beat(t)
        def proj(p): e = p - ro; z = e @ w; return np.stack([(e @ u) / z * f * W / 2 + W / 2, H / 2 - (e @ v) / z * f * W / 2], -1), z
        def fill(P, c, a):
            m = np.zeros((H, W), np.uint8)
            for q in P: cv2.fillPoly(m, [np.round(q * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
            x0, y0 = np.floor(np.min(np.concatenate(P), 0)).astype(int) - 2; x1, y1 = np.ceil(np.max(np.concatenate(P), 0)).astype(int) + 2; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
            if x1 > x0 and y1 > y0: k = m[y0:y1, x0:x1, None].astype(np.float32) / 255 * a; r = img[y0:y1, x0:x1]; r += (c - r) * k
        for k in range(7):
            s = .235 + .012 * b - .052 * k; gx = .16 + .70 * s + .04 * math.sin(s * 9); gy = .36 + .20 * math.sin(s * 3.2) + .02 * k * 0; jx, jy = gx * (NX - 1), gy * (NY - 1); a, c = int(jx), int(jy)
            if not (2 < a < NX - 5 and 2 < c < NY - 3): continue
            fx, fy = jx - a, jy - c; P = self.p; g = P[c, a] * (1 - fx) * (1 - fy) + P[c, a + 1] * fx * (1 - fy) + P[c + 1, a] * (1 - fx) * fy + P[c + 1, a + 1] * fx * fy; fw = P[c, a + 4] - P[c, a]; fw = fw / (np.linalg.norm(fw) + 1e-6); fw[2] *= .5; h = self.height(g[0], g[1]); g = np.array([g[0], g[1], max(g[2], h)]); e = g + (0, 0, .2) - ro; D = np.linalg.norm(e)
            if any(self.height(*(ro + e * z)[:2]) > (ro + e * z)[2] + .03 for z in np.linspace(.5, .985, 60)): continue
            sz = .20; walk = b * math.pi * 2 + k; legs = [np.array([(x - .07, .85), (x + .07, .85), (x + .05 + .22 * math.sin(walk + j * 1.7), 0), (x - .04 + .22 * math.sin(walk + j * 1.7), 0)], np.float32) for j, x in enumerate((-.62, -.42, .5, .7))]; shapes = [CAMEL[0]] + legs + [np.array([(-.42, 1.35), (.12, 1.35), (.05, 1.62), (-.2, 1.85), (-.4, 1.62)], np.float32)]
            three = [g + fw * (q[:, :1] * sz) + np.array([0, 0, 1.]) * (q[:, 1:] * sz) for q in shapes]; sh = [p - L * ((p[:, 2:] - g[2]) / L[2]) + (0, 0, .012) for p in three]; fill([proj(p)[0] for p in sh], np.array(lin('#8a5a48')) ** (1 / 2.2) * 255, .55); pr = [proj(p)[0] for p in three]; fill(pr[:-1], np.array((92, 52, 30.)), 1); fill(pr[-1:], col, 1)
        return img
