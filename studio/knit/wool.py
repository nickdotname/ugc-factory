"""The knitting machine: wool, felt and thread as real 3D, drawn in OpenGL on the CPU (moderngl, Mesa llvmpipe: no GPU, no display).

  lathe, tube, ball, sheet, pillow, rope     meshes whose uv counts stitches, so every part is knitted at the same gauge
  Stage.wall / Stage.draw / Stage.shoot      queue things for a frame, then light them -> 1920x1080x3 uint8, BGR
Materials (kind): KNIT stockinette, FELT, SATIN embroidery, YARN plied rope, HARD buttons and needles, GLOW flat light.
A knitted or felted thing is drawn once solid and then as thin shells of loose hairs: that is the fuzz on every edge.
`front` splits the picture: what is past it has been unravelled, stitch by stitch, and the next scene is knitted there."""
import math, os
import numpy as np, cv2

W, H = 1080, 1920
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts', 'BagelFatOne-Regular.ttf')
KNIT, FELT, SATIN, YARN, HARD, GLOW = range(6)
G = 13.                                                                                                              # stitches to a unit


def lin(c):
    if not isinstance(c, str): return tuple(c)
    return tuple((int(c[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))


# ---- matrices --------------------------------------------------------------------------------------------------------------------
def T(x, y=0, z=0): m = np.eye(4); m[:3, 3] = (x, y, z); return m
def S(x, y=None, z=None): return np.diag([x, x if y is None else y, x if z is None else z, 1.])
def R(ax=0, ay=0, az=0):
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az); m = np.eye(4)
    m[:3, :3] = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]); return m
def unit(v): v = np.asarray(v, float); return v / max(1e-9, np.linalg.norm(v))
def aim(y, z=(0, 0, 1)):
    y = unit(y); x = np.cross(y, z); x = unit(x if np.linalg.norm(x) > 1e-6 else np.cross(y, (1, 0, 0.01))); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = x, y, np.cross(x, y); return m


class Cam:
    def __init__(self, eye, at, fov=34, roll=0., near=.15, far=70.):
        self.eye, self.at, self.fov = np.array(eye, float), np.array(at, float), math.radians(fov); f = unit(self.at - self.eye)
        r = unit(np.cross(f, (0, 1, 0))); u = np.cross(r, f); c, s = math.cos(roll), math.sin(roll); r, u = c * r + s * u, c * u - s * r
        self.r, self.u, self.f = r, u, f; v = np.eye(4); v[0, :3], v[1, :3], v[2, :3] = r, u, -f; v[:3, 3] = -v[:3, :3] @ self.eye; self.view = v
        k = 1 / math.tan(self.fov / 2); p = np.zeros((4, 4)); p[0, 0], p[1, 1], p[2, 2], p[2, 3], p[3, 2] = k * H / W, k, -(far + near) / (far - near), -2 * far * near / (far - near), -1; self.vp = p @ v
    def px(self, d): return 2 * d * math.tan(self.fov / 2) / H
    def at_px(self, x, y, d): k = self.px(d); return self.eye + self.f * d + self.r * (x - W / 2) * k + self.u * (H / 2 - y) * k
    def face(self): m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = self.r, self.u, -self.f; return m
    def to_px(self, p): q = self.vp @ np.append(np.asarray(p, float), 1); return (W / 2 * (1 + q[0] / q[3]), H / 2 * (1 - q[1] / q[3]))


# ---- meshes: a vertex is 11 floats: place 3, normal 3, uv 2 (stitches), colour 3 (linear) -------------------------------------------
def _pack(P, N, uv, col):
    O = np.zeros((len(P), 11), np.float32); O[:, :3] = P; O[:, 3:6] = N; O[:, 6:8] = uv; O[:, 8:] = col if isinstance(col, np.ndarray) else lin(col); return O
def _grid(a, b):
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); q = np.stack([i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j], 1); return np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]).astype(np.int32)


def surf(P, uv, col='#ffffff'):
    """A sheet of points (a x b x 3), its uv (a x b x 2), colour one or a x b x 3."""
    a, b = P.shape[:2]; du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1); N = np.cross(dv, du); N /= np.linalg.norm(N, axis=-1)[..., None] + 1e-9; c = col.reshape(-1, 3) if isinstance(col, np.ndarray) and col.ndim == 3 else col
    return _pack(P.reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2), c), _grid(a, b)


def lathe(prof, col='#ffffff', n=48, gauge=G, sx=1., sz=1.):
    """[(radius, y[, colour])...] from the foot up, turned round y (sx, sz flatten it)."""
    pr = np.array([(max(p[0], 1e-3), p[1]) for p in prof], float); c = np.array([lin(p[2]) if len(p) > 2 else lin(col) for p in prof]); a = np.linspace(0, 2 * np.pi, n + 1) + np.pi; ca, sa = np.sin(a), np.cos(a)
    P = np.stack([np.outer(pr[:, 0], ca) * sx, np.repeat(pr[:, 1:], n + 1, 1), np.outer(pr[:, 0], sa) * sz], -1); d = np.gradient(pr, axis=0); nr, ny = d[:, 1], -d[:, 0]; l = np.hypot(nr, ny) + 1e-9
    N = np.stack([np.outer(nr / l, ca) / sx, np.repeat((ny / l)[:, None], n + 1, 1), np.outer(nr / l, sa) / sz], -1); N /= np.linalg.norm(N, axis=-1)[..., None]; s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pr, axis=0).T))]) * gauge * 1.15
    cols = round(2 * np.pi * pr[:, 0].max() * gauge * (sx + sz) / 2); uv = np.stack(np.broadcast_arrays((a - np.pi)[None] / (2 * np.pi) * cols, s[:, None]), -1); return _pack(P.reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2), np.repeat(c, n + 1, 0)), _grid(len(pr), n + 1)


_C = {}
def ball(r=1., col='#ffffff', sx=1., sy=1., sz=1., gauge=G, n=40, m=26):
    k = ('ball', r, col, sx, sy, sz, gauge, n, m)
    if k not in _C: a = np.linspace(-np.pi / 2, np.pi / 2, m); _C[k] = lathe([(r * math.cos(x), r * sy * math.sin(x)) for x in a], col, n, gauge, sx, sz)
    return _C[k]


def _frames(p):
    d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; u = np.cross(d[0], (0, 0, 1.)); u = u if np.linalg.norm(u) > .2 else np.cross(d[0], (1., 0, 0)); U = []
    for q in d: u = u - q * (u @ q); u = u / (np.linalg.norm(u) + 1e-9); U.append(u)
    U = np.array(U); return d, U, np.cross(d, U)


