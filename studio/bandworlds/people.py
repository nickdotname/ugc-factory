"""The two of them, ready to be painted: a clean cut-out, what each pixel is (skin, hair, cap, shirt, jacket, trousers),
which part of the body it is on, and points pinned to the body so a stitch or a brush stroke stays on its sleeve.

    f = People().get('fixation_a1', 37)     # one tenth of a second of one clip, twice the size of the cut-out (1080 x 1920)

Everything is measured from the cut-out (studio/lofi_lib.py) and the joints in track/ (track.py). Nothing about the
body is changed: a material only ever gets the pixels, their light, and where they are."""
import json, math, os, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import lofi_lib as L

W, H = 1080, 1920
SKIN, HAIR, CAP, TOP, JACKET, WOOL, LEGS = 1, 2, 3, 4, 5, 6, 7
# what each of them wears, as the camera saw it (RGB)
WEAR = {'fixation_a1': {SKIN: [(205, 168, 145), (165, 125, 105)], HAIR: [(70, 55, 45)], CAP: [(38, 40, 50)], TOP: [(82, 48, 48), (58, 32, 34)], LEGS: [(168, 162, 150), (130, 125, 115)]},
        'fixation_b1': {SKIN: [(205, 170, 145), (165, 125, 100)], HAIR: [(78, 58, 45), (50, 38, 30)], TOP: [(66, 62, 58), (45, 42, 40)], LEGS: [(145, 105, 65), (110, 78, 48)]},
        'a': {SKIN: [(200, 168, 150), (160, 122, 105)], HAIR: [(75, 55, 45), (48, 36, 30)], TOP: [(88, 46, 44), (60, 32, 32)], JACKET: [(38, 36, 36), (62, 60, 60)], LEGS: [(160, 155, 142), (120, 115, 105)]},
        'b': {SKIN: [(205, 170, 145), (165, 125, 100)], HAIR: [(82, 60, 45), (50, 38, 30)], TOP: [(38, 36, 36)], JACKET: [(82, 74, 68), (58, 52, 48)], WOOL: [(212, 200, 172)], LEGS: [(145, 105, 65), (110, 78, 48)]}}
OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
LINES = dict(brow_l=[(70, 46), (63, 53), (105, 52), (66, 65), (107, 55)], brow_r=[(336, 285), (296, 295), (334, 282), (293, 283), (300, 276)], lid_l=[33, 246, 161, 160, 159, 158, 157, 173, 133], lid_r=[362, 398, 384, 385, 386, 387, 388, 466, 263],
             low_l=[33, 7, 163, 144, 145, 153, 154, 155, 133], low_r=[362, 382, 381, 380, 374, 373, 390, 249, 263], nose=[168, 6, 197, 195, 5, 4], wing=[98, 97, 2, 326, 327],
             lip=[61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291], lip2=[61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291], mouth=[78, 191, 80, 81, 82, 13, 312, 311, 310, 415, 308], mouth2=[78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308])
# in the video they are dressed for Paris: by place
BLACK = [(34, 32, 36), (18, 17, 20)]; PALE = [(214, 178, 158), (170, 130, 112)]
WEAR.update({'arc_a': {SKIN: PALE, HAIR: [(66, 48, 42), (40, 30, 28)], TOP: [(196, 182, 178), (150, 136, 134)], LEGS: BLACK}, 'arc_b': {SKIN: PALE, HAIR: [(80, 58, 48)], CAP: [(196, 178, 152), (150, 132, 108)], TOP: [(70, 72, 82), (46, 48, 56)], LEGS: BLACK},
             'gra_a': {SKIN: PALE, HAIR: [(58, 46, 44), (34, 28, 28)], TOP: BLACK, JACKET: [(70, 52, 50), (46, 34, 34)], LEGS: BLACK}, 'gra_b': {SKIN: PALE, HAIR: [(52, 42, 42), (30, 26, 28)], TOP: [(96, 58, 44), (66, 40, 32)], JACKET: BLACK, LEGS: [(40, 38, 42)]},
             'pla_a': {SKIN: PALE, HAIR: [(66, 48, 44), (36, 28, 28)], TOP: [(66, 58, 62), (44, 40, 44)], LEGS: BLACK}, 'pla_b': {SKIN: [(226, 172, 152), (190, 132, 112)], CAP: [(22, 21, 25)], HAIR: [(50, 40, 40)], TOP: [(92, 92, 98), (66, 66, 72)], JACKET: BLACK, WOOL: [(222, 200, 142), (240, 230, 208), (150, 130, 92), (196, 178, 140)], LEGS: [(44, 42, 48)]},
             'bas_a': {SKIN: [(196, 134, 96)], HAIR: [(128, 86, 50)], JACKET: [(72, 54, 30), (104, 78, 46)], TOP: [(88, 64, 38)], LEGS: [(66, 50, 28)]}, 'bas_b': {SKIN: [(196, 134, 96)], HAIR: [(128, 86, 50)], JACKET: [(72, 54, 30), (104, 78, 46)], TOP: [(88, 64, 38)], LEGS: [(66, 50, 28)]}})
