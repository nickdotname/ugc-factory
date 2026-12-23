"""The bakery's renderer: soft 3D shapes (blended blobs meshed each frame, puffy letters, turned solids) drawn in OpenGL on the CPU
(moderngl, Mesa llvmpipe: no GPU, no display), with one soft-shadowed key light, warm ambient, contact shading, focus blur and bloom.

  mesh(prims, h)     blobs/capsules/boxes that melt into each other -> vertices (dough, hands, faces)
  glyph(ch, ...)     a letter as a fat pillow of dough            lathe(profile), tube(points)   turned and piped solids
  Stage.draw(...)    queue a mesh for this frame                  Stage.shoot(cam, light) -> 1920x1080x3 uint8, BGR
A vertex is 16 floats: place 3, normal 3, rest place 3 (what the crust's noise sticks to), colour 3 (linear), bake, gloss, bump, glow."""
import math, os
import numpy as np, numba as nb, cv2

W, H = 1080, 1920
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts', 'TitanOne-Regular.ttf')


def lin(c):
    """'#rrggbb' -> linear rgb."""
    if not isinstance(c, str): return tuple(c)
    return tuple((int(c[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))


# ---- matrices -------------------------------------------------------------------------------------------------------------------
def T(x, y, z): m = np.eye(4); m[:3, 3] = (x, y, z); return m
def S(x, y=None, z=None): return np.diag([x, x if y is None else y, x if z is None else z, 1.])
def R(ax=0, ay=0, az=0):
    """Rotation in radians: z first, then x, then y."""
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az); m = np.eye(4)
    m[:3, :3] = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]); return m
def unit(v): v = np.asarray(v, float); return v / max(1e-9, np.linalg.norm(v))
def aim(y, z=(0, 0, 1)):
    """Rotation whose +y runs along y and whose +z leans to z."""
    y = unit(y); x = np.cross(y, z); x = unit(x if np.linalg.norm(x) > 1e-6 else np.cross(y, (1, 0, 0.01))); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = x, y, np.cross(x, y); return m


class Cam:
    def __init__(self, eye, at, fov=34, roll=0., near=.1, far=60.):
        self.eye, self.at, self.fov = np.array(eye, float), np.array(at, float), math.radians(fov); f = unit(self.at - self.eye)
        up = (0, 1, 0) if abs(f[1]) < .985 else (0, 0, -1); r = unit(np.cross(f, up)); u = np.cross(r, f); c, s = math.cos(roll), math.sin(roll); r, u = c * r + s * u, c * u - s * r
        self.r, self.u, self.f = r, u, f; v = np.eye(4); v[0, :3], v[1, :3], v[2, :3] = r, u, -f; v[:3, 3] = -v[:3, :3] @ self.eye; self.view = v
        k = 1 / math.tan(self.fov / 2); p = np.zeros((4, 4)); p[0, 0], p[1, 1], p[2, 2], p[2, 3], p[3, 2] = k * H / W, k, -(far + near) / (far - near), -2 * far * near / (far - near), -1; self.proj = p; self.vp = p @ v
    def px(self, depth): return 2 * depth * math.tan(self.fov / 2) / H                                   # world size of a pixel at a depth
    def at_px(self, x, y, depth): k = self.px(depth); return self.eye + self.f * depth + self.r * (x - W / 2) * k + self.u * (H / 2 - y) * k
    def face(self): m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2] = self.r, self.u, -self.f; return m
    def to_px(self, p): q = self.vp @ np.append(np.asarray(p, float), 1); return (W / 2 * (1 + q[0] / q[3]), H / 2 * (1 - q[1] / q[3]))


# ---- blobs ----------------------------------------------------------------------------------------------------------------------
NP = 27     # 0 kind, 1 centre (rod: end a), 4 size (rod: end b), 7 rotation (rows: local axes), 16 blend, 17 sign, 18 round (rod: radius a), 19 radius b, 20 colour, 23 bake, 24 gloss, 25 bump, 26 glow
def _p(kind, c, s, rot, k, sign, r0, r1, col, bake, gloss, bump, glow):
    return np.array([kind, *c, *s, *np.asarray(rot)[:3, :3].T.ravel(), k, sign, r0, r1, *lin(col), bake, gloss, bump, glow], np.float64)
_I = np.eye(4)
def ball(c, r, col='#ffffff', k=.08, rot=_I, bake=0., gloss=.15, bump=.3, glow=0., sign=1): return _p(0, c, (r, r, r) if np.isscalar(r) else r, rot, k, sign, 0, 0, col, bake, gloss, bump, glow)
def rod(a, b, ra, rb=None, col='#ffffff', k=.08, bake=0., gloss=.15, bump=.3, glow=0., sign=1): return _p(1, a, b, _I, k, sign, ra, ra if rb is None else rb, col, bake, gloss, bump, glow)
def box(c, half, rr=.05, col='#ffffff', k=.04, rot=_I, bake=0., gloss=.15, bump=.3, glow=0., sign=1): return _p(2, c, half, rot, k, sign, rr, 0, col, bake, gloss, bump, glow)
def cut(p, n, jag=.03, col='#fff0d0'):
    """Keep the side the normal points away from; the wound shows soft crumb."""
    return _p(3, p, unit(n), _I, .02, -1, jag, 0, col, 0., .02, 1.2, 0.)


