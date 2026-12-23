"""Drawing like a scriptorium: a nib with an edge, flat tempera with a darker fold and a white hairline, lettering cut from a font's outlines.
Everything is drawn from its time alone. Lines are redrawn 12 times a second (each point a hair off), so a held picture still lives."""
import math, os
import numpy as np, cairocffi as C

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts')
INK = (36, 24, 20); WHITE = (250, 243, 224); CREAM = (240, 224, 188); GOLD = (255, 0, 255)          # GOLD is the leaf's key colour (vellum.py)
LAPIS, LAPIS2, LAPIS3 = (34, 72, 156), (18, 40, 98), (124, 160, 214)
VERM, VERM2, VERM3 = (208, 54, 30), (140, 26, 18), (238, 138, 102)
MALA, MALA2, MALA3 = (58, 128, 84), (28, 78, 54), (142, 190, 140)
ROSE, FLESH, FLESH2, OCHRE, OCHRE2 = (226, 130, 112), (246, 214, 182), (222, 168, 132), (204, 150, 66), (142, 94, 34)
HAIR, HAIR2, HAIR3 = (112, 66, 34), (68, 38, 20), (172, 112, 60); JACK, JACK2 = (146, 98, 52), (98, 62, 30); GREY, GREY2 = (170, 172, 170), (108, 112, 116)


def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def ease(a, b, t): u = clamp((t - a) / (b - a)); return u * u * (3 - 2 * u)
def lerp(a, b, u): return a + (b - a) * u
def pop(d, w=20., k=9.): return 0. if d <= 0 else 1 - math.exp(-k * d) * math.cos(w * d)             # 0, past 1, 1
def inn(a, b, t): u = clamp((t - a) / (b - a)); return u * u * u
def outq(a, b, t): return 1 - (1 - clamp((t - a) / (b - a))) ** 3
def ring(d, w=26., k=7.): return 0. if d < 0 else math.exp(-k * d) * math.sin(w * d)                 # a shake that dies away, for what gets hit
def h01(n): s = math.sin(n * 127.1 + 11.7) * 43758.5453; return s - math.floor(s)
def key(t, *ks):
    if t <= ks[0][0]: return ks[0][1]
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if t < b: return lerp(va, vb, ease(a, b, t))
    return ks[-1][1]


_F = {}
def glyphs(weight):
    if weight not in _F:
        from fontTools.ttLib import TTFont
        f = TTFont(os.path.join(FONTS, 'GrenzeGotisch-%s.ttf' % weight)); _F[weight] = (f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm, {}, f['OS/2'].sCapHeight or 650)
    return _F[weight]


def glyph(ch, weight):
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    gs, cm, em, cache, _ = glyphs(weight)
    if ch not in cache:
        n = cm.get(ord(ch), '.notdef'); p = DecomposingRecordingPen(gs); gs[n].draw(p); cache[ch] = (gs[n].width / em, p.value)
    return cache[ch]


