"""The materials. Each takes a Frame (people.py: one of them, or a drawn piece of the set) and gives back RGB 0-1 and a cover,
made by the same hand every time: pins on the body decide where a stroke, a stitch or a pane is, the footage decides its colour."""
import math
import numpy as np, cv2
from .hand import strokes, cells, blur, ss, noise, lamp, pillow
from .people import SKIN, HAIR, CAP, TOP, JACKET, WOOL, LEGS, LINES, OVAL

FACE_W = dict(brow_l=1.0, brow_r=1.0, lid_l=.72, lid_r=.72, low_l=.22, low_r=.22, nose=.0, wing=.3, lip=.0, lip2=.0, mouth=.42, mouth2=.3)


def smooth_line(p, n=6):
    p = np.asarray(p, np.float32); q = np.vstack([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]]); t = np.linspace(0, 1, n, endpoint=False, dtype=np.float32)[None, :, None]; a, b, c, d = q[:-3, None], q[1:-2, None], q[2:-1, None], q[3:, None]
    return np.vstack([(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)).reshape(-1, 2), p[-1:]])


def line_of(F, ix): return np.array([F[list(i)].mean(0) if isinstance(i, tuple) else F[i] for i in ix])


def face_ink(f, k=1., what=None):
    """The lines of the face as a mask, thick in the middle, from the landmarks: brows, eyes, nose, mouth."""
    h, w = f.a.shape; m = np.zeros((h * 1, w * 1), np.uint8)
    if f.face is None: return m.astype(np.float32)
    F = f.face; u = f.hr / 45. * k; dark = getattr(f, 'shades', False)
    for n, ix in LINES.items():
        if (what and n not in what) or (dark and n[:3] in ('lid', 'low', 'bro')): continue
        W_ = FACE_W[n] * u
        if W_ <= 0: continue
        p = smooth_line(line_of(F, ix)); t = np.linspace(0, 1, len(p)); th = W_ * (.45 + .55 * np.sin(math.pi * t) ** .6)
        for a, b, z in zip(p, p[1:], th): cv2.line(m, tuple(int(v * 16) for v in a), tuple(int(v * 16) for v in b), 255, max(1, int(round(z * 2.0))), cv2.LINE_AA, 4)
    for up, lo in (('lid_l', 'low_l'), ('lid_r', 'low_r')):                    # the irises, only as open as the eye is
        if (what and 'iris' not in what) or dark: continue
        a, b = F[LINES[up]], F[LINES[lo]]; c = (a.mean(0) + b.mean(0)) / 2; op = np.linalg.norm(a[4] - b[4]); wd = np.linalg.norm(a[0] - a[-1])
        if op > .13 * wd: e = np.zeros_like(m); cv2.fillPoly(e, [np.vstack([a, b[::-1]]).astype(np.int32)], 255); i = np.zeros_like(m); cv2.circle(i, tuple(int(v * 16) for v in c), int(wd * .2 * 16), 255, -1, cv2.LINE_AA, 4); m = np.maximum(m, np.minimum(e, i))
    if not what or 'mouth' in what:                                               # an open mouth is dark inside, a closed one is one thin line
        o = np.zeros_like(m); cv2.fillPoly(o, [np.vstack([F[LINES['mouth']], F[LINES['mouth2']][::-1]]).astype(np.int32)], 215, cv2.LINE_AA); m = np.maximum(m, o)
    m = m.astype(np.float32) / 255 * f.a; z = lenses(f); return m if z is None else np.maximum(m, z[0] * (1 - .8 * z[1]))


def lenses(f):
    """The sunglasses he has on: two round dark lenses and the bridge, where his eyes are. (mask, a glint)"""
    h, w = f.a.shape; m = np.zeros((h, w), np.uint8); g = np.zeros((h, w), np.uint8)
    if f.face is None or not getattr(f, 'shades', False): return None
    F = f.face; c = [(F[33] + F[133]) / 2, (F[362] + F[263]) / 2]; ax = F[263] - F[33]; L = np.linalg.norm(ax) + 1e-6; ang = math.degrees(math.atan2(ax[1], ax[0])); hh = np.linalg.norm(F[10] - F[152]); q = lambda v: tuple(int(x * 16) for x in v); dn = np.array([-ax[1], ax[0]]) / L * hh * .02
    for e, (i, o) in zip(c, ((133, 33), (362, 263))):
        wd = np.linalg.norm(F[i] - F[o]); cv2.ellipse(m, q(e + dn), q((max(wd * .84, hh * .06), hh * .115)), ang, 0, 360, 255, -1, cv2.LINE_AA, 4); cv2.ellipse(g, q(e + dn - ax / L * wd * .25 - dn * 2), q((max(wd * .22, 2), hh * .022)), ang - 25, 0, 360, 255, -1, cv2.LINE_AA, 4)
    cv2.line(m, q(c[0]), q(c[1]), 255, max(2, int(hh * .022)), cv2.LINE_AA, 4); return m.astype(np.float32) / 255 * f.a, g.astype(np.float32) / 255 * f.a


