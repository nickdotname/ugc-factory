"""The pen letter's engine: ballpoint strokes on one long sheet of lined paper, filmed from above (studio/penletter_video.py).

A letter (letters/<slug>.py) is a function of time that puts strokes into a Sketch in page units (the sheet is 1080 wide and as
long as it needs to be). Everything is a vector: a frame at any time can be drawn alone, at any zoom. What this file knows:
  Sketch   line / fill (paper covering what is under it) / black / hatch / write (own handwriting, in stroke order) / group timing
  brush.c  the pen's mark: width and density along the stroke
  Paper    lined paper, fibres, creases;   Pen  the pen in shot, out of focus, with its shadow;   shot()  puts it together"""
import ctypes, math, os, subprocess, tempfile, hashlib
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
BLACK, RED = 0, 1
_lib = None


def lib():
    global _lib
    if _lib is None:
        src = os.path.join(HERE, 'brush.c')
        with open(src, 'rb') as f: tag = hashlib.md5(f.read()).hexdigest()[:10]
        so = os.path.join(tempfile.gettempdir(), 'penletter-%s-%d.so' % (tag, os.getuid()))
        if not os.path.exists(so):
            part = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-ffast-math', '-march=native', '-shared', '-fPIC', '-o', part, src, '-lm'], check=True); os.replace(part, so)
        _lib = ctypes.CDLL(so); _lib.brush.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int]
    return _lib


# ---------- small maths
def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def ramp(t, a, b): return clamp((t - a) / max(1e-6, b - a))
def ease(u): u = clamp(u); return u * u * (3 - 2 * u)
def out(u, k=3): return 1 - (1 - clamp(u)) ** k
def back(u, s=1.9): u = clamp(u) - 1; return u * u * ((s + 1) * u + s) + 1
def lerp(a, b, u): return a + (b - a) * u
def key(t, *ks):
    """key(t, (t0, v0), (t1, v1), ...): eased between keys, held outside."""
    if t <= ks[0][0]: return ks[0][1]
    for (a, va), (b, vb) in zip(ks, ks[1:]):
        if t < b: return lerp(va, vb, ease((t - a) / (b - a)))
    return ks[-1][1]


