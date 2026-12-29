"""What is drawn over the picture Blender made, in linear light: mist, steam, rain, spray and sparks (prompt 5), then the lens (prompt 6)."""
import math
import cv2, numpy as np
from numba import njit, prange
import tex
SMOKE = None


class Cam:
    """Where the camera is and what a pixel looks along."""
    def __init__(s, eye, rot, W, H, fov=76.):
        a, _b, c = rot; r = _b; Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Ry = np.array([[math.cos(r), 0, math.sin(r)], [0, 1, 0], [-math.sin(r), 0, math.cos(r)]]); Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
        s.R = Rz @ Ry @ Rx; s.eye = np.array(eye, float); s.W, s.H = W, H; s.f = H / 2 / math.tan(math.radians(fov / 2))
    def px(s, p): q = (np.atleast_2d(p) - s.eye) @ s.R; z = np.maximum(-q[:, 2], 1e-3); return s.W / 2 + s.f * q[:, 0] / z, s.H / 2 - s.f * q[:, 1] / z, -q[:, 2]


@njit(parallel=True, fastmath=True, cache=True)
def _air(Z, R, eye, f, P, C, out):
    H, W = Z.shape
    for y in prange(H):
        for x in range(W):
            a, b = (x + .5 - W / 2) / f, (H / 2 - y - .5) / f; dx, dy, dz = R[0, 0] * a + R[0, 1] * b - R[0, 2], R[1, 0] * a + R[1, 1] * b - R[1, 2], R[2, 0] * a + R[2, 1] * b - R[2, 2]; n = math.sqrt(dx * dx + dy * dy + dz * dz); dx /= n; dy /= n; dz /= n; d = min(Z[y, x], 90.) * n; r = g = u = 0.
            for i in range(len(P)):
                lx, ly, lz = P[i, 0] - eye[0], P[i, 1] - eye[1], P[i, 2] - eye[2]; t = lx * dx + ly * dy + lz * dz; h = math.sqrt(max(lx * lx + ly * ly + lz * lz - t * t, 0.) + .09); k = (math.atan((d - t) / h) + math.atan(t / h)) / h; k *= math.exp(-.012 * max(ly, 0.)); r += C[i, 0] * k; g += C[i, 1] * k; u += C[i, 2] * k
            e = math.exp(-.0060 * d); out[y, x, 0] = r; out[y, x, 1] = g; out[y, x, 2] = u; out[y, x, 3] = e


@njit(parallel=True, fastmath=True, cache=True)
def _puffs(img, Z, P, N, T):
    H, W = Z.shape; S = N.shape[0]
    for y in prange(H):
        for i in range(len(P)):                                                 # far ones first
            cx, cy, r, z, al, cr, cg, cb, ox, oy = P[i]
            v = (y - cy) / r
            if abs(v) >= 1: continue
            for x in range(max(0, int(cx - r)), min(W, int(cx + r) + 1)):
                q = (x - cx) / r; k = 1 - q * q - v * v
                if k <= 0: continue
                n = N[int((v * .22 + oy) * S) % S, int((q * .22 + ox) * S) % S]; a = al * k * min(1., max(0., (n - .34) * 2.6)) * min(1., max(0., (Z[y, x] - z) / .5 + .5)); img[y, x, 0] += (cr - img[y, x, 0]) * a; img[y, x, 1] += (cg - img[y, x, 1]) * a; img[y, x, 2] += (cb - img[y, x, 2]) * a


@njit(fastmath=True, cache=True)
def _streaks(img, Z, S):
    H, W = Z.shape
    for i in range(len(S)):
        x0, y0, x1, y1, z, w, r, g, b = S[i]; n = max(2, int(max(abs(x1 - x0), abs(y1 - y0)))); R = int(w * 1.5 + 1.5)
        steep = abs(y1 - y0) >= abs(x1 - x0)
        for k in range(n + 1):
            t = k / n; x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; e = 4 * t * (1 - t) * .8 + .2; m = int(x) if steep else int(y); q = int(y) if steep else int(x)
            for j in range(m - R, m + R + 1):
                d = abs((j + .5) - (x if steep else y)); a = min(1., max(0., w / 2 + .5 - d)) * e
                if a <= 0: continue
                X, Y = (j, q) if steep else (q, j)
                if 0 <= X < W and 0 <= Y < H and Z[Y, X] > z: img[Y, X, 0] += r * a; img[Y, X, 1] += g * a; img[Y, X, 2] += b * a


