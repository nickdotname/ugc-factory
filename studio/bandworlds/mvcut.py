#!/usr/bin/env python3
"""The band's own music video taken apart, once, for studio/bandworlds_video.py `film`: each of the two cut out of every shot, and
each place as an empty plate.

    python studio/bandworlds/mvcut.py RVM.onnx ESRGAN.pth                 # writes studio/lofi/cache/bandfilm/ and mv.json; then `tar` and track.py

RVM.onnx: rvm_mobilenetv3_fp32.onnx from the RobustVideoMatting releases (used here as a tool; not in the repo, not needed at night).
SHOTS are the video's own shots in song seconds, found by its cuts (they all lie on eighth notes). Of every shot: who stands where,
fifteen cut-outs a second (540 x 960 RGBA webp, scaled up), and where each belongs in the 1280 x 720 picture. A plate is the median
of a place's steadied frames, so passers-by are gone. The sky is what is bright or plain and hangs from the top edge."""
import json, os, subprocess, sys
import numpy as np, cv2
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); FPS = 15; OUT = os.path.join(os.path.dirname(HERE), 'lofi', 'cache', 'bandfilm')
# id, place, from, to (song seconds), the two in the 480 x 270 picture, who is on the left
SHOTS = [('arc_a', 'arc', 140.60, 144.00, (190, 175, 430, 270), 'a'),      # only for the empty plate of the arch: too far away for faces, as are the shots at the Grande Arche
         ('arc_b', 'arc', 73.73, 75.47, (170, 180, 385, 270), 'a'), ('pla_a', 'pla', 75.47, 76.10, (185, 110, 320, 245), 'a'), ('pla_b', 'pla', 76.10, 76.73, (120, 105, 345, 270), 'b'), ('pla_c', 'pla', 76.73, 78.87, (150, 110, 330, 245), 'a'),
         ('bas_b', 'bas', 78.87, 81.47, (130, 180, 310, 270), 'a'), ('pla_d', 'pla', 81.47, 82.30, (130, 105, 370, 270), 'b'), ('pla_e', 'pla', 82.30, 85.73, (150, 95, 340, 245), 'a'), ('pla_f', 'pla', 85.73, 86.37, (110, 105, 375, 270), 'b'),
         ('pla_g', 'pla', 86.37, 87.00, (190, 105, 340, 245), 'a'), ('pla_h', 'pla', 87.00, 89.17, (110, 100, 390, 270), 'b'), ('pla_i', 'pla', 89.17, 90.47, (190, 105, 340, 245), 'a'), ('pla_j', 'pla', 90.47, 92.60, (110, 100, 380, 270), 'b'),
         ('pla_k', 'pla', 92.60, 93.23, (190, 105, 345, 245), 'a'), ('pla_l', 'pla', 93.23, 93.87, (150, 105, 375, 270), 'b'), ('pla_m', 'pla', 93.87, 94.50, (190, 105, 340, 245), 'a'), ('pla_n', 'pla', 94.50, 96.00, (130, 70, 375, 270), 'b'),
         ('pla_o', 'pla', 96.00, 96.67, (190, 105, 340, 245), 'a'), ('pla_p', 'pla', 96.67, 97.97, (110, 105, 375, 270), 'b'), ('pla_q', 'pla', 97.97, 99.47, (190, 100, 340, 245), 'a')]
# someone else walks through, right behind a hand: (x at the first frame, pixels a frame, half width, top, until frame) in the 1280 x 720 picture
PASSER = dict(arc_a=[(893, -5.1, 34, 570, 24)], arc_b=[(688, -.3, 26, 572, 99), (971, .1, 24, 600, 99)])


def read(t0, t1, clip, path):
    v = t0 - clip['offset']; r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % (v + .012), '-i', path, '-t', '%.3f' % (t1 - t0 + .1), '-vf', 'transpose=2,fps=%d' % FPS, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(-1, 720, 1280, 3)[:max(1, int((t1 - t0) * FPS + .01))]


def larger(model):
    """Four times the size with Real-ESRGAN's small general model (realesr-general-x4v3.pth, BSD-3): it sharpens what is there. No face
    model on purpose: those paint in a face of their own."""
    import torch, torch.nn as nn
    class Net(nn.Module):
        def __init__(s):
            super().__init__(); L = [nn.Conv2d(3, 64, 3, 1, 1), nn.PReLU(64)]
            for _ in range(32): L += [nn.Conv2d(64, 64, 3, 1, 1), nn.PReLU(64)]
            s.body = nn.ModuleList(L + [nn.Conv2d(64, 48, 3, 1, 1)]); s.up = nn.PixelShuffle(4)
        def forward(s, x):
            o = x
            for l in s.body: o = l(o)
            return s.up(o) + nn.functional.interpolate(x, scale_factor=4, mode='nearest')
    n = Net(); d = torch.load(model, map_location='cpu'); n.load_state_dict(d.get('params', d)); n.eval()
    def go(im):
        with torch.inference_mode(): o = n(torch.from_numpy(im.astype(np.float32).transpose(2, 0, 1)[None] / 255))[0].numpy().transpose(1, 2, 0)
        return np.clip(o * 255, 0, 255).astype(np.uint8)
    return go


