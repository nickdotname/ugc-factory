#!/usr/bin/env python3
"""A masterpiece under brown varnish, one cotton swab, the face last (@zoom.into.art, style `restore`).

    python studio/restore_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,200,-10        (CQ_WINDOW="t0,t1")

2026-12-27, Dylan's yes to "the hits all have one clear job that you watch get finished". The picture fills the phone, yellowed, sooty and
cracked; the swab goes round it from the outside in, the dirt softens under it and comes off, and the last thing it reaches (`focus`, by hand
for every work) is done on a bar line. The painting is the real one (studio/art.py: public domain / CC0). The dirt is drawn, and the last line says so.
Knobs: work (the subject)."""
from onewait import *
import art

# asset: (left edge of the crop 0..1, zoom, focus x, focus y on the phone's 1080 x 1920, the question on frame 0); looked at one by one
WHO, WHAT_ = 'who is under all that?', 'what is under all that?'
WORKS = {'nga_106382': (.24, 1.0, 420, 760, WHO), 'aic_80607': (.52, 1.0, 540, 740, WHO), 'aic_14655': (.5, 1.0, 498, 830, WHO), 'nga_46626': (.5, 1.0, 545, 420, WHO), 'nga_37637': (.72, 1.0, 540, 760, WHO),
         'aic_14591': (.91, 1.0, 540, 760, WHO), 'nga_46523': (.33, 1.0, 540, 720, WHAT_)}
GAP, REACH = 128, 92                                          # between two turns of the path, and how far from its middle the swab cleans


def meta(k): return next(e for e in art.index()['works'] if e['asset'].startswith(k + '.'))


