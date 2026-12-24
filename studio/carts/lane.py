"""ONE MORE LANE: an isometric city builder (360 x 640), and the only thing the mayor can build is another lane.
The traffic is real: every car follows the one in front, and a new lane fills because people come. The houses go, the lake goes, until nobody is
left to drive. No traffic! Then the last man, whose house stood on the median all along, backs out of his garage."""
import math, random
from functools import lru_cache
import numpy as np, cv2
from . import kit
from .kit import clamp, ease, ell, lerp, line, poly, pulse, rect, text

W, H, TX, TY = 360, 640, 18, 9                                        # a tile is 36 x 18
CX, CY = 180, 318
INK = (44, 48, 58); GRASS, GRASS2, ROAD, PAINT, KERB = (124, 190, 92), (112, 178, 84), (92, 98, 110), (232, 228, 210), (196, 196, 188)
PANEL, HI, LO, NAVY = (206, 202, 190), (250, 248, 240), (128, 124, 116), (38, 62, 116)
MAX = 48
# lanes there are after each click: beat -> lanes
CLICKS = [(4, 3), (8, 4), (12, 6), (13, 7), (14, 8), (15, 10), (16, 12), (17, 14), (18, 16), (19, 18), (20, 20), (21, 24), (22, 28), (23, 32), (24, 36), (25, 42), (26, MAX)]
GONE, OUT = 28.4, 33.4


