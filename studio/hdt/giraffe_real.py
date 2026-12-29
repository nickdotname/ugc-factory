"""A giraffe with a giraffe's proportions, in metres, faces +x: 2.85 at the withers, 4.5 to the horns. Sculpted from bones and muscles, short fur, a coat that can be painted in,
and what is inside. The built meshes are kept beside this file (real/*.npz); delete them to sculpt again."""
import sys
from cast import *
from hen_set import merge
from giraffe_cast import tube, curve
HERE = os.path.dirname(os.path.abspath(__file__)); STORE = os.path.join(HERE, 'real')
J_ = lambda *a: V(*a)
# ---------- the skeleton, at rest
NB, NH = J_(.66, 0, 2.38), J_(1.44, 0, 3.98)                                     # the neck: root and first joint of the skull
LEG = {}
for y in (-1, 1):
    LEG['f%d' % y] = [J_(.40, y * .20, 2.02), J_(.36, y * .225, 1.70), J_(.43, y * .20, .93), J_(.415, y * .195, .215), J_(.455, y * .195, .0)]
    LEG['h%d' % y] = [J_(-.80, y * .15, 2.02), J_(-.60, y * .235, 1.55), J_(-.985, y * .185, .93), J_(-.90, y * .18, .215), J_(-.86, y * .18, .0)]
TAIL = [J_(-1.13, 0, 2.22), J_(-1.24, 0, 1.95), J_(-1.27, 0, 1.55), J_(-1.27, 0, 1.18)]
def neck_c(u):
    """The neck's middle line: a slight bow."""
    u = np.asarray(u, float)[..., None]; n = V(-.90, 0, .44); return NB + (NH - NB) * u + n * .055 * np.sin(math.pi * u) - n * .03 * np.sin(2 * math.pi * u)


def lens(a, b, r, w, belly=.45, flat=None):
    """A muscle: from a to b, thickest at `belly`, w wide against r thick; flat: the thin direction."""
    a, b = np.asarray(a, 'f4'), np.asarray(b, 'f4'); L = np.linalg.norm(b - a); d = (b - a) / L; f = np.asarray(flat if flat is not None else (0, 1, 0), 'f4'); f = f - d * (f @ d); f /= np.linalg.norm(f); s = np.cross(d, f)
    def g(P): q = P - a; t = q @ d / L; x, y = q @ f, q @ s; tt = np.clip(t, 0, 1); pr = np.clip(np.sin(np.pi * tt ** (math.log(.5) / math.log(belly))), 0, 1) ** .8; R_ = r * pr + 1e-3; dd = np.hypot(x, y * r / w) - R_; over = np.maximum(np.abs(t - .5) - .5, 0) * L; return np.where(over > 0, np.hypot(np.maximum(dd, 0), over), dd * .8)
    return g


