#!/usr/bin/env python3
"""THE CHECKOUT (@algorithm.races, style `checkout`): the same 30 shoppers with the same trolleys at the same four tills, four ways to stand in line.

    python studio/checkout_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/checkout_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

checkout.py runs the shop; the picture is that run, frame for frame. What a till scans leaves the trolley and goes along the belt; an orange lamp
is a thing with no price. A race is shown when the second is close and the last one is not (a choice). Knobs: winner, palette, floor."""
import checkout as C
from boarding_video import Video as People, SHIRTS, SKIN, HAIR, BAGS
from realrace import *
from stage3d import Stage, Scene, rot

NAMES = {'one': 'ONE LINE', 'short': 'SHORTEST LINE', 'items': 'FEWEST ITEMS', 'express': 'EXPRESS LANE'}; SAY = {'one': 'One line for all', 'short': 'The shortest line', 'items': 'Fewest items', 'express': 'The express lane'}
GOODS = [(232, 64, 58), (250, 180, 48), (70, 170, 90), (60, 130, 226), (240, 236, 226), (236, 116, 170), (150, 98, 200), (120, 200, 214), (250, 130, 50), (170, 116, 72)]
TW, TH, SS, WIDE = 476, 462, 1.35, 7.25; TILT = math.radians(33); AT = (.27, -1.05)
START = 1.0                                                # seconds of shopping already done on the first frame, for all four
FLOORS = {'tint': .42, 'pale': .16}


