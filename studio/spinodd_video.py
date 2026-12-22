#!/usr/bin/env python3
"""A pool full of rubber ducks, and one of them turns the wrong way (rotation.illusions, style `spinodd`).

    python studio/spinodd_video.py SONG_DIR SEED OUT.mp4               (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/spinodd_video.py SONG_DIR SEED SHEET.png --frames 0,20,60

About a hundred bath toys float edge to edge on a sunlit pool, seen from above, every one turning on the spot at the same
speed the same way round, but for one. Nothing is asked and nothing is answered: the line on frame 0 says what is
wrong, the clip is whole turns over whole bars (about 6 s) and starts again without a seam, and the odd one is only in the
recipe (`plan.answer`). The idea of one wrong turner among many is common to puzzle pages (8bit.tests has its own flat, pixel
one, `oddone`); the toys, the pool and the light are ours, ray marched here from distance fields (numba).
Knobs: thing (the toy), water (the pool's light), field (how the starting angles run across the pool).
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from numba import njit, prange

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
ANGLES = 120                             # drawings of the toy round one turn
THINGS = {'duck': 'ducks', 'flamingo': 'flamingos', 'boat': 'boats'}
FIELDS = ['wave', 'swirl', 'scatter']
# deep water, shallow water, the light's net on the floor, the shadow's strength, light on the toys
WATERS = {'day': ((14, 142, 178), (70, 206, 214), (232, 255, 246), 0.42, (1.0, 1.0, 1.0)),
          'peach': ((222, 96, 116), (252, 168, 146), (255, 240, 206), 0.34, (1.03, 0.97, 0.94)),
          'night': ((16, 26, 92), (40, 84, 186), (128, 214, 255), 0.50, (0.86, 0.92, 1.10))}
SAY = ['{n} {things}.\nOne turns the wrong way.', 'One of these {things}\nis turning the wrong way.', 'They all turn the same way.\nOne does not.']
PX, PY = 135, 117                        # the lattice's steps
TEXT = (215, 445)                        # the band of open water the words stand on
SAFE = (560, 1380)                       # the odd one's rows: clear of the words and of Instagram's own


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


# ------------------------------------------------------------------------------------------------- the toys
@njit(cache=True, fastmath=True)
def _ell(x, y, z, a, b, c):
    k0 = math.sqrt((x / a) ** 2 + (y / b) ** 2 + (z / c) ** 2); k1 = math.sqrt((x / a / a) ** 2 + (y / b / b) ** 2 + (z / c / c) ** 2)
    return k0 * (k0 - 1.0) / (k1 + 1e-9)


@njit(cache=True, fastmath=True)
def _smin(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


@njit(cache=True, fastmath=True)
def _cap(x, y, z, ax, ay, az, bx, by, bz, r):
    px, py, pz = x - ax, y - ay, z - az; qx, qy, qz = bx - ax, by - ay, bz - az
    h = min(1.0, max(0.0, (px * qx + py * qy + pz * qz) / (qx * qx + qy * qy + qz * qz)))
    return math.sqrt((px - qx * h) ** 2 + (py - qy * h) ** 2 + (pz - qz * h) ** 2) - r


@njit(cache=True, fastmath=True)
def _box(x, y, z, a, b, c, r):
    qx, qy, qz = abs(x) - a + r, abs(y) - b + r, abs(z) - c + r
    return math.sqrt(max(qx, 0.0) ** 2 + max(qy, 0.0) ** 2 + max(qz, 0.0) ** 2) + min(max(qx, max(qy, qz)), 0.0) - r


@njit(cache=True, fastmath=True)
def _toy(kind, x, y, z):
    """(distance, material) of the toy at a point: it looks along +z, y is up, the water is y = 0."""
    s = abs(x)
    if kind == 0:                                                             # the duck
        d = _ell(x, y - 0.20, z + 0.06, 0.47, 0.33, 0.60); d = _smin(d, _ell(x, y - 0.40, z + 0.62, 0.20, 0.13, 0.22), 0.26)
        w = _ell(s - 0.41, y - 0.30, z + 0.10, 0.12, 0.19, 0.34); w = _smin(w, _ell(s - 0.44, y - 0.38, z + 0.42, 0.07, 0.10, 0.14), 0.12); d = _smin(d, w, 0.05)
        d = _smin(d, _ell(x, y - 0.72, z - 0.34, 0.31, 0.30, 0.31), 0.16); m = 0
        b = _smin(_ell(x, y - 0.67, z - 0.68, 0.18, 0.055, 0.19), _ell(x, y - 0.61, z - 0.63, 0.14, 0.05, 0.15), 0.03)
        if b < d: d = b; m = 1
        e = _ell(s - 0.17, y - 0.83, z - 0.55, 0.062, 0.075, 0.062)
        if e < d: d = e; m = 2
        return d, m
    if kind == 1:                                                             # the flamingo: a swimming ring with a neck
        q = math.sqrt(x * x + (z + 0.10) ** 2) - 0.46; d = math.sqrt(q * q + (y - 0.13) ** 2) - 0.21; m = 0
        d = _smin(d, _ell(x, y - 0.34, z + 0.72, 0.13, 0.16, 0.16), 0.12)
        nk = _cap(x, y, z, 0.0, 0.2, 0.40, 0.0, 0.62, 0.52, 0.115); nk = _smin(nk, _cap(x, y, z, 0.0, 0.62, 0.52, 0.0, 0.98, 0.36, 0.105), 0.10)
        d = _smin(d, nk, 0.12); d = _smin(d, _ell(x, y - 1.04, z - 0.42, 0.155, 0.15, 0.19), 0.08)
        b = _cap(x, y, z, 0.0, 1.03, 0.58, 0.0, 0.99, 0.72, 0.075)
        if b < d: d = b; m = 3
        b = _cap(x, y, z, 0.0, 0.98, 0.73, 0.0, 0.86, 0.82, 0.062)
        if b < d: d = b; m = 2
        e = _ell(s - 0.13, y - 1.09, z - 0.49, 0.035, 0.045, 0.045)
        if e < d: d = e; m = 2
        return d, m
    # the tug: a hull with a pointed bow, a cabin, a funnel
    wd = 0.40 * math.sqrt(max(0.02, 1.0 - max(0.0, (z + 0.05) / 0.92) ** 2.2)) if z > -0.05 else 0.40
    hy = 0.14 + 0.10 * max(0.0, z) ** 2; d = _box(x, y - hy, z - 0.02, wd, 0.24, 0.82, 0.09) * 0.72; m = 4
    if d < 0.02 and y > hy + 0.17: m = 3
    inner = _box(x, y - hy - 0.26, z - 0.02, wd - 0.085, 0.10, 0.70, 0.03) * 0.72
    if -inner > d: d = -inner; m = 5
    c = _box(x, y - 0.50, z + 0.02, 0.23, 0.24, 0.24, 0.05)
    if c < d: d = c; m = 3
    c = _box(x, y - 0.77, z + 0.02, 0.28, 0.045, 0.29, 0.03)
    if c < d: d = c; m = 6
    c = _cap(x, y, z, 0.0, 0.3, -0.48, 0.0, 0.86, -0.48, 0.12)
    if c < d: d = c; m = 1 if y < 0.72 else 2
    return d, m


MAT = np.array([[1.00, 0.80, 0.10], [1.00, 0.42, 0.06], [0.06, 0.06, 0.09], [0.98, 0.96, 0.92], [0.90, 0.16, 0.14], [0.76, 0.50, 0.28], [0.12, 0.36, 0.66]], np.float64)


@njit(cache=True, parallel=True, fastmath=True)
def _march(kind, n, angs, mat, tilt, scale, L):
    """angs x n x n x 4: lit colour and cover of the toy, one picture per angle, seen from `tilt` above the water."""
    out = np.zeros((len(angs), n, n, 4), np.float32); ct, st = math.cos(tilt), math.sin(tilt); vx, vy, vz = 0.0, st, ct         # towards the camera
    hx, hy, hz = L[0] + vx, L[1] + vy, L[2] + vz; q = 1 / math.sqrt(hx * hx + hy * hy + hz * hz); hx *= q; hy *= q; hz *= q
    for a in prange(len(angs)):
        ca, sa = math.cos(angs[a]), math.sin(angs[a])
        def_ = 0.0015
        for j in range(n):
            for i in range(n):
                u = (i + 0.5 - n / 2) / (n / 2) * scale; v = -(j + 0.5 - n / 2) / (n / 2) * scale + 0.30
                ox, oy, oz = u + 3 * vx, v * ct + 3 * vy, -v * st + 3 * vz; t = 0.0; hit = False; m = 0
                for _ in range(90):
                    px, py, pz = ox - t * vx, oy - t * vy, oz - t * vz
                    if py < 0: break                                          # under water: cut at the line
                    d, m = _toy(kind, px * ca - pz * sa, py, px * sa + pz * ca)
                    if d < def_: hit = True; break
                    t += d * 0.9
                    if t > 6: break
                if not hit: continue
                X, Z = px * ca - pz * sa, px * sa + pz * ca; e = 0.004
                gx = _toy(kind, X + e, py, Z)[0] - _toy(kind, X - e, py, Z)[0]; gy = _toy(kind, X, py + e, Z)[0] - _toy(kind, X, py - e, Z)[0]; gz = _toy(kind, X, py, Z + e)[0] - _toy(kind, X, py, Z - e)[0]
                q = 1 / math.sqrt(gx * gx + gy * gy + gz * gz + 1e-12); nx, ny, nz = (gx * ca + gz * sa) * q, gy * q, (-gx * sa + gz * ca) * q
                nl = max(0.0, nx * L[0] + ny * L[1] + nz * L[2]); sh = 1.0; t2 = 0.03
                for _ in range(28):                                           # its own soft shadow
                    qx, qy, qz = px + nx * 0.01 + t2 * L[0], py + ny * 0.01 + t2 * L[1], pz + nz * 0.01 + t2 * L[2]
                    d = _toy(kind, qx * ca - qz * sa, qy, qx * sa + qz * ca)[0]; sh = min(sh, 9 * d / t2)
                    if sh < 0.01 or t2 > 1.6: break
                    t2 += max(0.02, d)
                sh = max(0.0, sh); ao = 1.0
                for w in (0.08, 0.2):
                    qx, qy, qz = px + nx * w, py + ny * w, pz + nz * w; ao -= 0.38 * max(0.0, w - _toy(kind, qx * ca - qz * sa, qy, qx * sa + qz * ca)[0]) / w
                sky = (0.42 + 0.20 * ny) * max(0.2, ao); hh = max(0.0, nx * hx + ny * hy + nz * hz); fr = (1 - max(0.0, nx * vx + ny * vy + nz * vz)) ** 3
                sp = 0.75 * hh ** 70 * sh + 0.10 * hh ** 9 * sh
                bounce = 0.16 * max(0.0, 1 - ny) * math.exp(-3 * py)          # the pool's light coming back up at the waterline
                for c in range(3):
                    al = mat[m, c]; out[a, j, i, c] = al * (0.86 * nl * sh + sky) + al * al * 0.10 + sp + 0.16 * fr * (0.7 + 0.15 * c) + bounce * (0.3 + 0.35 * (c > 0))
                out[a, j, i, 3] = 1.0
    return out


LIGHT = np.array([-0.52, 0.76, 0.39]); LIGHT = LIGHT / np.linalg.norm(LIGHT)
SCALE = {'duck': 1.02, 'flamingo': 1.10, 'boat': 1.06}
TOY_PX = 164                             # a drawing's side; the toy itself fills about 80 % of a lattice step


def drawings(thing, tint):
    q = 2; mat = MAT.copy()
    if thing == 'flamingo': mat[0] = (1.0, 0.36, 0.56)
    im = _march(sorted(THINGS, key=['duck', 'flamingo', 'boat'].index).index(thing), TOY_PX * q, 2 * np.pi * np.arange(ANGLES) / ANGLES, mat, math.radians(58), SCALE[thing], LIGHT)
    im[..., :3] = np.clip(im[..., :3] * np.array(tint, np.float32), 0, 1.4); im[..., :3] = 255 * (1 - np.exp(-1.55 * im[..., :3])) ** 1.12 / (1 - math.exp(-1.55)) ** 1.12 * 0.97
    return np.stack([cv2.resize(a, (TOY_PX, TOY_PX), interpolation=cv2.INTER_AREA) for a in im])        # colour already times cover


# ------------------------------------------------------------------------------------------------- the pool
@njit(cache=True, parallel=True, fastmath=True)
def _net(w, h, P, th, amp):
    """The net of light on a pool's floor: how near each point is to the border between its two nearest moving seeds."""
    out = np.zeros((h, w), np.float32); n = P.shape[0]
    for j in prange(h):
        for i in range(w):
            x = i + amp * math.sin(j / 19.0 + th) + 0.6 * amp * math.sin((i + j) / 11.0 - th); y = j + amp * math.sin(i / 17.0 - th) + 0.6 * amp * math.sin((j - i) / 13.0 + 2 * th); a = b = 1e9
            for k in range(n):
                d = (x - P[k, 0]) ** 2 + (y - P[k, 1]) ** 2
                if d < a: b = a; a = d
                elif d < b: b = d
            out[j, i] = math.exp(-(math.sqrt(b) - math.sqrt(a)) / 2.6)
    return out


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed; r = random.Random(seed)
        self.thing = K.pick('thing', list(THINGS), r, weights=[2, 1, 1]); self.water = K.pick('water', list(WATERS), r, weights=[2, 1, 1]); self.field = K.pick('field', FIELDS, r)
        a = audio.load(self.slug, t0, t1); spb = a['spb']; n = a['n']
        bars = [float(f) for b, f in a['beats'] if b % 4 == 0 and 0 <= f <= 4 * spb * FPS + 1]; f0 = bars[0] if bars else 0.0
        self.rev = 4 * spb if spb * 4 >= 1.8 else 8 * spb                       # one turn a bar (two on a fast song): the turns land on the bar lines
        turns = math.ceil(5.5 / self.rev - 1e-6)                                # the shortest whole turns that make about 6 s
        if turns * self.rev > (n - f0) / FPS + 0.05: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(3)
        self.turns = turns; self.t0 = t0 + f0 / FPS; self.n = int(round(turns * self.rev * FPS)); self.t1 = self.t0 + self.n / FPS
        self.kick = audio.hits([k - f0 for k in a['kicks']], self.n + 8, 6.0); self.place()
        self.art = drawings(self.thing, WATERS[self.water][4]); song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.floor_seeds(); self.words(song)

    def place(self):
        """Where every toy floats, its starting angle and which one is wrong."""
        g = np.random.default_rng(self.seed); self.way = 1 if self.seed % 2 else -1; at = []
        for r in range(-1, H // PY + 2):
            for c in range(9):
                x = c * PX + (PX // 2 if r % 2 else 0); y = 24 + r * PY
                if x > W + 10 or y > H + 10 or y < -10 or TEXT[0] - 34 < y < TEXT[1] + 26: continue
                at.append((x + g.uniform(-7, 7), y + g.uniform(-6, 6)))
        self.at = np.array(at); u, v = self.at[:, 0] / W, self.at[:, 1] / W
        ok = [i for i, (x, y) in enumerate(self.at) if 190 < x < 890 and SAFE[0] < y < SAFE[1]]; self.odd = ok[int(g.integers(len(ok)))]
        if self.field == 'wave': ph = 0.95 * u + 0.55 * v
        elif self.field == 'swirl': ph = np.arctan2(v - 0.85, u - 0.5) / (2 * np.pi) + 0.8 * np.hypot(v - 0.85, u - 0.5)
        else: ph = g.random(len(at))
        self.ph = ph + g.uniform(-0.03, 0.03, len(at)); self.sway = g.random((len(at), 2)) * 2 * np.pi

    def words(self, song):
        whole = int(((self.at[:, 0] > 20) & (self.at[:, 0] < W - 20)).sum()); self.count = whole // 10 * 10
        line = SAY[self.seed % len(SAY)].format(n='Over %d' % (whole // 10 * 10), things=THINGS[self.thing]); self.line = line
        im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); fs = 72
        while max(d.textlength(x, font=font('Poppins-Bold.ttf', fs)) for x in line.split('\n')) > 900: fs -= 2
        d.multiline_text((W / 2, 290), line, font=font('Poppins-Bold.ttf', fs), fill=255, anchor='mm', align='center', spacing=6)
        d.text((W / 2, 396), '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower()), font=font('DejaVuSansMono-Bold.ttf', 26), fill=235, anchor='mm')
        m = np.asarray(im).astype(np.float32) / 255; self.ink = m[..., None]; self.halo = (np.clip(cv2.GaussianBlur(cv2.dilate(m, np.ones((7, 7))), (0, 0), 9) * 1.1, 0, 1) * 0.55)[..., None]

    def floor_seeds(self):
        g = np.random.default_rng(self.seed + 9); w, h = W // 3, H // 3; self.nets = []
        for cell in (46, 78):
            P = np.array([(i * cell + g.uniform(-.4, .4) * cell, j * cell + g.uniform(-.4, .4) * cell) for j in range(-1, h // cell + 2) for i in range(-1, w // cell + 2)])
            self.nets.append((P, g.random((len(P), 2)) * 2 * np.pi, cell * 0.30))
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u = 0.5 + 0.5 * np.sin(xx / 410 + 0.7 * np.sin(yy / 530)) * np.cos(yy / 620 + 0.4); deep, shal = (np.array(c, np.float32) for c in WATERS[self.water][:2])
        self.base = deep + (shal - deep) * (0.25 + 0.6 * u[..., None]); self.xx, self.yy = xx, yy

    def pool(self, i):
        """The water at frame i: colour, tiles seen through it, and the net of light, every part whole cycles a clip."""
        th = 2 * math.pi * i / self.n; w, h = W // 3, H // 3; net = 0
        for (P, f, amp), k, g in zip(self.nets, (1, 1), (0.62, 0.55)):
            Q = P + amp * np.stack([np.sin(k * th * 2 + f[:, 0]), np.cos(k * th * 2 + f[:, 1])], 1); net = net + g * _net(w, h, Q, th * 2, 4.0)
        net = cv2.resize(cv2.GaussianBlur(net, (0, 0), 0.8), (W, H), interpolation=cv2.INTER_CUBIC); wx = self.xx + 5 * np.sin(self.yy / 37 + 2 * th) + 12 * (cv2.GaussianBlur(net, (0, 0), 9) - 0.35); wy = self.yy + 5 * np.sin(self.xx / 41 - 2 * th) + 12 * (cv2.GaussianBlur(net, (0, 0), 9) - 0.35)
        grout = np.maximum(np.abs((wx / 67.5) % 1 - 0.5), np.abs((wy / 67.5) % 1 - 0.5)); grout = np.clip((grout - 0.462) / 0.03, 0, 1)
        out = self.base * (1 - 0.13 * grout[..., None]); lit = np.array(WATERS[self.water][2], np.float32); a = np.clip(net ** 1.5 * 0.72, 0, 0.85)[..., None]
        return out * (1 - a) + lit * a

    def angle(self, j, i):
        """The drawing number (float) of toy j at frame i: one steady speed, the odd one the other way."""
        return (self.ph[j] + self.way * (-1 if j == self.odd else 1) * i / FPS / self.rev) % 1.0 * ANGLES

    def frame(self, i):
        out = self.pool(i); th = 2 * math.pi * i / self.n; k = float(self.kick[min(i, len(self.kick) - 1)]); s = TOY_PX; pad = 200; shade = np.zeros((H + 2 * pad, W + 2 * pad), np.float32); ring = np.zeros_like(shade); todo = []
        for j in np.argsort(self.at[:, 1]):
            a = self.angle(j, i); a0 = int(a) % ANGLES; u = a - int(a); im = self.art[a0] * (1 - u) + self.art[(a0 + 1) % ANGLES] * u
            x = self.at[j, 0] + 3 * math.sin(2 * th + self.sway[j, 0]); y = self.at[j, 1] + 3 * math.sin(2 * th + self.sway[j, 1]) - 7 * k * (0.6 + 0.4 * math.sin(self.sway[j, 0]))
            M = np.float32([[1, 0, x - int(x)], [0, 1, y - int(y)]]); im = cv2.warpAffine(im, M, (s, s)); X, Y = int(x) - s // 2 + pad, int(y) - s // 2 + pad; todo.append((X, Y, im))
            q = shade[Y + 34:Y + 34 + s, X + 30:X + 30 + s]; q[:] = np.maximum(q, im[..., 3]); q = ring[Y + 4:Y + 4 + s, X:X + s]; q[:] = np.maximum(q, im[..., 3])
        cut = lambda z: z[pad:-pad, pad:-pad]; sh = cut(cv2.GaussianBlur(shade, (0, 0), 7))[..., None] * WATERS[self.water][3]; out *= 1 - sh * np.array((1.0, 0.86, 0.72), np.float32)
        near = cut(cv2.GaussianBlur(ring, (0, 0), 4.5 + 2.5 * k))[..., None]; out += (255 - out) * np.clip(near * 0.42, 0, 1)       # the bright lip of water round each toy, wider on the kick
        big = np.zeros((H + 2 * pad, W + 2 * pad, 3), np.float32); big[pad:-pad, pad:-pad] = out
        for X, Y, im in todo: q = big[Y:Y + s, X:X + s]; q[:] = q * (1 - im[..., 3:]) + im[..., :3]
        out = big[pad:-pad, pad:-pad]; dark = np.array(WATERS[self.water][0], np.float32) * 0.45; out = out * (1 - self.halo) + dark * self.halo; out = out * (1 - self.ink) + 255 * self.ink
        return np.clip(out, 0, 255).astype(np.uint8)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; ims = [Image.fromarray(self.frame(f % self.n)).resize((720, 1280), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (720 * len(ims), 1280))
            for j, im in enumerate(ims): sheet.paste(im, (720 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', self.turns, 'turns', len(self.at), 'toys, odd at', self.at[self.odd].round()); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '14M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '28M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['pictures'] = 'drawn in code'; rec['plan'] = dict(t0=round(self.t0, 3), t1=round(self.t1, 3), turns=self.turns, toys=len(self.at), line=self.line, answer=[int(v) for v in self.at[self.odd]])
        with open(out[:-4] + '.json', 'w') as fh: json.dump(rec, fh)
        print('done', out, rec['knobs'], rec['plan'])


if __name__ == '__main__':                  # no `credit` card: the song's name stands under the line all through
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 42.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
