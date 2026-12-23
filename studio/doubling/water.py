"""Two garden ponds full of lily pads, seen from anywhere (pond.py): one ray a pixel to the water, and what grows and swims there.

Every pad has its own place on a lattice, its own size, turn and green, and the frame it opens on. Where a pad is smaller than a pixel its
share of the colour is counted, so a pond seen from high up is as covered as its number says. Flowers, frogs, reeds and trees are
pictures standing in the scene (props(): made of the petals of studio/coverviz/bloom.py). z is up, one unit is one pad."""
import ctypes, hashlib, math, os, subprocess, tempfile
import numpy as np, numba as nb

ROW = math.sqrt(3) / 2


def _lib():
    """water.c, compiled once a machine (gcc is on the runners)."""
    global _L
    if _L is None:
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'water.c'); tag = hashlib.sha1(open(src, 'rb').read()).hexdigest()[:12]; so = os.path.join(tempfile.gettempdir(), 'cq_water_%s_%d.so' % (tag, os.getuid()))
        if not os.path.exists(so): t = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-ffast-math', '-march=native', '-fopenmp', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
        _L = ctypes.CDLL(so); F, I, D = ctypes.POINTER(ctypes.c_float), ctypes.c_int, ctypes.c_double; G = ctypes.POINTER(D); _L.look.argtypes = [F, F, I, I, G, G, G, G, D, D, D, F, I, I, D, D, D, F, I, I, F, F, F, I, F, I, D]; _L.look.restype = None
    return _L


_L = None


def look(img, Z, eye, fwd, right, up, focal, cx, cy, born, now, x0, y0, edge, P, sun, fish, rings, t):
    """P: the colours (see pond.py). born: the frame each lattice place opens on (1e9: never). edge: how far inside a pond each place of a
    1-unit map lies. fish rows: x, y, heading, length, swing, kind; rings rows: x, y, age in s, strength."""
    f = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float)); d = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_double)); q = lambda a, n: np.ascontiguousarray(a, np.float32).reshape(-1, n); e, w, r, u = (np.ascontiguousarray(v, np.float64) for v in (eye, fwd, right, up)); P, sun, fish, rings = q(P, 3), np.ascontiguousarray(sun, np.float32), q(fish, 6), q(rings, 4)
    assert all(a.dtype == np.float32 and a.flags.c_contiguous for a in (img, Z, born, edge)) and len(P) == 19
    _lib().look(f(img), f(Z), Z.shape[1], Z.shape[0], d(e), d(w), d(r), d(u), focal, cx, cy, f(born), born.shape[0], born.shape[1], now, x0, y0, f(edge), edge.shape[0], edge.shape[1], f(P), f(sun), f(fish), len(fish), f(rings), len(rings), t)