def scr(i, j, z=0.): return (CX + (i - j) * TX, CY + (i + j) * TY - z)
def side(k): return (1 + k // 2) if k % 2 == 0 else -(2 + k // 2)       # the k-th lane's row: outwards from the median (rows -1 and 0), by turns


def slab(c, i, j, w, d, h, z=0, top=(200, 200, 200), left=None, right=None, out=INK):
    """A box standing on tiles i..i+w, j..j+d, h pixels tall."""
    a, b2, e, f = scr(i, j, z), scr(i + w, j, z), scr(i + w, j + d, z), scr(i, j + d, z); up = lambda p: (p[0], p[1] - h); sh = lambda k: tuple(int(v * k) for v in top)
    if h > 0: poly(c, [f, e, up(e), up(f)], left or sh(.80), out); poly(c, [e, b2, up(b2), up(e)], right or sh(.62), out)
    poly(c, [up(a), up(b2), up(e), up(f)], top, out)


def windows(c, i, j, w, d, h, lit, z=5, step=8, rows=None):
    """Rows of windows on the two walls we see, leaning with them."""
    for q in range(int(w * 3)):
        p0, p1 = scr(i + (q + .28) / 3, j + d), scr(i + (q + .78) / 3, j + d)
        for y in range(z, int(h) - 4, step): poly(c, [(p0[0], p0[1] - y), (p1[0], p1[1] - y), (p1[0], p1[1] - y - 4), (p0[0], p0[1] - y - 4)], lit if (q * 7 + y) % 5 else (250, 226, 130))
    for q in range(int(d * 3)):
        p0, p1 = scr(i + w, j + d - (q + .28) / 3), scr(i + w, j + d - (q + .78) / 3)
        for y in range(z, int(h) - 4, step): poly(c, [(p0[0], p0[1] - y), (p1[0], p1[1] - y), (p1[0], p1[1] - y - 4), (p0[0], p0[1] - y - 4)], tuple(int(v * .8) for v in lit))


def tree(c, x, y, s=1., col=(66, 146, 78)): rect(c, x - 1, y - 6 * s, 2, 6 * s, (120, 84, 56)); ell(c, x, y - 11 * s, 6 * s, 7 * s, col, INK); ell(c, x - 2 * s, y - 13 * s, 2.5 * s, 2.5 * s, (120, 192, 104))


@lru_cache(600)
def block(kind, v, sq):
    """One 2 x 2 lot as a sprite, squashed by sq pixels (it dances). Drawn round tile (0, 0)."""
    r = random.Random(v * 31 + len(kind)); off = (CX - 60, CY - 110)
    def f(im):
        big = kit.canvas(W, H, (255, 0, 254)); k = 1 - sq * .035; g = .06 * sq; o = .22 - g * .5; w = 1.56 + g
        if kind == 'house':
            wall = r.choice(((244, 232, 204), (238, 206, 170), (200, 222, 226), (246, 214, 140))); roof = r.choice(((214, 84, 62), (186, 66, 62), (78, 118, 146), (150, 96, 72))); h = 15 * k; slab(big, o + .1, o + .1, 1.2 + g, 1.2 + g, h, top=wall); windows(big, o + .1, o + .1, 1.2 + g, 1.2 + g, h + 3, (96, 130, 150), 5, 12)
            a, b2, e, d = (scr(o + q[0], o + q[1], h) for q in ((0, 0), (1.4 + g, 0), (1.4 + g, 1.4 + g), (0, 1.4 + g))); m0, m1 = scr(o + .7, o - .02, h + 13 * k), scr(o + .7, o + 1.42 + g, h + 13 * k); poly(big, [a, m0, m1, d], roof, INK); poly(big, [b2, m0, m1, e], tuple(int(x * .74) for x in roof), INK); poly(big, [d, m1, e], tuple(int(x * .86) for x in wall), INK); p = scr(o + .3, o + .5, h + 8); rect(big, p[0] - 2, p[1] - 9, 5, 10, INK); rect(big, p[0] - 1, p[1] - 8, 3, 9, (176, 92, 76)); q = scr(1.8, 1.7); tree(big, *q, .8)
        elif kind == 'tower':
            col = r.choice(((150, 186, 206), (226, 196, 150), (214, 214, 206), (206, 128, 104))); h = (40 + r.randrange(4) * 12) * k; slab(big, o, o, w, w, h, top=col); windows(big, o, o, w, w, h, (62, 92, 124), 5, 9); slab(big, o + .5, o + .4, .5, .5, 6, h, top=(180, 180, 176))
        elif kind == 'shop':
            col = r.choice(((246, 226, 170), (180, 214, 190), (240, 180, 150))); aw = r.choice(((214, 70, 60), (46, 130, 120), (238, 170, 50))); h = 18 * k; slab(big, o, o, w, w, h, top=col)
            for q in range(6): p0, p1 = scr(o + w * q / 6, o + w, 11), scr(o + w * (q + 1) / 6, o + w, 11); poly(big, [p0, p1, (p1[0] - 3, p1[1] + 7), (p0[0] - 3, p0[1] + 7)], aw if q % 2 else HI, INK)
            slab(big, .5, .5, .6, .5, 5, h, top=(190, 190, 184))
        elif kind == 'church':
            h = 20 * k; slab(big, .2, .5, 1.6, 1., h, top=(244, 238, 222)); a = [scr(*q, h) for q in ((.1, .4), (1.9, .4), (1.9, 1.6), (.1, 1.6))]; m0, m1 = scr(.1, 1., h + 14), scr(1.9, 1., h + 14); poly(big, [a[0], a[1], m1, m0], (96, 116, 140), INK); poly(big, [a[3], a[2], m1, m0], (116, 138, 164), INK); poly(big, [a[1], a[2], m1], (214, 206, 190), INK); slab(big, 1.2, .7, .6, .6, 40 * k, top=(244, 238, 222)); p = scr(1.5, 1., 40 * k); poly(big, [(p[0] - 11, p[1]), (p[0], p[1] + 6), (p[0] + 11, p[1]), (p[0], p[1] - 26)], (116, 138, 164), INK); rect(big, p[0] - 1, p[1] - 36, 2, 11, INK); rect(big, p[0] - 4, p[1] - 33, 8, 2, INK)
        elif kind == 'school':
            h = 22 * k; slab(big, .1, .2, 1.8, 1.5, h, top=(222, 128, 92)); windows(big, .1, .2, 1.8, 1.5, h, (250, 240, 200), 5, 9); p = scr(1., 1.7, 26); rect(big, p[0] - 1, p[1] - 16, 2, 22, INK); poly(big, [(p[0] + 1, p[1] - 16), (p[0] + 12, p[1] - 12), (p[0] + 1, p[1] - 8)], (250, 206, 70), INK)
        elif kind == 'lake':
            e = scr(1, 1); ell(big, e[0], e[1], 31, 15, (228, 208, 150), INK); ell(big, e[0], e[1], 27, 12, (84, 176, 214)); rect(big, e[0] - 16, e[1] - 4 + sq // 2, 9, 1, HI); rect(big, e[0] + 4, e[1] + 4 - sq // 2, 9, 1, HI); [(ell(big, e[0] + dx, e[1] + dy, 3, 2, HI, INK), rect(big, e[0] + dx + 2, e[1] + dy - 4, 2, 3, HI), rect(big, e[0] + dx + 4, e[1] + dy - 3, 2, 1, (240, 150, 40))) for dx, dy in ((-6 + sq, 1), (8 - sq, -4))]
        else:
            for q, (a, b2) in enumerate(((.4, .5), (1.4, .4), (.9, 1.), (.4, 1.5), (1.6, 1.5))): p = scr(a, b2); tree(big, p[0] + (sq - 2) * (1 if q % 2 else -1) * .5, p[1] + 3, 1. + .2 * (q % 3), (66, 146, 78) if q % 2 else (88, 164, 84))
        im[:] = big[off[1]:off[1] + 160, off[0]:off[0] + 120]
    return kit.outlined((120, 160), f, INK)


@lru_cache(64)
def car(col, way, red):
    """A car on a row, way 1 towards the lower right."""
    def f(im):
        big = kit.canvas(W, H, (255, 0, 254)); slab(big, .0, .18, .82, .46, 5, 1, top=col); slab(big, .2 if way > 0 else .24, .22, .4, .38, 4, 6, top=tuple(min(255, int(v * 1.12) + 12) for v in col), left=(70, 96, 120), right=(56, 78, 100))
        p = scr(.82, .3, 3); q = scr(.82, .56, 3); lamp = (255, 244, 190) if way > 0 else (255, 60, 50) if red else (170, 50, 46); rect(big, p[0] - 1, p[1], 2, 2, lamp); rect(big, q[0] - 1, q[1], 2, 2, lamp)
        im[:] = big[CY - 20:CY + 28, CX - 20:CX + 28]
    return kit.outlined((48, 48), f, INK)


COLS = [(226, 74, 60), (246, 200, 66), (240, 240, 234), (64, 124, 190), (74, 160, 120), (150, 156, 166), (236, 140, 60), (54, 60, 74)]


class Game:
    W, H, TICKS, FADE = W, H, 40, 9
    CAPTION = 'just one more lane'
    SFX = [('click', b - .25, .8) for b, n in CLICKS] + [('crash', b, .5) for b, n in CLICKS] + [('pick', 5, .6), ('no', 6.6, .6), ('pick', 9, .6), ('no', 10.6, .6)] + [('horn', b, .35) for b in (2, 6.8, 10.8, 27, 27.5, 28)] + [('win', 31.2, .9), ('clack', OUT, .8), ('horn', 36.6, .7), ('lose', 37, .8), ('click', 39.2, .8)]

    def __init__(self, clock, seed, credit):
        self.credit = credit; r = random.Random(seed + 2); self.open = {}
        for k in range(MAX): self.open[side(k)] = next((b for b, n in CLICKS if n > k), 0.) if k >= 2 else -9.
        kinds = ['house'] * 9 + ['tower'] * 5 + ['shop'] * 3 + ['park'] * 3; self.lots = []
        for q in range(-12, 13):
            j = 2 + 2 * q if q >= 0 else -4 + 2 * (q + 1)
            for i in range(-26, 26, 2):
                x, y = scr(i + 1, j + 1)
                if -50 < x < W + 50 and -30 < y < H + 90: self.lots.append((i, j, r.choice(kinds), r.randrange(6)))
        land = {(2, -4): 'school', (-4, 6): 'lake', (4, 4): 'church', (-2, 10): 'lake', (-4, -8): 'church', (6, -10): 'lake', (0, 14): 'school'}; self.lots = [(i, j, land.get((i, j), k), v) for i, j, k, v in self.lots]
        self.lots.sort(key=lambda q: q[0] + q[1]); self.dead = {(i, j): min(self.open.get(j, 99), self.open.get(j + 1, 99)) for i, j, _, _ in self.lots}
        self.drive(clock, r)

    def drive(self, clock, r):
        """Every lane by itself: a car speeds up when there is room ahead and brakes when there is not; far down the road something is always slow."""
        n = clock.n + 1; K = 30; rows = sorted(self.open); R = len(rows); self.rows = rows; x = np.full((R, K), -999.); v = np.zeros((R, K)); L = 15.; self.pos = np.full((n, R, K), -999., np.float32); self.vel = np.zeros((n, R, K), np.float32)
        gap = np.array([[r.uniform(1.25, 1.75) for _ in range(K)] for _ in range(R)]); self.col = np.array([[r.randrange(len(COLS)) for _ in range(K)] for _ in range(R)]); born = np.array([self.open[j] for j in rows]); phase = np.array([r.uniform(0, 6) for _ in rows]); live = np.zeros(R, bool); past = np.zeros(R, int); leave = None; rush = np.array([r.uniform(48, 70) for _ in rows]); self.base = np.zeros((n, R), int)
        for i in range(n):
            b = clock.beat(min(i, clock.n)); dt = 1 / 30.
            for q in np.where(~live & (born <= b))[0]:
                live[q] = True; run = born[q] > 0; x[q] = (-11. if run else L) - np.cumsum(gap[q]) * (1.35 if run else 1); v[q] = 24. if run else .5
            lead = np.concatenate([np.full((R, 1), 1e3), x[:, :-1]], 1); s = lead - x - .95; crawl = .55 + .5 * np.sin(b * .9 + phase[:, None] + x * .35); v0 = np.where(b > GONE, 34., np.where(x > -3, .5 + crawl, 24.)); lv = np.concatenate([np.full((R, 1), 9.), v[:, :-1]], 1)
            if b > GONE and leave is None: leave = i
            want = .25 + v * .32 + v * (v - lv) / 10; a = 9 * (1 - (v / v0) ** 2 - (np.maximum(want, 0) / np.maximum(s, .05)) ** 2); v = np.clip(v + np.clip(a, -60, 9) * dt, 0, 34); x = np.where((b > GONE) & (x < -14), 999., x); v = v if leave is None else np.repeat((rush * (i - leave) / 30.)[:, None], K, 1)      # and one day everybody goes
            x = np.where(live[:, None], np.minimum(x + v * dt, np.where(b > GONE, 1e3, lead - .97)), x)
            if b < GONE - 1:                                           # one leaves at the far end, another comes in at the back
                for q in np.where(live & (x[:, 0] > L + 1))[0]: x[q] = np.append(x[q, 1:], min(x[q, -1] - gap[q, 0], -L - 1)); v[q] = np.append(v[q, 1:], v[q, -1]); gap[q] = np.roll(gap[q], -1); past[q] += 1
            self.pos[i] = x; self.vel[i] = v; self.base[i] = past

    def lanes(self, b): return max([2] + [n for t, n in CLICKS if t <= b])

    # ------------------------------------------------------------ one picture
    def draw(self, b, i):
        c = kit.canvas(W, H, GRASS); i = min(i, len(self.pos) - 1); n = self.lanes(b); sh = next((2 * math.exp(-6 * (b - t)) for t, _ in CLICKS[::-1] if t <= b), 0) if b < 28 else 0
        self.ground(c, b); beat = 0 if b >= 26 else int(round(4 * pulse(b, 3.5))); left = [q for q in self.lots if self.dead[q[:2]] > b - .9]
        items = [(i0 + j0 + 1.2, 0, (i0, j0, k, v)) for i0, j0, k, v in left]; P = self.pos[i]; V = self.vel[i]
        for q, j in enumerate(self.rows):
            if self.open[j] > b: continue
            way = 1 if j > 0 else -1                                  # a row is counted from where it crosses the middle of the picture
            for k in range(P.shape[1]):
                x = (P[q, k] + abs(j)) * way + (0 if way > 0 else -.8); X, Y = scr(x, j)
                if -30 < X < W + 30 and -30 < Y < H + 30: items.append((x + j + .3, 1, (x, j, way, int(self.col[q, (k + self.base[i][q]) % P.shape[1]]), V[q, k] < 1.5)))
        items.append((-.1, 2, None)); mine = self.mine(b)
        if mine: items.append((mine[0] + mine[1] + .3, 1, (mine[0], mine[1], 1, 0, False)))
        for _, what, a in sorted(items, key=lambda v: v[0]):
            if what == 1: x, y = scr(a[0], a[1]); kit.blit(c, car(COLS[a[3]], a[2], a[4]), round(x) - 20, round(y) - 20)
            elif what == 2: self.home(c, b)
            else:
                i0, j0, k, v = a; t = b - self.dead[(i0, j0)]; x, y = scr(i0, j0); far = (i0 + j0) // 2 % 2
                if t < 0: kit.blit(c, block(k, v, beat if far else 4 - beat if b < 26 else 0), x - 60, y - 110)
                else:                                                 # it goes down in its own dust
                    im, m = block(k, v, 0); d = int(130 * t * t); h = max(0, 150 - d); kit.blit(c, (im[:h], m[:h]), x - 60 + 2 * math.sin(t * 60), y - 110 + d)
                    for q in range(7): u = clamp(t / .9); ell(c, x + 30 * math.sin(q * 2.4) * (.6 + u), y + 14 + 9 * math.cos(q * 1.9) - 8 * u, 11 * (1 - u) + 1, 8 * (1 - u) + 1, (226, 214, 190), (186, 172, 148))
        for t, x, y, s in ((8.1, 0, 3, 'MY HOUSE'), (12.1, -3, 6, 'THE LAKE'), (14.1, 3, -4, 'THE SCHOOL'), (16.1, -2, 9, 'MY NEW HOUSE'), (18.6, 1, -8, 'THE CHURCH?'), (21, -1, 12, 'MOM'), (32.4, -1.4, -.6, 'JUST ME')):
            if t <= b < t + 1.9: X, Y = scr(x, y); self.bubble(c, s, X, Y - 40 - 8 * (b - t))
        if sh > .6: c = np.roll(c, 1, 0)
        self.ui(c, b, n); return c

    def ground(self, c, b):
        done = max([j for j in self.open if self.open[j] <= b and j > 0]); low = min(j for j in self.open if self.open[j] <= b)
        for j in range(-26, 26):                                      # mown in stripes, so the land has a grain
            if j % 2: a, z = scr(-40, j), scr(40, j); e, f = scr(40, j + 1), scr(-40, j + 1); poly(c, [a, z, e, f], GRASS2)
        for lo, hi in ((1, done + 1), (low, -1)):
            for grow, col in ((.18, KERB), (0, ROAD)): poly(c, [scr(-40, lo - (grow if lo != 1 else .1)), scr(40, lo - (grow if lo != 1 else .1)), scr(40, hi + (grow if hi != -1 else .1)), scr(-40, hi + (grow if hi != -1 else .1))], col)
            for j in range(lo + 1, hi):
                for i in range(-22, 22, 2): line(c, [scr(i, j), scr(i + .9, j)], PAINT)
        for i in range(-12, 13, 2):
            if abs(i) > 1: x, y = scr(i, 0); tree(c, x, y + 3, .9 + .1 * (pulse(b) if b < 27 else 0))

    def home(self, c, b):
        """The house on the median. It was there on frame 0."""
        kit.blit(c, block('house', 2, 0 if b > 26 else int(4 * pulse(b + .5, 3.5))), scr(-1, -1)[0] - 60, scr(-1, -1)[1] - 110)

    def mine(self, b):
        if b < OUT: return None
        u = ease((b - OUT) / 1.1); v = ease((b - OUT - 1.2) / 2); return (lerp(-.1, .5, u) + 3.2 * v, lerp(.1, 1., u))

    def bubble(self, c, s, x, y): w = len(s) * 12 + 10; x = clamp(x, 22 + w / 2, 304 - w / 2); y -= 10; rect(c, x - w / 2 - 1, y - 1, w + 2, 26, INK); rect(c, x - w / 2, y, w, 24, HI); poly(c, [(x - 6, y + 24), (x + 6, y + 24), (x, y + 33)], HI); text(c, s, x + 1, y + 5, INK, 2, 'c')

    def box(self, c, x, y, w, h, col=PANEL, down=False): rect(c, x - 1, y - 1, w + 2, h + 2, INK); rect(c, x, y, w, h, LO if not down else HI); rect(c, x, y, w - 2, h - 2, HI if not down else LO); rect(c, x + 2, y + 2, w - 4, h - 4, col)

    def ui(self, c, b, n):
        F = 'LiberationSans-Regular.ttf'; B = 'Inter-Bold.otf'; bad = b < 4.3 or 6.4 <= b < 8.3 or 10.4 <= b < 12.2 or 26.5 <= b < 29 or b >= 36.8
        msg = ('TRAFFIC IS BAD', (206, 44, 40)) if bad else ('FIXED IT!', (30, 124, 70)) if b < 12 else ('ONE MORE' if int(b) % 2 else 'AND ONE MORE', NAVY) if b < 26.5 else ('NO TRAFFIC!', (30, 124, 70)) if 31.2 <= b < 34.6 else ('HELLO?', NAVY) if b < 31.2 else ('ONE CAR', NAVY)
        self.box(c, 20, 84, 286, 82); rect(c, 23, 87, 280, 13, NAVY); text(c, 'MAYOR', 28, 90, HI, 1, bold=1); text(c, kit.credit(self.credit, 38, b), 299, 90, (190, 206, 236), 1, 'r'); j = 2 * math.sin(b * 40) * math.exp(-4 * ((b - 26.5) % 100)) if 26.5 < b < 28 else 0
        text(c, msg[0], 163 + j, 106, msg[1], 33 if len(msg[0]) > 11 else 36, 'c', B); pop = self.pop(b); text(c, 'LANES %d' % n, 30, 146, INK, 2); text(c, 'PEOPLE %s' % format(pop, ','), 299, 146, (206, 44, 40) if pop < 100 else INK, 2, 'r')
        # the only button there is, and the hand that cannot leave it alone
        press = any(-.25 <= b - t < .1 for t, _ in CLICKS) or b > 39.2; y = 452; self.box(c, 62, y, 200, 44, (246, 206, 84), press); text(c, 'ADD A LANE', 162 + press, y + 14 + press, INK, 22, 'c', B)
        away = ease((b - 27) / 1.5) * (1 - ease((b - 37.4) / 1.6)); hx, hy = lerp(222, 316, away), lerp(y + 24, 560, away); hy += 3 * press - 0; hx += 3 * math.sin(b * 1.3)
        poly(c, [(hx, hy), (hx + 4, hy), (hx + 5, hy + 11), (hx + 19, hy + 14), (hx + 21, hy + 20), (hx + 18, hy + 33), (hx + 3, hy + 33), (hx - 6, hy + 21), (hx - 4, hy + 17), (hx, hy + 20)], HI, INK); [line(c, [(hx + q, hy + 13 + q // 5), (hx + q, hy + 19)], INK) for q in (9, 14)]
        if 31.2 <= b < 34:
            for k in range(60): u = (b - 31.2) * .5; rect(c, (k * 53) % W + 8 * math.sin(b * 3 + k), -20 + ((k * 97) % 260) + 420 * u - 60, 4, 3 + k % 3, COLS[k % 6])

    def pop(self, b):
        """People left: they go with their houses."""
        if b >= GONE: return 1
        gone = sum(1 for q in self.lots if self.dead[q[:2]] <= b) / len(self.lots); return int(48200 * max(.02, 1 - gone) ** 1.1)
