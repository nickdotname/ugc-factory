#!/usr/bin/env python3
"""THE CROSSING (@algorithm.races, style `crossing`): the same 32 cars at the same crossing under four rules. Which one is empty first?

    python studio/crossing_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/crossing_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

crossing.py drives them (crossing.c): same cars, same places in the queue, same ways to go, same brakes. Everything on screen is that run, sped
up by one number for all four. A race is shown when every car gets through and no two cars ever touch. Knobs: winner, palette, place."""
import crossing as X
from realrace import *
from stage3d import Stage, Scene, rot

NAMES = {'ring': 'ROUNDABOUT', 'lights': 'TRAFFIC LIGHTS', 'stop4': 'FOUR-WAY STOP', 'none': 'NO SIGNS'}; SAY = {'ring': 'The roundabout', 'lights': 'Traffic lights', 'stop4': 'The four-way stop', 'none': 'No signs'}; SHORT = {'ring': 'Roundabout', 'lights': 'Lights', 'stop4': 'Four-way stop', 'none': 'No signs'}
CARS = [(236, 70, 62), (250, 190, 50), (64, 140, 236), (240, 242, 246), (52, 58, 70), (90, 190, 130), (240, 130, 60), (150, 110, 214), (110, 200, 214), (178, 186, 198)]
PLACES = {'park': ((112, 164, 84), (74, 134, 66), (98, 160, 74)), 'town': ((178, 176, 170), (92, 142, 82), (126, 168, 96)), 'autumn': ((166, 152, 88), (214, 122, 48), (232, 176, 62))}
TW, TH, SS, WIDE = 476, 462, 1.35, 35.0; TILT = math.radians(37)
START = 3.4                                                # seconds already driven on the first frame, for all four: the first cars are at the crossing
ROAD, LINE = (74, 78, 88), (236, 236, 230)


