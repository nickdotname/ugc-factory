#!/usr/bin/env python3
"""Two blocks and a wall count out pi: 3 clicks, then 31, then 314. What does the last pair stop on? (@math.explainer, style `blocks`).

    python studio/blocks_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/blocks_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

G. Galperin, "Playing pool with pi (the number pi from a billiard point of view)", Regular and Chaotic Dynamics 8 (2003):
a block slides at a still one beside a wall, nothing loses energy, and with the big one 100^k times heavier the number of
clicks is the first k + 1 digits of pi. Every collision here is worked out one by one (elastic, exact velocities), nothing is
typed in: the counter counts them, and plan() refuses to render if a round does not end on its digits.
The page's one shown post (sunflower, 1,233 against ~145) also had a single number to wait for. Four rounds, one per mass;
each count stays on the page, so the digits line up and the fourth is the wait; it stops on a bar line.
Knobs: palette (the subject), wall (left, right)."""
from onewait import *

PALS = {'chalk': ((24, 32, 32), (240, 240, 230), (255, 196, 84), (120, 214, 255)), 'ink': ((14, 16, 34), (236, 238, 250), (255, 110, 140), (110, 226, 200)), 'paper': ((240, 234, 220), (32, 34, 44), (222, 82, 44), (30, 104, 176)), 'forest': ((12, 36, 32), (236, 244, 232), (255, 214, 92), (255, 128, 104))}
MASS = [1, 100, 10000, 1000000]; MLAB = ['1 kg', '100 kg', '10,000 kg', '1,000,000 kg']; SIZE = [120, 190, 270, 360]; SMALL = 96
DIGITS = '3141'; FLOOR = 1010; WALL = 110


def collide(M, a0, gap):
    """All the clicks: small block of 1 at a0 from the wall, big one of M a further `gap` off, coming in at speed 1.
    Returns the times, and the piecewise-straight positions (t, x of the small one's outer face, x of the big one's inner face)."""
    x, y, u, v, t = a0, a0 + gap, 0.0, -1.0, 0.0; T = []; K_ = [(0.0, x, y)]
    while True:
        tw = x / -u if u < -1e-15 else math.inf; tb = (y - x) / (u - v) if u - v > 1e-15 else math.inf; dt = min(tw, tb)
        if dt == math.inf: break
        x += u * dt; y += v * dt; t += dt
        if tb <= tw: u, v = ((1 - M) * u + 2 * M * v) / (1 + M), ((M - 1) * v + 2 * u) / (1 + M); x = y = (x + y) / 2
        else: u = -u; x = 0.0
        T.append(t); K_.append((t, x, y))
    K_.append((t + 50, x + 50 * u, y + 50 * v)); return np.array(T), np.array(K_)