@nb.njit(cache=True, fastmath=True)
def _dist(p, x, y, z):
    k = p[0]
    if k == 1:
        ax, ay, az = x - p[1], y - p[2], z - p[3]; bx, by, bz = p[4] - p[1], p[5] - p[2], p[6] - p[3]
        h = (ax * bx + ay * by + az * bz) / (bx * bx + by * by + bz * bz + 1e-12); h = min(1., max(0., h))
        return math.sqrt((ax - bx * h) ** 2 + (ay - by * h) ** 2 + (az - bz * h) ** 2) - (p[18] + (p[19] - p[18]) * h)
    dx, dy, dz = x - p[1], y - p[2], z - p[3]
    if k == 3: return -(dx * p[4] + dy * p[5] + dz * p[6] + p[18] * (math.sin(y * 23 + 1.3 * math.sin(z * 17)) + .7 * math.sin(y * 41 + z * 29 + 2)))
    u = dx * p[7] + dy * p[8] + dz * p[9]; v = dx * p[10] + dy * p[11] + dz * p[12]; w = dx * p[13] + dy * p[14] + dz * p[15]
    if k == 0:
        a, b, c = u / p[4], v / p[5], w / p[6]; k0 = math.sqrt(a * a + b * b + c * c); a, b, c = a / p[4], b / p[5], c / p[6]; k1 = math.sqrt(a * a + b * b + c * c)
        return k0 * (k0 - 1) / k1 if k1 > 1e-9 else -min(p[4], p[5], p[6])
    r = p[18]; qx, qy, qz = abs(u) - p[4] + r, abs(v) - p[5] + r, abs(w) - p[6] + r
    return math.sqrt(max(qx, 0) ** 2 + max(qy, 0) ** 2 + max(qz, 0) ** 2) + min(max(qx, qy, qz), 0) - r


@nb.njit(cache=True, fastmath=True)
def _bounds(p):
    k = p[0]; lo = np.empty(3); hi = np.empty(3)
    for a in range(3):
        if k == 1: lo[a] = min(p[1 + a] - p[18], p[4 + a] - p[19]); hi[a] = max(p[1 + a] + p[18], p[4 + a] + p[19])
        elif k == 3: lo[a] = -1e9; hi[a] = 1e9
        else:
            e = abs(p[7 + a]) * p[4] + abs(p[10 + a]) * p[5] + abs(p[13 + a]) * p[6]; lo[a] = p[1 + a] - e; hi[a] = p[1 + a] + e
    return lo, hi


@nb.njit(cache=True, fastmath=True)
def _field(P, lo, h, n):
    F = np.full((n[0], n[1], n[2]), 9., np.float32)
    for q in range(P.shape[0]):
        p = P[q]; a, b = _bounds(p); k = max(p[16], 1e-4); m = k + 2.5 * h; i0 = np.empty(3, np.int64); i1 = np.empty(3, np.int64)
        for c in range(3): i0[c] = int(max(0., min(float(n[c]), math.floor((a[c] - m - lo[c]) / h)))); i1[c] = int(max(0., min(float(n[c]), math.ceil((b[c] + m - lo[c]) / h) + 1)))
        for i in range(i0[0], i1[0]):
            for j in range(i0[1], i1[1]):
                for l in range(i0[2], i1[2]):
                    d = _dist(p, lo[0] + i * h, lo[1] + j * h, lo[2] + l * h); f = F[i, j, l]
                    if p[17] > 0: e = max(k - abs(f - d), 0.) / k; F[i, j, l] = min(f, d) - e * e * k * .25
                    else: d = -d; e = max(k - abs(f - d), 0.) / k; F[i, j, l] = max(f, d) + e * e * k * .25
    return F


@nb.njit(cache=True, fastmath=True)
def _nets(F):
    """Naive surface nets: one vertex in every cell the surface crosses."""
    a, b, c = F.shape; I = np.full((a, b, c), -1, np.int32); V = []; Q = []
    for i in range(a - 1):
        for j in range(b - 1):
            for l in range(c - 1):
                s = 0
                for q in range(8): s += F[i + (q & 1), j + (q >> 1 & 1), l + (q >> 2)] < 0
                if s == 0 or s == 8: continue
                x = y = z = 0.; m = 0
                for q in range(8):
                    for ax in range(3):
                        if q >> ax & 1: continue
                        r = q | 1 << ax; f = F[i + (q & 1), j + (q >> 1 & 1), l + (q >> 2)]; g = F[i + (r & 1), j + (r >> 1 & 1), l + (r >> 2)]
                        if (f < 0) != (g < 0): t = f / (f - g); x += (q & 1) + (t if ax == 0 else 0); y += (q >> 1 & 1) + (t if ax == 1 else 0); z += (q >> 2) + (t if ax == 2 else 0); m += 1
                I[i, j, l] = len(V); V.append((i + x / m, j + y / m, l + z / m))
    for i in range(1, a - 1):
        for j in range(1, b - 1):
            for l in range(1, c - 1):
                f = F[i, j, l] < 0
                if f != (F[i + 1, j, l] < 0): q = (I[i, j - 1, l - 1], I[i, j, l - 1], I[i, j, l], I[i, j - 1, l]); Q.append(q if f else (q[3], q[2], q[1], q[0]))
                if f != (F[i, j + 1, l] < 0): q = (I[i - 1, j, l - 1], I[i - 1, j, l], I[i, j, l], I[i, j, l - 1]); Q.append(q if f else (q[3], q[2], q[1], q[0]))
                if f != (F[i, j, l + 1] < 0): q = (I[i - 1, j - 1, l], I[i, j - 1, l], I[i, j, l], I[i - 1, j, l]); Q.append(q if f else (q[3], q[2], q[1], q[0]))
    return V, Q