def matte(S, F, box):
    """F: the crops, four times their size."""
    x0, y0, x1, y1 = box; h, w = y1 - y0, x1 - x0; up = min(4, 1000 / h); H, W = int(h * up) // 16 * 16, int(w * up) // 16 * 16; rec = [np.zeros((1, 1, 1, 1), np.float32)] * 4; A = []; n = min(8, len(F))
    for q, i in enumerate(list(range(n))[::-1] + list(range(len(F)))):                 # once backwards first, so the model knows them by the first frame
        c = cv2.resize(F[i], (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; o = S.run(None, dict(src=c.transpose(2, 0, 1)[None], r1i=rec[0], r2i=rec[1], r3i=rec[2], r4i=rec[3], downsample_ratio=np.array([.4], np.float32))); rec = o[2:]
        if q >= n: A.append(cv2.resize(o[1][0, 0], (w * 4, h * 4), interpolation=cv2.INTER_LINEAR))
    return A


def two(A, left):
    """The two biggest figures of each frame, followed from frame to frame: [(mask left, mask right)] (None where one is not there)."""
    out = []; last = None
    for a in A:
        s = cv2.resize(a, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); n, l, st, c = cv2.connectedComponentsWithStats((s > .3).astype(np.uint8)); big = sorted((i for i in range(1, n) if st[i][4] > 350), key=lambda i: -st[i][4] * (1 if last is None else np.exp(-min(abs(c[i][0] - x) for x in last) / 40)))[:2]; big = sorted(big, key=lambda i: c[i][0])
        if len(big) < 2: out.append(out[-1] if out else (None, None)); continue
        last = [c[i][0] for i in big]; r = []
        for i in big:
            m = (l == i).astype(np.uint8); near = cv2.dilate(m, np.ones((13, 13), np.uint8))                 # and what little hangs beside it: a hand the matte lost for a moment
            for j in range(1, n):
                if j not in big and 6 < st[j][4] < 40 and (near[l == j] > 0).any(): m |= (l == j).astype(np.uint8)
            r.append(a * cv2.resize(cv2.dilate(m, np.ones((3, 3), np.uint8)).astype(np.float32), a.shape[::-1], interpolation=cv2.INTER_LINEAR).clip(0, 1))
        out.append(tuple(r))
    return out


def steady(F, Ms):
    """Every frame, and the mask of the two in it, moved onto the first."""
    g = lambda f: cv2.resize(cv2.cvtColor(f, cv2.COLOR_RGB2GRAY), (640, 360))[:235]; a = g(F[0]); o, om = [F[0]], [Ms[0]]
    for f, m in zip(F[1:], Ms[1:]):
        M = np.eye(2, 3, dtype=np.float32)
        try: _, M = cv2.findTransformECC(a, g(f), M, cv2.MOTION_EUCLIDEAN, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 1e-4), None, 5)
        except cv2.error: continue
        M[:, 2] *= 2; fl = cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP; o.append(cv2.warpAffine(f, M, (1280, 720), flags=fl, borderMode=cv2.BORDER_REPLICATE)); om.append(cv2.warpAffine(m, M, (1280, 720), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP, borderValue=1))
    return np.stack(o), np.stack(om)


def main(model, sr):
    import onnxruntime as ort, mv_lib
    so = ort.SessionOptions(); so.intra_op_num_threads = 2; S = ort.InferenceSession(model, so); clip = mv_lib.clips_for('wont-be-the-same-again')[0]; path = mv_lib.fetch(clip); os.makedirs(OUT, exist_ok=True); big = larger(sr); info = dict(song='wont-be-the-same-again', video=clip['id'], fps=FPS, shots=[], clips=[]); plates = {}
    for id, place, t0, t1, b, left in SHOTS:
        F = read(t0, t1, clip, path); box = [min(m, int(v * 8 / 3)) for v, m in zip(b, (1280, 720, 1280, 720))]; X4 = [big(f[box[1]:box[3], box[0]:box[2]]) for f in F]; A = matte(S, X4, box)
        for i, a in enumerate(A):
            for x, v, hw, y, last in PASSER.get(id, ()):
                if i < last: a[max(0, (y - box[1]) * 4):, max(0, int((x + v * i - hw - box[0]) * 4)):max(0, int((x + v * i + hw - box[0]) * 4))] = 0
        T = two(A, left); st = max(1, len(F) // 14)
        if place not in plates: plates[place] = []
        if place != 'arc' or id == 'arc_a':
            for i in range(0, len(F), st): m = np.zeros((720, 1280), np.uint8); m[box[1]:box[3], box[0]:box[2]] = cv2.resize(A[i], (box[2] - box[0], box[3] - box[1]), interpolation=cv2.INTER_AREA) > .02; plates[place].append((F[i].copy(), cv2.dilate(m, np.ones((23, 23), np.uint8))))
        if id == 'arc_a': continue
        shot = dict(id=id, place=place, t0=t0, t1=t1, who=[]); B4 = np.array(box) * 4
        for j, who in enumerate((left, 'b' if left == 'a' else 'a')):
            M = [t[j] for t in T]; un = np.max([m for m in M if m is not None], 0) > .4; ys, xs = np.nonzero(un.any(1))[0], np.nonzero(un.any(0))[0]; X0, X1, Y0, Y1 = [v / 4 for v in (xs[0] + B4[0], xs[-1] + B4[0], ys[0] + B4[1], ys[-1] + B4[1])]; cut = Y1 > 716
            s = min(900 / (Y1 - Y0), 520 / (X1 - X0)); ox, oy = 270 - (X0 + X1) / 2 * s, (960 if cut else 940) - (720 if cut else Y1) * s; cid = 'bf_%s_%s' % (id, who); d = os.path.join(OUT, cid); os.makedirs(d, exist_ok=True)
            tops, cx, lum = [], [], []
            for f, m in zip(F, M):
                yy, xx = np.nonzero(m > .4)
                if not len(yy): tops.append(tops[-1] if tops else 0); cx.append(cx[-1] if cx else 640.); continue
                t = np.quantile(yy, .004); hd = yy < t + .2 * (yy.max() - t); tops.append(t / 4 + box[1]); cx.append(round(float(np.median(xx)) / 4 + box[0], 1)); px = f[np.clip(yy[hd][::9] // 4 + box[1], 0, 719), np.clip(xx[hd][::9] // 4 + box[0], 0, 1279)].astype(float) @ [.3, .59, .11] / 255; lum.append(np.quantile(px, .8))
            top = round(float(np.median(tops)), 1); h_ = round((720 if cut else Y1) - top, 1); lift = round(float(np.clip(.60 / max(.05, np.median(lum)), 1., 3.2)), 2)
            for k, (f, m) in enumerate(zip(X4, M)):
                A = np.float32([[s / 4, 0, ox + box[0] * s], [0, s / 4, oy + box[1] * s]]); im = cv2.warpAffine(cv2.GaussianBlur(f, (0, 0), max(.01, 1.6 / s)) if s < 3 else f, A, (540, 960), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); al = cv2.warpAffine(m, np.float32([[s / 4, 0, ox + box[0] * s], [0, s / 4, oy + box[1] * s]]), (540, 960), flags=cv2.INTER_LINEAR)
                near = cv2.dilate((al > .02).astype(np.uint8), np.ones((31, 31), np.uint8)); im = np.where(near[..., None] > 0, im, 128); Image.fromarray(np.dstack([im, np.clip((al - .06) / .86, 0, 1) * 255]).astype(np.uint8), 'RGBA').save(os.path.join(d, '%04d.webp' % (k + 1)), 'WEBP', quality=74, alpha_quality=70, method=5)
            shot['who'].append(dict(clip=cid, who=who, s=round(s, 4), x=round(ox, 2), y=round(oy, 2), cut=bool(cut), h=h_, top=top, cx=cx, lift=lift)); info['clips'].append(dict(id=cid, song=info['song'], offset=t0, frames=len(F), fps=FPS, who=who, place=place, lift=lift, film=True))
        info['shots'].append(shot); print(id, len(F), [(w['who'], w['s'], w['cut']) for w in shot['who']], flush=True)
    for p, G in plates.items():
        F, Ms = steady([f for f, _ in G], [m for _, m in G]); X = np.where(Ms[..., None] > 0, np.nan, F.astype(np.float32)); hole = (Ms > 0).all(0); X[:, hole] = 128; Z = np.nan_to_num(np.nanmedian(X, 0)).astype(np.uint8)
        if hole.any(): Z = cv2.inpaint(Z, cv2.dilate(hole.astype(np.uint8), np.ones((5, 5), np.uint8)), 9, cv2.INPAINT_TELEA)
        Image.fromarray(Z).save(os.path.join(OUT, 'plate_%s.webp' % p), 'WEBP', quality=92); print('plate', p, len(G), 'never seen empty: %.1f%%' % (100 * hole.mean()), flush=True)
    json.dump(info, open(os.path.join(HERE, 'film.json'), 'w'), indent=0)


if __name__ == '__main__': main(*sys.argv[1:3])