def smooth(p, closed=False, step=7.):
    """A curve through the points (centripetal enough for hand drawing), resampled about every `step` units."""
    p = np.asarray(p, np.float64)
    if len(p) < 3 and not closed:
        n = max(2, int(np.hypot(*(p[-1] - p[0])) / step) + 1); return p[0] + (p[-1] - p[0]) * np.linspace(0, 1, n)[:, None]
    q = np.vstack([p[-1], p, p[0], p[1]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    o = []
    for i in range(len(q) - 3):
        a, b, c, d = q[i:i + 4]; L = np.hypot(*(c - b)); n = max(2, int(L / step) + 1); u = np.arange(n)[:, None] / n
        la, lc = max(1e-6, np.hypot(*(b - a))), max(1e-6, np.hypot(*(d - c)))
        m1 = (c - a) * L / (L + la); m2 = (d - b) * L / (L + lc)            # tangents scaled to the piece: no loops on uneven points
        u2, u3 = u * u, u * u * u
        o.append((2 * u3 - 3 * u2 + 1) * b + (u3 - 2 * u2 + u) * m1 + (-2 * u3 + 3 * u2) * c + (u3 - u2) * m2)
    o.append(q[-2][None]); return np.vstack(o)


def ring(cx, cy, rx, ry=None, a0=0, a1=360, n=22, rot=0):
    ry = rx if ry is None else ry; a = np.radians(np.linspace(a0, a1, n)); x, y = rx * np.cos(a), ry * np.sin(a); c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return np.stack([cx + x * c - y * s, cy + x * s + y * c], 1)


def mat(tx=0, ty=0, rot=0, sc=1, sy=None, px=0, py=0):
    """Place: scale and turn about (px, py), then put that point at (tx, ty)."""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); sy = sc if sy is None else sy
    A = np.array([[c * sc, -s * sy, 0], [s * sc, c * sy, 0], [0, 0, 1.]]); return np.array([[1, 0, tx], [0, 1, ty], [0, 0, 1.]]) @ A @ np.array([[1, 0, -px], [0, 1, -py], [0, 0, 1.]])


def put(M, p): p = np.asarray(p, np.float64); return p @ M[:2, :2].T + M[:2, 2]


_NG = np.random.default_rng(5).uniform(-1, 1, (4, 64, 64, 2))
def wob(p, s, scale=70.):
    """Low, smooth displacement of the points: the hand's (s = 0) and the boil's (s = 1..3)."""
    g = _NG[s % 4]; q = p / scale; i = np.floor(q).astype(int); f = q - i; f = f * f * (3 - 2 * f); x, y = i[:, 0] % 63, i[:, 1] % 63
    a = g[y, x]; b = g[y, x + 1]; c = g[y + 1, x]; d = g[y + 1, x + 1]; fx, fy = f[:, :1], f[:, 1:]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


# ---------- the handwriting: every letter as the strokes a hand makes (x-height = 1, y up)
G = {
 'a': (.98, [[(.78, .82), (.5, 1), (.15, .75), (.08, .3), (.3, 0), (.6, .2), (.8, .9), (.77, .3), (.88, .02), (1.08, .2)]]),
 'b': (.85, [[(.3, 1.95), (.2, 1.0), (.14, .1), (.38, 0), (.7, .25), (.68, .75), (.42, .92), (.18, .55)]]),
 'c': (.78, [[(.7, .8), (.48, 1), (.14, .7), (.1, .3), (.35, 0), (.65, .12), (.85, .32)]]),
 'd': (1.0, [[(.75, .8), (.48, 1), (.12, .7), (.1, .25), (.32, 0), (.62, .25), (.84, 1.2), (.93, 1.98)], [(.93, 1.98), (.8, 1.0), (.79, .25), (.92, 0), (1.1, .18)]]),
 'e': (.78, [[(.08, .42), (.42, .52), (.68, .8), (.48, 1.02), (.18, .78), (.1, .35), (.33, 0), (.62, .1), (.86, .34)]]),
 'f': (.62, [[(.8, 1.75), (.62, 1.98), (.42, 1.75), (.32, 1), (.26, 0), (.16, -.7)], [(.02, .92), (.68, 1.02)]]),
 'g': (.98, [[(.75, .82), (.48, 1), (.12, .7), (.1, .3), (.32, .03), (.62, .25), (.8, .92), (.76, 0), (.62, -.75), (.32, -.95), (.12, -.68), (.42, -.28), (1.02, .18)]]),
 'h': (.9, [[(.34, 1.95), (.2, 1.0), (.12, 0)], [(.15, .45), (.4, .95), (.64, .88), (.64, .4), (.68, .05), (.9, .15)]]),
 'i': (.42, [[(.15, .95), (.11, .3), (.2, .02), (.42, .18)], [(.21, 1.46), (.25, 1.34)]]),
 'j': (.42, [[(.25, .95), (.22, 0), (.1, -.75), (-.15, -.9)], [(.28, 1.46), (.32, 1.34)]]),
 'k': (.86, [[(.34, 1.95), (.2, 1), (.12, 0)], [(.74, 1), (.2, .48), (.48, .3), (.72, 0), (.92, .1)]]),
 'l': (.46, [[(.06, .3), (.36, 1.3), (.44, 1.85), (.3, 1.95), (.17, 1.2), (.14, .2), (.28, 0), (.48, .18)]]),
 'm': (1.2, [[(.12, .95), (.12, .5), (.08, 0)], [(.1, .5), (.3, .95), (.48, .86), (.46, 0)], [(.47, .5), (.7, .96), (.88, .86), (.86, .2), (.98, 0), (1.2, .18)]]),
 'n': (.92, [[(.12, .95), (.12, .5), (.08, 0)], [(.1, .5), (.35, .97), (.6, .86), (.58, .2), (.7, 0), (.92, .18)]]),
 'o': (.86, [[(.45, 1), (.14, .75), (.1, .3), (.35, 0), (.68, .25), (.72, .7), (.46, 1.0), (.56, .82), (.9, .86)]]),
 'p': (.86, [[(.17, .95), (.12, 0), (.03, -.9)], [(.12, .5), (.35, .98), (.7, .8), (.68, .25), (.4, 0), (.14, .15)]]),
 'q': (.9, [[(.75, .82), (.48, 1), (.12, .7), (.1, .3), (.32, .03), (.62, .25), (.8, .92), (.74, 0), (.7, -.9), (.95, -.6)]]),
 'r': (.62, [[(.12, .95), (.13, .4), (.08, 0)], [(.11, .5), (.3, .88), (.5, .98), (.64, .86)]]),
 's': (.66, [[(.6, .85), (.4, 1.0), (.16, .82), (.3, .55), (.54, .32), (.44, .03), (.18, 0), (.03, .16)]]),
 't': (.6, [[(.4, 1.6), (.28, .8), (.22, .2), (.36, 0), (.6, .18)], [(.0, 1.05), (.68, 1.14)]]),
 'u': (1.0, [[(.12, .95), (.1, .3), (.3, 0), (.6, .25), (.72, .95), (.68, .25), (.8, 0), (1.0, .18)]]),
 'v': (.78, [[(.06, .95), (.2, .4), (.32, .02), (.55, .5), (.66, .98), (.85, .88)]]),
 'w': (1.1, [[(.06, .95), (.12, .3), (.28, .0), (.48, .35), (.53, .8), (.54, .3), (.72, 0), (.92, .4), (.95, .98), (1.12, .86)]]),
 'x': (.75, [[(.08, .95), (.35, .5), (.68, .02)], [(.68, .98), (.05, 0)]]),
 'y': (.9, [[(.1, .95), (.12, .45), (.32, .2), (.58, .45), (.74, .95), (.66, 0), (.52, -.72), (.28, -.95), (.08, -.7), (.35, -.3), (.9, .15)]]),
 'z': (.75, [[(.1, .95), (.65, .98), (.08, .02), (.7, .06)]]),
 "'": (.3, [[(.2, 1.95), (.12, 1.55)]]), ',': (.35, [[(.16, .1), (.17, -.08), (.03, -.36)]]), '.': (.35, [[(.11, .1), (.16, .0)]]),
 '!': (.45, [[(.3, 1.9), (.2, .5)], [(.15, .1), (.18, 0)]]), '?': (.85, [[(.1, 1.5), (.35, 1.95), (.72, 1.6), (.4, .95), (.32, .5)], [(.27, .1), (.3, 0)]]),
 '#': (1.05, [[(.5, 1.7), (.2, 0)], [(.92, 1.7), (.62, 0)], [(.12, 1.15), (1.08, 1.2)], [(.02, .55), (.98, .6)]]),
 '$': (.95, [[(.85, 1.45), (.5, 1.65), (.15, 1.35), (.4, .9), (.78, .55), (.6, .1), (.1, .2)], [(.58, 1.95), (.38, -.2)]]),
 '@': (1.4, [[(.95, 1.0), (.62, 1.1), (.45, .6), (.75, .4), (.98, 1.05), (.95, .5), (1.2, .5), (1.3, 1.1), (.9, 1.6), (.3, 1.3), (.1, .5), (.5, -.05), (1.1, .05)]]),
 '-': (.7, [[(.1, .5), (.6, .53)]]), '(': (.45, [[(.4, 1.9), (.12, .9), (.35, -.2)]]), ')': (.45, [[(.1, 1.9), (.38, .9), (.05, -.2)]]),
 '+': (.8, [[(.4, .95), (.38, .15)], [(.05, .55), (.75, .57)]]),
 'I': (.62, [[(.42, 1.85), (.34, 1), (.24, 0)], [(.12, 1.82), (.74, 1.9)], [(-.04, .02), (.52, .06)]]),
}
CAP = {                                                      # the red pen writes small capitals: another hand
 'A': (.95, [[(.02, 0), (.3, .8), (.5, 1.5), (.66, .8), (.85, 0)], [(.16, .5), (.78, .56)]]), 'B': (.85, [[(.12, 1.45), (.1, 0)], [(.08, 1.45), (.6, 1.4), (.6, .9), (.14, .8)], [(.14, .8), (.76, .65), (.68, .06), (.08, 0)]]),
 'C': (.85, [[(.8, 1.25), (.5, 1.5), (.12, 1.1), (.1, .4), (.42, 0), (.82, .2)]]), 'D': (.9, [[(.12, 1.45), (.1, 0)], [(.06, 1.46), (.6, 1.3), (.8, .75), (.6, .15), (.06, 0)]]),
 'E': (.8, [[(.14, 1.48), (.1, .75), (.1, 0), (.72, .04)], [(.12, 1.46), (.74, 1.5)], [(.12, .76), (.6, .8)]]), 'F': (.75, [[(.12, 1.46), (.08, 0)], [(.1, 1.46), (.72, 1.5)], [(.12, .76), (.58, .8)]]),
 'G': (.95, [[(.82, 1.25), (.5, 1.5), (.12, 1.1), (.1, .4), (.42, 0), (.84, .15), (.84, .65), (.52, .66)]]), 'H': (.92, [[(.14, 1.48), (.1, 0)], [(.82, 1.5), (.78, 0)], [(.12, .74), (.8, .8)]]),
 'I': (.36, [[(.2, 1.48), (.16, 0)]]), 'J': (.7, [[(.6, 1.48), (.58, .3), (.3, 0), (.04, .3)]]), 'K': (.85, [[(.14, 1.48), (.1, 0)], [(.76, 1.5), (.14, .72), (.8, 0)]]), 'L': (.72, [[(.14, 1.48), (.1, 0), (.7, .04)]]),
 'M': (1.1, [[(.08, 0), (.18, 1.46), (.52, .5), (.9, 1.5), (.98, 0)]]), 'N': (.95, [[(.1, 0), (.14, 1.46), (.76, .04), (.84, 1.5)]]), 'O': (.98, [[(.5, 1.5), (.14, 1.1), (.12, .4), (.46, 0), (.84, .4), (.84, 1.1), (.46, 1.5)]]),
 'P': (.82, [[(.14, 1.46), (.1, 0)], [(.1, 1.46), (.7, 1.36), (.68, .82), (.14, .7)]]), 'Q': (1.0, [[(.5, 1.5), (.14, 1.1), (.12, .4), (.46, 0), (.84, .4), (.84, 1.1), (.46, 1.5)], [(.6, .35), (.95, -.1)]]),
 'R': (.88, [[(.14, 1.46), (.1, 0)], [(.1, 1.46), (.7, 1.36), (.66, .84), (.14, .72), (.82, 0)]]), 'S': (.82, [[(.74, 1.28), (.45, 1.5), (.12, 1.2), (.4, .8), (.72, .45), (.45, 0), (.06, .2)]]),
 'T': (.82, [[(.42, 1.46), (.4, 0)], [(.02, 1.46), (.84, 1.5)]]), 'U': (.92, [[(.12, 1.48), (.1, .4), (.42, 0), (.78, .4), (.82, 1.5)]]), 'V': (.88, [[(.04, 1.48), (.42, 0), (.84, 1.5)]]),
 'W': (1.2, [[(.04, 1.48), (.28, .02), (.58, 1.1), (.84, .02), (1.14, 1.5)]]), 'X': (.85, [[(.08, 1.48), (.78, 0)], [(.78, 1.5), (.04, 0)]]), 'Y': (.85, [[(.04, 1.48), (.42, .75)], [(.82, 1.5), (.4, .74), (.36, 0)]]), 'Z': (.82, [[(.08, 1.46), (.76, 1.5), (.06, .02), (.8, .05)]]),
}


def letters(text, x, y, size, caps=False, slant=.16, seed=0):
    """-> [strokes], end x. y is the baseline."""
    rng = np.random.default_rng(abs(hash_(text)) + seed); o = []; kk = 0
    for ch in text:
        if ch == ' ': x += size * .66; continue
        w, st = (CAP.get(ch.upper()) or G[ch]) if caps else G[ch]; dy = rng.uniform(-.05, .05) * size; k = size * rng.uniform(.96, 1.05)
        for s in st:
            p = np.array(s, float)
            if not caps: p[:, 1] = np.where(p[:, 1] > 1, 1 + (p[:, 1] - 1) * .78, np.where(p[:, 1] < 0, p[:, 1] * .8, p[:, 1]))      # short stems: lines can sit close
            o.append(np.stack([x + (p[:, 0] + p[:, 1] * slant) * k, y + dy - p[:, 1] * k], 1))
        x += (w + (.12 if caps else .02)) * k; kk += 1
    return o, x


def hash_(s): return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)
def text_width(text, size, caps=False): return letters(text, 0, 0, size, caps)[1]