@nb.njit(cache=True, fastmath=True)
def _finish(F, V, lo, h, P, sharp):
    n = V.shape[0]; O = np.zeros((n, 16), np.float32); a, b, c = F.shape
    for v in range(n):
        i, j, l = min(a - 3, max(1, int(V[v, 0]))), min(b - 3, max(1, int(V[v, 1]))), min(c - 3, max(1, int(V[v, 2]))); fx, fy, fz = V[v, 0] - i, V[v, 1] - j, V[v, 2] - l; g = np.zeros(3)
        for q in range(8):
            w = (fx if q & 1 else 1 - fx) * (fy if q & 2 else 1 - fy) * (fz if q & 4 else 1 - fz); x, y, z = i + (q & 1), j + (q >> 1 & 1), l + (q >> 2)
            g[0] += w * (F[x + 1, y, z] - F[x - 1, y, z]); g[1] += w * (F[x, y + 1, z] - F[x, y - 1, z]); g[2] += w * (F[x, y, z + 1] - F[x, y, z - 1])
        s = math.sqrt(g[0] ** 2 + g[1] ** 2 + g[2] ** 2) + 1e-9
        for q in range(3): O[v, q] = lo[q] + V[v, q] * h; O[v, 3 + q] = g[q] / s; O[v, 6 + q] = O[v, q]
        W_ = 0.
        for q in range(P.shape[0]):
            d = _dist(P[q], O[v, 0], O[v, 1], O[v, 2]); w = math.exp(-min(40., max(0., abs(d) if P[q, 17] < 0 else d) / sharp)) * (1. if P[q, 17] > 0 else 6. if abs(d) < 1.5 * h else 0.) + 1e-12; W_ += w
            for r in range(7): O[v, 9 + r] += w * P[q, 20 + r]
        for r in range(7): O[v, 9 + r] /= W_
    return O


def mesh(prims, h=.03, sharp=.012):
    """Blobs -> (vertices, triangles). h: the grid's step."""
    P = np.array(prims, np.float64); lo = np.full(3, 1e9); hi = -lo
    for p in P:
        if p[17] > 0: a, b = _bounds(p); lo = np.minimum(lo, a); hi = np.maximum(hi, b)
    lo -= 3 * h; n = np.ceil((hi + 3 * h - lo) / h).astype(np.int64) + 1; F = _field(P, lo, h, n); V, Q = _nets(F); V = np.array(V, np.float64); Q = np.array(Q, np.int32)
    return _finish(F, V, lo, h, P, sharp), np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])


_G = {}
def _font(size=150):
    from PIL import ImageFont
    if 'f' not in _G: _G['f'] = ImageFont.truetype(FONT, size)
    return _G['f']
def advance(ch): return _font().getlength(ch) / 107.                                                       # in heights of a capital
def glyph(ch, grow=0., deep=.16, puff=.12, col='#ffffff', bake=0., gloss=.15, bump=.3, glow=0., h=.03):
    """A letter one unit tall, its foot on y=0 and centred on x: a pillow `deep` thick at the rim, `puff` fatter in the middle, `grow` wider all round."""
    key = (ch, grow, deep, puff, col, bake, gloss, bump, glow, h)
    if key in _G: return _G[key]
    from PIL import Image, ImageDraw
    f = _font(); w = int(f.getlength(ch)) + 160; im = Image.new('L', (w, 330)); ImageDraw.Draw(im).text((80, 230), ch, font=f, fill=255, anchor='ls'); a = np.asarray(im); cap = 107.
    d = (cv2.distanceTransform((a < 128).astype(np.uint8), 2, 5) - cv2.distanceTransform((a >= 128).astype(np.uint8), 2, 5)); d = cv2.GaussianBlur(d.astype(np.float32), (0, 0), 1.6) / cap - grow
    cx = 80 + f.getlength(ch) / 2; pad = grow + 4 * h; ys, xs = np.where(a > 128); x0, x1 = (xs.min() - cx) / cap - pad, (xs.max() - cx) / cap + pad; y0, y1 = (230 - ys.max()) / cap - pad, (230 - ys.min()) / cap + pad; zt = deep + puff + 3 * h
    X, Y, Z = np.arange(x0, x1 + h, h), np.arange(y0, y1 + h, h), np.arange(-deep - 3 * h, zt + h, h); gx, gy = np.meshgrid(X, Y, indexing='ij')
    s = cv2.remap(d, (gx * cap + cx).astype(np.float32), (230 - gy * cap).astype(np.float32), cv2.INTER_LINEAR, borderValue=1.); r = min(.09, deep * .8); ins = np.clip(-s / .17, 0, 1); top = deep + puff * np.sqrt(1 - (1 - ins) ** 2)
    zz = Z[None, None]; q1 = s[..., None] + r; q2 = np.where(zz > 0, zz - top[..., None], -zz - deep) + r; F = (np.sqrt(np.maximum(q1, 0) ** 2 + np.maximum(q2, 0) ** 2) + np.minimum(np.maximum(q1, q2), 0) - r).astype(np.float32)
    V, Q = _nets(F); V = np.array(V, np.float64); Q = np.array(Q, np.int32); P = np.array([ball((0, 0, 0), 1, col, bake=bake, gloss=gloss, bump=bump, glow=glow)]); O = _finish(F, V, np.array([X[0], Y[0], Z[0]]), h, P, 1.)
    _G[key] = (O, np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])); return _G[key]


def _paint(P, N, col, bake, gloss, bump, glow):
    n = len(P); O = np.zeros((n, 16), np.float32); O[:, :3] = P; O[:, 3:6] = N; O[:, 6:9] = P; O[:, 9:12] = col if isinstance(col, np.ndarray) else lin(col); O[:, 12:] = (bake, gloss, bump, glow); return O
def _grid(a, b, wrap):
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b if wrap else b - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); k = (j + 1) % b; q = np.stack([i * b + j, i * b + k, (i + 1) * b + k, (i + 1) * b + j], 1); return np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]).astype(np.int32)


def lathe(prof, col='#ffffff', n=40, bake=0., gloss=.3, bump=.05, glow=0.):
    """[(radius, y[, colour])...] turned round y."""
    pr = np.array([(max(p[0], 1e-4), p[1]) for p in prof], float); c = np.array([lin(p[2]) if len(p) > 2 else lin(col) for p in prof]); d = np.gradient(pr, axis=0); a = np.arange(n) * 2 * np.pi / n; ca, sa = np.cos(a), np.sin(a)
    P = np.stack([np.outer(pr[:, 0], ca), np.repeat(pr[:, 1:], n, 1), np.outer(pr[:, 0], -sa)], -1).reshape(-1, 3); nr, ny = d[:, 1], -d[:, 0]; l = np.hypot(nr, ny) + 1e-9
    N = np.stack([np.outer(nr / l, ca), np.repeat((ny / l)[:, None], n, 1), np.outer(nr / l, -sa)], -1).reshape(-1, 3); return _paint(P, N, np.repeat(c, n, 0), bake, gloss, bump, glow), _grid(len(pr), n, True)


