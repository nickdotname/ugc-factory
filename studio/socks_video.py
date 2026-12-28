#!/usr/bin/env python3
"""THE SOCKS (@algorithm.races, style `socks`): one pile of twelve pairs, four ways to pair it, one pair of hands each.

    python studio/socks_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/socks_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

socks.py does the pairing and says what every move costs; the picture is that run. Every sock on screen is one of the 24, and a pair that is put
away stays in the row at the top. Drawn with the phone book's renderer. Knobs: winner, palette, set (the socks' colours)."""
from bisect import bisect_right
import socks as X
import phonebook_video as B
from realrace import *

NAMES = {'hope': 'GRAB ANY TWO', 'twin': 'DIG FOR ITS TWIN', 'table': 'LAY THEM OUT', 'colour': 'COLORS FIRST'}; SAY = {'hope': 'Grab any two', 'twin': 'Dig for its twin', 'table': 'Laying them out', 'colour': 'Colors first'}
SETS = {'brights': [(236, 62, 66), (44, 124, 236), (252, 196, 40), (40, 176, 104)], 'candy': [(244, 96, 160), (60, 190, 220), (255, 160, 50), (130, 92, 216)]}
TW, TH = B.TW, B.TH; EYE, AT, FOV = np.float64((0, -17.0, 27.0)), np.float64((0, .75, 0)), 21.8; START = 2.0


def sock_mesh(ns=26, nc=9):
    """A sock lying flat: a soft tube along a line that turns at the heel. s: from the cuff to the toe, y: across."""
    q = np.linspace(0, 1, 200); a = np.pi / 2 * np.clip((q - .46) / .20, 0, 1); d = np.stack([np.sin(a), -np.cos(a)], 1); c = np.concatenate([[[0, 0]], np.cumsum(d[1:] / 199, 0)]) * 3.05; s = np.linspace(0, 1, ns); C = np.stack([np.interp(s, q, c[:, k]) for k in (0, 1)], 1); D = np.stack([np.interp(s, q, d[:, k]) for k in (0, 1)], 1); D /= np.linalg.norm(D, axis=1, keepdims=True)
    w = .46 + .09 * np.exp(-((s - .56) / .09) ** 2) - .03 * np.exp(-((s - .3) / .15) ** 2); w = w * np.where(s > .86, np.sqrt(np.clip(1 - ((s - .86) / .145) ** 2, 0, 1)), 1); C -= C.mean(0); V = np.zeros((ns, nc, 10), np.float32); v = np.linspace(-1, 1, nc)
    for i in range(ns):
        n = np.array([-D[i, 1], D[i, 0]]); V[i, :, 0] = C[i, 0] + n[0] * v * w[i]; V[i, :, 1] = C[i, 1] + n[1] * v * w[i]; V[i, :, 2] = .30 * np.sqrt(np.clip(1 - v ** 2, 0, 1)) * min(1, w[i] / .3) + .015; e = v * .85; V[i, :, 3], V[i, :, 4], V[i, :, 5] = n[0] * e, n[1] * e, np.sqrt(1 - e ** 2); V[i, :, 6] = s[i]; V[i, :, 7] = (v + 1) / 2
    k = (np.arange(nc - 1)[None] + nc * np.arange(ns - 1)[:, None]).ravel(); return V.reshape(-1, 10), np.stack([k, k + 1, k + nc, k + 1, k + nc + 1, k + nc], 1)


def ball_mesh(nu=22, nv=13):
    u, v = np.meshgrid(np.linspace(0, 2 * math.pi, nu + 1), np.linspace(-math.pi / 2, math.pi / 2, nv + 1)); n = np.stack([np.cos(v) * np.cos(u), np.cos(v) * np.sin(u), np.sin(v)], -1); V = np.zeros((nv + 1, nu + 1, 10), np.float32); V[..., :3] = n * (.58, .52, .48); V[..., 3:6] = n; V[..., 6] = .18 + .5 * (n[..., 0] * .5 + .5); V[..., 7] = n[..., 1] * .5 + .5; k = (np.arange(nu)[None] + (nu + 1) * np.arange(nv)[:, None]).ravel(); return V.reshape(-1, 10), np.stack([k, k + 1, k + nu + 1, k + 1, k + nu + 2, k + nu + 1], 1)