def _lit(p, P, C):
    d = ((p[:, None] - P[None]) ** 2).sum(2) + .5; return (C[None] / d[..., None]).sum(1)


class Rain:
    """Drops that fall from one frame to the next where they were going (a box of rain that walks with the camera)."""
    def __init__(s, n=9000, seed=2): r = np.random.default_rng(seed); s.n = n; s.p = r.random((n, 3)); s.v = r.uniform(7.2, 8.8, n); s.sp = r.random((1400, 4)); s.box = np.array([13.2, 30., 9.])
    def at(s, t, eye):
        B = s.box; p = s.p * B; p = p + np.array([.55, -.2, 0]) * t; p[:, 2] -= s.v * t; lo = np.array([-6.6, eye[1] + .35, 0.]); return lo + np.mod(p - lo, B)
    def draw(s, img, Z, cam, t, P, C, gain, old, dt=.5):
        """A drop is a line from where it was to where it is, seen from a camera that moved too (`dt` of the way to the frame before)."""
        k = cam.H / 1920; p = s.at(t, cam.eye); q = p - np.stack([np.full(s.n, .55), np.full(s.n, -.2), -s.v], 1) * dt / 30; a, b = cam.px(p), cam.px(q + (cam.eye - old.eye) * dt); ok = (a[2] > .3) & (b[2] > .3); z = a[2]; w = np.maximum(1.0 * k, cam.f * .0032 / z); c = _lit(p, P, C) * gain; c = c * (np.minimum(1, cam.f * .0032 / z / w) ** .5)[:, None] + .0006; near = np.minimum(1, (z / 1.2) ** 1.5); c *= near[:, None]
        S = np.stack([a[0], a[1], b[0], b[1], z, w, *c.T], 1)[ok]; _streaks(img, Z, S)
        # splashes: a drop lands, three beads jump and are gone in a tenth of a second
        ph = np.mod(s.sp[:, 2] + t / .14, 1.); cyc = np.floor(s.sp[:, 2] + t / .14); h = lambda m: np.mod(np.sin(cyc * 12.9898 * m + s.sp[:, 0] * 78.233 + s.sp[:, 1] * 37.7 * m) * 43758.5453, 1.); x, y = -4.6 + 9.2 * h(1.), cam.eye[1] + 1.2 + 15 * h(1.7) ** 1.6; L = []
        for j in range(4): an = 6.283 * (h(2.3) + j / 4); r0 = .012 + .055 * ph; zz = .11 * ph * (1 - ph) * 2.2; o = np.stack([x + np.cos(an) * r0, y + np.sin(an) * r0, .01 + zz], 1); o2 = np.stack([x + np.cos(an) * r0 * .72, y + np.sin(an) * r0 * .72, .01 + zz * .72], 1); a, b = cam.px(o), cam.px(o2); w = np.maximum(1.1 * k, cam.f * .0035 / a[2]); L.append(np.stack([a[0], a[1], b[0], b[1], a[2] - .05, w, *(_lit(o, P, C) * gain * 3.0 * (1 - ph)[:, None]).T], 1)[a[2] > .4])
        _streaks(img, Z, np.concatenate(L))