def tube(pts, r, col='#ffffff', n=16, gauge=G, ply=0, caps=True, twist=1.05):
    """A knitted tube (ply 0: uv round and along in stitches) or a rope of `ply` strands (the strands are in the shape)."""
    p = np.asarray(pts, float)
    if ply:
        q = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); k = max(8, int(q[-1] / (.36 * float(np.max(r))))); u = np.linspace(0, q[-1], k); r = r if np.isscalar(r) else np.interp(u, q, np.asarray(r, float)); p = np.stack([np.interp(u, q, p[:, i]) for i in range(3)], 1)
    m = len(p); r = np.full(m, float(r)) if np.isscalar(r) else np.asarray(r, float); c = np.tile(lin(col), (m, 1)) if isinstance(col, str) else np.array([lin(x) for x in col]); d, U, V = _frames(p)
    if caps: k = np.array([(-.99, .12), (-.8, .6), (-.4, .92)]); p = np.concatenate([p[0] + d[0] * r[0] * k[:, :1], p, p[-1] - d[-1] * r[-1] * k[::-1, :1]]); r = np.concatenate([r[0] * k[:, 1], r, r[-1] * k[::-1, 1]]); q = lambda x: np.concatenate([x[:1]] * 3 + [x] + [x[-1:]] * 3); c, d, U, V = q(c), q(d), q(U), q(V)
    a = np.linspace(0, 2 * np.pi, n + 1); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); rm = float(r.max()); N = U[:, None] * np.cos(a)[None, :, None] + V[:, None] * np.sin(a)[None, :, None]; rr = np.repeat(r[:, None], n + 1, 1)
    if ply: rr = rr * (1 + .17 * np.cos(ply * (a[None] - s[:, None] / rm / twist)))
    P = p[:, None] + N * rr[..., None]; cols = max(5, round(2 * np.pi * rm * gauge)); uv = np.stack(np.broadcast_arrays(a[None] / (2 * np.pi) * (1 if ply else cols), s[:, None] * (1 / rm if ply else gauge * 1.15)), -1)
    Q = np.stack([P, ], 0)[0]; du, dv = np.gradient(Q, axis=0), np.gradient(Q, axis=1); dv[:, 0] = dv[:, -1] = Q[:, 1] - Q[:, -2]; N2 = np.cross(du, dv); l = np.linalg.norm(N2, axis=-1)[..., None]; N2 = np.where(l > 1e-9, N2 / (l + 1e-12), N); N2 *= np.sign((N2 * N).sum(-1).mean()) or 1
    return _pack(P.reshape(-1, 3), N2.reshape(-1, 3), uv.reshape(-1, 2), np.repeat(c, n + 1, 0)), _grid(len(p), n + 1)


def bez(pts, n=14):
    """A smooth line through the points (Catmull-Rom)."""
    p = np.asarray(pts, float); p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); o = []
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, n, endpoint=False)[:, None]; a, b, c, d = p[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(o + [p[-2:-1]])


def _relief(a, cap, ox, oy, puff, edge, back, col, uvk, step, soft=1.2):
    """A picture of a shape (>.5 inside) -> a stuffed cushion with a clean rim."""
    d = cv2.distanceTransform((a > 127).astype(np.uint8), 2, 5) - cv2.distanceTransform((a <= 127).astype(np.uint8), 2, 5); d = cv2.GaussianBlur(d.astype(np.float32), (0, 0), soft); gy, gx = np.gradient(d); h, w = a.shape; ys, xs = np.arange(0, h, step), np.arange(0, w, step); X, Y = np.meshgrid(xs.astype(np.float32), ys.astype(np.float32))
    sm = lambda f, x, y: cv2.remap(f, x.astype(np.float32), y.astype(np.float32), cv2.INTER_LINEAR); D = sm(d, X, Y); near = (D < 0) & (D > -step * 1.6)
    for _ in range(3): Dx, a1, b1 = sm(d, X, Y), sm(gx, X, Y), sm(gy, X, Y); l = a1 * a1 + b1 * b1 + 1e-4; X = np.where(near, X - np.clip(Dx * a1 / l, -step, step), X).astype(np.float32); Y = np.where(near, Y - np.clip(Dx * b1 / l, -step, step), Y).astype(np.float32)
    ok = (D >= 0) | near; I = -np.ones(D.shape, int); I[ok] = np.arange(ok.sum()); q = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); q = q[(q >= 0).all(1)]; F = np.concatenate([q[:, [0, 2, 1]], q[:, [0, 3, 2]]]); x, y = X[ok], Y[ok]; dd = np.maximum(sm(d, x[None], y[None])[0], 0) / cap
    fm = np.clip(np.maximum(d, 0) / cap / edge, 0, 1); Z = (puff * np.sqrt(np.maximum(0, 1 - (1 - fm) ** 2))).astype(np.float32); Zb = cv2.GaussianBlur(Z, (0, 0), max(1.5, .035 * cap)); wm = np.clip((d / cap - .02) / .07, 0, 1); wm = wm * wm * (3 - 2 * wm); Zf = (Z * (1 - wm) + Zb * wm).astype(np.float32); zy, zx = np.gradient(Zf * cap)
    z = np.where(dd > 1e-4, sm(Zf, x[None], y[None])[0], 0); rim = np.clip(1 - dd / .03, 0, 1); nx, ny = sm(gx, x[None], y[None])[0], sm(gy, x[None], y[None])[0]; l = np.hypot(nx, ny) + 1e-6; N = np.stack([-sm(zx.astype(np.float32), x[None], y[None])[0], sm(zy.astype(np.float32), x[None], y[None])[0], np.ones_like(z)], 1); N /= np.linalg.norm(N, axis=1)[:, None]; N = N * (1 - rim)[:, None] + np.stack([-nx / l, ny / l, np.full_like(z, .35)], 1) * rim[:, None]; N /= np.linalg.norm(N, axis=1)[:, None]
    P = np.stack([(x - ox) / cap, (oy - y) / cap, z], 1); uv = P[:, :2] * uvk; A = _pack(P, N, uv, col); B = A.copy(); B[:, 2] = -z * back; B[:, 5] *= -1; return np.concatenate([A, B]), np.concatenate([F, F[:, ::-1] + len(A)]).astype(np.int32)


def _font(size=200):
    from PIL import ImageFont
    if 'font' not in _C: _C['font'] = ImageFont.truetype(FONT, size); _C['cap'] = -_C['font'].getbbox('H', anchor='ls')[1]
    return _C['font'], float(_C['cap'])
def advance(ch): f, cap = _font(); return f.getlength(ch) / cap