def body_parts():
    K = (1, 1, 1); P = [(ell((.34, 0, 2.02), (.52, .315, .52)), K, 0), (ell((-.28, 0, 2.00), (.62, .355, .44)), K, .16), (ell((-.82, 0, 2.02), (.38, .27, .36)), K, .16), (ell((.14, 0, 2.47), (.56, .125, .235), R('y', -.24)), K, .20), (ell((-.46, 0, 2.27), (.62, .17, .16), R('y', -.20)), K, .16), (ell((.60, 0, 1.90), (.24, .19, .36), R('y', -.20)), K, .14)]
    # the neck: deep at the root, narrow from side to side, the windpipe in front
    us = np.linspace(-.06, 1., 9)
    for i, u in enumerate(us[:-1]):
        a, b = neck_c(u), neck_c(us[i + 1]); m = (a + b) / 2; uu = (u + us[i + 1]) / 2; d = (b - a) / np.linalg.norm(b - a); fr = frame((0, 0, 0), d, (-1, 0, 0)); dep, wid = np.interp(uu, [0, .12, .3, .55, .8, 1], [.36, .295, .215, .168, .142, .135]), np.interp(uu, [0, .12, .3, .55, .8, 1], [.17, .150, .122, .100, .090, .088]); P.append((ell(m, (np.linalg.norm(b - a) * .95, wid, dep), fr), K, .06 if i > 2 else .13))
    P.append((chain([neck_c(u) + V(.90, 0, -.44) * w for u, w in ((.10, .26), (.35, .155), (.65, .115), (.93, .095))], [.05, .042, .036, .034]), K, .05)); P.append((chain([neck_c(u) + V(-.90, 0, .44) * w for u, w in ((.0, .33), (.2, .215), (.5, .145), (.9, .11))], [.055, .04, .034, .03]), K, .05))
    for y in (-1, 1):
        f, h = LEG['f%d' % y], LEG['h%d' % y]; o = V(0, y, 0)
        P += [(lens((.22, y * .10, 2.62), (.46, y * .20, 1.86), .085, .17, .5, o), K, .08), (lens((.52, y * .15, 2.10), f[1] + V(.02, -y * .01, -.05), .115, .15, .42, o), K, .07), (lens((.10, y * .20, 2.12), f[1] + V(-.04, 0, -.02), .085, .16, .55, o), K, .07), (ell(f[1] + V(-.045, 0, .0), (.075, .070, .085)), K, .05), (ell((.62, y * .12, 1.96), (.13, .12, .24)), K, .08)]
        P += [(chain([f[1], f[1] + (f[2] - f[1]) * .30, f[1] + (f[2] - f[1]) * .68, f[2] + V(0, 0, .05)], [.104, .095, .068, .062]), K, .06), (lens(f[1] + V(.05, y * .02, .02), f[2] + V(.02, y * .008, .10), .045, .05, .35, o), K, .04), (lens(f[1] + V(-.05, y * .01, .0), f[2] + V(-.035, 0, .12), .045, .05, .32, o), K, .04), (ell(f[2] + V(.008, 0, .0), (.066, .064, .088)), K, .035), (ell(f[2] + V(-.045, 0, -.015), (.035, .040, .055)), K, .03)]
        P += [(chain([f[2], f[2] + (f[3] - f[2]) * .25, f[3] + V(0, 0, .10)], [.056, .043, .041]), K, .035), (chain([f[2] + V(-.050, 0, -.06), (f[2] + f[3]) / 2 + V(-.060, 0, 0), f[3] + V(-.052, 0, .07)], [.019, .0165, .021]), K, .010), (chain([f[2] + V(.030, y * .012, -.05), f[3] + V(.030, y * .006, .06)], [.014, .012]), K, .012), (ell(f[2] + V(.040, y * .012, .012), (.030, .036, .044)), K, .015), (ell(f[2] + V(.002, y * .046, .03), (.032, .018, .036)), K, .012), (ell(f[3] + V(-.046, 0, -.018), (.026, .030, .026)), K, .012), (ell(f[3] + V(-.004, 0, .0), (.056, .052, .060)), K, .035), (cap(f[3], f[4] + V(.0, 0, .085), .047, .052), K, .03)]
        P += [(lens((-.98, y * .10, 2.26), h[1] + V(-.04, 0, .0), .145, .25, .48, o), K, .10), (lens((-1.05, y * .12, 2.02), h[1] + (h[2] - h[1]) * .42, .100, .15, .45, o), K, .09), (lens((-.55, y * .17, 2.22), h[1] + V(.03, 0, .02), .085, .17, .5, o), K, .09), (ell(h[1] + V(.02, 0, .0), (.085, .078, .105)), K, .06)]
        P += [(chain([h[1], h[1] + (h[2] - h[1]) * .35, h[1] + (h[2] - h[1]) * .72, h[2] + V(.02, 0, .05)], [.115, .092, .060, .052]), K, .06), (chain([h[1] + (h[2] - h[1]) * .40 + V(-.075, 0, 0), h[2] + V(-.052, 0, .07)], [.034, .020]), K, .025), (ell(h[2] + V(.0, 0, .0), (.062, .054, .086)), K, .035), (ell(h[2] + V(-.045, 0, .045), (.030, .030, .050)), K, .02)]
        P += [(chain([h[2], h[2] + (h[3] - h[2]) * .25, h[3] + V(0, 0, .10)], [.053, .043, .041]), K, .035), (chain([h[2] + V(-.048, 0, -.03), (h[2] + h[3]) / 2 + V(-.060, 0, 0), h[3] + V(-.052, 0, .07)], [.019, .0165, .021]), K, .010), (chain([h[2] + V(.028, y * .012, -.05), h[3] + V(.030, y * .006, .06)], [.014, .012]), K, .012), (ell(h[2] + V(-.062, 0, .062), (.022, .024, .044)), K, .012), (ell(h[2] + V(.002, y * .044, .02), (.034, .016, .036)), K, .012), (ell(h[3] + V(-.046, 0, -.018), (.026, .030, .026)), K, .012), (ell(h[3], (.055, .051, .060)), K, .035), (cap(h[3], h[4] + V(.0, 0, .085), .047, .052), K, .03)]
        for z in (f[4], h[4]): P.append((ell(z + V(.02, 0, .055), (.088, .070, .070)), K, .03))
    for k_ in LEG: z = LEG[k_][4]; P.append((box(z + V(.10, 0, .02), (.10, .0045, .055), .003), K, None))
    P.append((box((0, 0, -.10), (3, 3, .102), .001), K, None)); P.append((ell((.70, 0, 2.02), (.20, .15, .30), R('y', .35)), K, .16)); return P


def head_parts():
    K = (1, 1, 1); a = -.42; d = V(math.cos(a), 0, math.sin(a)); up = V(-d[2], 0, d[0]); at = lambda x, y, z: NH + V(.02, 0, .05) + d * x + V(0, y, 0) + up * z; M = frame((0, 0, 0), d, up)
    P = [(ell(at(.10, 0, .035), (.165, .098, .115), M), K, 0), (ell(at(.0, 0, .0), (.10, .085, .115), M), K, .05), (chain([at(.14, 0, .02), at(.32, 0, -.005), at(.50, 0, -.030)], [.098, .070, .056]), K, .05), (ell(at(.30, 0, .030), (.20, .055, .055), M), K, .05), (ell(at(.115, 0, .125), (.075, .042, .045), M), K, .04),
         (ell(at(.565, 0, -.030), (.085, .066, .058), M), K, .035), (ell(at(.62, 0, -.045), (.052, .056, .046), M), K, .025), (chain([at(.02, 0, -.075), at(.20, 0, -.085), at(.40, 0, -.082), at(.54, 0, -.083)], [.060, .046, .036, .034]), K, .035), (ell(at(.585, 0, -.088), (.050, .044, .026), M), K, .018)]
    for y in (-1, 1): P += [(ell(at(.08, y * .055, -.035), (.10, .040, .085), M), K, .03), (ell(at(.185, y * .072, .055), (.058, .030, .044), M), K, .022), (ell(at(.20, y * .078, .088), (.060, .024, .016), M), K, .014), (chain([at(.24, y * .060, .015), at(.38, y * .048, -.018)], [.022, .014]), K, .025), (ell(at(.505, y * .042, .012), (.045, .022, .020), M), K, .015)]
    for y in (-1, 1): P += [(ell(at(.185, y * .108, .052), (.036, .028, .030), M), K, None), (ell(at(.600, y * .046, -.005), (.020, .016, .0075), M @ R('y', .35)), K, None)]
    P.append((chain([at(.44, .075, -.066), at(.56, .062, -.066), at(.632, .0, -.070), at(.56, -.062, -.066), at(.44, -.075, -.066)], [.0045] * 5), K, None))
    P += [(cap(at(-.18, 0, -.09), at(-.02, 0, -.02), .10, .095), K, .05)]; return P, at, M


