"""Leaded glass, drawn in cairo. One premultiplied ARGB surface: alpha 1 = glass (its colour is what the light becomes), alpha 0 = lead.
A window is 1000 x 1500, y down. Every shape is cut into panes (Voronoi, rays or none), each pane its own pull of glass."""
import contextlib, math, os
from functools import lru_cache
import numpy as np, cairocffi as cairo

HERE = os.path.dirname(os.path.abspath(__file__)); FONT = os.path.join(HERE, '..', '..', 'fonts', 'GermaniaOne-Regular.ttf')
W, H, TAU = 1000, 1500, math.tau
RUBY, COBALT, EMER, AMBER, VIOLET, TURQ, CREAM, ROSE = (212, 22, 38), (24, 62, 205), (14, 138, 66), (250, 168, 22), (112, 42, 178), (22, 168, 190), (255, 244, 214), (244, 118, 138)
NAVY, GOLD, SKIN, HAIR, JACKET, ORANGE, SMOKE, PLUM, LIME = (12, 26, 110), (255, 206, 60), (252, 192, 138), (150, 74, 22), (142, 74, 30), (255, 112, 24), (146, 140, 134), (70, 18, 96), (140, 214, 40)

def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def ss(a, b, t): u = clamp((t - a) / (b - a)); return u * u * (3 - 2 * u)
def lerp(a, b, u): return a + (b - a) * u
def back(u, k=2.2): u = clamp(u) - 1; return 1 + (k + 1) * u ** 3 + k * u * u
def mix(a, b, u): return tuple(lerp(x, y, u) for x, y in zip(a, b))
def h1(*k):
    x = 1469598103
    for v in k: x = ((x ^ (int(v) & 0xffffffff)) * 1099511627 + 0x9E3779B9) & 0xffffffffffff; x ^= x >> 17
    return ((x * 0x2545F4914F6CDD1D & 0xffffffffffffffff) >> 40) / (1 << 24)

# ---- shapes: arrays of points
def ell(cx, cy, rx, ry=None, n=36, rot=0.):
    a = np.linspace(0, TAU, n, endpoint=False); ry = rx if ry is None else ry; x, y = rx * np.cos(a), ry * np.sin(a); c, s = math.cos(rot), math.sin(rot)
    return np.stack([cx + x * c - y * s, cy + x * s + y * c], 1)
def rect(x0, y0, x1, y1): return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)
def smooth(p, n=8, closed=True):
    p = np.asarray(p, float); m = len(p); u = np.linspace(0, 1, n, endpoint=False)[:, None]; out = []
    for i in range(m if closed else m - 1):
        g = (lambda j: p[j % m]) if closed else (lambda j: p[min(m - 1, max(0, j))]); a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3))
    if not closed: out.append(p[-1:])
    return np.concatenate(out)
def limb(pts, w0, w1=None, n=10):
    p = smooth(pts, n, False); w1 = w0 if w1 is None else w1; d = np.gradient(p, axis=0); d /= np.maximum(1e-6, np.linalg.norm(d, axis=1))[:, None]; q = np.stack([-d[:, 1], d[:, 0]], 1); w = np.linspace(w0, w1, len(p))[:, None] / 2
    a = np.linspace(0, math.pi, 7)[1:-1, None]; e, f = p[-1], p[0]
    return np.concatenate([p + q * w, e + (q[-1] * np.cos(a) + d[-1] * np.sin(a)) * w[-1], (p - q * w)[::-1], f + (-q[0] * np.cos(a) - d[0] * np.sin(a)) * w[0]])
def wedge(cx, cy, r0, r1, a0, a1, n=10):
    a = np.linspace(a0, a1, n); o = np.stack([cx + r1 * np.cos(a), cy + r1 * np.sin(a)], 1); i = np.stack([cx + r0 * np.cos(a), cy + r0 * np.sin(a)], 1)[::-1]
    return np.concatenate([o, i if r0 > 0 else i[:1]])
def star(cx, cy, r, k=5, inner=.45, rot=-math.pi / 2):
    a = rot + np.arange(2 * k) * math.pi / k; q = np.where(np.arange(2 * k) % 2, r * inner, r); return np.stack([cx + q * np.cos(a), cy + q * np.sin(a)], 1)