@nb.njit(cache=False, fastmath=True)
def stand(img, Z, S, tex, P0, tint):
    """Pictures standing in the scene, far ones first. S rows: x, y in px of the foot, depth, size px, which picture, how solid, flip, light."""
    H, W = Z.shape; n = tex.shape[1]
    for q in range(S.shape[0]):
        X, Y, D, s, k, a, fl, li = S[q]
        if s < .8: continue
        k = int(k); m = 1 - math.exp(-(D / 3200.0) ** 1.5); y0, y1 = int(Y - s), int(Y); st = max(1, int(n / s)); st = min(st, 24)
        for v in range(max(0, y0), min(H, y1 + 1)):
            for u in range(max(0, int(X - s / 2)), min(W, int(X + s / 2) + 1)):
                if Z[v, u] < D - 1.0 and Z[v, u] > 0: continue
                fx, fy = (u + .5 - X) / s + .5, (v + .5 - (Y - s)) / s
                if fl > 0: fx = 1 - fx
                gx, gy = fx * n - .5, fy * n - .5
                if not (0 <= gx < n - 1 and 0 <= gy < n - 1): continue
                r = g = b = w = 0.0; i, j = int(gx), int(gy)
                if st > 1:                                                                  # smaller than drawn: the average of what the pixel covers
                    c = 0
                    for p in range(max(0, j - st // 2), min(n, j + st - st // 2), max(1, st // 3)):
                        for o in range(max(0, i - st // 2), min(n, i + st - st // 2), max(1, st // 3)): z = tex[k, p, o, 3]; r += tex[k, p, o, 0] * z; g += tex[k, p, o, 1] * z; b += tex[k, p, o, 2] * z; w += z; c += 1
                    if c: r /= c; g /= c; b /= c; w /= c
                else:
                    ax, ay = gx - i, gy - j
                    for p, o, z in ((0, 0, (1 - ax) * (1 - ay)), (0, 1, ax * (1 - ay)), (1, 0, (1 - ax) * ay), (1, 1, ax * ay)): e = tex[k, j + p, i + o, 3] * z; r += tex[k, j + p, i + o, 0] * e; g += tex[k, j + p, i + o, 1] * e; b += tex[k, j + p, i + o, 2] * e; w += e
                if w <= .01: continue
                w2 = w * a
                img[v, u, 0] = img[v, u, 0] * (1 - w2) + (r * a * tint[0] * li) * (1 - m) + P0[0] * w2 * m; img[v, u, 1] = img[v, u, 1] * (1 - w2) + (g * a * tint[1] * li) * (1 - m) + P0[1] * w2 * m; img[v, u, 2] = img[v, u, 2] * (1 - w2) + (b * a * tint[2] * li) * (1 - m) + P0[2] * w2 * m


ELEV = (8, 26, 45, 65, 88)


def props(petals, frog=(.34, .62, .10)):
    """The pictures: a water lily at five heights of the eye and three stages of opening, two frogs, reeds, a tree, a heron in three beats of its wings. -> (count, 224, 224, 4), linear."""
    import sys, cv2
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'coverviz')); import bloom as F
    out = []; Rr, Cc = 49, 84
    def shot(b, **kw):
        img, z, _ = F.draw_bed(b, Rr, Cc, np.zeros((Rr * 6, Cc * 4, 3), np.float32), **kw); a = np.isfinite(z).astype(np.float32); o = cv2.resize(np.dstack([img * a[..., None], a]), (224, 224), interpolation=cv2.INTER_AREA); o[..., :3] /= np.maximum(o[..., 3:], 1e-3); out.append(o)
    for e in ELEV:
        ax = np.float32([0, math.cos(math.radians(e)), -math.sin(math.radians(e))])
        for op in (.12, .6, 1.0):
            b = F.Bed(); foot = -ax * .05 + np.float32([0, -.80 + .72 * math.sin(math.radians(e)), 0])
            for ring, (cnt, L, w, le) in enumerate(((8, .98, .25, 1.12), (8, .90, .24, .80), (6, .72, .20, .46))):
                for k in range(cnt):
                    P, U, V = F.petal(foot, ax, (k + .5 * ring) * 2 * math.pi / cnt, L, w, .08 + le * op, .42 * op - .12, .8 - .3 * op, .8, 0, base=.05, fat=.52, n=16, m=9); u = U[..., None]; col = np.float32(petals[1]) * (1 - u) + np.float32(petals[0]) * u; b.sheet(P, col, .9, .2)
            if op > .5:
                for k in range(26): r = .17 * math.sqrt((k + .5) / 26); an = 2.4 * k; a_, x, y = F.frame_of(ax); b.ball(foot + a_ * .30 + (x * math.cos(an) + y * math.sin(an)) * r, .042, (1.3, .74, .06), .4, (1, 1.8, 1), ax)
            shot(b, eye=6.0, back=1.1)
    for leap in (0, 1):
        b = F.Bed(); g, l = np.float32(frog), np.float32((.80, .88, .42)); up = .30 * leap; q = lambda p, r, c, st=(1, 1, 1), ax=(0, 1, 0), gl=.6: b.ball(np.float32(p), r, c, gl, st, ax)
        q((0, -.40 + up, 0), .40, g, (.85, 1.15, .8), (.75, .55 + .3 * leap, -.2)); q((.36, -.12 + up, -.10), .30, g, (1.05, .85, 1)); q((.16, -.52 + up, -.20), .32, l, (1, .8, .8))
        for s in (-1, 1): q((.40, .12 + up, -.10 + .20 * s), .115, g * 1.1); q((.47, .13 + up, -.17 + .20 * s), .075, (.02, .02, .03), gl=1.5)
        for s in (-1, 1):
            z = -.10 + .30 * s
            if leap: b.tube(F.curve([(-.25, -.35 + up, z), (-.62, -.42, z), (-.70, -.70, z), (-.98, -.86, z)], 14), .085, g * .9); b.tube(F.curve([(.28, -.40 + up, z), (.62, -.32 + up, z), (.80, -.16 + up, z)], 8), .06, g)
            else: b.tube(F.curve([(-.10, -.55, z), (-.52, -.40, z), (-.34, -.86, z), (.08, -.92, z)], 14), .10, g * .9); b.tube(F.curve([(.26, -.42, z), (.36, -.68, z), (.34, -.92, z), (.50, -.94, z)], 10), .06, g)
        shot(b, eye=6.0)
    b = F.Bed(); r = np.random.default_rng(5)
    for k in range(17): x = r.uniform(-.35, .35); t = r.uniform(.8, 1.75); s = r.uniform(-.45, .45); L = F.curve([(x, -1, r.uniform(-.2, .2)), (x + s * .3, -1 + t * .6, 0), (x + s, -1 + t, 0)], 18); P, v = F.strap(L, .030 * np.sqrt(np.linspace(1, .02, 18)), .4); b.sheet(P, np.float32((.20, .46, .12)) * r.uniform(.7, 1.3), .5)
    for x, t in ((-.12, 1.72), (.18, 1.5), (.02, 1.28)): b.tube(F.curve([(x * .5, -1, -.1), (x, -1 + t, -.1)], 8), .012, (.3, .46, .14)); b.ball((x, -1 + t - .05, -.1), .05, (.30, .13, .05), .2, (1, 3.4, 1))
    shot(b)
    b = F.Bed(); b.tube(F.curve([(0, -1, 0), (.03, -.6, 0), (-.02, -.1, 0)], 8), .07, (.22, .13, .08))
    for k in range(34): an, h = r.uniform(0, 6.28), r.uniform(-.35, .72); w = .62 * math.sqrt(max(.05, 1 - ((h - .12) / .72) ** 2)); d = math.sqrt(r.random()); b.ball((w * d * math.cos(an), h, w * d * math.sin(an)), r.uniform(.16, .27), np.float32((.16, .40, .10)) * r.uniform(.75, 1.35), .05)
    shot(b)
    for up in (.42, .05, -.30):                                                     # a white heron on the wing, seen from behind and above
        b = F.Bed(); w = np.float32((1.25, 1.25, 1.3)); b.ball((0, 0, 0), .13, w, .3, (.8, 2.6, .8), (0, .62, .78)); b.tube(F.curve([(0, -.16, -.2), (0, -.44, -.5)], 6), .022, (.2, .2, .24)); b.ball((0, .24, .3), .07, w); b.tube(F.curve([(0, .26, .36), (0, .33, .52)], 4), .022, (1.2, .7, .1))
        for s in (-1, 1): L = F.curve([(0, .04, .05), (s * .42, .10 + up * .55, .10), (s * .95, up, -.10)], 14); P, v = F.strap(L, .20 * np.sqrt(np.linspace(1, .06, 14)), .1, face=(0, 1, -.6)); b.sheet(P, w * (1 - .75 * np.linspace(0, 1, 14)[:, None, None] ** 6), .8)
        shot(b, eye=6.0)
    return np.clip(np.nan_to_num(np.stack(out).astype(np.float32), nan=0.0, posinf=2.0, neginf=0.0), 0, 2.2)