def glyph(ch, grow=0., puff=.13, edge=.17, col='#ffffff', uvk=G, back=1., step=4):
    """A letter one capital tall, its foot on y=0, centred on x."""
    k = ('g', ch, grow, puff, edge, col, uvk, back, step)
    if k in _C: return _C[k]
    from PIL import Image, ImageDraw
    f, cap = _font(); pad = int(60 + grow * cap); w = int(f.getlength(ch)) + 2 * pad; im = Image.new('L', (w, int(cap * 1.6) + 2 * pad)); oy = pad + cap * 1.12; ImageDraw.Draw(im).text((pad, oy), ch, font=f, fill=255, anchor='ls', stroke_width=int(grow * cap), stroke_fill=255)
    _C[k] = _relief(np.asarray(im), cap, w / 2, oy, puff, edge, back, col, uvk, step); return _C[k]


def pillow(poly, puff=.06, edge=.08, col='#ffffff', back=.5, uvk=G, res=190, key=None, holes=(), step=5):
    """Any outline (list of points, or several) as felt or a cushion."""
    if key and ('p', key) in _C: return _C['p', key]
    ps = [np.asarray(q, float) for q in (poly if isinstance(poly[0][0], (list, tuple, np.ndarray)) else [poly])]; al = np.concatenate(ps); lo, hi = al.min(0) - .15, al.max(0) + .15; cap = min(res, 1400 / max(hi - lo)); a = np.zeros((int((hi[1] - lo[1]) * cap), int((hi[0] - lo[0]) * cap)), np.uint8); f = lambda q: np.round(np.stack([(q[:, 0] - lo[0]) * cap, (hi[1] - q[:, 1]) * cap], 1) * 16).astype(np.int32)
    for q in ps: cv2.fillPoly(a, [f(q)], 255, cv2.LINE_AA, 4)
    for q in holes: cv2.fillPoly(a, [f(np.asarray(q, float))], 0, cv2.LINE_AA, 4)
    m = _relief(a, cap, -lo[0] * cap, hi[1] * cap, puff, edge, back, col, uvk, step)
    if key: _C['p', key] = m
    return m
def oval(cx, cy, rx, ry, n=40, a0=0, a1=360): a = np.radians(np.linspace(a0, a1, n)); return np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)
def star(r, k=5, inner=.5, turn=90): a = np.radians(turn + np.arange(2 * k) * 180 / k); q = np.where(np.arange(2 * k) % 2, inner * r, r); return np.stack([q * np.cos(a), q * np.sin(a)], 1)


def merge(parts):
    V, I, k = [], [], 0
    for (v, i), m in parts:
        v = v.copy(); nm = np.linalg.inv(m[:3, :3]).T; v[:, :3] = v[:, :3] @ m[:3, :3].T + m[:3, 3]; q = v[:, 3:6] @ nm.T; v[:, 3:6] = q / (np.linalg.norm(q, axis=1)[:, None] + 1e-9); V.append(v); I.append(i + k); k += len(v)
    return np.concatenate(V), np.concatenate(I)
def tint(m, col): v = m[0].copy(); v[:, 8:] = lin(col); return v, m[1]


def hairs(m, per=900., ln=.075, seed=0, most=14000):
    """Loose fibres standing off a mesh: thin curls as line pieces (the same 11 floats a point)."""
    v, f = m; rg = np.random.default_rng(seed + len(v)); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; ar = np.linalg.norm(np.cross(b[:, :3] - a[:, :3], c[:, :3] - a[:, :3]), axis=1) / 2; tot = float(ar.sum()); n = int(min(most, tot * per))
    if n < 4: return None
    k = np.minimum(np.searchsorted(np.cumsum(ar), rg.random(n) * tot), len(f) - 1); u, w = rg.random((2, n, 1)); q = u + w > 1; u, w = np.where(q, 1 - u, u), np.where(q, 1 - w, w); o = (a[k] * (1 - u - w) + b[k] * u + c[k] * w).astype(np.float32); N = o[:, 3:6]; N = N / (np.linalg.norm(N, axis=1)[:, None] + 1e-9)
    t = rg.normal(size=(n, 3)); t -= N * (t * N).sum(1)[:, None]; t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; bt = np.cross(N, t); L = ln * rg.uniform(.45, 1.35, (n, 1)); up = rg.uniform(.15, .75, (n, 1)); cu = rg.normal(0, .8, (n, 1)); P = []
    for s in np.linspace(0, 1, 5): P.append(o[:, :3] + L * (t * s + bt * cu * s * s * .6 + N * up * np.sin(s * 2.5)))
    O = np.repeat(np.stack(P[:-1] + P[1:], 1).reshape(n, 2, 4, 3).transpose(0, 2, 1, 3).reshape(-1, 3), 1, 0); V = np.repeat(o, 8, 0); V[:, :3] = O; V[:, 3:6] = np.repeat(N, 8, 0); V[:, 8:] *= np.repeat(rg.uniform(.8, 1.25, (n, 1)), 8, 0).astype(np.float32); return V


# ---- the textures ------------------------------------------------------------------------------------------------------------------
def _stitches(n=8, s=96):
    """n x n stockinette stitches that tile: slope xy, height, strand shade. Two slanting plied legs a stitch, each tucked under the next row."""
    rg = np.random.default_rng(4); N = n * s; Hh = np.full((N, N), -1., np.float32); Sh = np.zeros((N, N), np.float32); jit = rg.normal(0, 1, (n, n, 2, 4)); pad = s
    yy, xx = np.mgrid[-pad:s + pad, -pad:s + pad].astype(np.float32) / s
    for r in range(n):
        for c in range(n):
            for g in (0, 1):
                j = jit[r, c, g]; sg = -1 if g == 0 else 1; cx, cy = .5 + sg * .245 + .012 * j[0], .5 + .02 * j[1]; a = math.radians(27 + 2.5 * j[2]) * sg; x, y = xx - cx, yy - cy; u = x * math.cos(a) - y * math.sin(a); v = x * math.sin(a) + y * math.cos(a); u = u + sg * .10 * v * v; L, B = .73, .255 * (1 + .05 * j[3]); q = 1 - (np.abs(v) / L) ** 2.6 - (u / B) ** 2
                h = np.sqrt(np.maximum(q, 0)); ph = (v * 3.1 + sg * u * 3.3 / B * .30 + .1 * j[0]) * 2 * np.pi; ply = np.abs(np.cos(ph / 2)); fib = np.cos(ph * 5 + 2 * np.sin(v * 9 + j[1])) ; hh = h * (.72 + .20 * ply + .025 * fib) - v * .16; hh = np.where(q > 0, hh, -1); sh = (.62 + .38 * ply) * (.93 + .07 * fib) * (1 + .05 * j[2])
                iy = (np.arange(-pad, s + pad) + r * s) % N; ix = (np.arange(-pad, s + pad) + c * s) % N; k = np.ix_(iy, ix); old = Hh[k]; m = hh > old; Hh[k] = np.where(m, hh, old); Sh[k] = np.where(m, sh, Sh[k])
    Hh = np.maximum(Hh, -.25); b = cv2.GaussianBlur(np.tile(Hh, (3, 3)), (0, 0), 1.3)[N:2 * N, N:2 * N]; gx = (np.roll(b, -1, 1) - np.roll(b, 1, 1)) * s / 2; gy = (np.roll(b, -1, 0) - np.roll(b, 1, 0)) * s / 2; k = .16
    return np.clip(np.stack([.5 - gx * k * .5, .5 - gy * k * .5, (Hh + .25) / 1.25, Sh * .9], -1) * 255, 0, 255).astype(np.uint8)