class Video(Base):
    STYLE, SECS = 'blocks', (13, 20)

    def plan(self, r):
        self.pal = PALS[K.pick('palette', sorted(PALS), r)]; self.flip = K.pick('wall', ['left', 'right'], r) == 'right'
        b = [f for f in self.B if f <= self.land]; nb = len(b)                                             # rounds on beats: short, short, longer, the long one
        if nb < 14: print('not rendered: %d beats' % nb); sys.exit(3)
        w = [.17, .2, .25]; cut = [0]
        for q in w: cut.append(b[min(nb - 4, max(1, int(round(sum(w[:len(cut)]) * (nb - 1)))))])
        self.start = cut; self.rounds = []
        for k, M in enumerate(MASS):
            f0 = cut[k]; f1 = self.land if k == 3 else cut[k + 1]; T, X = collide(M, 1.0, (.75, .5, .35, .35)[k]); n = int(DIGITS[:k + 1])
            assert len(T) == n, (M, len(T))
            stop = f1 if k == 3 else f0 + (f1 - f0) * .8                                                  # the last click of round 4 is on the bar line
            a = float(T[-1]) / (stop - f0); self.rounds.append((f0, f1, T, X, a))     # one clock a round: real time, scaled once
        self.facts = dict(clicks=[len(q[2]) for q in self.rounds]); self.light = sum(self.pal[0]) > 380

    def picture(self, i):
        bg, ink, big, small = self.pal; k = max(j for j in range(4) if i >= self.start[j]); f0, f1, T, X, a = self.rounds[k]; t = (i - f0) * a
        n = int(np.searchsorted(T, t + 1e-12, 'right')) if i < self.land or k < 3 else len(T); end = i >= self.land; o = np.empty((H, W, 3), np.uint8); o[:] = bg
        for x in range(0, W, 60): cv2.line(o, (x, 0), (x, H), mix(bg, ink, .045), 1)
        for y in range(0, H, 60): cv2.line(o, (0, y), (W, y), mix(bg, ink, .045), 1)
        xs = float(np.interp(t, X[:, 0], X[:, 1])); xb = float(np.interp(t, X[:, 0], X[:, 2])); U = 250.0; s2 = SIZE[k]; e = ease((i - f0) / 7) if k else 1
        F = (lambda x: W - x) if self.flip else (lambda x: x)
        def box(x0, y0, x1, y1, c):
            x0, x1 = sorted((F(x0), F(x1))); cv2.rectangle(o, (int(x0), int(y0)), (int(x1), int(y1)), c, -1); cv2.rectangle(o, (int(x0), int(y0)), (int(x1), int(y1)), mix(c, ink, .5), 4); cv2.line(o, (int(x0) + 8, int(y0) + 9), (int(x1) - 8, int(y0) + 9), mix(c, (255, 255, 255), .4), 5)
        cv2.rectangle(o, tuple(int(v) for v in (min(F(0), F(WALL)), FLOOR - 470)), tuple(int(v) for v in (max(F(0), F(WALL)), FLOOR)), mix(bg, ink, .34), -1); cv2.line(o, (int(F(WALL)), FLOOR - 470), (int(F(WALL)), FLOOR), ink, 6); cv2.line(o, (0, FLOOR + 3), (W, FLOOR + 3), ink, 6)
        for j in range(8): y = FLOOR - 460 + 60 * j; cv2.line(o, (int(F(4)), y + 40), (int(F(WALL - 6)), y), mix(bg, ink, .5), 3, cv2.LINE_AA)
        x0 = WALL + 3 + xs * U; box(x0, FLOOR - SMALL, x0 + SMALL, FLOOR, small); x1 = WALL + 3 + xb * U + SMALL; h = s2 * e; box(x1, FLOOR - h, x1 + s2, FLOOR, big)
        if n and not end:                                                                               # a spark where the last click was
            d = (t - T[n - 1]) / a
            if d < 5: x = F(x0 if (n % 2 == 0) else x0 + SMALL); [cv2.line(o, (int(x), FLOOR - 60), (int(x + (26 + 14 * d) * math.cos(q)), int(FLOOR - 60 + (26 + 14 * d) * math.sin(q))), mix(ink, bg, d / 6), 4, cv2.LINE_AA) for q in np.arange(.4, 6.3, .9)]
        words = []; ax = (F(x1 + s2 / 2)); fs = 30 if k == 0 else 38 if k < 3 else 44
        if -40 < ax < W + 40 and e > .9: words.append((MLAB[k], HEAD, fs, mix((0, 0, 0), big, .22) if not self.light else (255, 255, 255), int(ax), int(FLOOR - s2 / 2)))
        words.append(('1 kg', HEAD, 28, mix((0, 0, 0), small, .22) if not self.light else (255, 255, 255), int(F(x0 + SMALL / 2)), int(FLOOR - SMALL / 2)))
        im = Image.fromarray(o); d = ImageDraw.Draw(im); sz = 88; f = font(MONO, sz); xL = 560
        for j in range(4):                                                                              # the counts, one under the other, digits in line
            y = 1100 + 88 * j; on = j == k and not end; v = n if j == k else len(self.rounds[j][2]) if j < k else None; c = ink if j < k or end else big
            d.text((xL - 60, y + 4), MLAB[j], font=font(BODY, 38), fill=mix(bg, ink, .75 if v is not None else .3), anchor='rm')
            if v is None: d.text((xL, y), '?', font=f, fill=mix(bg, ink, .3), anchor='lm')
            else: d.text((xL, y), str(v), font=f, fill=c if not (end and j == 3) else big, anchor='lm')
        o = np.asarray(im)
        t = 'count the clicks.\nwhere does the last one stop?' if not end else '3.141\u2026  the clicks spell pi.'
        return self.type(o, [(t, HEAD, 56 if not end else 66, ink, W / 2, 330)] + words, credit=mix(bg, ink, .6), cy=1486)


if __name__ == '__main__': main(Video)