def dress(f, wear):
    """Other cloth, the same folds: wear = {kind: (colour, how much of it)}. Skin and hair stay their own."""
    im = f.img
    for z, (c, k) in (wear or {}).items():
        t = blur((f.kind == z).astype(np.float32), 1.6); q = f.kind == z
        if q.sum() < 80: continue
        l = im.mean(-1); g = np.clip(l / max(.05, float(np.median(l[q]))), 0, 2.4)[..., None]; g = g ** .75; new = np.clip(np.array(c, np.float32) * (.25 + .75 * g), 0, 1); im = im * (1 - k * t[..., None]) + new * k * t[..., None]
    z = lenses(f)
    if z is not None: im = im * (1 - .93 * z[0][..., None]) + np.array([.10, .07, .10]) * .93 * z[0][..., None]; im = im * (1 - .5 * z[1][..., None]) + np.array([.85, .70, .62]) * .5 * z[1][..., None]
    f.img = im.astype(np.float32); return f


def folds(f, s=2.2, p=26., eps=.52):
    """Dark lines drawn from the picture itself (creases, hair, jaw), 0-1."""
    g = f.img.mean(-1) * f.a + .75 * (1 - f.a); g = np.log(g + .06); d = blur(g, s) - blur(g, s * 2.4); return np.clip(-d * p * .16 - eps * .4, 0, 1) * f.a


def borders(f, r=1):
    """Where one kind meets another, or the figure ends."""
    k = np.where(f.a > .5, f.kind, 0).astype(np.uint8); return (cv2.dilate(k, np.ones((2 * r + 1,) * 2, np.uint8)) != cv2.erode(k, np.ones((2 * r + 1,) * 2, np.uint8))).astype(np.float32)


def look(f, x, y, img):
    h, w = f.a.shape; return img[np.clip(y.astype(int), 0, h - 1), np.clip(x.astype(int), 0, w - 1)]


def filled(f, s=6):
    """The picture with its own colours carried past the edge, so a stroke there never samples the dark outside."""
    A = f.a[..., None]; q = blur(f.a, s) + 1e-3; b = blur(f.img * A, s) / q[..., None]; return f.img * A + b * (1 - A)


def rich(c, sat=1.3, gain=1.): g = c.mean(-1, keepdims=True); return np.clip((g + (c - g) * sat) * gain, 0, 1)


def oval(f, grow=1.):
    """The face from brow to chin as a mask, 0-1 (nothing where no face was seen)."""
    m = np.zeros(f.a.shape, np.uint8)
    if f.face is not None: p = f.face[OVAL]; c = p.mean(0); cv2.fillPoly(m, [(c + (p - c) * grow).astype(np.int32)], 1)
    return m


def flow(f, P, turn=0.):
    """Which way a mark lies: along the body's edge where there is one near, down the limb elsewhere."""
    m = blur((f.a > .5).astype(np.float32), 16) + (blur(oval(f), 10) if len(f.M) > 1 else 0) + .35 * blur((f.kind % 2).astype(np.float32), 9); gx, gy = cv2.Sobel(m, cv2.CV_32F, 1, 0), cv2.Sobel(m, cv2.CV_32F, 0, 1); x, y = P[:, 0], P[:, 1]; a, b = look(f, x, y, gx), look(f, x, y, gy); g = np.hypot(a, b); k = np.clip(g * 14, 0, 1)
    t = np.arctan2(b, a) + math.pi / 2; q = P[:, 2] + turn; c, s = np.cos(2 * t) * k + np.cos(2 * q) * (1 - k), np.sin(2 * t) * k + np.sin(2 * q) * (1 - k); return np.arctan2(s, c) / 2