class Spray:
    """Water off a tyre, and sparks: every bead leaves at its own moment with its own push and falls. Nothing is kept from frame to frame, so any frame can be drawn alone."""
    def __init__(s, seed=5): r = np.random.default_rng(seed); s.u = r.random((4096, 7))
    def beads(s, t, rate, life, where, push, hot=0.):
        """where(tk) -> (n, 3) the source then; push(u, tk) -> (n, 3) its start."""
        k = np.arange(math.ceil((t - life) * rate), math.floor(t * rate) + 1); k = k[k >= 0]; tk = k / rate; u = s.u[(k * 7919) % 4096]; a = t - tk; p0, v = where(tk), push(u, tk); g = np.array([0, 0, -9.8]); drag = np.exp(-a * (1.2 if hot else 2.2))[:, None]; f = lambda q, w: p0 + v * ((1 - np.exp(-q * (1.2 if hot else 2.2))) / (1.2 if hot else 2.2))[:, None] + .5 * g * (q * q)[:, None]
        p, q = f(a, 0), f(np.maximum(0, a - .016), 0)
        if hot: p[:, 2], q[:, 2] = np.abs(p[:, 2]) * np.where(p[:, 2] < 0, .35, 1), np.abs(q[:, 2]) * np.where(q[:, 2] < 0, .35, 1)
        return p, q, a / life, u, p[:, 2] > 0
    def streaks(s, img, Z, cam, old, p, q, c, size, ok, dt=.5):
        k = cam.H / 1920; a, b = cam.px(p), cam.px(q + (cam.eye - old.eye) * dt); z = a[2]; w = np.maximum(1.1 * k, cam.f * size / z); ok = ok & (z > .4) & (b[2] > .4); _streaks(img, Z, np.stack([a[0], a[1], b[0], b[1], z - .04, w, *np.asarray(c).T], 1)[ok])
    def water(s, img, Z, cam, old, t, where, wet, P, C, gain, rate=2600, speed=15.):
        push = lambda u, tk: np.stack([(u[:, 0] - .5) * 4.4 * (.35 + u[:, 5]), speed * (.25 + .45 * u[:, 1]), (.5 + 2.3 * u[:, 2] ** 1.5) * (.5 + .7 * wet(tk))], 1); p, q, a, u, ok = s.beads(t, rate, .42, where, push); ok &= u[:, 3] < .25 + .75 * wet(t - a * .42); c = _lit(p, P, C) * gain * ((1 - a) ** .7 * (1 + 2 * u[:, 4] ** 3))[:, None]; s.streaks(img, Z, cam, old, p, q, c + .001, .0045, ok)
        m = min(26, int(26 * (.35 + .65 * float(wet(np.array([t]))[0])))); L = []                                                                              # and the fine part of it, a low cloud
        for j in range(m):
            a = (t * 2.6 + j / 26) % 1; n = math.floor(t * 2.6 + j / 26) * 26 + j; tk = t - a / 2.6; o = where(np.array([tk]))[0] + [math.sin(n * 12.9) * .35 * (.3 + a), speed * .16 * a / 2.6 * 2, .10 + .55 * a]; U_, V_, z = cam.px(o)
            if z[0] > .8: c = _lit(o[None], P, C)[0] * gain * .9; L.append((U_[0], V_[0], (.16 + .75 * a) * cam.f / z[0], z[0], .30 * (1 - a) ** 1.3 * min(1, (z[0] - .8) * 1.5), *c, (n * .137) % 1, (n * .311) % 1))
        if L: _smoke(); L.sort(key=lambda q: -q[3]); _puffs(img, Z.astype(np.float32), np.array(L), SMOKE, t)
    def sparks(s, img, Z, cam, old, t, where, amount, speed=15.):
        push = lambda u, tk: np.stack([(u[:, 0] - .5) * 5.5 * (.4 + u[:, 5]), speed * (.30 + .75 * u[:, 1]), .4 + 4.2 * u[:, 2] ** 2], 1); p, q, a, u, ok = s.beads(t, 1100, .42, where, push, 1.); ok &= u[:, 3] < amount(t - a * .55); h = np.clip(1.15 - a - .3 * u[:, 4], 0, 1)[:, None]; c = np.concatenate([h * 9, h ** 2 * 4.6, h ** 4 * 1.8], 1) * (.4 + u[:, 6:7] ** 2 * 1.6)
        lo = lambda x: x * [1, 1, -1]; s.streaks(img, np.full_like(Z, 1e6), cam, old, lo(p), lo(q), c * .16, .006, ok); s.streaks(img, Z, cam, old, p, q, c, .0034, ok)


def _smoke():
    global SMOKE
    if SMOKE is None: SMOKE = tex.noise(512, 4, 77, 6, .55).astype(np.float32)


def mist(img, Z, cam, P, C, fog=1.):
    o = np.zeros(Z.shape + (4,), np.float32); _air(Z.astype(np.float32), cam.R, cam.eye, cam.f, P, C, o); e = o[..., 3:]; return img * e + o[..., :3] * .0015 * fog + (1 - e) * np.array([.006, .009, .020], np.float32)