# ---------- the sketch
class Sketch:
    """Collects marks in page units. `fill` covers what was put down before it (figures in front of figures); a mark's reveal
    never uncovers it, so nothing pops. In a `group(t0, t1)` the marks are made one after the other in that time, by length."""
    def __init__(s, t): s.t = t; s.t2 = math.floor(t * 15 + 1e-6) / 15; s.scraps = []; s.ops = []; s.M = np.eye(3); s.boil = 0; s.tips = []; s._g = None; s.ink = BLACK; s.lights = []; s.after = []; s.k = 1.

    def place(s, *a, **k): return _With(s, 'M', s.M @ mat(*a, **k))
    def red(s): return _With(s, 'ink', RED)
    def alive(s, n=1): return _With(s, 'boil', n)
    def group(s, t0, t1, pen=True): return _Group(s, t0, t1, pen)

    def _sc(s): return math.sqrt(abs(np.linalg.det(s.M[:2, :2])))

    def line(s, p, w=4., closed=False, tin=.18, tout=.25, dens=.93, soft=True, step=7., lw=True, raw=False):
        q = np.asarray(p, float) if raw else smooth(p, closed, step); q = put(s.M, q); k = s._sc()
        q = q + wob(q, 0, 90.) * 1.1
        if s.boil: q = q + wob(q, 1 + int(s.t * 7.5 + s.boil * .37) % 3, 60.) * 1.5
        n = len(q); d = np.diff(q, axis=0); L = np.concatenate([[0], np.cumsum(np.hypot(d[:, 0], d[:, 1]))]); T = max(L[-1], 1e-6); u = L / T
        pr = np.ones(n)
        if not closed:
            if tin: pr *= .42 + .58 * np.clip(L / max(1e-6, min(T * tin, 26)), 0, 1) ** .7
            if tout: pr *= .3 + .7 * np.clip((T - L) / max(1e-6, min(T * tout, 40)), 0, 1) ** .8
        if lw and n > 1: dy = np.append(d[:, 1], d[-1, 1]) / np.maximum(1e-6, np.append(np.hypot(d[:, 0], d[:, 1]), 1)); pr *= 1 + .16 * dy
        pr *= 1 + .1 * np.sin(L / 47. + q[0, 0]) + .06 * np.sin(L / 19. + q[0, 1])
        r = np.maximum(.55, w * k ** .55 * .5 * pr); a = np.clip(dens * (.86 + .14 * pr), 0, 1)
        s._add(('s', s.ink, np.stack([q[:, 0], q[:, 1], r, a], 1), T))

    def _add(s, op):
        s.ops.append([op, None])
        if s._g is not None and op[0] == 's': s._g.append(len(s.ops) - 1)

    def fill(s, p, closed=True, raw=False):                                  # paper on top of what is there
        q = np.asarray(p, float) if raw else smooth(p, closed); s._add(('f', 0, put(s.M, q), 0))
    def black(s, p, dens=.95, raw=False):                                     # solid ink
        q = np.asarray(p, float) if raw else smooth(p, True); q = put(s.M, q)
        if s.boil: q = q + wob(q, 1 + int(s.t * 7.5) % 3, 60.) * 1.2
        s._add(('b', s.ink, q, dens))
    def shape(s, p, w=4., **k): s.fill(p); s.line(p, w, closed=True, **k)

    def hatch(s, poly, ang=45, gap=9, w=2., dens=.8, bow=.06, smoothp=True, trim=.1, seed=0, fade=0):
        """Parallel strokes inside a shape, each a little different, bowed as a wrist bows them. fade: later lines shorter."""
        q = smooth(poly, True) if smoothp else np.asarray(poly, float); c, si = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        R = np.array([[c, si], [-si, c]]); v = q @ R.T; y0, y1 = v[:, 1].min(), v[:, 1].max(); rng = np.random.default_rng(int(abs(q[0, 0] * 7 + q[0, 1] * 13)) + seed); y = y0 + gap * .5; a = v; b = np.roll(v, -1, 0); i = 0
        nn = max(1, (y1 - y0) / gap)
        while y < y1:
            m = (a[:, 1] <= y) != (b[:, 1] <= y); xs = np.sort(a[m, 0] + (y - a[m, 1]) / (b[m, 1] - a[m, 1]) * (b[m, 0] - a[m, 0]))
            for x0, x1 in zip(xs[::2], xs[1::2]):
                L = x1 - x0
                if L < gap * .7: continue
                e0, e1 = rng.uniform(0, trim) * L, rng.uniform(0, trim * 1.6) * L + fade * L * i / nn; x0 += e0; x1 -= e1
                if x1 - x0 < 3: continue
                p = np.array([(x0, y), ((x0 + x1) / 2, y - bow * (x1 - x0)), (x1, y + rng.uniform(-.15, .15) * gap)]) @ R
                s.line(p, w * rng.uniform(.8, 1.15), dens=dens * rng.uniform(.8, 1.05), tin=.1, tout=.5, step=12, lw=False)
            y += gap * rng.uniform(.82, 1.18); i += 1

    def write(s, text, x, y, size, t0, t1, w=None, caps=False, center=False, pen=True, dens=.96):
        """A word in stroke order between t0 and t1; not there before t0."""
        if center: x -= text_width(text, size, caps) / 2
        with s.group(t0, t1, pen):
            for p in letters(text, x, y, size, caps)[0]: s.line(p, (w or size * .1 + 1.6) * (1.5 if len(p) == 2 and np.hypot(*(p[1] - p[0])) < size * .2 else 1), dens=dens, step=max(3., size * .07), tin=.12, tout=.2)

    def fade(s, y0, y1):
        """Everything drawn so far trails off between y0 and y1, as an unfinished drawing does."""
        p = put(s.M, [(0, y0), (0, y1)]); s.ops.append([('v', 0, p, 0), None])

    def light(s, x, y, r, a, col=(150, 215, 255)): p = put(s.M, [(x, y)])[0]; s.lights.append((p[0], p[1], r * s._sc(), a, col))


