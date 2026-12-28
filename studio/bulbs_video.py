#!/usr/bin/env python3
"""THE DEAD BULB (@algorithm.races, style `bulbs`): four strings of lights on a wall, one dead bulb in each, so all of them are dark. Four ways to find it.

    python studio/bulbs_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/bulbs_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

bulbs.py runs each search; the picture is that run, test for test. What a test has shown to be good stays lit, softly; the stretch being tested is
in a white loop with the tester at its end; the dead bulb drops out, a new one goes in, and the whole string comes on. A lit bulb lights the wall
behind it (that light is the sum of the bulbs, not painted). Light only ever comes on, except one stretch that a test finds dark, which was dark.
Knobs: winner (half | eight), palette, wall."""
import bulbs as X
from realrace import *

NAMES = {'one': 'ONE BY ONE', 'half': 'SPLIT IN HALF', 'eight': 'EIGHT AT A TIME', 'random': 'RANDOM BULB'}; SAY = {'half': 'Splitting in half', 'eight': 'Eight at a time'}
GLASS = [(255, 58, 48), (255, 178, 30), (44, 214, 96), (50, 132, 255), (255, 92, 190)]
WALLS = ('boards', 'brick')
TW, TH, S = 476, 462, 2; PER = 16; X0, DX, Y0, DY = 27.0, 28.1, 24.0, 55.0      # a tile; drawn twice as big; where the bulbs hang


def place(j, k):
    """Bulb k of string j: its cap, in tile pixels. Two rows a string, there and back, sagging between hooks."""
    r, c = divmod(k, PER); c = c if r == 0 else PER - 1 - c; u = c / (PER - 1); sag = 9.0 * (1 - (2 * ((u * 3) % 1.0 if u < 1 else 1.0) - 1) ** 2); return X0 + DX * c, Y0 + DY * (2 * j + r) + (4 if r == 0 else -4) + sag


P = np.array([[place(j, k) for k in range(X.N)] for j in range(X.STRINGS)])
LEAN = np.random.default_rng(5).uniform(-.16, .16, (X.STRINGS, X.N))


