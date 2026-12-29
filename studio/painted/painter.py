"""Paint that stays on things: strokes are points of the surfaces themselves (Meier's painterly particles), so they move and turn with what they are on.
Light and colour come from Blender's picture of the frame; the strokes, their thickness and the light on it are stroke.c.
A stroke is laid again every HOLD frames (its own turn of four), a hair turned and shifted: the shimmer of a painted film, without a filter crawling over it."""
import ctypes, os, subprocess, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); HOLD = 4
LAYERS = ((54., 17.0, 2.2, 1.0), (34., 10.5, 1.6, .9))           # half length, half width (pixels of a 1080 wide picture), how many times over, thickness


def lib():
    src = os.path.join(HERE, 'stroke.c'); so = os.path.join(tempfile.gettempdir(), 'painted_%d_%d.so' % (os.getuid(), int(os.path.getmtime(src))))
    if not os.path.exists(so): t = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
    return ctypes.CDLL(so)


P = lambda a: a.ctypes.data_as(ctypes.c_void_p); f_ = ctypes.c_float


class Cam:
    def __init__(s, eye, at, fov, W, H, roll=0.0):
        s.eye = np.asarray(eye, float); s.at = np.asarray(at, float); s.fov, s.W, s.H, s.roll = fov, W, H, roll; f = s.at - s.eye; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, f)
        c, q = np.cos(roll), np.sin(roll); s.R = np.stack([r * c + u * q, u * c - r * q, f]); s.f = .5 * H / np.tan(np.radians(fov) / 2)
    def to(s, V): return ((V - s.eye) @ s.R.T)


