"""A vase painter's hand in cairo: silhouettes with incised lines, black on clay or clay on black, white slip and dark red for what matters, letters cut
like an inscription, and the ornament bands that never stop running. Units are the ribbon's (wheel.py): 500 a radian, 500 a unit of height.
Held shapes are redrawn 12 times a second, each point a hair off. GOLD is found again by the shader and turns to metal."""
import math
import numpy as np, cairocffi as C

CLAY, BLACK, SLIP, RED, WINE, GOLD, JACK = (208, 100, 46), (25, 20, 20), (242, 229, 202), (142, 34, 28), (92, 18, 34), (255, 214, 0), (122, 52, 26)
TAU = 2 * math.pi


def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def ease(a, b, t): u = clamp((t - a) / (b - a)); return u * u * (3 - 2 * u)
def inn(a, b, t): return clamp((t - a) / (b - a)) ** 3
def outq(a, b, t): return 1 - (1 - clamp((t - a) / (b - a))) ** 3
def lerp(a, b, u): return a + (b - a) * u
def pop(d, w=20., k=9.): return 0. if d <= 0 else 1 - math.exp(-k * d) * math.cos(w * d)
def ring(d, w=26., k=7.): return 0. if d < 0 else math.exp(-k * d) * math.sin(w * d)
def h01(n): s = math.sin(n * 127.1 + 11.7) * 43758.5453; return s - math.floor(s)
def key(t, *ks):
    if t <= ks[0][0]: return ks[0][1]
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if t < b: return lerp(va, vb, ease(a, b, t))
    return ks[-1][1]


