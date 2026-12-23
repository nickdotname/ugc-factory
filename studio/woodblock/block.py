"""The block cutter's bench: knife-cut shapes, tapered key lines, colour blocks set down a hair off, bokashi, wood grain. numpy + a page of C (press.c).

A `Cut` is a place on the sheet: a matrix and the layer it belongs to. Every fill first leaves its own white (so the colour's misregistration shows as a
sliver of paper) and rubs out the key lines behind it; every line goes on the key block, which is printed last."""
import ctypes, hashlib, math, os, shutil, subprocess, tempfile
from functools import lru_cache
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); W, H = 1080, 1920; TAU = 2 * math.pi
f32, u8 = np.float32, np.uint8


def _lib():
    src = os.path.join(HERE, 'press.c'); key = hashlib.sha1(open(src, 'rb').read()).hexdigest()[:12]; so = os.path.join(tempfile.gettempdir(), 'woodblock-%d-%s.so' % (os.getuid(), key))
    if not os.path.exists(so):
        tmp = '%s.%d' % (so, os.getpid()); subprocess.run([next((c for c in ('gcc', 'cc', 'clang') if shutil.which(c)), 'gcc'), '-O3', '-ffast-math', '-march=native', '-shared', '-fPIC', '-o', tmp, src, '-lm'], check=True); os.replace(tmp, so)
    return ctypes.CDLL(so)


LIB = _lib()
def _p(a): return a.ctypes.data_as(ctypes.c_void_p) if a is not None else None
def _hex(s): return np.array([int(s[i:i + 2], 16) for i in (4, 2, 0)], f32)


# our own box of colours: indigo and vermilion lead, the rest are quiet
C = {k: _hex(v) for k, v in dict(
    paper='f1e4c6', white='f8efd9', ink='1d2338', night='1f2c50', indigo='2b4a80', blue='4f83ab', sky='9cc3c4', pale='cfdcc9', red='cf3f2a', pink='eaa08c', rose='f3cdb8',
    gold='e0a63a', straw='efd08a', green='5f8a5c', moss='35594b', brown='7a4a30', dark='43302e', skin='f3cfa6', blush='e79a78', grey='a9aca0', plum='71405a').items()}
# where each colour block sits against the key block, in pixels
REG = dict(red=(3.4, -2.2), pink=(3.4, -2.2), rose=(3, -2), indigo=(-2.6, 2.4), night=(-2.6, 2.4), blue=(-3, -1.8), sky=(2, 3), gold=(3.2, 2.6), straw=(3.2, 2.6), green=(-3.4, 1.6), moss=(-3.4, 1.6), brown=(2.6, 3), dark=(2.6, 3), skin=(-2, -2.6))


# ---- numbers ----
def cl(x, a=0., b=1.): return a if x < a else b if x > b else x
def mix(a, b, k): return a + (b - a) * k
def ss(t, a, b): x = cl((t - a) / (b - a)) if b != a else float(t >= a); return x * x * (3 - 2 * x)
def out(t, a, b): return 1 - (1 - cl((t - a) / (b - a))) ** 3
def back(t, a, b, s=1.9): x = cl((t - a) / (b - a)) - 1; return 1 + (s + 1) * x ** 3 + s * x * x
def ink_(a, b, k): return C[a] * (1 - k) + C[b] * k
def hsh(*a): return (math.sin(sum((v + 1.37) * k for v, k in zip(a, (12.9898, 78.233, 37.719, 9.151)))) * 43758.5453) % 1


# ---- curves ----
def sm(pts, closed=True, n=7):
    """a curve through the points (centripetal enough for hand-placed points)"""
    p = np.asarray(pts, f32); k = len(p)
    q = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    m = k if closed else k - 1; t = np.linspace(0, 1, n, endpoint=False, dtype=f32)[:, None]; o = []
    a, b, c, d = q[:m, None], q[1:m + 1, None], q[2:m + 2, None], q[3:m + 3, None]; t = t[None]
    r = .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3); r = r.reshape(-1, 2)
    return r if closed else np.vstack([r, p[-1:]])
