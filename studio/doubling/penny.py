"""A million dollars today, or one cent that doubles every day? On day 27 the cent is $671,088.64; on day 28 it is $1,342,177.28.

Both are on the table, at true size. The million is ten thousand hundred-dollar notes (100 straps; a note is 2.61 x 6.14 x .0043 inches:
Bureau of Engraving and Printing, quoted in The Physics Factbook, hypertextbook.com/facts/1999/DeneneWilliams.shtml): a pile you
could carry. The cents (19.05 x 1.52 mm, 2.5 g: US Mint, coin specifications) stand in straight columns, so every day is an exact copy of what is there, set
down on top, beside or behind: 2 ** 27 coins are 256 x 256 columns of 2,048. On day 18 the table gives up (131,072 cents weigh 328 kg). After
day 28 it goes on for three days, over a car and a shed: 2 ** 30 cents, $10,737,418.24, 2,684 tonnes. No note or coin is
pictured: plain green paper, plain copper with a 1 on it. The table, the garden and the car are made up."""
import math
import numpy as np, cv2
from PIL import Image, ImageDraw
from race import *
from questions import QUESTIONS
import trace as T3
import dominoes as D

Q_ = QUESTIONS['penny']; C, CH = T3.COIN, T3.COIN_H; WAY = 'zzzz' + 'xyz' * 7 + 'xy' + 'zxy'       # day k + 2 is laid along WAY[k]
lin = D.lin; TABLE = .74; BREAK = 18
NOTE = (.155956, .066294, .00010922); PILE = np.array([2 * NOTE[0], 2 * NOTE[1], 2500 * NOTE[2]])
LOOKS = {'noon': dict(sky=[(206, 234, 246), (58, 140, 222), (255, 240, 200), (255, 255, 255), (255, 244, 222)], ground=(112, 172, 70), dust=(216, 190, 156), line=(60, 100, 50), town=[(246, 240, 226), (232, 170, 130), (196, 206, 212), (255, 250, 240), (150, 170, 176)], car=(228, 66, 56), house=(250, 240, 214), shirt=(255, 196, 40), sun=(-0.14, -0.74, 0.62)),
         'dusk': dict(sky=[(255, 196, 160), (92, 116, 196), (255, 160, 90), (255, 214, 206), (255, 216, 176)], ground=(118, 150, 74), dust=(220, 180, 150), line=(70, 74, 60), town=[(236, 196, 176), (190, 130, 130), (160, 150, 180), (244, 220, 200), (130, 110, 140)], car=(40, 160, 170), house=(246, 226, 206), shirt=(250, 92, 92), sun=(-0.2, -0.8, 0.42)),
         'mint': dict(sky=[(222, 246, 232), (72, 176, 196), (255, 246, 206), (255, 255, 255), (255, 248, 226)], ground=(126, 186, 96), dust=(222, 206, 176), line=(56, 108, 84), town=[(255, 246, 232), (250, 180, 150), (190, 220, 214), (255, 252, 244), (140, 176, 180)], car=(250, 176, 40), house=(214, 232, 244), shirt=(236, 80, 130), sun=(-0.08, -0.7, 0.68))}


def block(k):
    """Day k's cents: columns across, columns deep, coins high."""
    d = [1, 1, 1]
    for c in WAY[:max(0, k - 1)]: d['xyz'.index(c)] *= 2
    return d
def money(k): return '$' + format(Q_['b'](k) / 100, ',.2f')


