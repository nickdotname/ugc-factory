"""A tower that gets 15 m taller on every step, or a row of dominoes that starts at 5 mm, each one and a half times the last: which is
taller after 28 steps? Domino 29 stands 426 m high, the tower 420 m; one step earlier it was 284 m to 405 m. Then the 5 mm one tips.

True scale all the way: one picture holds the first domino, a coin (19.05 x 1.52 mm: US Mint, coin specifications), a person, a bus, a house and
the town, and the eye backs away by half again on every step. A row at this ratio really does fall: Lorne Whitehead, "Domino 'chain
reaction'", American Journal of Physics 51 (1983), and Stephen Morris (University of Toronto) did it with 13 (physicsworld.com, "How many
dominoes will topple a cathedral tower?"; 29 of them from 5 mm: smithsonianmag.com, 2013-01-17). The fall is NOT in real time: a slab
this size takes many seconds to come down, and here every domino gets the same moment."""
import math
import numpy as np, cv2
from PIL import Image, ImageDraw
from race import *
from questions import QUESTIONS
import trace as T3

Q_ = QUESTIONS['dominoes']; HT = [Q_['b'](k) / 1e6 for k in range(29)]; FLOOR_M = 15.0
def lin(c): return (np.asarray(c, np.float64) / 255) ** 2.2
LOOKS = {   # sky at the horizon, overhead, round the sun, clouds, sunlight; ground and its lines; five house colours; dominoes from first to last; tower
    'gold': dict(sky=[(255, 206, 150), (108, 164, 214), (255, 170, 80), (255, 232, 208), (255, 226, 184)], ground=(214, 186, 156), line=(150, 118, 98), town=[(236, 214, 186), (212, 140, 112), (190, 178, 170), (240, 232, 214), (168, 128, 118)], run=[(255, 208, 48), (255, 120, 60), (232, 52, 84), (148, 48, 150), (62, 60, 168)], tower=[(120, 188, 206), (92, 158, 188)], ink=(255, 255, 255), sun=(-.40, -.72, .46)),
    'rose': dict(sky=[(255, 178, 176), (120, 110, 190), (255, 150, 110), (255, 206, 214), (255, 206, 190)], ground=(196, 160, 176), line=(126, 92, 126), town=[(232, 190, 196), (180, 120, 156), (150, 130, 176), (244, 220, 214), (120, 92, 140)], run=[(255, 240, 130), (255, 176, 70), (255, 98, 92), (30, 178, 170), (20, 92, 140)], tower=[(238, 226, 236), (204, 184, 214)], ink=(255, 255, 255), sun=(-.50, -.66, .40)),
    'clear': dict(sky=[(206, 234, 246), (64, 146, 222), (255, 240, 200), (255, 255, 255), (255, 246, 226)], ground=(206, 214, 200), line=(136, 152, 144), town=[(246, 240, 226), (232, 150, 110), (196, 206, 212), (255, 250, 240), (120, 150, 160)], run=[(255, 222, 40), (120, 206, 70), (20, 170, 140), (28, 104, 214), (90, 44, 170)], tower=[(250, 128, 100), (226, 96, 84)], ink=(255, 255, 255), sun=(-.44, -.60, .60))}
THICK, WIDE, GAP = .17, .50, .42
REAR = [0.0]
for _k in range(28): REAR.append(REAR[-1] + HT[_k] * (THICK + GAP))
FRONT = [r + THICK * h for r, h in zip(REAR, HT)]
SIDE = 46.0; TX = FRONT[28] + .50 * HT[28] + SIDE / 2                           # where the tower stands: in the way
PERSON = 1.7


def spell(m): return '%d mm' % round(m * 1000) if m < .0995 else '%d cm' % round(m * 100) if m < .995 else '%.1f m' % m if m < 9.95 else '%d m' % round(m)


def corner(k, th):
    """Domino k tipped by th about its front foot: where its top front corner is (along the row, up)."""
    return FRONT[k] + HT[k] * math.sin(th), HT[k] * math.cos(th)