# ---------------------------------------------------------------- thick oil paint
def oil(f, sat=1.45, warm=(1.06, 1., .93), light=(-.55, -.75, .55), big=1., field=None, tight=False):
    h, w = f.a.shape; src = filled(f); soft = blur(src, 5); fine = blur(src, 1.4); rgb = np.ascontiguousarray(blur(src, 9) * .8).astype(np.float32); H = np.zeros((h, w), np.float32); cov = np.zeros((h, w), np.float32); reg = np.where(f.a > .5, f.kind, 0).astype(np.int32)
    if len(f.M) > 1: ov = oval(f); reg = np.where((ov > 0) & (reg == SKIN), 20, reg).astype(np.int32)
    face = len(f.M) > 1; seq = [(24, None, 46, 15, soft, 0), (15, 9 if face else None, 27, 8.5, soft, 1)] + ([(11, 5.6, 17, 4.6, fine, 2)] if face else [(13, None, 24, 6, fine, 2)])
    for gap, fn, hl, hw, im, salt in seq:
        P = f.points(gap * big, fn, salt)
        if salt == 2:
            det = np.abs(blur(src.mean(-1), 2) - blur(src.mean(-1), 9)); P = P[(look(f, P[:, 0], P[:, 1], det) > .018) | (look(f, P[:, 0], P[:, 1], f.fine) > .5)]
        if tight: P = P[look(f, P[:, 0], P[:, 1], reg) > 0]
        if not len(P): continue
        r = P[:, 4:8]; c = look(f, P[:, 0], P[:, 1], im); c = rich(c, sat) * warm; c = c * (1 + .22 * (r[:, 2:3] - .5)) + (r[:, [0, 1, 3]] - .5) * .055; g = c.mean(-1, keepdims=True); c = np.clip((c - .42) * 1.16 + .44, .015, 1); c[:, 2] += .05 * (g[:, 0] < .25); c[:, 0] += .03 * (g[:, 0] > .6)
        a = (flow(f, P) if field is None else look(f, P[:, 0], P[:, 1], field)) + (r[:, 0] - .5) * (.5 if salt else .8); q = P[:, 3] * big * (1.25 if face else 1); fc = look(f, P[:, 0], P[:, 1], f.fine)
        S = np.column_stack([P[:, 0], P[:, 1], a, hl * q * (.8 + .4 * r[:, 3]), hw * q * (.8 + .4 * r[:, 1]), r[:, 2], (r[:, 1] - .5) * .5 * (1 - .7 * fc)]).astype(np.float32); o = np.argsort(r[:, 3]); strokes(rgb, H, cov, S[o], c[o].astype(np.float32), reg, np.where((fc[o] > .4) | np.isin(look(f, P[o, 0], P[o, 1], reg), [SKIN, 20]), look(f, P[o, 0], P[o, 1], reg), look(f, P[o, 0], P[o, 1], (reg > 0).astype(np.int32) * reg) if tight else -1).astype(np.int32), 0)
    if face: fine_ = np.maximum(f.fine, blur(oval(f, 1.12), 7)); k = (.5 * fine_)[..., None]; q = np.clip((rich(blur(src, 1.1), 1.25) - .42) * 1.12 + .44, 0, 1) * warm; rgb = rgb * (1 - k) + q * k; H *= 1 - .5 * fine_; ink = face_ink(f, .62) * .35; rgb = rgb * (1 - ink[..., None]) + np.array([.16, .07, .08]) * ink[..., None]
    d, s = lamp(blur(H, .7), light, 1.15); k = .52 + .75 * d; out = rgb * k[..., None] + .34 * (s ** 26)[..., None] * [1, .96, .86]
    A = np.clip(np.maximum(cov * ss(.0, .06, blur(f.a, 5)) * (blur(f.a, 5) > .2), f.a * .98), 0, 1); return np.clip(out, 0, 1), blur(A.astype(np.float32), .8)


# ---------------------------------------------------------------- thread on cloth
FLOSS = np.array([[.98, .86, .72], [.93, .70, .55], [.80, .50, .38], [.55, .29, .22], [.95, .93, .86], [.80, .77, .70], [.58, .56, .54], [.36, .35, .38], [.16, .16, .22], [.70, .18, .20], [.50, .10, .15], [.30, .07, .12], [.86, .58, .26], [.66, .40, .16], [.42, .24, .12], [.24, .14, .10], [.13, .30, .52], [.20, .52, .62], [.35, .60, .40], [.16, .36, .28], [.98, .78, .25], [.93, .46, .36], [.55, .35, .60], [.96, .62, .68]], np.float32)
def floss(c, k=.55):
    d = ((c[:, None] - FLOSS[None]) ** 2).sum(-1); return c * (1 - k) + FLOSS[d.argmin(1)] * k


