#!/usr/bin/env python3
"""The film: the finished ride and the song, the first try, six asks one after the other over the same ride, the song again (street.json, street_prompts.md).
    film.py draw --hits hits.json --frames 0-50|3,90|300:4,860:6 --size 100 --spp 8 --out DIR     pictures  f_<frame>_<version>.jpg
    film.py join --parts DIR --voice guy_dry --have DIR --out DIR                                 the sweeps, the words, the sound -> mp4"""
import argparse, json, math, os, subprocess, sys, time
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); C = json.load(open(H + '/street.json')); FPS = C['fps']; N = round((C['end'] - C['start']) * FPS); K = {k: round((v - C['start']) * FPS) for k, v in C['cuts'].items() if k != 'hook'}; ORDER = list(K); SWEEP = 14; BEAT = C['beat']; TD, TV = K['drop'] / FPS, K['v0'] / FPS
# the words of the last part, confirmed by the band (lyrics_confirmed.json), and when each handful is sung
SUNG = [("I'M|CRYING", 86.71, 87.37), ("CAUSE WE|COULD", 87.37, 88.01), ("HAVE BEEN", 88.01, 88.61), ("SO MUCH|MORE", 88.61, 89.55), ("BABY GIRL", 89.55, 90.13), ("YOU THREW|IT AWAY", 90.13, 91.03), ("AND YOU'LL BE|REGRETTING THAT", 91.03, 92.09), ("FOR YOUR|LIFE", 92.09, 92.93), ("I DON'T|CARE", 92.93, 93.57), ("I DON'T|GIVE A F***", 93.57, 94.65), ("I DON'T|CARE", 94.65, 95.30)]


def shows(i):
    """Which versions frame i needs: [new] or [old, new] while the line sweeps."""
    s = [k for k in ORDER if K[k] <= i]
    if not s or s[-1] == 'drop': return [6]
    d = i - K[s[-1]]
    if s[-1] == 'v0': return [6, 0] if d < SWEEP else [0]
    if s[-1] == 'back': return [0]
    v = int(s[-1][1]); return [v - 1, v] if d < SWEEP else [v]