def _hairs(N=1024, n=5200, ln=(26, 90), wid=1, curl=.07, seed=2):
    """Loose curly fibres, tiling."""
    rg = np.random.default_rng(seed); a = np.zeros((N * 2, N * 2), np.uint8)
    for _ in range(n):
        x, y = rg.uniform(N * .5, N * 1.5, 2); th = rg.uniform(0, 6.283); k = rg.normal(0, curl); L = int(rg.uniform(*ln) / 3); p = []
        for _ in range(L): p.append((x, y)); th += k + rg.normal(0, .05); x += 3 * math.cos(th); y += 3 * math.sin(th)
        cv2.polylines(a, [np.round(np.array(p) * 16).astype(np.int32)], False, int(rg.integers(90, 255)), wid, cv2.LINE_AA, 4)
    h = N // 2; o = np.zeros((N, N), np.uint8)
    for i in range(3):
        for j in range(3): q = np.zeros((N, N), np.uint8); y0, x0 = i * N - h, j * N - h; s = a[max(0, y0):y0 + N, max(0, x0):x0 + N]; q[max(0, -y0):max(0, -y0) + s.shape[0], max(0, -x0):max(0, -x0) + s.shape[1]] = s; o = np.maximum(o, q)
    return o


# ---- the GL side -------------------------------------------------------------------------------------------------------------------
_JAG = """
uniform vec4 uCut; uniform float uCutK; uniform vec2 uRes;              // the front: x mode (0 off, 1 keep behind, 2 keep ahead, 3/4 round a point), yzw line n and d, in screen units (y up, 0..1.78)
float h21(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
bool gone(vec2 uv){ if (uCut.x < .5) return false; vec2 s = gl_FragCoord.xy / uRes.x; float j = (h21(floor(uv * .5)) - .5) * uCutK; float d = uCut.x < 2.5 ? dot(s, uCut.yz) - uCut.w : length(s - uCut.yz) - uCut.w; d += j; return (uCut.x < 1.5 || (uCut.x > 2.5 && uCut.x < 3.5)) ? d > 0. : d < 0.; }
"""
_VS = """#version 330
in vec3 p; in vec3 n; in vec2 t; in vec3 c; %s uniform mat4 uM, uVP; uniform mat3 uNM; uniform float uShell; out vec3 P, N, C; out vec2 uv;
void main(){ %s N = normalize(uNM * n); vec4 w = uM * vec4(q, 1.); P = w.xyz; uv = t; gl_Position = uVP * w; }"""
_V1 = _VS % ('', 'vec3 q = p; C = c;')
_V2 = _VS % ('in vec4 ip; in vec4 ic;', 'float a = ic.w; mat2 r = mat2(cos(a), sin(a), -sin(a), cos(a)); vec3 q = p * ip.w; q.xy = r * q.xy; q += ip.xyz; C = c * ic.rgb;')
_REV = "uniform vec4 uRev; bool unsewn(vec3 q){ return dot(q.xy, uRev.xy) > uRev.z + .02 * sin(q.y * 90.); }"
_FD = "#version 330\nin vec2 uv; in vec3 P, N, C;" + _JAG + "uniform vec4 uBite[4]; uniform vec4 uRev; void main(){ if (gone(uv)) discard; for (int i = 0; i < 4; i++) if (uBite[i].w > 0. && distance(P, uBite[i].xyz) < uBite[i].w) discard; if (uRev.w > 0. && dot(P.xyz, uRev.xyz) > uRev.w - 100.) discard; }"
_FG = "#version 330\nin vec2 uv; in vec3 P, N, C; uniform vec3 uEye, uFwd; uniform vec4 uBite[4]; uniform vec4 uRev; out vec4 o;" + _JAG + "void main(){ if (gone(uv)) discard; for (int i = 0; i < 4; i++) if (uBite[i].w > 0. && distance(P, uBite[i].xyz) < uBite[i].w) discard; if (uRev.w > 0. && dot(P.xyz, uRev.xyz) > uRev.w - 100.) discard; o = vec4(normalize(N), dot(P - uEye, uFwd)); }"
_QV = "#version 330\nin vec2 p; out vec2 uv; void main(){ uv = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }"
_AO = """#version 330
in vec2 uv; uniform sampler2D uG; uniform mat3 uV; uniform vec2 uT; uniform float uR; out vec4 o;
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
void main(){ vec4 g = texture(uG, uv); if (g.w > 50.) { o = vec4(1., g.w, 0., 1.); return; } vec3 n = uV * g.xyz; vec3 p = vec3((uv * 2. - 1.) * uT * g.w, -g.w); float a = 0., r0 = ign(gl_FragCoord.xy) * 6.2832;
  for (int i = 0; i < 12; i++) { float t = (float(i) + .5) / 12., an = r0 + float(i) * 2.39996; vec2 d = vec2(cos(an), sin(an)) * sqrt(t) * uR; vec2 u = uv + d / uT / g.w * .5; float z = texture(uG, u).w; vec3 s = vec3((u * 2. - 1.) * uT * z, -z) - p; float l = length(s); a += max(0., dot(n, s / max(l, 1e-4)) - .12) * smoothstep(uR * 1.8, uR * .4, l); }
  o = vec4(clamp(1. - a / 12. * 2.7, 0., 1.), g.w, 0., 1.); }"""