def lean(k, nxt):
    """How far domino k can tip before it touches the back of domino k + 1, which is tipped by nxt."""
    h = HT[k + 1]; w = THICK * h; fx = FRONT[k + 1]; c, s = math.cos(nxt), math.sin(nxt); bx, bz = fx - w * c, w * s                  # its back foot, lifted off the ground
    lo, hi = 0.0, 1.5
    for _ in range(40):
        m = (lo + hi) / 2; x, z = corner(k, m)
        if (x - bx) * c - (z - bz) * s < 0: lo = m                                # still behind the back face
        else: hi = m
    return lo


class Dominoes(Race):
    JUMP = .10                   # trace.shoot's step
    STEPS, AFTER, TAIL_BEATS = 28, 0, 20; LEAD, HALF = .30, 0

    def plan(self, r):
        self.lk = LOOKS[K.pick('look', sorted(LOOKS), r)]; self.hand = -1 if K.pick('side', ['left', 'right'], r) == 'left' else 1; L = self.lk; rng = np.random.default_rng(self.seed); f = self.step_f; self.f = f
        run = np.array([lin(c) for c in L['run']]); q = np.linspace(0, 4, 29); self.paint = np.stack([np.interp(q, range(5), run[:, c]) for c in range(3)], 1)
        self.SKY = np.array([lin(c) for c in L['sky']]); self.SKY[4] *= 1.12; self.G = np.array([lin(L['ground']), lin(L['line'])] + [lin(c) for c in L['town']] + [lin((132, 178, 104))]); s = np.array(L['sun']) * (1, self.hand, 1); self.sun = s / np.linalg.norm(s)
        n = 46; self.cell = 82.0; self.c0 = (TX * .55 - n * self.cell / 2, -n * self.cell / 2); self.city = rng.uniform(12, 46, (n, n)) * (rng.random((n, n)) > .14); self.city[rng.random((n, n)) > .95] = 60
        for i in range(n):
            for j in range(n):
                x, y = self.c0[0] + (i + .5) * self.cell, self.c0[1] + (j + .5) * self.cell
                if (-160 < x < TX + 520 and abs(y) < 215) or (y * -self.hand > 0 and -900 < x < TX + 700 and y * -self.hand < 1000 and abs(x - TX * .6) < 260 + .35 * abs(y)): self.city[i, j] = 0          # the row's square, and the eye's way to it
        # the fall: the first tips a bar after the win; every domino hits the next one the same moment later, a little quicker each time
        b = f / self.every; W0 = self.land; self.push = W0 + 5 * b; w = np.linspace(1.35, .8, 28); w = w / w.sum() * 8 * b; self.tip = np.concatenate([[self.push], self.push + np.cumsum(w)]); self.smash = self.tip[28] + 1.6 * b; self.down = self.smash + 3.2 * b
        self.touch = [math.asin(GAP)] * 28 + [math.asin((TX - SIDE / 2 - FRONT[28]) / HT[28])]
        self.spin = rng.normal(0, 1, (28, 3)); self.kick = rng.uniform(.75, 1.25, 28); self.rnd = rng.random((4000, 4)); self.facts.update(question='dominoes', a=round(FLOOR_M * 28), b=round(HT[28], 1))
        self._path()

    def _path(self):
        """The eye: which domino it follows (a real number), and where round it, smoothed so that no two moves meet in a corner."""
        n = self.n; pad = 40; b = self.f / self.every; i = np.arange(-pad, n + pad, dtype=float); W0 = self.land; at = np.array([-self.f] + list(self.at)); kk = np.interp(i, at - .30 * self.f, np.arange(-1, 28)) + 1; kk = np.interp(kk, [0, 28], [.55, 28])
        kk = np.interp(i, [W0 + 2.2 * b, W0 + 4.6 * b], [0, 1]) * (-.55 - 28) + kk; t = self.tip; lead = np.interp(i, np.concatenate([t, [self.smash, self.down]]), np.concatenate([np.arange(29), [28, 28]])); kk = np.where(i > self.push - .2 * b, np.minimum(28, -.55 + lead * 28.55 / 28 + .5 * np.clip(lead / 3, 0, 1)), kk)
        u = np.clip((i - self.at[0]) / (W0 - self.at[0]), 0, 1); az = 19 + 8 * np.sin(u * 7.5 + 2.6) + 60 * np.clip((u - .72) / .28, 0, 1); el = 13 + 9 * np.sin(u * 9 + .5) - 4 * np.clip((u - .8) / .2, 0, 1)
        d = np.clip((i - W0 - 1.5 * b) / (3 * b), 0, 1); az = az + d * (-150 - az + 180); el = el + d * (9 - el); g = np.clip((i - self.push) / (self.tip[28] - self.push), 0, 1); az = az + (g > 0) * (g * 66 + 20 * np.sin(g * math.pi) - 0); el = el + (g > 0) * (14 * np.sin(g * math.pi) - 1 * g)
        z = np.clip((i - self.tip[28]) / (self.down - self.tip[28] + 3 * b), 0, 1); az = az + z * 26; el = el + 9 * z
        wide = np.clip((kk - 25.5) / 2.5, 0, 1); far = 2.35 - .25 * np.sin(u * 11) + .20 * wide - .62 * z * (3 - 2 * z) * z
        k = np.exp(-.5 * (np.arange(-pad, pad + 1) / 5.5) ** 2); k /= k.sum(); sm = lambda v, q=k: np.convolve(np.pad(v, pad, 'edge'), q, 'valid')[pad:pad + n]; self.cam = np.stack([sm(kk), sm(az), sm(el), sm(far), sm(wide), sm(z)], 1)

    def eye(self, i):
        kk, az, el, far, wide, z = self.cam[i]; h = HT[0] * 1.5 ** kk; x = REAR[0] + HT[0] * (1.5 ** kk - 1) / .5 * (THICK + GAP) + THICK * h * .5; az, el = math.radians(az), math.radians(el); look = np.array([x + h * (.33 * wide + .30 * z), 0, h * (.50 - .02 * wide)]); e = look + h * far * np.array([-math.cos(az) * math.cos(el), self.hand * -math.sin(az) * math.cos(el), math.sin(el)]); e[2] = max(e[2], .10 * h)
        jolt = 0.0
        for a, s in [(v, .012) for v in self.at if 0 <= i - v < 9] + [(v, .05) for v in (self.smash, self.down) if 0 <= i - v < 22]: jolt += s * math.exp(-(i - a) / (3.0 if s < .02 else 8.0)) * math.sin((i - a) * 2.3 + 1)
        look = look + np.array([0, .3, 1.0]) * jolt * h; f = look - e; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1.0)); r /= np.linalg.norm(r); roll = math.radians(2.6 * math.sin(i / 31.0)) + jolt * .6; u = np.cross(r, f); r, u = r * math.cos(roll) + u * math.sin(roll), u * math.cos(roll) - r * math.sin(roll); return e, f, r, u, h

    def lean_all(self, i):
        """How far each domino has tipped at frame i, none through the one in front of it."""
        th = [0.0] * 29
        for k in range(28, -1, -1):
            if i <= self.tip[k]: continue
            if k == 28:
                if i < self.smash: u = (i - self.tip[28]) / (self.smash - self.tip[28]); th[k] = self.touch[k] * u ** 2.2
                else: u = min(1.0, (i - self.smash) / (self.down - self.smash)); th[k] = self.touch[k] + (math.pi / 2 - self.touch[k]) * u ** 1.7
            else:
                u = (i - self.tip[k]) / (self.tip[k + 1] - self.tip[k]); free = self.touch[k] * max(u, 0) ** 1.8; th[k] = min(free if u < 1 else 1.5, lean(k, th[k + 1]))
        return th

    def solids(self, i):
        B, C, kd = [], [], []; f = self.f
        def add(c, ax, h, col, kind=0): B.append(np.concatenate([c, *ax, h])); C.append(col); kd.append(kind)
        th = self.lean_all(i)
        for k in range(29):
            t = self.at[k - 1] if k else -99; u = (t - i) / (.62 * f)
            if u > 1: continue
            h = HT[k]; a = th[k]; c, s = math.cos(a), math.sin(a); X, Z = np.array([c, 0, -s]), np.array([s, 0, c]); lift = 1.7 * h * max(0.0, u) ** 1.6; foot = np.array([FRONT[k], 0, lift]); add(foot - X * THICK * h / 2 + Z * h / 2, (X, (0, 1, 0), Z), (THICK * h / 2, WIDE * h / 2, h / 2), self.paint[k], 100 + k)
        E = np.eye(3); after = (i - self.smash) / FPS
        for j in range(28):                                                        # the tower: a storey block a step, let down from above
            u = (self.at[j] - i) / (.55 * f); col = lin(self.lk['tower'][j % 2])
            if u > 1: continue
            p = np.array([TX, 0, FLOOR_M * (j + .5)]); ax = E
            if u > 0: p[2] += 26 * u ** 1.6
            if after > 0:                                                          # and what is left of it: every block thrown by how high it was hit
                hh = (j + .5) / 28; late = .55 * abs(hh - .84); t = max(0.0, after - late); v = 150 * self.kick[j] * (.25 + hh); g = 230.0; p = p + np.array([v * t, 34 * self.spin[j, 0] * t * hh, 40 * hh * t - .5 * g * t * t]); a = .9 * t * self.kick[j] * (1 + hh); b = .5 * self.spin[j, 1] * t
                if p[2] < FLOOR_M * .5: p[2] = FLOOR_M * (.5 + .55 * max(0, 1 - j / 34) * (j % 3)); td = (40 * hh + math.sqrt((40 * hh) ** 2 + 2 * g * FLOOR_M * j)) / g; t = min(t, td); p[0] = TX + v * t + 16 * self.spin[j, 2]; p[1] = 34 * self.spin[j, 0] * t * hh; a = round(.9 * td * self.kick[j] * (1 + hh) / (math.pi / 2)) * math.pi / 2 + .16 * self.spin[j, 1]; b = .5 * self.spin[j, 1] * td
                c, s, c2, s2 = math.cos(a), math.sin(a), math.cos(b), math.sin(b); ax = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]) @ np.array([[c2, s2, 0], [-s2, c2, 0], [0, 0, 1]])
            add(p, ax, (SIDE / 2, SIDE / 2, FLOOR_M / 2 * .985), col, T3.TOWER)
        y = self.hand; at = lambda k, d: (REAR[k] + HT[k] * d[0], y * HT[k] * d[1])                                  # things to measure by, on the far side of the row
        S, Sc, Cn, Cc = [], [], [], []
        b = f / self.every; u = ease((i - self.land - 2 * b) / (self.push - self.land - 2 * b)) if i > self.land else 0; m = .001; bx, by = (1.3 + .9 * min(i, 40) / 40) * m * (1 - u) + (-2.45 * m + .8 * m * min(1, max(0, i - self.push) / 4)) * u, -y * 4.7 * m * (1 - u)      # the ladybird that does it
        m *= .82
        for dx, dy, dz, q, c in ((0, 0, 1.1, 1.75, (226, 38, 40)), (1.7, 0, 1.0, .8, (28, 26, 32)), (-.5, .75, 2.05, .62, (28, 26, 32)), (-.5, -.75, 2.05, .62, (28, 26, 32)), (.55, 0, 2.3, .58, (28, 26, 32))): S.append((bx + dx * m, by + dy * m, dz * m + .08 * m * abs(math.sin(i * .9)), q * m)); Sc.append(lin(c))
        x, q = at(2, (-1.1, 1.5)); Cn.append((x, q, 0, .009525, .00152)); Cc.append(lin((206, 122, 78)))
        x, q = at(8, (-.7, 1.25)); Cn.append((x, q, 0, .041, .095)); Cc.append(lin((250, 246, 236))); Cn.append((x, q, .0951, .036, .0004)); Cc.append(lin((92, 52, 34)))
        x, q = at(14, (-.4, 1.0)); walk = .10 * math.sin(i / 4)
        for s in (-1, 1): Cn.append((x + s * walk, q + s * .09, 0, .075, .82)); Cc.append(lin((44, 52, 92)))
        Cn.append((x, q, .80, .19, .60)); Cc.append(lin((250, 98, 72))); S.append((x, q, 1.40, .19)); Sc.append(lin((250, 98, 72))); S.append((x, q, 1.58, .13)); Sc.append(lin((238, 186, 146)))
        x, q = at(17, (-1.0, 1.35)); x += 3.0 * (i - self.at[15]) / FPS; add(np.array([x, q, 1.75]), E, (5.6, 1.25, 1.35), lin((250, 190, 40)))
        for a in (-3.6, 3.4): add(np.array([x + a, q - y * 1.1, .5]), E, (.5, .2, .5), lin((30, 30, 36)))
        add(np.array([x, q - y * 1.26, 2.2]), E, (5.0, .02, .5), lin((40, 70, 96)))
        for k, d in ((16, (-.6, 1.9)), (18, (-.5, 1.6)), (18, (.6, 1.5)), (19, (.7, 1.0)), (20, (.0, 1.3)), (20, (.6, 1.6)), (21, (.2, 1.0))): x, q = at(k, d); g = 1 + .25 * math.sin(k * 3 + d[0] * 9); Cn.append((x, q, 0, .22 * g, 3 * g)); Cc.append(lin((116, 80, 60))); S.append((x, q, 4.8 * g, 2.3 * g)); Sc.append(lin((92, 156, 84))); S.append((x + .9 * g, q + .5, 6.3 * g, 1.6 * g)); Sc.append(lin((122, 178, 92)))
        x, q = at(19, (-.1, 1.5)); add(np.array([x, q, 2.8]), E, (4.6, 3.6, 2.8), lin((250, 238, 220))); c = math.sqrt(.5); add(np.array([x, q, 5.6]), np.array([[c, 0, -c], [0, 1, 0], [c, 0, c]]), (3.25, 3.9, 3.25), lin((206, 82, 66)))
        return [np.array(v, float) for v in (B, C)] + [np.array(kd, np.int64)] + [np.array(v, float) for v in (S, Sc, Cn, Cc)]

    def dust(self, i, e, f, r, u, foc, cx, cy, h):
        """Where something has just hit the ground."""
        out = []; R = self.rnd; m = 0
        def ring(a, life, x, y, size, n, reach, thick, z0=0.0):
            nonlocal m; t = (i - a) / life; m += 97
            if not 0 <= t < 1: return
            g = 1 - (1 - t) ** 2.4
            for q in range(n):
                w = R[(m + q) % 4000]; an = 6.2832 * (q + w[0]) / n; d = size * (.5 + reach * g * (.55 + .45 * w[1])); out.append((x + d * math.cos(an), y + d * math.sin(an) * .8, z0 + size * (.10 + .34 * g * w[2]), size * (.12 + .26 * g) * (.7 + .6 * w[3]), thick * (1 - t) ** 1.3, 6.28 * w[0]))
        for k in range(1, 29): ring(self.at[k - 1], 15, (REAR[k] + FRONT[k]) / 2, 0, HT[k] * .5, 26, 1.0, .62)
        for j in range(28): ring(self.at[j], 13, TX, 0, 30, 14, .9, .5, FLOOR_M * j if j else 0)
        for k in range(28): ring(self.tip[k + 1], 9, REAR[k + 1], 0, HT[k] * .3, 8, .8, .5, HT[k] * .8)
        ring(self.smash, 34, TX, 0, 130, 60, 1.3, .8, 200); ring(self.smash + 8, 60, TX + 40, 0, 120, 60, 2.0, .85); ring(self.down, 90, FRONT[28] + .55 * HT[28], 0, 200, 130, 2.0, .95); ring(self.down, 110, FRONT[28] + HT[28], 0, 160, 90, 2.4, .9)
        if not out: return np.zeros((0, 7))
        p = np.array(out); d = p[:, :3] - e; z = d @ f; ok = z > .02 * h; d, z, p = d[ok], z[ok], p[ok]; o = np.argsort(-z); P = np.stack([cx + d @ r / z * foc, cy - d @ u / z * foc, z, p[:, 3] / z * foc, p[:, 3], p[:, 4], p[:, 5]], 1)[o]; return P[P[:, 3] < 900]

    def scene(self, i):
        e, f, r, u, h = self.eye(i); foc = 1500.0; cx, cy = W / 2, 1010.0; B, C, kd, S, Sc, Cn, Cc = self.solids(i); d = lambda p: np.maximum(np.linalg.norm(p - e, axis=1), 1e-9)
        on = np.linalg.norm(B[:, 12:], axis=1) / d(B[:, :3]) * foc > .35; B, C, kd = B[on], C[on], kd[on]                       # what is smaller than a pixel is left out
        on = S[:, 3] / d(S[:, :3]) * foc > .3; S, Sc = S[on], Sc[on]; on = np.maximum(Cn[:, 3], Cn[:, 4]) / d(Cn[:, :3]) * foc > .3; Cn, Cc = Cn[on], Cc[on]; S, Sc = T3.bundle(S, Sc); Cn, Cc = T3.bundle(Cn, Cc)
        img = np.empty((H, W, 3)); Z = np.empty((H, W)); tag = np.empty((H, W), np.int64); T3.shoot(img, Z, tag, e, f, r, u, foc, cx, cy, B, C, kd, S, Sc, Cn, Cc, self.city, self.cell, self.c0[0], self.c0[1], self.sun, self.SKY, self.G, i / FPS, h, self.JUMP)
        T3.puffs(img, Z, self.dust(i, e, f, r, u, foc, cx, cy, h), np.minimum(1.1, lin(self.lk.get('dust', self.lk['ground'])) * 1.5 + .12), lin(self.lk.get('dust', self.lk['ground'])) * .62)
        o = np.clip(img * 1.42, 0, None); o = o * (1 + o / 4.5) / (1 + o * .62); q = cv2.resize(np.float32(np.maximum(o - .72, 0)), (W // 4, H // 4), interpolation=cv2.INTER_AREA); o = o + .55 * cv2.resize(cv2.GaussianBlur(q, (0, 0), 14), (W, H)); return np.clip(np.clip(o, 0, 1) ** (1 / 2.2) * 255 + DITHER, 0, 255).astype(np.uint8)

    def picture(self, i):
        L = self.lk; o = self.scene(i); s = self.step(i); won = i >= self.land; a, b = 15 * min(s, 28), HT[min(s, 28)]; im = Image.fromarray(o); d = ImageDraw.Draw(im); pop = math.exp(-(i - self.at[s - 1]) / 4) if s else 0; ca, cb = L['tower'][0], tuple(int(round(255 * v ** (1 / 2.2))) for v in self.paint[min(s, 28)])
        for j, (c, rule, t) in enumerate(((ca, 'tower, +15 m', '%d m' % a), (cb, 'domino, \u00d71.5', spell(b)))):
            x = (326, 754)[j]; up = int(7 * pop); lo = mix(c, (0, 0, 0), .38); on = (28, 26, 40) if .3 * c[0] + .59 * c[1] + .11 * c[2] > 140 else (255, 255, 255); d.rounded_rectangle([x - 200, 382, x + 200, 548], 30, fill=lo); d.rounded_rectangle([x - 200, 372 - up, x + 200, 536 - up], 30, fill=tuple(c)); d.text((x, 420 - up), rule, font=font(HEAD, 42), fill=on, anchor='mm'); d.text((x, 488 - up), t, font=font(HEAD, 66), fill=on, anchor='mm')
        t = 'which one is taller\nafter 28 steps?' if not won else 'the domino, %d m to %d m.\nand now push the first one.' % (round(HT[28]), 420) if i < self.push + 6 else '%d mm brought it all down.' % 5 if i >= self.smash + 6 else 'one little push.\n%d mm high.' % 5
        d.multiline_text((W / 2, 288), t, font=fit(t, HEAD, 52, 900), fill=(255, 255, 255), anchor='mm', align='center', spacing=8, stroke_width=5, stroke_fill=mix(L['line'], (0, 0, 0), .62))
        k = min(s, 28); gone = ease((i - self.land - 4) / 8); dk = mix(L['line'], (0, 0, 0), .62)
        if gone < 1: d.text((118, 1398), 'step %d of 28' % max(1, k), font=font(HEAD, 34), fill=(255, 255, 255), anchor='lm', stroke_width=4, stroke_fill=dk)
        f = fit(self.credit, MONO, 24, 420); d.text((118, 1444), self.credit, font=f, fill=(255, 255, 255), anchor='lm', stroke_width=3, stroke_fill=dk); return np.asarray(im)


DITHER = np.random.default_rng(1).uniform(-.9, 1.4, (H, W, 1)).astype(np.float32)