def steam(img, Z, cam, t, vents, P, C, gain, puff=0.):
    _smoke(); L = []
    for i, (x, y) in enumerate(vents):
        if y < cam.eye[1] - 1: continue
        n = 16
        for j in range(n):
            a = (t * .30 + j / n + i * .37) % 1; k = j + 100 * i + 17 * math.floor(t * .30 + j / n + i * .37); rx, ry = math.sin(k * 12.9) * .5, math.sin(k * 78.2) * .5; p = np.array([[x + rx * .3 + a * (.5 + .5 * rx), y + ry * .3 - .2 * a, .08 + a * 3.0]]); u, v, z = cam.px(p)
            if z[0] < .7: continue
            r = (.22 + 1.15 * a) * cam.f / z[0]; al = .42 * min(1, a * 7) * (1 - a) ** 1.4 * (1 + puff) * min(1, (z[0] - .7) / 1.5); c = _lit(p, P, C)[0] * gain; L.append((u[0], v[0], r, z[0], min(.8, al), *c, (k * .137) % 1 + t * .02, (k * .311) % 1 + t * .06))
    if L: L.sort(key=lambda q: -q[3]); _puffs(img, Z.astype(np.float32), np.array(L), SMOKE, t)
    return img


@njit(parallel=True, fastmath=True, cache=True)
def _dof(img, Z, zf, A, cap, out):
    H, W = Z.shape; N = 56; g = 2.399963
    for y in prange(H):
        for x in range(W):
            c0 = min(cap, A * abs(1 / Z[y, x] - 1 / zf)); r = g_ = b = w = 0.; j = ((x * 7 + y * 13) % 16) * .39
            for i in range(N):
                q = math.sqrt((i + .5) / N) * cap; u, v = int(x + q * math.cos(i * g + j) + .5), int(y + q * math.sin(i * g + j) + .5)
                if u < 0 or v < 0 or u >= W or v >= H: continue
                c = min(cap, A * abs(1 / Z[v, u] - 1 / zf))
                if Z[v, u] > Z[y, x] + .3: c = min(c, c0)                       # what lies behind never spills over what is in front
                k = min(1., max(0., c - q + 1.)) / (c * c + .8); r += img[v, u, 0] * k; g_ += img[v, u, 1] * k; b += img[v, u, 2] * k; w += k
            k = 1.2 / (c0 * c0 + .8) * (cap * cap / N) ** 0; r += img[y, x, 0] * k; g_ += img[y, x, 1] * k; b += img[y, x, 2] * k; w += k; out[y, x, 0] = r / w; out[y, x, 1] = g_ / w; out[y, x, 2] = b / w


@njit(parallel=True, fastmath=True, cache=True)
def _smear(img, U, V, Z, out):
    H, W = U.shape
    for y in prange(H):
        for x in range(W):
            u, v = U[y, x], V[y, x]; n = max(1, min(33, int(math.sqrt(u * u + v * v)) + 1)); r = g = b = s = 0.
            for i in range(n):
                t = (i + .5) / n - .5; a, c = min(W - 1, max(0, int(x + u * t + .5))), min(H - 1, max(0, int(y + v * t + .5))); m = 1. if Z[c, a] > Z[y, x] * .82 - .25 else 0.; r += img[c, a, 0] * m; g += img[c, a, 1] * m; b += img[c, a, 2] * m; s += m
            if s < 1: r, g, b, s = img[y, x, 0], img[y, x, 1], img[y, x, 2], 1.
            out[y, x, 0] = r / s; out[y, x, 1] = g / s; out[y, x, 2] = b / s


@njit(parallel=True, fastmath=True, cache=True)
def _back(Z, R, eye, f, R0, e0, U, V, D):
    """For each pixel: where the same point was in another frame, and how far."""
    H, W = Z.shape
    for y in prange(H):
        for x in range(W):
            a, b = (x + .5 - W / 2) / f, (H / 2 - y - .5) / f; z = min(Z[y, x], 400.); q0, q1, q2 = [R[i, 0] * a * z + R[i, 1] * b * z - R[i, 2] * z + eye[i] - e0[i] for i in range(3)]; u = R0[0, 0] * q0 + R0[1, 0] * q1 + R0[2, 0] * q2; v = R0[0, 1] * q0 + R0[1, 1] * q1 + R0[2, 1] * q2; w = -(R0[0, 2] * q0 + R0[1, 2] * q1 + R0[2, 2] * q2); w = max(w, 1e-3); U[y, x] = W / 2 + f * u / w - .5; V[y, x] = H / 2 - f * v / w - .5; D[y, x] = w