SHADES = {'arc_a', 'pla_a', 'gra_a'}                                       # sunglasses: the eyes are not drawn over them
BONES = ['head', 'torso', 'ua_l', 'fa_l', 'ua_r', 'fa_r', 'th_l', 'th_r']


def seg_d(X, Y, a, b):
    d = b - a; k = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (d @ d + 1e-6), 0, 1); return np.hypot(X - a[0] - k * d[0], Y - a[1] - k * d[1])


def hashes(n, seed): return np.random.default_rng(seed).random((n, 4)).astype(np.float32)


def film():
    """The band's own music video, taken apart by mvcut.py (film.json); its cut-outs and plates are one tar in the lofi-library release."""
    p = os.path.join(HERE, 'film.json')
    if not os.path.exists(p): return dict(shots=[], clips=[])
    with open(p) as f: F = json.load(f)
    tall = {w['clip']: (w['h'] * w['s'], w['cut'], h['place']) for h in F['shots'] for w in h['who']}
    for c in F['clips']: h, cut, pl = tall[c['id']]; c['most'] = h * (.30 if not cut or pl == 'bas' else .46 if pl == 'arc' else .36)      # no chest is longer than this share of him: a pose that says so is wrong
    return F


def frame(cid, k):
    if not cid.startswith('bf_'): return L.frame(cid, k)
    d = os.path.join(L.CACHE, 'bandfilm')
    if not os.path.isdir(d): L._fetch('bandfilm.tar')
    p = os.path.join(d, cid, '%04d.webp' % k); return L.Image.open(p).convert('RGBA') if os.path.exists(p) else None