def grid_sculpt(parts, lo, hi, h, keep=None): v, f, _ = sculpt(parts, lo, hi, h); return v, f
def built(name, fn):
    p = os.path.join(STORE, name + '.npz')
    if os.path.exists(p): z = np.load(p); return {k: z[k] for k in z.files}
    d = fn(); os.makedirs(STORE, exist_ok=True); np.savez_compressed(p, **{k: np.asarray(v).astype('f4' if np.asarray(v).dtype.kind == 'f' else 'i4') for k, v in d.items()}); return d


CUT = .90                                                                       # where the finer mesh of the head takes over, along the neck
def make_skin():
    HP, at, M = head_parts(); BP = body_parts(); d = (NH - NB) / np.linalg.norm(NH - NB); c = neck_c(CUT); pl = lambda s: (lambda P: s * ((P - c.astype('f4')) @ d.astype('f4')))
    allp = BP[:-2] + [(f, k, (.05 if i == 0 else b)) for i, (f, k, b) in enumerate(HP) if b is not None and i < 3] + BP[-1:]                    # the body with a rough head, cut off
    v, f = grid_sculpt(allp + [BP[-2], (lambda P: pl(-1)(P) + .012, (1, 1, 1), None)], (-1.35, -.50, -.02), (1.75, .50, 4.0), .0125)
    neck = [q for q in BP[6:16]]; hv, hf = grid_sculpt([neck[0][:2] + (0,)] + neck[1:] + [(g, k, b if b is None or i else .05) for i, (g, k, b) in enumerate(HP)] + [(lambda P: pl(1)(P) + .006, (1, 1, 1), None)], (1.12, -.22, 3.55), (2.20, .22, 4.35), .0052)
    q = (hv - c) @ d; hk = q > -.004; bk = ((v - c) @ d) < .010
    def sub(v, f, k): i = np.cumsum(k) - 1; ff = f[k[f].all(1)]; return v[k], i[ff]
    v, f = sub(v, f, bk); hv, hf = sub(hv, hf, hk); return dict(v=np.concatenate([v, hv]), f=np.concatenate([f, hf + len(v)]), nb=len(v))


# ---------- bending: the neck is a curve, each leg three bones, everything else the trunk
def neck_u(P): d = NH - NB; u = ((P - NB) @ d) / (d @ d); near = np.clip((P[:, 0] - (.34 + .5 * np.clip(u, 0, 1))) / .16 + .5, 0, 1); near = np.where(P[:, 2] > 2.62, np.clip((P[:, 0] - (.30 + .75 * np.clip(u - .12, 0, 1))) / .14, 0, 1), near * np.clip((P[:, 2] - 1.95) / .4, 0, 1)); return np.clip((u - .0) / 1., 0, 1) * near
def leg_weights(P):
    """Which leg, and how much each of trunk, shank, cannon, foot has of the point."""
    n = len(P); which = np.zeros(n, int); W = np.zeros((n, 4)); W[:, 0] = 1; keys_ = ['f-1', 'f1', 'h-1', 'h1']; which = (P[:, 0] < -.2).astype(int) * 2 + (P[:, 1] > 0)
    s = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    for i, k in enumerate(keys_):
        q = which == i; j = LEG[k]; z = P[q, 2]; x = P[q, 0]; top = j[1][2]; cx = np.interp(z, [j[2][2], j[1][2]], [j[2][0], j[1][0]]); d = np.hypot(x - cx, np.abs(P[q, 1]) - abs(j[1][1])); a = s((top + .02 - z) / .26) * np.where(z < 1.36, 1, s((.30 - d) / .12)); b = s((j[2][2] + .055 - z) / .11); c = s((j[3][2] + .03 - z) / .06); W[q, 1] = a * (1 - b); W[q, 2] = a * b * (1 - c); W[q, 3] = a * b * c; W[q, 0] = 1 - a
    return which, W


