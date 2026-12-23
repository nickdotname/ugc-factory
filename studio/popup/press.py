"""The printer and the die: art drawn with cairo on card, cut out along its own edge and given a thickness.

Pen     draws in the card's own units (y up), on two plates: colour, and gold foil (kept apart, so the light can treat it as metal).
Card    what comes out: a colour+foil texture and a solid mesh. The outline is found from the art (plus a cream margin, as on a printed scrap); anything
        cleared with .cut() is a real hole that light and shadow go through."""
import math, os
import cairocffi as cairo, cv2, numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen

HERE = os.path.dirname(os.path.abspath(__file__))
CREAM = (.96, .91, .80); INK = '#2a1a1e'
G1, G2, G3 = '#f6d98a', '#c98f2c', '#7c4a12'


def rgb(c):
    if isinstance(c, str): c = c.lstrip('#'); c = c if len(c) == 6 else ''.join(x + x for x in c); return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(c[:3])


def mix(a, b, k): a, b = rgb(a), rgb(b); return tuple(x + (y - x) * k for x, y in zip(a, b))


class Font:
    def __init__(self, path):
        self.f = TTFont(path); self.gs = self.f.getGlyphSet(); self.cm = self.f.getBestCmap(); self.em = self.f['head'].unitsPerEm; self.cap = getattr(self.f['OS/2'], 'sCapHeight', 0) or 700
        self.kern = {}

    def layout(self, s, size, track=0.0):
        """[(glyph name, x)], width: size is the height of a capital."""
        k = size / self.cap; x = 0; out = []
        for ch in s:
            g = self.cm.get(ord(ch), 'space'); out.append((g, x)); x += self.f['hmtx'][g][0] * k + track * size
        return out, x - track * size, k


FONT = Font(os.path.join(HERE, 'caprasimo-latin-400-normal.woff2'))


def smooth(pts, closed=True, n=8):
    """Catmull-Rom through the points."""
    p = np.asarray(pts, float); m = len(p); out = []
    for i in range(m if closed else m - 1):
        a, b, c, d = (p[(i + j) % m] if closed else p[min(max(i + j, 0), m - 1)] for j in (-1, 0, 1, 2))
        for u in np.arange(n) / n: out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    if not closed: out.append(p[-1])
    return np.array(out)


