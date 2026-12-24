"""THE SHOWROOM: a first-person maze of the kind a home computer drew one column at a time (270 x 480), but it is a furniture shop: birch,
cream and pink. He came for one lamp. The corridor is a ring, so every arrow on the floor is right and none of them helps; the same sofa
comes round again, and so does the man who sat down on it. Everything he passes ends up in the bag."""
import math, random
import numpy as np, cv2
from . import kit
from .kit import clamp, ease, ell, lerp, line, person, poly, pulse, rect, text

W, H, VH, HY = 270, 480, 352, 196                                    # the view is the upper 352 rows; the horizon
INK, CREAM, BIRCH, BIRCH2, PINK, ROSE, SAGE, TEAL, LEMON, SIGN = (58, 48, 60), (250, 244, 232), (232, 206, 168), (214, 184, 142), (246, 196, 190), (226, 120, 124), (174, 204, 170), (60, 130, 132), (250, 214, 110), (150, 112, 84)
MAP = ['#1#2#3#1#', '2.......3', '#.#2#1#.#', '3.1###3.1', '#.#####.#', '1.2###1.2', '#.#3#2#.#', '3.......1', '#2#1#3#2#']
LAP = 12.                                                             # beats a lap: three laps, then the till
GOT = [(1, 'CANDLE'), (2.5, 'CANDLE'), (4, 'A PLANT'), (5.5, 'CANDLE'), (7, '9 CUPS'), (8.5, 'A RUG'), (10, 'CANDLE'), (11.5, 'CANDLES'), (13, 'A CLOCK'), (14.5, 'NAPKINS'), (16, 'CANDLE'), (17.5, 'A STOOL'), (19, 'A FISH?'), (20, 'NAPKINS'), (21, 'A CHAIR'), (22, 'CANDLES'), (23, 'A SOFA')]
THINGS = [('sofa', 2.35, 4.6, 0), ('plant', 1.12, 3.0, 0), ('lampno', 3.4, 1.14, 0), ('table', 5.2, 1.86, 0), ('chair', 7.86, 3.2, 0), ('plant', 7.86, 5.4, 0), ('candle', 5.4, 7.86, 0), ('chair', 3.2, 7.14, 0), ('table', 1.14, 6.1, 0)]


