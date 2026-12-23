"""The page the crowd games are drawn on: draw.c behind a few Python calls, the camera, the capsules of a person, the lettering.

Lettering: the title and every word on the sun are outlines bent into a shape (an arch, a circle, half a circle), the way San
Francisco's 1966-68 dance posters filled every gap with letters. Ours are Chango / Anton outlines and our own warps."""
import ctypes, functools, json, math, os, subprocess, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); W, H = 1080, 1920
F32 = np.ctypeslib.ndpointer(np.float32, flags='C'); U8 = np.ctypeslib.ndpointer(np.uint8, flags='C')


def lib():
    src = os.path.join(HERE, 'draw.c'); so = os.path.join(os.environ.get('TMPDIR', '/tmp'), 'cq-crowd-%d.so' % int(os.path.getmtime(src) * 10))
    if not os.path.exists(so): part = so + '.%d' % os.getpid(); subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', part, src, '-lm'], check=True); os.replace(part, so)
    L = ctypes.CDLL(so); f, i = ctypes.c_float, ctypes.c_int
    for name, args in dict(init=[ctypes.c_uint], aim=[f, f], sky=[F32], plate=[U8, F32], crowd=[F32, F32, i, f], caps_over=[F32, i], air=[F32, i, f, f, f], mask=[U8, i, i] + [f] * 7 + [i], spot=[f] * 4, finish=[U8, f, f, i]).items():
        fn = getattr(L, name); fn.argtypes = args; fn.restype = None
    return L


a32 = lambda v: np.ascontiguousarray(np.asarray(v, np.float32))


class Cam:
    def __init__(self, f=1130, h=4.55, hor=905): self.f, self.h, self.hor, self.x = f, h, hor, 0.0
    def __call__(self, p): z = np.maximum(p[..., 2], .5); s = self.f / z; return W / 2 + (p[..., 0] - self.x) * s, self.hor + (self.h - p[..., 1]) * s, s


