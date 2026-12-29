"""What is under the hide, as a medical film would show it: bones, muscles with fibres, a heart with its own vessels, lungs, a brain, and arteries and veins that branch."""
from giraffe_real import *
BONE, MUS, TEN, ART, VEN = C('E9DDBE'), C('8E1C1A'), C('C9A08C'), C('B3121A'), C('2E3F96')
FAT = C('E8C98A')


def muscles(side='far'):
    """(a, b, thick, wide, belly, flat): the ones that show from the side."""
    L = []
    for y in (-1, 1):
        f, h, o = LEG['f%d' % y], LEG['h%d' % y], V(0, y, 0); e = lambda x, z, q=.12: V(x, y * q, z)
        L += [(e(.20, 2.62, .09), e(.45, 1.90, .19), .060, .11, .5, o), (e(.34, 2.58, .08), e(.52, 1.92, .19), .055, .09, .5, o), (e(.10, 2.30, .17), f[1] + V(-.05, 0, .05), .070, .13, .5, o), (e(.52, 2.12, .15), f[1] + V(.03, 0, -.10), .070, .09, .42, o)]
        for dx, a0, w in ((.055, .03, .034), (.015, .06, .030), (-.030, .06, .032), (-.062, .02, .030)): L.append((f[1] + V(dx * .9, y * a0 * .5, .02), f[2] + V(dx * .45, y * .02, .06), .030, w, .34, o))
        L += [(e(-.98, 2.26, .09), h[1] + V(-.02, 0, .05), .095, .15, .45, o), (e(-1.06, 2.06, .10), h[1] + (h[2] - h[1]) * .45 + V(-.03, 0, 0), .075, .10, .45, o), (e(-.62, 2.20, .15), h[1] + V(.05, 0, .03), .070, .11, .5, o), (e(-.80, 2.28, .13), h[1] + V(.0, 0, .02), .070, .11, .5, o)]
        for dx, w in ((.060, .036), (.010, .040), (-.045, .040)): L.append((h[1] + V(dx, y * .02, -.02), h[2] + V(dx * .35 - .01, y * .012, .10), .036, w, .30, o))
        for k in range(5):                                                      # long straps up the neck
            off = (-.24, -.13, -.02, .09, .19)[k]; n = V(.90, 0, -.44); m = 6
            for j in range(m): u0, u1 = max(.0, j / m - .05), min(.97, (j + 1) / m + .07); sc_ = lambda u: np.interp(u, [0, .3, 1], [1., .62, .44]); L.append((neck_c(u0) + n * off * sc_(u0) + V(0, y * np.interp(u0, [0, .3, 1], [.115, .082, .058]), 0), neck_c(u1) + n * off * sc_(u1) + V(0, y * np.interp(u1, [0, .3, 1], [.115, .082, .058]), 0), .030 * (.5 + .7 * sc_(u0)), .056 * sc_(u0) + .010, .5, o))
        L += [(e(-.95, 2.30, .06), e(.10, 2.55, .07), .050, .07, .5, o)]
    # far: the other side and all four legs; near: the trunk and the neck on this side
    leg = lambda m: (m[1][2] < 1.72 and m[0][2] < 1.80)
    fore = lambda m: m[5][1] < 0 and m[1][0] > .25 and m[1][2] < 2.0 and (leg(m) or m[0][0] < .60)      # what lies over the heart, on this side
    return [m for m in L if ('fore' if fore(m) else 'far' if leg(m) or m[5][1] > 0 else 'near') == side]
