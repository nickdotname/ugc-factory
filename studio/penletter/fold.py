"""The sheet folds itself into a paper plane and leaves (the last second of a letter): real folds, each flap turned about its
crease in 3-D, the back of the paper showing once it has gone over."""
import numpy as np, cv2, math
from ink import W, H, mat, clamp, ease, out, lerp, back

X, Y = 540., 960.
T1, T2 = 1., math.tan(math.radians(22.5))                    # the creases, from the nose down: 45 degrees, then half of that
KEEL = 180.
NOSE = np.array([0., -Y])


def _turn(P, a, b, ang):
    """Points turned about the crease a-b."""
    k = np.append(b - a, 0.); k /= np.linalg.norm(k); o = np.append(a, 0.); v = P - o; c, s = math.cos(ang), math.sin(ang); return o + v * c + np.cross(k, v) * s + k * (v @ k)[:, None] * (1 - c)


def facets(f1, f2, f3):
    """-> [(uv polygon, uv -> 3-D)], back to front. f1, f2: the two pairs of folds; f3: the body pinched down, the wings level."""
    o = []
    def wing(P):                                              # the keel: the strip by the centre line stands on edge under the wings
        if f3 <= 0: return P
        P = P.copy(); b = KEEL; th = f3 * math.radians(84); x = np.abs(P[:, 0]); sg = np.sign(P[:, 0]); i = np.minimum(x, b); e = np.maximum(0, x - b); P[:, 0] = sg * (i * math.cos(th) + e * math.cos(.12 * f3)); P[:, 2] += (b - i) * -math.sin(th) + e * .16 * f3; return P
    for sg in (1, -1):
        a, b = NOSE, np.array([sg * X, -Y + X / T1]); c, d = NOSE, np.array([sg * X, -Y + X / T2]); m = np.array([sg * X * T2, -Y + X])
        t1 = lambda P, a=a, b=b, sg=sg: _turn(P, a, b, sg * f1 * math.pi); t2 = lambda P, c=c, d=d, sg=sg: _turn(P, c, d, sg * f2 * math.pi)
        base = np.array([NOSE, d, (sg * X, Y), (0, Y)]); o.append((0, base, lambda P: P))
        outer = np.array([NOSE, b, d]); tri = np.array([NOSE, (sg * X, -Y), b])                    # the corner that goes first
        refl = lambda q, a=a, b=b: _turn(np.array([[q[0], q[1], 0.]]), a, b, math.pi)[0][:2]
        inn = np.array([NOSE, refl(m), refl((0, -Y + X))])                                          # of the corner's flap: the part inside the second crease, in sheet coordinates
        o.append((2, inn, t1)); o.append((3 if f2 < .5 else 5, outer, t2)); o.append((4 if f2 < .5 else 2.5, np.array([NOSE, b, refl(m)]), lambda P, t1=t1, t2=t2: t2(t1(P))))
    return [(q, lambda P, f=f: wing(f(P))) for z, q, f in sorted(o, key=lambda e: e[0])]


def draw(front, rear, base, f1, f2, f3, sc=1., px=0., py=0., rot=0., tilt=0., roll=0., lift=20., shade=1.):
    """The folding sheet over `base`: front and rear are its two sides (W x H images)."""
    a, b, c = math.radians(rot), math.radians(tilt), math.radians(roll); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]]) @ np.array([[math.cos(c), 0, math.sin(c)], [0, 1, 0], [-math.sin(c), 0, math.cos(c)]])
    def proj(P): Q = P * sc @ R.T; k = 2600. / (2600. - Q[:, 2]); return np.stack([W / 2 + px + Q[:, 0] * k, H / 2 + py + Q[:, 1] * k], 1), Q
    img = base; F = facets(f1, f2, f3); sh = np.zeros((H // 4, W // 4), np.uint8); parts = []; strips = []
    for q, f in F:
        if f3 > 0:                                            # cut at the keel line so each piece stays flat
            for lo in (True, False):
                r = _clip(q, KEEL, lo)
                if len(r) > 2: strips.append((r, f))
        else: strips.append((q, f))
    for q, f in strips:
        P3 = f(np.column_stack([q, np.zeros(len(q))])); p, Q = proj(P3); g = p + np.array([.55, .75]) * (lift + np.maximum(0, Q[:, 2:3]) * .35); cv2.fillPoly(sh, [np.round(g * 4).astype(np.int32)], 255, cv2.LINE_AA, 4)
        c0 = q.mean(0); e = np.array([c0, c0 + (8, 0), c0 + (0, 8)]); T = f(np.column_stack([e, np.zeros(3)])) @ R.T; n = np.cross(T[1] - T[0], T[2] - T[0]); n /= np.linalg.norm(n) + 1e-9; parts.append((q, f, p, n))
    s = cv2.resize(cv2.GaussianBlur(sh, (0, 0), 3 + lift * .06), (W, H)).astype(np.float32) / 255.; img = img * (1 - .5 * shade * s[:, :, None])
    for q, f, p, n in parts:
        up = n[2] > 0; tex = front if up else rear; nn = n if up else -n
        u = _frame(q); dst, _ = proj(f(np.column_stack([u, np.zeros(4)]))); Hm = cv2.getPerspectiveTransform(np.float32(u + (X, Y)), np.float32(dst))
        x0, y0 = np.floor(p.min(0)).astype(int) - 2; x1, y1 = np.ceil(p.max(0)).astype(int) + 2; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x1 - x0 < 2 or y1 - y0 < 2: continue
        o = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1.]]); t = cv2.warpPerspective(tex, o @ Hm, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillPoly(m, [np.round((p - (x0, y0)) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); m = (m / 255.).astype(np.float32)[:, :, None]
        k = .52 + .5 * clamp(nn @ np.array([-.42, -.40, .82])); k = lerp(1., k / (.52 + .5 * .82), .9); d = np.clip(cv2.distanceTransform((m[:, :, 0] > .5).astype(np.uint8), cv2.DIST_L2, 3) / 3.2, 0, 1)[:, :, None]
        t = t * k * (.80 + .20 * d) if (f3 > 0 or not up) else t * k; img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m) + t * m
    return img


def _clip(q, b, lo):
    """The part of a one-sided polygon within b of the centre line (lo) or beyond it."""
    o = []; f = lambda p: (b - abs(p[0])) * (1 if lo else -1)
    for i in range(len(q)):
        a, c = q[i], q[(i + 1) % len(q)]; fa, fc = f(a), f(c)
        if fa >= 0: o.append(a)
        if fa * fc < 0: o.append(a + (c - a) * fa / (fa - fc))
    return np.array(o) if o else np.zeros((0, 2))


def _frame(q):
    """Four points of the piece's own plane: a small square round its middle, kept on one side of every cut."""
    c = q.mean(0); r = max(2., .25 * min(np.ptp(q[:, 0]), np.ptp(q[:, 1])) * .3); return np.array([c + (-r, -r), c + (r, -r), c + (r, r), c + (-r, r)])