# letters: strokes on a box 1 high, w wide; every stroke flares at its ends like a chisel cut
_o = lambda cx, cy, rx, ry, a=0, b=360, n=14: [(cx + rx * math.cos(math.radians(a + (b - a) * i / n)), cy + ry * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]
GL = {
 'A': (.74, [[(0, 1), (.37, 0)], [(.37, 0), (.74, 1)], [(.14, .66), (.60, .60)]]), 'B': (.60, [[(.05, 0), (.05, 1)], [(.05, .02), (.52, .24), (.07, .47)], [(.07, .47), (.60, .74), (.05, .98)]]),
 'C': (.66, [_o(.42, .5, .40, .48, 310, 50)]), 'D': (.70, [[(.05, 0), (.05, 1)], [(.05, .02)] + _o(.12, .5, .56, .48, -80, 80, 9) + [(.05, .98)]]),
 'E': (.56, [[(.06, 0), (.06, 1)], [(.06, .03), (.56, .0)], [(.06, .5), (.48, .47)], [(.06, .97), (.56, 1.)]]), 'F': (.54, [[(.06, 0), (.06, 1)], [(.06, .03), (.54, 0)], [(.06, .48), (.46, .45)]]),
 'G': (.72, [_o(.42, .5, .40, .48, 312, 20), [(.44, .56), (.80, .56)], [(.78, .56), (.78, .96)]]), 'H': (.68, [[(.05, 0), (.05, 1)], [(.63, 0), (.63, 1)], [(.05, .50), (.63, .48)]]),
 'I': (.16, [[(.08, 0), (.08, 1)]]), 'K': (.64, [[(.06, 0), (.06, 1)], [(.60, 0), (.08, .55)], [(.22, .42), (.64, 1)]]), 'L': (.54, [[(.06, 0), (.06, 1)], [(.06, .97), (.54, .94)]]),
 'M': (.86, [[(.02, 1), (.12, 0)], [(.12, 0), (.43, .66)], [(.43, .66), (.74, 0)], [(.74, 0), (.84, 1)]]), 'N': (.70, [[(.05, 1), (.05, 0)], [(.05, 0), (.65, 1)], [(.65, 1), (.65, 0)]]),
 'O': (.82, [_o(.41, .5, .39, .48, 0, 360, 22)]), 'P': (.58, [[(.05, 0), (.05, 1)], [(.05, .02), (.42, .04), (.58, .27), (.42, .52), (.06, .55)]]), 'Q': (.84, [_o(.41, .5, .39, .48, 0, 360, 22), [(.48, .66), (.86, 1.08)]]),
 'R': (.62, [[(.05, 0), (.05, 1)], [(.05, .02), (.42, .04), (.56, .25), (.40, .48), (.06, .50)], [(.26, .50), (.64, 1)]]), 'S': (.56, [[(.55, .06), (.08, .10), (.10, .38), (.50, .58), (.52, .90), (.03, .95)]]),
 'T': (.66, [[(.33, 0), (.33, 1)], [(0, .03), (.66, .01)]]), 'U': (.68, [[(.05, 0), (.05, .62), (.18, .92), (.36, .98), (.52, .90), (.63, .62), (.63, 0)]]), 'V': (.70, [[(0, 0), (.35, 1)], [(.35, 1), (.70, 0)]]),
 'W': (.96, [[(0, 0), (.22, 1)], [(.22, 1), (.48, .30)], [(.48, .30), (.74, 1)], [(.74, 1), (.96, 0)]]), 'X': (.68, [[(0, 0), (.68, 1)], [(.68, 0), (0, 1)]]), 'Y': (.66, [[(0, 0), (.33, .50)], [(.66, 0), (.33, .50)], [(.33, .50), (.33, 1)]]),
 "'": (.14, [[(.10, -.04), (.05, .24)]]), ',': (.14, [[(.10, .90), (.02, 1.16)]]), '-': (.4, [[(.04, .5), (.36, .5)]]), '!': (.18, [[(.09, -.05), (.09, .68)], [(.09, .90), (.09, 1.)]]), '?': (.5, [[(.04, .16), (.24, 0), (.46, .2), (.24, .46), (.24, .68)], [(.24, .90), (.24, 1.)]]),
 '#': (.72, [[(.24, .02), (.14, .98)], [(.58, .02), (.48, .98)], [(.04, .34), (.70, .34)], [(.0, .68), (.66, .68)]]), '$': (.60, [[(.55, .16), (.10, .16), (.12, .42), (.50, .58), (.52, .84), (.05, .86)], [(.30, -.06), (.30, 1.08)]]),
 '@': (.94, [_o(.46, .5, .45, .50, 60, 380, 22), _o(.46, .5, .19, .21, 0, 360, 14), [(.66, .30), (.67, .66), (.86, .68)]]), ' ': (.34, []), '.': (.16, [[(.08, .92), (.08, 1.)]]), '*': (.5, [[(.25, 0), (.25, .5)], [(.03, .12), (.47, .38)], [(.47, .12), (.03, .38)]]),
}


def _chisel(pts, w):
    """One stroke as an outline: thinner in the middle, spread at both ends."""
    p = np.array(pts, float); d = np.gradient(p, axis=0) if len(p) > 2 else np.array([p[1] - p[0]] * 2)
    if len(p) == 2: p = np.array([p[0], p[0] * .5 + p[1] * .5, p[1]]); d = np.array([d[0]] * 3)
    L = np.hypot(d[:, 0], d[:, 1]) + 1e-9; n = np.stack([-d[:, 1] / L, d[:, 0] / L], 1); s = np.linspace(-1, 1, len(p)); k = w * (.86 + .34 * np.abs(s) ** 3)[:, None]
    return np.vstack([p + n * k, (p - n * k)[::-1]])


class Pal:
    def __init__(s, f, g, l, name): s.F, s.G, s.L, s.name = f, g, l, name
BF, RF, WG = Pal(BLACK, CLAY, CLAY, 'bf'), Pal(CLAY, BLACK, BLACK, 'rf'), Pal(BLACK, SLIP, SLIP, 'wg')


class Brush:
    def __init__(s, w, h, win, t, clear=False):
        s.sf = C.ImageSurface(C.FORMAT_ARGB32 if clear else C.FORMAT_RGB24, w, h); s.c = c = C.Context(s.sf); s.t = t; s.tw = int(t * 12 + 1e-6); s.n = 0; s.w, s.h = w, h; s.P = BF
        c.set_line_join(C.LINE_JOIN_ROUND); c.set_line_cap(C.LINE_CAP_ROUND); c.scale(win[2], win[2]); c.translate(-win[0], -win[1]); s.sc = win[2]; s.x0, s.x1 = win[0], win[0] + w / win[2]; s.y0, s.y1 = win[1], win[1] + h / win[2]
    def array(s): s.sf.flush(); return np.frombuffer(s.sf.get_data(), np.uint8).reshape(s.h, -1, 4)[:, :s.w].copy()

    class _At:
        def __init__(a, p, x, y, r, sx, sy): a.p, a.v = p, (x, y, r, sx, sy)
        def __enter__(a):
            c = a.p.c; x, y, r, sx, sy = a.v; c.save(); c.translate(x, y); c.rotate(math.radians(r)); c.scale(sx or 1e-4, sy or 1e-4)
        def __exit__(a, *_): a.p.c.restore()
    def at(s, x, y, r=0, sx=1, sy=None): return s._At(s, x, y, r, sx, sx if sy is None else sy)

    def col(s, c, a=1): s.c.set_source_rgba(c[0] / 255, c[1] / 255, c[2] / 255, a)
    def j(s, k=1.1): s.n += 1; return (h01(s.n * 3.1 + s.tw * 7.7) - .5) * 2 * k
    def wk(s, k): m = s.c.get_matrix(); return k * s.sc / (math.sqrt(abs(m.xx * m.yy - m.xy * m.yx)) + 1e-6)            # a wobble the same size however far in we are
    def paint(s, fill=None, line=None, lw=3, a=1):
        if fill is not None: s.col(fill, a); (s.c.fill_preserve if line is not None else s.c.fill)()
        if line is not None: s.col(line, a); s.c.set_line_width(lw); s.c.stroke()
        s.c.new_path()
    def poly(s, pts, fill=None, line=None, lw=3, close=True, wob=1.):
        s.c.new_path(); wob = s.wk(wob)
        for x, y in pts: s.c.line_to(x + s.j(wob), y + s.j(wob))
        if close: s.c.close_path()
        s.paint(fill, line, lw)
    def curve(s, pts, fill=None, line=None, lw=3, close=False, wob=1.):
        """A smooth line through the points."""
        wob = s.wk(wob)
        q = [(x + s.j(wob), y + s.j(wob)) for x, y in pts]; n = len(q); c = s.c; c.new_path(); c.move_to(*q[0])
        g = (lambda i: q[i % n]) if close else (lambda i: q[min(n - 1, max(0, i))])
        for i in range(n if close else n - 1):
            a, b, d, e = g(i - 1), g(i), g(i + 1), g(i + 2); c.curve_to(b[0] + (d[0] - a[0]) / 6, b[1] + (d[1] - a[1]) / 6, d[0] - (e[0] - b[0]) / 6, d[1] - (e[1] - b[1]) / 6, d[0], d[1])
        if close: c.close_path()
        s.paint(fill, line, lw)
    def dot(s, x, y, r, fill=None, line=None, lw=3, ry=None, rot=0):
        c = s.c; c.save(); c.translate(x, y); c.rotate(math.radians(rot)); c.scale(max(r, 1e-3), max(ry if ry is not None else r, 1e-3)); c.new_path(); c.arc(0, 0, 1, 0, TAU); c.restore(); s.paint(fill, line, lw)
    def line(s, pts, col, lw=3): s.c.set_line_width(lw); s.curve(pts, None, col, lw)
    def spiral(s, x, y, r, col, lw=2.5, turns=1.6, a0=0., d=1): s.line([(x + r * (1 - i / 14) * math.cos(a0 + d * i / 14 * turns * TAU), y + r * (1 - i / 14) * math.sin(a0 + d * i / 14 * turns * TAU)) for i in range(14)], col, lw)
    def rect(s, x, y, w, h, fill): s.c.new_path(); s.c.rectangle(x, y, w, h); s.paint(fill)

    # ---- words
    def width(s, txt, h, gap=.17): return sum(GL[ch][0] for ch in txt) * h + gap * h * (len(txt) - 1)
    def word(s, txt, x, y, h, col=None, d=9., w=None, edge=None, thick=.085, stag=.03, fall=0., rot=0., each=None, gap=.17, over=None, lw=None):
        """Letters centred on x, y their middle, h tall (w: squeeze to this width). d: seconds since it was sung; each letter lands with overshoot.
        each(i, n) -> (dx, dy, turn, scale) moves single letters. edge: outline colour."""
        if d <= 0: return
        P = s.P; col = col or P.F; n = len(txt); W0 = s.width(txt, h, gap); k = 1. if not w or W0 <= w else w / W0; X = x - W0 * k / 2
        for i, ch in enumerate(txt):
            gw, st = GL[ch]; dd = d - i * stag; cx = X + gw * h * k / 2; X += (gw + gap) * h * k
            if dd <= 0 or not st: continue
            e = pop(dd, 24, 11); q = each(i, n) if each else (0, 0, 0, 1); sc = q[3] * (1.4 - .4 * e if not fall else 1.); fy = -fall * (1 - outq(0, .10, dd)) if fall else 0.; sq = 1 - .25 * ring(dd - .08, 30, 10) if fall else 1.
            with s.at(cx + q[0], y + h / 2 + q[1] + fy, q[2] + rot + 2.2 * (h01(i * 5 + n) - .5), sc * k * (2 - sq), sc * sq):
                c = s.c; c.new_path()
                for l in st:
                    for m, (a, b) in enumerate(_chisel([((a - gw / 2) * h, (b - 1) * h) for a, b in l], thick * h)): (c.move_to if m == 0 else c.line_to)(a + s.j(.5), b + s.j(.5))
                    c.close_path()
                c.set_fill_rule(C.FILL_RULE_WINDING)
                if edge is not None: s.col(edge); c.set_line_width(lw or h * .13); c.stroke_preserve()
                s.col(over(i) if over else col); c.fill(); c.new_path()
    def big(s, txt, x, y, h, d, w=780, col=SLIP, **k): s.word(txt, x, y, h, col, d, w, edge=BLACK if s.P is not RF else SLIP if col == RED else RED, thick=.105, lw=h * .15, **k)

    # ---- people
    def seg(s, a, b, w0, w1, wb, fill, line, lw=2.6):
        """One muscle from a to b: w0 wide, swelling to wb a third of the way, w1 at the end."""
        dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) + 1e-6; nx, ny = -dy / L, dx / L; r = [(0, w0), (.33, wb), (.72, (wb + w1) / 2 * .92), (1, w1)]
        p = [(a[0] + dx * u + nx * w, a[1] + dy * u + ny * w) for u, w in r] + [(b[0] + dx / L * w1 * .8, b[1] + dy / L * w1 * .8)] + [(a[0] + dx * u - nx * w, a[1] + dy * u - ny * w) for u, w in r[::-1]] + [(a[0] - dx / L * w0 * .8, a[1] - dy / L * w0 * .8)]
        s.curve(p, fill, line, lw, True, .6)
    def hand(s, x, y, r, ang=0, grip=False, fill=None, point=False):
        """r: about half a palm. Fingers point along ang (degrees, 0 = right)."""
        P = s.P; f = fill or P.F
        with s.at(x, y, ang, r):
            s.dot(.2, 0, .95, f, P.L, .12, .72)
            for i in range(4):
                yy = -.52 + .35 * i
                if grip or (point and i): s.dot(.72, yy, .42, f, P.L, .10, .24)
                else: s.c.set_line_width(.36); s.line([(.7, yy), (1.35, yy * 1.35), (1.95 - .16 * abs(i - 1.4) + .5 * point, yy * (1.5 if not point else .7))], f, .36); s.line([(.75, yy + .18), (1.5, yy * 1.4 + .2)], P.L, .06) if i < 3 else None
            s.line([(.1, -.6), (.55, -1.1), (.95, -1.25)] if not grip else [(.2, -.5), (.8, -.75), (1.05, -.3)], f, .40)
    def head(s, x, y, r, hair='plain', look=(.3, 0), mouth=0., brow=0., rot=0., beard=0, lid=0., face=None, smile=0., extra=None):
        """Profile to the right, r = head height, (x, y) = top of the neck. Eye from the front, as they drew it."""
        P = s.P; f = face or P.F; L = P.L if face is None else BLACK; w = .022
        with s.at(x, y, rot, r):
            j = .16 * mouth
            if hair == 'curls': [s.dot(cx, cy, .20, BLACK, CLAY, .018) for cx, cy in ((-.40, -.30), (-.34, -.10))]
            c = s.c; c.new_path(); c.move_to(-.22, .20)
            for q in (((-.20, -.05), (-.44, -.20), (-.42, -.55)), ((-.42, -.86), (-.14, -1.0), (.08, -.97)), ((.26, -.95), (.33, -.82), (.35, -.70)), ((.40, -.60), (.47, -.52), (.51, -.45)), ((.50, -.39), (.42, -.39), (.38, -.38)), ((.40, -.35), (.44, -.34), (.42, -.30))): c.curve_to(*q[0], *q[1], *q[2])
            c.line_to(.24, -.285 + .0 * j); c.line_to(.40, -.26 + j)
            for q in (((.42, -.22 + j), (.38, -.18 + j), (.36, -.17 + j)), ((.40, -.10 + j), (.36, -.02 + j), (.26, -.02 + j)), ((.14, .0 + j * .6), (.08, -.02), (.06, .22))): c.curve_to(*q[0], *q[1], *q[2])
            c.close_path(); s.paint(f, L, w * 1.2)
            if smile: s.line([(.40, -.28), (.30, -.26), (.22, -.32 - .05 * smile)], L, w)
            s.line([(.05, -.30), (.0, -.46), (-.09, -.44), (-.08, -.32), (-.0, -.28)], L, w)                      # ear
            if beard:
                k = beard; bc = BLACK if beard < 9 else SLIP; ln = CLAY if beard < 9 else BLACK; k = min(k, 2.2)
                s.curve([(-.10, -.34), (.10, -.34), (.24, -.24), (.40, -.24 + j), (.44, -.05 + j), (.36, .20 * k + j), (.42, .38 * k + j), (.18, .26 * k + j), (-.02, .06)], bc, ln, w, True, 1.)
                for i in range(5): s.line([(.0 + .08 * i, -.22 + .02 * i), (.08 + .07 * i, .0 + j), (.20 + .045 * i, .24 * k + j)], ln, w * .7)
                s.c.set_line_width(.05); s.line([(.42, -.355), (.30, -.33), (.24, -.22)], bc, .055)
            # the eye
            ex, ey = .20, -.60; op = 1 - lid
            s.curve([(ex - .17, ey + .01), (ex - .05, ey - .095 * op), (ex + .08, ey - .07 * op), (ex + .15, ey + .03), (ex + .03, ey + .07 * max(op, .3)), (ex - .08, ey + .06 * max(op, .3))], SLIP, BLACK if f != BLACK else L, w * 1.1, True, .6)
            s.dot(ex + .06 * look[0], ey + .035 * look[1] - .005, .058 * min(1, .4 + op), BLACK)
            if lid > .3: s.line([(ex - .17, ey), (ex, ey - .02), (ex + .14, ey + .03)], BLACK, .05)
            s.line([(ex - .19, ey - .12 - .05 * brow + .05 * max(0, -brow)), (ex - .02, ey - .20 - .07 * brow), (ex + .15, ey - .13 - .02 * brow - .08 * min(0, brow) * -1)], L if hair != 'curls' or P is not RF else BLACK, w * 2)
            # what is on it
            if hair == 'curls':
                for i, (cx, cy, cr) in enumerate(((-.42, -.52, .21), (-.44, -.74, .22), (-.30, -.95, .23), (-.08, -1.08, .23), (.14, -1.07, .22), (.31, -.95, .19), (.36, -.82, .13), (-.20, -.76, .20), (.04, -.90, .19), (-.24, -.56, .16))):
                    a = .012 * math.sin(s.tw * 1.3 + i); s.dot(cx + a, cy - a, cr, BLACK, CLAY, .016); s.spiral(cx + a, cy - a, cr * .68, CLAY, .016, 1.35, i * 1.3 + s.tw * .05)
            elif hair in ('plain', 'old', 'lady'):
                hc = BLACK if hair != 'old' else SLIP; hl = CLAY if hair != 'old' else BLACK
                s.curve([(.34, -.74), (.28, -.92), (.05, -1.04), (-.26, -.98), (-.48, -.70), (-.46, -.34), (-.30, -.06), (-.18, -.20), (-.12, -.46), (.02, -.66), (.16, -.76)], hc, hl, w, True, 1.)
                for i in range(7): a = i / 6; s.line([(.26 - .1 * a, -.80 - .02 * a), (-.05 - .2 * a, -.90 + .15 * a), (-.24 - .12 * a, -.62 + .30 * a), (-.30 + .02 * a, -.30 + .12 * a)], hl, w * .7)
                if hair == 'lady': s.dot(-.52, -.62, .17, hc, hl, w); s.spiral(-.52, -.62, .11, hl, w)
                s.line([(.33, -.80), (-.05, -.78), (-.46, -.56)], RED if hair != 'old' else GOLD, .07)
            elif hair == 'helmet':
                s.curve([(.36, -.66), (.30, -.92), (.05, -1.05), (-.28, -.98), (-.46, -.68), (-.40, -.26), (-.24, -.04), (-.12, -.20), (.10, -.40), (.10, -.05), (.32, -.12), (.26, -.44), (.40, -.40)], P.F if P is RF else BLACK, L, w * 1.4, True, 1.)
                s.curve([(.32, -1.10), (.05, -1.30), (-.40, -1.22), (-.72, -.80), (-.66, -.30), (-.54, -.52), (-.46, -.84), (-.20, -1.06), (.10, -1.10)], RED, L, w, True, 1.)
                s.dot(.19, -.58, .10, SLIP, L, w, .055); s.dot(.22, -.58, .045, BLACK)
            if extra: extra()

    def man(s, x, y, h, f=1, lean=0., arms=((20, 40), (-20, 10)), legs=((8, 0), (-10, -14)), hair='plain', wear='tunic', cloth=None, hd=None, up=0., hands=(None, None), headk=1., noarm=False, front=None):
        """A person facing f, feet on y, h tall. Angles in degrees from straight down, + is forward. arms and legs: (upper, lower), near one first."""
        P = s.P; u = h / 100.; F = P.F; L = P.L; cloth = cloth or (JACK if hair == 'curls' else RED); hd = hd or {}
        rad = math.radians; go = lambda p, a, l: (p[0] + math.sin(rad(a)) * l * u, p[1] + math.cos(rad(a)) * l * u)
        lens = [math.cos(rad(a)) * 23 + math.cos(rad(b)) * 23 for a, b in legs]; hip = (0, -(max(lens) + 2.5) * u - up); sh = (hip[0] + math.sin(rad(lean)) * 27 * u, hip[1] - math.cos(rad(lean)) * 27 * u); out = {}
        s.c.save(); s.c.translate(x, y); s.c.scale(f, 1)
        def arm(k, back):
            if noarm: return
            a, b = arms[k][:2]; p0 = (sh[0] + (-4 if back else 3) * u, sh[1] + 3.5 * u)
            if len(arms[k]) == 3:                                    # (x, y, bend): reach for a point
                qx, qy = (arms[k][0] - x) * f - p0[0], arms[k][1] - y - p0[1]; D = max(3 * u, min(33 * u, math.hypot(qx, qy))); base = math.degrees(math.atan2(qx, qy)); al = math.degrees(math.acos(clamp((17 * 17 + (D / u) ** 2 - 19 * 19) / (2 * 17 * D / u), -1, 1))) * arms[k][2]
                a = base + al; ex, ey = math.sin(rad(a)) * 17 * u, math.cos(rad(a)) * 17 * u; m = D / math.hypot(qx, qy); b = math.degrees(math.atan2(qx * m - ex, qy * m - ey))
            e = go(p0, a, 17); w = go(e, b, 16); sl = cloth if wear in ('jacket', 'robe') else F
            s.seg(p0, e, 3.6 * u, 2.5 * u, 4.0 * u, sl, L); s.seg(e, w, 2.5 * u, 1.7 * u, 2.9 * u, sl if wear == 'jacket' else F, L)
            if wear == 'jacket': s.dot(*go(e, b, 14), 2.6 * u, SLIP, L, 2)
            s.hand(w[0] + math.sin(rad(b)) * 2 * u, w[1] + math.cos(rad(b)) * 2 * u, 2.6 * u, 90 - b, hands[k] == 'grip', None, hands[k] == 'point'); out['h%d' % k] = (x + f * (w[0] + math.sin(rad(b)) * 3 * u), y + w[1] + math.cos(rad(b)) * 3 * u)
        def leg(k, back):
            a, b = legs[k]; p0 = (hip[0] + (-2.5 if back else 2.5) * u, hip[1]); kn = go(p0, a, 23); an = go(kn, b, 23); s.seg(p0, kn, 5.4 * u, 3.1 * u, 5.8 * u, F, L); s.seg(kn, an, 3.0 * u, 1.8 * u, 4.1 * u, F, L)
            s.line([(kn[0] - 1.5 * u, kn[1] - 1.5 * u), (kn[0] + 1.5 * u, kn[1]), (kn[0] - 1.2 * u, kn[1] + 1.8 * u)], L, 2)
            fa = b * .5; q = lambda px, py: (an[0] + (px * math.cos(rad(fa)) + py * math.sin(rad(fa))) * u, an[1] + (-px * math.sin(rad(fa)) + py * math.cos(rad(fa))) * u)
            s.curve([q(-2.6, -1), q(-3, 2.6), q(9, 2.8), q(9.5, 1.2), q(4, -.6), q(1.8, -2)], F, L, 2.2, True, .4); s.line([q(-2, .2), q(2, 1), q(6, .6)], RED, 1.1 * u)
        arm(1, True)
        if wear != 'robe': leg(1, True); leg(0, False)
        tx = lambda a, b: (hip[0] + (sh[0] - hip[0]) * b + a * u * math.cos(rad(lean)), hip[1] + (sh[1] - hip[1]) * b + a * u * math.sin(rad(lean)))
        sway = 1.2 * math.sin(s.t * 9 + x)
        if wear == 'robe':
            s.curve([tx(-7, 1.0), tx(-9, .5), (hip[0] - 10 * u, hip[1]), (-13 * u + sway * u, -3 * u - up), (12 * u + sway * u, -3 * u - up), (hip[0] + 10 * u, hip[1]), tx(9, .55), tx(8, 1.0)], cloth, L, 3, True, .8)
            for i in range(6): s.line([tx(-5 + i * 2.2, .95 - .1 * i), (hip[0] + (-8 + 3.4 * i) * u, hip[1] + 6 * u), ((-10.5 + 4 * i + sway) * u, -5 * u - up)], L if P is not RF or cloth != F else BLACK, 2.4)
            s.curve([tx(-8, 1.02), tx(7, .62), tx(10, .25), tx(6, .1), tx(-9, .55)], F if cloth != F else RED, L, 2.4, True); [s.dot((-11 + 4.4 * i + sway) * u, -5 * u - up, .8 * u, SLIP) for i in range(6)]
            s.seg((3 * u, -4 * u - up), (9 * u, -1 * u - up), 2 * u, 1.4 * u, 2 * u, F, L); s.seg((-9 * u, -4 * u - up), (-3 * u, -1 * u - up), 2 * u, 1.4 * u, 2 * u, F, L)
        else:
            sk = SLIP if wear == 'jacket' else cloth; s.poly([tx(-7, .12), tx(7, .12), (hip[0] + (11 + sway) * u, hip[1] + 11 * u), (hip[0] + (-10 + sway) * u, hip[1] + 11 * u)], sk, L if sk != SLIP else BLACK, 2.6)
            for i in range(6): s.line([tx(-5 + 2 * i, .1), (hip[0] + (-7.5 + 3.4 * i + sway) * u, hip[1] + 10.5 * u)], BLACK if sk == SLIP else L, 2)
            s.curve([tx(-8.5, 1.0), tx(-9, .7), tx(-6.5, .1), tx(6.5, .1), tx(8.5, .65), tx(8.5, 1.0), tx(0, 1.09)], cloth if wear != 'armor' else F, L, 3, True, .7)
            if wear == 'armor': s.spiral(*tx(2, .72), 3.4 * u, L, 2.4); s.line([tx(-6, .4), tx(0, .3), tx(6, .4)], L, 2.4); s.line([tx(-7, .14), tx(7, .14)], RED, 2 * u)
            elif wear == 'jacket': s.line([tx(2, .85), tx(3, .5), tx(1.5, .12)], L, 2.6); s.line([tx(-5, .3), tx(-2, .22)], L, 2.2); [s.dot(*tx(3.6, .2 + .2 * i), .7 * u, SLIP) for i in range(3)]
            else: s.line([tx(-7, .16), tx(7, .16)], SLIP, 1.5 * u); s.line([tx(-3, .95), tx(0, .6), tx(4, .95)], L, 2.2); [s.dot(*tx(-5 + 2.6 * i, .32), .7 * u, SLIP) for i in range(5)]
        nk = (sh[0] + math.sin(rad(lean)) * 5 * u, sh[1] - 4.5 * u); s.seg((sh[0], sh[1] + 1 * u), nk, 3.4 * u, 3.1 * u, 3.4 * u, F, L)
        q = dict(hair=hair); q.update(hd); s.head(nk[0], nk[1] - .5 * u, 19 * u * headk, **q)
        if wear == 'jacket':
            for i, a in enumerate((-8, -5, -1.5, 2.2, 5.6, 8)): s.dot(*tx(a, 1.03 - .05 * abs(a) / 8 + (.05 if i % 2 else 0)), 3.5 * u, SLIP, BLACK if P is not BF else CLAY, 2); s.spiral(*tx(a, 1.03 - .05 * abs(a) / 8 + (.05 if i % 2 else 0)), 2.0 * u, BLACK, 1.6, 1.1, i)
            [s.dot(*tx(5.5 - .5 * i, .86 - .16 * i), 2.7 * u, SLIP, BLACK, 1.8) for i in range(3)]
        if front: s.c.save(); front(u, sh, hip); s.c.restore()
        arm(0, False); s.c.restore(); out['head'] = (x + f * nk[0], y + nk[1] - 10 * u); return out

    # ---- animals
    def beast(s, x, y, L, f=1, ph=0., kind='hound', fill=None, line=None):
        """A galloping animal, L long, y the ground. ph: the stride, turns."""
        P = s.P; F = fill or P.F; N = line or P.L; a = math.sin(ph * TAU); b = math.cos(ph * TAU); k = L / 100.; lift = -5 * max(0, b)
        with s.at(x, y, 3 * a, f * k, k):
            horse = kind == 'horse'; hg = -46 if horse else -34 if kind == 'hound' else -20
            for q, bx in enumerate((-30, -24, 24, 30)):
                sw = (a if bx < 0 else -a) * (24 if horse else 22) + (4 if q % 2 else -4); kn = (bx + sw * .55, hg * .45 + lift); s.seg((bx, hg + lift), kn, 6, 3, 6.5, F, N, 1.4); s.seg(kn, (bx + sw * 1.15, -1 + min(0, 6 * (b if bx < 0 else -b))), 2.8, 1.8, 3, F, N, 1.4)
            th = 11 if horse else 8 if kind == 'hound' else 9
            s.curve([(-40, hg - 2 + lift), (-30, hg - th + lift), (0, hg - th * .7 + lift), (26, hg - th * 1.2 + lift), (40, hg - 2 + lift), (28, hg + th + lift), (4, hg + th * .5 + lift), (-26, hg + th * .8 + lift)], F, N, 1.6, True, .3)
            if horse:
                s.curve([(24, hg - 8 + lift), (38, hg - 34 + lift), (46, hg - 42 + lift), (62, hg - 30 + lift), (60, hg - 23 + lift), (49, hg - 24 + lift), (42, hg + 2 + lift)], F, N, 1.6, True, .3); s.dot(50, hg - 33 + lift, 1.8, SLIP)
                [s.line([(40 - 3.6 * i, hg - 38 + 6 * i + lift), (30 - 4 * i, hg - 36 + 6 * i + lift + 3 * a)], RED, 3.4) for i in range(5)]; s.line([(-40, hg - 3 + lift), (-54, hg - 6 + 6 * a + lift), (-62, hg + 12 + 6 * a + lift)], F, 5)
            elif kind == 'hound':
                s.curve([(30, hg - 8 + lift), (42, hg - 18 + lift), (50, hg - 20 + lift), (66, hg - 12 + lift), (64, hg - 8 + lift), (50, hg - 8 + lift), (38, hg + 3 + lift)], F, N, 1.6, True, .3); s.line([(43, hg - 18 + lift), (37, hg - 11 + lift)], N, 2.4); s.dot(51, hg - 15 + lift, 1.5, SLIP); s.line([(34, hg - 9 + lift), (40, hg + lift)], RED, 3)
                s.line([(-39, hg - 2 + lift), (-52, hg - 10 + 5 * a + lift), (-60, hg - 22 + 5 * a + lift)], F, 3)
            else:
                s.dot(38, hg - 8 + lift, 9, F, N, 1.4, 7); s.line([(35, hg - 13 + lift), (22, hg - 24 + 3 * a + lift)], F, 4.5); s.line([(37, hg - 14 + lift), (28, hg - 28 + 3 * a + lift)], F, 4.5); s.dot(41, hg - 9 + lift, 1.6, SLIP); s.dot(-41, hg - 4 + lift, 4.5, SLIP)
    def dolphin(s, x, y, L, rot=0, f=1, fill=None):
        P = s.P
        with s.at(x, y, rot, f * L / 100., L / 100.):
            s.curve([(-48, 4), (-20, -12), (14, -14), (36, -4), (52, 2), (36, 7), (6, 10), (-24, 8)], fill or P.F, P.L, 1.6, True, .3); s.poly([(-44, 3), (-62, -8), (-58, 4), (-62, 16)], fill or P.F, P.L, 1.4); s.poly([(-4, -13), (-14, -26), (8, -14)], fill or P.F, P.L, 1.4); s.dot(35, -2, 1.8, SLIP); s.line([(-22, 2), (6, 4), (30, 3)], SLIP, 2)

    # ---- the bands
    def meander(s, y, h, n=40, fg=BLACK, bg=CLAY, off=0.):
        w = TAU * 500 / n; s.rect(s.x0, y, s.x1 - s.x0, h, bg); s.rect(s.x0, y, s.x1 - s.x0, 4, fg); s.rect(s.x0, y + h - 4, s.x1 - s.x0, 4, fg); q = h - 20; i = math.floor((s.x0 - off) / w); c = s.c; c.save(); c.set_line_join(C.LINE_JOIN_MITER); c.new_path()
        c.move_to(i * w + off, y + h - 10)
        while i * w + off < s.x1:
            x = i * w + off; u = w / 5.2
            for a, b in ((0, 1), (0, 0), (4, 0), (4, .72), (2, .72), (2, .40), (3, .40)): c.line_to(x + a * u, y + 10 + b * q)
            c.move_to(x + 3 * u, y + 10 + .40 * q); c.move_to(x + 4 * u, y + 10 + .72 * q); c.move_to(x + 0 * u, y + 10 + q); c.line_to(x + w, y + 10 + q); i += 1
        s.col(fg); c.set_line_width(6.5); c.stroke(); c.restore()
    def rays(s, y0, y1, n=30, fg=BLACK, bg=CLAY):
        w = TAU * 500 / n; s.rect(s.x0, y0, s.x1 - s.x0, y1 - y0, bg); i = math.floor(s.x0 / w)
        while i * w < s.x1: x = i * w; s.poly([(x + w * .08, y1), (x + w * .5, y0 + 10), (x + w * .92, y1)], fg); i += 1
    def tongues(s, y, h, n=60, bg=CLAY):
        w = TAU * 500 / n; s.rect(s.x0, y, s.x1 - s.x0, h, bg); i = math.floor(s.x0 / w)
        while i * w < s.x1: x = i * w; s.c.new_path(); s.c.move_to(x + 4, y); s.c.line_to(x + 4, y + h * .6); s.c.curve_to(x + 4, y + h, x + w - 4, y + h, x + w - 4, y + h * .6); s.c.line_to(x + w - 4, y); s.paint(RED if i % 2 else BLACK); i += 1
    def palmettes(s, y, h, n=16, fg=BLACK):
        w = TAU * 500 / n; i = math.floor(s.x0 / w) - 1
        while i * w < s.x1:
            x = (i + .5) * w; up = i % 2; d = 1 if up else -1; cy = y + h * (.72 if up else .28)
            for k in range(-3, 4): a = k * 25; L = h * (.62 - .05 * abs(k)); s.dot(x + math.sin(math.radians(a)) * L * .58, cy - d * math.cos(math.radians(a)) * L * .58, 8.5, fg if k % 2 == 0 else RED, None, 3, L * .42, a * d)
            s.dot(x, cy, 12, RED); s.line([(x - w * .36, cy), (x - w * .2, cy + d * h * .2), (x, cy + d * h * .16), (x + w * .2, cy + d * h * .2), (x + w * .36, cy), (x + w * .5, cy - d * h * .2)], fg, 5); i += 1
    def scrolls(s, y, h, n=44, fg=BLACK, bg=CLAY, off=0.):
        """The running wave."""
        w = TAU * 500 / n; s.rect(s.x0, y, s.x1 - s.x0, h, bg); i = math.floor((s.x0 - off) / w) - 1
        while i * w + off < s.x1 + w:
            x = i * w + off; s.c.new_path(); s.c.move_to(x - 2, y + h); s.c.curve_to(x + w * .35, y + h * .95, x + w * .15, y + 4, x + w * .72, y + 5); s.c.curve_to(x + w * 1.05, y + 8, x + w * 1.05, y + h * .62, x + w * .74, y + h * .58); s.c.curve_to(x + w * .62, y + h * .5, x + w * .72, y + h * .34, x + w * .82, y + h * .42)
            s.c.curve_to(x + w * .75, y + h * .2, x + w * .45, y + h * .5, x + w * .62, y + h * .78); s.c.curve_to(x + w * .75, y + h * .95, x + w * .9, y + h, x + w + 2, y + h); s.c.close_path(); s.paint(fg); i += 1