class Pen:
    def __init__(self, box, ppu=420):
        self.x0, self.y0, self.x1, self.y1 = box; self.ppu = ppu
        self.W = int(math.ceil((self.x1 - self.x0) * ppu)); self.H = int(math.ceil((self.y1 - self.y0) * ppu))
        self.s = [cairo.ImageSurface(cairo.FORMAT_ARGB32, self.W, self.H) for _ in (0, 1)]; self.c = [cairo.Context(s) for s in self.s]
        self.all('scale', ppu, -ppu); self.all('translate', -self.x0, -self.y1); self.all('set_line_join', cairo.LINE_JOIN_ROUND); self.all('set_line_cap', cairo.LINE_CAP_ROUND)

    def all(self, f, *a):
        for c in self.c: getattr(c, f)(*a)
        return self

    # transforms
    def push(self, x=0, y=0, rot=0, sx=1, sy=None):
        self.all('save'); self.all('translate', x, y); self.all('rotate', math.radians(rot)); self.all('scale', sx, sx if sy is None else sy); return self

    def pop(self): return self.all('restore')

    # paths
    def poly(self, pts, close=True):
        for c in self.c:
            c.new_path(); c.move_to(*map(float, pts[0]))
            for q in pts[1:]: c.line_to(float(q[0]), float(q[1]))
            if close: c.close_path()
        return self

    def blob(self, pts, close=True): return self.poly(smooth(pts, close), close)
    def rect(self, x, y, w, h, r=0):
        if r <= 0: return self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)])
        r = min(r, w / 2, h / 2); p = []
        for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
            p += [(cx + r * math.cos(math.radians(a + k * 15)), cy + r * math.sin(math.radians(a + k * 15))) for k in range(7)]
        return self.poly(p)

    def ell(self, x, y, rx, ry=None, a0=0, a1=360, pie=False):
        ry = rx if ry is None else ry; n = max(8, int(abs(a1 - a0) / 5)); p = [(x + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)), y + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + (0 if abs(a1 - a0) >= 360 else 1))]
        if pie: p.append((x, y))
        return self.poly(p, pie or abs(a1 - a0) >= 360)

    def arch(self, x, y, w, h, point=.0):
        """A door or window: straight sides, a round (or pointed) head; (x, y) is the bottom middle, h the whole height."""
        r = w / 2; s = h - r * (1 + point); p = [(x - r, y), (x + r, y), (x + r, y + s)]
        if point: p += [(x + r - r * (1 - math.cos(a)) * 1.0, y + s + r * (1 + point) * math.sin(a)) for a in np.linspace(.1, math.pi / 2, 9)]; p += [(2 * x - a, b) for a, b in reversed(p[3:])]
        else: p += [(x + r * math.cos(a), y + s + r * math.sin(a)) for a in np.linspace(0, math.pi, 17)]
        return self.poly(p + [(x - r, y + s)])

    def star(self, x, y, r, n=5, k=.45, rot=90): return self.poly([(x + (r if i % 2 == 0 else r * k) * math.cos(math.radians(rot + 180 * i / n)), y + (r if i % 2 == 0 else r * k) * math.sin(math.radians(rot + 180 * i / n))) for i in range(2 * n)])

    def text(self, s, x, y, size, align=.5, track=0.0, font=FONT):
        """Adds letters as a path; size = height of a capital, (x, y) the baseline."""
        gl, w, k = font.layout(s, size, track); ox = x - w * align
        for c in self.c: c.new_path()
        for g, gx in gl:
            r = DecomposingRecordingPen(font.gs); font.gs[g].draw(r); 
            for c in self.c:
                P = lambda p: (ox + gx + p[0] * k, y + p[1] * k); cur = None
                for op, a in r.value:
                    if op == 'moveTo': c.move_to(*P(a[0])); cur = a[0]
                    elif op == 'lineTo': c.line_to(*P(a[0])); cur = a[0]
                    elif op == 'curveTo': c.curve_to(*P(a[0]), *P(a[1]), *P(a[2])); cur = a[2]
                    elif op == 'qCurveTo':
                        q = list(a)
                        for i in range(len(q) - 1):
                            e = q[-1] if i == len(q) - 2 else ((q[i][0] + q[i + 1][0]) / 2, (q[i][1] + q[i + 1][1]) / 2); m = q[i]
                            c.curve_to(*P((cur[0] + 2 / 3 * (m[0] - cur[0]), cur[1] + 2 / 3 * (m[1] - cur[1]))), *P((e[0] + 2 / 3 * (m[0] - e[0]), e[1] + 2 / 3 * (m[1] - e[1]))), *P(e)); cur = e
                    elif op == 'closePath': c.close_path()
        return self

    # ink
    def _src(self, c, col, a=1.0, ang=90):
        if isinstance(col, tuple) and isinstance(col[0], str): col = list(col)
        if isinstance(col, list):                                   # a gradient over the path's own box, bottom to top by default
            x0, y0, x1, y1 = c.path_extents() if not self._st else c.stroke_extents(); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang)); r = (abs(dx) * (x1 - x0) + abs(dy) * (y1 - y0)) / 2
            g = cairo.LinearGradient(cx - dx * r, cy - dy * r, cx + dx * r, cy + dy * r)
            for i, q in enumerate(col): g.add_color_stop_rgba(i / (len(col) - 1), *rgb(q), a)
            c.set_source(g)
        elif isinstance(col, dict):                                    # {'r': [colours from the middle out], 'at': (x, y, radius)}
            x, y, r = col['at']; g = cairo.RadialGradient(x, y, 0, x, y, r); q = col['r']
            for i, v in enumerate(q): g.add_color_stop_rgba(i / (len(q) - 1), *rgb(v), v[3] if not isinstance(v, str) and len(v) > 3 else a)
            c.set_source(g)
        else: c.set_source_rgba(*rgb(col), a)

    _st = False

    def fill(self, col, a=1.0, ang=90, foil=0.0, keep=False):
        c, f = self.c; self._st = False; self._src(c, col, a, ang); (c.fill_preserve if keep else c.fill)(); f.set_source_rgba(foil, foil, foil, 1 if a > .5 else 0); (f.fill_preserve if keep else f.fill)(); return self

    def line(self, col=INK, w=.012, a=1.0, foil=0.0, keep=False, ang=90):
        c, f = self.c; self._st = True; self.all('set_line_width', w); self._src(c, col, a, ang); (c.stroke_preserve if keep else c.stroke)(); f.set_source_rgba(foil, foil, foil, 1 if a > .5 else 0); (f.stroke_preserve if keep else f.stroke)(); return self

    def both(self, col, line=INK, w=.012, **k): return self.fill(col, keep=True, **k).line(line, w)
    def gold(self, w=.01, ang=70): return self.fill([G3, G2, G1, G2, G1], ang=ang, foil=1.0, keep=True).line('#4a2a0c', w)
    def goldline(self, w=.014): return self.line([G2, G1, G2], w, foil=1.0)
    def cut(self): return self.all('set_operator', cairo.OPERATOR_CLEAR).all('fill').all('set_operator', cairo.OPERATOR_OVER)
    def clip(self): return self.all('save').all('clip')
    def unclip(self): return self.all('restore')

    def dots(self, col, step, r, a=.5, box=None):
        x0, y0, x1, y1 = box or (self.x0, self.y0, self.x1, self.y1); j = 0; y = y0
        while y < y1:
            x = x0 + (j % 2) * step / 2
            while x < x1: self.ell(x, y, r).fill(col, a); x += step
            y += step * .866; j += 1
        return self

    def array(self):
        a = [np.ndarray((self.H, s.get_stride() // 4, 4), np.uint8, bytes(s.get_data()))[:, :self.W].astype(np.float32) / 255 for s in self.s]; return a[0], a[1][..., 0]


_N = {}


def grain(h, w, seed=3):
    """The litho stone: slow mottling and a fine tooth, the same for every sheet."""
    if 'g' not in _N:
        r = np.random.default_rng(seed); n = np.zeros((1024, 1024), np.float32)
        for s, a in ((8, .5), (32, .5), (128, .5), (512, .6), (1024, .8)): n += a * cv2.resize(r.standard_normal((s, s)).astype(np.float32), (1024, 1024), interpolation=cv2.INTER_CUBIC)
        _N['g'] = n / 1.4
    g = _N['g']; return np.tile(g, (h // 1024 + 1, w // 1024 + 1))[:h, :w]


# ---------------------------------------------------------------- the die
def _area(p): x, y = p[:, 0], p[:, 1]; return .5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def earcut(outer, holes):
    """Triangles of a polygon with holes, as indices into the vstacked points [outer, *holes] (outer counter-clockwise)."""
    pts = np.vstack([outer] + holes); ring = list(range(len(outer))); off = len(outer); hs = []
    for h in holes: hs.append(list(range(off, off + len(h)))); off += len(h)
    hs.sort(key=lambda r: -pts[r, 0].max())
    for r in hs:                                                      # a bridge from each hole's right-most point to the ring
        k = int(np.argmax(pts[r, 0])); r = r[k:] + r[:k]; m = pts[r[0]]; best = None
        q = pts[ring]; q2 = np.roll(q, -1, 0); cand = np.argsort(((q - m) ** 2).sum(1))
        for i in cand[:80]:
            a = q[i]
            if a[0] < m[0] - 1e-9: continue
            d = a - m; e = q2 - q; den = d[0] * e[:, 1] - d[1] * e[:, 0]
            with np.errstate(all='ignore'): t = ((q[:, 0] - m[0]) * e[:, 1] - (q[:, 1] - m[1]) * e[:, 0]) / den; u = ((q[:, 0] - m[0]) * d[1] - (q[:, 1] - m[1]) * d[0]) / den
            if not np.any((t > 1e-6) & (t < 1 - 1e-6) & (u > -1e-6) & (u < 1 + 1e-6)): best = i; break
        if best is None: best = int(cand[0])
        ring = ring[:best + 1] + r + [r[0]] + ring[best:]
    tri = []; ring = np.array(ring); guard = 0
    while len(ring) > 3 and guard < 20000:
        n = len(ring); p = pts[ring]; a, c = np.roll(p, 1, 0), np.roll(p, -1, 0); cr = (p[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (p[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); refl = p[cr <= 1e-12]; done = False
        L = ((c - a) ** 2).sum(1); order = np.argsort(np.where(cr > 1e-12, L, 1e9))
        used = np.zeros(n, bool); keep = np.ones(n, bool); cuts = 0
        for i in order:
            if cr[i] <= 1e-12: break
            ia, ic = (i - 1) % n, (i + 1) % n
            if used[i] or used[ia] or used[ic]: continue
            A, B, C = p[ia], p[i], p[ic]; q = refl
            if len(q):
                s1 = (B[0] - A[0]) * (q[:, 1] - A[1]) - (B[1] - A[1]) * (q[:, 0] - A[0]); s2 = (C[0] - B[0]) * (q[:, 1] - B[1]) - (C[1] - B[1]) * (q[:, 0] - B[0]); s3 = (A[0] - C[0]) * (q[:, 1] - C[1]) - (A[1] - C[1]) * (q[:, 0] - C[0])
                ins = (s1 >= 0) & (s2 >= 0) & (s3 >= 0) & (np.abs(q - A).sum(1) > 1e-9) & (np.abs(q - B).sum(1) > 1e-9) & (np.abs(q - C).sum(1) > 1e-9)
                if ins.any(): continue
            tri.append((ring[ia], ring[i], ring[ic])); keep[i] = False; used[[ia, i, ic]] = True; cuts += 1; done = True
            if n - cuts <= 3: break
        if not done:                                                  # a knot: take the flattest corner and go on
            i = int(np.argmin(np.abs(cr))); keep[i] = False
        ring = ring[keep]; guard += 1
    if len(ring) == 3: tri.append(tuple(ring))
    return pts, np.array(tri, int).reshape(-1, 3)


class Card:
    n = 0

    def __init__(self, tex, verts, box, th): self.tex, self.v, self.box, self.th = tex, verts, box, th; Card.n += 1; self.gl = None


def cut(pen, margin=.03, th=.028, side=None, back=None, eps=.7, paper=CREAM, mottle=.05, trim=None):
    """The finished card. side='L' / 'R' keeps one half of the art (x<0 / x>0) for a panel folded down its middle. verts: x,y,z, nx,ny,nz, u,v, kind."""
    col, foil = pen.array(); al = col[..., 3]; W, H, ppu = pen.W, pen.H, pen.ppu
    m = (al > .5).astype(np.uint8)
    if margin > 0:
        r = max(1, int(round(margin * ppu))); hard = cv2.copyMakeBorder(m, r, r, r, r, cv2.BORDER_CONSTANT); m = cv2.dilate(hard, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2))[r:-r, r:-r]
    f = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.6); m = (f > .5).astype(np.uint8)
    cx = int(round((0 - pen.x0) * ppu))
    if side == 'L': m[:, cx:] = 0
    if side == 'R': m[:, :cx] = 0
    if trim is not None: m[H - int(round((trim - pen.y0) * ppu)):] = 0
    g = grain(H, W); rgbim = col[..., 2::-1] + (1 - al[..., None]) * np.array(paper, np.float32)      # cairo is premultiplied BGRA
    rgbim = np.clip(rgbim * (1 + mottle * g[..., None]), 0, 1)
    tex = np.dstack([rgbim, np.clip(foil, 0, 1)]); tex = (tex * 255 + .5).astype(np.uint8)
    cs, hi = cv2.findContours(cv2.resize(m, None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    V = []
    P = lambda c: np.c_[pen.x0 + (c[:, 0] / 2 + .25) / ppu, pen.y1 - (c[:, 1] / 2 + .25) / ppu]
    def ring(c, sign):
        c = c[:, 0].astype(np.float32)
        if len(c) < 12: return None
        k = np.array([.06, .12, .2, .24, .2, .12, .06], np.float32); sm = sum(kk * np.roll(c, i - 3, 0) for i, kk in enumerate(k)); corner = np.linalg.norm(sm - c, axis=1) > 1.1; sm[corner] = c[corner]
        a = cv2.approxPolyDP(sm[:, None].astype(np.float32), eps * 1.4, True)[:, 0]
        if len(a) < 3: return None
        a = P(a); return a if _area(a) * sign > 0 else a[::-1]
    def uv(p): return np.c_[(p[:, 0] - pen.x0) * ppu / W, (p[:, 1] - pen.y0) * ppu / H]
    for i, c in enumerate(cs):
        if hi[0][i][3] >= 0: continue
        o = ring(c, 1)
        if o is None or abs(_area(o)) < 4e-5: continue
        hs = []; j = hi[0][i][2]
        while j >= 0:
            h = ring(cs[j], -1)
            if h is not None and abs(_area(h)) > 4e-5: hs.append(h)
            j = hi[0][j][0]
        pts, tri = earcut(o, hs); t = uv(pts)
        for z, nz, kind, tr in ((th / 2, 1, 0, tri), (-th / 2, -1, 1, tri[:, ::-1])):
            k = tr.ravel(); n = len(k); V.append(np.c_[pts[k], np.full(n, z), np.zeros((n, 2)), np.full(n, nz), t[k], np.full(n, kind)])
        for r in [o] + hs:                                            # the cut edge, with smooth normals except at real corners
            q = np.roll(r, -1, 0); d = q - r; L = np.linalg.norm(d, axis=1); d = d / np.maximum(L, 1e-9)[:, None]; nn = np.c_[d[:, 1], -d[:, 0]]; pv = np.roll(nn, 1, 0); nx = np.roll(nn, -1, 0)
            na = np.where((nn * pv).sum(1)[:, None] > .7, nn + pv, nn); nb = np.where((nn * nx).sum(1)[:, None] > .7, nn + nx, nn); na /= np.linalg.norm(na, axis=1)[:, None]; nb /= np.linalg.norm(nb, axis=1)[:, None]; s = np.cumsum(L); s0 = s - L
            A = np.c_[r, np.full(len(r), -th / 2), na, np.zeros(len(r)), s0, np.zeros(len(r)), np.full(len(r), 2)]; B = np.c_[q, np.full(len(r), -th / 2), nb, np.zeros(len(r)), s, np.zeros(len(r)), np.full(len(r), 2)]
            A2 = A.copy(); A2[:, 2] = th / 2; A2[:, 7] = 1; B2 = B.copy(); B2[:, 2] = th / 2; B2[:, 7] = 1
            V.append(np.stack([A, B, B2, A, B2, A2], 1).reshape(-1, 9))
    if not V: raise ValueError('nothing on the card')
    return Card(tex, np.vstack(V).astype('f4'), (pen.x0, pen.y0, pen.x1, pen.y1), th)


def word(s, size, face, side='#3a1420', track=.02, margin=.055, up=.05, ppu=460, th=.05, outline=True, base=None, inline=True, foil=False):
    """A word as two layers: the letters, thick, over a die-cut backing. Origin: the middle of the baseline. base: a foot under the letters (its height)."""
    _g, w, _k = FONT.layout(s, size, track); b = (-max(w / 2, .15) - .12, -.12 - (base or 0) - size * .25, max(w / 2, .15) + .12, size * 1.35 + .1)
    p = Pen(b, ppu); p.text(s, 0, 0, size, track=track).fill(side, keep=True).line(side, margin * 1.2)
    if base and base < .2: p.rect(-w / 2 - .02, -base, w + .04, base + size * .12, .02).both(side, side, .03)
    elif base:                                                         # a tall one stands on two posts
        for q in (-1, 1): p.rect(q * w * .455 - .035, -base, .07, base + size * .2, .01).both(['#5e3417', '#a06a34', '#5e3417'], ang=0, w=.010); p.rect(q * w * .455 - .09, -base, .18, .05, .01).gold(.008)
    p.text(s, 0, 0, size, track=track).line(G2, margin * .55, foil=1.0)
    back = cut(p, margin=.018, th=.022)
    q = Pen(b, ppu); q.text(s, 0, 0, size, track=track)
    if foil: q.fill([G3, G2, G1, G2, G1], ang=80, foil=1.0)
    else: q.fill(face)
    if inline: q.text(s, 0, 0, size, track=track).clip(); q.text(s, -size * .035, size * .035, size, track=track).line('#ffffff', size * .03, a=.55); q.unclip()
    front = cut(q, margin=0, th=th, eps=.5)
    return dict(layers=[(back, 0.0), (front, .011 + th / 2 + up * .2)], w=w, h=size)