_BL = """#version 330
in vec2 uv; uniform sampler2D uA; uniform vec2 uD; out vec4 o;
void main(){ vec2 c = texture(uA, uv).xy; float s = 0., w = 0.; for (int i = -4; i <= 4; i++) { vec2 b = texture(uA, uv + uD * float(i)).xy; float k = exp(-float(i * i) / 9.) * exp(-abs(b.y - c.y) * 9.); s += b.x * k; w += k; } o = vec4(s / w, c.y, 0., 1.); }"""
_FS = """#version 330
in vec3 P, N, C; in vec2 uv; out vec4 o;
uniform sampler2D uSt, uHair, uPat, uA; uniform sampler2DShadow uSh; uniform mat4 uLVP; uniform vec3 uEye, uL, uLc, uSky, uGnd, uRim, uRimC, uTint; uniform vec4 uP[4]; uniform vec3 uPc[4]; uniform vec4 uPatM; uniform vec4 uBite[4], uRev;
uniform float uGlow, uSoft, uShell, uSeed, uFlat; uniform int uKind;
""" + _JAG + """
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
void main(){
  if (gone(uv)) discard; for (int i = 0; i < 4; i++) if (uBite[i].w > 0. && distance(P, uBite[i].xyz) < uBite[i].w) discard; if (uRev.w > 0. && dot(P.xyz, uRev.xyz) > uRev.w - 100.) discard;
  vec3 v = normalize(uEye - P), n = normalize(N); if (dot(n, v) < 0.) n = -n; vec3 al = C * uTint; float ao = texture(uA, gl_FragCoord.xy / uRes).x, alpha = 1., gl = 0., ani = 0.; vec3 tg = vec3(1., 0., 0.);
  vec3 d1 = dFdx(P), d2 = dFdy(P); vec2 u1 = dFdx(uv), u2 = dFdy(uv); float dt = u1.x * u2.y - u1.y * u2.x; float sg = dt < 0. ? -1. : 1.; vec3 X = normalize((d1 * u2.y - d2 * u1.y) * sg + 1e-9), Y = normalize((d2 * u1.x - d1 * u2.x) * sg + 1e-9);
  float cav = 1.;
  if (uKind == 0) {
    vec2 id = vec2(floor(uv.x), floor(uv.y - (abs(fract(uv.x) - .5) - .245) * 1.75)); if (uPatM.x > 0.) { vec4 q = texture(uPat, (id + .5) / uPatM.xy + uPatM.zw); al = mix(al, q.rgb * uTint, q.a); }
    vec4 s = texture(uSt, uv / 8.); vec2 g = (s.xy * 2. - 1.) * 1.5; float fade = 1. - smoothstep(.3, .9, max(length(u1), length(u2))); g *= fade; if (uShell < .0001) n = normalize(n + X * g.x + Y * g.y); cav = mix(.62, smoothstep(.08, .62, s.z) * .85 + .15, fade); al *= mix(.85, s.w * 1.12, fade) * (.93 + .14 * h21(id + 3.)); al = mix(al * al * 1.2, al, .35 + .65 * cav); }
  if (uKind == 1) { vec2 q = uv * .055 + uSeed; float a = texture(uHair, q).r, b = texture(uHair, q.yx * 1.7 + .31).r; float e = 1.5 / 1024.; float ax = texture(uHair, q + vec2(e, 0.)).r - a, ay = texture(uHair, q + vec2(0., e)).r - a; if (uShell < .0001) n = normalize(n - (X * ax + Y * ay) * .55); al *= .80 + .22 * a + .16 * b; }
  if (uKind == 2) { float c = uv.y + .30 * uv.x, w = 7.; float f = fract(c * w) - .5, id = floor(c * w); vec3 across = normalize(Y + .30 * X); n = normalize(n + across * f * 1.25); tg = normalize(X - .30 * Y); tg = normalize(tg - n * dot(tg, n)); ani = 1.; cav = 1. - 2.6 * f * f * .8; al *= (.92 + .16 * h21(vec2(id, 1.))) * (.94 + .06 * sin(uv.x * 22. + id * 2.4)); }
  if (uKind == 3) { float ph = uv.y * 5.5 + uv.x * 6.2832 * 2.; float f = sin(ph * 3.); cav = .86 + .14 * f; al *= .92 + .10 * sin(ph * 11.); n = normalize(n + Y * cos(ph * 3.) * .13); }
  if (uKind == 4) { gl = .75; float g = texture(uHair, uv * vec2(.004, .05)).r; al *= .93 + .1 * g; }
  if (uKind == 5) { o = vec4(al * (1. + uGlow), 1.); return; }
  vec4 lp = uLVP * vec4(P + n * .03, 1.); vec3 s = lp.xyz / lp.w * .5 + .5; float sh = 0., a0 = ign(gl_FragCoord.xy) * 6.2832;
  const int NS = 8; for (int i = 0; i < NS; i++) { float r = sqrt((float(i) + .5) / float(NS)) * uSoft, a = a0 + float(i) * 2.39996; sh += texture(uSh, vec3(s.xy + r * vec2(cos(a), sin(a)), s.z - .0016)); } sh /= float(NS);
  if (s.x < 0. || s.x > 1. || s.y < 0. || s.y > 1.) sh = 1.;
  float nl = dot(n, uL), nv = max(dot(n, v), 0.), wr = gl > 0. ? .05 : .30; float df = max(0., (nl + wr) / (1. + wr)) * mix(.06, 1., sh) * mix(cav, 1., .25);
  vec3 amb = mix(uGnd, uSky, n.y * .5 + .5) * ao * cav; amb += (1. - ao) * al * uGnd * .6;
  vec3 col = al * (uLc * df + amb);
  float fz = gl > 0. || ani > 0. ? 0. : pow(1. - max(dot(normalize(N), v), 0.), 2.6); col += al * fz * (uSky * .75 + uLc * .30 * sh) * ao;                       // light caught in the nap at the edges
  col += (al * .7 + .10) * uRimC * pow(1. - nv, 2.4) * max(0., dot(n, uRim) * .6 + .4) * ao;
  vec3 hv = normalize(uL + v); if (ani > 0.) { float th = dot(tg, hv); float k = sqrt(max(0., 1. - th * th)); col += uLc * (al * .5 + .10) * (pow(k, 26.) * .85) * mix(.25, 1., sh) * cav; }
  if (gl > 0.) { col += uLc * sh * pow(max(dot(n, hv), 0.), 90.) * .9; vec3 rf = reflect(-v, n); col += uSky * (.55 * smoothstep(.35, .8, rf.y) + .5 * pow(1. - nv, 3.)) * ao; }
  for (int i = 0; i < 4; i++) { vec3 d = uP[i].xyz - P; float l = length(d); float f = uP[i].w / (l * l + .25); col += al * max(0., (dot(n, d / l) + .3) / 1.3) * cav * uPc[i] * f * (.35 + .65 * ao); }
  col += C * uTint * uGlow; if (!(dot(col, vec3(1.)) < 1e4)) col = al; o = vec4(max(col, vec3(0.)), alpha); }"""