class Painter:
    def __init__(s, W=1080, H=1920, seed=1): s.W, s.H, s.L, s.seed, s.A = W, H, lib(), seed, None; s.k = W / 1080.

    def size(s, S, ppm): return S * np.where(S < .9, np.clip(ppm / (900 * s.k), np.where(S < .66, .17, .5), 1) ** np.where(S < .66, 1.25, .9), 1)          # small people get a small brush

    def need(s, V, F, S, cams):
        """How much paint each triangle wants (its size on the picture), from the closest any of these cameras sees it."""
        best = np.zeros(len(F), 'f4'); s.when = np.zeros(len(F), np.int32)          # when: the moment a triangle is seen best
        for mo, (cam, VV) in enumerate(zip(cams, V)):
            q = cam.to(VV); t = q[F]; z = t[..., 2]; zm = z.mean(1); a, b = VV[F[:, 1]] - VV[F[:, 0]], VV[F[:, 2]] - VV[F[:, 0]]; n = np.cross(a, b); ar = np.linalg.norm(n, axis=1); c = VV[F].mean(1) - cam.eye; d = np.linalg.norm(c, axis=1); cos = np.abs((n * c).sum(1)) / np.maximum(ar * d, 1e-9)
            x = cam.f * t[..., 0] / np.maximum(z, .05); y = cam.f * t[..., 1] / np.maximum(z, .05); mx, my = s.W * .5 + 90, s.H * .5 + 90; see = (z.max(1) > .05) & (x.min(1) < mx) & (x.max(1) > -mx) & (y.min(1) < my) & (y.max(1) > -my)
            g = np.where(see, (cam.f / np.maximum(zm, .12)) ** 2 * np.maximum(cos, .12), 0); Sf = np.maximum(s.size(S[F].mean(1), np.sqrt(g)), .055); w = .5 * ar * g / Sf ** 2; s.when[w > best] = mo; best = np.maximum(best, w)
        return best

    def plant(s, V, F, D, S, cams):
        """Choose the strokes of a shot. V: the vertices at each of cams' moments (a list of the same length)."""
        rng = np.random.default_rng(s.seed); g = s.need(V, F, S, cams); D = D if isinstance(D, list) else [D] * len(V); out = []
        for l, (hl, hw, over, _t) in enumerate(LAYERS):
            m = rho = 1.15 * g * over / (4 * hl * hw * s.k ** 2); cnt = np.floor(m + rng.random(len(m))).astype(int); cnt = np.minimum(cnt, 4000); t = np.repeat(np.arange(len(F)), cnt); u, v = rng.random(len(t)), rng.random(len(t)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
            out.append((t, u, v, rho[t], np.full(len(t), l)))
        t, u, v, rho, l = [np.concatenate(x) for x in zip(*out)]; n = len(t); fa = F[t]; e1, e2, d = np.zeros((3, n, 3)); w = s.when[t]          # something that is not there yet at the start of a shot has no direction then: ask it when it is
        for mo in np.unique(w): q = w == mo; f3 = fa[q]; X, Y = V[mo], D[mo]; e1[q], e2[q] = X[f3[:, 1]] - X[f3[:, 0]], X[f3[:, 2]] - X[f3[:, 0]]; d[q] = Y[f3[:, 0]] * (1 - u[q] - v[q])[:, None] + Y[f3[:, 1]] * u[q][:, None] + Y[f3[:, 2]] * v[q][:, None]
        # the direction as numbers of the triangle's own edges: it bends with the skin
        a11, a12, a22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1); b1, b2 = (e1 * d).sum(1), (e2 * d).sum(1); det = np.maximum(a11 * a22 - a12 ** 2, 1e-14); s.dir = ((a22 * b1 - a12 * b2) / det, (a11 * b2 - a12 * b1) / det)
        s.A = dict(t=fa, tri=t, u=u, v=v, rho=rho, l=l, rank=rng.random(n), S=S[fa].mean(1), id=rng.integers(1, 2 ** 31, n), order=rng.random(n), j=rng.normal(size=(n, 6)).astype('f4')); return n

    def frame(s, V, F, cam, light, fr, jit=1.0, grade=None):
        """light: Blender's picture (any size, float 0..1 as shown). -> the painted picture, float."""
        import cv2
        W, H, A, k = s.W, s.H, s.A, s.k; q = cam.to(V).astype('f4'); q = np.ascontiguousarray(q); F = np.ascontiguousarray(F, np.int32); z = np.empty((H, W), 'f4'); ids = np.empty((H, W), 'i4')
        s.L.raster(P(q), P(F), len(F), f_(cam.f), f_(W / 2), f_(H / 2), W, H, P(z), P(ids)); base = cv2.resize(light, (W, H), interpolation=cv2.INTER_LINEAR).astype('f4'); soft = cv2.GaussianBlur(base, (0, 0), 2.2 * k)
        a, b, c = V[A['t'][:, 0]], V[A['t'][:, 1]], V[A['t'][:, 2]]; e1, e2 = b - a, c - a; p = a + e1 * A['u'][:, None] + e2 * A['v'][:, None]; d = e1 * s.dir[0][:, None] + e2 * s.dir[1][:, None]; n = np.cross(e1, e2); ar = np.maximum(np.linalg.norm(n, axis=1), 1e-12); n /= ar[:, None]; r = p - cam.eye; dist = np.linalg.norm(r, axis=1); cos = np.abs((n * r).sum(1)) / dist
        w = cam.to(p); zc = w[:, 2]; ok = zc > .06; zz = np.maximum(zc, .06); x = W / 2 + cam.f * w[:, 0] / zz; y = H / 2 - cam.f * w[:, 1] / zz; ok &= (x > -60) & (x < W + 60) & (y > -60) & (y < H + 60); lay = np.array(LAYERS)[A['l']]
        SZ = s.size(A['S'], cam.f / zz * np.sqrt(np.maximum(cos, .12))); want = (cam.f / zz) ** 2 * np.maximum(cos, .12) / SZ ** 2 * lay[:, 2] / (4 * lay[:, 0] * lay[:, 1] * k * k); room = (want - A['rank'] * A['rho'] / (.5 * ar)) / (.22 * want); ok &= room > 0
        ix, iy = np.clip(x, 0, W - 1).astype(int), np.clip(y, 0, H - 1).astype(int); tol = .012 + .02 * zz; ok &= z[iy, ix] > zc - tol; i = np.flatnonzero(ok)
        # what a stroke is dipped in: the light's picture under its middle
        turn = (fr + A['id'][i] % HOLD) // HOLD; h = (A['id'][i].astype(np.uint64) * 2654435761 + turn.astype(np.uint64) * 40503) & 0xffffffff; j1, j2, j3 = [(((h >> np.uint64(g)) & np.uint64(1023)).astype('f4') / 511.5 - 1) for g in (2, 11, 21)]
        col = soft[iy[i], ix[i]].copy(); J = A['j'][i]; l = A['l'][i]; col *= 1 + .085 * np.clip(J[:, :1], -1.3, 2); col += J[:, 1:4] * .030 * (.35 + col); accent = np.abs(J[:, 4]) > 1.75
        g = col.mean(1, keepdims=True); col = np.where(accent[:, None], g + (col - g) * 1.35 + np.where(J[:, 4:5] > 0, [[.09, .03, -.05]], [[-.05, -.01, .10]]) * (.25 + g), col); col = np.clip(col, 0, 1)
        q2 = cam.to(p[i] + d[i] / np.maximum(np.linalg.norm(d[i], axis=1, keepdims=True), 1e-9) * (zz[i] * .01)[:, None]); dx = cam.f * q2[:, 0] / np.maximum(q2[:, 2], .03) + W / 2 - x[i]; dy = H / 2 - cam.f * q2[:, 1] / np.maximum(q2[:, 2], .03) - y[i]; m = np.hypot(dx, dy); fore = np.clip(m / (cam.f * .01), .45, 1); jit = np.where(A['S'][i] < .28, min(jit, .6), jit); an = np.arctan2(dy, dx) + jit * (.10 * J[:, 5] + .07 * j1); S = SZ[i]; gr = np.clip(room[i], .3, 1)
        far = np.clip((cam.f / zz[i]) / (240 * k), .5, 1.15) ** .45; L = lay[i, 0] * k * S * gr * fore * far * (1 + .22 * J[:, 0].clip(-1.5, 1.5) * .6); wd = lay[i, 1] * k * S * gr * far
        st = np.stack([x[i] + jit * 1.6 * k * S * j2, y[i] + jit * 1.6 * k * S * j3, np.cos(an), np.sin(an), np.maximum(L, 2.2 * k), np.maximum(wd, 1.1 * k), col[:, 0], col[:, 1], col[:, 2], zc[i], tol[i] * 1.2, np.full(len(i), .94), .22 * J[:, 3], lay[i, 3] * np.minimum(S, 1.2) ** .5], 1).astype('f4')
        o = np.lexsort((A['order'][i], l - .0 * S)); st = np.ascontiguousarray(st[o]); sd = np.ascontiguousarray((h[o] ^ A['id'][i][o].astype(np.uint64)).astype(np.uint32)); img = np.ascontiguousarray(base); ht = np.zeros((H, W), 'f4')
        s.L.paint(P(st), P(sd), len(st), P(z), W, H, P(img), P(ht)); s.L.light(P(img), P(ht), W, H, f_(.50), f_(.34)); s.z, s.count = z, len(st); return img