class Video(Base):
    STYLE, SECS, AFTER = 'restore', (15.5, 19.5), 3.2

    def plan(self, r):
        k = K.pick('work', sorted(WORKS), r); self.work = meta(k); left, z, fx, fy, self.ask = WORKS[k]; p = os.path.join(art.CACHE, self.work['asset'])
        if not os.path.exists(p):
            try: os.makedirs(art.CACHE, exist_ok=True); art.download(self.work['asset'])
            except Exception as e: print('restore: %s' % e)
        if not os.path.exists(p): print('not rendered: %s is not in the library here' % p); sys.exit(3)
        im = cv2.imread(p)[..., ::-1]; m = int(.012 * min(im.shape[:2])); im = im[m:-m, m:-m]; s = max(W / im.shape[1], H / im.shape[0]) * z; im = cv2.resize(im, (int(math.ceil(im.shape[1] * s)), int(math.ceil(im.shape[0] * s))), interpolation=cv2.INTER_AREA)
        x = int((im.shape[1] - W) * left); y = (im.shape[0] - H) // 2; self.clean = np.ascontiguousarray(im[y:y + H, x:x + W]); self.dirt(); self.path(fx, fy); self.facts = dict(work=self.work['title'], artist=self.work['artist'])

    def dirt(self):
        c = self.clean.astype(np.float32); g = c.mean(2, keepdims=True); n1, n2, n3 = noise(H, W, 90, 3), noise(H, W, 14, 4), noise(H, W, 1.3, 5)
        d = (c * .45 + g * .55) * .62 + 34                                               # flat and grey first, then what a yellow film lets through
        d = d * np.float32((.92, .71, .37)) * (1 + .13 * n1 + .05 * n2 + .05 * n3)[..., None]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); e = np.minimum(np.minimum(xx, W - xx) / 260, np.minimum(yy, H - yy) / 380); d *= (.62 + .38 * np.clip(e, 0, 1))[..., None]          # soot, thickest at the edges
        r = random.Random(self.seed + 1)
        run = np.zeros((H, W), np.float32)
        for _ in range(26): x0 = r.randrange(W); y0 = r.randrange(H); cv2.line(run, (x0, y0), (x0 + r.randrange(-12, 12), y0 + r.randrange(120, 620)), 1, r.choice([5, 9, 16]), cv2.LINE_AA)
        d *= 1 - .3 * cv2.GaussianBlur(run, (0, 0), 5)[..., None]
        G = np.random.default_rng(8); P = np.stack([G.uniform(0, W, 900), G.uniform(0, H, 900)], 1).astype(np.float32); sub = cv2.Subdiv2D((0, 0, W, H)); [sub.insert((float(a), float(b))) for a, b in P]; cr = np.zeros((H, W), np.uint8)
        for f in sub.getVoronoiFacetList([])[0]:                                         # the cracks of an old film, broken up so that they are not a net
            f = np.float32(f)
            for a, b in zip(f, np.roll(f, -1, 0)):
                if hash((round(float(a[0] + b[0])), round(float(a[1] + b[1])))) % 10 < 7: q = [a + (b - a) * t + G.normal(0, 2.2, 2) * (0 < t < 1) for t in np.linspace(0, 1, 6)]; cv2.polylines(cr, [np.int32(np.array(q) * 8)], False, 255, 1, cv2.LINE_AA, 3)
        c1 = cr.astype(np.float32)[..., None] / 255; d = d * (1 - .5 * c1) + np.float32((30, 24, 14)) * np.roll(c1, (1, 1), (0, 1))
        for _ in range(420): cv2.circle(d, (r.randrange(W), r.randrange(H)), r.choice([1, 1, 2, 3]), r.choice([(40, 28, 16), (52, 38, 22), (150, 128, 84)]), -1, cv2.LINE_AA)       # fly specks and dust
        self.dirty = np.clip(d, 0, 255); self.lift = np.clip(.5 + .22 * noise(H, W, 7, 11) + .14 * noise(H, W, 2, 12), .08, .92)          # which bits let go first

    def path(self, fx, fy):
        """Round and round from the edge in to the focus: a rectangle with round corners that shrinks towards it, about as fast everywhere."""
        P = []; turns = 0; T = max(fx, W - fx, fy, H - fy) / GAP; n = int(T * 400)
        for k in range(n + 1):
            u = k / n; a = 2 * math.pi * u * T - 2.3; s = 1 - u; ex = 3.4 + 9 * s; ca, sa = math.cos(a), math.sin(a); q = (abs(ca) ** ex + abs(sa) ** ex) ** (-1 / ex); ca *= q; sa *= q
            rx = (W - fx if ca > 0 else fx) * s * 1.01; ry = (H - fy if sa > 0 else fy) * s * 1.01; P.append((fx + rx * ca, fy + ry * sa))
        P = cv2.GaussianBlur(np.float32(P)[:, None], (1, 41), 0)[:, 0] if len(P) > 41 else np.float32(P); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        N = self.land + 1; t = np.linspace(0, 1, N); go = 1.12 * t - .12 * t ** 3; go /= go[-1]; go = go * L[-1]; self.P = np.stack([np.interp(go, L, P[:, 0]), np.interp(go, L, P[:, 1])], 1)
        w = np.arange(N); d = np.gradient(self.P, axis=0); d /= np.hypot(*d.T)[:, None] + 1e-6; self.P += np.stack([-d[:, 1], d[:, 0]], 1) * (13 * np.sin(w * .42))[:, None]          # the small rolls of a hand

    def rewind(self): self.wet = np.zeros((H // 2, W // 2), np.float32); self.off = np.zeros((H // 2, W // 2), np.float32); self.done = -1; self.gunk = 0.0

    def picture(self, i):
        i0 = min(i, self.land); h2, w2 = self.wet.shape
        for f in range(self.done + 1, i0 + 1):
            a = np.zeros((h2, w2), np.uint8); p, q = self.P[max(0, f - 1)] / 2, self.P[f] / 2; cv2.line(a, tuple(np.int32(p * 8)), tuple(np.int32(q * 8)), 255, REACH, cv2.LINE_AA, 3); a = a.astype(np.float32) / 255
            self.wet = np.maximum(self.wet * .955, a); self.off = np.minimum(1, self.off + (self.wet > .25) * .085)
        self.done = max(self.done, i0); u = ease((i - self.land) / 14.0)
        off = cv2.resize(cv2.GaussianBlur(self.off, (0, 0), 2.2), (W, H), interpolation=cv2.INTER_LINEAR); off = np.maximum(off, u); wet = cv2.resize(cv2.GaussianBlur(self.wet, (0, 0), 3), (W, H)) * (1 - u)
        m = np.clip((off * 1.5 - self.lift) * 3.2, 0, 1)[..., None]; g = np.clip(1 - np.abs(m - .5) * 2, 0, 1); o = self.dirty * (1 - m) + self.clean * m * (1 + .05 * wet[..., None]); o -= g * np.float32((26, 40, 52))      # softened varnish, dark at its edge
        sm = (wet * (1 - m[..., 0]))[..., None]; o = o * (1 - .28 * sm) + np.float32((92, 58, 18)) * .28 * sm
        shine = np.clip(self.gloss(), 0, 1) * wet; o += (shine * 70)[..., None]
        z = 1.0 + .05 * ease((i - self.land) / 60.0) if i > self.land else 1.0
        o = np.clip(o, 0, 255).astype(np.uint8)
        if z > 1: M = cv2.getRotationMatrix2D((float(self.P[-1][0]), float(self.P[-1][1])), 0, z); o = cv2.warpAffine(o, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        o = self.swab(o, i); return self.words(o, i)

    def gloss(self):
        if not hasattr(self, '_g'): y = cv2.cvtColor(self.clean, cv2.COLOR_RGB2GRAY).astype(np.float32); self._g = np.clip((relief(cv2.GaussianBlur(y, (0, 0), 1.2), .09) - 1.02) * 2.2, 0, 1)
        return self._g

    def swab(self, o, i):
        """A cotton swab: a rolled tip that gets browner, on a wooden stick held from the lower right."""
        if not hasattr(self, 'tip'):
            n = 300; z = np.zeros((n, n, 4), np.uint8); im = Image.fromarray(z); d = ImageDraw.Draw(im); a = math.radians(52); ax = np.array((math.cos(a), math.sin(a))); nx = np.array((-ax[1], ax[0])); c = np.array((130.0, 130.0))
            self.stick = np.asarray(im).astype(np.float32); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); u = (xx - c[0]) * ax[0] + (yy - c[1]) * ax[1]; v = (xx - c[0]) * nx[0] + (yy - c[1]) * nx[1]
            rr = np.sqrt((np.clip(np.abs(u - 26) - 40, 0, None)) ** 2 + v ** 2) + 3.4 * noise(n, n, 7, 21) + 1.6 * noise(n, n, 2.0, 22); al = np.clip((47 - rr) / 3.0, 0, 1); hgt = np.sqrt(np.clip(1 - (rr / 50) ** 2, 0, 1)); fib = .06 * np.sin(v * .5 + u * .16 + 2.2 * noise(n, n, 12, 23)) + .035 * noise(n, n, 1.4, 24)
            sh = np.clip(.60 + .34 * hgt - .17 * v / 47 - .05 * u / 60 + fib, .3, 1.08); self.tip = al, sh, np.clip(1 - (u + 24) / 105, 0, 1)
        lift = ease((i - self.land - 2) / 16.0); x, y = self.P[min(i, self.land)]; x += 620 * lift; y += 900 * lift; n = self.stick.shape[0]
        if lift >= 1: return o
        al, sh, near = self.tip; k = min(1.0, i / (.75 * self.land)); stain = (near * (.35 + .6 * k) * min(1, i / 40))[..., None]; col = np.float32((250, 247, 240)) * (1 - stain) + np.float32((150, 104, 46)) * stain
        s = self.stick; sp = s[..., :3] * (1 - al[..., None]) + col * sh[..., None] * al[..., None]; A = np.maximum(s[..., 3] / 255, al); o = o.astype(np.float32)
        for dx, dy, shd in ((26, 30, True), (0, 0, False)):
            X, Y = int(x) - 130 + dx, int(y) - 130 + dy; x0, y0, x1, y1 = max(0, X), max(0, Y), min(W, X + n), min(H, Y + n)
            if x1 <= x0 or y1 <= y0: continue
            q = np.s_[y0 - Y:y1 - Y, x0 - X:x1 - X]
            if shd: 
                if not hasattr(self, 'sha'): self.sha = cv2.GaussianBlur(A, (0, 0), 13)
                b = np.zeros((H // 4, W // 4), np.uint8); cv2.line(b, (int((x + 62) / 4), int((y + 77) / 4)), (int((x + 62 + 1500) / 4), int((y + 77 + 1920) / 4)), 255, 7, cv2.LINE_AA); o *= 1 - .36 * (1 - lift) * cv2.resize(cv2.GaussianBlur(b, (0, 0), 3), (W, H))[..., None].astype(np.float32) / 255
                for off, wd, cc in ((0, 27, (196, 152, 94)), (-5, 11, (232, 196, 140)), (8, 7, (150, 108, 62))): cv2.line(o, (int(x + 37 - off * .79), int(y + 47 + off * .62)), (int(x + 37 + 1500 - off * .79), int(y + 47 + 1920 + off * .62)), cc, wd, cv2.LINE_AA)
                o[y0:y1, x0:x1] *= 1 - .42 * (1 - lift) * self.sha[q][..., None]
            else: a = A[q][..., None]; o[y0:y1, x0:x1] = o[y0:y1, x0:x1] * (1 - a) + sp[q] * a
        return np.clip(o, 0, 255).astype(np.uint8)

    def words(self, o, i):
        end = i >= self.land + 6; e = self.work
        if not end: T = [(self.ask, HEAD, 62, (255, 255, 255), W / 2, 270, 6)]
        else: T = [('%s, %s' % (e['title'], e['date']), HEAD, 56, (255, 255, 255), W / 2, 1270, 6), (e['artist'], HEAD, 44, (255, 226, 120), W / 2, 1338, 5), ('the painting is real. the dirt was ours.', HEAD, 36, (255, 255, 255), W / 2, 1404, 5)]
        return self.type(o, T, credit=(236, 236, 240), cy=1462)


if __name__ == '__main__': main(Video)