def bulb(col, on, scale=S * 1.24, lean=0.0):
    """One bulb hanging from its cap, as premultiplied RGBA: green socket, glass, light inside when it is on (0..1), a highlight."""
    q = 4; s = scale * q; w, h = int(34 * s), int(44 * s); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); x, y = (xx - w / 2) / s, (yy - 7 * s) / s; c, n = math.cos(lean), math.sin(lean); x, y = x * c + y * n, -x * n + y * c
    r = np.where(y < 17, 8.6 * np.sqrt(np.clip(1 - ((y - 15) / 11.5) ** 2, 0, 1)), 8.5 * np.sqrt(np.clip(1 - ((y - 17) / 14.5) ** 2, 0, 1)) ** 1.25); glass = (np.abs(x) < r) & (y > 4.5); cap = (np.abs(x) < 5.0 - .06 * y) & (y > -3.5) & (y < 8.0)
    base = np.float32(col); nx = np.clip(x / np.maximum(r, .1), -1, 1); core = np.exp(-((x / 4.2) ** 2 + ((y - 15) / 7.5) ** 2)); shade = .50 + .32 * np.sqrt(1 - nx ** 2) - .16 * nx
    off = base * (.62 * shade)[..., None] + 26; lit = base * (.86 + .25 * core)[..., None] + (255 - base) * (.80 * core)[..., None] + 14; g = off * (1 - on) + lit * on; hl = np.exp(-(((x + 3.2) / 1.5) ** 2 + ((y - 13) / 4.2) ** 2)) * (.62 - .2 * on); g = g + (255 - g) * hl[..., None]
    k = np.float32((34, 88, 62)) * (.75 + .5 * np.sqrt(np.clip(1 - (x / 5.4) ** 2, 0, 1)) - .10 * (np.sin(y * 2.6) > .3))[..., None]; o = np.zeros((h, w, 4), np.float32); o[glass, :3] = g[glass]; o[glass, 3] = 1; o[cap, :3] = k[cap]; o[cap, 3] = 1; o[..., :3] = np.clip(o[..., :3], 0, 255)
    return cv2.resize(o, (w // q, h // q), interpolation=cv2.INTER_AREA)


class Video(Race):
    STYLE, SECS, AFTER = 'bulbs', (15.0, 19.5), 3.2
    SOURCES = ('bulbs', 'bulbs_video')

    def plan(self, r):
        self.pal = PALS[K.pick('palette', sorted(PALS), r)]; self.wall = K.pick('wall', list(WALLS), r); win = K.pick('winner', ['half', 'eight'], r, weights=[3, 1]); self.finish()
        self.dead = X.race(self.seed, win); plans = ['one', 'half', 'eight', 'random']; r.shuffle(plans); self.plans = plans; self.R = [X.Run(p, self.dead, self.seed) for p in plans]; self.win = plans.index(win); self.second = plans.index('eight' if win == 'half' else 'half')
        self.total = self.R[self.win].done[-1]; self.D = self.land / self.total; self.facts = dict(winner=win, dead=[d + 1 for d in self.dead], tests={p: q.done for p, q in zip(plans, self.R)}, seconds_a_test=round(self.D / FPS, 2))
        rng = np.random.default_rng(self.seed); self.kind = np.array([[(k + j) % len(GLASS) for k in range(X.N)] for j in range(X.STRINGS)]); self.leans = [-.14, 0.0, .14]; self.lean = np.abs(LEAN[..., None] - np.float32(self.leans)).argmin(-1)
        self.sprite = {(c, l, q): bulb(GLASS[c], q / 8, lean=self.leans[l]) for c in range(len(GLASS)) for l in range(3) for q in range(9)}; self.black = [bulb((58, 54, 60), 0, lean=v) for v in self.leans]; self.at = [(48, 372), (556, 372), (48, 922), (556, 922)]; self.back = [self.ground(self.pal[j]) for j in range(4)]

    def ground(self, col):
        """The wall in the method's colour at dusk, before any light, and how rough it is."""
        w, h = TW * S, TH * S; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); base = np.float32(col) * .30 + np.float32((36, 40, 62)); rs = np.random.default_rng(self.seed % 97)
        if self.wall == 'boards': b = 66; f = (yy % b) / b; t = (1.05 - .20 * f) * np.where(f < .05, .52, 1.0) * np.where((f >= .05) & (f < .09), 1.16, 1.0) * rs.uniform(.95, 1.05, h // b + 2)[(yy // b).astype(int)]
        else:
            bh, bw = 38, 92; row = (yy // bh).astype(int); x = xx + (row % 2) * bw / 2; t = rs.uniform(.86, 1.1, (h // bh + 2, w // bw + 3))[row, (x // bw).astype(int)]; m = (yy % bh < 5) | (x % bw < 5); t = np.where(m, .66, t) * np.where((yy % bh >= 5) & (yy % bh < 8), 1.12, 1.0)
        t = t * (1 + .035 * noise(h, w, 1.6, 3) + .03 * noise(h, w, 40, 4)); img = base * t[..., None]; wire = np.zeros((h, w), np.uint8); sh = np.zeros((h, w), np.uint8)
        for j in range(X.STRINGS):
            q = (P[j] * S).astype(np.float32); row = [q[:PER], q[PER:]]; a, b = row[0][-1], row[1][0]; lp = np.float32([[a[0] + 22 * math.sin(math.pi * u) , a[1] + (b[1] - a[1]) * u] for u in np.linspace(0, 1, 12)]); line = np.concatenate([[[-20, q[0][1] - 6]], row[0], lp, row[1]]).astype(np.int32)
            cv2.polylines(sh, [line + (5, 9)], False, 255, 6, cv2.LINE_AA); cv2.polylines(wire, [line], False, 255, 5, cv2.LINE_AA)
        sh = cv2.GaussianBlur(sh, (0, 0), 3).astype(np.float32)[..., None] / 255; return img * (1 - .42 * sh), wire.astype(np.float32)[..., None] / 255

    # ---- where every search is
    def state(self, j, T):
        """How lit every bulb is (0..1), what is under test, and what has just been found, at T tests into the race."""
        R = self.R[j]; lit = np.zeros((X.STRINGS, X.N), np.float32); kind = np.zeros((X.STRINGS, X.N), np.uint8); k = min(int(T + 1e-6), len(R.tests) - 1); u = T - k; now = None; fixed = []; SOFT = .52
        for n in range(k + 1):
            s, a, b, good, left = R.tests[n]; prev = set(range(X.N)) if n == 0 or R.tests[n - 1][0] != s else set(R.tests[n - 1][4]); new = prev - set(left); c = 1.0 if n < k else float(ease((u - .42) / .20))
            for q in new: lit[s, q] = SOFT * c
            if n == k: now = dict(s=s, a=a, b=b, good=good, u=u, left=len(left) if u > .5 else len(prev), was=self.R[j].tests[n - 1] if n and R.tests[n - 1][0] == s else None)
        for s, d in enumerate(R.done):                                               # found: out with it, a new one in, and the string comes on from there
            t = (T - d) * self.D / FPS
            if t < -1e-6: 
                if T > d - .45: kind[s, self.dead[s]] = 1
                continue
            dist = np.abs(np.arange(X.N) - self.dead[s]); lit[s] = np.maximum(lit[s], np.clip((t - .10 - dist * .011) / .12, 0, 1)); kind[s, self.dead[s]] = 0; fixed.append((s, t))
        return lit, kind, now, fixed

    def left_of(self, T, j): return sum(1 for d in self.R[j].done if T >= d - 1e-6)

    def tile(self, j, i):
        end = i >= self.land; T = min(i, self.land) / self.D; T = T + 1e-9 if end else T; R = self.R[j]; lit, kind, now, fixed = self.state(j, T); base, wire = self.back[j]; won = end and j == self.win; t = i / FPS
        if won: s = (i - self.land) / FPS; lit = np.maximum(lit, np.clip((s - .10 - np.abs(np.arange(X.N) - self.dead[-1]) * .011) / .12, 0, 1)[None] * np.array([[0], [0], [0], [1]])); fixed = [f for f in fixed if f[0] < 3] + [(3, s)]
        breathe = 1 + .05 * np.sin(t * 2.2 + np.arange(X.N) * .7)[None] * (lit > .8); g = lit ** 1.4 * breathe; h4, w4 = TH * S // 4, TW * S // 4; L = np.zeros((h4, w4, 3), np.float32)
        for s, k in np.argwhere(g > .01): x, y = P[s, k] * S / 4; L[min(h4 - 1, int(y + 9)), min(w4 - 1, int(x))] += np.float32(GLASS[self.kind[s, k]]) * float(g[s, k])
        glow = cv2.GaussianBlur(L, (0, 0), 7) * 7 * 7 * 6.28 * .30 + cv2.GaussianBlur(L, (0, 0), 24) * 24 * 24 * 6.28 * .034; glow = cv2.resize(glow, (TW * S, TH * S), interpolation=cv2.INTER_LINEAR); o = base * (1 + glow / 105) + glow * .10; o = o * (1 - wire) + (np.float32((22, 50, 38)) + glow * .05) * wire
        for s in range(X.STRINGS):
            for k in range(X.N):
                x, y = P[s, k] * S; f = next((q for z, q in fixed if z == s), None)
                if k == self.dead[s] and f is not None and f < .7:                     # the dead one falls, the new one comes up into its socket
                    b = self.black[self.lean[s, k]]; self.put(o, b, x + 26 * f, y - 60 * f + 900 * f * f, 1.0); z = ease(f / .12)
                    if f < .12: self.put(o, self.sprite[int(self.kind[s, k]), 1, 0], x, y + 30 * (1 - z), z); continue
                if kind[s, k]: self.put(o, self.black[self.lean[s, k]], x + 1.6 * math.sin(i * 1.9), y, 1.0); continue
                self.put(o, self.sprite[int(self.kind[s, k]), int(self.lean[s, k]), int(round(float(lit[s, k]) * 8))], x, y, 1.0)
        o = np.clip(o, 0, 255); o = np.where(o > 200, 200 + (o - 200) * .85, o); im = Image.fromarray(o.astype(np.uint8)); d = ImageDraw.Draw(im)
        if now and not (end and j == self.win) and now['s'] < X.STRINGS and T < R.done[now['s']]: self.tester(d, now, self.pal[j])
        for s, f in fixed:
            if f < .8: self.ringed(d, *(P[s, self.dead[s]] * S), f)
        return np.asarray(im.resize((TW, TH), Image.LANCZOS)), dict(done=self.left_of(T, j) if not won else X.STRINGS, left=now['left'] if now else 0)

    def put(self, o, b, x, y, a):
        h, w = b.shape[:2]; x0, y0 = int(round(x - w / 2)), int(round(y - 7 * S * 1.24)); u0, v0 = max(0, -x0), max(0, -y0); u1, v1 = min(w, o.shape[1] - x0), min(h, o.shape[0] - y0)
        if u1 <= u0 or v1 <= v0: return
        q = b[v0:v1, u0:u1]; z = o[y0 + v0:y0 + v1, x0 + u0:x0 + u1]; z *= 1 - q[..., 3:] * a; z += q[..., :3] * q[..., 3:] * a

    def ringed(self, d, x, y, f):
        r = 34 + 70 * ease(f / .5); c = int(255 * (1 - ease((f - .35) / .45)))
        if c > 20: d.ellipse((x - r, y + 26 - r, x + r, y + 26 + r), outline=(255, 255, 255), width=max(1, int(9 * c / 255)))

    def tester(self, d, now, col):
        """The loop round the stretch under test, and the tester clipped to its end: grey, then green or red."""
        u = now['u']; s, a, b = now['s'], now['a'], now['b']; e = ease(u / .26); w = now['was']
        for r in (0, 1):                                                          # one loop a row
            ks = [k for k in range(a, b) if k // PER == r]
            if not ks: continue
            q = P[s, ks] * S; box = np.array([q[:, 0].min() - 27, q[:, 1].min() - 20, q[:, 0].max() + 27, q[:, 1].max() + 86]); c = np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2] * 2); box = c + (box - c) * (1 + .35 * (1 - e) * min(1, 120 / (box[2] - box[0]))); d.rounded_rectangle([float(v) + dv for v, dv in zip(box, (3, 5, 3, 5))], 30, outline=(16, 16, 24), width=9); d.rounded_rectangle([float(v) for v in box], 30, outline=(255, 255, 255), width=8)
        x, y = P[s, b - 1] * S
        if w: x0, y0 = P[s, w[2] - 1] * S; x, y = x0 + (x - x0) * e, y0 + (y - y0) * e
        res = (44, 214, 96) if now['good'] else (240, 44, 44); lamp = res if u > .44 else (150, 154, 166); x = min(max(x, 40), TW * S - 40); y += 100 if y + 130 < TH * S else -44
        d.rounded_rectangle((x - 33, y - 27 + 5, x + 33, y + 27 + 5), 15, fill=(16, 16, 24)); d.rounded_rectangle((x - 33, y - 27, x + 33, y + 27), 15, fill=(255, 208, 44), outline=(30, 26, 20), width=5); d.ellipse((x - 17, y - 17, x + 17, y + 17), fill=lamp, outline=(30, 26, 20), width=4)
        if u > .44: d.line([(x - 8, y), (x - 2, y + 7), (x + 9, y - 7)] if now['good'] else [(x - 7, y - 7), (x + 7, y + 7)], fill=(255, 255, 255), width=5); now['good'] or d.line([(x - 7, y + 7), (x + 7, y - 7)], fill=(255, 255, 255), width=5)

    # ---- the picture
    def headline(self, end):
        if not end: return 'one dead bulb in every string.\nwho finds them first?'
        g = self.R[self.second].done[-1] - self.total; return '%s wins\nby %s.' % (SAY[self.plans[self.win]], 'one test' if g == 1 else '%d tests' % g)

    def picture(self, i):
        o = np.empty((H, W, 3), np.uint8); o[:] = self.BG; end = i >= self.land; q = ease((i - self.land) / 9) if end else 0; info = []
        for j in range(4):
            R, f = self.tile(j, i); won = end and j == self.win; col = self.pal[j]; ax, ay = self.at[j]; b = 7 if won else 3
            if end and not won: R = (R * (1 - (.30 if j == self.second else .42) * q)).astype(np.uint8)
            cv2.rectangle(o, (ax - b, ay + 62 - b), (ax + TW + b - 1, ay + 62 + TH + b - 1), tuple(col) if (won or not end) else mix(col, self.BG, .6), -1); o[ay + 62:ay + 62 + TH, ax:ax + TW] = R; info.append(f)
        im = Image.fromarray(o); d = ImageDraw.Draw(im)
        for j, f in enumerate(info):
            x, y = self.at[j]; col = self.pal[j]; won = end and j == self.win; on = won or not end or j == self.second; c = tuple(col) if on else mix(col, (120, 120, 130), .5); d.text((x, y + 28), NAMES[self.plans[j]], font=fit(NAMES[self.plans[j]], HEAD, 35, 340), fill=c, anchor='lm')
            w = font(HEAD, 30).getlength('/%d' % X.STRINGS); d.text((x + TW, y + 32), '/%d' % X.STRINGS, font=font(HEAD, 30), fill=(170, 172, 182), anchor='rm'); d.text((x + TW - w - 3, y + 27), '%d' % f['done'], font=font(HEAD, 48), fill=(255, 255, 255) if on else (176, 178, 188), anchor='rm')
            if won: d.rounded_rectangle((x + TW / 2 - 100, y + 62 + TH / 2 - 44, x + TW / 2 + 100, y + 62 + TH / 2 + 44), 20, fill=tuple(col)); d.text((x + TW / 2, y + 62 + TH / 2 - 1), '1st', font=font(HEAD, 66), fill=(14, 16, 22), anchor='mm')
        return self.type(np.asarray(im), [(self.headline(end), HEAD, 52, (255, 255, 255), W / 2, 286)], credit=(255, 255, 255), cy=1500, face='DejaVuSans-Bold.ttf', size=36)


if __name__ == '__main__': main(Video)