class Rig:
    """pose p: body (4x4 over the rest place), head (4x4 of the skull's joint), feet [4 x (x, y, z)] in the order f-, f+, h-, h+, toe [4 angles], t0/t1 stiffness, leg / neck scales."""
    KEYS = ['f-1', 'f1', 'h-1', 'h1']
    def weigh(s, P): return neck_u(P), *leg_weights(P)
    def warp(s, p, P, w):
        u, wh, W = w; B = p.get('body', np.eye(4)); H = p.get('head', T(NH)); O = ap(B, P); d = NH - NB; Ln = np.linalg.norm(d); k = u > 0
        if k.any():
            h0, h1 = ap(B, NB[None])[0], H[:3, 3]; L = np.linalg.norm(h1 - h0); uu = u[k][:, None]; m0, m1 = B[:3, :3] @ (d / Ln) * L * p.get('t0', 1.1), H[:3, :3] @ (d / Ln) * L * p.get('t1', .9)
            c = (2 * uu ** 3 - 3 * uu ** 2 + 1) * h0 + (uu ** 3 - 2 * uu ** 2 + uu) * m0 + (3 * uu ** 2 - 2 * uu ** 3) * h1 + (uu ** 3 - uu ** 2) * m1; tg = (6 * uu ** 2 - 6 * uu) * h0 + (3 * uu ** 2 - 4 * uu + 1) * m0 + (-6 * uu ** 2 + 6 * uu) * h1 + (3 * uu ** 2 - 2 * uu) * m1; tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9; n = 24; fr = u[k] * n; i0 = np.clip(fr.astype(int), 0, n - 1); fr = (fr - i0)[:, None, None]; tab = np.stack([slerp_s(B[:3, :3], H[:3, :3], i / n) for i in range(n + 1)]); M = tab[i0] * (1 - fr) + tab[i0 + 1] * fr; a = np.einsum('nij,j->ni', M, d / Ln); v = np.cross(a, tg); cc = np.einsum('ni,ni->n', a, tg)[:, None]; off = P[k] - (NB + d * uu); th = 1 + (p.get('neckfat', 1.) - 1) * np.clip(uu * 3, 0, 1) * np.clip((1 - uu) * 4, 0, 1); al = (off @ (d / Ln))[:, None] * (d / Ln); off = al + (off - al) * th; q = np.einsum('nij,nj->ni', M, off); bend_ = np.clip(4 * uu * (1 - uu) * 1.6, 0, 1); r = q * cc + np.cross(v, q) + v * np.einsum('ni,ni->n', v, q)[:, None] / (1 + cc + 1e-6); O[k] = c + q * (1 - bend_) + r * bend_
        past = u > .985; O[past] = ap(H @ T(-NH), P[past]); fl = p.get('leg', 1.)
        for i, key_ in enumerate(s.KEYS):
            q = (wh == i) & (W[:, 0] < 1)
            j = LEG[key_]; ft = np.asarray(p['feet'][i] if 'feet' in p else j[4], float); toe = p.get('toe', [0] * 4)[i]; e = ap(B, j[1][None])[0]; pr = j[3] - j[4]; an = ft + ap(R('y', toe), pr[None])[0]; l1, l2 = np.linalg.norm(j[2] - j[1]) * fl, np.linalg.norm(j[3] - j[2]) * fl; fw = B[:3, :3] @ V(1, 0, 0); kn = ik(e, an, l1, l2, fw * (1 if i < 2 else -1)); s.J = getattr(s, 'J', {}); s.J[key_] = (e, kn, an, ft)
            if not q.any(): continue
            Q = P[q]; Y = B[:3, :3] @ V(0, 1, 0)
            def seg(a, b, A, Bb):
                r0 = np.stack([(b - a) / np.linalg.norm(b - a), V(0, 1, 0), np.cross((b - a) / np.linalg.norm(b - a), V(0, 1, 0))], 1); r0[:, 1] = np.cross(r0[:, 2], r0[:, 0]); r0[:, 1] /= np.linalg.norm(r0[:, 1]); r0[:, 2] = np.cross(r0[:, 0], r0[:, 1]); dd = (Bb - A) / np.linalg.norm(Bb - A); r1 = np.empty((3, 3)); r1[:, 0] = dd; y = Y - dd * (Y @ dd); r1[:, 1] = y / np.linalg.norm(y); r1[:, 2] = np.cross(dd, r1[:, 1]); st = np.diag([np.linalg.norm(Bb - A) / np.linalg.norm(b - a), 1, 1]); return A + (Q - a) @ (r1 @ st @ r0.T).T
            X = O[q] * W[q, :1] + seg(j[1], j[2], e, kn) * W[q, 1:2] + seg(j[2], j[3], kn, an) * W[q, 2:3] + (ft + (Q - j[4]) @ R('y', toe)[:3, :3].T) * W[q, 3:4]; O[q] = X
        return O


# ---------- the coat
def coat(P, seed=11):
    """Reticulated: chestnut blocks with ragged edges, narrow pale lines; smaller up the neck and down the legs; none under the knees, on the belly or the muzzle."""
    r = np.random.default_rng(seed); size = lambda q: np.interp(q[2], [.5, .9, 1.5, 1.9, 2.4, 3.0, 3.8], [.055, .085, .15, .25, .28, .20, .12]); C0 = P[r.choice(len(P), 9000)]; K = []
    for q in C0:
        g = size(q)
        if q[2] < .52: continue
        if all(np.linalg.norm(q - k) > g * r.uniform(.62, 1.25) for k in K): K.append(q)
    K = np.array(K); s = np.array([size(k) for k in K]); from scipy.spatial import cKDTree
    n3 = lambda P, f, a: a * np.stack([np.sin(P[:, 1] * f * 1.3 + P[:, 2] * f + i * 2.1) * np.cos(P[:, 0] * f * .9 + P[:, 2] * f * .7 + i) for i in range(3)], 1); Q = P + n3(P, 7., .030) + n3(P, 23., .014) + n3(P, 61., .006) + n3(P, 140., .0025); D, I = cKDTree(K).query(Q, 3); gap = (D[:, 1] - D[:, 0]); lw = np.interp(P[:, 2], [.9, 2., 3.8], [.028, .026, .018]) * (1 + .45 * np.sin(P[:, 0] * 11 + P[:, 2] * 7) * np.sin(P[:, 2] * 13 + P[:, 1] * 9))
    low = np.clip((P[:, 2] - .55) / .50, 0, 1) ** .7; belly = 1 - np.clip((1.64 - P[:, 2]) / .08, 0, 1) * (np.abs(P[:, 1]) < .24) * (P[:, 0] < .35) * (P[:, 0] > -.75); HP, at, M = None, None, None; dh = V(math.cos(-.42), 0, math.sin(-.42)); x = (P - NH - V(.02, 0, .05)) @ dh; face = 1 - np.clip((x - .10) / .10, 0, 1) * (P[:, 2] > 3.5) * (P[:, 0] > 1.4); tint = r.uniform(.66, 1.22, len(K)); return dict(line=gap - lw, deep=low * belly * face, order=(r.permutation(len(K)) / len(K))[I[:, 0]], tint=tint[I[:, 0]], face=1 - face, x=x)


def flow(P):
    """Which way the hair lies."""
    f = np.tile(V(-1., 0, -.35), (len(P), 1)); n = (neck_u(P) > .05); f[n] = V(-.35, 0, -1.); lg = P[:, 2] < 1.6; f[lg] = V(-.12, 0, -1.); hd = (P[:, 2] > 3.6) & (P[:, 0] > 1.42); f[hd] = V(-.8, 0, .45); return f