def capsules(c, J, WL, loc, cam, fill, rim, sun):
    """(n, K, 20) capsules, and their depth, for a crowd c with joints J. fill, rim: (n, 3) the light in front of and behind each."""
    n = c.n; out = []; dep = []; o1 = np.ones(n); hd = loc['hd']; pel = loc['pel']; che = loc['che']; up = J['up']; s_ = c.h
    def add(a, ra, b, rb, col, sh0=1.0, sh1=1.0, on=None, bias=0.0, flat=None, glow=None):
        xa, ya, sa = cam(a); xb, yb, sb = cam(b); q = np.zeros((n, 20)); q[:, 0], q[:, 1], q[:, 2], q[:, 3], q[:, 4], q[:, 5] = xa, ya, ra * s_ * sa, xb, yb, rb * s_ * sb; q[:, 6:9] = col; q[:, 9:12] = fill if glow is None else np.maximum(fill, glow); q[:, 12:15] = rim
        q[:, 15] = sh0; q[:, 16] = sh1; mx, my = (xa + xb) / 2 - sun[0], (ya + yb) / 2 - sun[1]; d = np.hypot(mx, my) + 60; q[:, 17], q[:, 18] = -mx / d, -my / d - .18; 
        if on is not None: q[~on, 0:6] = [-9999, -9999, 0, -9999, -9999, 0]
        if flat is not None: q[:, 19] = 1
        out.append(q); dep.append((a[:, 2] + b[:, 2]) / 2 - bias)
    hk = 1.26      # heads a quarter bigger than life: they read as people at forty pixels
    at = lambda base, a, u, f: WL(base[:, 0] + a, base[:, 1] + u, base[:, 2] + f)
    ah = lambda a, u, f: WL(hd[:, 0] + a * hk, hd[:, 1] + u * hk, hd[:, 2] + f * hk); addh = lambda p, ra, q, rb, *r, **k: add(p, ra * hk, q, rb * hk, *r, **k)
    w = c.w; t = c.wear[:, None]; top, skin, pants = c.top, c.skin, c.pants; dress = c.wear == 2; sleeve = np.where((t == 1) | (t == 3), top, skin); leg = np.where(dress[:, None], skin, pants); hat = c.hat > 0
    for q in 'LR':
        add(J['hp' + q], .100 * w, J['kn' + q], .070, leg, .62, .42); add(J['kn' + q], .069, J['fo' + q], .054, leg, .42, .22); add(J['fo' + q], .044, J['toe' + q], .040, np.where(c.top.mean(1)[:, None] > .6, .8, .12) * o1[:, None], .3, .34)
        add(J['sh' + q], .074 * w, J['el' + q], .060, top, .95, .95); add(J['el' + q], .056, J['ha' + q], .042, sleeve, .95, 1.0); add(J['ha' + q], .050, J['ha' + q] + (J['ha' + q] - J['el' + q]) * .20, .040, skin, 1.05, 1.05, bias=.02)
    add(at(pel, -.045, -.02, 0), .118 * w, at(pel, .045, -.02, 0), .118 * w, np.where(dress[:, None], top, pants), .62, .62); add(J['pel'], .128 * w, at(che, 0, -.095, 0), .166 * w, top, .55, .95, bias=.01)
    nk = at(che, 0, .085, 0); [add(nk, .060, J['sh' + q], .066 * w, top, .95, .95, bias=.03) for q in 'LR']
    add(at(pel, 0, .10, 0), .130 * w, at(pel, 0, -.40, 0), .235 * w, top, .72, .40, on=dress, bias=.12)
    add(at(che, -.012, .02, .105 * w), .030, at(pel, -.01, .06, .10 * w), .036, np.array([.92, .90, .86]), .95, .62, on=c.wear == 3, bias=.10)      # the shirt inside an open jacket
    add(J['che'], .052, J['hd'], .050, skin, .75, .75, bias=-.01)
    addh(ah(0, -.045, .005), .082, ah(0, .035, 0), .106, skin, 1.0, 1.0, bias=.02)
    hair = c.hair; H_ = c.haircol; cap_ = (hair == 5) & ~hat; bean = (hair == 6) & ~hat; bald = hair == 7; short = ((hair == 0) | (hair == 5) | (hair == 3) | (hair == 4) | (hat & ~bald))
    addh(ah(0, .045, -.035), .112, ah(0, .070, -.01), .108, H_, 1, 1, on=short, bias=-.005); addh(ah(-.034, .112, .012), .080, ah(.034, .118, .012), .078, H_, 1, 1, on=short & ~cap_ & ~hat, bias=.10)
    addh(ah(0, .10, -.05), .185, ah(0, .13, -.04), .180, H_, 1, 1, on=(hair == 1) & ~hat, bias=-.06); addh(ah(0, .135, .02), .115, ah(0, .14, .02), .115, H_, 1, 1, on=(hair == 1) & ~hat, bias=.03)
    lng = hair == 2; addh(ah(0, .045, -.045), .120, ah(0, -.26, -.10), .125, H_, 1, .8, on=lng, bias=-.04); addh(ah(-.034, .108, .012), .084, ah(.034, .108, .012), .084, H_, 1, 1, on=lng & ~hat, bias=.09)
    addh(ah(0, .215, -.03), .062, ah(0, .225, -.03), .060, H_, 1, 1, on=(hair == 3) & ~hat, bias=-.02); addh(ah(.09, .10, -.10), .045, ah(.19, -.12, -.12), .028, H_, 1, 1, on=hair == 4, bias=-.02)
    addh(ah(-.03, .095, .01), .098, ah(.03, .095, .01), .098, top * .8 + .05, 1, 1, on=cap_, bias=.05); addh(ah(-.045, .108, .10), .022, ah(.045, .108, .10), .022, top * .8 + .05, 1, 1, on=cap_, bias=.14)
    addh(ah(0, .06, 0), .118, ah(0, .15, -.02), .085, top * .7 + .1, 1, 1, on=bean, bias=.06); addh(ah(-.075, .092, .045), .030, ah(.075, .092, .045), .030, top * .9 + .1, 1, 1, on=bean, bias=.12)
    # faces: two eyes and a mouth, for those near enough to have one
    scl = cam(J['hd'])[2]; near = (scl * .1 > 9) & (np.abs(c.yaw) < 1.2); shut = getattr(c, 'shut', np.zeros(n, bool)); ink = np.array([.004, .002, .006]); mood = getattr(c, 'mood', np.zeros(n))      # mood 1 an open mouth, -1 a flat line
    for q in (-1, 1):
        addh(ah(q * .040, .004, .10), np.where(shut, .007, .0125), ah(q * (.040 + .018 * shut), .012 - .012 * shut, .10), np.where(shut, .007, .0125), ink, 1, 1, on=near & ~c.shade, bias=.2, flat=1)
        addh(ah(q * .024, .012, .10), .026, ah(q * .058, .012, .095), .024, ink, 1, 1, on=near & c.shade, bias=.2, flat=1)
    addh(ah(-.026, -.054, .095), np.where(mood > .5, .019, .008), ah(.026, -.054, .095), np.where(mood > .5, .019, .008), np.array([.012, .002, .004]), 1, 1, on=near, bias=.2, flat=1)
    # the duo's hats (studio/duo.py's drawing, in the round)
    for k, main, tip, tr, h0 in ((1, (.80, .035, .025), (.215, .17, -.02), .036, .115), (2, (.03, .24, .82), (.03, .44, -.03), .018, .112)):
        on = c.hat == k; M = np.array(main); g = np.array([.55, .55, .55]); mid = (.09, .27, -.01) if k == 1 else (.015, .26, -.015)
        addh(ah(0, .10, 0), h0, ah(*mid), .072 if k == 1 else .066, M, 1, 1, on=on, bias=.06, glow=g); addh(ah(*mid), .070 if k == 1 else .066, ah(*tip), tr, M, 1, 1, on=on, bias=.05, glow=g)
        addh(ah(-.085, .080, .035), .040, ah(.085, .080, .035), .040, np.array([.92, .90, .87]), 1, 1, on=on, bias=.12, glow=g); addh(ah(*tip), .046, ah(*tip), .046, np.array([.92, .90, .87]), 1, 1, on=on, bias=.12, glow=g)
        if k == 2: addh(ah(-.045, .215, .05), .020, ah(.055, .215, .05), .020, np.array([.35, .70, .95]), 1, 1, on=on, bias=.13, glow=g)
    return np.stack(out, 1), np.stack(dep, 1)