class _With:
    def __init__(s, o, a, v): s.o, s.a, s.v = o, a, v
    def __enter__(s): s.old = getattr(s.o, s.a); setattr(s.o, s.a, s.v); return s.o
    def __exit__(s, *e): setattr(s.o, s.a, s.old)


class _Group:
    def __init__(s, o, t0, t1, pen): s.o, s.t0, s.t1, s.pen = o, t0, t1, pen
    def __enter__(s): s.old = s.o._g; s.o._g = []; return s.o
    def __exit__(s, *e):
        o = s.o; ids = o._g; o._g = s.old; t = o.t
        if not ids: return
        Ls = np.array([o.ops[i][0][3] + 14 for i in ids]); C = np.concatenate([[0], np.cumsum(Ls)])
        def tip(tt):
            at = clamp((tt - s.t0) / max(1e-6, s.t1 - s.t0)) * C[-1]; k = min(int(np.searchsorted(C, at, 'right')) - 1, len(ids) - 1); st = o.ops[ids[k]][0][2]; g = at - C[k]; f = clamp(g / (Ls[k] - 14 + 1e-6)); j = f * (len(st) - 1); n = int(j)
            q = st[min(n + 1, len(st) - 1)]; p = st[n][:2] + (q[:2] - st[n][:2]) * (j - n); up = 0.
            if g > Ls[k] - 14 and k + 1 < len(ids): v = (g - Ls[k] + 14) / 14; p = p + (o.ops[ids[k + 1]][0][2][0][:2] - p) * v; up = 9 * math.sin(math.pi * v)
            return p[0], p[1], up
        at = clamp((t - s.t0) / max(1e-6, s.t1 - s.t0)) * C[-1]
        for k, i in enumerate(ids): o.ops[i][1] = clamp((at - C[k]) / (Ls[k] - 14 + 1e-6))
        if s.pen: o.tips.append((s.t0, s.t1, o.ops[ids[0]][0][1], tip))