class Video(Race):
    STYLE, SECS, AFTER = 'socks', (15.0, 19.5), 3.2
    SOURCES = ('socks', 'socks_video', 'phonebook_video'); orb = B.Video.orb

    def plan(self, r):
        self.pal = PALS[K.pick('palette', sorted(PALS), r)]; self.set = SETS[K.pick('set', sorted(SETS), r)]; want = K.pick('winner', ['table', 'colour'], r); self.finish()
        for s in range(self.seed * 1000, self.seed * 1000 + 900):
            R = {p: X.run(p, s, 110) for p in ('hope', 'twin', 'table', 'colour')}; o = sorted(R, key=lambda p: R[p]['last']); w = R[o[0]]['last']
            if o[0] == want and set(o[:2]) == {'table', 'colour'} and .6 < R[o[1]]['last'] - w < 2.2 and self.got(R[o[1]], w) == X.PAIRS - 1 and self.got(R['hope'], w) >= 1: break
        else: print('not rendered: no close race'); sys.exit(3)
        plans = list(R); r.shuffle(plans); self.plans = plans; self.R = [R[p] for p in plans]; self.win = plans.index(want); self.second = plans.index(o[1]); self.T = w; self.go = (w - START) / self.land
        self.facts = dict(winner=want, pile=s, units={p: round(min(R[p]['last'], 999), 1) for p in o}, pairs={p: self.got(R[p], w) for p in o}); self.at = [(48, 372), (556, 372), (48, 922), (556, 922)]
        self.g = B.GL(); self.g.tabs = self.g.tex(np.zeros((8, 8, 1), np.uint8)); self.mesh, self.ball = sock_mesh(), ball_mesh(); self.tx = [self.knit(k) for k in range(X.PAIRS)]; n = noise(512, 512, 2, 7); self.wood = self.g.tex(np.clip(127 + 7 * n + 5 * noise(512, 512, 30, 8), 0, 255).astype(np.uint8)[..., None]); self.gone = [{s: (t1, k, t0) for k, (t1, a, b, t0) in enumerate(q['pairs']) for s in (a, b)} for q in self.R]

    def got(self, R, t): return sum(p[0] <= t + 1e-6 for p in R['pairs'])

    def knit(self, k):
        """The cloth of pair k: a colour of four, a pattern of three; the image runs from the cuff (left) to the toe."""
        c = self.set[k % 4]; m = k // 4; w, h = 512, 160; im = Image.new('RGB', (w, h), c); d = ImageDraw.Draw(im); light = (252, 248, 238); dark = tuple(int(v * .55) for v in c)
        if m == 0:
            for x in range(76, 430, 58): d.rectangle((x, 0, x + 26, h), fill=light)
        elif m == 1:
            for x in range(84, 430, 46):
                for y in range(-10, h + 20, 46): yy = y + 23 * ((x - 84) // 46 % 2); d.ellipse((x - 13, yy - 13, x + 13, yy + 13), fill=light)
        else:
            for x in range(70, 440, 74): d.line([(x + (0 if q % 2 else 34), q * 27 - 5) for q in range(8)], fill=dark, width=15)
        d.rectangle((0, 0, 52, h), fill=dark if m != 2 else light); d.rectangle((440, 0, w, h), fill=dark if m != 2 else light); a = np.asarray(im).astype(np.float32); a[:, :52] *= (1 - .16 * (np.arange(h) % 14 < 4))[:, None, None]; a *= 1 + .05 * np.sin(np.arange(w) * 1.6)[None, :, None]; return self.g.tex(np.clip(a, 0, 255).astype(np.uint8), False)

    def place(self, H, s, t):
        """Where sock s is at time t, and whether it is on its way."""
        M = H.moves[s]; k = bisect_right([m[0] for m in M], t) - 1
        if k < 0: return H.start[s], False
        t0, t1, a, b, hop = M[k]
        if t >= t1: return b, False
        u = (t - t0) / max(1e-6, t1 - t0); e = ease(u); da = (b[3] - a[3] + math.pi) % (2 * math.pi) - math.pi; return (a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e, a[2] + (b[2] - a[2]) * e + hop * math.sin(math.pi * u), a[3] + da * e), True

    def hand(self, it, x, y, z, grip, side=1):
        """A hand from above: palm, four fingers, a thumb and a sleeve in the method's colour."""
        c = (242, 188, 150); O = self.orb; O(it, (x + .25 * side, y - .75, z + .55), (.62, .72, .34), c)
        for k in range(4): dx = -.42 + .28 * k; r = .60 - .10 * abs(k - 1.4); O(it, (x + (.25 + dx) * side, y - .12 + .06 * (k in (1, 2)), z + .42), (.135, r * .62, .17), c); O(it, (x + (.25 + dx * .9) * side, y + .28 - .22 * grip, z + .20 - .12 * grip), (.125, .24, .15), c)
        O(it, (x - .42 * side, y - .42, z + .30), (.17, .42, .17), c); O(it, (x + .32 * side, y - 1.75, z + .75), (.42, .62, .36), c); O(it, (x + .52 * side, y - 4.0, z + 1.0), (.54, 2.2, .46), self.sleeve); O(it, (x + .70 * side, y - 8.0, z + 1.5), (.64, 3.8, .55), self.sleeve); O(it, (x + .36 * side, y - 2.15, z + .8), (.52, .24, .44), (250, 250, 250))

    def tile(self, j, i):
        t = START + min(i, self.land) * self.go; R = self.R[j]; H = R['H']; it = []; I = np.eye(4); d = 20.0; col = self.pal[j]; self.sleeve = tuple(.86 * v for v in col); end = i >= self.land
        it.append((np.float32([[-d, -d, 0, 0, 0, 1, 0, 0, 0, 0], [d, -d, 0, 0, 0, 1, 1, 0, 0, 0], [d, d + 8, 0, 0, 0, 1, 1, 1, 0, 0], [-d, d + 8, 0, 0, 0, 1, 0, 1, 0, 0]]), np.int32([[0, 1, 2], [0, 2, 3]]), 4, self.wood, I, 0, 0, tuple(.50 * v + 12 for v in col)))
        for k in range(X.PAIRS):                                                   # the row the pairs go to
            x, y = X.DONE[k]; it.append((*self.disc(x, y, .47), 3, None, I, 0, 0, tuple(.34 * v + 8 for v in col)))
        for s in range(2 * X.PAIRS):
            g = self.gone[j].get(s); (x, y, z, a), moving = self.place(H, s, t)
            if g and t >= g[2]:                                                     # rolled up, on its way to the row
                if s % 2: continue
                u = float(np.clip((t - g[2]) / (g[0] - g[2]), 0, 1)); jump = 0.0
                if end and j == self.win: q = (i - self.land) / FPS - g[1] * .05; jump = 1.3 * abs(math.sin(q * 7)) * math.exp(-q * 1.5) if q > 0 else 0.0
                k_ = 1 + .55 * (1 - u); it.append((*self.ball, 5, self.tx[s // 2], B.move(x, y, z + jump) @ B.turnz(u * 6 + g[1]) @ np.diag([k_, k_, k_, 1.0]), 0, 0, CARDC)); continue
            tilt = .28 * math.sin(t * 9 + s) if moving else 0.0; it.append((*self.mesh, 5, self.tx[s // 2], B.move(x, y, z) @ B.turnz(a) @ B.turnx(tilt) @ (np.diag([-1.0, 1, 1, 1]) if s % 2 else I), 0, 0, CARDC))
        h = H.hand; k = max(0, bisect_right([q[0] for q in h], t) - 1); t0, t1, a, b, hop, grip = h[k]; u = float(np.clip((t - t0) / max(1e-6, t1 - t0), 0, 1)); e = ease(u); x, y, z = [a[q] + (b[q] - a[q]) * e for q in range(3)]; z += hop * math.sin(math.pi * u)
        if end and self.got(R, t) == X.PAIRS: y -= 9 * ease((i - self.land) / 14)
        two = self.plans[j] == 'hope'; self.hand(it, x + (1.15 if two else 0), y, z, grip)
        if two: self.hand(it, x - 1.15, y, z, grip, -1)
        return self.g.draw(it, EYE, AT, FOV), self.got(R, t)

    def disc(self, x, y, r):
        a = np.linspace(0, 2 * math.pi, 25); v = np.zeros((26, 10), np.float32); v[:25, 0], v[:25, 1] = x + r * np.cos(a), y + r * np.sin(a); v[25, :2] = x, y; v[:, 2] = .02; v[:, 5] = 1; i = np.arange(24); return v, np.stack([np.full(24, 25), i, i + 1], 1)

    def headline(self, end):
        if not end: return 'same pile. same 12 pairs.\nwho finishes first?'
        h = self.plans.index('hope'); n = self.got(self.R[h], self.T); return '%s wins.\nGrab any two: %d %s of 12.' % (SAY[self.plans[self.win]], n, 'pair' if n == 1 else 'pairs')

    def picture(self, i):
        o = np.empty((H, W, 3), np.uint8); o[:] = self.BG; end = i >= self.land; q = ease((i - self.land) / 9) if end else 0; info = []
        for j in range(4):
            R, f = self.tile(j, i); won = end and j == self.win; col = self.pal[j]; ax, ay = self.at[j]; b = 7 if won else 3
            if end and not won: R = (R * (1 - (.30 if j == self.second else .42) * q)).astype(np.uint8)
            cv2.rectangle(o, (ax - b, ay + 62 - b), (ax + TW + b - 1, ay + 62 + TH + b - 1), tuple(col) if (won or not end) else mix(col, self.BG, .6), -1); o[ay + 62:ay + 62 + TH, ax:ax + TW] = R; info.append(f)
        im = Image.fromarray(o); d = ImageDraw.Draw(im)
        for j, f in enumerate(info):
            x, y = self.at[j]; col = self.pal[j]; won = end and j == self.win; on = won or not end or j == self.second; c = tuple(col) if on else mix(col, (120, 120, 130), .5); d.text((x, y + 28), NAMES[self.plans[j]], font=fit(NAMES[self.plans[j]], HEAD, 35, 340), fill=c, anchor='lm')
            w = font(HEAD, 30).getlength('/%d' % X.PAIRS); d.text((x + TW, y + 32), '/%d' % X.PAIRS, font=font(HEAD, 30), fill=(170, 172, 182), anchor='rm'); d.text((x + TW - w - 3, y + 27), '%d' % f, font=font(HEAD, 48), fill=(255, 255, 255) if on else (176, 178, 188), anchor='rm')
            if won: d.rounded_rectangle((x + TW / 2 - 100, y + 62 + TH / 2 - 14, x + TW / 2 + 100, y + 62 + TH / 2 + 74), 20, fill=tuple(col)); d.text((x + TW / 2, y + 62 + TH / 2 + 29), '1st', font=font(HEAD, 66), fill=(14, 16, 22), anchor='mm')
        return self.type(np.asarray(im), [(self.headline(end), HEAD, 52, (255, 255, 255), W / 2, 286)], credit=(255, 255, 255), cy=1500, face='DejaVuSans-Bold.ttf', size=36)


CARDC = (255, 255, 255)
if __name__ == '__main__': main(Video)