def make_muscles(side='far'):
    V_, F_, A_, T_, n = [], [], [], [], 0
    for a, b, r, w, be, fl in muscles(side):
        nu, nv = 26, 28; a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); d = (b - a) / L; f = fl - d * (fl @ d); f /= np.linalg.norm(f); s = np.cross(d, f); t = np.linspace(0, 1, nu); pr = np.clip(np.sin(np.pi * t ** (math.log(.5) / math.log(be))), 0, 1) ** .72 * .93 + .07; an = np.linspace(0, 2 * np.pi, nv, endpoint=False); ro = 1 + .035 * np.sin(an * 5 + a[2] * 9); X = a + d * (t[:, None, None] * L) + (np.cos(an) * ro)[None, :, None] * f * (r * pr)[:, None, None] + (np.sin(an) * ro)[None, :, None] * s * (w * pr)[:, None, None] + f * (.012 * np.sin(np.pi * t))[:, None, None]
        V_.append(X.reshape(-1, 3)); F_ += [(n + i * nv + j, n + i * nv + (j + 1) % nv, n + (i + 1) * nv + (j + 1) % nv, n + (i + 1) * nv + j) for i in range(nu - 1) for j in range(nv)] + [tuple(n + j for j in range(nv))[::-1], tuple(n + (nu - 1) * nv + j for j in range(nv))]; A_.append(np.tile(an, nu)); T_.append(np.repeat(np.clip(np.maximum(.09 - t, t - .91) / .09, 0, 1), nv)); n += nu * nv
    return np.concatenate(V_), F_, np.concatenate(A_), np.concatenate(T_)


def thread(C, R, id_):
    """Round threads through the points C (many at once, id_ says which belongs to which): a ring of six round every point."""
    a = np.r_[False, id_[1:] == id_[:-1]]; b = np.r_[id_[1:] == id_[:-1], False]; mid = (a & b)[:, None]
    for _ in range(5): C = np.where(mid, .25 * np.roll(C, 1, 0) + .5 * C + .25 * np.roll(C, -1, 0), C)
    t = np.where(b[:, None], np.roll(C, -1, 0), C) - np.where(a[:, None], np.roll(C, 1, 0), C); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; e = np.where(np.abs(t[:, 1:2]) < .8, V(0, 1, 0), V(1, 0, 0)); u = np.cross(t, e); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9; w = np.cross(t, u); an = np.arange(6) * math.pi / 3; return (C[:, None] + R[:, None, None] * (np.cos(an)[None, :, None] * u[:, None] + np.sin(an)[None, :, None] * w[:, None])).reshape(-1, 3)