def draw(ops, V, size, scale):
    """The two ink layers of a view. V: page -> screen (3x3)."""
    w, h = size; L = [np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint8)]; B = lib().brush; k = math.sqrt(abs(np.linalg.det(V[:2, :2])))
    for (kind, ink, p, x), f in ops:
        q = put(V, p[:, :2])
        if kind == 'v':
            a, b = q[0, 1], q[1, 1]
            if a < h:
                i = max(0, int(a)); g = np.clip(1 - (np.arange(i, h) - a) / max(1, b - a), 0, 1)
                for l in L: l[i:] = (l[i:] * g[:, None] ** .8).astype(np.uint8)
            continue
        if q[:, 0].max() < -20 or q[:, 1].max() < -20 or q[:, 0].min() > w + 20 or q[:, 1].min() > h + 20: continue
        if kind == 's':
            if f is not None:
                if f <= 0: continue
                if f < 1:
                    j = f * (len(p) - 1); n = int(j); e = q[n] + (q[min(n + 1, len(p) - 1)] - q[n]) * (j - n); q = np.vstack([q[:n + 1], e]); p = np.vstack([p[:n + 1], p[n]])
            a = np.empty((len(q), 4), np.float32); a[:, :2] = q; a[:, 2] = p[:, 2] * k; a[:, 3] = p[:, 3]; a = np.ascontiguousarray(a)
            if len(a) == 1: a = np.vstack([a, a])
            B(L[ink].ctypes.data, w, h, a.ctypes.data, len(a))
        else:
            c = [np.round(q * 16).astype(np.int32)]
            if kind == 'f': cv2.fillPoly(L[0], c, 0, cv2.LINE_AA, 4); cv2.fillPoly(L[1], c, 0, cv2.LINE_AA, 4)
            else: cv2.fillPoly(L[ink], c, int(255 * x), cv2.LINE_AA, 4)
    return L


