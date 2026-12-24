"""PARALLEL PARK: a vector screen of 1981 (white lines on black, one hot orange car, letters made of strokes).
A real car on real arcs: it reverses on two of them, meets the curb, tries again, saws back and forth while the pavement and the windows
fill up, and gets in perfectly. Then the sign is lit. The hook lifts it out and the next car pulls up, which is frame 0."""
import math, random
import numpy as np, cv2
from .kit import STROKES, credit, ease, lerp, clamp, pulse

R = 4.2; GAP = 3.25; CX = .3; CURB = 1.35; START = (-1.85, 4.2, 0.)
AMBER, HOT, COLD, DIM = (255, 196, 84), (255, 96, 30), (216, 232, 236), (92, 112, 120)


def back(p, turn, straight=0., turn2=None):
    """The rear axle's path in reverse: wheels right until the car has turned by `turn`, straight on, wheels left again."""
    x, y, th = p; out = [p]; ds = .04
    for want, sg in ((-turn, -1), (None, 0), (-turn + (turn if turn2 is None else turn2), 1)):
        for _ in range(int(straight / ds) if want is None else int(abs(want - th) * R / ds)):
            th += sg * ds / R; x -= math.sin(th) * ds; y -= math.cos(th) * ds; out.append((x, y, th))
    return out