def thread(f, sat=1.4, light=(-.6, -.6, .5), k=.45, gap=(8.5, 5.2), field=None, long=1.):
    h, w = f.a.shape; src = filled(f, 4); soft = blur(src, 1.8); rgb = np.ascontiguousarray(blur(src, 8) * .5).astype(np.float32); H = np.zeros((h, w), np.float32); cov = np.zeros((h, w), np.float32); reg = np.where(f.a > .5, f.kind, 0).astype(np.int32); face = len(f.M) > 1
    for salt in ((2, 0, 1) if face else (0, 1)):
        P = f.carpet(gap[0]) if salt == 2 else f.points(gap[0] * (1.15 if salt == 0 else 1), gap[1] if face else None, salt)
        if not face: P = P[look(f, P[:, 0], P[:, 1], reg) > 0]                        # a letter's stitches stay on the letter
        r = P[:, 4:8]; kd = look(f, P[:, 0], P[:, 1], reg); c = floss(rich(look(f, P[:, 0], P[:, 1], soft), sat, 1.08), k) * (.90 + .2 * r[:, 2:3])
        tilt = np.select([kd == HAIR, kd == TOP, kd == JACKET, kd == LEGS, kd == SKIN], [.5, 1.05, .75, .35, 1.25], .6) if face else 0; base = P[:, 2] + tilt if field is None else look(f, P[:, 0], P[:, 1], field); a = np.where(kd == HAIR, flow(f, P) + np.sin(P[:, 0] * .05) * .5, base) if face else base; a = a + (r[:, 0] - .5) * .22; fc = look(f, P[:, 0], P[:, 1], f.fine)
        S = np.column_stack([P[:, 0], P[:, 1], a, np.where(fc > .5, 7.5, 17 * long) * (.8 + .5 * r[:, 3]), np.where(fc > .5, 2.0, 3.0), r[:, 2], np.zeros(len(P))]).astype(np.float32); o = np.argsort(r[:, 1]); strokes(rgb, H, cov, S[o], c[o].astype(np.float32), reg, kd[o].astype(np.int32), 1)
    if face:                                                                     # the face's lines and the seams in dark thread
        L = []; u = f.hr / 45.
        if f.face is not None:
            for n, ix in LINES.items():
                if FACE_W[n] < .25 or (getattr(f, 'shades', False) and n[:3] in ('lid', 'low', 'bro')): continue
                p = smooth_line(line_of(f.face, ix), 5); L += [(*((a + b) / 2), math.atan2(*(b - a)[::-1]), np.linalg.norm(b - a) * .5 + 2.2, 2.3 * u ** .5 * (.35 + .65 * FACE_W[n]), i * .37 % 1, 0) for i, (a, b) in enumerate(zip(p, p[1:]))]
        if L: L = np.array(L, np.float32); strokes(rgb, H, cov, L, np.tile(np.array([[.17, .09, .10]], np.float32), (len(L), 1)), reg, np.full(len(L), -1, np.int32), 1)
        i = face_ink(f, .8, ['iris', 'mouth']); rgb = rgb * (1 - i[..., None]) + np.array([.12, .07, .08]) * i[..., None]
    d, s = lamp(H, light, .75); out = rgb * (.42 + .86 * d)[..., None] + (.20 * s ** 14)[..., None] * (rgb * .6 + .4); A = blur(np.maximum(cov, f.a), .7)
    return np.clip(out, 0, 1), A