# ---------- the sheet
RULE = 92                                                    # the printed lines, page units apart
class Paper:
    TH = RULE * 30
    def __init__(s, seed=3):
        r = np.random.default_rng(seed); w, h = 1400, s.TH; f = np.zeros((h, w), np.float32)
        n = lambda sg, a: a * _norm(_soft(r.standard_normal((h, w)).astype(np.float32), sg))
        f += n(.8, .010) + n(3, .007) + n(28, .010) + n(110, .018)
        for _ in range(900):                                  # fibres
            x, y, a, L = r.uniform(0, w), r.uniform(0, h), r.uniform(0, math.pi), r.uniform(8, 34); b = a + r.uniform(-.7, .7); p = np.array([(x, y), (x + L * math.cos(a), y + L * math.sin(a)), (x + L * (math.cos(a) + math.cos(b)), y + L * (math.sin(a) + math.sin(b)))])
            m = np.zeros((44, 44), np.uint8); o = p.min(0) - 3; cv2.polylines(m, [np.round((p - o) * 16).astype(np.int32)], False, 255, 1, cv2.LINE_AA, 4); xi, yi = int(o[0]), int(o[1])
            if 0 <= xi < w - 44 and 0 <= yi < h - 44: f[yi:yi + 44, xi:xi + 44] += m / 255. * r.uniform(-.035, .025)
        img = np.empty((h, w, 3), np.float32); img[:] = (.775, .868, .94); img *= (1 + f)[:, :, None]
        for k in range(30):                                   # the printing: thin blue lines, not quite even
            y = k * RULE + RULE / 2; a = .30 * (1 + .25 * np.sin(np.arange(w) / 90. + k)); band = np.exp(-((np.arange(h) - y) / 1.25) ** 2)[int(y) - 6:int(y) + 7]
            img[int(y) - 6:int(y) + 7] *= 1 - (band[:, None] * a[None])[:, :, None] * np.array([.16, .42, .68])
        x = 160 + 72; b = np.exp(-((np.arange(w) - x) / 1.4) ** 2) + .8 * np.exp(-((np.arange(w) - x - 9) / 1.2) ** 2); img *= 1 - b[None, :, None] * np.array([.42, .42, .10]) * .75
        s.img = img; s.grain = np.clip(.5 + .22 * _norm(_soft(r.standard_normal((h, w)).astype(np.float32), 1.0)), 0, 1)

    def view(s, V, size=(W, H)):
        A = V @ mat(-160, 0); return (cv2.warpAffine(s.img, A[:2], size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP), cv2.warpAffine(s.grain, A[:2], size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP))


def _soft(a, sg):                                             # blurred round the edges, so the sheet repeats without a seam
    k = int(sg * 4) + 2; return cv2.GaussianBlur(np.pad(a, k, mode='wrap'), (0, 0), sg)[k:-k, k:-k]
def _norm(a): return (a - a.mean()) / (a.std() + 1e-9)
INK = np.array([[.20, .135, .12], [.17, .115, .80]], np.float32)       # what each ink leaves of the paper's light (B, G, R)


def ink_on(paper, grain, L):
    """Ink soaks: a dense core, a soft edge, and the paper's tooth showing where the pen was light."""
    o = paper
    for k in (1, 0):
        if not L[k].any(): continue
        c = L[k].astype(np.float32) / 255.; b = cv2.GaussianBlur(c, (0, 0), 1.6); c = np.maximum(cv2.GaussianBlur(c, (0, 0), .6), b * .55)
        c = c * (1 - (1 - c * .86) * (1 - grain) * .8) * (.95 + .07 * grain); c = np.clip(c, 0, 1)[:, :, None]; o = o * (1 - c * (1 - INK[k]))
    return o