class RealGiraffe(Body, Rig):
    def __init__(s, hair=260000, seed=11):
        super().__init__(); z = built('skin', make_skin); v, f = z['v'].astype(float), z['f']; s.nskin = len(v); s.F = f; HP, at, M = head_parts(); s.at, s.M = at, M; s.hd = at; k = built('coat%d' % seed, lambda: coat(v, seed)); s.coat = k
        # base colour: buff hide, dark muzzle and nostrils, pale legs, grey hooves
        c = np.tile(np.array(C('D8BC8C')), (len(v), 1)); mix_ = lambda c, w, h: c * (1 - w[:, None]) + np.array(h) * w[:, None]; x = k['x']; hd = (v[:, 2] > 3.45) & (v[:, 0] > 1.4); c = mix_(c, np.clip((.9 - v[:, 2]) / .5, 0, 1) * .6, C('E2CFAB')); c = mix_(c, hd * np.clip((x - .20) / .25, 0, 1) * .55, C('A98A66')); c = mix_(c, hd * np.clip((x - .50) / .08, 0, 1) * .75, C('6E5748')); hoof = np.clip((.085 - v[:, 2]) / .012, 0, 1); c = mix_(c, hoof, C('3A322C')); eye = at(.185, 0, .055); de = np.sqrt((v[:, 0] - eye[0]) ** 2 + (v[:, 2] - eye[2]) ** 2); c = mix_(c, hd * np.clip((.058 - de) / .018, 0, 1) * np.clip((np.abs(v[:, 1]) - .045) / .02, 0, 1) * .85, C('3B2A20')); s.hoof = hoof; s.add('skin', v, f, c, 0)
        # eyes: dark, wet; lids; lashes
        for y in (-1, 1):
            X, q = uv_sphere(1, 40, 30); an = np.arccos(np.clip(X[:, 0], -1, 1)); cc = np.where((an < .42)[:, None], np.array(C('060404')), np.where((an < .95)[:, None], np.array(C('2E1A0E')) * (1 + .5 * np.sin(np.arctan2(X[:, 2], X[:, 1]) * 40))[:, None], np.array(C('4A3628')))); s.add('eye', X, q, cc, 1, y=y); vv, ff = lidshell(1.05); s.add('lid', vv, ff, C('4A3526'), 0, y=y); s.add('low', vv * [1, 1, -1], [q_[::-1] for q_ in ff], C('4A3526'), 0, y=y)
            L = [tube(curve([V(math.cos(b) * 1.05, math.sin(b) * 1.05, .02), V(math.cos(b) * 1.35, math.sin(b) * 1.30, -.12), V(math.cos(b) * 1.75, math.sin(b) * 1.6, .06)], 7), np.linspace(.030, .006, 7), 5, C('120C09')) for b in np.linspace(-1.15, 1.15, 26)]; s.add('lash', *merge(L), 3, y=y)
        # ears
        for y in (-1, 1):
            E = [(lambda P: np.maximum(ell((0, .125, 0), (.055, .135, .030))(P), -ell((.028, .13, 0), (.045, .115, .022))(P)), (1, 1, 1), 0)]; vv, ff, _ = sculpt(E, (-.08, -.03, -.06), (.08, .28, .06), .0045); inn = np.clip((vv[:, 0] - .0) / .02, 0, 1)[:, None]; cc = np.array(C('CDAE7E')) * (1 - inn) + np.array(C('B98F78')) * inn; s.add('ear', vv * [1, y, 1], ff if y > 0 else ff[:, ::-1], cc, 0, y=y)
            vv, ff, _ = sculpt([(cap((0, 0, -.03), (-.030, 0, .115), .034, .026), (1, 1, 1), 0), (ell((-.036, 0, .135), (.032, .032, .030)), (1, 1, 1), .02)], (-.10, -.06, -.08), (.06, .06, .19), .005); w_ = np.clip((vv[:, 2] - .095) / .02, 0, 1)[:, None]; s.add('horn', vv, ff, np.array(C('B08A5C')) * (1 - w_) + np.array(C('1C1310')) * w_, 0, y=y)
        t = curve(TAIL, 40); s.add('tail', *tube(t, np.interp(np.linspace(0, 1, 40), [0, .15, 1], [.050, .034, .014]), 12, C('CDAE7E')), 0); r = np.random.default_rng(3); L = []
        for i in range(260): a = r.uniform(0, 6.283); l = r.uniform(.35, .75); u = r.uniform(.78, 1); p = t[int(u * 39)]; L.append(tube(curve([p, p + V(.04 * math.cos(a), .04 * math.sin(a), -l * .5), p + V(.07 * math.cos(a) + r.normal(0, .02), .07 * math.sin(a), -l)], 8), np.linspace(.0022, .0006, 8), 4, np.array(C('1A110D')) * r.uniform(.8, 1.8)))
        s.add('tuft', *merge(L), 3)
        s.w = s.weigh(v); s.n0 = -normals(v, f);  # kit.normals points inwards on a sculpted mesh
        from scipy.spatial import cKDTree; ix = cKDTree(v).query(v, 5)[1]; s.n0 = s.n0[ix].sum(1); s.n0 /= np.linalg.norm(s.n0, axis=1, keepdims=True) + 1e-9
        # hair: roots spread over the skin, each keeps its triangle
        rr = np.random.default_rng(5); A = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2; cen = v[f].mean(1); dens = np.ones(len(f)); dens[(cen[:, 2] > 3.5) & (cen[:, 0] > 1.3)] = 3.2; dens[cen[:, 2] < .09] = 0; crest = self_crest(cen); pr = A * dens; pr /= pr.sum(); fi = rr.choice(len(f), hair, p=pr); b = rr.dirichlet((1, 1, 1), hair); s.hf, s.hb = f[fi], b; root = np.einsum('nk,nkj->nj', b, v[f[fi]]); nn = np.einsum('nk,nkj->nj', b, s.n0[f[fi]]); fl = flow(root); fl = fl - nn * np.einsum('ij,ij->i', fl, nn)[:, None]; fl /= np.linalg.norm(fl, axis=1, keepdims=True) + 1e-9; fl = fl + rr.normal(0, .16, fl.shape); s.hr0, s.hn, s.hd_ = root, nn, fl; L_ = rr.uniform(.008, .015, hair); L_[(root[:, 2] > 3.5) & (root[:, 0] > 1.35)] *= .55; s.hl = L_; s.hroot = root
        # the mane: short, upright, along the crest
        m = 15000; u = rr.uniform(-.02, .99, m); c0 = neck_c(u); up = V(-.90, 0, .44); dp = np.interp(u, [0, .2, .5, .9, 1], [.385, .252, .177, .140, .13]); s.mr = c0 + up * (dp - .012)[:, None] + np.c_[rr.normal(0, .004, m), rr.normal(0, .010, m), np.zeros(m)]; s.ml = rr.uniform(.055, .105, m) * np.interp(u, [-.02, .06, .9, .99], [.3, 1, 1, .5]); s.mdir = up + rr.normal(0, .12, (m, 3)) + V(-.0, 0, .25)
        s.mw = s.weigh(s.mr); s.mw2 = s.weigh(s.mr + s.mdir * s.ml[:, None]); s.mcol = np.array(C('6B3E22')) * rr.uniform(.6, 1.35, (m, 1))
    def pose(s, p, P):
        """More keys: lids, low, gaze, ear, earl/earr (turn), horn, tail (swing), swell(P, n) -> displacement, jaw"""
        O = P.copy(); g = lambda k, d=0.: p.get(k, d); n = s.nskin; X = P[:n].copy()
        if 'swell' in p: X = X + s.n0 * p['swell'](X)[:, None]
        O[:n] = s.warp(p, X, s.w); B, H = g('body', np.eye(4)), g('head', T(NH)); Hr = H @ T(-NH)
        def put(tag, M, i=None):
            for j, (x, y) in enumerate(s.tag[tag]):
                if i is None or i == j: O[x:y] = ap(M, P[x:y])
        gz = g('gaze', (0, 0)); base = s.M
        for i, y in enumerate((-1, 1)):
            E = Hr @ T(s.at(.185, y * .083, .052)) @ base @ R('z', y * 1.25) @ S(.0365 * g('eyes', 1.)); put('eye', E @ R('z', gz[0] + y * g('cross')) @ R('y', gz[1]), i); l = g('lids', .25); put('lid', E @ R('y', -.95 + 1.45 * l), i); put('lash', E @ R('y', -.95 + 1.45 * l), i); put('low', E @ R('y', .95 - .8 * g('low')), i)
            put('ear', Hr @ T(s.at(-.035, y * .080, .085)) @ base @ R('z', y * (.95 + g('earturn', (0, 0))[i])) @ R('x', y * (.12 + g('earup'))) @ S(max(1e-3, g('ear', 1.))), i); put('horn', Hr @ T(s.at(.035, y * .050, .135)) @ base @ R('y', -.38) @ R('x', -y * .16) @ S(max(1e-3, g('horn', 1.))), i)
        sw = g('tail'); k = g('tails', 1.)
        for tag in ('tail', 'tuft'):
            for x, y in s.tag[tag]: Q = P[x:y].copy(); w = np.clip((2.22 - Q[:, 2]) / 1.1, 0, 1.6); Q[:, 1] += np.sin(sw) * w ** 1.3 * .55; Q[:, 0] += (np.cos(sw) - 1) * w * .2 - g('tailb') * w * .3; Q = TAIL[0] + (Q - TAIL[0]) * max(k, 1e-3); O[x:y] = ap(B, Q)
        return O
    def hairs(s, p, O):
        """Strand points for the pose whose skin is O: (n, 3, 3), and the mane's."""
        v = O[:s.nskin]; f = s.hf; tri = v[f]; root = np.einsum('nk,nkj->nj', s.hb, tri); r0 = s.P[:s.nskin][f]; e1, e2 = r0[:, 1] - r0[:, 0], r0[:, 2] - r0[:, 0]; a1, a2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]; n1 = -np.cross(a1, a2); n1 /= np.linalg.norm(n1, axis=1, keepdims=True) + 1e-12; g11, g12, g22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1); det = g11 * g22 - g12 ** 2 + 1e-18; d = s.hd_; b1, b2 = (d * e1).sum(1), (d * e2).sum(1); c1, c2 = (b1 * g22 - b2 * g12) / det, (b2 * g11 - b1 * g12) / det; t = a1 * c1[:, None] + a2 * c2[:, None]; t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; L = s.hl[:, None] * p.get('fur', 1.); fur = np.stack([root - n1 * .001, root + (t * .55 + n1 * .30) * L, root + (t * 1.05 + n1 * .36) * L], 1)
        a = s.warp(p, s.mr, s.mw); b = s.warp(p, s.mr + s.mdir * s.ml[:, None], s.mw2); k = p.get('mane', 1.); b = a + (b - a) * max(k, .02); return fur, np.stack([a, (a + b) / 2, b], 1)