def tube(pts, r, col='#ffffff', n=12, bake=0., gloss=.3, bump=.1, glow=0.):
    """A line of piped icing through the points; r one radius or one a point; col one colour or one a point. Ends rounded."""
    p = np.asarray(pts, float); m = len(p); r = np.full(m, float(r)) if np.isscalar(r) else np.asarray(r, float); c = np.tile(lin(col), (m, 1)) if isinstance(col, str) else np.array([lin(x) for x in col]); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    cap = np.array([(-.98, .2), (-.8, .6), (-.4, .92)]); p = np.concatenate([p[0] + d[0] * r[0] * cap[:, :1], p, p[-1] - d[-1] * r[-1] * cap[::-1, :1]]); r = np.concatenate([r[0] * cap[:, 1], r, r[-1] * cap[::-1, 1]]); c = np.concatenate([c[:1]] * 3 + [c] + [c[-1:]] * 3); d = np.concatenate([d[:1]] * 3 + [d] + [d[-1:]] * 3)
    u = np.cross(d[0], (0, 0, 1.)); u = u if np.linalg.norm(u) > .2 else np.cross(d[0], (1., 0, 0)); U = []
    for q in d: u = u - q * (u @ q); u = u / (np.linalg.norm(u) + 1e-9); U.append(u)
    U = np.array(U); V = np.cross(d, U); a = np.arange(n) * 2 * np.pi / n; N = U[:, None] * np.cos(a)[None, :, None] + V[:, None] * np.sin(a)[None, :, None]; P = p[:, None] + N * r[:, None, None]; e = np.gradient(r) / (np.linalg.norm(np.gradient(p, axis=0), axis=1) + 1e-9); N = N - (d * np.clip(e, -3, 3)[:, None])[:, None]; N /= np.linalg.norm(N, axis=-1)[..., None]
    return _paint(P.reshape(-1, 3), N.reshape(-1, 3), np.repeat(c, n, 0), bake, gloss, bump, glow), _grid(len(p), n, True)


def merge(parts):
    """[(mesh, matrix)...] -> one mesh."""
    V, I, k = [], [], 0
    for (v, i), m in parts:
        v = v.copy(); nm = np.linalg.inv(m[:3, :3]).T; v[:, :3] = v[:, :3] @ m[:3, :3].T + m[:3, 3]; q = v[:, 3:6] @ nm.T; v[:, 3:6] = q / (np.linalg.norm(q, axis=1)[:, None] + 1e-9); v[:, 6:9] = v[:, :3]; V.append(v); I.append(i + k); k += len(v)
    return np.concatenate(V), np.concatenate(I)


def recolour(m, col): v = m[0].copy(); v[:, 9:12] = lin(col); return v, m[1]
def quad(w, h, col='#ffffff', gloss=.2, bump=.3): return _paint(np.array([(-w / 2, 0, h / 2), (w / 2, 0, h / 2), (w / 2, 0, -h / 2), (-w / 2, 0, -h / 2)], float), np.tile((0, 1., 0), (4, 1)), col, 0, gloss, bump, 0), np.array([(0, 1, 2), (0, 2, 3)], np.int32)


# ---- the GL side ------------------------------------------------------------------------------------------------------------------
_VS = """#version 330
in vec3 p; in vec3 n; in vec3 q; in vec3 c; in vec4 m; uniform mat4 uM, uVP; uniform mat3 uNM; out vec3 P, N, Q, C; out vec4 K;
void main(){ vec4 w = uM * vec4(p, 1.); P = w.xyz; N = uNM * n; Q = q; C = c; K = m; gl_Position = uVP * w; }"""
_FD = "#version 330\nvoid main(){}"
_FG = """#version 330
in vec3 P, N; uniform vec3 uEye, uFwd; out vec4 o; void main(){ o = vec4(normalize(N), dot(P - uEye, uFwd)); }"""
_QV = "#version 330\nin vec2 p; out vec2 uv; void main(){ uv = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }"
_AO = """#version 330
in vec2 uv; uniform sampler2D uG; uniform mat3 uV; uniform vec2 uT; uniform float uR; out vec4 o;       // uT: tan of half the view (x, y)
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
void main(){ vec4 g = texture(uG, uv); if (g.w > 50.) { o = vec4(1., g.w, 0., 1.); return; } vec3 n = uV * g.xyz; vec3 p = vec3((uv * 2. - 1.) * uT * g.w, -g.w); float a = 0., r0 = ign(gl_FragCoord.xy) * 6.2832;
  for (int i = 0; i < 14; i++) { float t = (float(i) + .5) / 14., an = r0 + float(i) * 2.39996; vec2 d = vec2(cos(an), sin(an)) * sqrt(t) * uR; vec2 u = uv + d / uT / g.w * .5; float z = texture(uG, u).w; vec3 s = vec3((u * 2. - 1.) * uT * z, -z) - p; float l = length(s); a += max(0., dot(n, s / max(l, 1e-4)) - .12) * smoothstep(uR * 1.8, uR * .4, l); }
  o = vec4(clamp(1. - a / 14. * 2.6, 0., 1.), g.w, 0., 1.); }"""