class Pen:
    def __init__(s, w, h, t):
        s.sf = C.ImageSurface(C.FORMAT_ARGB32, w, h); s.c = C.Context(s.sf); s.t = t; s.tw = int(t * 12 + 1e-6); s.n = 0; s.w, s.h = w, h; s.c.set_line_join(C.LINE_JOIN_ROUND); s.c.set_line_cap(C.LINE_CAP_ROUND)

    def array(s): s.sf.flush(); return np.frombuffer(s.sf.get_data(), np.uint8).reshape(s.h, s.sf.get_stride(), 1).reshape(s.h, -1, 4)[:, :s.w]
    def blur(s, r):
        """Puts everything drawn so far out of focus."""
        if r <= .6: return
        import cv2                                            # leaf out of focus has no relief: it becomes plain yellow first, or the key colour would bleed
        a = s.array(); f = a.astype(np.float32); g = np.clip(np.minimum(f[..., 0], f[..., 2]) - f[..., 1], 0, 255) / 255
        for k, v in ((0, 66 - 255), (1, 172), (2, 226 - 255)): f[..., k] += g * v
        a[:] = np.clip(cv2.GaussianBlur(f, (0, 0), r), 0, 255).astype(np.uint8); s.sf.mark_dirty()

    # ---- placing
    class _At:
        def __init__(q, s, m): q.s, q.m = s, m
        def __enter__(q): q.s.c.save(); [f(*a) for f, a in q.m]; return q.s
        def __exit__(q, *a): q.s.c.restore()
    def at(s, x=0, y=0, r=0, sx=1., sy=None):
        """with p.at(x, y, degrees, scale): ..."""
        sx = sx if abs(sx) > 1e-3 else 1e-3; sy = (abs(sx) if sy is None else sy); sy = sy if abs(sy) > 1e-3 else 1e-3; c = s.c
        return Pen._At(s, [(c.translate, (x, y)), (c.rotate, (math.radians(r),)), (c.scale, (sx, sy))])

    # ---- lines
    def j(s, a=1.3): s.n += 1; k = s.n * 3.71 + (s.tw % 4) * 91.3; return a * 2 * (h01(k) - .5), a * 2 * (h01(k + 5.5) - .5)
    def curve(s, pts, closed=True, a=1.3, new=True):
        c = s.c; q = []
        for x, y in pts: dx, dy = s.j(a); q.append((x + dx, y + dy))
        n = len(q); g = (lambda i: q[i % n]) if closed else (lambda i: q[min(n - 1, max(0, i))])
        if new: c.new_path()
        c.move_to(*q[0])
        for i in range(n if closed else n - 1):
            p0, p1, p2, p3 = g(i - 1), g(i), g(i + 1), g(i + 2); c.curve_to(p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6, p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, *p2)
        if closed: c.close_path()
    def poly(s, pts, closed=True, a=1.2, new=True):
        if new: s.c.new_path()
        for i, (x, y) in enumerate(pts): dx, dy = s.j(a); (s.c.line_to if i else s.c.move_to)(x + dx, y + dy)
        if closed: s.c.close_path()
    def oval(s, x, y, rx, ry=None, r=0, a=1.1, new=True):
        ry = rx if ry is None else ry; k, z = math.cos(math.radians(r)), math.sin(math.radians(r)); s.curve([(x + rx * math.cos(u) * k - ry * math.sin(u) * z, y + rx * math.cos(u) * z + ry * math.sin(u) * k) for u in [i * math.pi / 4 for i in range(8)]], True, a, new)
    def rect(s, x, y, w, h, a=1.2): s.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], True, a)
    def set(s, col, al=1.): s.c.set_source_rgba(col[0] / 255, col[1] / 255, col[2] / 255, al)
    def fill(s, col, al=1.): s.set(col, al); s.c.fill_preserve()
    def stroke(s, w=6., col=INK, al=1., nib=.55):
        """The path's line, drawn with an edged nib held at 40 degrees: thick one way, thin the other."""
        c = s.c; s.set(col, al); c.save(); c.rotate(-.7); c.scale(1, nib); c.set_line_width(w * 1.25); c.stroke_preserve(); c.restore()
    def ink(s, col=None, w=6., sh=None, d=(-10, -9), hi=None, al=1.):
        """Flat colour, a darker crescent at the lower right, a white hairline at the upper left, the ink line."""
        c = s.c; path = c.copy_path()
        if col: s.fill(col, al)
        if sh or hi:
            c.save(); c.clip()
            if sh: c.rectangle(-4000, -4000, 8000, 8000); c.save(); c.translate(*d); c.append_path(path); c.restore(); c.set_fill_rule(C.FILL_RULE_EVEN_ODD); s.set(sh); c.fill(); c.set_fill_rule(C.FILL_RULE_WINDING)
            if hi: c.new_path(); c.save(); c.translate(w * 1.1, w * 1.2); c.append_path(path); c.restore(); s.set(hi, .8); c.set_line_width(w * .45); c.stroke()
            c.restore()
        c.new_path(); c.append_path(path)
        if w: s.stroke(w)
        c.new_path()
    def line(s, pts, w=5., col=INK, a=1.2, al=1., nib=.55): s.curve(pts, False, a); s.stroke(w, col, al, nib); s.c.new_path()
    def dot(s, x, y, r, col=INK, a=.5): s.oval(x, y, r, a=a); s.fill(col); s.c.new_path()
    def union(s, paths, col, w=6., sh=None):
        """Several shapes with one outline round the lot. paths: functions that make a path."""
        for f in paths: f(); s.set(INK); s.c.set_line_width(w * 1.9); s.c.stroke()
        for f in paths: f(); s.fill(col); s.c.new_path()
    def hose(s, pts, w, col, o=5., sh=None, cap='round'):
        c = s.c; n = s.n; c.set_line_cap(dict(round=C.LINE_CAP_ROUND, butt=C.LINE_CAP_BUTT)[cap])
        for k, q in ((w + 2 * o, INK), (w, col)): s.n = n; s.curve(pts, False, 1.1); s.set(q); c.set_line_width(k); c.stroke()
        if sh:
            c.save(); c.translate(w * .16, w * .2); s.n = n; s.curve(pts, False, 1.1); s.set(sh); c.set_line_width(w * .28); c.stroke(); c.restore()
        c.set_line_cap(C.LINE_CAP_ROUND)

    # ---- lettering
    def width(s, tx, size, weight='Black', sp=0.): return sum(glyph(ch, weight)[0] + sp for ch in tx) * size
    def gpath(s, ch, size, weight='Black'):
        em = glyphs(weight)[2]; k = size / em; c = s.c; cur = (0, 0)
        for op, ar in glyph(ch, weight)[1]:
            P = [(x * k, -y * k) for x, y in ar] if ar and ar[0] is not None else []
            if op == 'moveTo': c.move_to(*P[0]); cur = P[0]
            elif op == 'lineTo': c.line_to(*P[0]); cur = P[0]
            elif op == 'curveTo': c.curve_to(*P[0], *P[1], *P[2]); cur = P[2]
            elif op == 'qCurveTo':
                for i in range(len(P) - 1):
                    q = P[i]; e = P[i + 1] if i == len(P) - 2 else ((P[i][0] + P[i + 1][0]) / 2, (P[i][1] + P[i + 1][1]) / 2)
                    c.curve_to(cur[0] + 2 / 3 * (q[0] - cur[0]), cur[1] + 2 / 3 * (q[1] - cur[1]), e[0] + 2 / 3 * (q[0] - e[0]), e[1] + 2 / 3 * (q[1] - e[1]), *e); cur = e
            else: c.close_path()
    def word(s, tx, x, y, size, t0=-9., col=GOLD, back=VERM2, line=None, dep=.055, weight='Black', fit=None, r=0., al='c', lift=0., sq=0., wave=0., stag=.02, sp=.0, fx='slam', lw=None):
        """One word that lands at t0. fx slam: comes in large and hits; rise: grows from its foot. y is the baseline. back: the colour of its thickness."""
        d = s.t - t0 + .05
        if d <= 0: return
        if fit: size = min(size, fit / max(.01, s.width(tx, 1., weight, sp)))
        w = s.width(tx, size, weight, sp); x0 = x - (w / 2 if al == 'c' else w if al == 'r' else 0); c = s.c; o = lw or max(3.5, size * .034)
        mx, my = x0 + w / 2, y - size * .3
        with s.at(mx, my, r):
            L = []; q = -w / 2
            for i, ch in enumerate(tx):
                gw = glyph(ch, weight)[0] * size; e = d - i * stag * min(1., 6 / max(1, len(tx)))
                if e > 0 and ch != ' ':
                    if fx == 'slam': u = clamp(e / .09); k = lerp(1.5, 1., u * u); z = ring(e - .09, 30, 11); kx, ky = k * (1 + .16 * z), k * (1 - .20 * z); dy = 0
                    else: kx = ky = max(.02, pop(e, 24, 13)); dy = 0
                    jx, jy = s.j(size * .006); L.append((ch, q + gw / 2 + jx, size * .3 + jy + dy + wave * math.sin(i * .9 + s.t * 7), (h01(i * 3.3 + len(tx)) - .5) * 5, kx * (1 + sq), ky * (1 - sq), gw))
                q += gw + sp * size
            def each(dx, dy, f):
                for ch, a, b, ro, kx, ky, gw in L:
                    with s.at(a + dx, b + dy, ro, kx, ky): c.translate(-gw / 2, 0); c.new_path(); s.gpath(ch, size, weight); f()
                c.new_path()
            def st(cl, wd): s.set(cl); c.set_line_width(wd); c.stroke()
            D = size * dep
            if back:
                each(D, D, lambda: st(INK, o * 2.3)); 
                for k in range(3): each(D * (3 - k) / 3, D * (3 - k) / 3, lambda: (s.set(back), c.fill_preserve(), st(back, o * .6)))
            if line: each(0, 0, lambda: st(line, o * 4.4))
            each(0, 0, lambda: st(INK, o * 2.1)); each(0, 0, lambda: (s.set(col), c.fill()))

    def small(s, items, x, y, size, col=INK, first=VERM, halo=None, al='c', gap=.24, weight='Black', fit=None):
        """A line of small words [(word, time)], each inked when sung; the line keeps its place from the start."""
        tot = sum(s.width(w, size, weight) for w, _ in items) + gap * size * (len(items) - 1)
        if fit and tot > fit: size *= fit / tot; tot = fit
        q = x - (tot / 2 if al == 'c' else 0); c = s.c
        for i, (w, t0) in enumerate(items):
            ww = s.width(w, size, weight); d = s.t - t0 + .05
            if d > 0:
                k = max(.05, pop(d, 24, 14))
                for ps in (0, 1):
                    if ps == 0 and not halo: continue
                    with s.at(q + ww / 2, y - size * .25, 0, k):
                        c.translate(-ww / 2, size * .25)
                        for n, ch in enumerate(w):
                            c.new_path(); jx, jy = (h01(n + s.tw % 4 * 7.7 + i) - .5) * size * .012, (h01(n * 2 + s.tw % 4 * 3.1) - .5) * size * .012; c.save(); c.translate(jx, jy); s.gpath(ch, size, weight); c.restore()
                            if ps == 0: s.set(halo); c.set_line_width(size * .19); c.stroke()
                            else: s.set(first if (n == 0 and i == 0 and first) else col); c.fill()
                            c.translate(glyph(ch, weight)[0] * size, 0)
            q += ww + gap * size