@lru_cache(4096)
def _cells(seed, i0, i1, j0, j1):
    from scipy.spatial import Voronoi
    P = [(i + .5 + (h1(seed, i, j, 1) - .5) * .8 + .5 * (j & 1), j + .5 + (h1(seed, i, j, 2) - .5) * .8) for j in range(j0 - 2, j1 + 3) for i in range(i0 - 3, i1 + 3)]; K = [(i, j) for j in range(j0 - 2, j1 + 3) for i in range(i0 - 3, i1 + 3)]
    v = Voronoi(np.array(P)); out = []
    for k, r in enumerate(v.point_region):
        g = v.regions[r]
        if -1 in g or not g: continue
        q = v.vertices[g]
        if q[:, 0].max() < i0 or q[:, 0].min() > i1 + 1 or q[:, 1].max() < j0 or q[:, 1].min() > j1 + 1: continue
        out.append((K[k], P[k], q))
    return out
def vor(b, size, seed, asp=1.):
    sx, sy = size, size * asp; return [(k, np.array(c) * (sx, sy), q * (sx, sy)) for k, c, q in _cells(seed, math.floor(b[0] / sx), math.floor(b[2] / sx), math.floor(b[1] / sy), math.floor(b[3] / sy))]

# ---- lettering
_F = {}
def glyph(ch):
    if ch not in _F:
        from fontTools.ttLib import TTFont
        from fontTools.pens.recordingPen import DecomposingRecordingPen
        if 'f' not in _F: f = TTFont(FONT); _F['f'] = f, f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm
        f, gs, cm, u = _F['f']; n = cm.get(ord(ch), '.notdef'); p = DecomposingRecordingPen(gs); gs[n].draw(p); ops = []; cur = None
        for op, a in p.value:
            if a and a[-1] is None: b = a[:-1]; m = ((b[-1][0] + b[0][0]) / 2, (b[-1][1] + b[0][1]) / 2); a = (*b, m); cur = (m[0] / u, -m[1] / u); ops.append(('m', cur))      # a contour with no point on the curve
            a = [(x / u, -y / u) for x, y in a]
            if op == 'moveTo': ops.append(('m', a[0])); cur = a[0]
            elif op == 'lineTo': ops.append(('l', a[0])); cur = a[0]
            elif op == 'curveTo': ops.append(('c', a)); cur = a[-1]
            elif op == 'qCurveTo':
                for i in range(len(a) - 1):
                    q = a[i]; e = a[i + 1] if i == len(a) - 2 else ((q[0] + a[i + 1][0]) / 2, (q[1] + a[i + 1][1]) / 2)
                    ops.append(('c', [(cur[0] + 2 / 3 * (q[0] - cur[0]), cur[1] + 2 / 3 * (q[1] - cur[1])), (e[0] + 2 / 3 * (q[0] - e[0]), e[1] + 2 / 3 * (q[1] - e[1])), e])); cur = e
            else: ops.append(('z', None))
        _F[ch] = ops, gs[n].width / u
    return _F[ch]
def width(txt, size, gap=.05): return sum(glyph(c)[1] + gap for c in txt) * size - gap * size