_BL = """#version 330
in vec2 uv; uniform sampler2D uA; uniform vec2 uD; out vec4 o;
void main(){ vec2 c = texture(uA, uv).xy; float s = 0., w = 0.; for (int i = -4; i <= 4; i++) { vec2 b = texture(uA, uv + uD * float(i)).xy; float k = exp(-float(i * i) / 9.) * exp(-abs(b.y - c.y) * 9.); s += b.x * k; w += k; } o = vec4(s / w, c.y, 0., 1.); }"""
_FS = """#version 330
in vec3 P, N, Q, C; in vec4 K; out vec4 o;
uniform sampler3D uNoise; uniform sampler2DShadow uSh; uniform sampler2D uA; uniform mat4 uLVP; uniform vec3 uEye, uL, uLc, uSky, uGnd, uRim, uRimC, uTint; uniform vec4 uP[4]; uniform vec3 uPc[4];
uniform float uDust, uGlow, uAlpha, uChar, uSoft; uniform int uKind; uniform vec2 uRes; uniform vec4 uSweep;
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
vec3 ramp(float t){ vec3 a = vec3(.84, .64, .42), b = vec3(.66, .31, .095), c = vec3(.33, .10, .025), d = vec3(.05, .018, .008); return t < .4 ? mix(a, b, t / .4) : t < .8 ? mix(b, c, (t - .4) / .4) : mix(c, d, clamp((t - .8) / .4, 0., 1.)); }
void main(){
  vec3 n = normalize(N), v = normalize(uEye - P); if (dot(n, v) < 0. && uKind != 4) n = -n;
  vec4 n1 = texture(uNoise, Q * .55) * 2. - 1., n2 = texture(uNoise, Q * 2.3 + .37) * 2. - 1.; float bump = K.z; vec3 al = C * uTint; float gl = K.y, extra = 0.;
  if (uKind == 1) { float r = texture(uNoise, vec3(Q.x * .06, Q.y * .7, Q.z * 1.1)).w; float pl = Q.z * 1.15; float e = abs(fract(pl) - .5) * 2.; float id = floor(pl); al *= .72 + .5 * r + .22 * sin(id * 12.9); al *= mix(.35, 1., smoothstep(1., .955, e)); al *= 1. - .22 * smoothstep(.45, .7, texture(uNoise, vec3(Q.x * .25 + id * .37, Q.z * 2.6, .3)).w); bump *= .4; }
  if (uKind == 2) { vec2 t = vec2(Q.x * 1.6, Q.y * 1.6); t.x += .5 * mod(floor(t.y), 2.); vec2 f = abs(fract(t) - .5) * 2.; float e = max(f.x, f.y); vec2 id = floor(t); float h = fract(sin(dot(id, vec2(12.99, 78.2))) * 43758.5); al *= mix(.55, .84 + .26 * h, smoothstep(.985, .92, e)); vec2 g = (fract(t) - .5) * 2.; n = normalize(n + vec3(g * smoothstep(.72, .97, e) * .5, 0.)); gl = .55; bump *= .25; }
  if (uKind == 3) { float r = texture(uNoise, vec3(Q.x * .06, .2, Q.z * 1.0)).w, pl = Q.x * .8, e = abs(fract(pl) - .5) * 2., id = floor(pl); vec3 wd = al * (.7 + .55 * texture(uNoise, vec3(Q.x * .9, .4, Q.z * .07)).w + .15 * sin(id * 9.1)) * mix(.4, 1., smoothstep(1., .96, e));      // a table under flour; uSweep: z the pin has reached, half width, x, on
    float j = n1.w * .16 + n2.w * .07; float sw = smoothstep(-.06, .06, uSweep.x - P.z - j * .3) * smoothstep(.05, -.05, abs(P.x - uSweep.z) - uSweep.y + j * .5) * uSweep.w; float fl = clamp((1. - sw) * smoothstep(-.75, .1, n1.w + .35) + .07 * n2.w, 0., 1.); al = mix(wd, vec3(.80, .72, .60) * (.86 + .28 * n1.w), fl); bump = mix(.15, .9, fl); gl = mix(.3, .02, fl); n1.xyz *= 1.6; }
  if (uKind == 5) { vec2 t = vec2(Q.x * 1.5 + Q.z * 1.5, Q.y * 3.); t.x += .5 * mod(floor(t.y), 2.); vec2 f = abs(fract(t) - .5) * 2.; float e = max(f.x + .06, f.y * .93 + .03 * n1.w); vec2 id = floor(t); float h = fract(sin(dot(id, vec2(12.99, 78.2))) * 43758.5); float m = smoothstep(.93, .86, e); al = mix(vec3(.50, .37, .26), al * (.65 + .7 * h), m); bump = 1.; }
  if (K.x > 0.) { float t = K.x + .16 * n1.w + .07 * n2.w + .20 * (n.y - .25) * K.x + uChar; al *= ramp(clamp(t, 0., 1.2)); gl += .12 * K.x; }
  n = normalize(n + 1e-5 + bump * .30 * (n1.xyz - n * dot(n1.xyz, n)) + bump * .16 * (n2.xyz - n * dot(n2.xyz, n)));
  if (uDust > 0.) { float d = uDust * smoothstep(.25, .8, n.y + .4 * n1.w + .25 * n2.w); al = mix(al, vec3(.94, .89, .80), d); gl *= 1. - d; }
  vec4 lp = uLVP * vec4(P + n * .025, 1.); vec3 s = lp.xyz / lp.w * .5 + .5; float sh = 0., a0 = ign(gl_FragCoord.xy) * 6.2832;
  for (int i = 0; i < 10; i++) { float r = sqrt((float(i) + .5) / 10.) * uSoft, a = a0 + float(i) * 2.39996; sh += texture(uSh, vec3(s.xy + r * vec2(cos(a), sin(a)), s.z - .0012)); } sh /= 10.;
  if (s.x < 0. || s.x > 1. || s.y < 0. || s.y > 1.) sh = 1.;
  float ao = texture(uA, gl_FragCoord.xy / uRes).x; float nl = dot(n, uL), soft = 1. - clamp(gl, 0., 1.) * .5;
  vec3 wr = vec3(.42, .24, .14) * soft; vec3 df = max(vec3(0.), (vec3(nl) + wr) / (1. + wr)); df *= mix(vec3(sh), vec3(1.), .0) + (1. - sh) * vec3(.13, .05, .02) * soft;           // light bleeds red under the skin of the dough
  vec3 amb = mix(uGnd, uSky, n.y * .5 + .5) * ao * (.55 + .45 * ao); amb += (1. - ao) * al * uGnd * .55;
  vec3 col = al * (uLc * df + amb); vec3 hv = normalize(uL + v); float ro = mix(14., 190., clamp(gl, 0., 1.)); col += uLc * sh * pow(max(dot(n, hv), 0.), ro) * (ro + 8.) / 60. * gl * .55 * step(0., nl);
  float fr = pow(1. - max(dot(n, v), 0.), 3.5); vec3 rf = reflect(-v, n); float win = smoothstep(.35, .75, rf.y) * smoothstep(.95, .4, abs(rf.x)); col += (uSky * (.35 * win + .5 * fr)) * gl * ao * 1.3; col += al * uRimC * pow(1. - max(dot(n, v), 0.), 2.2) * max(0., dot(n, uRim) * .6 + .4) * ao;
  for (int i = 0; i < 4; i++) { vec3 d = uP[i].xyz - P; float l = length(d); float f = uP[i].w / (l * l + .25); vec3 ld = d / l; col += (al * max(0., (dot(n, ld) + .25) / 1.25) + gl * .5 * pow(max(dot(n, normalize(ld + v)), 0.), ro)) * uPc[i] * f * (.35 + .65 * ao); }
  col += C * uTint * (K.w + uGlow); float al2 = uAlpha;
  if (uKind == 4) { float f2 = pow(1. - abs(dot(n, v)), 2.6); vec3 r2 = reflect(-v, n); float w2 = smoothstep(.2, .3, r2.x + r2.y * .3) * smoothstep(.62, .5, r2.x + r2.y * .3) * smoothstep(-.1, .1, r2.y) * smoothstep(.75, .6, r2.y); col = mix(C * uSky * .5, vec3(1.35, 1.25, 1.1), clamp(f2 + w2, 0., 1.)); al2 = clamp(.05 + .8 * f2 + .75 * w2, 0., 1.) * uAlpha; }
  if (uKind == 6) { float f2 = pow(1. - abs(dot(n, v)), 1.6); float sp = pow(max(dot(n, hv), 0.), 90.) * 2.5; col = C * uTint * (uSky * .8 + uLc * .35 * (.4 + .6 * sh)) + sp * uLc + f2 * .35 * uSky + win * .35; al2 = clamp(.72 + .3 * f2 + sp, 0., 1.) * uAlpha; }                    // boiled-sugar jelly
  if (!(dot(col, vec3(1.)) < 1e4)) col = vec3(.5, .3, .2); o = vec4(max(col, vec3(0.)), al2); }"""