class Video(Race):
    STYLE, SECS, AFTER = 'checkout', (15.0, 19.5), 3.2
    SOURCES = ('checkout', 'checkout_video', 'boarding_video', 'stage3d'); person = People.person

    def plan(self, r):
        self.pal = PALS[K.pick('palette', sorted(PALS), r)]; self.floor = FLOORS[K.pick('floor', sorted(FLOORS), r)]; want = K.pick('winner', ['one', 'short', 'items'], r); self.finish()
        for s in range(self.seed * 1000, self.seed * 1000 + 900):
            R = {p: C.run(p, s) for p in ('one', 'short', 'items', 'express')}; o = sorted(R, key=lambda p: R[p]['last']); w = R[o[0]]['last']
            if o[0] == want and R[o[1]]['last'] - w > .35 and self.left(R[o[1]], w) <= 2 and self.left(R[o[3]], w) >= 4: break
        else: print('not rendered: no close race'); sys.exit(3)
        plans = list(o); r.shuffle(plans); self.plans = plans; self.R = [R[p] for p in plans]; self.win = plans.index(o[0]); self.second = plans.index(o[1]); self.last = plans.index(o[3]); self.T = w; self.go = (w - START) / self.land
        self.facts = dict(winner=o[0], shoppers=s, seconds={p: round(R[p]['last'], 2) for p in o}, waiting={p: self.left(R[p], w) for p in o}, sped=round(self.go * FPS, 2)); self.g = Stage((TW, TH), SS, WIDE, AT, TILT); rr = random.Random(s)
        self.look = [dict(shirt=rr.choice(SHIRTS), skin=rr.choice(SKIN), hair=rr.choice(HAIR), bag=rr.choice(BAGS), size=rr.uniform(.96, 1.10), bald=rr.random() < .1, ph=rr.uniform(0, 6.3), long=rr.random() < .4) for _ in range(C.N)] + [dict(shirt=(250, 250, 250), skin=rr.choice(SKIN), hair=rr.choice(HAIR), bag=(0, 0, 0), size=1.05, bald=False, ph=k, long=k % 2 == 0) for k in range(4)]
        self.cart = [[(rr.choice(GOODS), rr.uniform(-.02, .02), rr.uniform(.7, 1.1), rr.uniform(-.3, .3)) for _ in range(18)] for _ in range(C.N)]; self.at = [(48, 372), (556, 372), (48, 922), (556, 922)]; self.base = [self.shop(j) for j in range(4)]; self.turned = [self.heads(R_) for R_ in self.R]

    def left(self, R, t): return sum(d > t + 1e-6 for d in R['done'])

    def heads(self, R):
        """Which way everybody looks at each step: the way they last walked, turned smoothly."""
        F = np.array([[q[:3] for q in f] for f in R['F']]); D = np.zeros(F.shape[:2]); a = np.zeros(F.shape[1]); S = C.snake(); one = R is self.R[self.plans.index('one')]
        if one:
            for k in range(1, C.HERE + 1): a[k] = math.atan2(S[k - 1][1] - S[k][1], S[k - 1][0] - S[k][0]) - math.pi / 2
        for k in range(1, len(F)):
            v = F[k, :, :2] - F[k - 1, :, :2]; m = (np.hypot(v[:, 0], v[:, 1]) > .01) & (F[k - 1, :, 2] > 0); goal = np.where(m, np.arctan2(v[:, 1], v[:, 0]) - math.pi / 2, a); goal = np.where(F[k, :, 2] >= 2, 0.0, goal); d = (goal - a + math.pi) % (2 * math.pi) - math.pi; a = a + d * .16; D[k] = a
        D[0] = D[1]; return D

    def shop(self, j):
        S = Scene(); col = self.pal[j]; fl = tuple(236 * (1 - self.floor) + v * self.floor for v in col); alt = tuple(.93 * v for v in fl); S.add('box', (0, -2, -.30), (9, 9, .25), alt)
        for a in range(-5, 6):
            for b in range(-8, 4):
                if (a + b) % 2: S.add('box', (a * 1.0, b * 1.0, -.052), (.5, .5, .05), fl)
        for x in C.SX:
            S.add('box', (x + .66, .95, .26), (.29, 1.55, .32), tuple(.55 * v + 40 for v in col)); S.add('box', (x + .66, .72, .585), (.22, 1.22, .03), (40, 42, 50)); S.add('box', (x + .66, 2.1, .62), (.25, .22, .10), (206, 210, 218)); S.add('box', (x + .66, 1.62, .60), (.22, .10, .035), (150, 220, 250), glow=.5)
            S.add('box', (x + .93, 1.95, .78), (.05, .17, .15), (30, 34, 44)); S.add('box', (x + .66, 2.42, .62), (.03, .03, .55), (120, 124, 134))
        return {k: list(v) for k, v in S.items()}

    def trolley(self, S, who, x, y, yaw, left, bag):
        """A trolley in front of its shopper with `left` things in it."""
        Rz = rot(yaw); at = lambda a, b, z: (x + Rz[0, 0] * a + Rz[0, 1] * b, y + Rz[1, 0] * a + Rz[1, 1] * b, z); wire = (176, 182, 194); f = .46
        S.add('box', at(0, f, .27), (.21, .25, .02), wire, Rz)
        for s in (-1, 1): S.add('box', at(s * .22, f, .42), (.012, .26, .15), wire, Rz); S.add('box', at(0, f + s * .26, .42), (.22, .012, .15), wire, Rz); [S.add('ball', at(s * .17, f + q * .20, .06), (.05, .06, .06), (40, 42, 50), Rz) for q in (-1, 1)]
        S.add('box', at(0, .17, .60), (.21, .02, .02), (220, 60, 60), Rz)
        for n in range(int(left)): c, dx, k, a = self.cart[who][n]; S.add('box', at(-.13 + .13 * (n % 3) + dx, f - .15 + .15 * (n // 3 % 3), .35 + .15 * (n // 9)), (.062 * k, .070, .075 * k), c, rot(yaw + a))
        if bag: S.add('box', at(0, f, .46), (.13, .10, .17), (206, 160, 104), Rz); S.add('ball', at(.03, f, .64), (.07, .06, .05), (90, 170, 80), Rz)

    def tile(self, j, i):
        t = START + min(i, self.land) * self.go; R = self.R[j]; F = R['F']; k = min(t / C.DT, len(F) - 1); a = int(k); b = min(a + 1, len(F) - 1); f = k - a; S = Scene(); end = i >= self.land; won = end and j == self.win
        for q, v in self.base[j].items(): S[q].extend(v)
        lamp = [(96, 100, 110)] * 4; busy = [False] * 4; arm = [0.0] * 4
        for n, p in enumerate(R['P']):
            x0, y0, st, go, till = F[a][n]
            if st == 0: continue
            x1, y1 = F[b][n][:2]; x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
            if y > 3.7: continue
            yaw = self.turned[j][a, n]; q = max(0, a - 6); walk = math.hypot(x0 - F[q][n][0], y0 - F[q][n][1]) > .01; items = p['items']; need = C.need(p); done = go * need - .18; half = .105 * items * .5; chk = p['check'] and st == 2 and half < done < half + 1.25
            if st == 2:
                if p['check'] and done > half: done = half if chk else done - 1.25
                busy[till] = True; lamp[till] = (255, 170, 40) if chk else (70, 235, 130); arm[till] = 1.0 if chk else 0.0; sc = min(1.0, max(0.0, done / (.105 * items + .02))); gone = sc * items
                for m in range(int(items)):                                          # on the belt: from the trolley to the scanner
                    e = gone - m
                    if -5 < e < .6: c = self.cart[n][m][0]; S.add('box', (C.SX[till] + .66 + self.cart[n][m][1], 1.55 + e * .30 if e < 0 else 1.55 + e * .5, .68), (.075, .08, .085), c)
                left = max(0, items - gone - 5) if items - gone > 0 else 0; self.person(S, n, x, y, 0, yaw - .5, step=0, t=t); self.trolley(S, n, x, y, yaw, left, sc >= 1)
            else: self.person(S, n, x, y, 0, yaw + .10 * math.sin(self.look[n]['ph'] + t * 1.5) * (not walk), step=(x + y) * 7 if walk else 0, t=t); self.trolley(S, n, x, y, yaw, items if st == 1 else 0, st == 3)
        for c in range(4):
            x = C.SX[c]; wob = .15 * math.sin(t * 9 + c) if busy[c] and not arm[c] else 0; ch = 0.0
            if won: ch = float(np.clip((i - self.land) / FPS * 5 - c * .3, 0, 1)) * (.8 + .2 * math.sin(i * .35 + c))
            self.person(S, C.N + c, x + 1.12, 1.62, 0, math.pi / 2 + wob, up=arm[c], cheer=ch, t=t); S.add('ball', (x + .66, 2.42, 1.22), (.16, .16, .16), lamp[c], glow=.85 if busy[c] else .2)
        return self.g.draw(S), C.N - self.left(R, t)

    def headline(self, end):
        if not end: return 'same shop. same 30 people.\nwhich line is done first?'
        return '%s wins.\n%s: %d people still waiting.' % (SAY[self.plans[self.win]], SAY[self.plans[self.last]].replace('The ', '').capitalize(), self.left(self.R[self.last], self.T))

    def picture(self, i):
        o = np.empty((H, W, 3), np.uint8); o[:] = self.BG; end = i >= self.land; q = ease((i - self.land) / 9) if end else 0; info = []
        for j in range(4):
            R, f = self.tile(j, i); won = end and j == self.win; col = self.pal[j]; ax, ay = self.at[j]; b = 7 if won else 3
            if end and not won: R = (R * (1 - (.30 if j == self.second else .42) * q)).astype(np.uint8)
            cv2.rectangle(o, (ax - b, ay + 62 - b), (ax + TW + b - 1, ay + 62 + TH + b - 1), tuple(col) if (won or not end) else mix(col, self.BG, .6), -1); o[ay + 62:ay + 62 + TH, ax:ax + TW] = R; info.append(f)
        im = Image.fromarray(o); d = ImageDraw.Draw(im); u = TW / WIDE
        for j, f in enumerate(info):
            x, y = self.at[j]; col = self.pal[j]; won = end and j == self.win; on = won or not end or j == self.second; c = tuple(col) if on else mix(col, (120, 120, 130), .5); d.text((x, y + 28), NAMES[self.plans[j]], font=fit(NAMES[self.plans[j]], HEAD, 35, 330), fill=c, anchor='lm')
            w = font(HEAD, 30).getlength('/%d' % C.N); d.text((x + TW, y + 32), '/%d' % C.N, font=font(HEAD, 30), fill=(170, 172, 182), anchor='rm'); d.text((x + TW - w - 3, y + 27), '%d' % f, font=font(HEAD, 48), fill=(255, 255, 255) if on else (176, 178, 188), anchor='rm')
            if self.plans[j] == 'express': sx, sy = x + TW / 2 + (C.SX[3] + .30 - AT[0]) * u, y + 62 + 30; d.rounded_rectangle((sx - 66, sy - 20, sx + 66, sy + 20), 9, fill=(226, 44, 52)); d.text((sx, sy - 1), '%d OR LESS' % C.SMALL, font=font('BarlowCondensed-Bold.ttf', 29), fill=(255, 255, 255), anchor='mm')
            if won: d.rounded_rectangle((x + TW / 2 - 100, y + 62 + TH - 130, x + TW / 2 + 100, y + 62 + TH - 42), 20, fill=tuple(col)); d.text((x + TW / 2, y + 62 + TH - 87), '1st', font=font(HEAD, 66), fill=(14, 16, 22), anchor='mm')
        return self.type(np.asarray(im), [(self.headline(end), HEAD, 52, (255, 255, 255), W / 2, 286)], credit=(255, 255, 255), cy=1500, face='DejaVuSans-Bold.ttf', size=36)


if __name__ == '__main__': main(Video)