class Penny(D.Dominoes):
    STEPS, AFTER, TAIL_BEATS = 28, 3, 18; LEAD, HALF = .24, 0; JUMP = .30      # the lawn and the coins are drawn soft already

    def plan(self, r):
        self.lk = L = LOOKS[K.pick('look', sorted(LOOKS), r)]; rng = np.random.default_rng(self.seed); f = self.step_f; self.f = f; b = f / self.every; W0 = self.land
        self.at = list(self.at[:28]) + [self.at[27] + q * b for q in (4, 8, 12)]
        self.SKY = np.array([lin(c) for c in L['sky']]); self.SKY[4] *= 1.12; self.G = np.array([lin(L['ground']), lin(L['line'])] + [lin(c) for c in L['town']] + [lin((132, 178, 104)), lin((255, 255, 255))]); s = np.array(L['sun']); self.sun = s / np.linalg.norm(s)
        n = 40; self.cell = 26.0; self.c0 = (-n * self.cell / 2, -n * self.cell / 2 + 60); self.city = rng.uniform(5, 9, (n, n)) * (rng.random((n, n)) > .30)
        for i in range(n):
            for j in range(n):
                if math.hypot(self.c0[0] + (i + .5) * self.cell, self.c0[1] + (j + .5) * self.cell - 6) < 62: self.city[i, j] = 0
        self.rnd = rng.random((4000, 4)); self.trees = [(math.cos(a) * d, 8 + math.sin(a) * d, s) for a, d, s in [(rng.uniform(0, 6.283), rng.uniform(26, 48), rng.uniform(.9, 1.7)) for _ in range(26)] if not (abs(math.cos(a) * d) < 12 and math.sin(a) < 0)]
        self.notes = [(rng.uniform(-.3, .3), rng.uniform(-.3, .3), rng.uniform(1.4, 4.2), rng.uniform(-1.6, .4), rng.uniform(-1.4, 1.0), rng.uniform(0, 6.28), rng.uniform(3, 6), rng.uniform(0, 1)) for _ in range(90)]
        self.gone = self.at[BREAK - 1]; self.facts.update(question='penny', a=Q_['a'](28), b=Q_['b'](28)); self._keys()

    def _keys(self):
        a = lambda k: self.at[k - 1]; b = self.f / self.every; e = self.land
        key = [(-30, -.075, .04, .825, .56, 76, 15), (a(2), -.065, .035, .82, .47, 86, 18), (a(4), -.040, .025, .785, .30, 112, 22), (a(7), -.03, .03, .795, .36, 130, 11), (a(10), -.03, .04, .80, .56, 84, 26), (a(12), -.02, .05, .80, .92, 64, 12), (a(15), .05, .10, .82, 1.7, 98, 22), (a(17), .12, .15, .74, 2.4, 70, 6), (a(18) + 5, .15, .18, .48, 2.7, 52, 9), (a(20), .25, .28, .42, 3.6, 76, 24),
               (a(23), .5, .6, .60, 5.6, 118, 6), (a(26), 1.1, 1.2, 1.2, 9.6, 80, 19), (e - 2 * b, .5, 1.0, 1.7, 8.2, 64, 5), (e + 1.5 * b, .3, 1.0, 1.7, 7.6, 72, 5), (e + 3 * b, 1.8, 2.0, 2.6, 14.5, 48, 18), (a(29), 2.4, 2.4, 3.0, 17, 60, 4), (a(30), 4.2, 2.6, 2.9, 23, 92, 9), (a(31), 4.7, 4.2, 2.9, 28, 112, 14), (self.n + 5, 4.7, 4.8, 3.0, 26, 74, 27)]
        q = np.array(key); t = np.arange(-40, self.n + 40, dtype=float); k = np.exp(-.5 * (np.arange(-40, 41) / 8.0) ** 2); k /= k.sum(); v = [np.interp(t, q[:, 0], np.log(q[:, c]) if c == 4 else q[:, c]) for c in range(1, 7)]; self.cam = np.stack([np.convolve(x, k, 'valid') for x in v], 1); self.cam[:, 3] = np.exp(self.cam[:, 3])

    def eye(self, i):
        x, y, z, dist, az, el = self.cam[i]; look = np.array([x, y, z]); a, e_ = math.radians(az), math.radians(el); e = look + dist * np.array([-math.cos(a) * math.cos(e_), -math.sin(a) * math.cos(e_), math.sin(e_)]); e[2] = max(e[2], .06 * dist if i > self.gone else TABLE + .02); jolt = 0.0
        for k, v in enumerate(self.at):
            if 0 <= i - v < 16: jolt += (.004 + .012 * max(0, k - 9) / 21 + .012 * (k >= 27)) * math.exp(-(i - v) / 4.5) * math.sin((i - v) * 2.3 + 1)
        look = look + np.array([0, .3, 1.0]) * jolt * dist * .5; f = look - e; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1.0)); r /= np.linalg.norm(r); u = np.cross(r, f); w = math.radians(2.6 * math.sin(i / 29.0)) + jolt * .5; return e, f, r * math.cos(w) + u * math.sin(w), u * math.cos(w) - r * math.sin(w), dist * .42

    def base(self, i):
        """What the cents stand on: the table, then what is left of it."""
        t = max(0.0, (i - self.gone) / FPS); return max(0.0, TABLE - 4.905 * t * t)

    def hop(self, i, m=1.0):
        """How high something loose jumps when a day's cents land."""
        k = int(np.searchsorted(self.at, i, 'right')) - 1
        if k < 5: return 0.0
        t = (i - self.at[k]) / FPS; v = m * (.25 + 1.5 * (k / 30.0) ** 2); return max(0.0, v * t - 4.905 * t * t)

    def solids(self, i):
        B, Cc, kd, S, Sc, Cn, Ck = [], [], [], [], [], [], []; E = np.eye(3); L = self.lk; b0 = self.base(i); s = self.step(i)
        def add(c, h, col, kind=0, ax=E): B.append(np.concatenate([np.asarray(c, float), *ax, h])); Cc.append(np.asarray(col, float)); kd.append(kind)
        def ball(p, r, c): S.append((*p, r)); Sc.append(lin(c))
        def can(p, r, h, c): Cn.append((*p, r, h)); Ck.append(lin(c))
        def gable(x, y, w, d, h, wall, roof, kind, fl=1.0):                                      # four walls, a pointed end and two slopes
            q = math.sqrt(.5); add((x, y, h / 2), (w, d, h / 2), wall, kind)
            if fl < .98: return
            add((x, y, h), (w * q, d * .995, w * q), wall, 0, np.array([[q, 0, -q], [0, 1, 0], [q, 0, q]]))
            for g_ in (-1, 1): add((x + g_ * w * .52, y, h + w * .52), (w * .78, d * 1.12, w * .03 + .03), roof, 0, np.array([[q, 0, -g_ * q], [0, 1, 0], [g_ * q, 0, q]]))
        copper = np.array([.98, .34, .11]); u3 = np.array([C, C, CH])
        if s: d = block(s) * u3; add(d / 2 + (0, 0, b0), d / 2, copper, T3.COINS)
        for k in range(s + 1, min(32, s + 3)):                                                  # tomorrow's, on the way down
            u = (self.at[k - 1] - i) / min(12.0, .95 * (self.at[k - 1] - (self.at[k - 2] if k > 1 else -20)))
            if u > 1: continue
            if k == 1: d = u3; o = np.zeros(3); size = .055
            else: d = block(k - 1) * u3; o = np.zeros(3); a = 'xyz'.index(WAY[k - 2]); o[a] = d[a]; size = max(.05, 1.25 * d[2] + .5 * d[0])
            land = self.base(self.at[k - 1]); c = o + d / 2; c[2] += land + size * max(0.0, u) ** 1.7; add(c, d / 2, copper, T3.COINS)
        # the million: on the table, then in the grass; when the cents pass it, the top of it blows away
        t = max(0.0, (i - self.gone) / FPS); g = min(1.0, t / .42); won = max(0.0, (i - self.land) / FPS); left = 25 - min(13, int(won * 60)) if won > 0 else 25
        p = np.array([-.19 - PILE[0] / 2 - .62 * g, PILE[1] / 2 - .02 - .25 * g, b0]); a = -.35 * g; ax = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]]); h = PILE[2] * left / 25; hop = self.hop(i, .55) if left == 25 else self.hop(i, .3); green = lin((126, 176, 118)); self.pile = p
        add(p + (0, 0, h / 2 + hop), (PILE[0] / 2, PILE[1] / 2, PILE[2] / 2 if left == 25 else h / 2), green, T3.CASH, ax)
        if won > 0:
            for x, y, vz, vx, vy, q, w, z in self.notes:
                T = won - .05 - .25 * z; 
                if T < 0: continue
                k = 1.6; X = p[0] + x * .4 + vx * (1 - math.exp(-k * T)) / k * 2.2; Y = p[1] + y * .3 + vy * (1 - math.exp(-k * T)) / k * 2.2; Z = .16 + vz * (1 - math.exp(-k * T)) / k * 1.9 - .42 * T + .10 * math.sin(w * T + q)
                if Z < .01: Z = .01; T = 0
                m, l = .9 * math.sin(w * T + q), q + 1.5 * T; c1, s1, c2, s2 = math.cos(l), math.sin(l), math.cos(m), math.sin(m); add((X, Y, Z), (NOTE[0] / 2, NOTE[1] / 2, .0006), green * 1.1, T3.CASH, np.array([[c1, s1, 0], [-s1 * c2, c1 * c2, s2], [s1 * s2, -c1 * s2, c2]]))
        # the table, until day 18
        wood = lin((196, 140, 92)); hh = .55; X0, X1, XM = -.95, 1.05, .25; tilt = .62 * min(1.0, t / .36) ** 1.6
        for sg, x0, x1 in ((-1, X0, XM), (1, XM, X1)):
            w = (x1 - x0) / 2; a = tilt * 1.0; c1, s1 = math.cos(a), math.sin(a); ax = np.array([[c1, 0, sg * s1], [0, 1, 0], [-sg * s1, 0, c1]]); out = np.array([x0 if sg < 0 else x1, .22, TABLE - .02 - .22 * min(1, t / .36)]); add(out - sg * w * ax[0], (w, hh, .02), wood, T3.WOOD, ax)
            for y in (-.24, .68): fall = min(1.0, t / .5) * 1.25 * (1 if y > 0 else .8); c1, s1 = math.cos(fall), math.sin(fall); l = np.array([[c1, 0, -sg * s1], [0, 1, 0], [sg * s1, 0, c1]]); add(np.array([(x0 + .06) if sg < 0 else (x1 - .06), y, .03 * min(1, t / .3)]) + l[2] * .35, (.03, .03, .35), wood * .85, T3.WOOD, l)
        # a mug, hopping toward the edge
        k = np.array([self.hop(j, .8) for j in (i,)])[0]; mx = -.02 + .010 * max(0, s - 6); my = .30; mz = b0 + k if t == 0 else max(.0, b0 + .25 * t - 1.0 * t * t); can((mx - .5 * g, my + .35 * g, mz), .041, .095, (250, 246, 236)); can((mx - .5 * g, my + .35 * g, mz + .0951), .036, .0004, (92, 52, 34))
        # somebody who took the million
        run = max(0.0, (i - self.at[28] + 6) / FPS); walk = min(run * 2.6, 1.7); x, y = -1.55 - .85 * walk, .55 - .55 * walk; z = self.hop(i, .9); st = .16 * math.sin(i * .9) * (0 < run and walk < 1.7); up = 1.0 if self.land <= i else ease((i - self.at[15]) / 8)
        for q in (-1, 1):
            can((x + q * st, y + q * .09, z), .075, .82, (44, 52, 92)); a = 1.9 * up - .2; c1, s1 = math.cos(a), math.sin(a); l = np.array([[1, 0, 0], [0, s1, q * c1], [0, -q * c1, s1]]); l = np.array([[1.0, 0, 0], np.cross((0, q * c1, s1), (1.0, 0, 0)), (0, q * c1, s1)]); add(np.array([x, y + q * .20, z + 1.32]) + l[2] * .28 * (1 if up > .1 else 1), (.05, .05, .28), lin((238, 186, 146)), 0, l)
        can((x, y, z + .80), .19, .60, L['shirt']); ball((x, y, z + 1.40), .19, L['shirt']); ball((x, y, z + 1.62), .14, (238, 186, 146)); ball((x - .02, y + .03, z + 1.68), .145, (92, 56, 40))
        # a car and a shed, in the way
        fl = 1.0; k = self.at[29]; u = (k - i) / 12.0; top = 1.25 * (block(29) * u3)[2] * 1.0 + .5 * 4.88; hgt = top * max(0.0, u) ** 1.7 if u < 1 else 99; fl = float(np.clip(hgt / 1.45, .02, 1)); red = lin(L['car']); cx, cy = 7.3, 2.3
        if fl > .03:
            add((cx, cy, .62 * fl), (2.1, .88, .34 * fl), red); add((cx - .15, cy, 1.18 * fl), (1.15, .78, .28 * fl), lin((60, 84, 100)))
            for q in (-1, 1): add((cx - .15, cy, 1.46 * fl), (1.0, .76, .03), red); [can((cx + dx, cy + q * .86 - .0, .0), .30, .02 + .55 * fl, (28, 28, 32)) for dx in (-1.35, 1.35)]; ball((cx - 2.08, cy + q * .55, .68 * fl), .13 * fl, (255, 250, 220))
        k = self.at[30]; u = (k - i) / 12.0; hgt = (1.25 * (block(30) * u3)[2] + .5 * 9.75) * max(0.0, u) ** 1.7 if u < 1 else 99; fl = float(np.clip(hgt / 3.0, .01, 1))
        if fl > .02: gable(2.4, 7.3, 1.5, 1.4, 2.0 * fl, lin((206, 96, 78)), lin((90, 84, 96)), T3.WOOD, fl)
        # the house, the fence, the trees
        gable(-1, 27, 6.2, 4, 5.6, lin(L['house']), lin((176, 84, 70)), T3.WALL); add((2.4, 25, 9.6), (.45, .45, 1.7), lin((190, 110, 90)))
        for x in range(-22, 23): add((x * .9, 19, .55), (.32, .03, .55), lin((250, 250, 244)))
        add((0, 19.06, .75), (20, .02, .05), lin((236, 236, 230)))
        for x, y, q in self.trees: can((x, y, 0), .22 * q, 3 * q, (116, 80, 60)); ball((x, y, 4.6 * q), 2.2 * q, (84, 150, 78)); ball((x + .9 * q, y - .6, 6.1 * q), 1.6 * q, (118, 176, 88))
        return [np.array(v, float) for v in (B, Cc)] + [np.array(kd, np.int64)] + [np.array(v, float) for v in (S, Sc, Cn, Ck)]

    def dust(self, i, e, f, r, u, foc, cx, cy, h):
        out = []; R = self.rnd; m = 0
        for k, a in enumerate(self.at):
            if k == BREAK - 1: a = a + 11                                                          # it lands on the grass, not on the table
            life = 13 + 1.1 * max(0, k - 14); t = (i - a) / life; m += 131
            if not 0 <= t < 1 or k < 4: continue
            d = block(k + 1) * np.array([C, C, CH]); g = 1 - (1 - t) ** 2.4; w0 = max(d[0], d[1]); z0 = self.base(a); n = 24 + 3 * k; thick = .30 + .5 * min(1, max(0, k - 9) / 12)
            for q in range(n):
                w = R[(m + q) % 4000]; an = 6.2832 * (q + w[0]) / n; c1, s1 = math.cos(an), math.sin(an); rr = .5 / max(abs(c1) / d[0], abs(s1) / d[1]); dd = rr + w0 * (.04 + .55 * g * (.4 + .6 * w[1])); size = w0 * (.05 + .16 * g) * (.6 + .7 * w[3]); out.append((d[0] / 2 + dd * c1, d[1] / 2 + dd * s1, z0 + size * (.5 + .9 * g * w[2]), size, thick * (1 - t) ** 1.3, 6.28 * w[0]))
        if not out: return np.zeros((0, 7))
        p = np.array(out); d = p[:, :3] - e; z = d @ f; ok = z > .05 * h; d, z, p = d[ok], z[ok], p[ok]; o = np.argsort(-z); P = np.stack([cx + d @ r / z * foc, cy - d @ u / z * foc, z, p[:, 3] / z * foc, p[:, 3], p[:, 4], p[:, 5]], 1)[o]; return P[P[:, 3] < 900]

    def picture(self, i):
        L = self.lk; o = self.scene(i); s = self.step(i); won = s >= 28; im = Image.fromarray(o); d = ImageDraw.Draw(im); pop = math.exp(-(i - self.at[s - 1]) / 4) if s else 0; dk = mix(L['line'], (0, 0, 0), .55)
        for j, (c, rule, t) in enumerate((((168, 214, 150), 'today, in cash', '$1,000,000'), ((232, 134, 84), '1 cent, \u00d72 a day', money(max(1, s))))):
            x = (326, 754)[j]; up = int(7 * pop) if j else 0; lo = mix(c, (0, 0, 0), .38); on = (28, 26, 40); d.rounded_rectangle([x - 200, 382, x + 200, 548], 30, fill=lo); d.rounded_rectangle([x - 200, 372 - up, x + 200, 536 - up], 30, fill=c); d.text((x, 420 - up), rule, font=font(HEAD, 38), fill=on, anchor='mm'); d.text((x, 488 - up), t, font=fit(t, HEAD, 64, 366), fill=on, anchor='mm')
        t = 'a million dollars today, or\na cent that doubles every day?' if not won else 'the cent. on day 28.\nand it does not stop.' if s < 31 else 'day 31: 1,073,741,824 cents.\n2,684 tonnes.'
        d.multiline_text((W / 2, 288), t, font=fit(t, HEAD, 52, 900), fill=(255, 255, 255), anchor='mm', align='center', spacing=8, stroke_width=5, stroke_fill=dk)
        if s < 2:                                                                                # a ring round the one cent, so it is found
            e, w, r, u = self.eye(i)[:4]; v = np.array([C / 2, C / 2, TABLE]) - e; q = v @ w; x, y = W / 2 + v @ r / q * 1500, 1010 - v @ u / q * 1500; q = 1500 / q * (.019 + .001 * math.sin(i / 4)); c = (255, 226, 130); d.ellipse([x - q, y - q * .62, x + q, y + q * .62], outline=c, width=5); d.text((x, y + q * .62 + 34), 'one cent', font=font(HEAD, 38), fill=c, anchor='mm', stroke_width=4, stroke_fill=dk)
        d.text((118, 1392), 'day %d' % max(1, s), font=font(HEAD, 48), fill=(255, 255, 255), anchor='lm', stroke_width=5, stroke_fill=dk); d.text((118, 1444), self.credit, font=fit(self.credit, MONO, 24, 420), fill=(255, 255, 255), anchor='lm', stroke_width=3, stroke_fill=dk); return np.asarray(im)
