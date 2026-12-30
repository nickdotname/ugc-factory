#!/usr/bin/env python3
"""@ascii.terminal.dreams, style `lyric3d` (2026-12-30, Dylan: "REALLY HIGH QUALITY ascii ones like the rubix and donut in this style"):
the lyricpic idea (studio/lyricpic_video.py) on solid things. Each word pops up as it is sung, breaks into letters, and the letters fly onto
a real 3D surface and stay on it: every one is a lit tile that turns with the object. The code underneath is the file that shapes it.

  donut   Silver and Gold: an iced donut of lyrics; "silver" and "gold" run round it, "make new friends" makes it two linked rings
  cube    Fixation: a scrambled cube; it jams on "stuck in my own head", and the lyrics read straight only when it is solved

    python studio/lyric3d_video.py donut|cube SEED OUT.mp4 [--frames sec,sec]"""
import importlib, json, math, os, re, subprocess, sys
import numpy as np, cv2
from numba import njit
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
W, H, FPS, SS = 1080, 1920, 30, 2; PY = 1216; OY = 380; OH = PY - OY; CX, CY = 510, 800 - OY; CAM = 6.2
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'; GW, GH = 40, 60; BG = np.array((7, 9, 16), 'f4')
CH = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'?.!*$ "
SHOW = dict(donut=dict(song='silver-and-gold', title='Silver and Gold', t0=63.10, t1=79.75, zoom=1640, tilt=.66), cube=dict(song='fixation', title='Fixation', t0=96.62, t1=109.45, zoom=1100, tilt=.52))
ease = lambda u: (lambda v: v * v * (3 - 2 * v))(np.clip(u, 0, 1)); norm = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def atlas():
    f = ImageFont.truetype(FONT, 58); a = np.zeros((len(CH), GH, GW), 'f4')
    for i, c in enumerate(CH): im = Image.new('L', (GW, GH)); ImageDraw.Draw(im).text((GW / 2, GH / 2 + 1), c, font=f, fill=255, anchor='mm'); a[i] = np.array(im, 'f4') / 255
    return a


@njit(cache=True)
def tiles(img, zb, P, U, V, Z, ZU, ZV, fg, bg, ch, solid, at):
    """Each tile a parallelogram: centre P, half-sides U and V (pixels), depth Z. Solid ones hide what is behind them; the others are bare letters."""
    h, w = zb.shape; gh, gw = at.shape[1:]
    for k in range(len(P)):
        px, py = P[k]; ux, uy = U[k]; vx, vy = V[k]; det = ux * vy - uy * vx
        if abs(det) < .3: continue
        ex = abs(ux) + abs(vx); ey = abs(uy) + abs(vy); x0 = max(0, int(px - ex)); x1 = min(w - 1, int(px + ex) + 1); y0 = max(0, int(py - ey)); y1 = min(h - 1, int(py + ey) + 1); g = at[ch[k]]; s = solid[k]
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                dx = x + .5 - px; dy = y + .5 - py; a = (dx * vy - dy * vx) / det; b = (dy * ux - dx * uy) / det
                if a < -1.02 or a > 1.02 or b < -1.02 or b > 1.02 or (s > 0 and Z[k] + a * ZU[k] + b * ZV[k] > zb[y, x]): continue
                gx = (a + 1) * .5 * (gw - 1); gy = (b + 1) * .5 * (gh - 1); gx = min(max(gx, 0.), gw - 1.001); gy = min(max(gy, 0.), gh - 1.001); i = int(gx); j = int(gy); fx = gx - i; fy = gy - j
                q = (g[j, i] * (1 - fx) + g[j, i + 1] * fx) * (1 - fy) + (g[j + 1, i] * (1 - fx) + g[j + 1, i + 1] * fx) * fy
                if s > 0:
                    zb[y, x] = Z[k] + a * ZU[k] + b * ZV[k]
                    for c in range(3): img[y, x, c] = bg[k, c] * (1 - q) + fg[k, c] * q
                elif q > .02:
                    for c in range(3): img[y, x, c] = max(img[y, x, c], fg[k, c] * q)