_PV = """#version 330
in vec2 p; in vec4 a; in vec4 b; uniform mat4 uVP; uniform vec3 uX, uY; out vec2 uv; out vec4 B; out vec3 P; void main(){ uv = p; B = b; P = a.xyz + (uX * p.x + uY * p.y) * a.w; gl_Position = uVP * vec4(P, 1.); }"""
_PF = """#version 330
in vec2 uv; in vec4 B; in vec3 P; uniform sampler3D uNoise; uniform vec3 uCol, uEye, uFwd; uniform sampler2D uG; uniform vec2 uRes; out vec4 o;    // a puff of flour: a = place, size; b = opacity, seed, shade, tightness
void main(){ float r = length(uv); if (r > 1.) discard; float n = texture(uNoise, vec3(uv * .13 + B.y, B.y * 1.7)).w, m = texture(uNoise, vec3(uv * .3 - B.y, B.y)).w; float a = smoothstep(1., mix(.1, .8, B.w), r + (n - .5) * 1.1 * (1. - .8 * B.w)) * mix(.55 + .7 * m, 1., B.w); float z = texture(uG, gl_FragCoord.xy / uRes).w, d = dot(P - uEye, uFwd); a *= clamp((z - d) * 5., 0., 1.);
  float l = .80 + .20 * dot(normalize(vec3(uv, sqrt(max(0., 1. - r * r)))), normalize(vec3(-.5, .7, .6))) + .12 * (n - .5); o = vec4(uCol * l * B.z, a * B.x); }"""
_DF = """#version 330
in vec2 uv; uniform sampler2D uC, uG; uniform vec4 uF; uniform vec2 uPx; out vec4 o;           // uF: focus depth, sharp half-range, strength, largest blur in px
float coc(float z){ return clamp(max(z - uF.x - uF.y, uF.x * .42 - z) / z * uF.z, 0., uF.w); }
void main(){ float z0 = texture(uG, uv).w, c0 = coc(z0); vec3 s = texture(uC, uv).rgb; float w = 1.; float R = uF.w; for (int i = 0; i < 26; i++) { float r = sqrt((float(i) + .5) / 26.) * R, a = float(i) * 2.39996; vec2 u = uv + vec2(cos(a), sin(a)) * r * uPx; float z = texture(uG, u).w, c = coc(z); if (z > z0) c = min(c, c0 * 1.3); float k = smoothstep(r - 1.5, r + .5, c); s += min(texture(uC, u).rgb, vec3(3.)) * k; w += k; } o = vec4(s / w, 1.); }"""
_BR = """#version 330
in vec2 uv; uniform sampler2D uC; uniform vec2 uD; uniform float uTh; out vec4 o; void main(){ vec3 s = vec3(0.); float w = 0.; for (int i = -7; i <= 7; i++) { float k = exp(-float(i * i) / 18.); vec3 c = texture(uC, uv + uD * float(i)).rgb; s += max(c - uTh, 0.) * k; w += k; } o = vec4(min(s / w, vec3(4.)), 1.); }"""
_FF = """#version 330
in vec2 uv; uniform sampler2D uC, uB; uniform float uTm, uExp, uVig; uniform vec3 uGrade, uFade; uniform float uFadeK; out vec4 o;
vec3 tm(vec3 x){ return clamp(x * (2.35 * x + .06) / (x * (2.2 * x + .62) + .12), 0., 1.); }
void main(){ vec3 c = texture(uC, uv).rgb + texture(uB, uv).rgb * .55; c *= uGrade * uExp; vec2 q = uv - .5; c *= 1. - uVig * dot(q, q) * 1.5; c = pow(tm(c), vec3(1. / 2.2)); float l = dot(c, vec3(.3, .59, .11)); c = mix(vec3(l), c, 1.13); c = mix(c, uFade, uFadeK); float g = fract(sin(dot(gl_FragCoord.xy + uTm * 91.7, vec2(12.9898, 78.233))) * 43758.5453); o = vec4(c + (g - .5) * .022, 1.); }"""


