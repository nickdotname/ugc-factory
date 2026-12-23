"""Balls: spheres.c behind a few Python calls. `World` holds the balls and the still boxes and moves them; `Shot` draws a frame.

    w = World(r=.13); w.add(pos, vel, colour, pattern); w.step(frames=1/30)
    s = Shot(1080, 1920); s.set(light, boxes); img = s.draw(cam0, cam1, w0, w1)       # uint8 RGB, a shutter open from state 0 to state 1

y is up, units are free, colours are linear 0..1. A frame is SUB pictures added together, each a little later than the last and a
little shifted: that is the motion blur and the smooth edges in one."""
import ctypes, os, subprocess, tempfile
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); F32 = np.ctypeslib.ndpointer(np.float32, flags='C'); I32 = np.ctypeslib.ndpointer(np.int32, flags='C')
f, i = ctypes.c_float, ctypes.c_int
a32 = lambda v: np.ascontiguousarray(np.asarray(v, np.float32))
_L = None


def lib():
    global _L
    if _L is None:
        src = os.path.join(HERE, 'spheres.c'); so = os.path.join(tempfile.gettempdir(), 'cq-spheres-%d.so' % int(os.path.getmtime(src) * 10))
        if not os.path.exists(so): part = so + '.%d' % os.getpid(); subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', part, src, '-lm'], check=True); os.replace(part, so)
        _L = ctypes.CDLL(so)
        for name, args in dict(dem=[F32, F32, F32, F32, i, F32, i, F32, i, f, f, f, f, i, f, f, F32], size=[i, i], camera=[F32], light=[F32], boxes=[F32, F32, i, F32, f], sunmap=[F32, F32, i],
                               grid=[F32, F32, F32, i, F32, f], glass=[F32, i, F32, i, i, F32, i], out=[F32, f], paint=[F32, F32, F32, F32, I32, i, f, f, i]).items():
            getattr(_L, name).argtypes = args; getattr(_L, name).restype = None
    return _L


def srgb(h): h = h.lstrip('#'); return tuple(((int(h[k:k + 2], 16) / 255) ** 2.2) for k in (0, 2, 4))


def look(at, to, fov, W, H, roll=0.0, cy=.5):
    """A camera at `at` looking at `to`; fov is the angle across the HEIGHT, degrees; cy: where the aim sits on the page."""
    at, to = np.asarray(at, float), np.asarray(to, float); fw = to - at; fw /= np.linalg.norm(fw); up = np.array([0, 1.0, 0]) if abs(fw[1]) < .999 else np.array([0, 0, -1.0])
    r = np.cross(fw, up); r /= np.linalg.norm(r); u = np.cross(r, fw); c, s = np.cos(roll), np.sin(roll); r, u = r * c + u * s, u * c - r * s
    return np.concatenate([at, r, u, fw, [H / 2 / np.tan(np.radians(fov) / 2), W / 2, H * cy]])


class World:
    def __init__(self, r, g=25.0, k=6e4, sub=48, damp=None, mu=.35, boxes=(), tank=(0, 0, 0, 0)):
        self.r, self.g, self.k, self.sub, self.mu = r, g, k, sub, mu; self.damp = damp or .42 * np.sqrt(k); self.box = a32(boxes).reshape(-1, 6); self.tank = a32(tank); self.front = 1; self.load = 0.0
        self.p = np.zeros((0, 3), np.float32); self.v = self.p.copy(); self.w = self.p.copy(); self.q = np.zeros((0, 4), np.float32); self.c = self.p.copy(); self.pat = np.zeros(0, np.int32)

    def add(self, p, v, c, pat, rng):
        n = len(p); q = rng.standard_normal((n, 4)).astype(np.float32); q /= np.linalg.norm(q, axis=1, keepdims=True)
        self.p = np.concatenate([self.p, a32(p)]); self.v = np.concatenate([self.v, a32(v)]); self.w = np.concatenate([self.w, a32(rng.normal(0, 2, (n, 3)))]); self.q = np.concatenate([self.q, q]); self.c = np.concatenate([self.c, a32(c)])
        self.pat = np.concatenate([self.pat, np.full(n, pat, np.int32) if np.isscalar(pat) else np.asarray(pat, np.int32)])

    def step(self, sec):
        L = np.zeros(1, np.float32); lib().dem(self.p, self.v, self.w, self.q, len(self.p), self.box, len(self.box), self.tank, self.front, self.r, self.g, self.k, sec / self.sub, self.sub, self.damp, self.mu, L); self.load = float(L[0])


