#!/usr/bin/env python3
"""fourier.reveal, style `gears` (2026-12-27): a toothed wheel rolls inside a ring, a pen through one of its holes, until the line meets itself.

    python studio/gears_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,100,200

The page's own subject (circles that draw) as an object you could touch: six different makers have 16M to 40M views on gear drawings
(docs/brain/reviews/2026-12-27-niches). Nothing is faked: the wheel's teeth mesh with the ring's, so a wheel of w teeth in a ring of N comes
back to its start after w / gcd(N, w) laps with N / gcd(N, w) petals, and every line is where the pen was. The picture is drawn, not filmed.
Three pens, one hole each: a pen is changed on a bar line, the last line closes on the beat where the song steps up the most, then the wheel
and the ring are lifted off. Knobs: gear (the subject), inks, plastic."""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'mathviz'), os.path.join(HERE, 'csviz')]
import knobs as K, loopend, pagetake as PT
from pens_video import drop_of
from onewait import Base, noise, ease

W, H, FPS, Z = 1080, 1920, 30, 1.5                            # the paper is drawn one and a half times as fine as the screen
CX, CY, RING, N = 540.0, 868.0, 452.0, 96                      # middle of the ring, the radius where the teeth meet, its teeth
SUB, TAIL = 12, 10
# wheel teeth -> the three holes, outermost first, as shares of the wheel's radius
GEARS = {'40': (.86, .62, .36), '60': (.84, .56, .30), '56': (.86, .52), '42': (.88, .50), '36': (.88, .60, .32), '52': (.86,)}      # about a lap a second, whatever the wheel
INKS = {'candy': [(214, 38, 122), (34, 84, 210), (246, 138, 24)], 'sea': [(16, 138, 150), (38, 62, 196), (226, 56, 108)], 'berry': [(122, 44, 200), (232, 52, 88), (18, 132, 210)]}
PLASTIC = {'green': (120, 214, 72), 'blue': (70, 170, 246), 'pink': (255, 110, 170)}
laps_of = lambda w: w // math.gcd(N, w)


def toothed(size, mid, r, teeth, inside=False, depth=None, k=2):
    """A mask, 0..1: a disc with rounded teeth whose middle line is at r (or, inside, everything beyond such an edge)."""
    n = int(size * k); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); dx, dy = (xx + .5) / k - mid, (yy + .5) / k - mid; an = np.arctan2(dy, dx); rr = np.hypot(dx, dy); d = depth or 2.0 * r / teeth
    s = np.sin(an * teeth); e = r + d * .5 * np.clip(s * 1.7, -1, 1); m = np.clip((e - rr) * k + .5, 0, 1); m = 1 - m if inside else m; return cv2.resize(m, (int(size), int(size)), interpolation=cv2.INTER_AREA)


def plastic(mask, col, clear, thick=7):
    """A slab of clear plastic from its outline: (colour, how much it hides). The rim is lit from the upper left, the body lets the paper through."""
    d = cv2.distanceTransform((mask > .5).astype(np.uint8), cv2.DIST_L2, 5); hgt = np.sqrt(np.clip(1 - (1 - np.clip(d / thick, 0, 1)) ** 2, 0, 1)) * thick; hgt = cv2.GaussianBlur(hgt, (0, 0), .9)
    gx, gy = cv2.Sobel(hgt, 5, 1, 0) / 8, cv2.Sobel(hgt, 5, 0, 1) / 8; nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1); lam = (-gx * -.5 - gy * -.62 + .6) * nz; spec = np.clip((-gx * -.42 - gy * -.52 + .74) * nz, 0, 1) ** 26; rim = np.clip(1 - d / (thick * 1.25), 0, 1)
    c = np.float32(col)[None, None] * (.72 + .5 * lam)[..., None] + 255 * (spec * .75 * (rim > 0))[..., None]; edge = np.clip(1 - np.abs(d - 1.6) / 1.8, 0, 1) * mask; c = c * (1 - .42 * edge)[..., None]; a = mask * np.clip(clear + .42 * rim + .22 * edge + spec * .5 * (rim > 0), 0, 1); return np.clip(c, 0, 255), a.astype(np.float32)


def over(o, c, a): o *= (1 - a)[..., None]; o += c * a[..., None]