def _noise():
    """64^3 tiling noise: rgb its slope, a its value (0..1)."""
    r = np.random.default_rng(3); a = np.zeros((64, 64, 64), np.float32); f = np.fft.fftfreq(64) * 64; k = np.sqrt(f[:, None, None] ** 2 + f[None, :, None] ** 2 + f[None, None] ** 2)
    a = np.fft.ifftn(np.fft.fftn(r.standard_normal((64, 64, 64))) * np.where((k > 2.5) & (k < 20), 1 / np.maximum(k, 1) ** 1.9, 0)).real; a /= a.std(); g = np.stack(np.gradient(np.pad(a, 1, mode='wrap')), -1)[1:-1, 1:-1, 1:-1]; g /= g.std() * 2.6
    return np.clip(np.concatenate([g[..., ::-1] * -.5 + .5, (a / 5 + .5)[..., None]], -1) * 255, 0, 255).astype(np.uint8)


WARM = dict(key=(-.52, .80, .62), key_col=(2.05, 1.66, 1.22), sky=(.60, .54, .48), gnd=(.36, .23, .14), rim=(.7, .3, -.7), rim_col=(.75, .42, .20), points=(), exp=.90, grade=(1., 1., 1.), vig=.55, soft=.006, bg=(.20, .09, .04), blur=(None, .9, 60., 13.), fade=(1., .96, .9), fade_k=0.)