class Ride:
    """One ride for every version: how fast, how far, on which side; and the traffic, placed so that a car is passed on a beat."""
    def __init__(s):
        n = N + 90; t = np.arange(-30, n) / FPS; kt = [-1, 0, 2.2, TV + .3, TV + 1.6, TD - 6, TD - .5, TD + 1.2, N / FPS, n / FPS]; kv = [17, 17.5, 19, 17, 11, 15.5, 17, 20, 23.5, 23.5]; v = np.interp(t, kt, kv); v = np.convolve(np.pad(v, 12, mode='edge'), np.ones(25) / 25, 'valid'); s.t, s.v = t, v; s.y = 30 + np.cumsum(v) / FPS; s.y -= s.y[30] - 30
        b0 = C['start']; P = []; k = 1                                                          # (when, side)
        big = []
        for a, x in sorted(((a, x) for x, a in json.load(open(H + '/hits.json'))['snare']['on'] if x < TV - .3 or x > TD - .1), reverse=True): (big.append(x) if all(abs(x - q) > .74 for q in big) else None)
        while k * BEAT * 2 < N / FPS + 3: T = k * 2 * BEAT; T = T if TV - .1 < T < TD - .5 or T > N / FPS else -9; busy = T < TV - .2 or T > TD - .3; (P.append(T) if T > 0 and (busy or k % 2 == 0) else None); k += 1
        P = sorted([.05] + [T for T in P + big if T > .7]); P = [(T, 1 if j % 2 else -1) for j, T in enumerate(P) if j == 0 or T - P[j - 1] > .6]
        s.cars = []; pt, px = [-1.6, -.80], [0., -.95]
        for j, (T, q) in enumerate(P): s.cars.append(dict(T=T, x=q * 2.0, v=9.5 if q > 0 else -9., side=q)); pt.append(T); px.append(-q * (.95 if T < TV or T > TD - .3 else .75))
        pt.append(n / FPS + 1); px.append(0); from scipy.interpolate import PchipInterpolator; x = PchipInterpolator(pt, px)(t); g = np.exp(-(np.arange(-9, 10) / 4.) ** 2); s.x = np.convolve(np.pad(x, 9, mode='edge'), g / g.sum(), 'valid'); a = np.gradient(np.gradient(s.x, 1 / FPS), 1 / FPS); s.lean = np.clip(np.convolve(np.pad(a, 4, mode='edge'), np.ones(9) / 9, 'valid') / 9.8 * 1.35, -.62, .62); s.yaw = -np.gradient(s.x, 1 / FPS) / v * 1.6
        lag = np.zeros_like(s.x); c = 0.
        for i, q in enumerate(s.x): c += (q - c) * .13; lag[i] = c
        s.lag = lag
    def g(s, k, t): return np.interp(t, s.t, getattr(s, k))
    def car(s, c, t): return c['x'], float(s.g('y', c['T'])) + 1.2 + c['v'] * (t - c['T']), 0.
    def near(s, t): y = s.g('y', t); return [i for i, c in enumerate(s.cars) if -8 < s.car(c, t)[1] - y < 110]
    def hero(s, i): t = i / FPS; return dict(x=float(s.g('x', t)), y=float(s.g('y', t)), lean=float(s.g('lean', t)), yaw=float(s.g('yaw', t)), dive=.012 * math.sin(t * 31) * math.sin(t * 7), t=t, speed=float(s.g('v', t)))
    def eye(s, i, v):
        """The chase camera, the same in every version; version 6 has somebody's hands on it."""
        t = i / FPS; q = max(0, min(1, (t - TD + .4) / 1.5)); q = q * q * (3 - 2 * q); y = float(s.g('y', t)); back = 3.15 - .35 * q + .12 * math.sin(t * .9); x = float(s.g('lag', t)); e = [.62 * x + .10 * math.sin(.7 * t), y - back, 1.62 - .30 * q]; r = [math.radians(86.5 + 5.0 * q), -.22 * float(s.g('lean', t)), .10 * (float(s.g('lag', t)) - float(s.g('x', t)))]
        if v == 6: a = .55 + .45 * q; n = lambda f, p: math.sin(f * t + p) * math.sin(f * .37 * t + 2 * p); e[0] += .020 * a * n(23, 1); e[2] += .022 * a * n(27, 2); r[0] += .0065 * a * n(29, 3); r[1] += .010 * a * n(17, 4); r[2] += .0060 * a * n(21, 5)
        return e, r


class Song:
    def __init__(s, path): s.h = json.load(open(path))
    def env(s, k, t, fall): return max([a * math.exp(-(t - x) / fall) * min(1, (t - x) / .02 + .3) for x, a in s.h[k]['on'] if x <= t < x + 5 * fall] or [0])
    def lev(s, k, t): L = s.h[k]['level']; return L[min(len(L) - 1, max(0, int(t * 30)))]
    def state(s, i, v):
        """What the street does at frame i. Outside the two full-song parts it just stands there."""
        t = i / FPS; loud = v == 6 and (i < K['v0'] + SWEEP or i >= K['drop']); S = dict(loud=loud, k=0., n=0., glow={k: 1. for k in 'voice snare kick hat shop lamp bulb tail head room roomb'.split()}, car=[0, 0], lid=0, swing={}, level=np.where(np.random.default_rng(3).random((7, 12)) < .42, .5, .03), say={})
        if v >= 3: S['glow']['hat'] *= .82 + .18 * (math.sin(t * 47) * math.sin(t * 13.7) > -.35)
        if loud:
            k, n, q = s.env('kick', t, .16), s.env('snare', t, .20), s.env('hat', t, .07); vo = np.mean([s.lev('voice', t - d / 30) for d in range(3)]) if i >= K['drop'] else .35 + .65 * k; S['k'], S['n'] = k, n; S['glow'].update(voice=.45 + 1.1 * min(1, vo), kick=.60 + .9 * k, snare=.60 + 1.0 * n, hat=.75 + .5 * q, bulb=.7 + .8 * k, tail=.5 + 1.5 * n, head=.6 + 1.0 * n, room=.7 + .7 * k, roomb=.7 + .7 * n, lamp=.9 + .2 * k)
            S['car'] = [s.env('kick', t, .11), s.env('snare', t, .11)]; S['lid'] = s.env('snare', t, .09); S['swing'] = {'kick': k * math.cos(9 * t), 'snare': n * math.cos(9 * t + 1), 'hat': .3 * math.sin(3 * t)}; b = np.array(s.h['bands']); b = np.max([b[min(len(b) - 1, max(0, i - d))] * (1 - .13 * d) for d in range(6)], 0); r = (np.arange(7)[:, None] + .2) / 7; S['level'] = np.where(r < b[None] ** 1.2, 1.15, .045)
        T = C['start'] + t
        for j, (_w, a, b) in enumerate(SUNG): S['say']['gan%d' % j] = min(1, max(0, (T - a) / .05 + 1)) * (1. if T < b + .05 else .22) if T >= a - .05 and v == 6 else 0.
        return S