class Shot:
    def __init__(self, W=1080, H=1920, sub=4): self.W, self.H, self.sub = W, H, sub; self.L = lib(); self.keep = {}; self.nog = (np.zeros((1, 16), np.float32), 0, np.zeros((1, 1), np.float32), 1, 1, np.zeros((1, 16), np.float32), 0)

    def set(self, light, boxes, colours, centre, half, org, cell):
        """light: sun direction (to it), sun colour, sky low / middle / high, sky kind, its turn, fog. boxes n x 6, colours n x 4 (rgb, gloss)."""
        s = np.asarray(light[0], float); s /= np.linalg.norm(s); self.lt = a32(np.concatenate([s, *light[1:5], light[5:8]])); self.L.light(self.lt); self.keep = dict(b=a32(boxes).reshape(-1, 6), c=a32(colours).reshape(-1, 4)); self.L.boxes(self.keep['b'], self.keep['c'], len(self.keep['b']), a32(centre), half); self.org, self.cell = a32(org), cell

    def draw(self, cam, balls, glass=None, seed=0):
        """cam(u) and balls(u) for u in 0..1 through the shutter; balls gives (p, r, c, q, pat). Linear light, H x W x 3."""
        L = self.L; p, r, c, q, pat = balls(.5); n = len(p); L.sunmap(p, r, n); L.grid(p, c, r, n, self.org, self.cell); L.size(self.W, self.H); L.glass(*(glass or self.nog)); J = [(.125, -.375), (-.375, -.125), (.375, .125), (-.125, .375)] if self.sub == 4 else [(((k * .618) % 1) - .5, (k + .5) / self.sub - .5) for k in range(self.sub)]
        for k in range(self.sub):
            u = (k + .5) / self.sub; p, r, c, q, pat = balls(u); L.camera(a32(cam(u))); L.paint(p, r, c, q, pat, n, J[k][0], J[k][1], seed * 7 + k)
        o = np.empty((self.H, self.W, 3), np.float32); L.out(o, 1 / self.sub); return o


def develop(o, expo=1.0, bloom=.10, vig=.20):
    """Linear light to a picture: a soft glow on what is really bright, a curve that keeps the colours, 8 bits."""
    H, W = o.shape[:2]; o = o * expo; s = cv2.resize(np.minimum(o, 5), (W // 6, H // 6), interpolation=cv2.INTER_AREA); s = np.maximum(s - 1.0, 0); s = cv2.GaussianBlur(s, (0, 0), 3) * .6 + cv2.GaussianBlur(s, (0, 0), 14) * .4; o = o + cv2.resize(s, (W, H)) * bloom * 4
    m = np.maximum(np.maximum(o[..., 0], o[..., 1]), o[..., 2]); t = np.where(m > .55, .55 + .45 * (1 - np.exp(-(m - .55) / .75)), m); k = np.clip((m - 1.3) / 4, 0, .8)            # the brightest channel is bent, the others follow: no washed-out colours
    if vig: yy, xx = np.ogrid[-1:1:H * 1j, -1:1:W * 1j]; v = (1 - vig * np.clip(xx * xx * .6 + yy * yy * .6 - .25, 0, 1)).astype(np.float32); t = t * v
    else: v = 1
    r = (t / (m + 1e-6) * (1 - k)).astype(np.float32); o = o * r[..., None] + (t * k)[..., None].astype(np.float32)
    return _GAM[(np.clip(o, 0, 1) * 4095).astype(np.uint16)]


_x = np.linspace(0, 1, 4096) ** (1 / 2.2); _x = _x + .10 * (_x * _x * (3 - 2 * _x) - _x) * 2; _GAM = (np.clip(_x, 0, 1) * 255 + .5).astype(np.uint8)