class Game:
    W, H, TICKS, FADE = W, H, 40, 8
    CAPTION = 'came in for one lamp'
    SFX = [('pick', b, .6) for b, _ in GOT] + [('no', 6, .4), ('no', 18, .5), ('win', 25, .8), ('ring', 28, .4), ('chime', 30, .7), ('lose', 33, .9), ('chime', 37.5, .5)]

    def __init__(self, clock, seed, credit):
        self.credit = credit; self.r = r = random.Random(seed); self.grid = np.array([[0 if ch == '.' else 4 if ch == '#' else int(ch) for ch in row] for row in MAP]); self.tex = [None] + [self.wall(k) for k in range(1, 5)]
        pts = [(1.5, 6.6), (1.5, 1.5), (7.5, 1.5), (7.5, 7.5), (1.5, 7.5), (1.5, 6.6)]; seg = [math.dist(a, z) for a, z in zip(pts, pts[1:])]; self.pts, self.seg = pts, seg; self.long = sum(seg)

    def wall(self, k):
        c = kit.canvas(64, 64, CREAM if k == 4 else (248, 212, 204) if k == 1 else (206, 224, 200) if k == 2 else (214, 228, 232)); rect(c, 0, 58, 64, 6, BIRCH2); rect(c, 0, 0, 64, 3, BIRCH2)
        # soft on purpose: at walking pace the walls beside him go by several times a second, and dark on light there would flicker
        if k == 4: [rect(c, x, 3, 1, 55, (240, 232, 216)) for x in range(0, 64, 16)]; rect(c, 12, 14, 40, 22, BIRCH2); rect(c, 13, 15, 38, 20, LEMON); text(c, 'EXIT', 21, 17, SIGN); line(c, [(20, 30), (43, 30)], SIGN, 2); poly(c, [(42, 26), (49, 30), (42, 34)], SIGN)
        elif k == 1: rect(c, 8, 8, 22, 26, BIRCH2); rect(c, 9, 9, 20, 24, CREAM); ell(c, 19, 21, 7, 7, (238, 160, 156)); rect(c, 36, 18, 22, 3, BIRCH2); [rect(c, 37 + q * 5, 10 + q % 2 * 2, 4, 8 - q % 2 * 2, (SAGE, (238, 160, 156), LEMON, SAGE)[q]) for q in range(4)]; rect(c, 36, 34, 22, 3, BIRCH2); ell(c, 47, 30, 4, 4, SAGE)
        elif k == 2: rect(c, 10, 8, 44, 34, BIRCH2); rect(c, 12, 10, 40, 30, (196, 224, 236)); rect(c, 31, 10, 2, 30, CREAM); rect(c, 12, 24, 40, 2, CREAM); poly(c, [(8, 6), (20, 6), (14, 46), (8, 46)], CREAM, BIRCH2); poly(c, [(56, 6), (44, 6), (50, 46), (56, 46)], CREAM, BIRCH2)
        else: [rect(c, 6 + 19 * (q % 3), 8 + 24 * (q // 3), 16, 21, BIRCH2) or rect(c, 7 + 19 * (q % 3), 9 + 24 * (q // 3), 14, 19, (BIRCH, CREAM, LEMON, PINK, SAGE, BIRCH)[q]) or rect(c, 18 + 19 * (q % 3), 18 + 24 * (q // 3), 2, 3, SIGN) for q in range(6)]
        return c

    def walk(self, b):
        """Place and heading along the ring; the head turns before the feet do."""
        def at(s):
            s %= self.long
            for (a, z), l in zip(zip(self.pts, self.pts[1:]), self.seg):
                if s <= l: return (lerp(a[0], z[0], s / l), lerp(a[1], z[1], s / l))
                s -= l
            return self.pts[-1]
        v = self.long / LAP; s = v * b if b < 24 else v * 24 + v * 1.0 * ease((b - 24) / 2.2) if b < 33 else 0; p = at(s); p2 = at(s + .15); f = np.mean([np.subtract(at(s + d), at(s + d - .3)) for d in (.1, .3, .5, .7, .9)], 0); a = math.atan2(f[1], f[0]); side = .22 * math.sin(b * .5) * (b < 24); return p2[0], p2[1], a + side * .5

    def view(self, c, b):
        px, py, a = self.walk(b); hy = HY + int(3 * abs(math.sin(b * math.pi)) * (b < 25)); fov = .62; k = np.linspace(-1, 1, W) * fov; dx, dy = math.cos(a) - math.sin(a) * k, math.sin(a) + math.cos(a) * k; self.depth = np.full(W, 99.)
        ys = np.arange(hy + 1, VH); d = 215. / (ys - hy); X = px + np.outer(d, dx); Y = py + np.outer(d, dy); fl = np.where(((X * 4).astype(int) % 2 == 0)[..., None], np.uint8(BIRCH), np.uint8((226, 198, 158))); seam = (np.abs((Y * 2 + (X * 4).astype(int) * .37) % 1) < .04) & (d < 4)[:, None]; fl[seam] = BIRCH2
        u, w = X % 1 - .5, Y % 1 - .5; hd = np.zeros(X.shape, int); xi, yi = X.astype(int), Y.astype(int); hd[(xi == 1) & (yi > 1)] = 1; hd[(yi == 1) & (xi < 7)] = 2; hd[(xi == 7) & (yi < 7)] = 3; hd[(yi == 7) & (xi > 1)] = 4       # arrows painted on the floor, all of them pointing on
        al = np.select([hd == 1, hd == 2, hd == 3, hd == 4], [-w, u, w, -u], 9.); ac = np.select([hd == 1, hd == 2, hd == 3, hd == 4], [u, w, u, w], 9.); m = ((np.abs(ac) < .06) & (al > -.3) & (al < .1)) | ((al >= .1) & (al < .32) & (np.abs(ac) < (.32 - al) * .8)); fl[m] = ROSE; c[hy + 1:VH] = fl
        yc = np.arange(0, hy); d = 215. / np.maximum(1, hy - yc); X = px + np.outer(d, dx); Y = py + np.outer(d, dy); ce = np.full(X.shape + (3,), 240, np.uint8); ce[:] = (244, 240, 236); ce[(np.abs(X % 1 - .5) < .14) & (np.abs(Y % 1 - .5) < .3)] = (255, 255, 250); ce[(np.abs(X % 1) < .02) | (np.abs(Y % 1) < .02)] = (224, 216, 214); c[:hy] = ce; c[hy] = BIRCH2
        for q in range(W):
            rx, ry = dx[q], dy[q]; mx, my = int(px), int(py); sx, sy = (1 if rx > 0 else -1), (1 if ry > 0 else -1); ddx, ddy = abs(1 / rx) if rx else 1e9, abs(1 / ry) if ry else 1e9; tx = ((mx + 1 - px) if rx > 0 else (px - mx)) * ddx; ty = ((my + 1 - py) if ry > 0 else (py - my)) * ddy
            for _ in range(24):
                if tx < ty: t, tx, mx, ns = tx, tx + ddx, mx + sx, 0
                else: t, ty, my, ns = ty, ty + ddy, my + sy, 1
                if not (0 <= mx < 9 and 0 <= my < 9) or self.grid[my, mx]: break
            t = max(t, .05); self.depth[q] = t; hit = (py + t * ry if ns == 0 else px + t * rx) % 1; hit = 1 - hit if (ns == 0 and rx < 0) or (ns == 1 and ry > 0) else hit; g = self.grid[my, mx] if 0 <= mx < 9 and 0 <= my < 9 else 4; h = 430. / t * .5; y0, y1 = hy - h, hy + h; a0, a1 = max(0, int(y0)), min(VH, int(y1)); v = ((np.arange(a0, a1) - y0) / (y1 - y0) * 64).clip(0, 63).astype(int); col = self.tex[g][v, int(hit * 63.9)]; c[a0:a1, q] = col if ns else (col * .88).astype(np.uint8)
        self.eye = (px, py, a, hy, fov)

    def thing(self, c, x, y, fn, size, b):
        """Something standing on the floor: drawn flat, as big as it is near, hidden where a wall is nearer."""
        px, py, a, hy, fov = self.eye; ex, ey = x - px, y - py; z = ex * math.cos(a) + ey * math.sin(a); s = -ex * math.sin(a) + ey * math.cos(a)
        if z < .32: return
        X = W / 2 + s / z / fov * W / 2; k = 215. / z; w = int(size[0] * k); Y = hy + k
        if w < 3 or X + w < 0 or X - w > W: return
        img = kit.outlined((96, 96), fn, INK); f = w / 96.; hh = int(96 * f); im = cv2.resize(img[0], (w, hh), interpolation=cv2.INTER_NEAREST); m = cv2.resize(img[1].astype(np.uint8), (w, hh), interpolation=cv2.INTER_NEAREST) > 0; x0, y0 = int(X - w / 2), int(Y - hh * .97)
        cols = np.arange(x0, x0 + w); ok = (cols >= 0) & (cols < W); see = np.zeros(w, bool); see[ok] = self.depth[cols[ok]] > z; v = np.zeros((VH, W, 3), np.uint8); m = m & see[None]; y1 = min(VH, y0 + hh)
        if y1 > max(0, y0): kit.mask(c[:VH], m, x0, y0, im)

    def goods(self, c, b):
        lap = int(b // LAP); beard = lap
        def sofa(im):
            rect(im, 4, 44, 88, 40, TEAL); rect(im, 4, 44, 88, 5, (96, 170, 170)); rect(im, 0, 56, 14, 32, TEAL); rect(im, 82, 56, 14, 32, TEAL); rect(im, 14, 66, 68, 14, (96, 170, 170)); rect(im, 47, 66, 1, 14, TEAL); rect(im, 6, 88, 5, 6, INK); rect(im, 85, 88, 5, 6, INK)
            if lap >= 1: person(im, 48, 92, 7., dict(al=(60, 40), ar=(-50, -30), ll=(70, 5), lr=(-70, -5)), face=0, skin=(240, 196, 160), hair=(110, 74, 50), top=ROSE, pants=INK, line=INK, mouth='flat'); by = 41; (lap >= 2) and poly(im, [(37, by), (59, by), (56, by + 18), (48, by + 27), (40, by + 18)], (110, 74, 50)); (lap >= 2) and rect(im, 44, by + 3, 8, 2, INK)
        def plant(im): poly(im, [(34, 66), (62, 66), (57, 94), (39, 94)], ROSE); [poly(im, [(48, 68), (48 + 34 * math.cos(t) - 6, 62 + 48 * math.sin(t)), (48 + 40 * math.cos(t), 60 + 56 * math.sin(t)), (48 + 34 * math.cos(t) + 6, 66 + 48 * math.sin(t))], (74, 150, 100) if n % 2 else (110, 180, 120)) for n, t in enumerate((-2.8, -2.3, -1.85, -1.4, -.95, -.4))]
        def table(im): rect(im, 6, 54, 84, 7, BIRCH2); rect(im, 12, 60, 5, 34, BIRCH2); rect(im, 79, 60, 5, 34, BIRCH2); [rect(im, 20 + 16 * q, 38, 9, 16, (CREAM, LEMON, PINK, CREAM)[q]) or poly(im, [(22 + 16 * q, 37), (24.5 + 16 * q, 28 + 3 * math.sin(b * 8 + q)), (27 + 16 * q, 37)], (250, 150, 60)) for q in range(4)]
        def chair(im): rect(im, 26, 26, 44, 36, LEMON); rect(im, 22, 60, 52, 10, LEMON); [rect(im, x, 70, 5, 24, BIRCH2) for x in (25, 66)]
        def candle(im): [rect(im, 14 + 15 * q, 60 + 6 * (q % 2), 12, 34 - 6 * (q % 2), (CREAM, PINK, LEMON, CREAM, ROSE)[q]) or poly(im, [(17 + 15 * q, 58 + 6 * (q % 2)), (20 + 15 * q, 46 + 6 * (q % 2)), (23 + 15 * q, 58 + 6 * (q % 2))], (250, 150, 60)) for q in range(5)]
        def lampno(im): rect(im, 30, 88, 36, 6, INK); rect(im, 46, 40, 4, 50, INK); rect(im, 14, 10, 68, 30, ROSE); text(im, 'SOLD', 17, 15, CREAM, 2); text(im, 'OUT', 32, 29, CREAM)
        F = dict(sofa=(sofa, (1.3,)), plant=(plant, (.95,)), table=(table, (1.,)), chair=(chair, (.85,)), candle=(candle, (.8,)), lampno=(lampno, (1.,))); px, py = self.eye[:2]
        for n, x, y, _ in sorted(THINGS, key=lambda t: -math.dist((t[1], t[2]), (px, py))): self.thing(c, x if n != 'sofa' else 1.72, y, F[n][0], F[n][1], b)

    def till(self, c, b):
        """The way out."""
        rect(c, 0, 0, W, 210, CREAM); [rect(c, x, 0, 1, 210, (232, 224, 214)) for x in range(0, W, 30)]; rect(c, 0, 210, W, 150, BIRCH); [line(c, [(135 + (x - 135) * .7, 210), (135 + (x - 135) * 1.8, 352)], BIRCH2) for x in range(-200, 480, 40)]
        rect(c, 86, 118, 98, 94, INK); rect(c, 89, 121, 92, 91, (196, 228, 240)); u = ease((b - 33.6) / 1.4) if b < 39 else 1; [rect(c, 89 + (0 if s < 0 else 46 + 46 * u), 121, 46 * (1 - u), 91, (226, 240, 244)) for s in (-1, 1)]; rect(c, 134, 121, 2, 91, INK) if u < .05 else None; rect(c, 92, 100, 86, 17, INK); text(c, 'EXIT', 135, 102, LEMON, 2, 'c')
        person(c, 200, 262, 7.5, dict(al=(70 + 30 * pulse(b), 95), ar=(-10, 40), head=3 * math.sin(b * 3)), face=-1, skin=(150, 96, 66), hair=INK, top=LEMON, pants=TEAL, line=INK, mouth='smile'); rect(c, 20, 244, 230, 60, INK); rect(c, 22, 246, 226, 56, BIRCH2); rect(c, 22, 246, 226, 9, (90, 84, 96))
        for k in range(17):                                            # all of it goes past
            x = 260 - (b - 24.6) * 44 + k * 27
            if 24 < x < 236 and b < 34: ty = k % 4; (rect(c, x - 5, 226, 11, 22, INK), rect(c, x - 4, 227, 9, 20, (CREAM, PINK, LEMON, ROSE)[k % 4]), poly(c, [(x - 2, 226), (x, 216), (x + 2, 226)], (250, 150, 60))) if ty < 2 else (rect(c, x - 11, 232, 22, 16, INK), rect(c, x - 10, 233, 20, 14, (ROSE, TEAL)[ty - 2]))

    def draw(self, b, i):
        c = kit.canvas(W, H, CREAM)
        if b < 25.4 or b > 38.4: bb = b if b < 25.4 else 0.; self.view(c, bb); self.goods(c, bb)
        else: self.till(c, b)
        self.words(c, b); return c

    def words(self, c, b):
        F = 'TitanOne-Regular.ttf'; n = sum(1 for t, _ in GOT if t <= b) if b < 38.4 else 0; L = [q for q in GOT if q[0] <= b]; big = lambda s, y, z, col: text(c, s, 123, y, col, z, 'c', F, out=INK, outw=2, shadow=(2, 2, INK))
        rect(c, 0, VH, W, H - VH, INK); rect(c, 0, VH + 2, W, H - VH, TEAL)
        # what he needs, what he has, and how he is holding up
        rect(c, 16, 304, 214, 66, INK); rect(c, 18, 306, 210, 62, CREAM); text(c, 'NEED', 82, 313, TEAL, 1, bold=1); text(c, '1 LAMP', 116, 311, INK, 2); text(c, 'BAG', 82, 334, TEAL, 1, bold=1); text(c, '%d THINGS' % n if n else 'EMPTY', 116, 331, ROSE if n > 9 else INK, 2); text(c, 'LAMPS', 82, 354, TEAL, 1, bold=1); text(c, '0', 122, 351, ROSE, 2)
        tired = clamp(b / 24) if b < 38.4 else 0; face = c[308:366, 20:76]; face[:] = PINK; ell(face, 28, 31, 20, 22, (244, 200, 164), INK); poly(face, [(8, 26), (10, 8), (28, 2), (46, 8), (48, 26), (40, 15), (16, 15)], (100, 66, 48), INK); ly = int(5 * tired)
        for s in (-1, 1): rect(face, 28 + s * 9 - 4, 25, 9, 8, CREAM); rect(face, 28 + s * 9 - 2 + int(2 * math.sin(b * 1.4)), 28, 4, 5, INK); rect(face, 28 + s * 9 - 5, 24, 11, 1 + ly, (222, 170, 136)); rect(face, 28 + s * 9 - 4, 34, 9, 1 + int(2 * tired), (200, 140, 130) if tired > .4 else (244, 200, 164))
        line(face, [(20, 44 + int(2 * tired)), (28, 45 - int(tired * 2)), (36, 44 + int(2 * tired))], INK, 2)
        # the bag, filling
        x, y = 135, 466; h = 74; rect(c, 60, y - h, 150, h + 20, INK); rect(c, 62, y - h + 2, 146, h + 20, (240, 226, 190)); line(c, [(96, y - h), (100, y - h - 14), (160, y - h - 14), (164, y - h)], INK, 3); text(c, 'BAG', 135, y - 40, ROSE, 30, 'c', F)
        for k in range(min(n, 17)): X = 72 + (k * 41) % 124; Y = y - h - 3 - (k // 6) * 9; k % 3 and rect(c, X - 1, Y - 12, 9, 15, INK) or None; k % 3 and rect(c, X, Y - 11, 7, 13, (CREAM, PINK, LEMON, ROSE)[k % 4]); (k % 3 == 0) and rect(c, X - 1, Y - 6, 15, 9, INK); (k % 3 == 0) and rect(c, X, Y - 5, 13, 7, (SAGE, TEAL, LEMON)[k // 3 % 3])
        if b < .8 or b > 38.8: big('ONE', 64, 50, LEMON); big('LAMP', 110, 50, LEMON)
        elif L and b < 24.4: q = b - L[-1][0]; s = '+ ' + L[-1][1]; q < 1.5 and big(s, 84 - 10 * ease(q), 30 if len(s) > 9 else 36, CREAM)
        if 12 <= b < 14: big('SAME SOFA', 126, 34, PINK)
        elif 23.8 < b < 25.4: big('HE LIVES HERE', 126, 26, PINK)
        elif 8 < b < 9.6: big('EXIT?', 126, 34, PINK)
        elif 25.6 < b < 28: big('THE TILL', 64, 42, LEMON)
        elif 28 <= b < 33: big('$ 412', 60, 50, LEMON) if b < 30.4 else (big('LAMPS: 0', 60, 42, PINK))
        elif 33 <= b < 38.8: big('GO BACK', 56, 44, PINK) if b > 35 else big('NO LAMP', 56, 42, LEMON)
        text(c, kit.credit(self.credit, 36, b), 123, 293, CREAM, 1, 'c', out=INK)