def lamps(txt):
    """A board's words in lamps: 144 x 44 of them, each a round dot."""
    im = Image.new('L', (144, 44), 0); d = ImageDraw.Draw(im); L = txt.split('|'); n = len(L); sz = 40
    while True:
        f = ImageFont.truetype(H + '/../../fonts/BarlowCondensed-Bold.ttf', sz); bb = [f.getbbox(x) for x in L]
        if max(b[2] - b[0] for b in bb) <= 136 and max(b[3] - b[1] for b in bb) <= (19 if n == 2 else 34): break
        sz -= 1
    [d.text(((144 - b[2] + b[0]) / 2 - b[0], (2 + 21 * j + (19 - b[3] + b[1]) / 2 if n == 2 else (44 - b[3] + b[1]) / 2) - b[1]), x, font=f, fill=255) for j, (x, b) in enumerate(zip(L, bb))]
    a = np.kron(np.asarray(im, np.float32) / 255, np.ones((8, 8), np.float32)); y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]] % 8 - 3.5; dot = np.clip(4.2 - np.hypot(x, y), 0, 1)[..., None]; return dot * (a[..., None] * np.array([1, .78, .36]) + (1 - a[..., None]) * np.array([.012, .009, .006]))


EXPO = {0: 1., 1: 1.0, 2: 1.8, 3: 2.0, 4: 2.0, 5: 2.0, 6: 2.0}


class Ripples:
    """Rings in the standing water: where the drops land, and a big one out of the wheel tracks on every kick when the street plays. The map repeats with the blocks."""
    def __init__(s, song): r = np.random.default_rng(8); s.song = song; import scene as S; s.S = S; s.shape = (int((S.Y1 - S.Y0) * S.PX), int((S.X1 - S.X0) * S.PX)); s.r = r.random((4200, 4))
    def __call__(s, i, y, loud):
        S = s.S; h = np.zeros(s.shape, np.float32); t = i / FPS; ph = s.r[:, 2] + t / .55; c = np.floor(ph); a = ph - c; f = lambda m: np.mod(np.sin(c * 12.9898 * m + s.r[:, 0] * 78.233 + s.r[:, 1] * 37.7 * m) * 43758.5453, 1.); X, Y = -4.6 + 9.2 * f(1.), y + .8 + 20 * f(1.7) ** 1.5; R, amp, wl = .02 + .17 * a, (1 - a) ** 1.5, np.full(len(a), .04)
        if loud:
            for x, k in s.song.h['kick']['on']:
                if x <= t < x + .6: g = [(q * 1.9, d) for d in np.arange(0, 62, 3.1) for q in (-1, 0, 1)]; X = np.r_[X, [p[0] for p in g]]; Y = np.r_[Y, [p[1] for p in g]]; R = np.r_[R, [.05 + 2.4 * (t - x)] * len(g)]; amp = np.r_[amp, [2.6 * k * (1 - (t - x) / .6) ** 1.5] * len(g)]; wl = np.r_[wl, [.15] * len(g)]
        for x, yy, r, m, w in zip(X, np.mod(Y - S.Y0, S.P), R, amp, wl):
            u, v, q = (x - S.X0) * S.PX, yy * S.PX, (r + 2 * w) * S.PX; a0, a1, b0, b1 = max(0, int(v - q)), min(h.shape[0], int(v + q) + 1), max(0, int(u - q)), min(h.shape[1], int(u + q) + 1)
            if a1 <= a0 or b1 <= b0: continue
            yy_, xx_ = np.ogrid[a0:a1, b0:b1]; d = (np.sqrt((yy_ - v) ** 2 + (xx_ - u) ** 2) / S.PX - r) / w; h[a0:a1, b0:b1] += (m * np.exp(-d * d * 2.2) * np.cos(d * 4.2)).astype(np.float32)
        return h