class People:
    def __init__(s): s.got = {}; s.tr, s.an, s.info = {}, {}, {c['id']: c for c in L.index()['clips'] + film()['clips']}

    def track(s, cid):
        if cid not in s.tr:
            d = np.load(os.path.join(HERE, 'track', cid + '.npz')); P = d['pose'].astype(np.float32) / [8, 8, 100]; F = d['face'].astype(np.float32) / 8; seen = d['seen'] / 100.
            k = np.array([.2, .6, .2]); Q = np.pad(P[..., :2], ((1, 1), (0, 0), (0, 0)), 'edge'); P[..., :2] = Q[:-2] * k[0] + Q[1:-1] * k[1] + Q[2:] * k[2]       # a little calmer than the detector
            s.tr[cid] = P, F, seen
        return s.tr[cid]

    def bones(s, cid, k):
        """Each bone as a 2 x 3 matrix from its own ruler (y down the bone 0..1, x across in the same units) to the 540 x 960 picture."""
        P, F, seen = s.track(cid); p, f = P[k - 1, :, :2], F[k - 1]; sh, hp = (p[11] + p[12]) / 2, (p[23] + p[24]) / 2; TL = np.median(np.linalg.norm((P[:, 11, :2] + P[:, 12, :2] - P[:, 23, :2] - P[:, 24, :2]) / 2, axis=1)); size = float(np.linalg.norm(hp - sh)); size = max(size, .7 * TL); size = min(size, s.info[cid].get('most', 1e9)); B = {}
        def mat(o, y, wx): n = np.array([y[1], -y[0]]) / (np.linalg.norm(y) + 1e-6); return np.array([[n[0] * wx, y[0], o[0]], [n[1] * wx, y[1], o[1]]], np.float64)
        if seen[k - 1] > .5: up, dn = f[10], f[152]; c = (f[33] + f[263]) / 2; y = (dn - up); B['head'] = mat(c, y, np.linalg.norm(y))
        else: c = p[:11].mean(0); y = sh - c; y = y / (np.linalg.norm(y) + 1e-6) * size * .36; B['head'] = mat(c, y, np.linalg.norm(y))
        x = p[11] - p[12]; y = hp - sh; wx = max(np.linalg.norm(x), .45 * size); B['torso'] = np.array([[x[0] / np.linalg.norm(x) * wx, y[0], sh[0]], [x[1] / np.linalg.norm(x) * wx, y[1], sh[1]]])
        for q, (a, b, c) in dict(l=(11, 13, 15), r=(12, 14, 16)).items(): B['ua_' + q] = mat(p[a], p[b] - p[a], size * .5); B['fa_' + q] = mat(p[b], (p[c] - p[b]), size * .5)
        for q, (a, b) in dict(l=(23, 25), r=(24, 26)).items(): B['th_' + q] = mat(p[a], p[b] - p[a], size * .8)
        return B, p, size

    def get(s, cid, k):
        """One Frame, a fresh handle on it each time (a material may change its colours)."""
        if (cid, k) not in s.got:
            while len(s.got) > 5: s.got.pop(next(iter(s.got)))
            s.got[cid, k] = s.make(cid, k)
        return Frame(**s.got[cid, k].__dict__)

    def make(s, cid, k):
        c = s.info[cid]; k = int(np.clip(k, 1, c['frames'])); im = None
        for d in range(12):
            im = frame(cid, k + d) if k + d <= c['frames'] else None
            if im is None: im = frame(cid, k - d)
            if im is not None: break
        a = np.asarray(im, np.float32); rgb, al = a[..., :3], a[..., 3] / 255; rgb0 = rgb; rgb = 255 * (1 - (1 - rgb / 255) ** c['lift']) if c.get('film') else rgb; h, w = al.shape; B, p, S = s.bones(cid, k); Y, X = np.mgrid[0:h, 0:w].astype(np.float32); F, seen = s.track(cid)[1][k - 1], s.track(cid)[2][k - 1]
        # -- how far each pixel is from each bone, in the bone's own thickness
        D = []; hc = B['head'][:, 2] - B['head'][:, 1] * .12; hr = np.linalg.norm(B['head'][:, 1])
        D.append(np.hypot(X - hc[0], Y - hc[1]) / (hr * .95)); t0, t1 = B['torso'][:, 2], B['torso'][:, 2] + B['torso'][:, 1] * 1.12; tw = np.linalg.norm(B['torso'][:, 0]); D.append(seg_d(X, Y, t0, t1) / (tw * .62))
        for q in 'lr':
            m, n = B['ua_' + q], B['fa_' + q]; D.append(seg_d(X, Y, m[:, 2], m[:, 2] + m[:, 1]) / (S * .17)); e = n[:, 1] / (np.linalg.norm(n[:, 1]) + 1e-6) * S * .34; D.append(seg_d(X, Y, n[:, 2], n[:, 2] + n[:, 1] + e) / (S * .155))
        for q in 'lr': m = B['th_' + q]; D.append(seg_d(X, Y, m[:, 2], m[:, 2] + m[:, 1] * 2.2) / (S * .25))
        D = np.stack(D, 0); near = D.min(0)
        # -- the matte: only what hangs together with the body; doors, lamps and the ball on the floor go
        lab = cv2.cvtColor(rgb / 255, cv2.COLOR_RGB2LAB); fm_ = bool(c.get('film')); door = (lab[..., 0] > 70) & (np.abs(lab[..., 1]) < 7) & (lab[..., 2] < 14) & (near > 1.05); ball = (lab[..., 1] > 24) & (lab[..., 2] > 18) & (Y > h * .78) & (np.minimum(D[3], D[5]) > 1.05)
        lo = Y > p[23:25, 1].max() + S * .35; al = al if fm_ else al * (near < np.where(lo, 1.35, 1.9)) * (1 - cv2.dilate((door | ball).astype(np.uint8), np.ones((5, 5), np.uint8)))
        wall = (lab[..., 0] > 56) & (lab[..., 1] < 11) & (D[0] < 1.9) & (Y < hc[1] + hr * .3); out_ = al < .5         # the wall seen between curls
        for _ in range(0 if fm_ else 7): out_ = out_ | (wall & (cv2.dilate(out_.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0))
        al = al if fm_ else al * (1 - (out_ & wall))
        if fm_:                                                                       # what stood behind his head and stuck to it: thin things above the hair go
            hn = np.min([np.hypot(X - q[0], Y - q[1]) for q in (B['fa_l'] @ [0, 1.15, 1], B['fa_r'] @ [0, 1.15, 1])], 0); r_ = 2 * int(max(3, hr * .30)) + 1; op = cv2.morphologyEx(al.astype(np.float32), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r_, r_))); up_ = (D[0] < 2.6) & (hn > S * .34) & (Y < hc[1] + hr * .2); al = np.where(up_, np.minimum(al, op), al)
        n, lb, st, _ = cv2.connectedComponentsWithStats((al > .4).astype(np.uint8)); keep = np.zeros(n, bool); keep[1:] = (st[1:, 4] == st[1:, 4].max()) | ((st[1:, 4] > 260) & (np.array([near[lb == i].min() for i in range(1, n)]) < .6)) if n > 1 else False
        al = al * cv2.dilate(keep[lb].astype(np.uint8), np.ones((3, 3), np.uint8)); hole = cv2.morphologyEx((al > .5).astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        raw = np.dstack([np.clip(rgb0, 0, 255), np.maximum(al, hole) * 255]); al = cv2.GaussianBlur(np.maximum(al, hole * .9), (0, 0), 1.3); al = np.clip((al - .62) / .3, 0, 1)            # a hair inside the edge: the bright wall never shows
        core = np.clip((cv2.GaussianBlur((al > .9).astype(np.float32), (0, 0), 1.6) - .72) / .2, 0, 1); q = cv2.GaussianBlur(core, (0, 0), 3) + 1e-4; fill = cv2.GaussianBlur(rgb * core[..., None], (0, 0), 3) / q[..., None]; ok = np.clip(q * 8, 0, 1)[..., None] * (1 - core[..., None]); img = rgb * (1 - ok) + fill * ok
        # -- what it is
        wear = WEAR.get(cid) or WEAR[(c['place'] + '_' if fm_ else '') + c['who']]; soft = cv2.cvtColor(cv2.bilateralFilter(img.astype(np.uint8), 7, 30, 5).astype(np.float32) / 255, cv2.COLOR_RGB2LAB); cost = {}
        for z, cs in wear.items(): cc = cv2.cvtColor(np.array([cs], np.float32) / 255, cv2.COLOR_RGB2LAB)[0]; cost[z] = np.min([((soft - q_) ** 2 * [.55, 1.3, 1.3]).sum(-1) for q_ in cc], 0)
        hand = np.min([np.hypot(X - q[0], Y - q[1]) for q in (B['fa_l'] @ [0, 1.28, 1], B['fa_r'] @ [0, 1.28, 1])], 0); hd_ = np.minimum(D[3], D[5]); cost[SKIN] = cost[SKIN] + (2500. * np.clip((lab[..., 2] - 25) / 8, 0, 1) if c['who'] == 'b' else 0) * (Y > p[23:25, 1].mean() - S * .1) + 4000. * ((Y > p[23:25, 1].mean() - S * .1) & (hand > S * .27) & (hd_ > .62))
        if fm_: cost[SKIN] = cost[SKIN] + 5000. * ((D[1] < .75) & (D[0] > 1.25) & (hand > S * .30) & (hd_ > .75))      # a print on a shirt
        head, neck = D[0], (Y - t0[1]); big = 4000.; arm = np.minimum(D[3], D[5]); cost[SKIN] = cost[SKIN] + big * ((head > 1.35) & (arm > 1.25) & ((D[2] > 1.1) & (D[4] > 1.1)) & (np.hypot(X - t0[0], Y - t0[1]) > S * .32))
        cost[HAIR] = cost[HAIR] + big * (head > 1.45); hip = p[23:25, 1].mean(); cost[LEGS] = cost[LEGS] + big * (Y < hip - S * .22) ; cost[TOP] = cost[TOP] + big * ((Y > hip + S * .28) | (head < .75))
        for z in (TOP, JACKET):
            if z in cost: cost[z] = cost[z] + big * ((Y < min(p[11, 1], p[12, 1]) - S * .16) & (arm > 1.2) & (np.minimum(D[2], D[4]) > 1.2))
        if JACKET in cost: cost[SKIN] = cost[SKIN] + 3000. * np.clip((7.5 - soft[..., 2]) / 3, 0, 1) * (head > 1.3)      # a shine on leather is grey, a hand is not
        if CAP in cost: cost[CAP] = cost[CAP] + big * ((head > 1.6) | (Y > hc[1] + hr * .25)); cost[HAIR] = cost[HAIR] + 160
        if JACKET in cost: cost[JACKET] = cost[JACKET] + big * ((Y > hip + S * .5) | (head < .85)); u_ = np.abs((X - t0[0]) * B['torso'][0, 0] + (Y - t0[1]) * B['torso'][1, 0]) / tw ** 2; cost[TOP] = cost[TOP] + 500 * (D[1] > .62) + (big * ((u_ > .16) | (Y > t0[1] + S * .5)) if c['who'] == 'b' else 0)
        if WOOL in cost: cost[WOOL] = cost[WOOL] + big * ((np.hypot(X - t0[0], Y - t0[1]) > S * (1.25 if fm_ else .62)) | (head < .62))
        if fm_ and c['who'] == 'b' and c['place'] in ('pla', 'gra', 'bas'):                # his long coat: to the knee, and the scarf no lower than the chest, never on a hand
            knee = hip + S * 1.05; cost[LEGS] = cost[LEGS] + big * (Y < knee); cost[JACKET] = cost[JACKET] - big * ((Y > hip + S * .5) & (Y < knee))
            if WOOL in cost: cost[WOOL] = cost[WOOL] + big * ((Y > t0[1] + S * .72) | (hand < S * .24))
        if fm_:
            if JACKET in cost: cost[TOP] = cost[TOP] + big * (Y > hip - S * .12)                                     # no shirt below a closed jacket
            if c['place'] == 'gra' and c['who'] == 'b': hand_ = (Y < hc[1] - hr * .72) & (np.abs(X - hc[0]) < hr * .95) & (seen > .5); cost[HAIR] = cost[HAIR] + big * ((head > 1.12) | hand_); cost[JACKET] = cost[JACKET] + big * hand_                   # short hair: what is above it is his raised hand
            if CAP not in cost and seen <= .5: cost[SKIN] = cost[SKIN] + 2600. * ((Y < hc[1] - hr * .42) & (head < 1.12))    # turned away: that is the top of his head
        if seen > .5:
            fm = np.zeros((h, w), np.uint8); cv2.fillPoly(fm, [F[OVAL].astype(np.int32)], 1); fm = cv2.erode(fm, np.ones((5, 5), np.uint8)); low = Y > min(F[105, 1], F[334, 1]); mth = F[[61, 291]].mean(0); jaw = np.linalg.norm(F[132] - F[361]) / 2; cost[HAIR] = cost[HAIR] + big * ((Y > F[152, 1] - hr * .12) | ((Y > mth[1]) & (np.abs(X - mth[0]) < jaw * .95))); side = (fm == 0) & (head < 1.5) & (Y < F[[132, 361], 1].mean()); cost[SKIN] = cost[SKIN] + (2500. if CAP not in cost else 500.) * side; cost[SKIN] = cost[SKIN] - 3000. * (fm.astype(np.float32) * low)
        else: cost[HAIR] = cost[HAIR] + big * (Y > hc[1] + hr * (.75 if not fm_ or c['place'] != 'bas' else -.1)); fm = (head < .55).astype(np.uint8)
        ids = list(cost); C = np.stack([cv2.GaussianBlur(np.minimum(cost[z], 6000).astype(np.float32), (0, 0), 1.6) for z in ids], -1); kind = np.array(ids, np.uint8)[C.argmin(-1)]; kind = cv2.medianBlur(kind, 7); bad = np.zeros((h, w), np.uint8)
        for z in ids:                                                                 # a print on a shirt or a mole is not a new kind of thing
            n, lb, st, _ = cv2.connectedComponentsWithStats(((kind == z) & (al > .4)).astype(np.uint8)); bad |= np.isin(lb, 1 + np.nonzero(st[1:, 4] < (160 if z == HAIR else 1400 if z == TOP and JACKET in cost else 420))[0]).astype(np.uint8)
        if bad.any(): _, lb = cv2.distanceTransformWithLabels(cv2.dilate(bad, np.ones((3, 3), np.uint8)), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); z_ = cv2.dilate(bad, np.ones((3, 3), np.uint8)) == 0; lut = np.zeros(lb.max() + 1, np.uint8); lut[lb[z_]] = kind[z_]; kind = lut[lb]
        hr_ = (kind == HAIR) & (al > .5); dark = (hr_ & (lab[..., 0] < 38)).astype(np.float32); q = cv2.GaussianBlur(dark, (0, 0), 5) + 1e-3; hc_ = cv2.GaussianBlur(img * dark[..., None], (0, 0), 5) / q[..., None]
        k_ = cv2.GaussianBlur((hr_ * np.clip((lab[..., 0] - 40) / 16, 0, 1)).astype(np.float32), (0, 0), 2)[..., None] * np.clip(q * 12, 0, 1)[..., None]; img = img * (1 - k_) + hc_ * k_      # light from the wall in the curls
        if fm_:                                                                       # hair one colour, light and shade kept: the wall behind shone through it
            t = (kind == HAIR) & (al > .5)
            if t.sum() > 60: mc = np.quantile(img[t], .35, 0); l_ = img.mean(-1); g_ = np.clip(l_ / max(8., float(np.median(l_[t]))), .5, 1.5)[..., None]; k_ = .75 * cv2.GaussianBlur((kind == HAIR).astype(np.float32), (0, 0), 1.2)[..., None]; img = img * (1 - k_) + np.clip(mc * g_, 0, 255) * k_
            if c['place'] == 'bas': img = cv2.GaussianBlur(cv2.bilateralFilter(img.astype(np.float32), 9, 40, 7), (0, 0), 2.2)      # the blocks of a night shot, blown up
        D[1] *= 1.12; D[0] *= np.where(np.isin(kind, [HAIR, CAP]), .3, 1); D[3] *= np.where(kind == SKIN, .7, 1); D[5] *= np.where(kind == SKIN, .7, 1); D[6:] *= np.where(kind == LEGS, .4, 2.); bone = D.argmin(0).astype(np.uint8)
        g = lambda z, i=cv2.INTER_CUBIC: cv2.resize(z, (W, H), interpolation=i)
        A = np.clip((cv2.GaussianBlur(g(al), (0, 0), 1.6) - .3) / .4, 0, 1); I = np.clip(g(img), 0, 255) / 255; I = tone(I * (np.array([.99, 1.03, .95], np.float32) if fm_ else 1)); K = [cv2.GaussianBlur(cv2.resize((kind == z).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR), (0, 0), 3) for z in ids]; KK = np.array(ids, np.uint8)[np.argmax(K, 0)]
        sc = np.array([W / w, H / h]); face = F * sc if seen > .5 else None; M = [np.vstack([B[b][0] * sc[0], B[b][1] * sc[1]]) for b in BONES]
        fine = cv2.GaussianBlur(g(fm.astype(np.float32), cv2.INTER_LINEAR), (0, 0), 14); hd = M[0]; hy, hx = np.mgrid[0:H, 0:W].astype(np.float32)
        return Frame(shades=fm_ and c['place'] + '_' + c['who'] in SHADES, raw=raw, cid=cid, k=k, img=I.astype(np.float32), a=A.astype(np.float32), kind=KK, bone=g(bone, cv2.INTER_NEAREST), M=M, size=S * 2, face=face, fine=np.maximum(fine, .8 * np.clip(1.5 - np.hypot(hx - hd[0, 2], (hy - hd[1, 2])) / (hr * 2 * .8), 0, 1)), wrist=[p[15] * sc, p[16] * sc], head=np.array([hd[0, 2], hd[1, 2]]), hr=hr * 2, joints=p * sc)


def tone(I):
    """The room was dim and warm: wall to white, a stop up, a little more colour."""
    I = I * np.array([.96, .985, 1.05], np.float32); I = np.clip(I * 1.16, 0, None); I = I * (1 + .1 * I) / (1 + .18 * I); g = I.mean(-1, keepdims=True); I = g + (I - g) * 1.18; return np.clip(I, 0, 1) ** .88


class Frame:
    """One picture to be painted. For a set, `bone` is 0 everywhere and M is one plain ruler."""
    def __init__(s, **k): s.__dict__.update(k); s.seed = k.get('seed') or ( 5 if k.get('cid', '')[-2:-1] == 'a' else 9)
    def carpet(s, gap, salt=40):
        """A plain grid that moves with the chest, for the spots between the limbs where no bone has a pin."""
        h, w = s.a.shape; ny, nx = int(h * 1.5 / gap), int(w * 1.5 / gap); n = nx * ny; r = hashes(n, s.seed * 100 + salt); j, i = np.divmod(np.arange(n), nx); o = s.M[min(1, len(s.M) - 1)][:, 2]; x, y = o[0] + (i + r[:, 0] - nx / 2) * gap, o[1] + (j + r[:, 1] - ny / 2) * gap; ok = (x >= 0) & (y >= 0) & (x < w - 1) & (y < h - 1); ok[ok] = s.a[y[ok].astype(int), x[ok].astype(int)] > .3
        return np.column_stack([x, y, np.full(n, math.pi / 2), np.ones(n), r, np.arange(n)])[ok].astype(np.float32)

    def points(s, gap, fine=None, salt=0):
        """Points pinned to the body, about `gap` pixels apart (`fine` on the face): x, y, angle of the bone, size, four numbers of its own that never change."""
        H_, W_ = s.a.shape; out = []
        ext = {0: (-.95, .95, -.95, 1.25), 1: (-1.25, 1.25, -.42, 1.5), 2: (-.5, .5, -.35, 1.25), 3: (-.5, .5, -.2, 2.1), 6: (-.5, .5, -.35, 2.6)}; ext[4] = ext[2]; ext[5] = ext[3]; ext[7] = ext[6]; U = s.size
        for b, M in enumerate(s.M):
            for lv in ((0, 1) if fine and b == 0 else (0,)):
                g = fine if lv else gap
                if len(s.M) == 1: x0, x1, y0, y1 = 0, W_, 0, H_; rx = ry = 1.
                else: x0, x1, y0, y1 = ext[b]; rx = U * {0: .4, 1: .8, 6: .8, 7: .8}.get(b, .5); ry = U * {0: .4, 1: 1., 6: .8, 7: .8}.get(b, .55)
                nx, ny = max(2, int((x1 - x0) * rx / g)), max(2, int((y1 - y0) * ry / (g * .866))); n = nx * ny; h = hashes(n, s.seed * 100 + b * 10 + lv + salt * 1000); j, i = np.divmod(np.arange(n), nx)
                u = x0 + (i + .25 + .5 * (j % 2) + .55 * (h[:, 0] - .5)) / nx * (x1 - x0); v = y0 + (j + .5 + .55 * (h[:, 1] - .5)) / ny * (y1 - y0)
                x, y = M[0, 0] * u + M[0, 1] * v + M[0, 2], M[1, 0] * u + M[1, 1] * v + M[1, 2]; xi, yi = np.round(x).astype(int), np.round(y).astype(int); ok = (xi >= 0) & (yi >= 0) & (xi < W_) & (yi < H_); xi, yi = np.clip(xi, 0, W_ - 1), np.clip(yi, 0, H_ - 1); ok &= (s.bone[yi, xi] == b) & (s.a[yi, xi] > .3)
                if fine and b == 0: f = s.fine[yi, xi] > .5; ok &= f if lv else ~f
                ang = math.atan2(M[1, 1], M[0, 1]); out.append(np.column_stack([x, y, np.full(n, ang), np.full(n, g / gap), h, np.arange(n) + b * 100000 + lv * 50000])[ok])
        return np.concatenate(out).astype(np.float32)


def art(img, a, reg, seed=1, fine=None):
    """A drawn set piece as a Frame, so it goes under the same brush as they do."""
    h, w = a.shape; return Frame(cid='', k=0, img=img.astype(np.float32), a=a.astype(np.float32), kind=reg, bone=np.zeros((h, w), np.uint8), M=[np.array([[1, 0, 0], [0, 1, 0]], float)], size=400., face=None, fine=np.zeros((h, w), np.float32) if fine is None else fine, seed=seed)
