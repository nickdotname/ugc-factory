"""The table the tales are made on: cairo for the shapes (vector, any scale), numpy and OpenCV for what makes a medium a medium
(paper, print, paint, wool, film). No browser, no 3D. A picture is a BGR uint8 array of H x W; a pose is held for as long as the
story's own frame rate says, so a stop-motion story costs a third of a smooth one."""
import functools, math, os
import cairocffi as cairo, cv2, numpy as np

W, H = 1080, 1920
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONTS = os.path.join(ROOT, 'fonts')


def rgb(c):
    if isinstance(c, str): c = c.lstrip('#'); return tuple(int(c[i:i + 2], 16) / 255 for i in range(0, len(c), 2))
    return tuple(c)


def mix(a, b, k): a, b = rgb(a), rgb(b); return tuple(x + (y - x) * k for x, y in zip(a, b))
def lerp(a, b, k): return a + (b - a) * k
def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def out(x, p=3): return 1 - (1 - clamp(x)) ** p
def back(x, s=1.9): x = clamp(x) - 1; return 1 + x * x * ((s + 1) * x + s)            # past the mark and home again
def ramp(t, a, b): return clamp((t - a) / max(1e-6, b - a))
def rnd(*k): return np.random.RandomState(abs(hash(k)) % (2 ** 31))                    # hash of numbers only (strings are salted)


@functools.lru_cache(None)
def _font(name):
    from fontTools.ttLib import TTFont
    f = TTFont(os.path.join(FONTS, name)); return f, f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm


@functools.lru_cache(4096)
def glyph(name, ch):
    """(advance, [(op, points)]) of one letter, in ems, y down."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.pens.basePen import decomposeQuadraticSegment
    f, gs, cm, u = _font(name); g = cm.get(ord(ch)) or cm.get(ord('?')); pen = DecomposingRecordingPen(gs); gs[g].draw(pen); ops, at = [], (0, 0)
    for op, a in pen.value:
        a = [None if p is None else (p[0] / u, -p[1] / u) for p in a]
        if op == 'qCurveTo':
            if a[-1] is None:                                                          # a contour with no point on the curve
                q = a[:-1]; st = ((q[-1][0] + q[0][0]) / 2, (q[-1][1] + q[0][1]) / 2); ops.append(('M', [st])); at = st; a = q + [st]
            for c, e in decomposeQuadraticSegment(a): ops.append(('C', [(at[0] + 2 / 3 * (c[0] - at[0]), at[1] + 2 / 3 * (c[1] - at[1])), (e[0] + 2 / 3 * (c[0] - e[0]), e[1] + 2 / 3 * (c[1] - e[1])), e])); at = e
        elif op == 'curveTo': ops.append(('C', a)); at = a[-1]
        elif op in ('moveTo', 'lineTo'): ops.append((op[0].upper(), a)); at = a[0]
        else: ops.append(('Z', []))
    return gs[g].width / u, ops


def width(s, font, size, track=0.): return sum(glyph(font, c)[0] + track for c in s) * size - track * size


class Pen:
    """One sheet to draw on. Coordinates are pixels of the 1080 x 1920 picture unless moved."""
    def __init__(self, bg=None, w=W, h=H, scale=1.):
        self.w, self.h = w, h; self.s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); self.c = cairo.Context(self.s); self.c.set_line_cap(cairo.LINE_CAP_ROUND); self.c.set_line_join(cairo.LINE_JOIN_ROUND)
        if scale != 1: self.c.scale(scale, scale)
        if bg is not None: self.ink(bg); self.c.paint()

    # where
    def __enter__(self): self.c.save(); return self
    def __exit__(self, *a): self.c.restore()
    def at(self, x=0, y=0, r=0, sx=1., sy=None):
        """with pen.at(x, y, turn in degrees, scale): ..."""
        p = self; sy = sx if sy is None else sy

        class M:
            def __enter__(s):
                p.c.save(); p.c.translate(x, y)
                if r: p.c.rotate(math.radians(r))
                if (sx, sy) != (1, 1): p.c.scale(sx or 1e-4, sy or 1e-4)
            def __exit__(s, *a): p.c.restore()
        return M()

    # with what
    def ink(self, c, a=1.): c = rgb(c); self.c.set_source_rgba(*c[:3], a * (c[3] if len(c) > 3 else 1))
    def fill(self, c, a=1., keep=False): self.ink(c, a); self.c.fill_preserve() if keep else self.c.fill()
    def line(self, c, w, a=1., keep=False): self.ink(c, a); self.c.set_line_width(w); self.c.stroke_preserve() if keep else self.c.stroke()
    def both(self, c, l, w): self.fill(c, keep=True); self.line(l, w)

    # shapes
    def poly(self, pts, closed=True):
        for i, (x, y) in enumerate(pts): (self.c.line_to if i else self.c.move_to)(x, y)
        if closed: self.c.close_path()
        return self

    def soft(self, pts, closed=True, k=1.):
        """A smooth line through the points."""
        n = len(pts); P = lambda i: pts[i % n] if closed else pts[max(0, min(n - 1, i))]
        self.c.move_to(*pts[0])
        for i in range(n if closed else n - 1):
            a, b, c, d = P(i - 1), P(i), P(i + 1), P(i + 2); self.c.curve_to(b[0] + (c[0] - a[0]) / 6 * k, b[1] + (c[1] - a[1]) / 6 * k, c[0] - (d[0] - b[0]) / 6 * k, c[1] - (d[1] - b[1]) / 6 * k, *c)
        if closed: self.c.close_path()
        return self

    def oval(self, x, y, rx, ry=None, r=0, a0=0, a1=360):
        ry = rx if ry is None else ry; self.c.save(); self.c.translate(x, y); self.c.rotate(math.radians(r)); self.c.scale(max(rx, 1e-3), max(ry, 1e-3))
        self.c.new_sub_path(); self.c.arc(0, 0, 1, math.radians(a0), math.radians(a1)); self.c.restore(); return self

    def box(self, x, y, w, h, r=0):
        if not r: self.c.rectangle(x, y, w, h); return self
        r = min(r, w / 2, h / 2); self.c.new_sub_path()
        for cx, cy, a in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)): self.c.arc(cx, cy, r, math.radians(a), math.radians(a + 90))
        self.c.close_path(); return self

    def clip(self): self.c.clip(); return self

    def letters(self, s, x, y, size, font, align='c', track=0.):
        """The outline of a line of text, its baseline at y."""
        n = width(s, font, size, track); x -= {'l': 0, 'c': n / 2, 'r': n}[align]
        for ch in s:
            adv, ops = glyph(font, ch)
            for op, a in ops:
                a = [(x + p[0] * size, y + p[1] * size) for p in a]
                if op == 'M': self.c.move_to(*a[0])
                elif op == 'L': self.c.line_to(*a[0])
                elif op == 'C': self.c.curve_to(*a[0], *a[1], *a[2])
                else: self.c.close_path()
            x += (adv + track) * size
        return self

    def text(self, s, x, y, size, font, c, align='c', track=0., a=1.): self.letters(s, x, y, size, font, align, track); self.fill(c, a); return self

    # out
    def raw(self): self.s.flush(); return np.frombuffer(self.s.get_data(), np.uint8).reshape(self.h, self.s.get_stride() // 4, 4)[:, :self.w]
    def bgr(self): return self.raw()[..., :3].copy()
    def layer(self): a = self.raw().astype('f4') / 255; return a[..., :3], a[..., 3:]           # premultiplied


def over(img, layer, dx=0, dy=0):
    """A layer (premultiplied) laid on a float picture (0..1)."""
    c, a = layer
    if dx or dy: M = np.float32([[1, 0, dx], [0, 1, dy]]); c, a = cv2.warpAffine(c, M, (W, H)), cv2.warpAffine(a, M, (W, H))[..., None]
    return img * (1 - a) + c


def cast_shadow(img, layer, dx=6, dy=12, blur=10, k=.4, c=(0, 0, 0)):
    a = cv2.warpAffine(layer[1][::2, ::2, 0] if layer[1].ndim == 3 else layer[1][::2, ::2], np.float32([[1, 0, dx / 2], [0, 1, dy / 2]]), (W // 2, H // 2)); a = cv2.resize(cv2.GaussianBlur(a, (0, 0), blur / 2), (W, H))[..., None] * k
    return img * (1 - a) + np.array(rgb(c)[::-1], 'f4') * a


@functools.lru_cache(16)
def noise(seed, cell, w=W, h=H, octaves=1):
    """Smooth noise, mean 0, about -1..1."""
    r = np.random.RandomState(seed); o = 0; amp = 1.; tot = 0
    for _ in range(octaves):
        n = r.normal(0, 1, (int(h / cell) + 3, int(w / cell) + 3)).astype('f4'); o = o + amp * cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC); tot += amp ** 2; amp *= .5; cell = max(1, cell / 2)
    return o / math.sqrt(tot)


@functools.lru_cache(8)
def paper(seed=1, fibre=.03, blotch=.02):
    """A multiplier for a sheet: fibre and slow stains."""
    a = noise(seed, 2) * .6 + cv2.GaussianBlur(noise(seed + 1, 1), (0, 0), 1.2) * 1.2; return (1 + fibre * a + blotch * noise(seed + 2, 160, octaves=3))[..., None].astype('f4')


def wrap(s, font, size, wide):
    """Rows of text, as even as they go: no one word left alone at the end."""
    a = _wrap(s, font, size, wide); lo = wide
    while lo > wide * .45 and len(a) > 1:
        lo -= size * .3; b = _wrap(s, font, size, lo)
        if len(b) > len(a) or max(width(r, font, size) for r in b) > lo + 1: break
        a = b
    return a


def _wrap(s, font, size, wide):
    out_, cur = [], ''
    for w in s.split():
        if cur and width(cur + ' ' + w, font, size) > wide: out_.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    return out_ + [cur]
