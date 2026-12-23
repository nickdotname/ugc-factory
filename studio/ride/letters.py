"""Words as solid things: a font's outlines cut into triangles, with thickness and a rounded edge. No library beyond fontTools."""
import functools, math, os
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
KIT = os.path.join(REPO, 'studio', 'animkit', 'kit', 'fonts')
FONTS = {'anton': os.path.join(REPO, 'fonts', 'Anton-Regular.ttf'), 'poppins': os.path.join(REPO, 'fonts', 'Poppins-Bold.ttf'),
         'mont': os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), 'archivo': os.path.join(KIT, 'archivo-black-400-normal.woff2'),
         'chango': os.path.join(KIT, 'chango-latin-400-normal.woff2')}


@functools.lru_cache(None)
def _font(name):
    from fontTools.ttLib import TTFont
    f = TTFont(FONTS[name]); return f, f.getGlyphSet(), f.getBestCmap(), f['head'].unitsPerEm


@functools.lru_cache(None)
def cap(name):
    """How tall an x-height-and-a-bit lowercase line stands, in ems: what a line's size is measured by."""
    ys = [p[1] for r in rings(name, 'h') for p in r]; return max(ys)


@functools.lru_cache(None)
def rings(name, ch):
    """The glyph's closed outlines, in ems, curves cut fine enough for a letter a metre tall."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    f, gs, cm, upm = _font(name); pen = DecomposingRecordingPen(gs)
    if ord(ch) not in cm: raise ValueError('%s has no %r' % (name, ch))
    gs[cm[ord(ch)]].draw(pen); out, cur = [], []
    def q(p0, p1, p2, n=6): return [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip(p0, p1, p2)) for t in np.linspace(0, 1, n + 1)[1:]]
    for op, a in pen.value:
        if op == 'moveTo': cur = [a[0]]
        elif op == 'lineTo': cur.append(a[0])
        elif op == 'qCurveTo':
            pts = list(a)
            if pts[-1] is None: pts = pts[:-1]; start = tuple((x + y) / 2 for x, y in zip(pts[-1], pts[0])); cur = [start]; pts.append(start)
            for k in range(len(pts) - 1):
                end = pts[k + 1] if k == len(pts) - 2 else tuple((x + y) / 2 for x, y in zip(pts[k], pts[k + 1])); cur += q(cur[-1], pts[k], end)
        elif op == 'curveTo':
            p0 = cur[-1]; p1, p2, p3 = a
            cur += [tuple((1 - t) ** 3 * w + 3 * t * (1 - t) ** 2 * x + 3 * t * t * (1 - t) * y + t ** 3 * z for w, x, y, z in zip(p0, p1, p2, p3)) for t in np.linspace(0, 1, 9)[1:]]
        elif op in ('closePath', 'endPath') and cur: out.append(cur); cur = []
    clean = []
    for r in out:
        p = np.array(r, float) / upm; keep = [0]
        for k in range(1, len(p)):
            if np.hypot(*(p[k] - p[keep[-1]])) > .004: keep.append(k)
        if len(keep) > 1 and np.hypot(*(p[keep[-1]] - p[0])) <= .004: keep.pop()
        if len(keep) > 2: clean.append(p[keep])
    return clean


def area(p): x, y = p[:, 0], p[:, 1]; return .5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def inside(pt, p):
    x, y = pt; c = False; j = len(p) - 1
    for i in range(len(p)):
        if (p[i][1] > y) != (p[j][1] > y) and x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]: c = not c
        j = i
    return c


def groups(rs):
    """[(outer, [holes])]: outers turned anticlockwise, holes clockwise."""
    depth = [sum(inside(r[0], o) for o in rs if o is not r) for r in rs]; out = []
    for r, d in zip(rs, depth):
        if d % 2 == 0: out.append((r if area(r) > 0 else r[::-1], []))
    for r, d in zip(rs, depth):
        if d % 2:
            home = [g for g in out if inside(r[0], g[0])]; min(home, key=lambda g: abs(area(g[0])))[1].append(r if area(r) < 0 else r[::-1])
    return out


def _cross(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def ears(outer, holes):
    """Triangles (index triples into the joined points) of a polygon with holes: bridge the holes, then clip ears."""
    pts = [tuple(p) for p in outer]; loop = list(range(len(pts)))
    for h in sorted(holes, key=lambda h: -h[:, 0].max()):
        k = int(np.argmax(h[:, 0])); base = len(pts); pts += [tuple(p) for p in h]; ring = [base + (k + i) % len(h) for i in range(len(h))] + [base + k]; m = pts[base + k]
        best = None
        for i, v in enumerate(loop):                                           # the nearest corner it can see
            p = pts[v]; d = (p[0] - m[0]) ** 2 + (p[1] - m[1]) ** 2
            if best and d >= best[0]: continue
            ok = True; L = len(loop)
            for e in range(L):
                a, b = pts[loop[e]], pts[loop[(e + 1) % L]]
                if a == p or b == p: continue
                if _cross(m, p, a) * _cross(m, p, b) < 0 and _cross(a, b, m) * _cross(a, b, p) < 0: ok = False; break
            if ok:
                a, b = pts[loop[i - 1]], pts[loop[(i + 1) % L]]                # and the bridge leaves on the inside
                conv = _cross(a, p, b) >= 0; s1, s2 = _cross(a, p, m) > 0, _cross(p, b, m) > 0
                if (s1 and s2) if conv else (s1 or s2): best = (d, i)
        i = best[1] if best else 0; loop = loop[:i + 1] + ring + loop[i:]
    tri = []; guard = 0
    while len(loop) > 3 and guard < 20000:
        n = len(loop); cut = False
        for i in range(n):
            guard += 1; ia, ib, ic = loop[i - 1], loop[i], loop[(i + 1) % n]; a, b, c = pts[ia], pts[ib], pts[ic]
            if _cross(a, b, c) <= 1e-12: continue
            if any(pts[v] not in (a, b, c) and _cross(a, b, pts[v]) >= 0 and _cross(b, c, pts[v]) >= 0 and _cross(c, a, pts[v]) >= 0 for v in loop): continue
            tri.append((ia, ib, ic)); loop.pop(i); cut = True; break
        if not cut: loop.pop(min(range(n), key=lambda i: abs(_cross(pts[loop[i - 1]], pts[loop[i]], pts[loop[(i + 1) % n]]))))
    if len(loop) == 3: tri.append(tuple(loop))
    return np.array(pts), tri


def inset(p, d):
    """The ring moved d inwards (left of its direction), corners mitred, plus the outward normal at every point."""
    a, b = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p; f = lambda v: v / np.maximum(np.hypot(v[:, 0], v[:, 1]), 1e-9)[:, None]
    na, nb = f(a)[:, ::-1] * [1, -1], f(b)[:, ::-1] * [1, -1]; m = f(na + nb); c = np.maximum((m * na).sum(1), .45); return p - m * (d / c)[:, None], na, nb


@functools.lru_cache(None)
def glyph(font, ch, thick=.22, bevel=.022, face=0, side=0):
    """(positions, normals, uv, material) of one solid letter, 1 em = 1, centred on x and z, standing on its baseline."""
    return solid(rings(font, ch), thick, bevel, face, side)


def solid(rs, thick, bevel, face=0, side=0):
    """Any flat outline (rings of points) given thickness and a rounded edge: letters, a car's side view."""
    P, N, U, M = [], [], [], []; hz = thick / 2; rs = [np.asarray(r, float) for r in rs]; lo = min(r[:, 0].min() for r in rs); hi = max(r[:, 0].max() for r in rs); cx = (lo + hi) / 2
    def tri(ps, ns, us, m): P.extend(ps); N.extend(ns); U.extend(us); M.extend([m] * 3)
    steps = [(0.0, hz - bevel, 0.0), (bevel * .3, hz - bevel * .3, .785), (bevel, hz, 1.35)]          # edge: how far in, how far out, which way it faces
    for outer, holes in groups(rs):
        ins = [inset(r, bevel)[0] for r in [outer] + holes]; pts, tr = ears(ins[0], ins[1:])
        for sgn in (1, -1):
            for t in tr: q = [pts[i] for i in (t if sgn > 0 else t[::-1])]; tri([(x - cx, y, sgn * hz) for x, y in q], [(0, 0, sgn)] * 3, [(x, y) for x, y in q], face)
        for r in [outer] + holes:
            lay = [(inset(r, s[0])[0], s[1], s[2]) for s in steps]; _, na, nb = inset(r, 0); n = len(r); smooth = (na * nb).sum(1) > .75; mid = na + nb; mid /= np.maximum(np.hypot(mid[:, 0], mid[:, 1]), 1e-9)[:, None]
            prof = [(q, z, a) for q, z, a in lay][::-1] + [(q, -z, -a) for q, z, a in lay]            # front face edge -> back face edge
            for k in range(n):
                j = (k + 1) % n; e0 = mid[k] if smooth[k] else nb[k]; e1 = mid[j] if smooth[j] else na[j]
                for (qa, za, aa), (qb, zb, ab) in zip(prof, prof[1:]):
                    f = lambda q, z: (q[0] - cx, q[1], z); g = lambda e, a: (e[0] * math.cos(a), e[1] * math.cos(a), math.sin(a))
                    a0, a1, b0, b1 = f(qa[k], za), f(qa[j], za), f(qb[k], zb), f(qb[j], zb); m = side
                    A0, A1, B0, B1 = g(e0, aa), g(e1, aa), g(e0, ab), g(e1, ab)
                    tri([a0, b0, b1], [A0, B0, B1], [(qa[k][0] + qa[k][1], za / thick)] * 1 + [(qb[k][0] + qb[k][1], zb / thick), (qb[j][0] + qb[j][1], zb / thick)], m)
                    tri([a0, b1, a1], [A0, B1, A1], [(qa[k][0] + qa[k][1], za / thick), (qb[j][0] + qb[j][1], zb / thick), (qa[j][0] + qa[j][1], za / thick)], m)
    return np.array(P, 'f4'), np.array(N, 'f4'), np.array(U, 'f4'), np.array(M, 'f4')


@functools.lru_cache(None)
def adv(font, ch):
    f, gs, cm, upm = _font(font); return gs[cm[ord(ch)]].width / upm


def line(font, text, track=.02):
    """[(letter, x of its middle)], width: one line set in ems, centred on 0."""
    x, out = 0.0, []
    for ch in text:
        w = adv(font, ch) * (.8 if ch == ' ' else 1)
        if ch != ' ':
            rs = rings(font, ch); lo, hi = min(r[:, 0].min() for r in rs), max(r[:, 0].max() for r in rs); out.append((ch, x + (lo + hi) / 2))
        x += w + track
    x -= track; return [(c, p - x / 2) for c, p in out], x