def self_crest(c): return None


def coatmat(name='hide', hair=False, D=420.):
    """Hide or hair: the coat painted block by block (dial paint), folds and grain, x-ray rim (dial xray), heat (dial heat)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']; dial = {}
    def val(k): x = N('ShaderNodeValue'); x.name = k; x.outputs[0].default_value = 0.; dial[k] = x.outputs[0]; return x.outputs[0]
    def attr(k): x = N('ShaderNodeAttribute'); x.attribute_name = k; return x
    def ma(op, *a):
        x = N('ShaderNodeMath'); x.operation = op
        for i, q in enumerate(a):
            if isinstance(q, (int, float)): x.inputs[i].default_value = q
            else: L(q, x.inputs[i])
        return x.outputs[0]
    def mixc(k, a, c):
        x = N('ShaderNodeMix'); x.data_type = 'RGBA'; L(k, x.inputs[0]) if not isinstance(k, float) else setattr(x.inputs[0], 'default_value', k); I = [i for i in x.inputs if i.type == 'RGBA']
        for i, q in zip(I, (a, c)):
            if isinstance(q, tuple): i.default_value = (*q, 1)
            else: L(q, i)
        return [o for o in x.outputs if o.type == 'RGBA'][0]
    PA, HE, XR = val('paint'), val('heat'), val('xray'); base = attr('col').outputs['Color']; rv = attr('rest').outputs['Vector']; on = ma('MINIMUM', ma('MAXIMUM', ma('MULTIPLY', ma('SUBTRACT', ma('MULTIPLY', PA, 1.1), attr('order').outputs['Fac']), 12.), 0.), 1.); ng1 = N('ShaderNodeTexNoise'); ng1.inputs['Scale'].default_value = 17.; ng1.inputs['Detail'].default_value = 7; ng1.inputs['Roughness'].default_value = .72; L(rv, ng1.inputs[0]); edge_ = ma('ADD', attr('line').outputs['Fac'], ma('MULTIPLY', ma('SUBTRACT', ng1.outputs[0], .5), .085)); lin = ma('MULTIPLY', ma('MINIMUM', ma('MAXIMUM', ma('MULTIPLY', edge_, 130.), 0.), 1.), attr('deep').outputs['Fac']); dp = ma('MINIMUM', ma('MAXIMUM', ma('MULTIPLY', edge_, 11.), 0.), 1.); br = mixc(dp, C('AD6E35'), C('5A2B13')); hs0 = N('ShaderNodeHueSaturation'); L(attr('tint').outputs['Fac'], hs0.inputs['Value']); L(br, hs0.inputs['Color']); col = mixc(ma('MULTIPLY', on, lin), base, hs0.outputs[0]); tc = N('ShaderNodeTexCoord'); no = N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 7.; no.inputs['Detail'].default_value = 8; no.inputs['Roughness'].default_value = .65; L(rv, no.inputs[0]); hs = N('ShaderNodeHueSaturation'); L(ma('ADD', ma('MULTIPLY', no.outputs[0], .55), .72), hs.inputs['Value']); sz = N('ShaderNodeSeparateXYZ'); L(rv, sz.inputs[0]); du = ma('MULTIPLY', ma('MINIMUM', ma('MAXIMUM', ma('SUBTRACT', 1.05, ma('MULTIPLY', sz.outputs[2], 1.9)), 0.), 1.), ma('MINIMUM', ma('MAXIMUM', ma('MULTIPLY', ma('SUBTRACT', ng1.outputs[0], .36), 3.6), 0.), .80)); col = mixc(du, col, C('8A5A38')); L(col, hs.inputs['Color'])
    if hair:
        for n in list(nt.nodes):
            if n == b: nt.nodes.remove(n)
        hb = N('ShaderNodeBsdfHairPrincipled'); hb.model = 'CHIANG'; hb.parametrization = 'COLOR'; L(hs.outputs[0], hb.inputs['Color']); hb.inputs['Roughness'].default_value = .42; hb.inputs['Radial Roughness'].default_value = .55; hb.inputs['Random Roughness'].default_value = .2; surf_ = hb.outputs[0]
    else:
        L(hs.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .62; b.inputs['Sheen Weight'].default_value = .25; b.inputs['Sheen Roughness'].default_value = .35; b.inputs['Subsurface Weight'].default_value = .05; b.inputs['Subsurface Scale'].default_value = .02; hf = attr('wet').outputs['Fac']; L(ma('SUBTRACT', .62, ma('MULTIPLY', hf, .38)), b.inputs['Roughness'])
        # folds: stretched noise across the limbs, fine creases, pores
        mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (6., 6., 26.); L(rv, mp.inputs[0]); w1 = N('ShaderNodeTexNoise'); w1.inputs['Scale'].default_value = 1.; w1.inputs['Detail'].default_value = 5; w1.inputs['Distortion'].default_value = .6; L(mp.outputs[0], w1.inputs[0]); w2 = N('ShaderNodeTexVoronoi'); w2.feature = 'DISTANCE_TO_EDGE'; w2.inputs['Scale'].default_value = 95; L(rv, w2.inputs[0]); w3 = N('ShaderNodeTexNoise'); w3.inputs['Scale'].default_value = 260; L(rv, w3.inputs[0]); fo = attr('fold').outputs['Fac']; hg = ma('ADD', ma('MULTIPLY', ma('ABSOLUTE', ma('SUBTRACT', w1.outputs[0], .5)), ma('ADD', ma('MULTIPLY', fo, 5.), .6)), ma('ADD', ma('MULTIPLY', ma('MINIMUM', w2.outputs[0], .12), ma('ADD', ma('MULTIPLY', fo, 1.1), .25)), ma('MULTIPLY', w3.outputs[0], .10))); bu = N('ShaderNodeBump'); bu.inputs['Strength'].default_value = .45; bu.inputs['Distance'].default_value = .010; L(hg, bu.inputs['Height']); L(bu.outputs[0], b.inputs['Normal']); surf_ = b.outputs[0]
    lw = N('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .45; ra = N('ShaderNodeValToRGB'); L(ma('ADD', ma('MULTIPLY', lw.outputs['Facing'], .6), ma('ADD', ma('MULTIPLY', no.outputs[0], .7), ma('SUBTRACT', ma('MULTIPLY', ma('SUBTRACT', 1., HE), .9), .12))), ra.inputs[0]); cr = ra.color_ramp; cr.elements[0].color = (*C('FFFBE0'), 1); cr.elements[1].color = (*C('140A4A'), 1)
    for x, h in ((.26, 'FFD23A'), (.46, 'FF7A12'), (.64, 'E0265A'), (.82, '6A1E9C')): e = cr.elements.new(x); e.color = (*C(h), 1)
    em = N('ShaderNodeEmission'); L(ra.outputs[0], em.inputs[0]); em.inputs[1].default_value = 1.2; m1 = N('ShaderNodeMixShader'); L(ma('MINIMUM', ma('MULTIPLY', HE, 3.), 1.), m1.inputs[0]); L(surf_, m1.inputs[1]); L(em.outputs[0], m1.inputs[2])
    # see-through: a film of wet glass, bright at the edges
    fw = N('ShaderNodeLayerWeight'); fw.inputs[0].default_value = .28; tr = N('ShaderNodeBsdfTransparent'); gl = N('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .10; gl.inputs[0].default_value = (.13, .125, .12, 1); rm = N('ShaderNodeEmission'); rm.inputs[0].default_value = (*C('FFD9C4'), 1); rm.inputs[1].default_value = .30; ad = N('ShaderNodeAddShader'); L(gl.outputs[0], ad.inputs[0]); L(rm.outputs[0], ad.inputs[1]); mx = N('ShaderNodeMixShader'); L(ma('ADD', ma('MULTIPLY', ma('POWER', fw.outputs['Facing'], 2.4), .85), .05 if not hair else 0.), mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(ad.outputs[0], mx.inputs[2]); m2 = N('ShaderNodeMixShader'); L(XR, m2.inputs[0]); L(m1.outputs[0], m2.inputs[1]); L(mx.outputs[0] if not hair else tr.outputs[0], m2.inputs[2]); L(m2.outputs[0], out.inputs[0]); return m, dial


def set_attr(me, k, v, dom='POINT'): a = me.attributes.new(k, 'FLOAT', dom); a.data.foreach_set('value', np.asarray(v, 'f4'))
class Animal:
    """The giraffe in the scene: skin from a cache, hair rewritten for every frame before it is drawn."""
    def __init__(s, name, hair=260000, seed=11):
        s.g = g = RealGiraffe(hair, seed); s.hide, s.dial = coatmat(name + 'hide'); s.hm, s.hdial = coatmat(name + 'hair', True); em = mat(name + 'eye', rough=.03, coat=1., spec=.7); dk = mat(name + 'dark', rough=.45); g.make(name, [s.hide, em, dk, dk]); me = g.ob.data; n = len(me.vertices); k = g.nskin
        full = lambda v, d=0.: np.r_[np.asarray(v, 'f4'), np.full(n - k, d, 'f4')]; c = g.coat
        rest_ = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); rest_.data.foreach_set('vector', g.P.astype('f4').ravel())
        for a, d in (('line', -1), ('deep', 0), ('order', 0), ('tint', 1)): set_attr(me, a, full(c[a], d))
        v = g.P[:k]; u = g.w[0]; W = g.w[2]; joint = lambda z, w: np.exp(-((v[:, 2] - z) / w) ** 2) * (v[:, 2] < 1.4); fold = np.clip(.15 + .8 * joint(.93, .10) + .8 * joint(.22, .06) + .6 * np.exp(-((u - .06) / .10) ** 2) * (u > 0) + .5 * ((v[:, 2] > 3.5) & (v[:, 0] > 1.4)), 0, 1); set_attr(me, 'fold', full(fold)); wet = ((v[:, 2] > 3.4) & (v[:, 0] > 1.4)) * np.clip((c['x'] - .54) / .05, 0, 1); set_attr(me, 'wet', full(np.maximum(wet, g.hoof * .7)))
        col = g.col[:k]; hb, hf = g.hb, g.hf; at = lambda a: np.einsum('nk,nk->n', hb, np.asarray(a)[hf]); r = np.random.default_rng(8); hc = np.einsum('nk,nkj->nj', hb, col[hf]) * r.uniform(.82, 1.18, (len(hf), 1)); s.fur = s._curves(name + 'fur', len(hf), .00055, hc, dict(line=at(c['line']), deep=at(c['deep']), order=c['order'][hf[:, 0]], tint=c['tint'][hf[:, 0]] * r.uniform(.85, 1.15, len(hf)), rest=g.hroot)); m = len(g.mr); s.mane = s._curves(name + 'mane', m, .0011, g.mcol, dict(line=-np.ones(m), deep=np.zeros(m), order=np.zeros(m), tint=np.ones(m), rest=g.mr + V(0, 0, 9)))
    def _curves(s, name, n, rad, col, at):
        cu = bpy.data.hair_curves.new(name); cu.add_curves([3] * n); ob = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(ob); cu.materials.append(s.hm); a = cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.tile(np.array([rad, rad * .8, rad * .15], 'f4'), n)); a = cu.attributes.new('col', 'FLOAT_COLOR', 'CURVE'); a.data.foreach_set('color', np.c_[np.clip(col, 0, 1), np.ones(n)].astype('f4').ravel())
        for k, v in at.items():
            if np.ndim(v) == 2: a = cu.attributes.new(k, 'FLOAT_VECTOR', 'CURVE'); a.data.foreach_set('vector', np.asarray(v, 'f4').ravel())
            else: set_attr(cu, k, v, 'CURVE')
        return ob
    def set_hair(s, p):
        O = s.g.pose(p, s.g.P.copy()); f, m = s.g.hairs(p, O)
        for ob, v in ((s.fur, f), (s.mane, m)): ob.data.attributes['position'].data.foreach_set('vector', v.astype('f4').ravel()); ob.data.update_tag()
        return O