def pile(c, caps, dep, extra=()):
    """Everybody's capsules in one list, far row first and far limb first; extra: [(row, depth of its owner, capsules (k, 20))]. -> caps, [first, count] per row (row = rows - 1 .. 0)"""
    n, K = caps.shape[:2]; o = np.argsort(-dep, 1); caps = np.take_along_axis(caps, o[..., None], 1); order = np.argsort(-c.z, kind='stable'); parts = []; spans = []
    for r in range(c.rows - 1, -1, -1):
        rows = [(c.z[i], caps[i][caps[i][:, 0] > -9000]) for i in order if c.row[i] == r] + [(z, q) for rr, z, q in extra if rr == r]; rows.sort(key=lambda v: -v[0]); a = sum(len(p) for p in parts); parts += [q for _z, q in rows]; spans.append((a, sum(len(p) for p in parts) - a))
    return a32(np.concatenate(parts)), spans


# ---------------------------------------------------------------- letters bent into shapes
@functools.lru_cache(None)
def font(name):
    from fontTools.ttLib import TTFont
    f = TTFont(os.path.join(REPO, 'fonts', name) if os.path.exists(os.path.join(REPO, 'fonts', name)) else os.path.join(REPO, 'studio', 'animkit', 'kit', 'fonts', name)); return f, f.getGlyphSet(), f.getBestCmap()


