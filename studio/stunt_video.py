#!/usr/bin/env python3
"""They really did this: the most dangerous real stunts of the silent screen, in moving ASCII (@ascii.cinema.tty, 2026-12-24).

    CQ_WINDOW=30,56 python studio/stunt_video.py SONG_DIR SEED OUT.mp4 [--frames 0,60,130]     CQ_KNOBS='{"stunt":"wall"}' picks one

Why: the page's paintings (`cover`) never got past 450 views in 24 posts and 72% swipe away: a picture with nothing to wait for.
Here frame 0 is the moment before, with a few words ("this wall is real."); the stunt plays at its own speed and lands on the
bar line where the song lifts most (spheres/drop.py); then it plays again, slower and closer, landing on another bar line,
with one true thing about it. 12 to 17 s, the last frames turn into frame 0.

Every pixel of the film is redrawn in type (coverviz/shade.py: the letter whose shape fits its six samples), about 17,000
letters a frame; the film itself is never shown. Three inks: the place in cold blue, the thing that can kill them in red, the person
in yellow with a dark gap round them, so one still says what is about to happen. The cuts, outlines, words and where each film
came from: studio/stunts/stunts.json; how a cut is prepared: studio/stunts_prep.py; the sources of the facts: docs/brain/styles.md.
A new stunt: published in the US before 1931, nobody died doing it, a fact with a good source."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, 'coverviz'), os.path.join(HERE, 'spheres'), HERE):
    if _p not in sys.path: sys.path.insert(0, _p)
import numpy as np, cv2
from onewait import *
from drop import *
from stunts_prep import keyed
from shade import letters, glyphs
from page import Atlas

FW, FH = 640, 480
CW, CH, COLS, ROWS = 7, 12, 154, 112; AW, AH = CW * COLS, CH * ROWS; AX, AY = (W - AW) // 2, 322
COLD, RED, AMBER, GOLD = np.float32([.36, .60, .92]), np.float32([1, .34, .16]), np.float32([1, .62, .12]), np.float32([1, .96, .66])


def stunts():
    with open(os.path.join(HERE, 'stunts', 'stunts.json')) as fh: return json.load(fh)


def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Film:
    """The prepared cut: grey picture, person, danger, by film frame (fractions are drawn between two frames, along the motion)."""
    def __init__(self, key, S):
        c = cv2.VideoCapture(os.path.join(HERE, 'stunts', key + '.mp4')); self.F = []; self.a = S['cut'][0]
        while True:
            ok, im = c.read()
            if not ok: break
            self.F.append(im[..., 0])
        self.last = self.a + len(self.F) - 1; self.key = None; self.dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
        self.grid = np.stack(np.meshgrid(np.arange(FW), np.arange(FH)), -1).astype(np.float32)

    def at(self, s):
        s = min(max(s - self.a, 0), len(self.F) - 1); k = int(s); u = s - k
        if u < .04 or k + 1 >= len(self.F): return self.F[k].astype(np.float32)
        if u > .96: return self.F[k + 1].astype(np.float32)
        A, B = self.F[k], self.F[k + 1]
        if self.key != k: self.key = k; self.flow = cv2.GaussianBlur(self.dis.calc(A[:FH], B[:FH], None), (0, 0), 3)
        m0, m1 = self.grid - self.flow * u, self.grid + self.flow * (1 - u); o = []
        for j in range(3):
            a, b = A[j * FH:(j + 1) * FH], B[j * FH:(j + 1) * FH]
            o.append(cv2.remap(a, m0, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32) * (1 - u) + cv2.remap(b, m1, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32) * u)
        return np.vstack(o)


class Video(Drop):
    STYLE = 'stunt'; AFTER = 9.0

    def lead(self, spb):
        """Whole bars before it lands: about four seconds, never under three."""
        bar = 4 * spb; return 4 * next(k for k in range(1, 9) if k * bar >= 3.1)

    def plan(self, r):
        S = stunts(); self.which = K.pick('stunt', sorted(S), r); s = self.S = S[self.which]; self.film = Film(self.which, s); self.atlas = Atlas(CW, CH, .94)
        sf = s['fps'] / FPS * s.get('fast', 1); L = self.land; a, b = s['cut'][0], self.film.last; hit = s['hit']
        self.v0 = min(sf, (hit - a - 1) / L)                                                             # film frames a frame, up to the landing
        after = [f for f in self.B if 1.35 * FPS <= f - L <= min(2.6 * FPS, (b - hit) / sf + 6)]; self.cut = after[-1] if after else L + int(1.8 * FPS)
        slow = s['slow'] * sf; bars = [f for f in self.bars if f >= self.cut + 2.4 * FPS and f <= self.n - 2.2 * FPS]
        self.again = bars[0] if bars else self.cut + int(3 * FPS); self.v1 = min(slow, (hit - a - 1) / (self.again - self.cut)); self.n = min(self.n, self.again + int(2.9 * FPS)); self.t1 = self.t0 + self.n / FPS
        f = [self.film.F[int(k)][:FH] for k in np.linspace(0, len(self.film.F) - 1, 7)]; self.lo, self.hi = np.percentile(np.stack(f), [2, 98]) / 255.0; self.clahe = cv2.createCLAHE(2.2, (5, 5))
        self.facts = dict(stunt=self.which, film=s['film'], year=s['year'], page='https://archive.org/details/' + s['ident'], again=round(self.again / FPS, 2)); K.record()

    def rewind(self): glyphs(CW, CH).prev = None

    def when(self, i):
        """(film frame, first time or again, seconds since the last landing or None)."""
        h = self.S['hit']
        if i < self.cut: return (h + (i - self.land) * (self.v0 if i < self.land else self.S['fps'] / FPS * self.S.get('fast', 1))), 0, (i - self.land) / FPS if i >= self.land else None
        return h + (i - self.again) * self.v1, 1, (i - self.again) / FPS if i >= self.again else None

    def art(self, i):
        s, again, since = self.when(i); s = min(max(s, self.film.a), self.film.last); S = self.S; G = self.film.at(s)
        cx, cy, w = keyed(S['near' if again else 'crop'], s); hit = 0 if since is None else np.exp(-since * 7)
        w = w * (1 - .045 * hit - (.05 * (i - self.cut) / (self.n - self.cut) if again else 0)); h = w * AH / AW
        cy += 7 * hit * np.cos(i * 2.4); cx = np.clip(cx, w / 2, FW - w / 2); cy = np.clip(cy, h / 2, FH - h / 2) if h < FH else FH / 2
        g = self.clahe.apply(np.clip(G[:FH], 0, 255).astype(np.uint8)).astype(np.float32); sw, sh = COLS * 2, ROWS * 3
        M = np.float32([[w / sw, 0, cx - w / 2], [0, h / sh, cy - h / 2]]); get = lambda v: cv2.warpAffine(v, M, (sw, sh), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        q = w / sw                                                                                        # shrinking: blur first, so nothing sparkles
        if q > 1.05: g = cv2.GaussianBlur(g, (0, 0), .45 * q)
        Y = np.clip((get(g) / 255 - self.lo) / (self.hi - self.lo), 0, 1); man, dan = get(G[FH:2 * FH]) / 255, get(G[2 * FH:]) / 255; dan = dan * (1 - man)
        Y = np.clip(Y + .7 * (Y - cv2.GaussianBlur(Y, (0, 0), 3)), 0, 1)                                    # edges a little harder
        base = cv2.GaussianBlur(Y, (0, 0), 2.5)
        if S.get('dark'): dan = dan * smooth(S['dark'] - base, -.06, .1)
        if S.get('sky'): k = smooth(base, S['sky'], S['sky'] + .2); dan = dan * (1 - k); cold = Y * (1 - .86 * k)
        else: cold = Y
        # the light inside the person and the danger, each on its own scale: a dark suit or a wall in shadow still shows its folds
        def own(m, k, g=.30):
            n = cv2.GaussianBlur(m, (0, 0), k) + .02; mu = cv2.GaussianBlur(Y * m, (0, 0), k) / n; sd = np.sqrt(np.maximum(cv2.GaussianBlur(Y * Y * m, (0, 0), k) / n - mu * mu, 0)); return np.clip(.5 + g * (Y - mu) / (sd + .035), 0, 1)
        gap = np.clip(cv2.GaussianBlur(man, (0, 0), 6) * 2.4, 0, 1) * (1 - man); cold = (.05 + .60 * cold ** 1.25) * (1 - .8 * gap); hot = (.14 + .52 * Y + .34 * own(dan, 14)) * (1 - .72 * gap); lit = own(man, 9, .44); body = .30 + .72 * lit
        d = (cold * (1 - man - dan))[..., None] * COLD + (hot * dan)[..., None] * RED + (body * man)[..., None] * (AMBER + (GOLD - AMBER) * lit[..., None]); d = np.clip(d, 0, .97)
        ch, col = letters(-np.log(1 - d ** 2.2) / (.8 * 1.6), np.where(man > .5, 1.0, 9.0).astype(np.float32), cell=(CW, CH), hold=.07, black=.07, floor=.34)
        layer, mask = self.atlas.draw(ch, col); c = cv2.resize(d, (COLS, ROWS), interpolation=cv2.INTER_AREA) * 255
        under = cv2.resize(c, (AW, AH), interpolation=cv2.INTER_LINEAR); q4 = cv2.resize(layer, (AW // 4, AH // 4), interpolation=cv2.INTER_AREA); glow = cv2.resize(cv2.GaussianBlur(q4, (0, 0), 2.2), (AW, AH), interpolation=cv2.INTER_LINEAR)
        return np.clip(layer + (under * .42 + glow * .34) * (1 - .85 * mask[..., None]), 0, 255)

    def picture(self, i):
        o = np.zeros((H, W, 3), np.float32); o[:] = (4, 6, 11); a = self.art(i)
        if not hasattr(self, '_v'): y = np.arange(AH, dtype=np.float32); self._v = (np.clip(y / 26, 0, 1) * np.clip((AH - y) / 60, 0, 1) * 1)[:, None, None]
        o[AY:AY + AH, AX:AX + AW] = o[AY:AY + AH, AX:AX + AW] * (1 - self._v) + a * self._v; S = self.S; it = []
        white = (250, 250, 246)
        if i < self.cut: it.append((S['line'], MONO, 78, white, W / 2, 196))
        else:
            u = ease((i - self.cut) / 5); it.append((S['fact'], MONO, 52, tuple(int(4 + (v - 4) * u) for v in white), W / 2, 192))
        im = Image.fromarray(o.astype(np.uint8)); d = ImageDraw.Draw(im)
        for t, _, s, c, x, y in it: d.multiline_text((x, y), t, font=fit(t, MONO, s, 1000), fill=c, anchor='mm', align='center', spacing=10)
        d.text((W / 2, 288), '%s, "%s", %d' % (S['who'], S['film'], S['year']), font=font(MONO, 28), fill=(236, 214, 120), anchor='mm')
        d.text((44, 1540), self.credit, font=fit(self.credit, MONO, 25, 620), fill=(214, 220, 230), anchor='lm', stroke_width=5, stroke_fill=(4, 6, 11))      # low left: the person stands in the middle
        return np.asarray(im)


if __name__ == '__main__': main(Video)