def ell(x, y, a, b=None, n=36, r=0., t0=0., t1=TAU):
    b = a if b is None else b; th = np.linspace(t0, t1, n, endpoint=abs(t1 - t0 - TAU) > 1e-3); c, s = math.cos(r), math.sin(r); u, v = a * np.cos(th), b * np.sin(th)
    return np.stack([x + u * c - v * s, y + u * s + v * c], 1).astype(f32)
def spiral(x, y, r, turns=1.6, a0=0., d=1, n=30):
    th = np.linspace(0, TAU * turns, n); q = r * (1 - th / th[-1]) ** .8 + r * .06; return np.stack([x + q * np.cos(a0 + d * th), y + q * np.sin(a0 + d * th)], 1).astype(f32)
def along(p, n):
    p = np.asarray(p, f32); d = np.hypot(*np.diff(p, axis=0).T); s = np.concatenate([[0], np.cumsum(d)]); u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], 1).astype(f32)
def normals(p):
    t = np.gradient(p, axis=0); l = np.hypot(t[:, 0], t[:, 1])[:, None] + 1e-6; t = t / l; return np.stack([-t[:, 1], t[:, 0]], 1)
def tape(p, w):
    """a band along p; w: half widths"""
    n = normals(p) * np.asarray(w, f32).reshape(-1, 1); return np.vstack([p + n, (p - n)[::-1]])


# ---- lettering: a fat face cut again with a flat knife ----
@lru_cache(None)
def _face():
    from fontTools.ttLib import TTFont
    f = TTFont(os.path.join(HERE, '..', '..', 'fonts', FACE)); return f, f.getGlyphSet(), f.getBestCmap(), 1 / f['head'].unitsPerEm
FACE = 'BagelFatOne-Regular.ttf'
@lru_cache(None)
def glyph(ch):
    """(contours in em, advance): curves become a few straight cuts"""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    f, gs, cm, u = _face(); g = gs[cm[ord(ch)]]; pen = DecomposingRecordingPen(gs); g.draw(pen); o, cur = [], []
    for op, a in pen.value:
        if op == 'moveTo': cur = [a[0]]
        elif op == 'lineTo': cur.append(a[0])
        elif op == 'qCurveTo':
            pts = list(a); p0 = cur[-1]
            for i, c in enumerate(pts[:-1]):
                e = pts[-1] if i == len(pts) - 2 else ((c[0] + pts[i + 1][0]) / 2, (c[1] + pts[i + 1][1]) / 2)
                for t in np.linspace(0, 1, 9)[1:]: cur.append(((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * c[0] + t * t * e[0], (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * c[1] + t * t * e[1]))
                p0 = e
        elif op == 'curveTo':
            p0, (b, c, e) = cur[-1], a
            for t in np.linspace(0, 1, 13)[1:]: cur.append(tuple((1 - t) ** 3 * p0[k] + 3 * t * (1 - t) ** 2 * b[k] + 3 * t * t * (1 - t) * c[k] + t ** 3 * e[k] for k in (0, 1)))
        elif op in ('closePath', 'endPath'):
            if len(cur) > 2: o.append(_knife(np.array(cur, f32) * [u, -u]))
    return o, g.width * u
def _knife(p, tol=.0125):
    import cv2
    q = cv2.approxPolyDP((p * 4096).astype(np.int32).reshape(-1, 1, 2), tol * 4096, True).reshape(-1, 2).astype(f32) / 4096; return q


# ---- the sheet ----
@lru_cache(None)
def _wood(N=1024):
    """grain (cherry, sawn along the board) and paper fibre, both tiling"""
    r = np.random.RandomState(7); fy, fx = np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N), indexing='ij')
    def noise(sx, sy, s): z = np.fft.ifft2(np.fft.fft2(np.random.RandomState(s).randn(N, N)) * np.exp(-((fx * sx) ** 2 + (fy * sy) ** 2) * 20)).real; return z / z.std()
    y = np.arange(N)[:, None] / N; w = noise(150, 26, 1) * .75 + noise(60, 12, 2) * .12; ring = np.abs(np.sin(math.pi * (y * 30 + w * 1.5))) ** 3.0
    pore = np.clip(noise(26, .7, 3) - 1.0, 0, 1.6) / 1.6; blot = np.clip(noise(26, 26, 4) * .5 + .5, 0, 1)
    g = np.clip(.12 + .55 * ring + .5 * pore + .22 * blot, 0, 1); fib = np.clip(.5 + .16 * noise(.8, .8, 5) + .14 * noise(14, 1.4, 6) + .12 * noise(1.4, 11, 8), 0, 1)
    return (g * 255).astype(u8).copy(), (fib * 255).astype(u8).copy()