def outline(text, name, gap=0.0):
    """Contours of a line of type as dense point lists, x in 0..1 across the line, y in 0..1 from its foot to its head."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    f, gs, cm = font(name); x = 0.0; out = []; upm = f['head'].unitsPerEm
    for ch in text:
        g = cm.get(ord(ch)) or cm[ord('?')]; pen = DecomposingRecordingPen(gs); gs[g].draw(pen); cur = []
        for op, a in pen.value:
            if op == 'moveTo': cur = [a[0]]
            elif op == 'lineTo': cur += [tuple(np.array(cur[-1]) * (1 - k / 10) + np.array(a[0]) * k / 10) for k in range(1, 11)]
            elif op == 'qCurveTo':
                pts = list(a)
                if pts[-1] is None: pts = pts[:-1]; st = tuple((np.array(pts[-1]) + np.array(pts[0])) / 2); cur = [st]; pts.append(st)
                p0 = np.array(cur[-1], float)
                for i in range(len(pts) - 1):
                    c_ = np.array(pts[i], float); e = np.array(pts[-1], float) if i == len(pts) - 2 else (c_ + np.array(pts[i + 1])) / 2
                    cur += [tuple((1 - t) ** 2 * p0 + 2 * t * (1 - t) * c_ + t * t * e) for t in (np.arange(1, 9) / 8)]; p0 = e
            elif op == 'curveTo': p0, p1, p2, p3 = [np.array(q, float) for q in (cur[-1],) + tuple(a)]; cur += [tuple((1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * p1 + 3 * t * t * (1 - t) * p2 + t ** 3 * p3) for t in (np.arange(1, 11) / 10)]
            elif op in ('closePath', 'endPath') and cur: q = np.array(cur + [tuple(np.array(cur[-1]) * (1 - k / 10) + np.array(cur[0]) * k / 10) for k in range(1, 10)], float); q[:, 0] += x; out.append(q); cur = []
        x += gs[g].width + gap * upm
    A = np.concatenate(out); lo, hi = A.min(0), A.max(0); base = min(0, lo[1]) if any(ch in ',;gjpqyQ' for ch in text) else lo[1]
    return [np.stack([(q[:, 0] - lo[0]) / (hi[0] - lo[0]), (q[:, 1] - base) / (hi[1] - base)], 1) for q in out], (hi[0] - lo[0]) / (hi[1] - base)


def fillmask(polys, w, h):
    m = np.zeros((h * 2, w * 2), np.uint8); cv2.fillPoly(m, [np.round(q * 2 * 16).astype(np.int32) for q in polys], 255, cv2.LINE_AA, 4); return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)


def bent(lines, w, h, side=0, name='chango-latin-400-normal.woff2', gap=20, round_=.80):
    """Lines of type filling a circle (side 0) or its left / right half (-1, 1): the heads of the first line and the feet of the last
    follow the circle, so the letters grow towards the middle and stay easy to read."""
    n = len(lines); polys = []
    for k, s in enumerate(lines):
        o, _ = outline(s, name)
        for q in o:
            x = 2 * q[:, 0] - 1 if side == 0 else q[:, 0] - 1 if side < 0 else q[:, 0]; c = np.sqrt(1 - (x * round_) ** 2); top, foot = h / 2 * (1 - c), h / 2 * (1 + c); e0, e1 = top + (foot - top) * k / n + gap / 2 * (k > 0), top + (foot - top) * (k + 1) / n - gap / 2 * (k < n - 1); polys.append(np.stack([4 + (w - 8) * q[:, 0], e1 + (e0 - e1) * q[:, 1]], 1))
    return fillmask(polys, w, h)


def arch(text, w, h, rise, bow=.0, name='chango-latin-400-normal.woff2', swell=.0):
    """One line over the sun: its foot follows an arch `rise` px high, its head stays nearer level, so the middle letters are
    short and the outer ones tall, as on the posters."""
    o, _ = outline(text, name); polys = []
    for q in o: u = q[:, 0] * 2 - 1; foot = h - 4 - rise * (1 - u * u) ; head = 4 + bow * u * u; polys.append(np.stack([4 + (w - 8) * q[:, 0], foot + (head - foot) * q[:, 1]], 1))
    return fillmask(polys, w, h)
