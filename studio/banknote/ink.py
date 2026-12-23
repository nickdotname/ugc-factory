"""The engraver's bench: shapes cut in lines, guilloche, lettering, foil. numpy + OpenCV + a page of C (engrave.c), no browser, no GPU.

Everything is points in a scene's own units, sent through the plate's matrix (camera, limb, perspective), so a line stays a line at any zoom.
Shading is by line only: a shape has a height (a pillow from its own outline), the light finds its dark side, and lines there swell and cross."""
import ctypes, hashlib, math, os, shutil, subprocess, tempfile
from contextlib import contextmanager
from functools import lru_cache
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
INK, DEEP, MID, LEAF, PALE, PAPER, WHITE = (10, 46, 36), (6, 30, 26), (58, 116, 88), (132, 176, 134), (190, 212, 172), (232, 234, 208), (250, 250, 236)
f32, u8 = np.float32, np.uint8


def _lib():
    src = os.path.join(HERE, 'engrave.c'); key = hashlib.sha1(open(src, 'rb').read()).hexdigest()[:12]; so = os.path.join(tempfile.gettempdir(), 'banknote-%d-%s.so' % (os.getuid(), key))
    if not os.path.exists(so):
        tmp = '%s.%d' % (so, os.getpid()); subprocess.run([next((c for c in ('gcc', 'cc', 'clang') if shutil.which(c)), 'gcc'), '-O3', '-ffast-math', '-funroll-loops', '-march=native', '-shared', '-fPIC', '-o', tmp, src, '-lm'], check=True); os.replace(tmp, so)
    return ctypes.CDLL(so)


L = _lib()
def _p(a): return a.ctypes.data_as(ctypes.c_void_p) if a is not None else None
def _i(*v): return [ctypes.c_int(int(x)) for x in v]


# ---- numbers ----
def cl(x, a=0., b=1.): return a if x < a else b if x > b else x
def mix(a, b, k): return a + (b - a) * k
def ss(t, a, b): x = cl((t - a) / (b - a)) if b != a else float(t >= a); return x * x * (3 - 2 * x)
def eo(t, a, b): return 1 - (1 - cl((t - a) / (b - a))) ** 3                       # arrives fast, settles
def ei(t, a, b): return cl((t - a) / (b - a)) ** 3                                 # winds up, leaves fast
def back(t, a, b, k=1.9): x = cl((t - a) / (b - a)) - 1; return 1 + (k + 1) * x ** 3 + k * x * x      # past the mark and back
def ring(t, a, f=5., d=6.): return 0. if t < a else math.exp(-d * (t - a)) * math.sin(6.2832 * f * (t - a))     # a struck thing
def rnd(*k): return (math.sin(sum((i + 1) * 12.9898 * float(v) for i, v in enumerate(k)) + 4.1) * 43758.5453) % 1.
def rgbmix(a, b, k): return tuple(mix(x, y, k) for x, y in zip(a, b))


# ---- points ----
def pts(*a): return np.array(a, f32).reshape(-1, 2)
def ell(x, y, rx, ry=None, n=48, a0=0., a1=360., rot=0.):
    a = np.radians(np.linspace(a0, a1, n, endpoint=(a1 - a0) % 360 != 0)); ry = rx if ry is None else ry; r = math.radians(rot); u, v = rx * np.cos(a), ry * np.sin(a)
    return np.stack([x + u * math.cos(r) - v * math.sin(r), y + u * math.sin(r) + v * math.cos(r)], 1).astype(f32)
def curve(p, closed=True, n=8):
    """A smooth line through the points (Catmull-Rom)."""
    p = np.asarray(p, f32).reshape(-1, 2); q = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    t = np.linspace(0, 1, n, endpoint=False, dtype=f32)[None, :, None]; a, b, c, d = q[:-3, None], q[1:-2, None], q[2:-1, None], q[3:, None]
    o = .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3); o = o.reshape(-1, 2)
    return o if closed else np.vstack([o, p[-1:]])
def rect(x, y, w, h, r=0.):
    if r <= 0: return pts(x, y, x + w, y, x + w, y + h, x, y + h)
    return np.vstack([ell(x + (w - r if i in (0, 3) else r), y + (h - r if i in (0, 1) else r), r, n=7, a0=90 * i, a1=90 * i + 90) for i in range(4)])