class Sheet:
    def __init__(s, t=0.):
        s.im = np.zeros((H, W, 6), u8); s.im[..., :3] = C['paper']; s.clip = np.zeros((H, W), u8); s.use = 0; s.t = t; s.step = int(t * 12 + 1e-6); s.off = np.zeros((256, 3), f32); s.off[:, 2] = 1; s.np = 0
        s.plates = {}; s.inkop = 1.; s.reg = 1.; s.swap = {}
    def cut(s, x=0, y=0, k=1., r=0., grain=.34):
        """a new layer of the scroll, its wood moving with it"""
        s.np += 1; s.off[s.np] = (x, y, 1 / max(.35, min(k, 3))); c, q = math.cos(r) * k, math.sin(r) * k; return Cut(s, np.array([[c, -q, x], [q, c, y]], np.float64), s.np, grain)
    def pull(s, vig=.12, ink='ink'):
        g, f = _wood(); o = np.empty((H, W, 3), u8); im = np.ascontiguousarray(s.im); LIB.pull(_p(im), _p(o), W, H, _p(g), _p(f), 1024, _p(s.off), _p(C['paper']), _p(C[ink]), ctypes.c_float(vig)); return o


class Cut:
    def __init__(s, sh, m, plane, grain): s.sh, s.m, s.plane, s.gr = sh, m, plane, grain; s.k = math.sqrt(abs(m[0, 0] * m[1, 1] - m[0, 1] * m[1, 0]))
    def at(s, x=0, y=0, k=1., r=0., kx=None, ky=None, skew=0.):
        a, b = (k if kx is None else kx), (k if ky is None else ky); c, q = math.cos(r), math.sin(r); n = np.array([[c * a, -q * b + skew * c * b, x], [q * a, c * b + skew * q * b, y], [0, 0, 1]])
        return Cut(s.sh, s.m @ n, s.plane, s.gr)
    def px(s, p): p = np.asarray(p, np.float64); return (p @ s.m[:, :2].T + s.m[:, 2]).astype(f32)
    def _go(s, polys, col, mode, dx=0, dy=0, op=1., bok=None, gr=None):
        q = np.ascontiguousarray(np.vstack(polys), f32); cnt = np.array([len(p) for p in polys], np.int32); lo, hi = q.min(0), q.max(0)
        if hi[0] < -4 or hi[1] < -4 or lo[0] > W + 4 or lo[1] > H + 4: return
        c1 = C[col] if isinstance(col, str) else np.asarray(col, f32) if col is not None else None; c2 = g = None
        if bok: c2 = bok[0]; c2 = np.ascontiguousarray(C[c2] if isinstance(c2, str) else c2, f32); g = np.ascontiguousarray(s.px([bok[1], bok[2]]).reshape(-1), f32)
        gr = int(cl(s.gr if gr is None else gr) * 255); F = ctypes.c_float; I = ctypes.c_int; c1 = np.ascontiguousarray(c1, f32) if c1 is not None else None
        LIB.fill(_p(s.sh.im), W, H, _p(s.sh.clip), I(s.sh.use), _p(q), _p(cnt), I(len(cnt)), F(dx), F(dy), _p(c1), _p(c2), _p(g), F(op), I(s.plane), I(gr), I(mode))
    # -- colour --
    def fill(s, pts, col, bok=None, white=True, op=1., gr=None):
        """one shape on one colour block. pts: a shape or a list of shapes (holes by winding). bok: (colour at the far end, from, to)"""
        P = [s.px(p) for p in (pts if isinstance(pts, list) and np.ndim(pts[0]) == 2 else [pts])]; sh = s.sh; nm = col if isinstance(col, str) else None
        if sh.swap and nm in sh.swap: nm = col = sh.swap[nm]
        if bok and isinstance(bok[0], str) and bok[0] in sh.swap: bok = (sh.swap[bok[0]],) + tuple(bok[1:])
        pl = sh.plates.get(nm, 1.) if sh.plates else 1.
        if white: s._go(P, 'paper', 3, op=op, gr=0)
        if pl <= 0: return
        dx, dy = REG.get(nm, (0, 0)); s._go(P, col, 1, dx * sh.reg, dy * sh.reg, op * pl, bok, gr)
    # -- the key block --
    def line(s, p, w=5., a=.25, b=.1, op=1.):
        """a cut line: thick in the middle, a and b its ends. Drawn afresh twelve times a second, a hair differently"""
        p = s.px(p); n = len(p)
        if n < 2: return
        u = np.linspace(0, 1, n); sh = np.minimum(np.minimum(a + (1 - a) * np.clip(u / .35, 0, 1) ** .7, b + (1 - b) * np.clip((1 - u) / .45, 0, 1) ** .7), 1); ww = w * s.k * .5 * sh
        ww = ww * (1 + .16 * np.sin(u * 9 + hsh(n, w) * 40 + s.sh.step * 2.1)); s._go([tape(p, np.maximum(ww, .35))], None, 4, op=op * s.sh.inkop)
    def ink(s, pts, op=1.): s._go([s.px(p) for p in (pts if isinstance(pts, list) and np.ndim(pts[0]) == 2 else [pts])], None, 4, op=op * s.sh.inkop)
    def edge(s, pts, w=5.):
        """the outline of a closed shape, swelling on its shadow side"""
        p = s.px(pts); p = np.vstack([p, p[:2]]); n = normals(p); sw = 1 - .42 * (n @ np.array([.55, .83], f32)) * (1 if _area(p) > 0 else -1); s._go(_strip(p, n * (w * s.k * .5 * sw)[:, None]), None, 4, op=s.sh.inkop)
    def shape(s, pts, col, w=5., bok=None, gr=None): s.fill(pts, col, bok, gr=gr); s.edge(pts, w)
    # -- a window: what follows prints only inside --
    def window(s, pts): s.sh.clip[:] = 0; s._go([s.px(p) for p in (pts if isinstance(pts, list) else [pts])], None, 8); s.sh.use = 1
    def full(s): s.sh.use = 0


def _area(p): return float(np.sum(p[:-1, 0] * p[1:, 1] - p[1:, 0] * p[:-1, 1]))
def _strip(p, d):
    """a closed line as short overlapping pieces, wound one way"""
    o = []; n = len(p); st = max(2, min(12, n // 3))
    for i in range(0, n - 1, st): a, b = p[i:i + st + 1], d[i:i + st + 1]; o.append(np.vstack([a + b, (a - b)[::-1]]))
    return o


# ---- words ----
def width(txt, size, gap=.0): return sum(glyph(c)[1] + gap for c in txt) * size - gap * size
def letters(txt, size, gap=.0):
    """[(char, contours centred on the letter's foot, x of its centre)] with the word centred on 0"""
    x = -width(txt, size, gap) / 2; o = []
    for c in txt:
        q, a = glyph(c)
        if q: o.append((c, [(p - [a / 2, 0]) * size for p in q], x + a * size / 2))
        x += (a + gap) * size
    return o