_FN = """#version 330
in vec3 P, N, C; in vec2 uv; out vec4 o;
uniform sampler2D uHair, uPat, uA; uniform sampler2DShadow uSh; uniform mat4 uLVP; uniform vec3 uEye, uL, uLc, uSky, uGnd, uRim, uRimC, uTint; uniform vec4 uPatM; uniform vec4 uBite[4], uRev; uniform vec4 uP[4]; uniform vec3 uPc[4];
uniform float uGlow, uShell, uSeed; uniform int uKind;
""" + _JAG + """
void main(){
  if (gone(uv)) discard;
  for (int i = 0; i < 4; i++) if (uBite[i].w > 0. && distance(P, uBite[i].xyz) < uBite[i].w) discard; if (uRev.w > 0. && dot(P.xyz, uRev.xyz) > uRev.w - 100.) discard;
  vec3 v = normalize(uEye - P), n = normalize(N); if (dot(n, v) < 0.) n = -n; vec3 al = C * uTint; if (uKind == 0 && uPatM.x > 0.) { vec4 q2 = texture(uPat, (floor(uv) + .5) / uPatM.xy + uPatM.zw); al = mix(al, q2.rgb * uTint, q2.a); }
  float ao = texture(uA, gl_FragCoord.xy / uRes).x, nv = max(dot(n, v), 0.); vec4 lp = uLVP * vec4(P + n * .04, 1.); vec3 s = lp.xyz / lp.w * .5 + .5; float sh = texture(uSh, vec3(s.xy, s.z - .002)); if (s.x < 0. || s.x > 1. || s.y < 0. || s.y > 1.) sh = 1.;
  al = al * .92 + .035; vec3 col = al * (uLc * max(0., (dot(n, uL) + .5) / 1.5) * mix(.08, 1., sh) + mix(uGnd, uSky, n.y * .5 + .5) * ao); float f = pow(1. - nv, 2.); col += (al * .8 + .06) * (uRimC * (.35 + .65 * max(0., dot(n, uRim))) + uSky * .5) * f * ao;
  for (int i = 0; i < 4; i++) { vec3 d = uP[i].xyz - P; float l = length(d); col += al * max(0., (dot(n, d / l) + .4) / 1.4) * uPc[i] * uP[i].w / (l * l + .25); }
  col += C * uTint * uGlow; o = vec4(max(col, vec3(0.)), mix(.34, .62, f) * uShell); }"""
_DF = """#version 330
in vec2 uv; uniform sampler2D uC, uG; uniform vec4 uF; uniform vec2 uPx, uMo; out vec4 o;
float coc(float z){ return clamp(max(z - uF.x - uF.y, uF.x * .16 - z) / z * uF.z, 0., uF.w); }
void main(){ float z0 = texture(uG, uv).w, c0 = coc(z0); vec3 s = texture(uC, uv).rgb; float w = 1.; if (dot(uMo, uMo) > 1.) { float jt = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))) - .5; for (int i = -16; i <= 16; i++) { s += min(texture(uC, uv + uMo * (float(i) + jt) / 16. * uPx).rgb, vec3(3.)); w += 1.; } o = vec4(s / w, 1.); return; }
  float R = uF.w, mx = c0; for (int i = 0; i < 8; i++) mx = max(mx, coc(texture(uG, uv + vec2(cos(float(i) * .785), sin(float(i) * .785)) * R * (.5 + .5 * float(i % 2)) * uPx).w)); if (mx < .8) { o = vec4(s, 1.); return; } for (int i = 0; i < 26; i++) { float r = sqrt((float(i) + .5) / 26.) * R, a = float(i) * 2.39996; vec2 u = uv + vec2(cos(a), sin(a)) * r * uPx; float z = texture(uG, u).w, c = coc(z); if (z > z0 - .05) c = min(c, c0 * 1.1); float k = smoothstep(r - 1.5, r + .5, c); s += min(texture(uC, u).rgb, vec3(3.)) * k; w += k; } o = vec4(s / w, 1.); }"""
_BR = """#version 330
in vec2 uv; uniform sampler2D uC; uniform vec2 uD; uniform float uTh; out vec4 o; void main(){ vec3 s = vec3(0.); float w = 0.; for (int i = -7; i <= 7; i++) { float k = exp(-float(i * i) / 18.); vec3 c = texture(uC, uv + uD * float(i)).rgb; s += max(c - uTh, 0.) * k; w += k; } o = vec4(min(s / w, vec3(4.)), 1.); }"""
_FF = """#version 330
in vec2 uv; uniform sampler2D uC, uB; uniform float uTm, uExp, uVig; uniform vec3 uGrade; out vec4 o;
vec3 tm(vec3 x){ return clamp(x * (2.35 * x + .06) / (x * (2.2 * x + .62) + .12), 0., 1.); }
void main(){ vec3 c = texture(uC, uv).rgb + texture(uB, uv).rgb * .28; c *= uGrade * uExp; vec2 q = uv - .5; c *= 1. - uVig * dot(q, q) * 1.5; c = pow(tm(c), vec3(1. / 2.2)); float l = dot(c, vec3(.3, .59, .11)); c = mix(vec3(l), c, .97); float g = fract(sin(dot(gl_FragCoord.xy + uTm * 91.7, vec2(12.9898, 78.233))) * 43758.5453); o = vec4(c + (g - .5) * .02, 1.); }"""

DAY = dict(key=(-.55, .72, .75), key_col=(2.0, 1.72, 1.36), sky=(.62, .64, .72), gnd=(.34, .27, .24), rim=(.8, .35, -.6), rim_col=(.75, .6, .5), points=(), exp=.78, grade=(1., 1., 1.), vig=.5, soft=.007, bg=(.2, .15, .12), blur=(None, 1.6, 26., 9.))
NIGHT = dict(DAY, key=(.5, .7, .8), key_col=(1.36, 1.28, 1.38), sky=(.42, .42, .58), gnd=(.24, .18, .22), rim=(-.8, .4, -.6), rim_col=(1.1, .75, .4), bg=(.03, .04, .1))


def leg_mesh():
    """One big stitch: two plied strands leaning together. The world is hung with thousands of these."""
    ms = []
    for sg in (-1, 1):
        t = np.linspace(-1, 1, 11); x = sg * (.25 + .15 * t - .05 * t * t); y = .74 * t; z = .17 * np.cos(t * 1.35) - .12 * t; ms.append((tube(np.stack([x, y, z], 1), .262 * np.maximum(.4, np.cos(t * 1.12)), n=9, ply=0, caps=False), np.eye(4)))
        ms[-1][0][0][:, 6] = ms[-1][0][0][:, 6] / 5. ; ms[-1][0][0][:, 7] = (np.repeat(t, 10) * 2.4 * sg)
    return merge(ms)