def rot(v, ax, a):
    c, s = math.cos(a), math.sin(a); i, j = (ax + 1) % 3, (ax + 2) % 3; o = v.copy(); o[..., i] = v[..., i] * c - v[..., j] * s; o[..., j] = v[..., i] * s + v[..., j] * c; return o


class Film:
    def __init__(s, kind, seed):
        s.kind = kind; s.__dict__.update(SHOW[kind]); s.d = os.path.join(HERE, 'songs', s.song); s.SC = importlib.import_module(kind + '_code'); s.rg = np.random.default_rng(seed); s.at = atlas(); s.n = int((s.t1 - s.t0) * FPS)
        with open(s.SC.__file__) as f: s.code = f.read().split('\n')
        import lyrics; W_ = lyrics.words(s.d, s.t0, s.t1, True) if kind == 'cube' else None
        with open(os.path.join(s.d, 'lines.json')) as f: L = json.load(f)
        raw = [(w[0], w[1]) for w in W_] if W_ else [(w, t) for _, l in L for w, t in l]; clean = lambda w: re.sub('(?i)fuck', 'F***', w).upper().strip(',."'); s.words = [(clean(w), t) for w, t in raw if s.t0 <= t < s.t1 - .2]; s.big = [s.word(w) for w, _ in s.words]
        with open(os.path.join(s.d, 'song.json')) as f: s.beats = np.array(json.load(f)['beat_times'])
        getattr(s, 'make_' + kind)()
        N = len(s.idx); r = s.rg.random(N); s.wi = np.minimum((s.order * .8 + r * .2) * s.land, s.land - 1).astype(int); s.start = np.array([t for _, t in s.words])[s.wi] - s.t0 + s.rg.uniform(.12, .40, N); s.start -= (s.wi == 0) * .30; s.src = np.zeros((N, 2)); s.wob = s.rg.uniform(-1, 1, (N, 2))
        for i in range(s.land):
            u = np.flatnonzero(s.wi == i); a = np.argwhere(s.big[i][0] > 128); p = a[s.rg.integers(0, len(a), len(u))]; o = s.big[i][1]; s.src[u] = np.stack([p[:, 1] + o[0], p[:, 0] + o[1]], 1)

    def word(s, w):
        z = min(170, int(900 / (len(w) * .6))); f = ImageFont.truetype(FONT, z); x0, y0, x1, y1 = f.getbbox(w); im = Image.new('L', (x1 - x0 + 4, y1 - y0 + 4)); ImageDraw.Draw(im).text((2 - x0, 2 - y0), w, font=f, fill=255); return np.array(im), (510 - im.width // 2, 308 - im.height // 2)

    def lyric(s): return ' '.join(w for w, _ in s.words) + ' '

    # ---- the donut
    def make_donut(s):
        rows = 40; ch = 2 * math.pi * .46 / rows; cw = ch * .70; T, F, I = [], [], []; txt = s.lyric()
        for r in range(rows):
            f = (r + .5) / rows * 2 * math.pi; m = int(round(2 * math.pi * (1 + .46 * math.cos(f)) / cw)); th = (np.arange(m) + .5) / m * 2 * math.pi; T.append(th); F.append(np.full(m, f)); I.append(np.array([CH.index(txt[(q + r * 23) % len(txt)]) if txt[(q + r * 23) % len(txt)] in CH else len(CH) - 1 for q in range(m)]))
        s.th, s.ph, s.idx = np.concatenate(T), np.concatenate(F), np.concatenate(I); N = len(s.th); s.order = ((s.th / 2 / math.pi + .5) % 1); s.land = 7
        s.hw = np.pi * (1 + .46 * np.cos(s.ph)) / np.array([len(t) for t in T]).repeat([len(t) for t in T]); s.hh = np.full(N, ch / 2); q = np.sin(s.ph) - (.12 + .16 * np.sin(5 * s.th) + .07 * np.sin(11 * s.th + 1)); s.ice = np.clip(q * 9, 0, 1); s.edge = np.exp(-(q * 7) ** 2)
        s.spr = (s.rg.random(N) < .10) & (q > .15); s.sc = np.array([(255, 255, 255), (90, 220, 255), (255, 226, 90), (130, 240, 150), (255, 140, 60)], 'f4')[s.rg.integers(0, 5, N)]

    def at_donut(s, t):
        T = s.t0 + t; w = {k: v for k, v in (('silver', 68.17), ('gold', 70.33), ('friends', 71.85), ('silver2', 76.83), ('gold2', 78.97))}; a = float(ease((T - w['friends']) / .75)); D = s.SC.donut; e = 1e-3
        x, y, z = D(s.th, s.ph); P = np.stack([x, y, z], 1); Ut = norm(np.stack(D(s.th + e, s.ph), 1) - P); Vt = norm(P - np.stack(D(s.th, s.ph + e), 1)); Nn = norm(np.cross(Vt, Ut)); Nn = Nn * np.sign((Nn * (P - np.stack([np.sin(s.th), 0 * s.th, np.cos(s.th)], 1))).sum(1))[:, None]
        dough = np.array((236, 160, 84), 'f4'); ice = np.array((255, 112, 176), 'f4'); col = dough + (ice - dough) * s.ice[:, None]; col = np.where(s.spr[:, None], s.sc, col); sv = np.array((206, 218, 236), 'f4'); go = np.array((255, 186, 48), 'f4'); m1 = s.SC.metal((s.th + 1) % (2 * math.pi), (T - w['silver']) / .7); m2 = s.SC.metal((s.th + 1) % (2 * math.pi), (T - w['gold']) / .7)
        gl = np.maximum(m1 * (1 - m1), m2 * (1 - m2)) * 4; A = col + (sv - col) * m1[:, None]; A = A + (go - A) * m2[:, None]; met = np.maximum(m1, m2); spin = t * .55 + .5 * a; S = 1 - .30 * a; out = []
        for k in range(2 if a > 0 else 1):
            o, n = s.SC.friends(*rot(P, 1, spin).T, 0.); R = lambda v: rot(v, 1, spin); p, u, v, nn = R(P), R(Ut), R(Vt), R(Nn)
            if k: q = lambda v: np.stack([v[:, 0], v[:, 2] * a + v[:, 1] * (1 - a), -v[:, 1] * a + v[:, 2] * (1 - a)], 1); p, u, v, nn = q(p), norm(q(u)), norm(q(v)), norm(q(nn))
            p = p + np.array([(.52 if k else -.52) * a, 0, 0]); c = A if k else A + (sv - A) * a; pop = 0
            for nm, kk in (('silver2', 0), ('gold2', 1)):
                if k == kk and T > w[nm]: pop = math.exp(-3.5 * (T - w[nm]))
            out.append((p * S * (1 + .10 * pop), u, v, nn, c, met, np.clip(gl + pop * .8, 0, 1), s.hw * S * (1 + .10 * pop), s.hh * S * (1 + .10 * pop)))
        yaw = .5 * math.sin(t * .5) * a; tl = s.tilt + .10 * math.sin(t * .9) + .06 * a
        cat = [np.concatenate(z) for z in zip(*out)]; w_ = lambda v: rot(rot(v, 1, yaw), 0, tl); return [w_(cat[0]), w_(cat[1]), w_(cat[2]), w_(cat[3])] + cat[4:], np.tile(s.idx, len(out)), np.tile(s.ao(), len(out)), np.ones(len(cat[0]), bool)

    def ao(s): return .55 + .45 * np.clip(.6 + np.cos(s.ph), 0, 1)

    # ---- the cube
    def make_cube(s):
        rows, cols = 5, 8; g = .90; hw, hh = g / cols / 2, g / rows / 2; txt = s.lyric().replace("'", ''); faces = [(0, 1), (0, -1), (1, 1), (1, -1), (2, 1), (2, -1)]; FC = [(255, 70, 74), (255, 138, 40), (250, 248, 240), (255, 214, 50), (60, 214, 122), (74, 140, 255)]; Q = []
        for f, (ax, sg) in enumerate(faces):
            n = np.zeros(3); n[ax] = sg; up = np.array([0, 1., 0]) if ax != 1 else np.array([0, 0, -1. * sg]); ri = np.cross(up, n)
            for a in range(3):
                for b in range(3):
                    slot = n + ri * (b - 1) + up * (1 - a); base = slot + n * .5
                    for i in range(rows):
                        for j in range(cols): c = txt[((a * rows + i) * 27 + b * cols + j + f * 31) % len(txt)]; Q.append((base + ri * (-g / 2 + (2 * j + 1) * hw) + up * (g / 2 - (2 * i + 1) * hh), ri, -up, n, slot, FC[f], CH.index(c) if c in CH else len(CH) - 1, hw, hh, 1))
        k = len(Q)
        for x in (-1, 0, 1):                                                     # the black bodies under the stickers
            for y in (-1, 0, 1):
                for z in (-1, 0, 1):
                    sl = np.array([x, y, z], float)
                    for ax, sg in faces: n = np.zeros(3); n[ax] = sg; up = np.array([0, 1., 0]) if ax != 1 else np.array([0, 0, -1. * sg]); ri = np.cross(up, n); Q += [(sl + n * .485 + ri * (a - 2) * .194 + up * (b - 2) * .194, ri, -up, n, sl, (30, 32, 42), len(CH) - 1, .097, .097, 0) for a in range(5) for b in range(5)]     # in pieces: one big flat one cuts into the letters
        s.P, s.U, s.V, s.N, s.slot, s.col = [np.array([q[i] for q in Q], float) for i in range(6)]; s.idx = np.array([q[6] for q in Q]); s.hw = np.array([q[7] for q in Q]); s.hh = np.array([q[8] for q in Q]); s.st = np.array([q[9] for q in Q], bool); s.land = 9
        s.order = np.clip((s.slot @ np.array([.2, -.5, .3]) + 1) / 2, 0, 1); b = s.beats[(s.beats > 98.9) & (s.beats < 103.4)]; s.jam = (103.53, 105.12); fast = np.linspace(105.12, 106.86, 8); s.mv = []; last = None
        for t in list(b) + [s.jam[0]] + list(fast):
            while True:
                m = (int(s.rg.integers(3)), int(s.rg.choice([-1, 0, 1])), int(s.rg.choice([-1, 1])))
                if m[0] != last: break
            last = m[0]; s.mv.append((t, m, .40 if t < 103.4 else .21 if t > 105.1 else None))
        X = [s.P, s.U, s.V, s.N, s.slot]; s.state = [None] * (len(s.mv) + 1); s.state[-1] = X
        for i in range(len(s.mv) - 1, -1, -1): ax, la, sg = s.mv[i][1]; s.state[i] = X = s.turned(X, ax, la, -sg * math.pi / 2, True)

    def turned(s, X, ax, la, ang, snap=False):
        o = [s.SC.twist(v, X[4], ax, la, ang) for v in X]
        if snap: o[4] = np.round(o[4])
        return o

    def at_cube(s, t):
        T = s.t0 + t; i = sum(1 for m in s.mv if m[0] <= T); X = s.state[max(0, i)]; hit = 0.
        if i:
            tm, (ax, la, sg), du = s.mv[i - 1]; u = (T - tm) / (du or 1); Y = s.state[i - 1]
            if du is None:
                ang = float(min(s.SC.click(min(1, u / .3)), .62)) if u < .12 else float(s.SC.stuck(T)); X = s.turned(Y, ax, la, sg * ang)
            elif u < 1:
                X = s.turned(Y, ax, la, sg * float(s.SC.click(u)))
        done = T > s.mv[-1][0] + .21; hit = math.exp(-3.2 * (T - s.mv[-1][0] - .21)) if done else 0.
        S = 1 + .05 * hit; jam = s.jam[0] <= T < s.jam[1]; yaw = -.62 + (t - .5) * .42 + (.02 * math.sin(T * 38) if jam else 0) + (1.2 * float(ease((T - 107.0) / 1.8)) if done else 0); tl = s.tilt + .12 * math.sin(t * .8); w = lambda v: rot(rot(v, 1, yaw), 0, tl)
        c = s.col.astype('f4') ; return [w(X[0]) * S * .80, w(X[1]), w(X[2]), w(X[3]), c, np.zeros(len(c)), hit * .7 * s.st, s.hw * S * .80, s.hh * S * .80], s.idx, np.ones(len(c)), s.st

    # ---- light, camera, letters in flight
    def scene(s, t):
        (P, U, V, N, col, met, glow, hw, hh), idx, ao, letter = getattr(s, 'at_' + s.kind)(t); n0 = len(s.idx); eye = np.array([0, 0, CAM]); vw = norm(eye - P); key = norm(np.array([-.55, .80, .62])); hv = norm(key + vw); soft, hard = s.SC.shine((N * key).sum(1), (N * hv).sum(1)) if s.kind == 'donut' else (.40 + .66 * np.clip((N * key).sum(1), 0, 1), np.clip((N * hv).sum(1), 0, 1) ** 30)
        rf = 2 * (N * vw).sum(1)[:, None] * N - vw; env = .5 + .5 * np.sin(rf[:, 1] * 5.2 + rf[:, 0] * 2.2 + .6); rim = np.clip(1 - (N * vw).sum(1), 0, 1) ** 3; li = soft * (1 - .45 * met) + met * (.62 * env ** 1.5 + .10); li = li * ao
        c = col * li[:, None] + 255 * (hard * (.35 + .5 * met))[:, None] + np.array((70, 110, 255)) * (rim * .30)[:, None]; c = c + (255 - c) * (glow * .55)[:, None]; fg = np.clip(c * 1.28 + 14, 0, 255); bg = np.clip(c * .44, 0, 255)
        if s.kind == 'cube': bg = np.where(letter[:, None], c * .46, c * .8); fg = np.where(letter[:, None], fg, 0)
        front = (N * vw).sum(1) > 0; k = s.zoom / (CAM - P[:, 2]); sc = np.stack([CX + P[:, 0] * k, CY - P[:, 1] * k], 1); j = lambda D, h: np.stack([D[:, 0], -D[:, 1]], 1) * (h * k)[:, None] + (sc - [CX, CY]) * (D[:, 2] * h / (CAM - P[:, 2]))[:, None]
        u, v = j(U, hw), j(V, hh); im = np.empty((OH * SS, W * SS, 3), 'f4'); im[:] = s.back(t); zb = np.full(im.shape[:2], 1e9, 'f4'); st = np.tile(s.start, len(P) // n0); q = (t - st) / .46; ok = (q >= 1) & front; f4 = lambda a: a.astype('f4'); boost = np.clip(1.6 - q, 0, .6) * .8 * (q >= 1); fg = np.clip(fg * (1 + boost[:, None]), 0, 255)
        tiles(im, zb, f4(sc[ok] * SS), f4(u[ok] * SS * 1.01), f4(v[ok] * SS * 1.01), f4(CAM - P[ok, 2]), f4(-U[ok, 2] * hw[ok]), f4(-V[ok, 2] * hh[ok]), f4(fg[ok]), f4(bg[ok]), idx[ok], np.ones(ok.sum(), int), s.at)
        gh = (q < 1) & front & letter; full = np.zeros(gh.sum(), int)
        if gh.any(): tiles(im, zb, f4(sc[gh] * SS), f4(u[gh] * SS), f4(v[gh] * SS), f4(CAM - P[gh, 2]), f4(0 * hw[gh]), f4(0 * hw[gh]), f4(col[gh] * .34 * li[gh, None] + 8), f4(bg[gh]), idx[gh], full, s.at)
        fl = (q > 0) & (q < 1) & letter; e = ease(q[fl])[:, None]; o = np.tile(s.src, (len(P) // n0, 1))[fl] - [0, OY]; wb = np.tile(s.wob, (len(P) // n0, 1))[fl]; arc = np.sin(np.pi * q[fl])[:, None]; pp = o * (1 - e) + sc[fl] * e + wb * arc * 110; fu = np.array([7., 0]) * (1 - e) + u[fl] * e; fv = np.array([0, 10.]) * (1 - e) + v[fl] * e; fc = 255 * (1 - e) + fg[fl] * e
        return im, (pp, fu, fv, fc, idx[fl])

    def back(s, t):
        if not hasattr(s, '_b'): y, x = np.mgrid[0:OH * SS, 0:W * SS].astype('f4') / SS; r = np.hypot((x - CX) / 560, (y - CY) / 470); s._b = BG + np.array((26, 30, 62) if s.kind == 'cube' else (44, 26, 46), 'f4') * (np.exp(-r ** 2 * 2.2)[..., None])
        return s._b

    def frame(s, i):
        t = i / FPS; T = s.t0 + t; im, fly = s.scene(t); out = np.full((H, W, 3), BG, 'f4'); out[OY:PY] = cv2.resize(im, (W, OH), interpolation=cv2.INTER_AREA); m = np.linspace(0, 1, 60)[:, None, None]; out[OY:OY + 60] = out[OY:OY + 60] * m + BG * (1 - m)
        j = max([q for q, (_, w) in enumerate(s.words) if w <= T + .02] or [0]); g, o = s.big[j]; q = T - s.words[j][1]; fade = 1. if q < .55 else max(0., 1 - (q - .55) / .25); w = s.words[j][0]; c = np.array((214, 226, 244) if w == 'SILVER' else (255, 196, 60) if w == 'GOLD' or q < .1 else (240, 246, 255), 'f4'); y0 = o[1] - int(14 * math.exp(-max(0, q) * 18)); a = out[y0:y0 + g.shape[0], o[0]:o[0] + g.shape[1]]; np.maximum(a, g[..., None].astype('f4') / 255 * c * fade, out=a)
        pp, fu, fv, fc, ix = fly; f4 = lambda a: a.astype('f4')
        if len(pp): tiles(out, np.zeros((H, W), 'f4'), f4(pp + [0, OY]), f4(fu), f4(fv), f4(np.zeros(len(pp))), f4(np.zeros(len(pp))), f4(np.zeros(len(pp))), f4(fc), f4(fc), ix, np.zeros(len(pp), int), s.at)
        gl = cv2.resize(cv2.GaussianBlur(cv2.resize(np.clip(out - 60, 0, 255), (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 6), (W, H)); im = Image.fromarray(np.clip(out + gl * .38, 0, 255).astype(np.uint8)); s.panel(im, t, w); return np.array(im)

    def panel(s, im, t, word):
        d = ImageDraw.Draw(im); ask = os.environ.get('CQ_ASK')                  # "comment DONUT for the code", over the last 5.5 s: only on a video whose word a DM really answers (cqdm/)
        if ask and t > s.n / FPS - 5.5:
            k = float(ease((t - s.n / FPS + 5.5) / .35)); a, w, b = re.match(r'(.*?)([A-Z]{3,})(.*)', ask).groups(); f = ImageFont.truetype(FONT, 38); x = 510 - f.getlength(ask) / 2; y = PY - 48 + 14 * (1 - k)
            for part, c in ((a, (240, 246, 255)), (w, (255, 196, 60)), (b, (240, 246, 255))): d.text((x, y), part, font=f, fill=tuple(int(BG[i] + (c[i] - BG[i]) * k) for i in range(3)), anchor='lm', stroke_width=4, stroke_fill=(7, 9, 16)); x += f.getlength(part)
        f = ImageFont.truetype(FONT, 27); d.rectangle((0, PY, W, H), fill=(15, 19, 29)); d.line((0, PY, W, PY), fill=(52, 60, 82), width=2); fit = lambda n: 24 + n * 16.25; T = s.t0 + t
        d.text((24, PY + 30), s.title + ' · Close Quarters', font=ImageFont.truetype(FONT, 25), fill=(178, 186, 208), anchor='lm'); d.text((24, PY + 72), '>>> sing(', font=f, fill=(150, 160, 185), anchor='lm'); d.text((fit(9), PY + 72), '"%s"' % word, font=f, fill=(255, 176, 74), anchor='lm'); d.text((fit(11 + len(word)), PY + 72), ')', font=f, fill=(150, 160, 185), anchor='lm')
        A = lambda n: next(k for k, l in enumerate(s.code) if l.startswith('def ' + n)); st = [(0, 'donut'), (65.9, 'shine'), (68.1, 'metal'), (71.8, 'friends')] if s.kind == 'donut' else [(0, 'spin'), (98.9, 'twist'), (101.4, 'click'), (103.5, 'stuck'), (105.1, 'twist')]; k = max(i for i, (a, _) in enumerate(st) if T >= a); a = st[k][0] or s.t0; l0 = A(st[k][1]); prev = A(st[k - 1][1]) if k else l0; top = prev + (l0 - prev) * float(ease((T - a) / .3)); end = next((i for i in range(l0 + 1, len(s.code)) if not s.code[i].strip()), len(s.code)); body = [i for i in range(l0, end) if not s.code[i].strip().startswith('#')]; hot = body[int((T - a) * 5) % len(body)]
        for i, line in enumerate(s.code):
            y = PY + 118 + (i - top) * 37
            if y < PY + 100 or y > H + 20: continue
            if i == hot: d.rectangle((0, y - 18, W, y + 18), fill=(36, 48, 74))
            x = 0
            for w in re.findall(r'#.*|"[^"]*"|\w+|\s+|[^\w\s]', line): c = (112, 128, 158) if w[0] == '#' else (255, 176, 74) if w[0] == '"' else (255, 124, 150) if w in ('def', 'return', 'if') else (120, 200, 255) if w in ('sin', 'cos', 'pi', 'clip', 'where', 'abs') else (170, 236, 190) if w[0].isdigit() else (226, 232, 246); d.text((fit(x), y), w, font=f, fill=c, anchor='lm'); x += len(w)


if __name__ == '__main__':
    F = Film(sys.argv[1], int(sys.argv[2])); out = sys.argv[3]
    if '--frames' in sys.argv: Image.fromarray(np.hstack([np.array(Image.fromarray(F.frame(int(float(x) * FPS))).resize((540, 960), Image.LANCZOS)) for x in sys.argv[-1].split(',')])).save(out); print(len(F.idx), ' '.join(w for w, _ in F.words)); sys.exit()
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-ss', str(F.t0), '-t', '%.4f' % (F.n / FPS), '-i', os.path.join(F.d, 'master.ogg'), '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-maxrate', '18M', '-bufsize', '36M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-af', 'volume=-2dB,afade=t=in:d=0.03,afade=t=out:st=%.2f:d=0.25' % (F.n / FPS - .25), '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(F.n): p.stdin.write(F.frame(i).tobytes())
    p.stdin.close(); sys.exit(p.wait())
