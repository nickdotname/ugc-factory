"""FITTED SHEET: a one-bit handheld (ink on silver, no greys, everything dithered) with a crank you turn to pull.
The sheet is a real cloth: 13 x 11 points in space held by springs, with an elastic hem. It is on the bed the wrong way round, so the
fourth corner always costs the one opposite. Turned round it fits: four of four. Then he lies down."""
import math, random
import numpy as np, cv2
from . import kit
from .kit import bayer, clamp, ease, lerp, pulse, person, text, walk

INK, PAPER = (43, 40, 34), (206, 205, 192)
W, H = 216, 384
CX, CY, BW, BH = 108, 188, 112, 130                                  # the bed
NX, NY, RW, RH = 13, 11, 126., 96.                                   # the sheet: its long side starts across the bed
BED = [(CX - BW / 2, CY + BH / 2), (CX + BW / 2, CY + BH / 2), (CX + BW / 2, CY - BH / 2), (CX - BW / 2, CY - BH / 2)]      # near left, near right, far right, far left
NODE = [(NY - 1, 0), (NY - 1, NX - 1), (0, NX - 1), (0, 0)]
# (beat, 'on' or 'pop', corner of the bed)
PLAN = [(2, 'on', 0), (5, 'on', 1), (8, 'on', 2), (11, 'on', 3), (12, 'pop', 1), (14.4, 'on', 1), (15.2, 'pop', 3), (17, 'on', 3), (17.6, 'pop', 1), (19, 'on', 1), (19.4, 'pop', 3), (19.7, 'pop', 0),
        (21.6, 'pop', 1), (21.7, 'pop', 2), (25.6, 'on', 0), (27, 'on', 1), (28.4, 'on', 2), (30, 'on', 3), (35, 'pop', 0), (35.5, 'pop', 2), (36, 'pop', 1), (36.2, 'pop', 3)]
TURN = (22, 24.4); LIE = 33.2; WRAP = 36.1