class Stage:
    def __init__(self, scale=1.):
        import moderngl as gl, sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import gl as GG
        self.gl = gl; c = self.c = GG.context(); self.w, self.h = int(W * scale) // 2 * 2, int(H * scale) // 2 * 2; w, h = self.w, self.h; hw, hh = w // 2, h // 2
        pr = lambda v, f: c.program(vertex_shader=v, fragment_shader=f); self.pr = [[pr(v, f) for f in (_FS, _FG, _FD, _FN)] for v in (_V1, _V2)]; self.q = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4')); self.fs = {k: (lambda p: (p, c.vertex_array(p, [(self.q, '2f', 'p')])))(pr(_QV, s)) for k, s in dict(ao=_AO, bl=_BL, df=_DF, br=_BR, ff=_FF).items()}
        self.sh = c.depth_texture((2048, 2048)); self.sh.compare_func = '<='; self.sh.filter = (gl.LINEAR, gl.LINEAR); self.fSh = c.framebuffer(depth_attachment=self.sh); t = self._t
        self.tG = t((hw, hh)); self.fG = c.framebuffer([self.tG], c.depth_renderbuffer((hw, hh))); self.tA, self.tA2 = t((hw, hh), 2), t((hw, hh), 2); self.fA, self.fA2 = c.framebuffer([self.tA]), c.framebuffer([self.tA2])
        self.fM = c.framebuffer([c.renderbuffer((w, h), 4, samples=4, dtype='f2')], c.depth_renderbuffer((w, h), samples=4)); self.tC, self.tF = t((w, h)), t((w, h)); self.fC, self.fF = c.framebuffer([self.tC]), c.framebuffer([self.tF]); b = (w // 6, h // 6); self.b = b; self.t1, self.t2 = t(b), t(b); self.f1, self.f2 = c.framebuffer([self.t1]), c.framebuffer([self.t2]); self.fO = c.framebuffer([c.texture((w, h), 3)])
        def tex(a, n): x = c.texture(a.shape[1::-1], n, a.tobytes()); x.build_mipmaps(); x.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR); return x
        self.st = tex(_stitches(), 4); self.hair = tex(np.ascontiguousarray(_hairs()), 1); self.none = tex(np.zeros((1, 1, 4), np.uint8), 4); self.pats = {}; self.cache = {}; self.leg = leg_mesh(); self.lv, self.li = c.buffer(self.leg[0].tobytes()), c.buffer(self.leg[1].tobytes()); hr = hairs(self.leg, 9., .34, most=26); self.lh = c.buffer(hr.astype('f4').tobytes()); self.begin()

    def _t(self, s, n=4, d='f2'): t = self.c.texture(s, n, dtype=d); t.filter = (self.gl.LINEAR, self.gl.LINEAR); t.repeat_x = t.repeat_y = False; return t
    def begin(self): self.items = []; self.tmp = []; self.cut = (0, 0, 0, 0); self.cutk = .05
    def front(self, mode=0, nx=0., ny=1., d=0., k=.05): self.cut = (mode, nx, ny, d); self.cutk = k
    def pattern(self, key, rgb):
        """A chart: rows x cols x 4 (linear rgb + how much), row 0 at the foot."""
        if key not in self.pats: a = np.ascontiguousarray(rgb.astype('f4')); x = self.c.texture(a.shape[1::-1], 4, a.tobytes(), dtype='f4'); x.filter = (self.gl.NEAREST, self.gl.NEAREST); self.pats[key] = (x, a.shape)
        return key
    def _up(self, m, keep, hair=None):
        k = (id(m[0]), hair)
        if keep and k in self.cache: return self.cache[k][0]
        v, i = self.c.buffer(np.ascontiguousarray(m[0], 'f4').tobytes()), self.c.buffer(np.ascontiguousarray(m[1], 'i4').tobytes()); va = [self._va(p, [(v, m)], i) for p in self.pr[0][:3]]; bs = [v, i]; h = hairs(m, *hair) if hair else None
        if h is not None: x = self.c.buffer(h.astype('f4').tobytes()); va.append(self._va(self.pr[0][3], [(x, 0)], None)); bs.append(x)
        if keep: self.cache[k] = (va, m, bs)
        else: self.tmp.append((va, bs))
        return va
    def _va(self, p, vs, i, inst=None):
        f = [(vs[0][0], *self._fmt(p, (('p', 3), ('n', 3), ('t', 2), ('c', 3))))]
        if inst is not None: f.append((inst, '4f 4f/i', 'ip', 'ic'))
        return self.c.vertex_array(p, f, i) if i is not None else self.c.vertex_array(p, f)
    def _fmt(self, p, at): return (' '.join('%df' % n if a in p else '%dx' % (4 * n) for a, n in at),) + tuple(a for a, n in at if a in p)
    def draw(self, m, at=None, kind=KNIT, keep=True, tint='#ffffff', fuzz=None, glow=0., pat=None, pato=(0, 0), seed=0., bite=(), rev=None, shadow=True):
        """keep: the same mesh object every frame (stays on the card). fuzz: (hairs to a square unit, their length), () for none. rev: (x, y, z, d) hides what lies past a plane (letters being sewn)."""
        self.items.append(dict(va=self._up(m, keep, fuzz if fuzz is not None else {KNIT: (520., .085), FELT: (700., .06), YARN: (900., .07)}.get(kind)), m=np.eye(4) if at is None else at, n=-1, s=shadow, pat=pat, pato=pato, u=dict(uKind=kind, uTint=lin(tint), uGlow=glow, uSeed=seed, uBite=np.array([(*b[0], b[1]) for b in bite] + [(0, 0, 0, 0)] * (4 - len(bite))), uRev=(0, 0, 0, 0) if rev is None else (*rev[:3], rev[3] + 100.)), cut=self.cut, ck=self.cutk))
    def wall(self, pos, size, col, ang=None, at=None, seed=0., shadow=True):
        """Big stitches, one a row: place (n x 3), size (n), linear colour (n x 3), lean (n)."""
        if not len(pos): return
        a = np.zeros((len(pos), 8), 'f4'); a[:, :3] = pos; a[:, 3] = size; a[:, 4:7] = col; a[:, 7] = 0 if ang is None else ang; b = self.c.buffer(a.tobytes()); va = [self._va(p, [(self.lv, 0)], self.li, b) for p in self.pr[1][:3]] + [self._va(self.pr[1][3], [(self.lh, 0)], None, b)]; self.tmp.append((va, (b,)))
        self.items.append(dict(va=va, m=np.eye(4) if at is None else at, n=len(pos), s=shadow, pat=None, pato=(0, 0), u=dict(uKind=YARN, uTint=(1, 1, 1), uGlow=0., uSeed=seed, uBite=np.zeros((4, 4)), uRev=(0, 0, 0, 0)), cut=self.cut, ck=self.cutk))

    def _set(self, p, **u):
        for k, v in u.items():
            if k in p:
                if isinstance(v, np.ndarray): p[k].write(v.astype('f4').tobytes())
                else: p[k].value = v
    def _full(self, k, f, tex, **u):
        p, va = self.fs[k]; f.use(); self.c.disable(self.gl.DEPTH_TEST | self.gl.BLEND | self.gl.CULL_FACE)
        for i, (n, t) in enumerate(tex.items()): t.use(i); self._set(p, **{n: i})
        self._set(p, **u); va.render(self.gl.TRIANGLE_STRIP)

    def shoot(self, cam, light=None, t=0., area=None, motion=(0, 0), nap=1.):
        gl, c = self.gl, self.c; L = dict(DAY, **(light or {})); d0 = float(np.linalg.norm(cam.at - cam.eye)); area = area or (cam.at, max(2.6, d0 * .75)); ld = unit(L['key']); e = np.asarray(area[0], float) + ld * 16; f = -ld; r = unit(np.cross(f, (0, 1, 0.01))); u = np.cross(r, f); lv = np.eye(4); lv[0, :3], lv[1, :3], lv[2, :3] = r, u, -f; lv[:3, 3] = -lv[:3, :3] @ e; lp = np.diag([1 / area[1], 1 / area[1], -2 / 33., 1.]); lp[2, 3] = -1.; LVP = lp @ lv
        its = sorted([x for x in self.items if abs(np.linalg.det(x['m'][:3, :3])) > 1e-10], key=lambda x: x['n'] >= 0)
        def go(k, x, sw, res):
            p = self.pr[0 if x['n'] < 0 else 1][k]; m = x['m']; self._set(p, uM=m.T, uNM=np.linalg.inv(m[:3, :3]), uShell=sw, uBite=x['u']['uBite'], uRev=x['u']['uRev'], uCut=x['cut'] if k != 2 else (0, 0, 0, 0), uCutK=x['ck'], uRes=res)
            if k in (0, 3):
                self._set(p, **{q: w for q, w in x['u'].items() if q not in ('uBite', 'uRev')}); q = self.pats.get(x['pat'])
                (q[0] if q else self.none).use(3); self._set(p, uPatM=(q[1][1], q[1][0], x['pato'][0], x['pato'][1]) if q else (0, 0, 0, 0))
            md = gl.LINES if k == 3 else gl.TRIANGLES; x['va'][k].render(md) if x['n'] < 0 else x['va'][k].render(md, instances=x['n'])
        c.enable_only(gl.DEPTH_TEST); self.fSh.use(); self.fSh.clear(depth=1.)
        for p in self.pr: self._set(p[2], uVP=LVP.T); self._set(p[1], uVP=cam.vp.T, uEye=tuple(cam.eye), uFwd=tuple(cam.f))
        for x in its:
            if x['s'] and x['u']['uKind'] != GLOW: go(2, x, 0., (2048, 2048))
        self.fG.use(); self.fG.clear(0, 0, 1, 60., 1.)
        for x in its: go(1, x, 0., (self.w // 2, self.h // 2))
        ty = math.tan(cam.fov / 2); self._full('ao', self.fA, dict(uG=self.tG), uV=cam.view[:3, :3].T, uT=(ty * W / H, ty), uR=.34)
        self._full('bl', self.fA2, dict(uA=self.tA), uD=(1.5 / (self.w // 2), 0)); self._full('bl', self.fA, dict(uA=self.tA2), uD=(0, 1.5 / (self.h // 2)))
        self.fM.use(); self.fM.clear(*L['bg'], 1., depth=1.); c.enable_only(gl.DEPTH_TEST); self.st.use(0); self.hair.use(1); self.tA.use(2); self.sh.use(4); P = (list(L['points']) + [((0, 0, 0), (0, 0, 0), 0)] * 4)[:4]
        for q in [y for x in self.pr for y in (x[0], x[3])]: self._set(q, uSt=0, uHair=1, uA=2, uPat=3, uSh=4, uVP=cam.vp.T, uLVP=LVP.T, uEye=tuple(cam.eye), uL=tuple(ld), uLc=tuple(L['key_col']), uSky=tuple(L['sky']), uGnd=tuple(L['gnd']), uRim=tuple(unit(L['rim'])), uRimC=tuple(L['rim_col']), uSoft=L['soft'], uP=np.array([(*a, k) for a, b, k in P]), uPc=np.array([b for a, b, k in P]))
        self.fM.color_mask = (False,) * 4
        for q in self.pr: self._set(q[1], uVP=cam.vp.T)
        for x in its: go(1, x, 0., (self.w, self.h))
        self.fM.color_mask = (True,) * 4; c.depth_func = '<='
        for x in its: go(0, x, 0., (self.w, self.h))
        c.enable(gl.BLEND); c.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA; self.fM.depth_mask = False
        for x in its:
            if len(x['va']) > 3 and nap: go(3, x, nap, (self.w, self.h))
        self.fM.depth_mask = True; c.copy_framebuffer(self.fC, self.fM); bl = L['blur']; k = self.h / H; self._full('df', self.fF, dict(uC=self.tC, uG=self.tG), uF=(bl[0] or d0, bl[1], bl[2] * k, bl[3] * k), uPx=(1 / self.w, 1 / self.h), uMo=(motion[0] * k, motion[1] * k))
        self._full('br', self.f1, dict(uC=self.tF), uD=(1 / self.b[0], 0), uTh=1.0); self._full('br', self.f2, dict(uC=self.t1), uD=(0, 1 / self.b[1]), uTh=0.)
        self._full('ff', self.fO, dict(uC=self.tF, uB=self.t2), uTm=float(t % 7), uExp=L['exp'], uVig=L['vig'], uGrade=tuple(L['grade'])); im = np.frombuffer(self.fO.read(components=3), np.uint8).reshape(self.h, self.w, 3)[::-1, :, ::-1].copy()
        for va, bs in self.tmp: [x.release() for x in va]; [b.release() for b in bs]
        self.begin(); return im