# ---------- the pen in shot
def pen_sprite(col, cap=False, L=2200, R=52):
    """A ballpoint seen from above, tip at the left end, along +x: BGRA float, and its silhouette."""
    h = R * 2 + 20; y = (np.arange(h) - h / 2)[:, None]; x = np.arange(L)[None].astype(np.float32)
    r = np.interp(x[0], [0, 7, 16, 92, 104, 110, 250, 262, L], [2.5, 4, 7, 27, 29, 32, 41, 43, 43.])[None]; u = np.clip(y / r, -1, 1); inside = np.clip(r - np.abs(y) + .5, 0, 1)
    nz = np.sqrt(np.clip(1 - u * u, 0, 1)); lam = .28 + .72 * np.clip(-.55 * u + .72 * nz, 0, 1); im = np.empty((h, L, 3), np.float32); im[:] = col
    metal = np.array([.62, .70, .76]); im[:, :104] = metal; im[:, 104:112] = .1; im[:, 255:262] *= .4
    im = im * lam[:, :, None]; sp = np.exp(-((u + .42) / .10) ** 2) * .75 + np.exp(-((u - .55) / .16) ** 2) * .12; im += sp[:, :, None] * np.array([.75, .9, 1.]) * np.where(x[0] < 104, .9, .55)[None, :, None]
    for k in range(9): xx = 128 + k * 13; im[:, xx:xx + 4] *= .62                       # the grip's rings
    return np.dstack([np.clip(im, 0, 1.2) * inside[:, :, None], inside]).astype(np.float32)


class Pen:
    COL = [(.10, .085, .085), (.10, .07, .78)]
    def __init__(s):
        s.sp = [pen_sprite(c) for c in s.COL]; s.lv = []
        for sp in s.sp:                                       # out of focus with height: sharp near the tip, soft further up the barrel
            a = [sp] + [cv2.GaussianBlur(cv2.copyMakeBorder(sp, 60, 60, 60, 60, cv2.BORDER_CONSTANT), (0, 0), g)[60:-60, 60:-60] for g in (3, 8, 17)]; s.lv.append(a)
        s.fin = []
        for a in s.lv:
            a = [cv2.copyMakeBorder(q, 60, 60, 0, 0, cv2.BORDER_CONSTANT) for q in a]; x = np.arange(a[0].shape[1])[None, :, None]; o = a[0].copy()
            sg = np.interp(np.arange(a[0].shape[1]), [0, 90, 330, 900], [0.35, 1, 2, 3]); lo = np.floor(sg).astype(int).clip(0, 2); f = (sg - lo)[None, :, None]
            st = np.stack(a); ix = np.arange(len(sg)); s.fin.append(((1 - f) * st[lo, :, ix].transpose(1, 0, 2) + f * st[lo + 1, :, ix].transpose(1, 0, 2)).astype(np.float32))

    def over(s, img, ink, x, y, ang, lift, z=1., vel=(0, 0), alpha=1.):
        """Puts the pen on the frame, tip at (x, y) on screen; lift = how far the tip is off the sheet."""
        sp = s.fin[ink]; hh = sp.shape[0] / 2; k = z * (1 + lift / 900.); M = mat(x, y - lift * .8, ang, k, px=3, py=hh)
        # the shadow: from the tip, falling away to the right and down as the barrel rises
        S = mat(x + lift * .55, y + lift * .4, ang + 15 , k * 1.03, sy=k * .9, px=3, py=hh); sz = (W // 4, H // 4); q = np.diag([.25, .25, 1.])
        a = cv2.warpAffine(sp[:, :, 3], (q @ S)[:2], sz, flags=cv2.INTER_AREA); g1 = cv2.GaussianBlur(a, (0, 0), 1.6 + lift * .05); g2 = cv2.GaussianBlur(a, (0, 0), 11 + lift * .05)
        yy, xx = np.mgrid[0:sz[1], 0:sz[0]].astype(np.float32); d = np.clip(np.hypot(xx - x / 4, yy - y / 4) / 110., 0, 1); sh = cv2.resize(g1 * (1 - d) + g2 * d, (W, H), interpolation=cv2.INTER_LINEAR)
        img = img * (1 - .58 * alpha * sh[:, :, None] * np.array([1., .93, .86], np.float32))
        v = math.hypot(*vel); n = 1 if v < 14 else min(16, 3 + int(v / 14)); acc = 0
        for i in range(n):
            o = (i / max(1, n - 1) - .5) * .55 if n > 1 else 0; acc = acc + cv2.warpAffine(sp, (mat(vel[0] * o, vel[1] * o) @ M)[:2], (W, H), flags=cv2.INTER_LINEAR)
        acc = acc / n * alpha; return img * (1 - acc[:, :, 3:]) + acc[:, :, :3]


# ---------- the room's light, and the finish
def light_map(seed=1):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); d = np.hypot((x - 330) / 900, (y - 560) / 1250); a = 1.10 - .40 * np.clip(d, 0, 1.6) ** 1.7
    return np.dstack([a * (.93 - .10 * d), a * (.985 - .035 * d), a * 1.02]).astype(np.float32)