class Video(Race):
    STYLE, SECS, AFTER = 'crossing', (15.0, 19.5), 3.2
    SOURCES = ('crossing', 'crossing_video', 'stage3d')

    def plan(self, r):
        self.pal = PALS[K.pick('palette', sorted(PALS), r)]; self.place = K.pick('place', sorted(PLACES), r); want = K.pick('winner', ['ring', 'none'], r, weights=[3, 1]); self.finish()
        for s in range(self.seed * 1000, self.seed * 1000 + 300):
            R = {p: X.drive(p, s) for p in ('ring', 'none')}; a, b = R[want]['last'], R['none' if want == 'ring' else 'ring']['last']
            if not (a < b and b - a > 1.2 and 1 <= self.left(R['none' if want == 'ring' else 'ring'], a) <= 3): continue
            R.update({p: X.drive(p, s) for p in ('lights', 'stop4')})
            if all(np.isfinite(q['last']) and X.touch(q) > 1.75 for q in R.values()): break
        else: print('not rendered: no close race'); sys.exit(3)
        o = sorted(R, key=lambda p: R[p]['last']); plans = list(o); r.shuffle(plans); self.plans = plans; self.R = [R[p] for p in plans]; self.win = plans.index(o[0]); self.second = plans.index(o[1]); self.T = R[o[0]]['last']; self.go = (self.T - START) / self.land
        self.facts = dict(winner=o[0], cars=s, seconds={p: round(R[p]['last'], 1) for p in o}, waiting={p: self.left(R[p], self.T) for p in o}, sped=round(self.go * FPS, 2)); self.g = Stage((TW, TH), SS, WIDE, (0, -.8), TILT); rr = random.Random(s); self.col = [rr.choice(CARS) for _ in range(X.N)]; self.kind = [rr.choice('cccsv') for _ in range(X.N)]
        self.at = [(48, 372), (556, 372), (48, 922), (556, 922)]; self.base = [self.ground(p, c) for p, c in zip(plans, self.pal)]

    def left(self, R, t): return int((R['through'] > t + 1e-6).sum())

    def ground(self, plan, col):
        S = Scene(); g, leaf, leaf2 = PLACES[self.place]; g = tuple(.18 * a + .82 * (.60 * b + 34) for a, b in zip(g, col)); rr = random.Random(self.seed + 9); S.add('box', (0, 0, -.6), (60, 60, .5), g); ring = plan == 'ring'; b = 16 if ring else X.BOX
        for a in range(4):
            Rz = rot(a * math.pi / 2); at = lambda x, y, z: (Rz[0, 0] * x + Rz[0, 1] * y, Rz[1, 0] * x + Rz[1, 1] * y, z); put = lambda k, x, y, z, s, c, gl_=0.0: S.add(k, at(x, y, z), s, c, Rz, gl_)
            put('box', 0, -32, -.07, (4.9, 32, .07), (196, 194, 186)); put('box', 0, -32, -.05, (4.1, 32, .07), ROAD)
            for k in range(9): put('box', 0, -b - 2.6 - k * 4.2, .03, (.11, 1.1, .02), (246, 206, 84))
            if plan != 'none': put('box', 2.0, -b + (.2 if not ring else -.2), .03, (1.8, .26, .02), LINE)
            if plan in ('lights', 'stop4', 'none'):
                for k in range(6): put('box', -3.3 + k * 1.32, -b - 1.9, .03, (.34, .9, .02), LINE)
        if ring:
            S.add('cyl', (0, 0, -.05), (12.4, 12.4, .06), (196, 194, 186)); S.add('cyl', (0, 0, -.02), (11.6, 11.6, .06), ROAD); S.add('cyl', (0, 0, .12), (6.5, 6.5, .2), (222, 220, 212)); S.add('cyl', (0, 0, .2), (6.0, 6.0, .2), leaf2)
            for k in range(7): u = k * 2 * math.pi / 7; self.tree(S, 3.7 * math.cos(u), 3.7 * math.sin(u), .55, leaf, .4)
            self.tree(S, 0, 0, 1.25, leaf, .4)
        else:
            S.add('box', (0, 0, -.045), (X.BOX + .6, X.BOX + .6, .07), ROAD)
        for sx in (-1, 1):                                                        # the four corners: a house, trees
            for sy in (-1, 1):
                q = (15.6, 15.0) if ring else (13.0, 12.6); c = rr.choice([(214, 96, 78), (236, 206, 150), (120, 150, 190), (230, 226, 214)]); hx, hy = sx * q[0], sy * q[1]; w = 3.0 if ring else 4.0; S.add('box', (hx, hy, 1.5), (w, w * .8, 1.6), c); S.add('box', (hx, hy, 3.2), (w + .35, w * .8 + .35, .22), tuple(.62 * v for v in c)); S.add('box', (hx + w * .4, hy + w * .3, 3.7), (.4, .4, .6), (150, 92, 78))
                for dx, dy in ((-1.5, .9), (1.45, -.6), (-.4, -1.35), (.7, 1.5)): x, y = hx + dx * (w + 1.0), hy + dy * (w + .3); self.tree(S, x, y, rr.uniform(.6, .95), rr.choice([leaf, leaf2]), 0) if abs(x) > 6.8 and abs(y) > 6.8 and (not ring or math.hypot(x, y) > 14) else None
        return {k: list(v) for k, v in S.items()}

    def tree(self, S, x, y, k, c, z): S.add('box', (x, y, z + .7 * k), (.2 * k, .2 * k, .8 * k), (112, 80, 58)); S.add('ball', (x, y, z + 2.3 * k), (1.5 * k, 1.5 * k, 1.5 * k), c); S.add('ball', (x - .4 * k, y + .2 * k, z + 3.1 * k), (1.0 * k, 1.0 * k, 1.0 * k), tuple(min(255, 1.12 * v) for v in c))

    def car(self, S, i, x, y, yaw, brake, t):
        Rz = rot(yaw); c = self.col[i]; k = self.kind[i]; at = lambda a, b, z: (x + Rz[0, 0] * a + Rz[0, 1] * b, y + Rz[1, 0] * a + Rz[1, 1] * b, z); put = lambda n, a, b, z, s, q, g=0.0: S.add(n, at(a, b, z), s, q, Rz, g); glass = (44, 54, 72); van = k == 'v'
        for sx in (-1, 1):
            for sy in (-1, 1): put('box', sx * .86, sy * 1.35, .34, (.14, .36, .34), (26, 26, 30))
        put('box', 0, 0, .72, (.98, 2.2, .42), c)
        if van: put('box', 0, -.35, 1.45, (.92, 1.8, .62), c); put('box', 0, 1.35, 1.35, (.84, .25, .42), glass)
        else: put('box', 0, -.25, 1.28, (.84, 1.22, .36), glass); put('box', 0, -.32, 1.58, (.74, .84, .10), tuple(min(255, 1.08 * v) for v in c)); [put('box', s * .0, 0, 1.72, (.74, .1, .08), (60, 60, 66)) for s in (1,) if k == 's']
        for s in (-1, 1): put('box', s * .64, 2.16, .78, (.24, .07, .13), (255, 246, 206), .9); put('box', s * .64, -2.16, .80, (.27, .07, .14), (255, 44, 36) if brake else (150, 30, 30), .95 if brake else .2)

    def tile(self, j, i):
        t = START + min(i, self.land) * self.go; R = self.R[j]; pl = self.plans[j]; S = Scene(); k = min(t / X.DT, len(R['s']) - 2); a = int(k); f = k - a; P = R['P']; end = P.shape[1] * X.DS
        for q, v in self.base[j].items(): S[q].extend(v)
        for n in range(X.N):
            s = float(R['s'][a, n] * (1 - f) + R['s'][a + 1, n] * f); v = (R['s'][a + 1, n] - R['s'][a, n]) / X.DT; v0 = (R['s'][max(0, a - 3), n] - R['s'][max(0, a - 4), n]) / X.DT; W_ = P[R['way'][n]]
            def on(u): u = min(max(u / X.DS, 0), len(W_) - 2); q = int(u); return W_[q] + (W_[q + 1] - W_[q]) * (u - q)
            p, b, c = on(s), on(s - 1.4), on(s + 1.4); m = (b + c + p) / 3
            if max(abs(m)) < 32: self.car(S, n, m[0], m[1], math.atan2(c[1] - b[1], c[0] - b[0]) - math.pi / 2, v < v0 - .05 or v < .3, t)
        if pl in ('lights', 'stop4'):
            sig = int(R['sig'][a])
            for arm in range(4):
                Rz = rot(arm * math.pi / 2); x, y = 5.0, -X.BOX - .6; x, y = Rz[0, 0] * x + Rz[0, 1] * y, Rz[1, 0] * x + Rz[1, 1] * y; S.add('box', (x, y, 1.3), (.13, .13, 1.4), (70, 72, 80))
                if pl == 'lights':
                    c = sig % 3 if arm % 2 == sig // 3 else 0; S.add('box', (x, y, 3.1), (.62, .5, 1.45), (30, 32, 38))
                    for q, (z, on_, off) in enumerate(((4.0, (255, 60, 50), (90, 26, 24)), (3.1, (255, 200, 50), (90, 70, 24)), (2.2, (60, 240, 120), (20, 74, 40)))): lit = q == 2 - c; S.add('ball', (x, y - .42, z), (.46 if lit else .36, .22, .46 if lit else .36), on_ if lit else off, glow=1.0 if lit else .3)
                    S.add('cyl', (x, y, .05), (1.25, 1.25, .03), ((255, 70, 60), (255, 200, 60), (70, 240, 130))[c], glow=.8)
                else: Q = rot(0, TILT); S.add('cyl', (x, y - .1, 3.0), (1.75, 1.75, .08), (250, 250, 250), Q); S.add('cyl', (x, y - .2, 3.0), (1.55, 1.55, .12), (214, 30, 38), Q, .35)
        return self.g.draw(S), X.N - self.left(R, t)

    def headline(self, end):
        if not end: return 'same crossing. same 32 cars.\nwhich one is empty first?'
        o = 'lights' if 'lights' != self.plans[self.win] else 'stop4'; n = self.left(self.R[self.plans.index(o)], self.T); return '%s wins.\n%s: %d cars still to go.' % (SAY[self.plans[self.win]], SHORT[o], n)

    def picture(self, i):
        o = np.empty((H, W, 3), np.uint8); o[:] = self.BG; end = i >= self.land; q = ease((i - self.land) / 9) if end else 0; info = []
        for j in range(4):
            R, f = self.tile(j, i); won = end and j == self.win; col = self.pal[j]; ax, ay = self.at[j]; b = 7 if won else 3
            if end and not won: R = (R * (1 - (.30 if j == self.second else .42) * q)).astype(np.uint8)
            cv2.rectangle(o, (ax - b, ay + 62 - b), (ax + TW + b - 1, ay + 62 + TH + b - 1), tuple(col) if (won or not end) else mix(col, self.BG, .6), -1); o[ay + 62:ay + 62 + TH, ax:ax + TW] = R; info.append(f)
        im = Image.fromarray(o); d = ImageDraw.Draw(im)
        for j, f in enumerate(info):
            x, y = self.at[j]; col = self.pal[j]; won = end and j == self.win; on = won or not end or j == self.second; c = tuple(col) if on else mix(col, (120, 120, 130), .5); d.text((x, y + 28), NAMES[self.plans[j]], font=fit(NAMES[self.plans[j]], HEAD, 35, 330), fill=c, anchor='lm')
            w = font(HEAD, 30).getlength('/%d' % X.N); d.text((x + TW, y + 32), '/%d' % X.N, font=font(HEAD, 30), fill=(170, 172, 182), anchor='rm'); d.text((x + TW - w - 3, y + 27), '%d' % f, font=font(HEAD, 48), fill=(255, 255, 255) if on else (176, 178, 188), anchor='rm')
            if self.plans[j] == 'stop4':
                for arm in range(4):
                    Rz = rot(arm * math.pi / 2); a, b = Rz[0, 0] * 5.0 - Rz[0, 1] * (X.BOX + .6), Rz[1, 0] * 5.0 - Rz[1, 1] * (X.BOX + .6); u = TW / WIDE; d.text((x + TW / 2 + a * u, y + 62 + TH / 2 - ((b - .2 + .8) * math.cos(TILT) + 3.0 * math.sin(TILT)) * u), 'STOP', font=font('BarlowCondensed-Bold.ttf', 17), fill=(255, 255, 255), anchor='mm')
            if won: d.rounded_rectangle((x + TW / 2 - 100, y + 62 + TH / 2 - 44, x + TW / 2 + 100, y + 62 + TH / 2 + 44), 20, fill=tuple(col)); d.text((x + TW / 2, y + 62 + TH / 2 - 1), '1st', font=font(HEAD, 66), fill=(14, 16, 22), anchor='mm')
        return self.type(np.asarray(im), [(self.headline(end), HEAD, 52, (255, 255, 255), W / 2, 286)], credit=(255, 255, 255), cy=1500, face='DejaVuSans-Bold.ttf', size=36)


if __name__ == '__main__': main(Video)