def flow(Z, cam, old, who=None, moves=None):
    """Where every pixel's point was a frame ago. who: the number of the thing it is on; moves {number: 4 x 4 from its place now to its place then}."""
    U, V, D = (np.empty(Z.shape, np.float32) for _ in range(3)); _back(Z.astype(np.float32), cam.R, cam.eye, cam.f, old.R, old.eye, U, V, D)
    for n, m in (moves or {}).items():
        y, x = np.nonzero(who == n)
        if not len(y): continue
        z = Z[y, x].astype(float); p = np.stack([(x + .5 - cam.W / 2) / cam.f * z, (cam.H / 2 - y - .5) / cam.f * z, -z], 1) @ cam.R.T + cam.eye; p = p @ m[:3, :3].T + m[:3, 3]; a, b, d = old.px(p); U[y, x], V[y, x], D[y, x] = a - .5, b - .5, d
    return U, V, D


class Settle:
    """Few samples a frame: what stood still keeps what the frames before knew about it (moved with the camera), as long as it still fits the picture."""
    def __init__(s): s.h = None
    def __call__(s, img, Z, cam, who, moves, keep=.6):
        if s.h is not None and s.h[0].shape == img.shape:
            h, z0, c0 = s.h; U, V, D = flow(Z, cam, c0, who, moves); a = cv2.remap(h, U, V, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=(-1, -1, -1)); zz = cv2.remap(z0, U, V, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0); k = np.ones((3, 3), np.uint8); lo, hi = cv2.erode(img, k), cv2.dilate(img, k); m = (hi - lo) * .15 + .004; a = np.clip(a, lo - m, hi + m); ok = (np.abs(zz - D) < .04 * D + .05) & (a.min(2) >= 0); w = (keep * ok)[..., None].astype(np.float32); img = img * (1 - w) + a * w
        s.h = (img.copy(), Z.astype(np.float32), cam); return img


def camera(img, Z, cam, old, focus, who, moves, glow=1., shutter=.62):
    """Prompt 6: focus, movement, glow, grain (the sway itself is in the picture: the camera really moved)."""
    k = cam.H / 1920; Z = Z.astype(np.float32); out = np.empty_like(img); _dof(img, Z, focus, 26. * k, 16. * k + .01, out)
    if old is not None: U, V, _ = flow(Z, cam, old, who, moves); y, x = np.mgrid[0:cam.H, 0:cam.W].astype(np.float32); me = who == 1; U[me], V[me] = (x + (U - x) * .22)[me], (y + (V - y) * .22)[me]; o2 = np.empty_like(img); _smear(out, np.clip((x - U) * shutter, -70 * k, 70 * k), np.clip((y - V) * shutter, -70 * k, 70 * k), Z, o2); out = o2
    s = cv2.resize(np.minimum(out, 30), None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); hot = np.maximum(s - .35, 0); b = sum(w * cv2.GaussianBlur(hot, (0, 0), r * k) * np.array(c, np.float32) for r, w, c in ((3, .10, (1, .9, .85)), (11, .055, (1, .8, .75)), (38, .032, (1, .85, .95)))); out = out + glow * cv2.resize(b, (cam.W, cam.H), interpolation=cv2.INTER_CUBIC)
    y, x = np.mgrid[0:cam.H, 0:cam.W].astype(np.float32); r2 = ((x / cam.W - .5) ** 2 * 1.1 + (y / cam.H - .5) ** 2 * 1.3); return out * (1 - .75 * r2)[..., None]


def grain(p, seed, k, amount=.028):
    r = np.random.default_rng(seed); H, W = p.shape[:2]; n = r.standard_normal((H, W)).astype(np.float32); n = .75 * n + .9 * cv2.GaussianBlur(n, (0, 0), max(.4, .9 * k)); L = p.mean(2); return p + (n * amount * (.35 + 1.3 * np.sqrt(np.clip(L, 0, 1)) * (1 - .55 * np.clip(L, 0, 1))))[..., None]


def print_(x, e, sat=1.12):
    """Linear light -> the screen, one curve for every version."""
    x = np.maximum(x * e, 0); L = (x @ np.array([.2126, .7152, .0722], np.float32))[..., None]; x = np.maximum(L + (x - L) * sat, 0); top = x.max(2, keepdims=True); m = .16 * np.maximum(0, 1 - 1 / np.maximum(top, 1)); x = x * (1 - m) + top * m * .9; y = x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14); return np.clip(y, 0, 1) ** (1 / 2.2)