# ---------------------------------------------------------------- leaded glass
def glass(f, sat=1.35, gap=62, fine=34, lead=3.6, glow=1.25, jewel=None):
    h, w = f.a.shape; src = blur(filled(f), 7); face = len(f.M) > 1; P = f.points(gap, fine if face else None, 3); kd = look(f, P[:, 0], P[:, 1], f.kind).astype(np.int32); r = P[:, 4:8]; m = f.a > .5
    X = None; idx, e = cells(X, X, X, P[:, 0], P[:, 1], np.ones(len(P), np.float32) if not face else np.where(P[:, 3] < 1, 2.2, 1.).astype(np.float32), kd, f.kind.astype(np.int32), f.a, int(gap)); c = rich(look(f, P[:, 0], P[:, 1], src), sat, 1.1)
    if jewel: 
        for z, v in jewel.items(): q = kd == z; l = c[q].mean(-1, keepdims=True); c[q] = np.array(v) * (.45 + 1.1 * l)
    if face: q = kd == SKIN; l = np.clip(c[q].mean(-1, keepdims=True), 0, 1); c[q] = np.array([1.0, .74, .47]) * (.34 + .52 * l); q = kd == WOOL; c[q] = np.array([1., .90, .66]) * (.45 + .35 * np.clip(c[q].mean(-1, keepdims=True), 0, 1)); q = kd == HAIR; c[q] = rich(c[q], 1.5, 1.2) * [1.05, .8, .62]
    c = c * (.78 + .44 * r[:, 2:3]) + (r[:, [0, 1, 3]] - .5) * .10; c = np.clip(c, .02, 1.1); c = c * (1 - .22 * np.clip(c.mean(-1, keepdims=True) - .55, 0, 1) / .45); pane = np.where((idx >= 0)[..., None], c[np.maximum(idx, 0)], src)
    n = noise(h, w, 46, 3, .6); streak = noise(h, w, 13, 4, .35); pane = pane * (glow * (.80 + .34 * n + .12 * streak))[..., None]
    lum = src.mean(-1); hi = blur(f.img.mean(-1), 1.5) - blur(f.img.mean(-1), 24); shade = np.clip(1 + hi * (4.2 if face else 2.), .34, 1.5); pane = pane * (shade * (1 - .0 * lum))[..., None]      # what the glass painter brushed on: shadow in brown enamel
    fc = f.fine if face else np.zeros((h, w), np.float32); sk = (f.kind == SKIN) if face else np.zeros((h, w), bool); wd = np.where(fc > .4, lead * .55, lead); ln = ss(wd + 1.2, wd - .8, e); kk = np.where(m, f.kind, 0).astype(np.uint8); b = (cv2.morphologyEx(cv2.medianBlur(kk, 9), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0); db = cv2.distanceTransform((~b).astype(np.uint8), cv2.DIST_L2, 5); ln = np.maximum(ln, ss(lead * 1.25 + 1, lead * 1.25 - 1, db))
    if face:
        ln = ln * np.where(fc > .4, np.where(sk, .55 + .45 * (db < lead * 2), 1), 1); ink = np.maximum(face_ink(f, 1.), folds(f, 2.2, 26) * .75); pane = pane * (1 - .9 * ink[..., None]) + np.array([.14, .05, .02]) * .9 * ink[..., None]
    d, s = lamp(blur(ln, 1.6) * 5, (-.4, -.8, .5), 1.); L = np.array([.075, .075, .09]) * (.5 + 1.2 * d)[..., None] + (.5 * s ** 18)[..., None] * [.5, .6, .75]
    out = pane * (1 - ln[..., None]) + L * ln[..., None]; A = np.clip(blur(f.a, 1) * 1.0 + ss(lead * 2, lead, db), 0, 1); return np.clip(out, 0, 1.35), A.astype(np.float32)


# ---------------------------------------------------------------- plasticine
def clay(f, sat=1.5, light=(-.55, -.7, .6), puff=30, lift=1.):
    h, w = f.a.shape; face = len(f.M) > 1; src = filled(f); q = src
    small = cv2.resize(q, (w // 3, h // 3), interpolation=cv2.INTER_AREA).astype(np.float32)
    for _ in range(3): small = cv2.bilateralFilter(small, 9, .10, 7)
    c = cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC); c = rich(c, sat, 1.12); m = f.a > .5; H = np.zeros((h, w), np.float32)
    for z in np.unique(f.kind[m]):
        g = blur(((f.kind == z) & m).astype(np.float32), 3); H = np.maximum(H, pillow(g > .5, puff if z != SKIN or not face else puff * 1.1) * lift)
    H = blur(H, 4); lum = src.mean(-1); rel = (blur(lum, 2.2) - blur(lum, 20)); H = H + rel * (56 if face else 16) * (1 - .35 * f.fine)
    if face:                                                                       # flat colour a lump at a time: the light is all from the modelling
        for z, k in ((SKIN, .55), (HAIR, .5), (CAP, .7), (TOP, .75), (JACKET, .7), (LEGS, .7), (WOOL, .7)):
            t = (f.kind == z) & m
            if t.sum() > 50: mc = np.median(c[t], 0); kk = blur(t.astype(np.float32), 2)[..., None] * k; c = c * (1 - kk) + mc * kk
        hair = ((f.kind == HAIR) & m).astype(np.float32); P = f.points(24, 13, 5); P = P[look(f, P[:, 0], P[:, 1], f.kind) == HAIR]
        if len(P):
            n = 15; t = np.linspace(-1, 1, n); rg = np.zeros((h, w), np.float32); r = P[:, 4:8]; a = flow(f, P) + (r[:, 0] - .5); curly = f.seed == 9; hl = f.hr * (.2 if curly else .42) * (.8 + .5 * r[:, 3]); a = a if curly else flow(f, P) + (r[:, 0] - .5) * .25; g3 = np.zeros((h, w, 3), np.float32); S = np.column_stack([P[:, 0], P[:, 1], a, hl, f.hr * .055 * (1 + .4 * r[:, 1]), r[:, 2], (r[:, 1] - .5) * (1.4 if curly else .35)]).astype(np.float32); cv_ = np.zeros((h, w), np.float32); strokes(g3, rg, cv_, S, np.ones((len(P), 3), np.float32), f.kind.astype(np.int32), np.full(len(P), HAIR, np.int32), 1); H = H + blur(rg, 1.5) * 1.5 * blur(hair, 3)   # curls rolled between the fingers
        i = face_ink(f, .95); H = H - blur(i, 1.6) * 7; dk = np.maximum(i * .85, 0)
    # thumb marks, pinned: a few whorls a hand's width apart, and small dents
    P = f.points(120, None, 7); T = np.zeros((h, w), np.float32)
    for x, y, a, _, r0, r1, r2, r3, _ in P:
        R = 24 + 14 * r0; x0, y0 = int(x - R), int(y - R); 
        if x0 < 0 or y0 < 0 or x0 + 2 * R + 1 >= w or y0 + 2 * R + 1 >= h: continue
        yy, xx = np.mgrid[0:int(2 * R), 0:int(2 * R)].astype(np.float32); u, v = xx - R, yy - R; cc, ss_ = math.cos(a + r1 * 3), math.sin(a + r1 * 3); u, v = u * cc + v * ss_, -u * ss_ + v * cc; d = np.hypot(u, v * 1.35 + 5 * np.sin(u * .07)); T[y0:y0 + int(2 * R), x0:x0 + int(2 * R)] += np.clip(1 - np.hypot(u, v * 1.2) / R, 0, 1) ** .8 * (np.sin(d * 1.25) * .55 - .9)
    H = H + T * (1 - .8 * f.fine) + (noise(h, w, 9, 11) - .5) * 1.2 + (noise(h, w, 34, 12) - .5) * 5
    d, s = lamp(blur(H, 1.), light, .62); ao = np.clip(1 + (H - blur(H, 14)) * .022, .55, 1.12); out = c * (.36 + .80 * d[..., None] ** np.array([.85, 1., 1.08])) * ao[..., None] + (.17 * s ** 12 + .12 * s ** 60)[..., None]
    if face: out = out * (1 - .78 * dk[..., None]) + np.array([.16, .07, .06]) * .78 * dk[..., None]
    A = np.clip((blur(blur(f.a, 5), 1) - .38) * 5, 0, 1); return np.clip(out, 0, 1), A.astype(np.float32)


# ---------------------------------------------------------------- cut paper
def paper(f, sat=1.55, steps=4, light=1., pal=None):
    h, w = f.a.shape; face = len(f.M) > 1; src = rich(filled(f), sat, 1.0 if face else 1.05); lum = blur(src.mean(-1), 6.) * (1 - f.fine) + blur(src.mean(-1), 4.6) * f.fine; out = np.zeros((h, w, 3), np.float32); m = f.a > .5; grain = .955 + .06 * noise(h, w, 2.2, 21) + .035 * noise(h, w, 5, 22, 3)
    kinds = [z for z in (LEGS, TOP, WOOL, JACKET, HAIR, SKIN, CAP) if ((f.kind == z) & m).sum() > 60] if face else [z for z in np.unique(f.kind[m])]; done = np.zeros((h, w), np.float32)
    def sheet(mask, col, sh, off):
        nonlocal out, done
        a = np.clip((mask - .5) * 3.2 + .5, 0, 1); s = cv2.warpAffine(blur(a, sh), np.float32([[1, 0, off], [0, 1, off * 1.3]]), (w, h)); out = out * (1 - .55 * light * (s * (1 - a) * np.clip(done * 1.2, 0, 1))[..., None]); e = np.clip(a - cv2.warpAffine(a, np.float32([[1, 0, 2.0], [0, 1, 2.6]]), (w, h)), 0, 1); t = col * grain[..., None] + .05 * e[..., None]; out = out * (1 - a[..., None]) + t * a[..., None]; done = np.maximum(done, a)
    for z in kinds:
        k = ((f.kind == z) & m).astype(np.float32); body = blur(k, 3.0); t = k > 0; v = lum[t]; C = src[t]; n = steps - (face and z == SKIN); qs = np.quantile(v, np.linspace(.04, .96, n + 1)); base = C[v <= qs[1]].mean(0); sheet(body, np.clip((base * .55 + C.mean(0) * .45 if face and z == SKIN else base) * .92, 0, 1), 7, 7)
        for j in range(1, n):
            if qs[j + 1] - qs[0] < (.05 if face else .012): continue
            sel = v >= qs[j]; col = C[sel].mean(0) if sel.any() else base; wd = max(.012, (qs[-1] - qs[0]) * .10); lv = ss(qs[j] - wd, qs[j] + wd, lum) * ss(.35, .75, body); lv = blur(lv.astype(np.float32), 2.6 if not face or z != SKIN else 1.7); sheet(lv, np.clip((col * .62 + C.mean(0) * .38 if face and z == SKIN else col) * (1 + .05 * j), 0, 1), 4.2, 2.2)
    if face: k = (.5 * f.fine * (f.kind == SKIN))[..., None]; out = out * (1 - k) + np.clip(blur(src, 1.3) * 1.04, 0, 1) * grain[..., None] * k; i = blur(face_ink(f, .85), .8) * .8; sheet(np.clip(i * 1.25, 0, 1), np.array([.26, .13, .13]), 2, 1.5)
    A = np.clip((blur(f.a, 3) - .5) * 3.2 + .5, 0, 1); return np.clip(out, 0, 1), A.astype(np.float32)


# ---------------------------------------------------------------- neon
def hips(f, z):
    """No tube round a hand that hangs in front of the trousers: 0 there, 1 elsewhere."""
    if z not in (SKIN, LEGS): return 1.
    h, w = f.a.shape; c = f.joints[23:25].mean(0); Y, X = np.mgrid[0:h, 0:w].astype(np.float32); in_ = blur(f.a, 14) > .93; return 1 - in_ * ss(.85, .7, np.hypot(X - c[0], Y - c[1] - .1 * f.size) / f.size)


TUBE = {SKIN: (1., .55, .30), HAIR: (1., .22, .62), CAP: (.25, .55, 1.), TOP: (.20, .95, 1.), JACKET: (.62, .35, 1.), WOOL: (1., .86, .45), LEGS: (.35, 1., .55)}
def neon(f, tube=TUBE, wide=4.2, body=.46, cols=None):
    """Glass tubes along the figure's own lines, and the figure dimly lit by them. Its light is what the third thing back is for."""
    h, w = f.a.shape; face = len(f.M) > 1; m = f.a > .5; col = np.zeros((h, w, 3), np.float32); core = np.zeros((h, w), np.float32); glow = np.zeros((h, w, 3), np.float32); lum = blur(filled(f).mean(-1), 1.5); lum = np.clip((lum - .10) * 1.5, 0, 1); lum = lum ** 1.5 + .25 * np.clip(blur(f.img.mean(-1), 1.2) - blur(f.img.mean(-1), 16), -.3, .3) * 3; lum = np.clip(lum, .01, 1)
    for z in np.unique(f.kind[m]):
        g = blur(((f.kind == z) & m).astype(np.float32), 5) - .5; e = np.abs(g) / (np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(g, cv2.CV_32F, 0, 1, scale=.125)) + .004); inside = g > -.35; t = ss(wide + 1, wide - 1, np.abs(e - wide * 1.5)) * (g > 0) * inside; c = np.array(cols[z] if cols else tube.get(z, (1, .4, .5)), np.float32); core = np.maximum(core, t); t = t * (1 - .8 * blur((f.fine > .45).astype(np.float32), 6) * (blur(f.a, 14) > .93)) if face else t; t = t * hips(f, z) if face else t; glow += t[..., None] * c; col += blur((g > 0).astype(np.float32), 2)[..., None] * c
    if face:
        i = face_ink(f, .9); q = folds(f, 2.6, 26, .6) * .55 * (1 - i); hc = np.array(tube[HAIR], np.float32); glow += (q * (f.kind == HAIR))[..., None] * hc; core = np.maximum(core, q * (f.kind == HAIR) * .5)
    glow = np.clip(glow, 0, 1); halo = np.zeros((h, w, 3), np.float32); small = cv2.resize(glow, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    for s, k in ((2.5, 1.0), (8, 1.5), (26, 1.7)): halo += cv2.resize(blur(small, s), (w, h)) * k
    for z in np.unique(f.kind[m]) if face else ():                                # every cloth as bright as the next: black leather reads too
        t = (f.kind == z) & m; k = blur(t.astype(np.float32), 2); lum = lum * (1 - k) + np.clip(lum * (.30 / max(.04, float(np.median(lum[t])))), 0, 1) * k
    hue = col / np.maximum(col.max(-1, keepdims=True), .5); sk = blur((f.kind == SKIN).astype(np.float32), 3)[..., None] * face; hue = hue * (1 - .5 * sk) + np.array([1., .70, .56]) * .5 * sk; dim = lum[..., None] * (hue * .7 + np.array([.22, .16, .34])) * f.a[..., None]
    if face:                                                                      # two signs, one each side, wrap round them
        hh = blur(pillow(f.a, 90), 8) + (blur(f.img.mean(-1), 2) - blur(f.img.mean(-1), 18)) * 40; l, _ = lamp(hh, (-1, -.35, .15), .9); q, _ = lamp(hh, (1, -.2, .15), .9); base = .35 + 1.5 * lum[..., None]; dim = dim * 1.15 + base * f.a[..., None] * (np.clip(l - .2, 0, 1)[..., None] ** 1.4 * np.array(tube[HAIR]) * .55 + np.clip(q - .2, 0, 1)[..., None] ** 1.4 * np.array(tube[TOP]) * .50)
        k = 1.35 * blur((f.kind == SKIN).astype(np.float32), 3)[..., None]; dim = dim * (1 + .55 * k) * (1 - .82 * i[..., None])
    out = dim * (body / .46) * (1 + halo * .4) + halo * .34 + glow * .95 + (core ** 2)[..., None] * .55
    A = np.clip(np.maximum(f.a, core), 0, 1); return np.clip(out, 0, 1.6), A.astype(np.float32), halo


# ---------------------------------------------------------------- a woodblock print
INKS = {SKIN: ((.97, .85, .70), (.90, .66, .50)), HAIR: ((.20, .17, .22), (.10, .10, .17)), CAP: ((.17, .29, .50), (.11, .17, .32)), TOP: ((.80, .27, .20), (.56, .15, .15)), JACKET: ((.23, .38, .56), (.12, .19, .34)), WOOL: ((.98, .93, .80), (.88, .76, .56)), LEGS: ((.89, .70, .40), (.70, .47, .25))}
def box(t, pad):
    """The part of the page a mask lies in, a little wider."""
    ys, xs = np.nonzero(t.any(1))[0], np.nonzero(t.any(0))[0]; h, w = t.shape; return slice(max(0, ys[0] - pad), min(h, ys[-1] + pad + 1)), slice(max(0, xs[0] - pad), min(w, xs[-1] + pad + 1))


def wood(f, inks=INKS, key=(.10, .11, .19), reg=(2.5, 1.8), paper_=(.955, .905, .79), line=3.0):
    h, w = f.a.shape; face = len(f.M) > 1; m = f.a > .5; src = filled(f); lum = blur(src.mean(-1), 3); src = rich(blur(src, 1.2), 1.1); g = noise(h, w, 3.2, 31, 26) * .55 + noise(h, w, 9, 32, 30) * .45; fibre = .97 + .05 * noise(h, w, 2, 33); out = np.ones((h, w, 3), np.float32) * np.array(paper_, np.float32); e = np.zeros((h, w), np.float32); wd = line * (.55 + .8 * noise(h, w, 60, 35))
    for i, z in enumerate(np.unique(f.kind[m])):
        T = (f.kind == z) & m; B = box(T, 26); t = T[B]; hh, ww = t.shape; k0 = blur(t.astype(np.float32), 2.6); k = np.clip((k0 - .5) * 3 + .5, 0, 1); k = cv2.warpAffine(k, np.float32([[1, 0, reg[0] * (-1) ** i], [0, 1, reg[1] * (-1) ** (i // 2)]]), (ww, hh))[..., None]; l = lum[B]; gg = g[B][..., None]
        if face:
            hi, lo = (np.array(c, np.float32) for c in inks[z]); q = np.quantile(l[t], .34); s1 = blur((l < q).astype(np.float32), 2.2)[..., None] * .75; col = hi * (1 - s1) + lo * s1; v = np.linspace(0, 1, hh, dtype=np.float32)[:, None, None]; bok = ss(.45, 1.0, v) * (.55 if z in (TOP, JACKET, LEGS) else 0); col = col * (1 - bok) + lo * bok
        else: col = src[B]
        col = col * (1 - .10 * gg) + np.array(paper_, np.float32) * .16 * np.clip(gg * 2 - 1.05, 0, 1); out[B] = out[B] * (1 - k) + col * k
        z_ = blur(t.astype(np.float32), 3.0) - .5; d = np.abs(z_) / (np.hypot(cv2.Sobel(z_, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(z_, cv2.CV_32F, 0, 1, scale=.125)) + .006); e[B] = np.maximum(e[B], ss(wd[B] * .5 + .8, wd[B] * .5 - .6, d))
    if face: e = np.maximum(e, face_ink(f, .95)); q = folds(f, 3.0, 40, .42); e = np.maximum(e, ss(.16, .42, q) * .95)
    out = out * (1 - e[..., None]) + np.array(key, np.float32) * e[..., None]; out *= fibre[..., None]; A = np.maximum(np.clip((blur(f.a, 2.6) - .5) * 3 + .5, 0, 1), e); return np.clip(out, 0, 1), A.astype(np.float32)


PAINT = dict(oil=oil, thread=thread, glass=glass, clay=clay, paper=paper, neon=neon, wood=wood)