def place(x, y, lean=0, yaw=0, dive=0):
    """The 4 x 4 of something standing at x, y (Blender's YXZ order)."""
    c, s = math.cos, math.sin; Rx = np.array([[1, 0, 0], [0, c(dive), -s(dive)], [0, s(dive), c(dive)]]); Ry = np.array([[c(lean), 0, s(lean)], [0, 1, 0], [-s(lean), 0, c(lean)]]); Rz = np.array([[c(yaw), -s(yaw), 0], [s(yaw), c(yaw), 0], [0, 0, 1]]); m = np.eye(4); m[:3, :3] = Rz @ Rx @ Ry; m[:3, 3] = (x, y, 0); return m


def draw(a):
    import scene, lens, OpenEXR
    W, Hh = round(1080 * a.size / 100 / 2) * 2, round(1920 * a.size / 100 / 2) * 2; os.makedirs(a.out, exist_ok=True); t0 = time.time(); ride = Ride(); segs = math.ceil((ride.y[-1] + 50) / 62); st = scene.Street((W, Hh), a.spp, segs)
    cols = [((.62, .36, .03), 1), ((.06, .13, .36), 1), ((.52, .50, .46), 1), ((.42, .04, .03), 1), ((.05, .24, .17), 1)]; [st.car_at(cols[(j // 2) % 5][0], -1 if c['v'] > 0 else 1) for j, c in enumerate(ride.cars)]
    for j, (w, t1, t2) in enumerate(SUNG): st.gantry(j, float(ride.g('y', t2 - C['start'])) + 9., lamps(w))
    json.dump(dict(parts=int(st.parts), first=int(st.firstn + st.hero.n0), lights=int(st.lights), hero=int(st.hero.n), puddles=int(cv2.connectedComponents((st.pud > .5).astype(np.uint8))[0] - 1), drops=9000), open(a.out + '/count.json', 'w')); print('@ built %.0f s' % (time.time() - t0), open(a.out + '/count.json').read(), 'ride %.0f m, %d blocks, %d cars' % (ride.y[-61] - 30, segs, len(ride.cars)), flush=True)
    song = Song(a.hits); rip = Ripples(song); rain, spray = lens.Rain(), lens.Spray(); one = '-' not in a.frames
    want = [tuple(map(int, x.split(':'))) if ':' in x else (int(x), shows(int(x))[-1]) for x in a.frames.split(',')] if one else [] if '@' in a.frames else [(i, v) for i in range(*map(int, a.frames.split('-'))) for v in shows(i)]
    if '@' in a.frames: want = [(i, int(q.split('@')[0])) for q in a.frames.split(',') for i in range(*map(int, q.split('@')[1].split('-')))]           # version@from-to: the tips
    pud = cv2.GaussianBlur(st.pud, (0, 0), 6)
    def wetat(x, y): u, v = ((np.asarray(x) - scene.X0) * scene.PX).astype(int).clip(0, pud.shape[1] - 1), (np.mod(np.asarray(y) - scene.Y0, 62.) * scene.PX).astype(int).clip(0, pud.shape[0] - 1); return .35 + .65 * pud[v, u]
    todo = sorted(want, key=lambda q: (q[1], q[0])); keep = {}; tmp = '/dev/shm/sixasks_%d.exr' % os.getpid()
    for i, v in todo:
        lead = [] if one or v == 0 or (i - 1, v) in want else [j for j in (i - 2, i - 1) if j >= 0]                                               # two frames before, so the first one is as settled as the rest
        for j in lead + [i]:
            t1 = time.time(); st.state(v); S = song.state(j, v); st.play(S); t = j / FPS; h = ride.hero(j); e, r = ride.eye(j, v); st.pose(e, r); st.hero.pose(**h); near = ride.near(t)
            for q, c in enumerate(ride.cars):
                on = q in near; [setattr(o, 'hide_render', not on) for o in (*st.traffic[q].children, *st.first_cars[q].children)]
                if on: st.drive(q, ride.car(c, t))
            if v >= 5: st.rings(rip(j, e[1], S['loud']))
            st.render(tmp); f = OpenEXR.File(tmp); ch = {k: c for p in f.parts for k, c in p.channels.items()}; x = np.array(ch['ViewLayer.Combined'].pixels[..., :3], np.float32); Z = np.clip(np.array(ch['ViewLayer.Depth.Z'].pixels, np.float32), .05, 500.); who = np.rint(np.array(ch['ViewLayer.Object Index.X'].pixels)).astype(int); cam, old = lens.Cam(e, r, W, Hh), lens.Cam(*ride.eye(j - 1, v), W, Hh); t2 = time.time()
            p = ride.hero(j - 1); m = lambda now, then: then @ np.linalg.inv(now); mv = {1: m(place(h['x'], h['y'], h['lean'], h['yaw'], h['dive']), place(p['x'], p['y'], p['lean'], p['yaw'], p['dive'])), **{10 + q: m(place(*ride.car(ride.cars[q], t)), place(*ride.car(ride.cars[q], t - 1 / FPS))) for q in near}}
            if v and not one: x = keep.setdefault(v, lens.Settle())(x, Z, cam, who, mv)
            if j != i: continue
            if v >= 5:
                P, G = st.lamps(e[1], S['glow']); P = np.concatenate([P, [[h['x'], h['y'] - 1.1, .65], [h['x'], h['y'] + 2.5, .5]]]); G = np.concatenate([G, [[.35, .012, .006], [1.2, 1.0, .7]]])
                x = lens.mist(x, Z, cam, P, G); x = lens.steam(x, Z, cam, t, st.drains(e[1]), P, G, .06, .7 * S['car'][0]); wheel = lambda tk: np.stack([ride.g('x', tk), ride.g('y', tk) - .75, np.full(len(tk), .03)], 1); spray.water(x, Z, cam, old, t, wheel, lambda tk: wetat(ride.g('x', tk), ride.g('y', tk) - .75), P, G, .16, speed=h['speed'])
                for q in near:
                    c = ride.cars[q]; X, Y, _ = ride.car(c, t)
                    if 1 < Y - e[1] < 26:
                        for sd in (-.7, .7): sg = 1 if c['v'] > 0 else -1; spray.water(x, Z, cam, old, t + q * .37, lambda tk: np.stack([np.full(len(tk), X + sd), Y - sg * 1.3 + c['v'] * (tk - t - q * .37), np.full(len(tk), .03)], 1), lambda tk: np.full(len(tk), .8), P, G, .09, 1300, abs(c['v']) * sg)
                rain.draw(x, Z, cam, t, P, G, .085, old); hit = lambda tk: np.clip((np.abs(ride.g('lean', tk)) - .26) * 5, 0, 1) * (1 if v == 6 or 1 else 0) + (np.array([.9 * song.env('snare', q, .10) + .5 * song.env('kick', q, .07) for q in tk]) if S['loud'] else 0)
                foot = lambda tk: np.stack([ride.g('x', tk) + .30 * np.sign(ride.g('lean', tk)), ride.g('y', tk) - .25, np.full(len(tk), .02)], 1); spray.sparks(x, Z, cam, old, t, foot, hit, h['speed'])
            if v == 6: x = lens.camera(x, Z, cam, old, 3.3, who, mv)
            x = np.clip(x, 0, 1) ** (1 / 2.2) if v == 0 else lens.print_(x, EXPO[v]); cv2.imwrite('%s/f_%05d_%d.jpg' % (a.out, i, v), np.rint(x[..., ::-1] * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 97, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); print('@ %d v%d  render %.1f s  rest %.1f s' % (i, v, t2 - t1, time.time() - t2), flush=True)
    if os.path.exists(tmp): os.remove(tmp)


# -- words ----------------------------------------------------------------------------------------------------------------------------------------------------------
YEL = (255, 208, 60)
_F = {}
def text(im, xy, s, size, k, col=(255, 255, 255), anchor='mm', alpha=1., font='Poppins-Bold.ttf', strike=0.):
    """Clean bold type with a soft dark edge, so it reads over neon and over a blue sky."""
    if alpha <= 0 or not s: return
    f = _F.setdefault((font, round(size * k)), ImageFont.truetype(H + '/../../fonts/' + font, round(size * k))); bb = f.getbbox(s, anchor=anchor); p = round(size * .5 * k); x, y = round(xy[0] * k), round(xy[1] * k); box = (x + bb[0] - p, y + bb[1] - p, x + bb[2] + p, y + bb[3] + p); w, h = box[2] - box[0], box[3] - box[1]; o = (x - box[0], y - box[1]); M = Image.new('L', (w, h), 0); ImageDraw.Draw(M).text(o, s, font=f, fill=255, anchor=anchor, stroke_width=max(1, round(size * .03 * k))); sh = np.asarray(M, np.float32) / 255; sh = np.clip(cv2.GaussianBlur(sh, (0, 0), size * .11 * k) * 1.25 + sh * .55, 0, .86); im.paste((6, 6, 12), box, Image.fromarray((sh * 255 * alpha).astype(np.uint8))); T = Image.new('L', (w, h), 0); ImageDraw.Draw(T).text(o, s, font=f, fill=255, anchor=anchor); im.paste(col, box, T.point(lambda q: int(q * alpha)))
    if strike > 0: ImageDraw.Draw(im).line([(x + bb[0] - 14 * k, y + 4 * k), (x + bb[0] - 14 * k + (bb[2] - bb[0] + 28 * k) * strike, y + 4 * k)], fill=(255, 52, 44), width=max(2, round(8 * k)))


def dress(p, i, n, V, ride):
    """p: the finished picture, 8 bit. n: the counts of the scene. V: when each line is said."""
    im = Image.fromarray(p); k = im.width / 1080; s = [q for q in ORDER if K[q] <= i]; s = s[-1] if s else 'hook'; t = i / FPS; c = lambda x: format(x, ',')
    left = max(0., (N - 1 - i) / FPS + .1); text(im, (60, 345), 'cold in 0:%04.1f' % left, 50, k, YEL if left > 5 or int(t * 4) % 2 else (255, 80, 60), 'lm'); text(im, (1020, 345), '%d km/h' % round(float(ride.g('v', t)) * 3.6), 50, k, anchor='rm')
    A = dict(u1=('1/6', 'Procedural city', 'streets built from rules: %s parts' % c(n['parts'])), u2=('2/6', 'PBR materials', 'brick is rough, paint is not, metal rusts'), u3=('3/6', 'Emissive lighting', 'no sun. %s signs, windows and lamps' % c(n['lights'])), u4=('4/6', 'Wet roughness map', 'low spots turn into mirrors'), u5=('5/6', 'Particles and fog', 'rain, spray, sparks, air you can see'), u6=('6/6', 'Motion blur', 'the street smears, the scooter doesn\'t'))
    if s == 'hook': text(im, (540, 470), 'you asked claude for', 76, k); text(im, (540, 575), 'a pizza delivery', 116, k, YEL)
    elif s == 'v0':
        d = t - TV; text(im, (540, 465), 'but it gave you this', 84, k)
        if d > .95: text(im, (540, 590), '"make it look real"', 82, k, alpha=min(1, (d - .95) / .12), strike=min(1, max(0, (d - 2.3) / .25)))
    elif s == 'back': text(im, (540, 500), 'same pizza', 104, k)
    elif s == 'drop': text(im, (540, 1470), 'comment PIZZA for the 6 prompts', 44, k, alpha=min(1, max(0, (i - (N - 92)) / 6)), font='Inter-SemiBold.otf')
    else: a, b, l = A[s]; q = min(1, (i - K[s]) / 5); text(im, (540, 440), a, 50, k, YEL, alpha=q); text(im, (540, 522), b, 100 if len(b) < 16 else 88, k, alpha=q); text(im, (540, 615), l, 46, k, alpha=q, font='Inter-SemiBold.otf')
    W = (V.get(s) or [0, 0, None])[2] if s not in ('back', 'hook', 'drop') else None
    if W:
        t0 = V[s][0]; L, cur = [], []
        for w, x, _y in W:
            cur.append((w, x))
            if w[-1] in '.?!' or sum(len(q[0]) + 1 for q in cur) > 30: L.append(cur); cur = []
        if cur: L.append(cur)
        on = [l for l in L if t0 + l[0][1] - .05 <= t]
        if on and t < V[s][1] + .45 and not (s[0] == 'u' and len(on) == 1): text(im, (540, 1420), ' '.join(w for w, x in on[-1]).lower(), 58, k, font='Inter-SemiBold.otf')
    return np.asarray(im)


def join(a):
    import glob, lens
    os.makedirs(a.out, exist_ok=True); ride = Ride(); n = json.load(open(glob.glob(a.parts + '/count.json')[0])); V = json.load(open('%s/audio/mix_%s/mix.json' % (a.have, a.voice)))['voices']; g = lambda i, v: cv2.imread('%s/f_%05d_%d.jpg' % (a.parts, i, v))[..., ::-1]; h, w = g(0, 6).shape[:2]; k = w / 1080; mp4 = a.out + '/pizza.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (w, h), '-r', str(FPS), '-i', '-', '-i', '%s/audio/mix_%s/mix.flac' % (a.have, a.voice), '-map', '0:v', '-map', '1:a', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'slow', '-crf', str(a.crf), '-maxrate', '20M', '-bufsize', '30M', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-ar', '44100', '-movflags', '+faststart', '-shortest', mp4], stdin=subprocess.PIPE)
    for i in range(min(N, a.until or N)):
        s = shows(i); f = [g(i, v).astype(np.float32) / 255 for v in s]; f = [lens.grain(x, i, k) if v == 6 else x for x, v in zip(f, s)]; x = f[-1]
        if len(s) == 2:
            c = [q for q in ORDER if K[q] <= i][-1]; u = (i - K[c] + 1) / SWEEP; u = u * u * (3 - 2 * u); X = -40 * k + (w + 80 * k) * u; q = np.arange(w)[None, :, None]; m = np.clip(X - q, 0, 1); x = f[1] * m + f[0] * (1 - m); d = np.abs(q - X) / k; x = x + np.exp(-(d / 4.5) ** 2) * 1.2 + np.exp(-d / 26) * .30 * np.array([.85, .95, 1])
        x = dress(np.rint(np.clip(x, 0, 1) * 255).astype(np.uint8), i, n, V, ride); p.stdin.write(x.tobytes())
        if i % 100 == 0: print('@ joined', i, flush=True)
    p.stdin.close(); assert p.wait() == 0; json.dump(dict(frames=N, cuts=K, count=n), open(a.out + '/film.json', 'w'))


if __name__ == '__main__':
    q = argparse.ArgumentParser(); q.add_argument('do'); q.add_argument('--hits'); q.add_argument('--frames'); q.add_argument('--size', type=float, default=100); q.add_argument('--spp', type=int, default=8); q.add_argument('--out'); q.add_argument('--parts'); q.add_argument('--voice', default='guy_dry'); q.add_argument('--have'); q.add_argument('--until', type=int); q.add_argument('--crf', type=int, default=16); a = q.parse_args(); {'draw': draw, 'join': join}[a.do](a)