def tube(p, w, n=6):
    """A limb: a smooth middle line with a width at every point."""
    m = curve(p, False, n); k = np.interp(np.linspace(0, 1, len(m)), np.linspace(0, 1, len(w)), w)[:, None]; d = np.gradient(m, axis=0); d /= np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-6; q = np.stack([-d[:, 1], d[:, 0]], 1) * k * .5
    a = math.degrees(math.atan2(d[-1, 1], d[-1, 0])); b = math.degrees(math.atan2(d[0, 1], d[0, 0])); return np.vstack([m - q, ell(m[-1, 0], m[-1, 1], k[-1, 0] * .5, n=7, a0=a - 90, a1=a + 90)[1:-1], (m + q)[::-1], ell(m[0, 0], m[0, 1], k[0, 0] * .5, n=7, a0=b + 90, a1=b + 270)[1:-1]]).astype(f32)
def star(x, y, r, k=4, q=.2, rot=0.): a = np.radians(np.arange(2 * k) * 180. / k + rot - 90); s = np.where(np.arange(2 * k) % 2, r * q, r); return np.stack([x + s * np.cos(a), y + s * np.sin(a)], 1).astype(f32)
def bend(x0, y0, x1, y1, l, side):
    """Where the elbow goes: two bones of length l from shoulder to hand."""
    dx, dy = x1 - x0, y1 - y0; d = math.hypot(dx, dy) + 1e-6; h = math.sqrt(max(0, l * l - d * d / 4)); return (x0 + x1) / 2 - dy / d * h * side, (y0 + y1) / 2 + dx / d * h * side


# ---- letters ----
@lru_cache(None)
def _font(name):
    from fontTools.ttLib import TTFont
    f = TTFont(os.path.join(HERE, name)); return f, f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm
@lru_cache(None)
def glyph(ch, name='holtwood-one-sc-latin-400-normal.woff2'):
    """(contours in ems, advance)"""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    f, gs, cm, u = _font(name); g = gs[cm[ord(ch)]]; pen = DecomposingRecordingPen(gs); g.draw(pen); out, cur = [], []
    for op, a in pen.value:
        if op == 'moveTo': cur = [a[0]]
        elif op == 'lineTo': n = max(1, int(math.dist(cur[-1], a[0]) / 60)); q = cur[-1]; cur += [(mix(q[0], a[0][0], k / n), mix(q[1], a[0][1], k / n)) for k in range(1, n + 1)]
        elif op == 'qCurveTo':
            a = list(a)
            for i in range(len(a) - 1):
                e = a[i + 1] if i == len(a) - 2 else ((a[i][0] + a[i + 1][0]) / 2, (a[i][1] + a[i + 1][1]) / 2); s, c = cur[-1], a[i]; cur += [((1 - k) ** 2 * s[0] + 2 * k * (1 - k) * c[0] + k * k * e[0], (1 - k) ** 2 * s[1] + 2 * k * (1 - k) * c[1] + k * k * e[1]) for k in (.25, .5, .75, 1.)]
        elif op == 'curveTo': s = cur[-1]; cur += [tuple((1 - k) ** 3 * s[j] + 3 * k * (1 - k) ** 2 * a[0][j] + 3 * k * k * (1 - k) * a[1][j] + k ** 3 * a[2][j] for j in (0, 1)) for k in (.2, .4, .6, .8, 1.)]
        elif op in ('closePath', 'endPath') and len(cur) > 2: out.append(np.array(cur, f32) / u * [1, -1]); cur = []
    return [o.astype(f32) for o in out], g.width / u
def width(s, size, track=0.): return sum(glyph(c)[1] * size + track for c in s) - track