class Game:
    W, H, TICKS, FADE = 1080, 1920, 40, 0
    CAPTION = 'parallel parking with people watching'

    def __init__(self, clock, seed, credit_):
        self.clock, self.credit = clock, credit_; r = random.Random(seed)
        a1 = back((-1.85, 3.1, 0), math.radians(64), .55, 0); a2 = back((-1.85, 2.35, 0), math.radians(25)); a3 = back(START, math.acos(1 - (CX + 1.85) / (2 * R)))
        saw = [a2[-1]]
        for k in range(10): x, y, th = saw[-1]; saw.append((x + .035, -1.95 if k % 2 else -.75, (-.09 if k % 2 else .10) * (1 if k < 9 else 0)))
        S = [(0, 2, [(-1.85, 1., 0), (-1.85, 3.1, 0)]), (3, 6, a1), (7, 8.5, a1[::-1]), (8.5, 9, [(-1.85, 3.1, 0), (-1.85, 2.35, 0)]), (9, 12, a2)]
        S += [(14 + k * .8, 14.7 + k * .8, [saw[k], saw[k + 1]]) for k in range(10)]
        S += [(22.2, 24, [saw[-1], (-1.0, 1.2, -.42), (-1.85, 4.2, -.1), START]), (24.4, 28, a3)]
        self.S = S; self.shake = [6.0]; self.moves = [3, 7, 8.5, 9] + [14 + k * .8 for k in range(10)] + [22.2, 24.4]
        come = [2, 6, 6.5, 8, 9.5, 12, 12.5, 14, 14.8, 15.6, 16.4, 17.2, 18, 18.4, 18.8, 19.2, 19.6, 20, 20.4, 20.8, 21.2, 21.6, 22, 22.4, 22.8, 23.2]
        spots = [(1.9 + (k % 3) * .62 + r.uniform(-.1, .1), -5.6 + k * .5 + r.uniform(-.1, .1)) for k in range(len(come))]; r.shuffle(spots)
        self.people = [(c, x, y, r.choice((-1, 1)), r.uniform(.88, 1.12), r.random()) for c, (x, y) in zip(come, spots)]
        self.windows = [(fy, fz) for fy in range(-6, 10, 3) for fz in (2.6, 5.4)]; r.shuffle(self.windows); self.look = [(12.5 + k * 1.05, w) for k, w in enumerate(self.windows[:10])]
        self.SFX = [('horn', 0, .4), ('bump', 6, 1), ('no', 12, .6)] + [('clack', 14 + k * .8, .7) for k in range(10)] + [('horn', 17, .4), ('horn', 20.2, .5), ('horn', 20.8, .5), ('win', 28, .9), ('no', 32, .9), ('lose', 34, .8), ('clack', 36, 1)]
        self.sparks = [(r.uniform(0, 6.28), r.uniform(.5, 1)) for _ in range(26)]

    # ------------------------------------------------------------ where things are
    def car(self, b):
        p = self.S[0][2][0]
        for s, e, path in self.S:
            if b < s: break
            u = ease((b - s) / (e - s)) * (len(path) - 1); k = min(int(u), len(path) - 2); f = u - k; p = tuple(lerp(path[k][q], path[k + 1][q], f) for q in range(3))
        return p

    def view(self, b):
        u = ease((b - 26.5) / 2) * (1 - ease((b - 35.5) / 2.5)); s = ease((b - 12) / 2) * (1 - ease((b - 22) / 2)); w = math.sin(b * math.pi / 20)
        eye = np.array([lerp(-6.4, -4.6, u) + .5 * w + .5 * s, lerp(-11.4, -8.2, u) + .8 * s, lerp(11.6, 6.6, u) - 1.2 * s]); at = np.array([lerp(.75, 1.0, u), lerp(.4, .5, u), lerp(.2, .9, u)])
        q = 1 - ease(b / 3.4) if b < 20 else ease((b - 38) / 1.9)                       # it opens on its own bumper, and ends there
        if q > 0: cy = self.car(b)[1] if b < 20 else lerp(-11, 1., ease((b - 38.2) / 1.8)); eye = lerp(eye, np.array([-3.7, cy - 7.2, 3.1]), q); at = lerp(at, np.array([-1.2, cy + 3.5, .9]), q)
        f = at - eye; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); return eye, r, np.cross(r, f), f

    def px(self, p):
        e, r, u, f = self.V; d = np.asarray(p, float) - e; z = max(.3, d @ f); return (505 + 1500 * (d @ r) / z + self.sx, 1030 - 1500 * (d @ u) / z)

    # ------------------------------------------------------------ the beam
    def seg(self, pts, col, w=4, close=False, dots=True):
        q = np.round(np.array(pts) * 4).astype(np.int32).reshape(-1, 1, 2); cv2.polylines(self.c, [q], close, col, w, cv2.LINE_AA, 2)
        if dots and w > 2:
            for x, y in pts: cv2.circle(self.c, (int(x), int(y)), w // 2 + (2 if w > 3 else 1), tuple(min(255, int(v * 1.25 + 30)) for v in col), -1, cv2.LINE_AA)

    def face(self, pts, col, w=4): q = [self.px(p) for p in pts]; cv2.fillPoly(self.c, [np.round(q).astype(np.int32).reshape(-1, 1, 2)], (0, 0, 0)); self.seg(q, col, w, True)

    def write(self, s, x, y, h, col, align='c', w=5, on=1., plate=True):
        k = h / 6; adv = k * 5.6; W = len(s) * adv - 1.6 * k; x0 = x - W / 2 if align == 'c' else x - W if align == 'r' else x; left = on * len(s)
        if plate: cv2.rectangle(self.c, (int(x0 - 18), int(y - 16)), (int(x0 + min(1, on) * W + 18), int(y + h + 16)), (0, 0, 0), -1)
        for j, ch in enumerate(s):
            if j >= left: break
            for part in STROKES.get(ch, []): self.seg([(x0 + j * adv + p[0] * k, y + p[1] * k) for p in part], col, w)

    def solid(self, hull, col, w=4):
        """A closed box of 8 corners (lower ring, upper ring): the sides that face us, black inside, so nothing shows through."""
        h = np.array(hull); mid = h.mean(0)
        for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
            q = h[list(f)]; n = np.cross(q[1] - q[0], q[2] - q[1]); m = q.mean(0)
            if n @ (m - mid) < 0: n = -n
            if n @ (self.V[0] - m) > 0: self.face(q, col, w)

    def auto(self, x, y, th, col, w=4, z=0., steer=0., big=False):
        """A car by its rear axle. th is measured from straight up the street, + to the right."""
        co, si = math.cos(th), math.sin(th)
        def at(a, b, c): return (x + si * a + co * b, y + co * a - si * b, z + c)
        for a in (0, 2.55):
            for sd in (-1, 1):
                t2 = steer if a else 0; ca, sa = math.cos(t2), math.sin(t2)
                self.solid([at(a + ca * p - sa * q, sd * .8 + sa * p + ca * q, h) for h in (0, .55) for p, q in ((-.33, -.1), (.33, -.1), (.33, .1), (-.33, .1))], col, 3)
        self.solid([at(a, b, h) for h in (.3, .85) for a, b in ((-.85, -.9), (3.4, -.9), (3.4, .9), (-.85, .9))], col, w)
        self.solid([at(a, b, h) for h, k in ((.85, 0), (1.45, .22)) for a, b in ((-.35 + k, -.8 + k * .5), (2.3 - k * 2.4, -.8 + k * .5), (2.3 - k * 2.4, .8 - k * .5), (-.35 + k, .8 - k * .5))], col, w)
        for sd in (-1, 1): self.seg([self.px(at(-.86, sd * .75, .66)), self.px(at(-.86, sd * .45, .66))], col, w + 3)
        if big: self.seg([self.px(at(1.05, 0, 1.45)), self.px(at(1.05, 0, 2.2 + 0))], col, 3)

    def guy(self, x, y, s, col, up=0., step=0., nod=0.):
        rt = self.V[1]; p = lambda a, h: self.px((x + rt[0] * a * s, y + rt[1] * a * s, h * s))
        hd = [p(.2 * math.cos(k * math.pi / 3) + nod * .1, 1.62 + .2 * math.sin(k * math.pi / 3)) for k in range(6)]; cv2.fillPoly(self.c, [np.round(hd).astype(np.int32).reshape(-1, 1, 2)], (0, 0, 0)); self.seg(hd, col, 3, True, False)
        l = .2 + .12 * abs(step); self.seg([p(-l, 0), p(0, .72), p(l, 0)], col, 3, dots=False); self.seg([p(0, .72), p(0, 1.4)], col, 3, dots=False)
        h = lerp(.85, 1.95, up); m = lerp(1.05, 1.5, up); self.seg([p(-.42 + .1 * up, h), p(-.33, m), p(0, 1.3), p(.33, m), p(.42 - .1 * up, h)], col, 3, dots=False)

    # ------------------------------------------------------------ one picture
    def draw(self, b, i):
        self.c = np.zeros((1920, 1080, 3), np.uint8); self.sx = 0
        for s in self.shake:
            if 0 <= b - s < .8: self.sx = 16 * math.exp(-5 * (b - s)) * math.sin((b - s) * 40)
        self.V = self.view(b); x, y, th = self.car(b); won = 28 <= b < 32; sad = b >= 34; lift = ease((b - 36.3) / 2.2) if b > 36.3 else 0
        # the street: lane line running away, the curb, the house front with its windows
        for k in range(-5, 9): self.seg([self.px((-3.5, k * 2.2, 0)), self.px((-3.5, k * 2.2 + 1.1, 0))], DIM, 3)
        for h in (0, .16): self.seg([self.px((CURB, k, h)) for k in range(-9, 25, 3)], COLD, 3, dots=False)
        for k in range(-8, 22, 2): self.seg([self.px((CURB, k, .16)), self.px((4.1, k, .16))], (44, 54, 58), 2, dots=False)
        self.seg([self.px((4.1, k, 0)) for k in range(-9, 25, 3)], DIM, 3, dots=False); seen = {w: t for t, w in self.look}
        for wy in range(-6, 22, 3):
            for wz in (2.6, 5.4):
                q = [(4.1, wy, wz), (4.1, wy + 1.7, wz), (4.1, wy + 1.7, wz + 1.7), (4.1, wy, wz + 1.7)]; t = seen.get((wy, wz)); lit = t is not None and t < b < 38
                self.seg([self.px(p) for p in q], AMBER if lit else DIM, 4 if lit else 3, True)
                if lit:
                    g = min(1, (b - t) * 3); self.seg([self.px((4.1, wy + .85 + .28 * math.cos(a), wz + g * .85 + .28 * math.sin(a))) for a in np.linspace(0, 6.28, 7)], AMBER, 3, dots=False); self.seg([self.px((4.1, wy + .3, wz)), self.px((4.1, wy + .55, wz + g * .5)), self.px((4.1, wy + 1.15, wz + g * .5)), self.px((4.1, wy + 1.4, wz))], AMBER, 3, dots=False)
            if wy % 2 == 0: self.seg([self.px((4.1, wy + .2, 0)), self.px((4.1, wy + .2, 2)), self.px((4.1, wy + 1.4, 2)), self.px((4.1, wy + 1.4, 0))], DIM, 3)
        # the sign: it only shows its words when it is too late
        on = 32 < b < 38.3; sgn = AMBER if on else DIM; sy = 2.2; self.seg([self.px((1.62, sy, 0)), self.px((1.62, sy, 3.6))], sgn, 4)
        # back to front: people, cars
        items = [((np.array((CX, -GAP - 2.1, 0)) - self.V[0]) @ self.V[3], 'p', (CX, -GAP - 3.38, 0)), ((np.array((CX, GAP + 2.1, 0)) - self.V[0]) @ self.V[3], 'p', (CX, GAP + .87, 0)), ((np.array((x, y + 1.3, 0)) - self.V[0]) @ self.V[3], 'me', None)]
        for k, (t, gx, gy, sd, sz, ph) in enumerate(self.people):
            if b < t: continue
            u = ease((b - t) / 2); yy = lerp(gy + sd * 9, gy, u); go = clamp((b - 35 - ph) / 3) if b > 35 else 0; yy += sd * go * go * 16
            if abs(yy) < 14: items.append(((np.array((gx, yy, 0)) - self.V[0]) @ self.V[3], 'g', (gx, yy, sz, ph, u if u < 1 else (0 if not go else .5))))
        for k in range(2):                                           # the ones who have to wait behind it
            t = 14.6 + k * 2.6
            if t < b < 34: u = ease((b - t) / 2.4); go = max(0, b - 29 - k * .7); wy = lerp(-17, -8.6 - k * 5.4, u) + go * go * 4; items.append(((np.array((-1.85, wy + 1.3, 0)) - self.V[0]) @ self.V[3], 'q', (-1.85, wy, 0))) if wy < 26 else None
        for _, kind, a in sorted(items, key=lambda v: -v[0]):
            if kind in 'pq': self.auto(a[0], a[1], 0, COLD if kind == 'p' else DIM, 4)
            elif kind == 'me':
                rev = any(s <= b < e and pth[-1][1] < pth[0][1] for s, e, pth in self.S)
                if lift < 1:
                    jig = .05 * math.exp(-4 * (b % 1)) if won else 0
                    if 0 <= b - 6 < .6: jig = .12 * math.exp(-5 * (b - 6))
                    self.auto(x, y, th + (math.sin(b * 5) * .12 * lift), HOT, 6, z=jig + lift * lift * 11, steer=0 if won else .4 * math.sin(b * 2.5) * (12 < b < 23), big=False)
                    if 36 <= b: g = lift * lift * 11 + 1.45 + 6 * (1 - ease((b - 35.4) / .9)); top = self.px((x, y + 1.3, g + 14)); hk = self.px((x, y + 1.3, g)); self.seg([top, hk, (hk[0] + 22, hk[1] + 18), (hk[0], hk[1] + 40), (hk[0] - 22, hk[1] + 20)], AMBER, 5)
                if b > 38.2 or lift >= 1:                                                      # the next one
                    u = ease((b - 38.2) / 1.8); self.auto(-1.85, lerp(-11, 1., u), 0, HOT, 6)
            else:
                gx, yy, sz, ph, mv = a; bob = pulse(b + ph * .1, 3); up = (.6 + .4 * bob) if won else 0
                self.guy(gx, yy, sz, tuple(int(v * (.92 if won else .78)) for v in COLD), up, math.sin(b * 6 + ph * 6) if 0 < mv < 1 else 0, math.sin(b * math.pi + ph * 9))
        if on and b < 38.3:
            q = self.px((1.62, sy, 3.6)); w, h = 450, 250; x0, y0 = min(q[0] - w / 2, 930 - w), q[1] - h; f = 1 if b > 32.5 or int(b * 8) % 2 == 0 else .4; col = tuple(int(v * f) for v in AMBER); box = [(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)]
            cv2.fillPoly(self.c, [np.int32(box).reshape(-1, 1, 2)], (0, 0, 0)); self.seg(box, col, 6, True); self.write('NO PARKING', x0 + w / 2, y0 + 40, 48, col, w=5, plate=False); self.write('TUESDAYS', x0 + w / 2, y0 + 130, 58, col, w=6, plate=False)
        if won or 28 <= b < 32:
            for k, (a, s) in enumerate(self.sparks):
                q = (b - 28 - (k % 3) * .9) % 2.6; ox, oy = [(300, 560), (700, 500), (520, 640)][k % 3]
                if 0 <= q < 1.4: r0, r1 = 300 * s * q ** .5, 300 * s * max(0, q - .22) ** .5; self.seg([(ox + math.cos(a) * r1, oy + math.sin(a) * r1 + 60 * q * q), (ox + math.cos(a) * r0, oy + math.sin(a) * r0 + 60 * q * q)], AMBER if k % 2 else HOT, 4)
        # the score, and what it thinks of you
        n = sum(1 for t in self.moves if t <= b); eyes = sum(1 for p in self.people if p[0] + .6 <= b) + sum(1 for t, _ in self.look if t <= b); n = [0, 1, 2, 3, 4, 6, 8, 10, 12, 14, 17, 20, 23, 26, 29, 30, 31][min(n, 16)]
        if b < 3 or b > 38.6: k = int(6 * pulse(b)); self.write('PARALLEL', 540, 262 - k, 96, HOT, w=8); self.write('PARK', 540, 384, 96, HOT, w=8)
        else:
            self.write('MOVES', 80, 268, 40, DIM, 'l', 4); self.write('%d' % n, 80, 330, 92, COLD, 'l', 7); hot = eyes > 6 and not won; self.write('WATCHING', 920, 268, 40, DIM, 'r', 4); self.write('%d' % eyes, 920, 330, 92, HOT if hot else COLD, 'r', 7)
        for s, e, t, col, h in ((6, 8.4, 'CURB', HOT, 120), (12.1, 14, '5 FEET AWAY', AMBER, 84), (28, 32, 'PERFECT', HOT, 130), (33.9, 38.4, 'IT IS TUESDAY', AMBER, 68)):
            if s <= b < e: self.write(t, 540, 1330, h, col, w=8, on=(b - s) * 3)
        if 12 <= b < 14: self.seg([self.px((x + .9, y + 1.3, .1)), self.px((CURB, y + 1.3, .1))], AMBER, 7)
        self.write(credit(self.credit, 30, b).upper(), 540, 1476, 30, (150, 172, 180), w=2)
        return self.glow(self.c)

    def glow(self, c):
        s = cv2.resize(c, (270, 480), interpolation=cv2.INTER_AREA); g = cv2.GaussianBlur(s, (0, 0), 2.2).astype(np.uint16) * 2 + cv2.GaussianBlur(s, (0, 0), 14).astype(np.uint16) * 2
        g = np.minimum(g, 255).astype(np.uint8); g = cv2.resize(g, (1080, 1920), interpolation=cv2.INTER_LINEAR); base = cv2.add(c, cv2.convertScaleAbs(g, alpha=.62)); return cv2.add(base, (9, 11, 12, 0))