class Stage:
    def __init__(self, scale=1.):
        import moderngl as gl, sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import gl as G
        self.gl = gl; c = self.c = G.context(); self.w, self.h = int(W * scale) // 2 * 2, int(H * scale) // 2 * 2; w, h = self.w, self.h; hw, hh = w // 2, h // 2
        pr = lambda v, f: c.program(vertex_shader=v, fragment_shader=f); self.pD, self.pG, self.pM, self.pP = pr(_VS, _FD), pr(_VS, _FG), pr(_VS, _FS), pr(_PV, _PF); self.q = c.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4')); self.fs = {k: (lambda p: (p, c.vertex_array(p, [(self.q, '2f', 'p')])))(pr(_QV, s)) for k, s in dict(ao=_AO, bl=_BL, df=_DF, br=_BR, ff=_FF).items()}
        t = lambda s, n=4, d='f2': self._t(s, n, d); self.sh = c.depth_texture((2048, 2048)); self.sh.compare_func = '<='; self.sh.filter = (gl.LINEAR, gl.LINEAR); self.fSh = c.framebuffer(depth_attachment=self.sh)
        self.tG = t((hw, hh)); self.fG = c.framebuffer([self.tG], c.depth_renderbuffer((hw, hh))); self.tA, self.tA2 = t((hw, hh), 2), t((hw, hh), 2); self.fA, self.fA2 = c.framebuffer([self.tA]), c.framebuffer([self.tA2])
        self.fM = c.framebuffer([c.renderbuffer((w, h), 4, samples=4, dtype='f2')], c.depth_renderbuffer((w, h), samples=4)); self.tC, self.tF = t((w, h)), t((w, h)); self.fC, self.fF = c.framebuffer([self.tC]), c.framebuffer([self.tF]); b = (w // 6, h // 6); self.b = b; self.t1, self.t2 = t(b), t(b); self.f1, self.f2 = c.framebuffer([self.t1]), c.framebuffer([self.t2]); self.fO = c.framebuffer([c.texture((w, h), 3)])
        self.noise = c.texture3d((64, 64, 64), 4, _noise().tobytes()); self.noise.filter = (gl.LINEAR, gl.LINEAR); self.cache = {}; self.begin()

    def _t(self, s, n, d): t = self.c.texture(s, n, dtype=d); t.filter = (self.gl.LINEAR, self.gl.LINEAR); t.repeat_x = t.repeat_y = False; return t
    def begin(self): self.items = []; self.puffs = []; self.tmp = []
    def _up(self, m, keep):
        k = id(m[0])
        if keep and k in self.cache: return self.cache[k][0]
        v, i = self.c.buffer(np.ascontiguousarray(m[0], 'f4').tobytes()), self.c.buffer(np.ascontiguousarray(m[1], 'i4').tobytes()); f = '3f 3f 3f 3f 4f'; a = 'p', 'n', 'q', 'c', 'm'
        va = [self.c.vertex_array(self.pM, [(v, f, *a)], i), self.c.vertex_array(self.pG, [(v, '3f 3f 40x', 'p', 'n')], i), self.c.vertex_array(self.pD, [(v, '3f 52x', 'p')], i)]
        if keep: self.cache[k] = (va, m, v, i)
        else: self.tmp.append((va, v, i))
        return va
    def draw(self, m, at=None, keep=True, kind=0, tint=(1, 1, 1), dust=0., glow=0., alpha=1., char=0., shadow=True):
        """keep: the mesh is the same object every frame (stays on the card)."""
        self.items.append((self._up(m, keep), np.eye(4) if at is None else at, dict(uKind=kind, uTint=lin(tint), uDust=dust, uGlow=glow, uAlpha=alpha, uChar=char), shadow and kind != 4))
    def puff(self, p, r, a=1., seed=0., shade=1., tight=0.): self.puffs.append((*p, r, a, seed, shade, tight))

    def _set(self, p, **u):
        for k, v in u.items():
            if k in p:
                if isinstance(v, np.ndarray): p[k].write(v.astype('f4').tobytes())
                else: p[k].value = v
    def _full(self, k, f, tex, **u):
        p, va = self.fs[k]; f.use(); self.c.disable(self.gl.DEPTH_TEST | self.gl.BLEND | self.gl.CULL_FACE)
        for i, (n, t) in enumerate(tex.items()): t.use(i); self._set(p, **{n: i})
        self._set(p, **u); va.render(self.gl.TRIANGLE_STRIP)

    def shoot(self, cam, light=None, t=0., sweep=(0, 0, 0, 0), area=None, puff_col=(1.12, 1.04, .92)):
        gl, c = self.gl, self.c; L = dict(WARM, **(light or {})); d0 = float(np.linalg.norm(cam.at - cam.eye)); area = area or (cam.at, max(2.2, d0 * .62)); ld = unit(L['key']); e = np.asarray(area[0], float) + ld * 14; f = -ld; r = unit(np.cross(f, (0, 1, 0.01))); u = np.cross(r, f); lv = np.eye(4); lv[0, :3], lv[1, :3], lv[2, :3] = r, u, -f; lv[:3, 3] = -lv[:3, :3] @ e; lp = np.diag([1 / area[1], 1 / area[1], -2 / 27., 1.]); lp[2, 3] = -(28.) / 27.; LVP = lp @ lv
        its = [(va, m, np.linalg.inv(m[:3, :3]).T, u_, s) for va, m, u_, s in self.items if abs(np.linalg.det(m[:3, :3])) > 1e-9]; solid = [x for x in its if x[3]['uKind'] not in (4, 6) and x[3]['uAlpha'] >= 1]; clear = [x for x in its if x[3]['uKind'] in (4, 6) or x[3]['uAlpha'] < 1]; clear.sort(key=lambda x: -float((x[1][:3, 3] - cam.eye) @ cam.f))
        self.fSh.use(); self.fSh.clear(depth=1.); c.enable_only(gl.DEPTH_TEST); self._set(self.pD, uVP=LVP.T)
        for va, m, nm, uu, s in its:
            if s: self.pD['uM'].write(m.T.astype('f4').tobytes()); va[2].render()
        self.fG.use(); self.fG.clear(0, 0, 1, 60., 1.); self._set(self.pG, uVP=cam.vp.T, uEye=tuple(cam.eye), uFwd=tuple(cam.f))
        for va, m, nm, uu, s in solid + [x for x in clear if x[3]['uKind'] == 6]: self.pG['uM'].write(m.T.astype('f4').tobytes()); self.pG['uNM'].write(nm.T.astype('f4').tobytes()); va[1].render()
        ty = math.tan(cam.fov / 2); self._full('ao', self.fA, dict(uG=self.tG), uV=cam.view[:3, :3].T, uT=(ty * W / H, ty), uR=.32)
        self._full('bl', self.fA2, dict(uA=self.tA), uD=(1.5 / (self.w // 2), 0)); self._full('bl', self.fA, dict(uA=self.tA2), uD=(0, 1.5 / (self.h // 2)))
        self.fM.use(); self.fM.clear(*L['bg'], 1., depth=1.); c.enable_only(gl.DEPTH_TEST); p = self.pM; self.noise.use(0); self.sh.use(1); self.tA.use(2); P = (list(L['points']) + [((0, 0, 0), (0, 0, 0), 0)] * 4)[:4]
        self._set(p, uNoise=0, uSh=1, uA=2, uVP=cam.vp.T, uLVP=LVP.T, uEye=tuple(cam.eye), uL=tuple(ld), uLc=tuple(L['key_col']), uSky=tuple(L['sky']), uGnd=tuple(L['gnd']), uRim=tuple(unit(L['rim'])), uRimC=tuple(L['rim_col']), uRes=(self.w, self.h), uSoft=L['soft'], uSweep=tuple(sweep), uP=np.array([(*a, k) for a, b, k in P]), uPc=np.array([b for a, b, k in P]))
        def go(x):
            va, m, nm, uu, s = x; p['uM'].write(m.T.astype('f4').tobytes()); p['uNM'].write(nm.T.astype('f4').tobytes()); self._set(p, **uu); va[0].render()
        for x in solid: go(x)
        c.enable(gl.BLEND); c.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        for x in clear: go(x)
        if self.puffs:
            a = np.array(sorted(self.puffs, key=lambda q: -((np.array(q[:3]) - cam.eye) @ cam.f)), 'f4'); b = c.buffer(a.tobytes()); va = c.vertex_array(self.pP, [(self.q, '2f', 'p'), (b, '4f 4f/i', 'a', 'b')]); self.tG.use(3); self._set(self.pP, uVP=cam.vp.T, uX=tuple(cam.r), uY=tuple(cam.u), uCol=tuple(puff_col), uEye=tuple(cam.eye), uFwd=tuple(cam.f), uG=3, uNoise=0, uRes=(self.w, self.h)); self.fM.depth_mask = False; va.render(gl.TRIANGLE_STRIP, instances=len(a)); self.fM.depth_mask = True; va.release(); b.release()
        c.copy_framebuffer(self.fC, self.fM); bl = L['blur']; k = self.h / H; self._full('df', self.fF, dict(uC=self.tC, uG=self.tG), uF=(bl[0] or d0, bl[1], bl[2] * k, bl[3] * k), uPx=(1 / self.w, 1 / self.h))
        self._full('br', self.f1, dict(uC=self.tF), uD=(1 / self.b[0], 0), uTh=1.0); self._full('br', self.f2, dict(uC=self.t1), uD=(0, 1 / self.b[1]), uTh=0.)
        self._full('ff', self.fO, dict(uC=self.tF, uB=self.t2), uTm=float(t % 7), uExp=L['exp'], uVig=L['vig'], uGrade=tuple(L['grade']), uFade=tuple(L['fade']), uFadeK=L['fade_k'])
        im = np.frombuffer(self.fO.read(components=3), np.uint8).reshape(self.h, self.w, 3)[::-1, :, ::-1].copy()
        for va, v, i in self.tmp: [x.release() for x in va]; v.release(); i.release()
        self.begin(); return im