# ---- the plate ----
class Plate:
    def __init__(s, t=0., ground=PAPER): s.C = np.empty((H, W, 3), f32); s.C[:] = ground; s.t = t; s.m = np.eye(3); s.clip = None; s.boil = int(t * 12)
    @contextmanager
    def at(s, x=0., y=0., k=1., rot=0., sx=1., sy=1., ax=0., ay=0., skew=0.):
        """Units with their zero at x, y, turned and scaled; ax, ay: the point of the thing that sits there."""
        o = s.m; r = math.radians(rot); c, n = math.cos(r), math.sin(r); a = np.array([[c * k * sx, (-n + skew * c) * k * sy, x], [n * k * sx, (c + skew * n) * k * sy, y], [0, 0, 1.]]); s.m = o @ a @ np.array([[1, 0, -ax], [0, 1, -ay], [0, 0, 1.]])
        try: yield s
        finally: s.m = o
    @contextmanager
    def lean(s, x, y, px=0., py=0.):
        """Tip the plane about x, y: px, py are the pull of perspective per 1000 units."""
        o = s.m; s.m = o @ np.array([[1, 0, x], [0, 1, y], [0, 0, 1.]]) @ np.array([[1, 0, 0], [0, 1, 0], [px / 1000, py / 1000, 1.]]) @ np.array([[1, 0, -x], [0, 1, -y], [0, 0, 1.]])
        try: yield s
        finally: s.m = o
    @contextmanager
    def window(s, p):
        """Only inside this outline."""
        o = s.clip; m = np.zeros((H, W), u8); cv2.fillPoly(m, [s._fix(s.to(p))], 255, cv2.LINE_AA, 4); s.clip = m if o is None else cv2.min(m, o)
        try: yield s
        finally: s.clip = o
    def to(s, p): p = np.asarray(p, f32).reshape(-1, 2); q = p @ s.m[:2, :2].T + s.m[:2, 2]; w = p @ s.m[2, :2] + s.m[2, 2]; return (q / np.maximum(w, .02)[:, None]).astype(f32)
    @staticmethod
    def _fix(p): return np.round(np.clip(p, -9000, 9000) * 16).astype(np.int32)
    def k(s, x=0., y=0.):
        """(scale, turn) of the plate about a point"""
        a, b, c = s.to(pts(x, y, x + 1, y, x, y + 1)).astype(float); return math.sqrt(abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) + 1e-9), math.atan2(b[1] - a[1], b[0] - a[0])
    def shape(s, p, tint=PAPER, ink=INK, per=7., ang=35., bul=.5, r=40., bias=-.08, con=1.0, xt=.5, xang=None, lw=3., soft=0., foil=0., mode=0, o=None, alpha=1., sh=.12, light=(-.5, -.62, .95), steep=1., edge=None, closed=True):
        """A shape cut in lines. per: distance of the lines, ang: their run, bul: how far they bow over the body, r: how far in from the edge the body still rises,
        bias/con: ink on the lit side / added in the shade, xt: from this darkness a second set crosses, lw: outline (heavier in the shade), soft: no edge, fades in over this depth."""
        P = [s.to(q) for q in (p if isinstance(p, list) else [p])]; A = np.vstack(P); k, rot = s.k(*np.vstack(p if isinstance(p, list) else [p]).mean(0)); g = int(lw * k + 3)
        x0, y0, x1, y1 = max(0, int(A[:, 0].min()) - g), max(0, int(A[:, 1].min()) - g), min(W, int(A[:, 0].max()) + g + 1), min(H, int(A[:, 1].max()) + g + 1); w, h = x1 - x0, y1 - y0
        if w < 2 or h < 2: return
        M = np.zeros((h, w), u8); cv2.fillPoly(M, [s._fix(q - [x0, y0]) for q in P], 255, cv2.LINE_AA, 4); rr = max(1.5, r * k)
        E = None
        if lw > 0:
            E = np.zeros((h, w), u8); q = (A - [x0, y0]).astype(f32); q = np.ascontiguousarray(q); ww = np.full(len(q), max(.8, lw * k), f32); L.wire(_p(E), w, h, _p(q), _p(ww), _p(np.array([len(a) for a in P], np.int32)), len(P), 1)
            d = lw * k * .8; c = cv2.subtract(M, cv2.warpAffine(M, f32([[1, 0, -d * .7], [0, 1, -d * .8]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)); E = cv2.max(E, c); M = cv2.max(M, E)
        D = cv2.distanceTransform((M > 127).astype(u8), cv2.DIST_L2, 3); b = np.minimum(D / rr, 1); Z = rr * steep * np.sqrt(np.maximum(0, 1 - (1 - b) ** 2)); q = max(3, int(rr * .3) | 1)
        if q < 90: Z = cv2.blur(cv2.blur(Z, (q, q)), (q, q))
        else: z = cv2.resize(Z, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); q = max(3, q // 4 | 1); Z = cv2.resize(cv2.blur(cv2.blur(z, (q, q)), (q, q)), (w, h))
        if s.clip is not None:
            M = cv2.multiply(M, s.clip[y0:y1, x0:x1], scale=1 / 255.)
        a = math.radians(ang + 90) + rot; e = math.radians((ang + 62 if xang is None else xang) + 90) + rot; O = s.to(pts(*(o or np.vstack(p if isinstance(p, list) else [p])[0])))[0]; nl = math.sqrt(sum(v * v for v in light))
        v = np.array([*ink, *(tint or (-1, -1, -1)), max(2.6, per * k), ax_(a, mode, ang), math.sin(a), bul, *[u / nl for u in light], bias, con, xt, math.cos(e), math.sin(e), soft * k, O[0], O[1], mode, alpha, sh, foil and 1., foil], f32)
        L.engrave(_p(s.C), *_i(W, H), _p(M), _p(D), _p(np.ascontiguousarray(Z)), _p(E), *_i(x0, y0, w, h), _p(v))
    def flat(s, p, col, alpha=1., foil=0.): s.shape(p, col, col, per=20, bias=0, con=0, lw=0, r=2, alpha=alpha, foil=foil, sh=0)
    def rules(s, lines, w=2., ink=INK, alpha=1., closed=False, foil=0.):
        """Many lines at once, one ink where they cross. w: a width, or a width for every point of every line."""
        P = [s.to(q) for q in lines]; k = s.k(*lines[0][0])[0]
        if not P: return
        A = np.zeros((H, W), u8); ln = np.array([len(q) for q in P], np.int32); B = np.ascontiguousarray(np.vstack(P)); ww = np.full(len(B), w * k, f32) if np.isscalar(w) else np.ascontiguousarray(np.concatenate(w).astype(f32) * k)
        L.wire(_p(A), *_i(W, H), _p(B), _p(ww), _p(ln), *_i(len(P), closed))
        if s.clip is not None: A = cv2.multiply(A, s.clip, scale=1 / 255.)
        L.ink(_p(s.C), _p(A), *_i(W, H), _p(np.array([*ink, alpha, foil and 1., foil], f32)))
    def line(s, p, w=3., ink=INK, alpha=1., closed=False, foil=0.):
        """One pen line; w may be a list of widths along it."""
        p = np.asarray(p, f32).reshape(-1, 2); s.rules([p], w if np.isscalar(w) else [np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(w)), w)], ink, alpha, closed, foil)
    def field(s, U, T, per, ink=INK, x0=0, y0=0):
        h, w = T.shape; T = T.astype(f32)
        if s.clip is not None: T = T * (s.clip[y0:y0 + h, x0:x0 + w] / f32(255))
        L.field(_p(s.C), *_i(W, H), _p(np.ascontiguousarray(U.astype(f32))), _p(np.ascontiguousarray(T)), *_i(x0, y0, w, h), _p(np.array([*ink, per], f32)))
    def letter(s, ch, x, y, size, k=1., rot=0., sx=1., sy=1., face=PAPER, ink=INK, deep=.085, foil=0., line=True, dx=.8, dy=1., lw=None):
        """One engraved capital, its block shade falling to the lower right. x: its middle, y: its foot."""
        if ch == ' ' or k <= .01: return
        G, a = glyph(ch); G = [(g - [a / 2, 0]) * size for g in G]; n = 1 if deep <= 0 else max(2, min(26, int(deep * size * k * s.k(x, y)[0] / 2.2) + 1)); lw = max(2., size * .016) if lw is None else lw
        with s.at(x, y, k, rot, sx, sy):
            if deep > 0:
                d = deep * size; Q = [s.to(g + [dx * d * j / n, dy * d * j / n]) for j in range(1, n + 1) for g in G]; A = np.vstack(Q); x0, y0, x1, y1 = [int(v) for v in (max(0, A[:, 0].min() - 3), max(0, A[:, 1].min() - 3), min(W, A[:, 0].max() + 4), min(H, A[:, 1].max() + 4))]
                if x1 > x0 + 1 and y1 > y0 + 1:
                    M = np.zeros((y1 - y0, x1 - x0), u8); m = len(G)
                    for j in range(0, len(Q), m): t = np.zeros_like(M); cv2.fillPoly(t, [s._fix(q - [x0, y0]) for q in Q[j:j + m]], 255, cv2.LINE_AA, 4); M = cv2.max(M, t)
                    if s.clip is not None: M = cv2.multiply(M, s.clip[y0:y1, x0:x1], scale=1 / 255.)
                    c = s.C[y0:y1, x0:x1]; c += (np.array(ink, f32) - c) * (M[..., None] / f32(255))
            s.shape(G, face, ink, per=max(4.5, size * .036), ang=0, bul=0, r=size * .07, bias=-.1, con=1.05 if line else 0, xt=2, lw=lw, foil=foil, sh=.05)
    def word(s, txt, x, y, size, t0=None, fit=None, land=.13, gap=.028, face=PAPER, ink=INK, foil=0., deep=.085, frm=(0, -90), line=True, lw=None, arc=0., track=0., wob=0., jump=None, at=None):
        """A word set about x on its foot y; its letters are slammed in one after another from t0 (seconds of the film) on. fit: greatest width."""
        w = width(txt, size, track)
        if fit and w > fit: size *= fit / w; track *= fit / w; w = fit
        cx = x - w / 2
        for i, c in enumerate(txt):
            a = glyph(c)[1] * size; u = cx + a / 2; cx += a + track; f = (u - x) / (w / 2 + 1e-6); T = (t0 or 0) + i * gap if at is None else at[i]
            if t0 is None and at is None: k, off, q = 1., 0., 0.
            else:
                if s.t < T: continue
                k = 1 + 1.1 * (1 - eo(s.t, T, T + land)); off = 1 - eo(s.t, T, T + land); q = ring(s.t, T + land * .6, 5.5, 9)
            yy = y - arc * (1 - f * f) + off * frm[1] + (jump(i, s.t) if jump else 0) + wob * size * .02 * math.sin(s.t * 9 + i * 1.3)
            s.letter(c, u + off * frm[0], yy, size, k, f * arc * .1 + off * (rnd(i, len(txt)) - .5) * 40 + wob * 1.6 * math.sin(s.t * 7 + i * 2.1), 1 + q * .12, 1 - q * .16, face, ink, deep, foil, line, lw=lw)
        return size
    def finish(s, vg=.22, grain=None):
        O = np.empty((H, W, 3), u8); G = _grain(s.boil % 3); L.finish(_p(s.C), _p(G), *_i(W, H), ctypes.c_float(0), ctypes.c_float(vg), _p(O)); return O


def ax_(a, mode, ang): return 1. if mode == 1 else round(ang) / 6.2831853 if mode == 3 else math.cos(a)      # mode 1: a spiral; 3: `ang` rays
@lru_cache(None)
def _grain(k):
    r = np.random.default_rng(5); g = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(f32), (0, 0), 1.1) * .03 + cv2.resize(r.normal(0, 1, (H // 24, W // 24)).astype(f32), (W, H), interpolation=cv2.INTER_CUBIC) * .012; g = (g, g[::-1], g[:, ::-1])[k]; return np.ascontiguousarray((1 + g).astype(f32))
@lru_cache(None)
def grid(): y, x = np.mgrid[0:H, 0:W].astype(f32); return x, y


# ---- guilloche: the lathe's own work ----
@lru_cache(256)
def _rosette(r0, r1, n, k, m, amp, tw, pts_n):
    a = np.linspace(0, 2 * np.pi, pts_n, endpoint=False, dtype=f32); out = []
    for i in range(k):
        f = i / k; q = f * 2 * np.pi; r = (r0 + r1) / 2 + (r1 - r0) / 2 * np.sin(n * a + q) * (1 - amp + amp * np.cos(m * a)); b = a + tw * f; out.append(np.stack([r * np.cos(b), r * np.sin(b)], 1))
    return out
def rosette(p, x, y, r0, r1, n=12, k=10, m=3, amp=.25, w=1.6, rot=0., ink=INK, foil=0., alpha=1., q=420, tw=0.):
    """A band of waves between two radii, k strands out of step."""
    with p.at(x, y, 1, rot): p.rules(_rosette(float(r0), float(r1), n, k, m, amp, tw, q), w, ink, alpha, True, foil)
def ribbon(p, a, b, h, n=9, k=7, w=1.6, ph=0., ink=INK, alpha=1., foil=0.):
    """A braided border from a to b."""
    a, b = np.array(a, f32), np.array(b, f32); d = b - a; l = float(np.hypot(*d)); d /= l; e = np.array([-d[1], d[0]], f32); u = np.linspace(0, 1, max(24, int(l / 7)), dtype=f32)
    p.rules([a + d * (u * l)[:, None] + e * (h / 2 * np.sin(6.2832 * (n * u + i / k) + ph) * (.62 + .38 * np.cos(6.2832 * n / 3 * u + 1.)))[:, None] for i in range(k)], w, ink, alpha, False, foil)
def weave(p, per=46., amp=15., w=1.1, ink=PALE, ph=0., y0=0., y1=H, x0=0., x1=W, alpha=1.):
    """The tint under everything: two families of waves."""
    x = np.arange(x0, x1 + 24, 24, dtype=f32); p.rules([np.stack([x, y + s * amp * np.sin(x / 95 * s + y * .013 + ph)], 1).astype(f32) for y in np.arange(y0, y1 + per, per) for s in (1, -1)], w, ink, alpha)