class Game:
    W, H, TICKS, FADE = W, H, 40, 9
    CAPTION = 'putting on a fitted sheet, alone'
    SFX = [('clack', b, .8) for b, k, c in PLAN if k == 'on'] + [('pop', b, 1.) for b, k, c in PLAN if k == 'pop'] + [('hop', 22, .6), ('win', 30.1, .9), ('hop', 32.6, .6), ('bump', LIE, .7), ('lose', 37, .8)]

    def __init__(self, clock, seed, credit):
        self.credit = credit; self.clock = clock; r = np.random.default_rng(seed); n = clock.n + 1
        jj, ii = np.meshgrid(np.arange(NX), np.arange(NY)); sx, sy = RW / (NX - 1), RH / (NY - 1)
        p = np.stack([CX + (jj - 6) * sx * .72 + r.normal(0, 2, jj.shape), CY + 6 + (ii - 5) * sy * .8 + r.normal(0, 2, jj.shape), 6 + 6 * r.random(jj.shape)], 2); v = np.zeros_like(p)
        self.pos = np.zeros((n, NY, NX, 3), np.float32); held = {}; self.hand = []; self.state = []; on = set(); hem = np.zeros((NY, NX), bool); hem[0] = hem[-1] = True; hem[:, 0] = hem[:, -1] = True
        node = list(NODE); done = 0; dt = 1 / 60.
        for i in range(n):
            b = clock.beat(min(i, clock.n)); turned = b >= TURN[1]
            if turned and node[0] == NODE[0]: node = [NODE[k] for k in (1, 2, 3, 0)]                     # the same bed corner now takes the next corner of the sheet
            while done < len(PLAN) and PLAN[done][0] <= b:
                _, k, c = PLAN[done]; done += 1
                if k == 'on': on.add(c)
                else:
                    on.discard(c); y, x = node[c]; d = np.hypot(jj - x, ii - y); push = np.exp(-(d / 3.2) ** 2)[..., None]
                    v += push * np.array([(CX - BED[c][0]) * 5.5, (CY - BED[c][1]) * 5.5, 230.])
            pins = {c: (*BED[c], 1.) for c in on}; pull = next(((t, c) for t, k, c in PLAN if k == 'on' and t - 1.25 <= b < t), None); hand = None
            if pull:
                t, c = pull; u = ease((b - t + 1.25) / 1.25)
                if held.get('t') != t: held = dict(t=t, a=p[node[c]].copy())
                q = held['a'] * (1 - u) + np.array([BED[c][0] + (BED[c][0] - CX) * .10 * math.sin(u * 3.14), BED[c][1] + (BED[c][1] - CY) * .10 * math.sin(u * 3.14), 9 * math.sin(u * 3.14)]) * u; pins[c] = tuple(q); hand = (float(q[0]), float(q[1] - q[2] * .6), c)
            for sub in range(2):
                v[..., 2] -= 520 * dt; v *= .955; q = p + v * dt
                if b >= WRAP:
                    a = np.array([CX, CY, 0.]); d = q - a; r2 = np.sqrt((d[..., 0] / 1.) ** 2 + (d[..., 1] / 1.35) ** 2) + 1e-6; f = np.minimum(1, 30 / r2)[..., None]; q = a + d * np.concatenate([1 - .10 * (1 - f), 1 - .10 * (1 - f), np.ones_like(f)], 2); lump = np.maximum(0, 1 - (r2 / 34) ** 2) * (19 + 5 * math.sin(b * math.pi)); q[..., 2] = np.maximum(q[..., 2], lump)
                if TURN[0] <= b < TURN[1]:
                    u = ease((b - TURN[0]) / (TURN[1] - TURN[0])); a = -u * math.pi / 2; X, Y = (jj - 6) * sx * .9, (ii - 5) * sy * .9; k = .16
                    T = np.stack([CX + X * math.cos(a) - Y * math.sin(a), CY + X * math.sin(a) + Y * math.cos(a), 30 * math.sin(u * math.pi) + 8 * np.sin(jj * .8 + b * 5)], 2); q += (T - q) * k
                for it in range(7):
                    for axis, L in ((1, sx), (0, sy)):
                        for s in (0, 1):
                            A = (slice(None), slice(s, NX - 1, 2)) if axis else (slice(s, NY - 1, 2), slice(None)); B = (slice(None), slice(s + 1, NX, 2)) if axis else (slice(s + 1, NY, 2), slice(None))
                            d = q[B] - q[A]; l = np.linalg.norm(d, axis=2, keepdims=True) + 1e-6; LL = np.where((hem[A] & hem[B])[..., None], L * .74, L); st = np.where(l > LL, .42, .16); d *= (l - LL) / l * st * .5 * 2; q[A] += d * .5; q[B] -= d * .5
                    for A, B in (((slice(0, -1), slice(0, -1)), (slice(1, None), slice(1, None))), ((slice(1, None), slice(0, -1)), (slice(0, -1), slice(1, None)))):
                        d = q[B] - q[A]; l = np.linalg.norm(d, axis=2, keepdims=True) + 1e-6; d *= (l - math.hypot(sx, sy)) / l * .10; q[A] += d; q[B] -= d
                    for c, P3 in pins.items(): q[node[c]] = P3
                    q[..., 2] = np.maximum(q[..., 2], 0)
                v = (q - p) / dt; sp = np.linalg.norm(v, axis=2, keepdims=True); v *= np.minimum(1, 900 / (sp + 1e-6)); p = q
            self.pos[i] = p; self.hand.append(hand); self.state.append(frozenset(on))
        self.ii, self.jj = ii, jj

    def man(self, b):
        """Where he stands: (x, y, facing, corner or None, how far along a run)."""
        spot = lambda c: (BED[c][0] + (-15 if c in (0, 3) else 15), BED[c][1] + (9 if c < 2 else 3))
        on = [(t, c) for t, k, c in PLAN if k == 'on']; a = (-3, on[0][1])
        for t, c in on:
            if b < t + .15:
                s, e = a[0] + .15, t - 1.25
                if b >= e or a[1] == c: return (*spot(c), None, c, 0)
                ring = [spot(k) for k in range(4)]; d = (c - a[1]) % 4; path = [ring[(a[1] + k) % 4] for k in range(d + 1)] if d <= 2 else [ring[a[1]], ring[c]]
                u = clamp((b - s) / max(.05, e - s)) * (len(path) - 1); k = min(int(u), len(path) - 2); x0, y0 = path[k]; x1, y1 = path[k + 1]; return (lerp(x0, x1, u - k), lerp(y0, y1, u - k), 1 if x1 > x0 else -1, None, u * 5 + .1)
            a = (t, c)
        return (*spot(3), 1, None, 0)

    def draw(self, b, i):
        g = np.full((H, W), 12, np.uint8); ink = np.zeros((H, W), np.uint8); L = lambda pts, w=1: cv2.polylines(g, [kit.P(pts)], False, 118, w)
        # the room, from above: dark boards, a rug, the bed (bright, so the little man and the cloth read at once)
        for k in range(8, H, 26):
            L([(0, k), (W, k)])
            for q in range(3): x = (k * 7 + q * 83) % W; L([(x, k), (x, k + 26)])
        cv2.ellipse(g, (CX, CY + 24), (112, 76), 0, 0, 360, 96, -1); cv2.ellipse(g, (CX, CY + 24), (106, 70), 0, 0, 360, 255, 1); cv2.ellipse(g, (CX, CY + 24), (112, 76), 0, 0, 360, 255, 1)
        shake = 1 if any(0 <= b - t < .25 for t, k, c in PLAN if k == 'pop') else 0
        def box(x, y, w, h, col, r=0): kit.rect(g, x, y, w, h, col); ink[int(y):int(y + h), int(x):int(x + w)] = 0; cv2.rectangle(ink, (int(x), int(y)), (int(x + w) - 1, int(y + h) - 1), 1, 1)
        x0, y0 = CX - BW / 2, CY - BH / 2; box(x0 - 2, y0 - 2, BW + 4, BH + 9, 0); box(x0 - 5, y0 - 11, BW + 10, 13, 128); box(x0, y0, BW, BH, 255)
        for yy in range(5):
            for xx in range(4): cv2.circle(ink, (int(x0 + 14 + xx * 28), int(y0 + 14 + yy * 26)), 1, 1, -1)
        on = self.state[min(i, len(self.state) - 1)]; p = self.pos[min(i, len(self.pos) - 1)]; x, y, f, corner, run = self.man(b); hand = self.hand[min(i, len(self.hand) - 1)]
        c = np.where((ink > 0)[..., None] | (g / 255. < bayer(W, H))[..., None], np.uint8(INK), np.uint8(PAPER)); lying = b >= LIE
        look = dict(skin=PAPER, hair=INK, top=PAPER, pants=INK, shoe=PAPER, line=INK, sleeve=PAPER, rim=PAPER); step = int(b * 8) / 8
        def him():
            hop = 0
            if corner is not None:
                t = next((t for t, k, q in PLAN if k == 'on' and q == corner and b < t + .15), 0); u = clamp((b - t + 1.25) / 1.25); s = 1 if corner in (0, 3) else -1; tug = math.sin(int(b * 12) * 1.7) * 5 * (u > .55)
                pose = dict(lean=-22 * u + tug, al=(95, 80 + tug), ar=(75, 88 + tug), ll=(28, 6), lr=(-24, -34)); person(c, x, y, 4, pose, face=s, mouth='flat', **look); self.sweat(c, x, y - 44, b, 2 if b < 12 else 4)
            elif run: person(c, x, y, 4, walk(int(run * 3) / 3 * 1.6, 1.5), face=f, mouth='o' if b > 12 else None, **look)
            elif TURN[0] - 1.5 < b < TURN[1] + .5: person(c, x, y, 4, dict(al=(150, 175), ar=(130, 165)), face=1, mouth='o', **look)
            elif 30 < b < LIE:
                u = clamp((b - 32.2) / 1.) ; X, Y = lerp(x, CX, u), lerp(y + 12, CY + 26, u) - math.sin(u * math.pi) * 20; up = pulse(b) * 5
                person(c, X, Y - (up if u == 0 else 0), 4, dict(al=(165, 170), ar=(195, 190), ll=(14, 4), lr=(-14, -4)), face=0, mouth='smile', **look)
            else: person(c, x, y, 4, face=f or 1, **look)
        behind = y < CY and not (30 < b < LIE and b > 32.2)
        if behind and not lying: him()
        if b < WRAP + .4: self.cloth(c, p, b, turned=b >= TURN[1])
        if lying: self.sleeper(c, b)
        elif not behind: him()
        for t, k, q in PLAN:                                         # what a corner sounds like
            if k == 'pop' and 0 <= b - t < .8:
                X, Y = BED[q]; r = 9 + 16 * (b - t); n = 9; s = [(X + math.cos(a * 2 * math.pi / n) * (r if a % 1 == 0 else r * .5), Y + math.sin(a * 2 * math.pi / n) * (r if a % 1 == 0 else r * .5)) for a in np.arange(0, n, .5)]
                if b - t < .45: kit.poly(c, s, PAPER, INK)
                text(c, 'POP', clamp(X, 34, 170), Y - 8 - 20 * (b - t), INK, 2, 'c', out=PAPER, outw=2)
        # the score and the crank
        kit.rect(c, 0, 0, W, 84, INK); kit.rect(c, 0, 82, W, 2, PAPER); n = len(on); big = lambda *l: [text(c, t, 100, 47 + 18 * k + 8 * (len(l) == 1), PAPER, 2, 'c', bold=1) for k, t in enumerate(l)]
        if b < 2.4 or b >= 38.6: [text(c, t, 100, 35 + 23 * k, PAPER, 3, 'c', bold=1) for k, t in enumerate(('FITTED', 'SHEET'))]
        elif 22 <= b < 25: big('WRONG WAY', 'ROUND')
        elif b >= 37: big('SHEET WINS')
        else:
            full = n == 4 and int(b) % 2 == 0
            if full: kit.rect(c, 0, 0, W, 82, PAPER)
            a, z = (INK, PAPER) if full else (PAPER, INK); text(c, 'CORNERS', 14, 48, a, 1); text(c, '%d/4' % n, 188, 47, a, 4, 'r', bold=1)
            for k, q in enumerate((3, 2, 0, 1)):                    # the bed in small: which corners hold
                X, Y = 16 + k % 2 * 20, 59 + k // 2 * 9; kit.rect(c, X, Y, 17, 7, a); kit.rect(c, X + 1, Y + 1, 15, 5, a if q in on else z)
        self.crank(c, b, hand); return np.roll(c, 2, 0) if shake else c

    def sweat(self, c, x, y, b, n):
        for k in range(n):
            u = (b * 1.5 + k / n) % 1; a = (k * 2.4) % 3.1 + 3.2; r = 8 + 12 * u; kit.rect(c, x + math.cos(a) * r, y + math.sin(a) * r + 9 * u * u, 2, 3, INK)

    def cloth(self, c, p, b, turned):
        X, Y = p[..., 0], p[..., 1] - p[..., 2] * .62; a = p[1:, 1:] - p[:-1, :-1]; d = p[1:, :-1] - p[:-1, 1:]; N = np.cross(a, d); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-6; N *= np.sign(N[..., 2:] + 1e-9)
        sh = np.clip(.46 + .62 * (N @ np.array([-.55, -.45, .70])) ** 3, .1, 1.); z = (p[1:, 1:, 2] + p[:-1, :-1, 2] + p[1:, :-1, 2] + p[:-1, 1:, 2]) / 4 + Y[:-1, :-1] * .02; B = bayer(W, H)
        g = np.full((H, W), 0, np.uint8); m = np.zeros((H, W), np.uint8); lines = np.zeros((H, W), np.uint8)
        for k in np.argsort(z.ravel()):
            j, i = divmod(int(k), NX - 1); q = kit.P([(X[j, i], Y[j, i]), (X[j, i + 1], Y[j, i + 1]), (X[j + 1, i + 1], Y[j + 1, i + 1]), (X[j + 1, i], Y[j + 1, i])]); s = float(sh[j, i])
            s = (.25 if (i // 2) % 2 == 0 else 1.) if s > .55 else (.125 if (i // 2) % 2 == 0 else .625)      # a striped sheet, in four clean tones
            cv2.fillPoly(g, [q], int(254 * s)); cv2.fillPoly(m, [q], 1)
        edge = cv2.dilate(m, np.ones((3, 3), np.uint8)) - m; shadow = np.roll(np.roll(m, 3, 0), 3, 1) & (1 - m); c[(shadow > 0) & (B > .45)] = INK
        k = m > 0; c[k] = np.where((g / 255. < B)[..., None], np.uint8(INK), np.uint8(PAPER))[k]; c[edge > 0] = INK
        rim = [(X[0, i], Y[0, i]) for i in range(NX)] + [(X[j, -1], Y[j, -1]) for j in range(NY)] + [(X[-1, i], Y[-1, i]) for i in range(NX)][::-1] + [(X[j, 0], Y[j, 0]) for j in range(NY)][::-1]; kit.line(c, rim, INK)

    def sleeper(self, c, b):
        u = clamp((b - LIE) * 3); snug = b >= WRAP + .4; Y = CY - 40; br = math.sin(b * math.pi / 2) * 1.2
        if not snug:
            kit.poly(c, [(CX - 9, Y + 6), (CX + 9, Y + 6), (CX + 8, Y + 34), (CX - 8, Y + 34)], PAPER, INK); kit.poly(c, [(CX - 8, Y + 34), (CX + 8, Y + 34), (CX + 7, Y + 60), (CX - 7, Y + 60)], INK)
            for s in (-1, 1): kit.line(c, [(CX + s * 9, Y + 9), (CX + s * 24, Y - 2)], INK, 5); kit.line(c, [(CX + s * 9, Y + 9), (CX + s * 24, Y - 2)], PAPER, 3)
        if snug:                                                     # what is left of him
            w = 24 + br + 3 * math.exp(-4 * (b - WRAP - .4)) * math.sin(b * 30); X = CX + (2 if int(b * 2) % 2 else -2) * (b < 38); m = np.zeros((H, W), np.uint8); body = [(X - w * .6, Y + 6), (X + w * .6, Y + 6), (X + w, Y + 26), (X + w * .9, Y + 54), (X + w * .35, Y + 80), (X - w * .35, Y + 80), (X - w * .9, Y + 54), (X - w, Y + 26)]
            for q in (-1, 1): kit.ell(c, X + q * 6, Y + 82 + 2 * math.sin(b * 6.28 + q), 4, 6, PAPER, INK)
            kit.poly(m, body, 1); c[cv2.dilate(m, np.ones((3, 3), np.uint8)) > 0] = INK; c[m > 0] = PAPER; yy, xx = np.mgrid[:H, :W]; st = ((yy + .5 * (xx - X) + .012 * (xx - X) ** 2 - Y) // 9 % 2 < 1) & (m > 0); c[st & (bayer(W, H) > .25)] = INK
        Y -= 0 if not snug else 2 + br; kit.ell(c, CX, Y, 9, 10, PAPER, INK); kit.ell(c, CX, Y - 5, 9, 6, INK); wide = b >= 34.6
        for s in (-1, 1):
            if wide and not snug or 35 <= b < 38: kit.ell(c, CX + s * 4, Y + 2, 2, 2, PAPER, INK); kit.rect(c, CX + s * 4, Y + 2, 1, 1, INK)
            else: kit.rect(c, CX + s * 4 - 2, Y + 2, 4, 1, INK)
        kit.rect(c, CX - 2, Y + 6, 5, 1, INK)
        if b > 37.6:
            for k in range(3): q = (b * .5 + k / 3) % 1; text(c, 'Z', CX + 14 + 20 * q, Y - 6 - 24 * q, INK, 1 + (q > .4), out=PAPER)

    def crank(self, c, b, hand):
        kit.rect(c, 0, 266, W, 118, PAPER); kit.rect(c, 0, 268, W, 1, INK); text(c, kit.credit(self.credit, 33, b), 100, 291, INK, 1, 'c'); x, y = 108, 340; a = b * 4.4 if hand else b * .5
        if hand and (b % 1) > .55: a += math.sin(b * 60) * .12                                                       # it sticks
        kit.ell(c, x, y, 30, 30, INK); kit.ell(c, x, y, 25, 25, PAPER)
        for k in range(8): q = a + k * math.pi / 4; kit.line(c, [(x + math.cos(q) * 18, y + math.sin(q) * 18), (x + math.cos(q) * 24, y + math.sin(q) * 24)], INK)
        hx, hy = x + math.cos(a) * 36, y + math.sin(a) * 34; kit.line(c, [(x, y), (hx, hy)], INK, 9); kit.line(c, [(x, y), (hx, hy)], PAPER, 3); kit.ell(c, hx, hy, 9, 9, INK); kit.ell(c, hx - 2, hy - 2, 4, 4, PAPER); kit.ell(c, x, y, 5, 5, INK)
        t = ('PULL! HARDER!' if b > 12 else 'CRANK TO PULL') if b < 21.5 else 'TURN IT' if b < 24.6 else 'CRANK TO PULL' if b < 30 else 'DO NOT MOVE' if b < 34 else 'HE MOVED'; text(c, t, 100, 273, INK, 2, 'c')