class Glass:
    def __init__(s, t, scale=1.2):
        s.t = t; s.w, s.h = int(W * scale), int(H * scale); s.sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, s.w, s.h); s.c = cairo.Context(s.sf); s.c.scale(scale, scale); s.c.set_line_join(cairo.LINE_JOIN_ROUND); s.c.set_line_cap(cairo.LINE_CAP_ROUND)
    def array(s): s.sf.flush(); return np.frombuffer(s.sf.get_data(), np.uint8).reshape(s.h, s.w, 4)
    @contextlib.contextmanager
    def at(s, x=0, y=0, rot=0., sx=1., sy=None):
        s.c.save(); s.c.translate(x, y); s.c.rotate(math.radians(rot)); sy = sx if sy is None else sy; s.c.scale(sx if abs(sx) > 1e-3 else 1e-3, sy if abs(sy) > 1e-3 else 1e-3); yield s; s.c.restore()
    def path(s, p, closed=True):
        c = s.c; c.new_path(); c.move_to(*p[0])
        for q in p[1:]: c.line_to(*q)
        if closed: c.close_path()
    def _lead(s, w): s.c.set_operator(cairo.OPERATOR_SOURCE); s.c.set_source_rgba(0, 0, 0, 0); s.c.set_line_width(w); s.c.stroke()
    def _fill(s, col, b, seed, jit, grad=.24):
        r = h1(seed, 5) - .5; hu = (h1(seed, 6) - .5) * jit; k = 1 + r * 2 * jit; a = h1(seed, 7) * TAU; cx, cy, q = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, max(b[2] - b[0], b[3] - b[1]) / 2 + 1
        g = cairo.LinearGradient(cx - q * math.cos(a), cy - q * math.sin(a), cx + q * math.cos(a), cy + q * math.sin(a)); C = [col[0] / 255 * (1 + hu), col[1] / 255, col[2] / 255 * (1 - hu)]
        for o, m in ((0, k * (1 + grad * .5)), (1, k * (1 - grad))): g.add_color_stop_rgba(o, *[clamp(x * m) for x in C], 1)
        s.c.set_operator(cairo.OPERATOR_SOURCE); s.c.set_source(g)
    def pane(s, p, col, cut=None, lead=9, seed=1, jit=.16, asp=1., inner=None, rays=None):
        """One shape in glass. cut: size of its panes; rays=(cx, cy, n, turn): cut like a wheel. col may be f(x, y, key) -> rgb."""
        p = np.asarray(p, float); b = (p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()); c = s.c; f = col if callable(col) else lambda x, y, k: col; il = lead * .7 if inner is None else inner
        if not np.isfinite(b).all(): return
        c.save(); s.path(p); c.clip()
        if rays:
            x, y, n, tu = rays; R = 2 * max(b[2] - b[0], b[3] - b[1])
            for i in range(n): a = tu + i * TAU / n; q = np.array([(x, y), (x + R * math.cos(a), y + R * math.sin(a)), (x + R * math.cos(a + TAU / n), y + R * math.sin(a + TAU / n))]); s.path(q); s._fill(f(x, y, (i, 0)), b, seed * 977 + i, jit); c.fill_preserve(); s._lead(il)
        elif cut:
            for k, m, q in vor(b, cut, seed, asp): s.path(q); s._fill(f(m[0], m[1], k), (q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()), seed * 7919 + k[0] * 131 + k[1] * 17, jit); c.fill_preserve(); s._lead(il)
        else: s._fill(f(0, 0, (0, 0)), b, seed, jit); c.paint()
        c.restore(); s.path(p); s._lead(lead)
    def lead(s, p, w=7, closed=False): s.path(np.asarray(p, float), closed); s._lead(w)
    def paint(s, p, w=5, a=.85, col=(28, 14, 8), closed=False, fill=False):
        s.path(np.asarray(p, float), closed); s.c.set_operator(cairo.OPERATOR_ATOP); s.c.set_source_rgba(col[0] / 255, col[1] / 255, col[2] / 255, a); s.c.set_line_width(w); s.c.fill() if fill else s.c.stroke()
    def spiral(s, x, y, r, turns=1.6, a0=0., w=4): a = np.linspace(0, turns * TAU, 22); q = r * (1 - a / a[-1] * .85); s.paint(np.stack([x + q * np.cos(a + a0), y + q * np.sin(a + a0)], 1), w, .6)
    # ---- letters
    def letter(s, ch, x, y, size, col=CREAM, rot=0., sx=1., sy=1., seed=0, edge=.15):
        ops, adv = glyph(ch); c = s.c
        if ch == ' ': return
        with s.at(x, y, rot, sx, sy):
            c.translate(-adv * size / 2, 0); c.new_path()
            for op, a in ops:
                if op == 'm': c.move_to(a[0] * size, a[1] * size)
                elif op == 'l': c.line_to(a[0] * size, a[1] * size)
                elif op == 'c': c.curve_to(*[v * size for q in a for v in q])
                else: c.close_path()
            P = c.copy_path(); s._lead(size * edge * 2.2); c.append_path(P); s._fill(col, (0, -size * .7, adv * size, 0), seed + ord(ch), .05, .1); c.set_line_width(size * .055); c.stroke(); c.append_path(P); c.fill_preserve(); c.save(); c.clip()
            for k, m, q in vor((0, -size, adv * size, size * .3), size * .42, 40 + seed): s.path(q); s._fill(mix(col, (255, 255, 255), .25 * h1(k[0], k[1], seed)), (q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()), seed + k[0] * 31 + k[1], .1, .12); c.fill_preserve(); s._lead(max(2.2, size * .016))
            c.restore()
    def word(s, txt, cx, y, size, t0, col=CREAM, arc=0., drop=90, out=None, wave=0.):
        """A word that arrives when it is sung (t0): letters slam in one after another, squash, settle, then keep breathing."""
        t = s.t; x = cx - width(txt, size) / 2; n = len(txt)
        for i, ch in enumerate(txt):
            a = glyph(ch)[1] * size; mx = x + a / 2; x += a + .05 * size; u = (t - (t0 - .07) - i * .012) / .13
            if u <= 0: continue
            k = back(u, 2.6); land = clamp((t - t0 - .06) / .22); sq = .16 * math.sin(land * math.pi) * (1 - land); d = (mx - cx) / max(1, size); dy = arc * d * d - drop * (1 - k) + wave * math.sin(t * 9 + i * .9) + 2.5 * math.sin(t * 5 + i); ro = arc * d * .012 * 57 + (1 - k) * (18 if i % 2 else -18) + 1.4 * math.sin(t * 6 + i * 1.7); X, Y = mx, y + dy
            if out and t > out + i * .03: v = t - out - i * .03; Y += 4600 * v * v; ro += 300 * v * (1 if i % 2 else -1); X += 90 * v * (i - n / 2)
            s.letter(ch, X, Y, size, col, ro, max(.05, k) * (1 + sq), max(.05, k) * (1 - sq), i)
    def line(s, words, cx, y, size, col=CREAM, **k):
        """[(word, time)]: one line, the words where they will all stand."""
        g = size * .3; x = cx - (sum(width(w, size) for w, _ in words) + g * (len(words) - 1)) / 2
        for w, t0 in words: a = width(w, size); s.word(w, x + a / 2, y, size, t0, col, **k); x += a + g