_LM = None
def finish(img, t, grain_seed=0, blur=0.):
    global _LM
    if _LM is None: _LM = light_map()
    if blur > 2: k = int(blur) | 1; img = cv2.blur(img, (1, k))
    img = img * _LM; g = cv2.GaussianBlur(cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 9); img = img * .97 + cv2.resize(g, (W, H)) * .04
    r = np.random.default_rng(grain_seed); n = cv2.resize(r.standard_normal((H // 2, W // 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR) * .011
    return (np.clip(img + n[:, :, None], 0, 1) * 255 + .5).astype(np.uint8)


# ---------- where the pens are
OFF = np.array([1500., 2300.])
def pen_at(tips, ink, t, V):
    """A pen's tip on screen at t from what it has to write: on the stroke while writing, lifted between words, away otherwise."""
    g = sorted((x for x in tips if x[2] == ink), key=lambda x: x[0]); on = [x for x in g if x[0] <= t < x[1]]
    scr = lambda p: put(V, [(p[0], p[1])])[0]
    if on: p = on[-1][3](t); return (*scr(p), p[2])
    prev = [x for x in g if x[1] <= t]; nxt = [x for x in g if x[0] > t]; a = prev[-1] if prev else None; b = nxt[0] if nxt else None
    if a and b and b[0] - a[1] < .55: u = ease((t - a[1]) / (b[0] - a[1])); p, q = scr(a[3](a[1])), scr(b[3](b[0])); h = 60 * math.sin(math.pi * u) * min(1, (b[0] - a[1]) * 4); return (*(p + (q - p) * u), h)
    if b and b[0] - t < .22: u = out((.22 - (b[0] - t)) / .22, 2); q = scr(b[3](b[0])); p = OFF + (q - OFF) * u; return (*p, 130 * (1 - u))
    if a and t - a[1] < .28: u = ease((t - a[1]) / .28); q = scr(a[3](a[1])); p = q + (OFF - q) * u; return (*p, 130 * u)
    return None


class Scrap:
    """A piece torn out of the sheet: its outline and marks where it was (page units), and M, how it has moved since."""
    def __init__(s, poly, ops, M, lift=30., torn=True): s.poly, s.ops, s.M, s.lift, s.torn = np.asarray(poly, float), ops, M, lift, torn


DESK = np.array([.085, .115, .165], np.float32)
def _mask(P, size=(W, H)): m = np.zeros((size[1], size[0]), np.uint8); cv2.fillPoly(m, [np.round(P * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); return m.astype(np.float32) / 255.


class Film:
    """letter: camera(t) -> (cx, cy, zoom, turn), page(sketch, view) puts the marks down, dur, and optionally last(film, t, img)."""
    def __init__(s, letter): s.L = letter; s.paper = Paper(); s.pen = Pen()

    def V(s, t):
        cx, cy, z, a = s.L.camera(t); d = 2.2 * math.sin(t * 1.1) + 1.6 * math.sin(t * 2.3 + 1); e = 2.4 * math.sin(t * .9 + 2) + 1.4 * math.sin(t * 2.7)      # a phone held over the desk is never still
        return mat(W / 2 + d, H / 2 + e, a + .18 * math.sin(t * .8), z, px=cx, py=cy)

    def sheet(s, t, pens=True):
        V = s.V(t); sk = Sketch(t); inv = put(np.linalg.inv(V), [(0, 0), (W, 0), (0, H), (W, H)]); s.L.page(sk, t, inv[:, 1].min(), inv[:, 1].max())
        p, g = s.paper.view(V); img = ink_on(p, g, draw(sk.ops, V, (W, H), 1))
        for c in sk.scraps:
            if c.torn:                                        # the hole, the desk under it, the sheet's thickness in shadow
                m = _mask(put(V, c.poly)); q = cv2.GaussianBlur(m, (0, 0), 16); img = img * (1 - m[:, :, None]) + (DESK * (.35 + .9 * np.clip(q * 1.6 - .8, 0, 1))[:, :, None]) * m[:, :, None]
            V2 = V @ c.M; m = _mask(put(V2, c.poly)); sh = cv2.GaussianBlur(cv2.warpAffine(m, np.float32([[1, 0, c.lift * .8], [0, 1, c.lift]]), (W, H)), (0, 0), 3 + c.lift * .45); p2, g2 = s.paper.view(V2); im2 = ink_on(p2, g2, draw(c.ops, V2, (W, H), 1))
            edge = np.clip(cv2.GaussianBlur(m, (0, 0), 3.) * 2 - 1, 0, 1); im2 = im2 * edge[:, :, None] + (1 - edge[:, :, None]) * np.array([.9, .95, .98])
            if c.torn: img = img * (1 - .55 * sh[:, :, None] * (1 - m[:, :, None]))
            img = img * (1 - m[:, :, None]) + im2 * m[:, :, None]
        for x, y, r, a, col in sk.lights:
            q = put(V, [(x, y)])[0]; yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32) * 4; G = np.exp(-((xx - q[0]) ** 2 + (yy - q[1]) ** 2) / (2 * (r * .5) ** 2)); G = cv2.resize(G, (W, H)); img = img * (1 + a * G[:, :, None] * (np.array(col, np.float32) / 255. * 1.25))
        if pens:
            for ink in (0, 1):
                a = pen_at(sk.tips, ink, t, V)
                if a is None: continue
                b = pen_at(sk.tips, ink, t - 1 / 60., s.V(t - 1 / 60.)) or a; img = s.pen.over(img, ink, a[0], a[1], 37 + (a[0] - 540) * .012 + 5 * ink, a[2], .74, ((a[0] - b[0]) * 1.4, (a[1] - b[1]) * 1.4))
        s.sk = sk; return img

    def frame(s, i):
        t = i / FPS; last = getattr(s.L, 'last', None); img = last(s, t) if last else None
        if img is None: img = s.sheet(t)
        a, b = s.L.camera(t - .5 / FPS), s.L.camera(t + .5 / FPS); return finish(img.astype(np.float32), t, i, blur=abs(b[1] - a[1]) * .55)