def twig(r, tree, sv, sn, p, d, L, rad, depth, out, inset=.026, col=ART):
    """A vessel that walks under the skin and forks."""
    n = max(5, int(L / .022)); P = [p]; q = p.copy(); k = r.uniform(0, 6)
    for i in range(n): d = d + r.normal(0, .20, 3) + .10 * V(math.sin(k + i * .7), 0, math.cos(k + i * .7)); d /= np.linalg.norm(d); q = q + d * L / n; j = tree.query(q)[1]; q = sv[j] - sn[j] * inset; P.append(q.copy())
    P = np.array(P); P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-4]]
    if len(P) < 4: return
    n = len(P); c = curve(P, n * 2); x = np.linspace(0, 1, len(c)); out.append((c, rad * (1 - .55 * x) * np.clip((1 - x) / .08, .25, 1), np.array(col) * r.uniform(.85, 1.25)))
    if depth: 
        for m in range(r.integers(2, 4)): i = r.integers(max(1, n // 3), n); t = P[i] - P[i - 1]; t = t / (np.linalg.norm(t) + 1e-9) + r.normal(0, .65, 3); twig(r, tree, sv, sn, P[i], t / np.linalg.norm(t), L * r.uniform(.45, .75), rad * .6, depth - 1, out, inset, col)


class Innards(Body, Rig):
    """Pieces bend with the hide. Dials in the pose: i_<tag> 0..1 grows a piece; pump, wave; w_<tag> thickens vessels."""
    HEART = V(.30, 0, 1.93)
    def __init__(s, G):
        super().__init__(); s.bind = {}; s.G = G; r = np.random.default_rng(4); d = NH - NB; ax = d / np.linalg.norm(d); fr = frame((0, 0, 0), ax, (-1, 0, 0)); sv, sn = G.P[:G.nskin], G.n0; from scipy.spatial import cKDTree; tr = cKDTree(sv)
        # bones
        for i in range(7):
            u = (i + .5) / 7; c = neck_c(np.array(u)); L = np.linalg.norm(d) / 7; t = neck_c(np.array(min(1, u + .05))) - neck_c(np.array(u - .05)); fk = frame((0, 0, 0), t, (-1, 0, 0)); g = np.interp(u, [0, 1], [1.15, .82]); P = [(chain([(-L * .40, 0, 0), (0, 0, 0), (L * .40, 0, 0)], [.040 * g, .029 * g, .038 * g]), BONE, 0), (ell((L * .42, 0, 0), (.035, .036 * g, .036 * g)), BONE, .02), (ell((-L * .42, 0, .0), (.030, .044 * g, .044 * g)), BONE, .02), (chain([(-L * .30, 0, .02), (0, 0, .050 * g), (L * .30, 0, .02)], [.012, .013, .012]), BONE, .015)] + [(chain([(-L * .36, y * .040 * g, .015), (0, y * .046 * g, -.004), (L * .36, y * .042 * g, .020)], [.018, .010, .017]), BONE, .014) for y in (-1, 1)] + [(cap((-L * .28, y * .03, -.02), (-L * .10, y * .062 * g, -.040), .012, .008), BONE, .012) for y in (-1, 1)]; v, f, c_ = sculpt(P, (-.16, -.09, -.08), (.16, .09, .10), .0065); s.add('neck', ap(T(c) @ fk, v), f, np.array(BONE) * (1 + .10 * np.sin(v[:, :1] * 60 + i)), 0)
        B_, FO_ = [], []; sp = curve([V(.62, 0, 2.36), V(.40, 0, 2.38), V(.0, 0, 2.33), V(-.45, 0, 2.23), V(-.95, 0, 2.17)], 22)
        for i, p in enumerate(sp): h = np.interp(i, [0, 4, 9, 21], [.10, .27, .13, .07]); v, f, c_ = sculpt([(ell((0, 0, 0), (.034, .036, .036)), BONE, 0), (cap((-.01, 0, .02), (-.05, 0, h), .013, .010), BONE, .015), (cap((0, 0, 0), (0, .07, .01), .012, .008), BONE, .012), (cap((0, 0, 0), (0, -.07, .01), .012, .008), BONE, .012)], (-.10, -.09, -.05), (.05, .09, .31), .0085); B_.append((v + p, f, c_))
        for i in range(13):
            for y in (-1, 1): p = sp[2 + i]; a = np.linspace(.12, 2.55 if i < 8 else 2.0, 26); ry, rz = np.interp(i, [0, 5, 12], [.20, .285, .24]), np.interp(i, [0, 4, 12], [.40, .43, .27]); q = np.c_[p[0] - .10 * a / 2.5 - .03, y * ry * np.sin(a) ** .8, p[2] - rz + rz * np.cos(a)]; B_.append(tube(q, np.interp(np.linspace(0, 1, 26), [0, .5, 1], [.014, .0125, .009]), 10, BONE))
        for y in (-1, 1):
            f_, h_ = LEG['f%d' % y], LEG['h%d' % y]; Q = V(0, y * .0, 0); v, f, c_ = sculpt([(lens((.18, y * .13, 2.62), f_[0] + V(.05, 0, .0), .018, .12, .5, V(0, y, 0)), BONE, 0), (cap((.20, y * .145, 2.55), f_[0] + V(.05, 0, .03), .014, .018), BONE, .012), (chain([f_[0], (f_[0] + f_[1]) / 2, f_[1]], [.050, .032, .046]), BONE, .02), (cap(f_[1] + V(-.03, 0, .04), f_[1] + V(-.05, 0, .13), .025, .02), BONE, .02), (chain([f_[1], (f_[1] + f_[2]) / 2, f_[2] + V(0, 0, .05)], [.042, .029, .036]), BONE, .015), (ell(f_[2], (.042, .044, .050)), BONE, .012), (chain([f_[2] + V(0, 0, -.05), (f_[2] + f_[3]) / 2, f_[3]], [.034, .024, .034]), BONE, .012), (cap(f_[3] + V(.005, 0, -.03), f_[4] + V(.02, 0, .05), .026, .032), BONE, .01)], (.0, min(y * .02, y * .34), .0), (.62, max(y * .02, y * .34), 2.75), .0105); (B_ if y > 0 else FO_).append((v, f, c_))
            v, f, c_ = sculpt([(chain([h_[0], (h_[0] + h_[1]) / 2, h_[1]], [.055, .034, .050]), BONE, 0), (lens((-1.05, y * .07, 2.24), (-.72, y * .13, 2.06), .025, .08, .5, V(0, y, 0)), BONE, .02), (ell(h_[1] + V(.03, 0, -.01), (.03, .03, .04)), BONE, .01), (chain([h_[1], (h_[1] + h_[2]) / 2, h_[2] + V(0, 0, .04)], [.046, .029, .034]), BONE, .015), (cap(h_[2], h_[2] + V(-.045, 0, .10), .026, .018), BONE, .012), (ell(h_[2], (.040, .040, .046)), BONE, .012), (chain([h_[2] + V(0, 0, -.04), (h_[2] + h_[3]) / 2, h_[3]], [.034, .024, .034]), BONE, .012), (cap(h_[3] + V(.005, 0, -.03), h_[4] + V(.02, 0, .05), .026, .032), BONE, .01)], (-1.16, min(y * .02, y * .34), .0), (-.5, max(y * .02, y * .34), 2.35), .0105); B_.append((v, f, c_))
        s.add('bones', *merge(B_), 0); s.add('bonesf', *merge(FO_), 0)
        HP, at, M = head_parts(); k = lambda f: (lambda P: f(P) + .017); sk = [(k(f), BONE, b) for f, _, b in HP if b is not None][:-1] + [(ell(at(.185, y * .10, .050), (.042, .040, .040), M), BONE, None) for y in (-1, 1)] + [(ell(at(.52, y * .035, .012), (.06, .018, .014), M), BONE, None) for y in (-1, 1)] + [(chain([at(.12, .11, -.030), at(.35, .075, -.040), at(.60, .06, -.050)], [.007] * 3), BONE, None), (chain([at(.12, -.11, -.030), at(.35, -.075, -.040), at(.60, -.06, -.050)], [.007] * 3), BONE, None)]; v, f, _ = sculpt(sk, (1.30, -.18, 3.55), (2.20, .18, 4.30), .0075); s.add('skull', v, f, BONE, 3)
        # brain
        q0 = at(.045, 0, .062); fo = [(ell(q0, (.082, .058, .056), M), C('C98A86'), 0)]
        for i in range(70):
            a = r.normal(size=3); a /= np.linalg.norm(a); b = np.cross(a, r.normal(size=3)); b /= np.linalg.norm(b); pt = [q0 + M[:3, :3] @ ((a * math.cos(t) + b * math.sin(t)) / np.linalg.norm(a * math.cos(t) + b * math.sin(t)) * [.081, .057, .055]) for t in (0, .35, .75)]; fo.append((chain(pt, [.0085, .009, .008]), C('E3ABA2'), .0035))
        fo.append((ell(at(-.055, 0, .015), (.030, .040, .032), M), C('D79A92'), .006)); fo.append((cap(at(-.02, 0, .0), at(-.10, 0, -.05), .017, .013), C('E8CFC0'), .01)); v, f, c_ = sculpt(fo, (1.30, -.08, 3.85), (1.70, .08, 4.25), .0038, soft=.004); s.add('brain', v, f, c_, 1)
        # heart, with fat in the grooves and its own arteries
        h = s.HEART; Rh = R('y', .42); hp = lambda *a: h + Rh[:3, :3] @ V(*a); P = [(ell(hp(0, 0, -.03), (.125, .112, .185), Rh), MUS, 0), (ell(hp(.045, .02, .02), (.095, .10, .135), Rh), C('9C2A22'), .03), (ell(hp(-.075, .03, .135), (.070, .070, .060), Rh), C('7E1A20'), .03), (ell(hp(.075, -.01, .145), (.062, .060, .055), Rh), C('8A1D1D'), .03), (ell(hp(.0, 0, .115), (.115, .105, .030), Rh), FAT, .02)]; v, f, c_ = sculpt(P, h + V(-.24, -.18, -.27), h + V(.26, .18, .27), .0075, soft=.012); n_ = normals(v, f); v = v + n_ * (.004 * np.sin(v[:, 0] * 90) * np.sin(v[:, 2] * 80 + v[:, 1] * 60))[:, None]; s.add('heart', v, f, c_, 1); tv = cKDTree(v)
        for y in (-1, 1):
            for x0, dz in ((.055, 1.), (-.045, .9), (.0, .8), (.095, .6)):
                q = [hp(x0 + .01 * math.sin(k_ * 1.4), y * .20, .11 - k_ * .045 * dz) for k_ in range(7)]; q = [v[tv.query(z)[1]] for z in q]; c = curve(np.array(q) + r.normal(0, 1e-4, (7, 3)), 40); s.add('heart', *tube(c, np.linspace(.0085, .0035, 40), 8, (ART if x0 != -.045 else VEN)), 1)
                for k_ in range(6): i = 6 + k_ * 5; e = c[i] + Rh[:3, :3] @ V((-1) ** k_ * .055, 0, -.035); e = v[tv.query(e)[1]]; m = v[tv.query((c[i] + e) / 2)[1]]; s.add('heart', *tube(curve(np.array([c[i], m + 1e-4, e]), 12), np.linspace(.0045, .0016, 12), 6, ART), 1)
        s.add('heart', *tube(curve([hp(.02, 0, .12), hp(.03, 0, .22), hp(.01, 0, .29), hp(-.10, 0, .31), hp(-.20, 0, .27)], 40), np.linspace(.040, .030, 40), 18, C('C7352C')), 1); s.add('heart', *tube(curve([hp(.07, -.03, .12), hp(.06, -.05, .21), hp(-.02, -.06, .25)], 30), np.linspace(.033, .024, 30), 16, C('41529E')), 1); s.add('heart', *tube(curve([hp(-.09, .02, .15), hp(-.10, .02, .24), hp(-.02, .02, .36)], 30), .026, 16, C('34458F')), 1)
        # lungs behind it
        for y in (1,): v, f, c_ = sculpt([(ell((.05, y * .15, 2.05), (.40, .085, .26), R('y', -.18)), C('D98F88'), 0), (ell((.36, y * .14, 1.98), (.16, .07, .20)), C('D98F88'), .03), (ell((-.25, y * .14, 2.06), (.18, .07, .20)), C('D0837C'), .03)], (-.55, -.02, 1.70), (.60, .30, 2.40), .011); n_ = normals(v, f); v = v + n_ * (.0035 * np.sin(v[:, 0] * 140) * np.sin(v[:, 2] * 150))[:, None]; s.add('lung', v, f, c_ * (1 + .12 * np.sin(v[:, :1] * 55) * np.sin(v[:, 2:3] * 61)), 1)
        # muscles
        for side, tag in (('far', 'muscle'), ('near', 'musclen'), ('fore', 'musclef')): v, f, an, te = make_muscles(side); st = .5 + .5 * np.sin(an * 17 + np.sin(v[:, 2] * 30) * .8); c_ = np.array(MUS) * (.72 + .55 * st)[:, None]; c_ = c_ * (1 - te[:, None]) + np.array(TEN) * te[:, None]; s.add(tag, v, f, c_, 2)
        # the big vessels, then thousands of small ones under the hide
        o = V(.90, 0, -.44); h1 = hp(-.0, 0, .30); s.CA = curve([hp(.0, 0, .28), V(.50, -.02, 2.22)] + [neck_c(np.array(u)) + o * w + V(0, -.040, 0) for u, w in ((.12, .175), (.35, .105), (.6, .085), (.85, .075), (.985, .055))] + [at(.0, -.03, .0), at(.02, -.025, .035)], 160); s.add('art', *tube(s.CA, .0165, 14, C('C4191E')), 1); s.JU = curve([at(.02, -.05, .02), at(-.03, -.05, -.05)] + [neck_c(np.array(u)) + o * w + V(0, -.062, 0) for u, w in ((.95, .080), (.75, .105), (.5, .128), (.25, .165), (.08, .22))] + [V(.52, -.05, 2.12), hp(-.06, -.02, .24)], 160); s.add('vein', *tube(s.JU, .0225, 16, C('33459A')), 1)
        for key_ in s.KEYS:
            j = LEG[key_]; y = 1 if '-' not in key_ else -1; x = V(.045, y * .035, 0) if key_[0] == 'f' else V(.040, y * .03, 0); base = [hp(-.10, 0, .28), V(.10, 0, 2.18), V(.30, y * .15, 2.05)] if key_[0] == 'f' else [hp(-.18, 0, .27), V(-.25, 0, 2.16), V(-.72, y * .06, 2.12), V(-.74, y * .17, 1.85)]; s.add('legs', *tube(curve(base + [j[1] + x, (j[1] + j[2]) / 2 + x, j[2] + x * 1.1, (j[2] + j[3]) / 2 + x * .9, j[3] + x * .9, j[4] + V(.02, y * .03, .07)], 120), np.linspace(.015, .0085, 120), 10, C('BE171C')), 1)
        def network(tag, starts, L, rad, depth, inset):
            out = []
            for p, d_, col in starts: twig(r, tr, sv, sn, p, d_, L * r.uniform(.7, 1.3), rad, depth, out, inset, col)
            C_ = np.concatenate([q[0] for q in out]); Rd = np.concatenate([q[1] for q in out]); K_ = np.concatenate([np.tile(q[2], (len(q[0]), 1)) for q in out]); id_ = np.concatenate([np.full(len(q[0]), i) for i, q in enumerate(out)]); m = len(C_)
            dd, j = tr.query(C_, 5); wt = 1 / (dd + 4e-3); wt /= wt.sum(1, keepdims=True); q = np.einsum('nk,nkj->nj', wt, sv[j]); nn = np.einsum('nk,nkj->nj', wt, sn[j]); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; dep = np.minimum(np.einsum('ij,ij->i', C_ - q, nn), -Rd - .004); F_ = [(a * 6 + k, a * 6 + (k + 1) % 6, a * 6 + 6 + (k + 1) % 6, a * 6 + 6 + k) for a in range(m - 1) if id_[a] == id_[a + 1] for k in range(6)]
            s.bind[tag] = (j, wt, dep, Rd, id_); s.add(tag, thread(q + nn * dep[:, None], Rd, id_), F_, np.repeat(K_, 6, 0), 1)      # whole rings, always under the hide
        near = lambda q: sv[tr.query(q)[1]]
        st = [(near(neck_c(np.array(u)) + V(0, y * .2, 0) + o * r.uniform(-.1, .1)), V(r.normal(), 0, r.choice([-1, 1])) , (ART, VEN)[i % 2]) for i, (u, y) in enumerate((r.uniform(.03, .97), r.choice([-1, 1])) for _ in range(46))]; network('netneck', st, .34, .0052, 2, .020)
        st = [(near(V(r.uniform(-1.0, .6), y * .35, r.uniform(1.75, 2.45))), V(r.normal(), 0, r.normal()), (ART, VEN)[i % 2]) for i, y in enumerate(r.choice([-1, 1], 44))]; network('netbody', st, .36, .0055, 2, .020)
        st = [];
        for key_ in s.KEYS:
            j = LEG[key_]; y = 1 if '-' not in key_ else -1
            for i in range(20): t = r.uniform(.05, .98); k_ = 1 if r.random() < .45 else 2; st.append((near(j[k_] + (j[k_ + 1] - j[k_]) * t + V(r.normal(0, .1), y * .1 * r.choice([-1, 1]), 0)), V(r.normal(0, .25), 0, -1. if r.random() < .8 else 1.), (ART, VEN)[i % 2]))
        network('netleg', st, .22, .0040, 2, .010)
        st = [(near(at(r.uniform(-.05, .5), r.choice([-1, 1]) * .1, r.uniform(-.06, .08))), V(r.normal(), 0, r.normal()), (ART, VEN)[i % 2]) for i in range(26)]; network('nethead', st, .12, .0028, 2, .008)
        # valves; the nerve
        for i, u in enumerate((.35, .55, .75)): q = s.JU[int(np.interp(u, [.08, .95], [128, 28]))]; t = s.JU[int(np.interp(u, [.08, .95], [128, 28])) + 2] - q; v, f, c_ = sculpt([(ell((-.004, y * .0105, 0), (.020, .013, .006), R('z', -y * .55)), C('F4E9DD'), .003) for y in (-1, 1)] + [(torus((.0, 0, 0), .0225, .0045, 0), C('F4E9DD'), .003)], (-.04, -.035, -.035), (.04, .035, .035), .0028); s.add('valve', ap(T(q) @ frame((0, 0, 0), t, (0, 1, 0)), v), f, c_, 1)
        s.NV = curve([at(.02, -.02, .03)] + [neck_c(np.array(u)) + o * w + V(0, -.075, 0) for u, w in ((.95, .05), (.7, .06), (.4, .07), (.12, .12))] + [V(.50, -.09, 2.16), hp(.05, -.09, .27), hp(.015, -.03, .345), hp(-.02, .04, .30), V(.56, -.10, 2.10)] + [neck_c(np.array(u)) + o * w + V(0, -.085, 0) for u, w in ((.12, .16), (.4, .125), (.7, .11), (.9, .11))] + [at(.05, -.05, -.10)], 260); s.add('nerve', *tube(s.NV, .0062, 8, C('FFE27A')), 4)
        s.wt = {}
    def mats(s):
        wet = mat('wet', rough=.16, coat=1., sss=.35, bump=.12, bscale=70); wet.node_tree.nodes['Principled BSDF'].inputs['Subsurface Scale'].default_value = .025; wet.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value = (1., .25, .15)
        mu = mat('musclem', rough=.24, coat=.9, sss=.25, bump=.35, bscale=120); mu.node_tree.nodes['Principled BSDF'].inputs['Subsurface Scale'].default_value = .02; bo = mat('bonem', rough=.42, coat=.25, sss=.2, bump=.30, bscale=60, noise=.10, nscale=14); sk = mat('skullm', rough=.42, coat=.2, sss=.2, bump=.3, bscale=60, noise=.1, nscale=14); return [bo, wet, mu, sk, mat('nervem', rough=.25, coat=.6, emit=.55)]
    def hold(s, O, p):
        """Nothing may leave the hide: whatever pokes out of the posed skin is pressed back; a vessel moves as a whole ring, softly along its length."""
        from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter1d, maximum_filter1d
        sk = s.G.pose(p, s.G.P.copy())[:s.G.nskin]; no = -normals(sk, s.G.F); tr = cKDTree(sk)
        def over(Q, m): j = tr.query(Q, 6)[1]; n = no[j].mean(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; return np.einsum('ij,ij->i', Q - sk[j].mean(1), n) + m, n
        ring_ = {'art': 14, 'vein': 16, 'legs': 10, 'nerve': 8}
        for tag, L_ in s.tag.items():
            if tag in s.bind: continue
            for x, y in L_:
                Q = O[x:y]
                if Q[0, 2] < -5: continue
                if tag in ring_:
                    M = Q.reshape(-1, ring_[tag], 3); c = M.mean(1); rad = np.linalg.norm(M - c[:, None], axis=2).max(1); d, n = over(c, 0.); d = np.maximum(d + rad + .005, 0)
                    if d.max() <= 0: continue
                    k = gaussian_filter1d(maximum_filter1d(d, 9), 3.); n = gaussian_filter1d(n, 3., axis=0); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; O[x:y] = (M - (n * k[:, None])[:, None]).reshape(-1, 3)
                else: d, n = over(Q, .005); q = d > 0; O[x:y][q] = Q[q] - n[q] * d[q][:, None]
    def pose(s, p, P):
        O = P.copy(); g = lambda k, d=0.: p.get(k, d); H = g('head', T(NH)) @ T(-NH); k = s.G.nskin; sk = s.G.pose(p, s.G.P.copy())[:k] if any(g('i_' + t) > .002 for t in s.bind) else None; no = -normals(sk, s.G.F) if sk is not None else None; pu, wa = g('pump'), g('wave')
        for tag, L_ in s.tag.items():
            k = g('i_' + tag)
            for j, (x, y) in enumerate(L_):
                kk = k[j] if np.ndim(k) else k; Q = P[x:y].copy()
                if kk <= .002: O[x:y] = V(0, 0, -30) + Q * 1e-4; continue
                if tag in s.bind: jj, wt, dep, Rd, id_ = s.bind[tag]; nn = np.einsum('nk,nkj->nj', wt, no[jj]); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; O[x:y] = thread(np.einsum('nk,nkj->nj', wt, sk[jj]) + nn * dep[:, None], Rd, id_); continue
                if tag not in s.wt: s.wt[tag] = {}
                w = s.wt[tag].get(j)
                if w is None: w = s.wt[tag][j] = s.weigh(Q)
                if tag == 'heart': c = s.HEART; f = (Q[:, 2] - c[2]); sq = 1 - .13 * pu * np.clip(1 - (f - .10) / .12, 0, 1); Q = c + (Q - c) * kk; Q[:, :2] = c[:2] + (Q[:, :2] - c[:2]) * sq[:, None]; Q[:, 2] += .018 * pu * (f < .1)
                elif tag in ('art', 'vein', 'legs', 'nerve'):
                    n = {'art': 14, 'vein': 16, 'legs': 10, 'nerve': 8}[tag]; M = Q.reshape(-1, n, 3); m = len(M); c = M.mean(1, keepdims=True); u = np.linspace(0, 1, m); th = np.full(m, g('w_' + tag, 1.)); 
                    if tag != 'nerve':
                        for o_ in (0, .5): th *= 1 + .38 * g('pulse') * np.exp(-((u - (wa + o_) % 1.) / .06) ** 2)
                    if tag == 'vein': th = th * np.clip(u / .13, .30, 1)
                    if tag == 'art': th = th * np.clip((1 - u) / .13, .30, 1)
                    if tag == 'vein' and g('pool'): th *= 1 + g('pool') * np.exp(-((u - .42) / .26) ** 2)
                    vis = np.clip((kk * 1.08 - u) / .05, 0, 1) if tag != 'legs' or kk < 1 else np.ones(m); M = c + (M - c) * (th * np.maximum(vis, .002))[:, None, None]; Q = M.reshape(-1, 3)
                elif tag.startswith('muscle') or tag.startswith('net') or tag.startswith('bones'): pass
                elif kk < 1: c = Q.mean(0); Q = c + (Q - c) * kk
                O[x:y] = ap(H, Q) if tag in ('brain', 'skull', 'nethead') else s.warp(p, Q, w)
        s.hold(O, p); return O