class Film:
    def __init__(self, song_dir, seed):
        r = random.Random(seed * 7919 + 53); key = K.pick('gear', list(GEARS), r); self.w = int(key); self.holes = GEARS[key]; self.inks = INKS[K.pick('inks', list(INKS), r)]; self.tint = PLASTIC[K.pick('plastic', list(PLASTIC), r)]
        s = self.song = PT.song_of(song_dir); bt = s['beat_times']; bar = 240 / float(s['tempo']); m = len(self.holes); per = max(1, round((15.6 / m) / bar)); after = max(2, round(4.2 / bar)); k = drop_of(song_dir, s, per * m, after)
        if k is None: print('skip: no stretch of this song has room for the drawing'); sys.exit(3)
        self.t0 = bt[k - 4 * per * m]; self.drop = bt[k]; self.dur = bt[k + 4 * after] - self.t0; self.n = int(round(self.dur * FPS)); self.end = int(round((self.drop - self.t0) * FPS)); self.cuts = [int(round((bt[k - 4 * per * (m - j)] - self.t0) * FPS)) for j in range(m + 1)]
        self.laps = laps_of(self.w); self.a = RING / N; self.r = self.a * self.w; self.first = None; self.credit = '\u266a %s \u00b7 %s' % (s['title'], s.get('artist', 'Close Quarters')); self.things(random.Random(seed + 3)); self.rewind()

    def pen(self, th, h, w=None, cx=CX, cy=CY, ring=RING, n=N):
        """Where the pen is when the wheel has gone th round: the wheel's middle goes one way, the wheel turns the other, tooth for tooth."""
        w = w or self.w; r = ring / n * w; q = (n - w) / float(w); th = np.asarray(th, float); return cx + (ring - r) * np.cos(th) + h * r * np.cos(q * th), cy + (ring - r) * np.sin(th) - h * r * np.sin(q * th)

    def things(self, rng):
        zw, zh = int(W * Z), int(H * Z); g = 1 + .012 * noise(zh, zw, 1.2, 5) + .012 * noise(zh, zw, 40, 6); yy, xx = np.mgrid[0:zh, 0:zw].astype(np.float32); g *= 1.02 - .10 * np.hypot((xx - zw * .32) / zw, (yy - zh * .25) / zh)
        p = np.float32((250, 246, 238))[None, None] * g[..., None]; self.grain = 1 + .16 * noise(zh, zw, .8, 8); ink = np.ones((zh, zw, 3), np.float32)
        for x, y, R, w, h, c in ((120, 1742, 300, 60, .8, 1), (905, 1800, 330, 40, .82, 0), (1010, 60, 230, 52, .84, 2), (60, 70, 190, 45, .82, 1)):                   # the ones made before
            t = np.linspace(0, 2 * math.pi * laps_of(w), laps_of(w) * 700); self.stroke(ink, *self.pen(t, h, w, x, y, R), self.inks[c % len(self.inks)], .8)
        self.paper = p * ink; self.blank = np.ones((zh, zw, 3), np.float32)
        S = int(2 * (RING + 86) * Z); mid = S / 2; hole = toothed(S, mid, RING * Z, N, inside=True, depth=2.1 * self.a * Z); yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) - mid + .5; rr = np.hypot(xx, yy); ring = hole * np.clip((RING + 74) * Z - rr + .5, 0, 1)
        for q in range(10): an = 2 * math.pi * (q + .5) / 10; ring *= np.clip(np.hypot(xx - (RING + 42) * Z * math.cos(an), yy - (RING + 42) * Z * math.sin(an)) - 11 * Z + .5, 0, 1)                    # the pin holes
        self.ring = plastic(ring, (246, 250, 253), .20, 9); self.rsh = cv2.GaussianBlur(ring, (0, 0), 8 * Z) * .75; self.rm = ring; self.S = S
        G = int(2 * (self.r + 14) * Z) // 2 * 2; m = G / 2; gear = toothed(G, m, self.r * Z, self.w, depth=2.0 * self.a * Z); yy, xx = np.mgrid[0:G, 0:G].astype(np.float32) - m + .5; row = []
        for q in range(26):                                                    # a spiral of holes, the ones we use among them
            h, an = .16 + .028 * q, q * .74; row.append((h, an))
        used = [(h, 0.0) for h in self.holes]; row = [(h, an) for h, an in row if h < .84 and all(math.hypot(h * math.cos(an) - u, h * math.sin(an)) > .13 for u, _ in used)] + used
        for h, an in row: gear *= np.clip(np.hypot(xx - h * self.r * Z * math.cos(an), yy - h * self.r * Z * math.sin(an)) - 6.5 * Z + .5, 0, 1)
        self.gear = plastic(gear, self.tint, .50, 8); self.gsh = cv2.GaussianBlur(gear, (0, 0), 7 * Z); self.gm = gear; self.G = G
        L, B = 1500, 74; yy, xx = np.mgrid[0:B, 0:L].astype(np.float32); v = (yy - B / 2 + .5) / (B / 2); half = np.interp(xx[0], [0, 16, 70, 96, 110, L], [.07, .11, .42, .52, .74, .74]); m = np.clip((half[None] - np.abs(v)) * B / 2 + .5, 0, 1); u = np.clip(v / np.maximum(half, .05)[None], -1, 1); lit = .55 + .5 * np.sqrt(np.clip(1 - (u + .35) ** 2 / 1.9, 0, 1)); gl = np.exp(-((u + .45) / .13) ** 2) * .75
        self.body = (xx, lit, gl, m, B, L)

    def stroke(self, ink, x, y, col, wide=1.0):
        """Ink multiplies: where a line crosses another, both are seen."""
        q = np.int32(np.c_[x, y] * Z * 16); x0, y0 = np.maximum(q.min(0) // 16 - 8, 0); x1, y1 = np.minimum(q.max(0) // 16 + 9, (int(W * Z), int(H * Z)))
        if x1 <= x0 or y1 <= y0: return
        m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.polylines(m, [q - np.int32((x0 * 16, y0 * 16))], False, 255, max(1, int(round(4.2 * Z * wide))), cv2.LINE_AA, 4); return self.press(ink, m, x0, y0, col)

    def press(self, ink, m, x0, y0, col):
        h, w = m.shape; a = np.clip(m.astype(np.float32) / 255 * .92 * self.grain[y0:y0 + h, x0:x0 + w], 0, 1)[..., None]; ink[y0:y0 + h, x0:x0 + w] *= 1 - a * (1 - np.float32(col)[None, None] / 255)

    def rewind(self): self.dry = self.blank.copy(); self.lines = 0; self.wet = np.zeros(self.blank.shape[:2], np.uint8); self.upto = 0.0

    def turn(self, i):
        """(which pen, how far round): a hand's pace that quickens, slow in and slow out of every pen."""
        j = min(len(self.holes) - 1, sum(1 for c in self.cuts[1:] if i >= c)); a, b = self.cuts[j], self.cuts[j + 1]; u = np.clip((i - a) / float(b - a - (4 if j < len(self.holes) - 1 else 0)), 0, 1); lead = .3 / self.laps if j == 0 else 0
        e = u + .55 * (u * u * (3 - 2 * u) - u); return j, (lead + (1 - lead) * e) * 2 * math.pi * self.laps

    def draw(self, i):
        """Everything the pen has done by frame i."""
        j, th = self.turn(i)
        while self.lines < j: self.ahead(2 * math.pi * self.laps); self.press(self.dry, self.wet, 0, 0, self.inks[self.lines]); self.wet[:] = 0; self.lines += 1; self.upto = 0.0
        self.ahead(th); return j, th

    def ahead(self, th):
        if th <= self.upto: return
        t = np.linspace(max(0, self.upto - .01), th, max(2, int((th - self.upto) * 130))); x, y = self.pen(t, self.holes[self.lines]); cv2.polylines(self.wet, [np.int32(np.c_[x, y] * Z * 16)], False, 255, int(round(4.2 * Z)), cv2.LINE_AA, 4); self.upto = th

    def put(self, o, spr, sh, solid, size, poses, lift):
        """A piece of plastic and its shadow, over every place it had while the shutter was open: poses = [(x, y, angle)]. Lifted, it is bigger and its
        shadow further off and softer; right under it the paper is lit through it."""
        k = 1 + .32 * lift; R = int(size / 2 * k) + 60 + int(170 * lift); xs = [int(p[0] * Z) for p in poses]; ys = [int(p[1] * Z) for p in poses]; X0, Y0, X1, Y1 = max(0, min(xs) - R), max(0, min(ys) - R), min(o.shape[1], max(xs) + R), min(o.shape[0], max(ys) + R)
        if X1 <= X0 or Y1 <= Y0: return
        c, a = spr; pre = c * a[..., None]; S = A = P = 0
        for x, y, ang in poses:
            def at(img, dx, dy): M = cv2.getRotationMatrix2D((size / 2, size / 2), -math.degrees(ang), k); M[0, 2] += x * Z + dx - size / 2 - X0; M[1, 2] += y * Z + dy - size / 2 - Y0; return cv2.warpAffine(img, M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR)
            S = S + at(sh, (9 + 120 * lift) * Z, (13 + 150 * lift) * Z) * (1 - .8 * at(solid, 0, 0)); A = A + at(a, 0, 0); P = P + at(pre, 0, 0)
        n = float(len(poses)); S = cv2.GaussianBlur(S / n, (0, 0), 1 + 22 * lift) if lift > .01 else S / n; w = o[Y0:Y1, X0:X1]; w *= (1 - (.40 - .2 * lift) * S)[..., None]; w *= (1 - A / n)[..., None]; w += P / n

    def barrel(self, o, x, y, col, lift, i):
        """The pen, its point in the hole, leaning to the lower right as in a right hand."""
        xx, lit, gl, m, B, L = self.body; an = .92 + .05 * math.sin(i * .043) + .03 * math.sin(i * .11 + 1); c = np.where((xx < 96)[..., None], np.float32((206, 208, 214))[None, None], np.float32(col)[None, None]) * lit[..., None] + (255 * gl)[..., None]; c = np.where((xx < 14)[..., None], np.float32((120, 122, 130)), c); c = np.clip(c, 0, 255)
        X, Y = x + 60 * lift, y - 190 * lift; k = Z * (1 + .25 * lift); M = np.float32([[math.cos(an) * k, -math.sin(an) * k, X * Z + math.sin(an) * k * B / 2], [math.sin(an) * k, math.cos(an) * k, Y * Z - math.cos(an) * k * B / 2]]); size = (o.shape[1], o.shape[0])
        for dx, dy, soft, dark in ((26 + 150 * lift, 14 + 190 * lift, 9 + 16 * lift, .30),):
            Ms = np.float32([[math.cos(an - .16) * k, -math.sin(an - .16) * k, (X + dx * lift) * Z + math.sin(an) * k * B / 2 + 4], [math.sin(an - .16) * k, math.cos(an - .16) * k, (Y + dy * lift) * Z - math.cos(an) * k * B / 2 + 6]]); s = cv2.warpAffine(m.astype(np.float32), Ms, size); q = cv2.resize(s, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); s = cv2.resize(cv2.GaussianBlur(q, (0, 0), soft * Z / 4), size); o *= (1 - dark * s)[..., None]
        over(o, cv2.warpAffine(c.astype(np.float32), M, size, flags=cv2.INTER_LINEAR), cv2.warpAffine(m.astype(np.float32), M, size, flags=cv2.INTER_LINEAR))

    def camera(self, i):
        """Close on the wheel at first, all of the ring by the second pen, slowly in on the finished drawing."""
        u = i / float(self.end); z = 1.14 - .14 * ease(u / .4); q = ease((i - self.end) / float(self.n - self.end)); z += .10 * q; j, th = self.turn(i); f = 1 - ease(u / .34); gx, gy = CX + (RING - self.r) * math.cos(th), CY + (RING - self.r) * math.sin(th)
        x, y = CX + (gx - CX) * .25 * f, CY + (gy - CY) * .25 * f; return z, x, y

    def raw(self, i):
        j, th = self.draw(i); ink = self.dry.copy(); self.press(ink, self.wet, 0, 0, self.inks[self.lines]); o = self.paper * ink; after = i - self.end; swap = 0.0
        if j < len(self.holes) - 1 or i < self.end: swap = max(0, 1 - (i - self.cuts[j]) / 9.0) if j else 0.0
        off = ease((after - 5) / 24.0); up = ease((after - 14) / 30.0); go = max(swap, 0.0); prev = self.turn(max(0, i - 1))[1] if self.turn(max(0, i - 1))[0] == j else th; x, y = self.pen(th, self.holes[j]); lift_pen = ease((after + 1) / 14.0) if after >= 0 else .16 * go
        ringed = dict(x=CX + 40 * up, y=CY - 1500 * up ** 1.5)
        if off < 1:
            subs = SUB if th - prev > .02 else 1; T = [prev + (th - prev) * (.4 + .6 * (q + 1) / subs) for q in range(subs)] if subs > 1 else [th]
            self.put(o, self.gear, self.gsh, self.gm, self.G, [(CX + (RING - self.r) * math.cos(t) + 260 * off, CY + (RING - self.r) * math.sin(t) - 1250 * off ** 1.6, -(N - self.w) / float(self.w) * t - .5 * off) for t in T], off * .8)
        if up < 1: self.put(o, self.ring, self.rsh, self.rm, self.S, [(ringed['x'], ringed['y'], 0.0)], up * .8)
        if lift_pen < 1: self.barrel(o, x + 420 * max(0, lift_pen - .3), y - 1100 * max(0, lift_pen - .3) ** 1.3, self.inks[j], lift_pen, i)
        z, cx, cy = self.camera(i); s = z / Z; M = np.float32([[1 / s, 0, cx * Z - W / 2 / s], [0, 1 / s, cy * Z - CY / s]]); im = cv2.warpAffine(o, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        lap = min(self.laps, int(th / (2 * math.pi)) + 1) if after < 0 else self.laps; left = self.laps * (len(self.holes) - j) - th / (2 * math.pi)
        t = 'the line only closes after %d laps.' % self.laps; n = 'lap %d of %d' % (lap, self.laps) if after < 0 else '%d teeth in %d. %d petals.' % (self.w, N, N // math.gcd(N, self.w))
        return self.type(np.clip(im, 0, 255).astype(np.uint8), t, n)

    def type(self, im, t, n):
        from onewait import font, fit
        from PIL import Image, ImageDraw
        p = Image.fromarray(im); d = ImageDraw.Draw(p); ink = (44, 40, 52); f = fit(t, 'Figtree.ttf', 56, 920); d.text((W / 2, 246), t, font=f, fill=ink, anchor='mm', stroke_width=7, stroke_fill=(250, 246, 238)); d.text((W / 2, 1448), n, font=font('Figtree.ttf', 46), fill=ink, anchor='mm', stroke_width=7, stroke_fill=(250, 246, 238))
        d.text((W / 2, 1504), self.credit, font=font('DejaVuSansMono-Bold.ttf', 25), fill=(96, 90, 104), anchor='mm', stroke_width=5, stroke_fill=(250, 246, 238)); return np.asarray(p)

    def frame(self, i):
        o = self.raw(i)
        if i == 0: self.first = o.astype(np.float32)
        if i >= self.n - TAIL and self.first is not None: o = loopend.turn(o, self.first, (i - (self.n - TAIL) + 1) / (TAIL + 1.0))
        return o


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); F = Film(song_dir, seed)
    if '--frames' in sys.argv:
        fs = [int(x) if int(x) >= 0 else F.n + int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; F.frame(0); big = '--big' in sys.argv; size = (720, 1280) if big else (360, 640); ims = [cv2.resize(F.frame(min(F.n - 1, x)), size, interpolation=cv2.INTER_AREA) for x in fs]; ims += [ims[0] * 0] * (-len(ims) % (3 if big else 6)); c = 3 if big else 6
        cv2.imwrite(out, np.vstack([np.hstack(ims[a:a + c]) for a in range(0, len(ims), c)])[..., ::-1]); print('sheet', out, 'frames', F.n, 'pens', F.cuts, 'song', round(F.t0, 2), round(F.drop, 2), K.record()['knobs']); return
    vid = out[:-4] + '.v.mp4'; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'), '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    for i in range(F.n):
        p.stdin.write(F.frame(i).tobytes())
        if i % 60 == 0: print(i, '/', F.n, flush=True)
    p.stdin.close(); p.wait()
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.4f' % F.t0, '-t', '%.4f' % (F.n / FPS), '-i', PT.master_of(song_dir), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-af', 'afade=t=in:d=0.03,afade=t=out:st=%.3f:d=0.35' % (F.n / FPS - .35), '-movflags', '+faststart', out]); os.remove(vid)
    if r.returncode: sys.exit('mux failed')
    json.dump(dict(K.record(), own_credit=True, plan=dict(t0=round(F.t0, 3), t1=round(F.t0 + F.dur, 3), drop=round(F.drop, 3), wheel=F.w, ring=N, laps=F.laps, petals=N // math.gcd(N, F.w))), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


if __name__ == '__main__': main()