# ---- openings
def arch(n=16):
    """The pointed window, 1000 x 1500, clockwise from the bottom left."""
    a = np.linspace(0, 1, n)[:, None]; bz = lambda p: ((1 - a) ** 3 * p[0] + 3 * a * (1 - a) ** 2 * p[1] + 3 * a * a * (1 - a) * p[2] + a ** 3 * p[3]); q = [np.array(z, float) for z in ((0, 430), (0, 190), (240, 70), (500, 0))]; l = bz(q); r = l[::-1] * (-1, 1) + (1000, 0)
    return np.concatenate([[(0, 1500)], [(0, y) for y in np.linspace(1380, 520, 7)], l, r[1:], [(1000, y) for y in np.linspace(520, 1380, 7)], [(1000, 1500)], [(x, 1500) for x in np.linspace(880, 120, 7)]])
def rose(n=64): a = np.linspace(0, TAU, n, endpoint=False) + math.pi * .75; return np.stack([500 + 500 * np.cos(a), 770 + 500 * np.sin(a)], 1)
OPEN = dict(arch=arch(), rose=rose())

@lru_cache(8)
def _band(kind, w, step):
    p = OPEN[kind]; q = np.concatenate([p, p[:1]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); n = int(L[-1] / step); c = p.mean(0); return q, L, n, c
def border(g, kind, cols, w=46, step=74, run=30.):
    """Jewels round the edge, on the march."""
    q, L, n, _ = _band(kind, w, step); T = L[-1]; st = T / n; n2 = n // len(cols) * len(cols); st = T / n2
    def P(s, d):
        s %= T; x, y = np.interp(s, L, q[:, 0]), np.interp(s, L, q[:, 1]); x2, y2 = np.interp((s + 3) % T, L, q[:, 0]), np.interp((s + 3) % T, L, q[:, 1]); x1, y1 = np.interp((s - 3) % T, L, q[:, 0]), np.interp((s - 3) % T, L, q[:, 1]); dx, dy = x2 - x1, y2 - y1; m = math.hypot(dx, dy) + 1e-6; return x - dy / m * d, y + dx / m * d
    for i in range(n2):
        a = i * st + g.t * run; e = [P(a + st * k / 3, -6) for k in range(4)] + [P(a + st * k / 3, w) for k in (3, 2, 1, 0)]; g.pane(e, cols[i % len(cols)], None, 7, i + 3, .2)
