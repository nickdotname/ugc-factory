"""`cinema` (campaign ascii_cinema): A night sky set in letters the way the page sets its pictures: 77 x 31 cells of 14 x 26, a colour a letter, a soft glow, the
page's HUD line on top. Two skies over one town, a steeple between them. A sky's stars throw their rings out on its
own part's hits and its wind moves on a step; the sky that is not heard is grey letters standing still. One white star
rings on every beat."""
import math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, OFF, height, at, shade, confetti

CAMPAIGN = 'ascii_cinema'
# a picture house, not a terminal: a poster's condensed capitals for the title, the billing block's for the words, on night blue
THEME = dict(font='Anton-Regular.ttf', wt=None, cap='BarlowCondensed-Medium.ttf', cwt=None, bg=(4, 6, 14), ink=(240, 232, 212), dim=(126, 134, 164), rule=(34, 42, 70), case='upper', px=1,
             palettes={'starry': ((255, 198, 74), (104, 160, 255)),       # the page's Starry Night: the gold of its stars, the blue of its sky
                       'print': ((255, 112, 84), (86, 196, 230)),         # its woodblock prints: the seal's vermilion, the water's blue
                       'editor': ((210, 168, 255), (255, 166, 87))})      # the editor under its pictures: the purple of its functions, the orange of np
SAYS = dict(open=('PICK A SKY.', 'YOURS MOVES ONLY WHEN LIT.'), egg=('ONE STAR ON THE {side}', 'NEVER STOPPED.'), ask=('DID YOU SEE IT', 'DURING THE FREEZE?'))

CW, CH, C, R = 14, 26, 77, 31                        # studio/coverviz/page.py's cell and width; 31 rows fill the panel
OX, OY = (PW - C * CW) // 2, (PH - R * CH) // 2
GLYPHS = ' @o.+-/|\\^#n_:=*' + 'abcdefghijklmnopqrstuvwxyz0123456789'
NAVY = (8, 12, 30)


def mix(a, b, k):
    return tuple(a_ + (b_ - a_) * k for a_, b_ in zip(a, b))


class Skin:
    """Letters only: the sky's strokes follow one wind, a star is a core of @, a ring of o and a rim of dots."""
    SKY0, SKY1 = 1, 26                               # the sky's rows (row 0 is the HUD; the town stands under row 26)

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; r = random.Random(seed); want = 1 if egg_side == 'right' else 0; self.want = want
        f = ImageFont.truetype(os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf'), int(round(CH * 0.86))); self.G = np.zeros((len(GLYPHS), CH, CW), np.uint8)
        for k, ch in enumerate(GLYPHS):
            if ch != ' ':
                im = Image.new('L', (CW, CH)); ImageDraw.Draw(im).text((CW / 2, CH / 2 + 1), ch, font=f, fill=255, anchor='mm'); self.G[k] = np.asarray(im)
        gid = {ch: k for k, ch in enumerate(GLYPHS)}; self.gid = gid
        yy, xx = np.mgrid[0:R, 0:C].astype(np.float32); X = (xx + 0.5) * CW; Y = (yy + 0.5) * CH; self.side = (xx >= C / 2.0)      # column 38 is the steeple's: neither sky
        # the wind: one stream function; a stroke lies along it, the bands of light run across it
        p = [r.uniform(0, 6.28) for _ in range(4)]; u, v = X / PW * 6.28, Y / PH * 6.28
        psi = 0.55 * v + 0.42 * np.sin(1.0 * u + 0.8 * v + p[0]) + 0.30 * np.sin(2.3 * u - 1.4 * v + p[1]) + 0.16 * np.sin(4.1 * u + 2.6 * v + p[2])
        gy, gx = np.gradient(psi); ang = np.arctan2(gx * CH / CW, -gy) % math.pi           # the stream's direction on screen (cells are taller than wide)
        self.sky_ids = np.array([gid['-'], gid['/'], gid['|'], gid['\\']], np.int16)[(np.round(ang / (math.pi / 4)).astype(int)) % 4]; self.psi = psi * 5.2
        self.ids0 = self.sky_ids.copy(); self.ids0[0] = 0; self.ids0[self.SKY1:] = 0; self.sky = np.zeros((R, C), bool); self.sky[self.SKY0:self.SKY1] = True
        # the town along the bottom, and the steeple in the middle: static letters (kind 1 a wall or roof, 2 a window)
        self.kind = np.zeros((R, C), np.uint8); c = 0
        while c < C:
            w = r.choice([3, 4, 4, 5, 6]); h = r.choice([1, 2, 2, 3]); top = R - 1 - h
            if c + w > C: break
            if not (C // 2 - 3 <= c + w and c <= C // 2 + 3):
                self.put(top, c, '/' + '^' * (w - 2) + '\\', 1)
                for row in range(top + 1, R):
                    for k in range(w): self.put(row, c + k, '|' if k in (0, w - 1) else ('n' if (k + row) % 2 == 0 else ' '), 1 if k in (0, w - 1) else 2)
            c += w + r.choice([0, 1, 1, 2])
        m = C // 2
        for row in range(13, R):
            if row == 13: self.put(row, m, '^', 3)
            elif row < 19: self.put(row, m, '|', 3)
            elif row == 19: self.put(row, m - 1, '/^\\', 3)
            else: self.put(row, m - 1, '|#|' if row % 2 else '|=|', 3)
        self.sky &= self.kind == 0
        # the stars: nine a sky, apart from each other, clear of the steeple and of the middle of the top (the countdown's digit)
        self.stars = []
        for side in (0, 1):
            got = []
            for _try in range(3000):
                if len(got) >= 9: break
                rad = r.choice([44, 50, 58]); x = r.uniform(62, 448) + (0 if side == 0 else 570); y = r.uniform(92, 600)
                if y < 300 and abs(x - PW / 2) < 150: continue
                if any((x - a) ** 2 + (y - b) ** 2 < 138 ** 2 for a, b, _r in got): continue
                got.append((x, y, rad))
            for x, y, rad in got:
                cc, cr = int(x // CW), int(y // CH); x, y = (cc + 0.5) * CW, (cr + 0.5) * CH                   # a star sits on a cell
                r0, r1, c0, c1 = max(self.SKY0, cr - 5), min(self.SKY1, cr + 6), max(0, cc - 9), min(C, cc + 10); sl = (slice(r0, r1), slice(c0, c1))
                dx, dy = X[sl] - x, Y[sl] - y; d = np.hypot(dx, dy); th = np.arctan2(dy, dx); ok = self.sky[sl] & (self.side[sl] == bool(side))
                self.stars.append(dict(side=side, x=x, y=y, r=rad, sl=sl, d=d, ok=ok, ray=np.abs(np.sin(2 * th)) < 0.30, lag=r.choice([0, 0, 1, 1, 2]), egg=False))
        e = sorted([s for s in self.stars if s['side'] == want], key=lambda s: abs(s['y'] - r.uniform(240, 520)))[0]; e.update(egg=True, lag=0, r=50); self.e = e
        self.stars.sort(key=lambda s: s['egg'])
        self.grey_sky = (np.array((13, 15, 23), np.float32), np.array((37, 41, 56), np.float32)); self._tl = None; self._hud = None
        self.fall = [(r.randrange(C), r.uniform(0, 1.6), r.uniform(9, 15), r.choice('*+.:'), r.randrange(2)) for _ in range(70)]      # the paper at the end, in letters

    def put(self, row, col, s, kind):
        for k, ch in enumerate(s):
            if 0 <= col + k < C and ch != ' ': self.ids0[row, col + k] = self.gid[ch]; self.kind[row, col + k] = kind

    def timeline(self, st):
        """Once a video: how many hops each sky has had by each frame (its wind moves on a step with each), and the tempo for the HUD."""
        if self._tl is None:
            U = [np.asarray(st['u'][k], np.float32) for k in 'LR']; cnt = [np.cumsum(u == 0.0) for u in U]; E = np.asarray(st['u']['E'], np.float32); b = np.nonzero(E == 0.0)[0]
            bpm = None
            if len(b) > 2 and b[0] + 1 < len(E) and E[b[0] + 1] > 0: fps = 1.0 / (0.3 * float(E[b[0] + 1])); bpm = int(round(60.0 * fps / float(np.median(np.diff(b)))))
            self._tl = dict(U=U, cnt=cnt, n=len(U[0]), bpm=bpm)
            hud = np.zeros(C, np.int16); txt = ('%d bpm   two skies' % bpm) if bpm else 'two skies'; tag = '@ascii.cinema.tty'
            for k, ch in enumerate(txt): hud[2 + k] = self.gid.get(ch, 0)
            for k, ch in enumerate(tag): hud[C - 2 - len(tag) + k] = self.gid.get(ch, 0)
            self._hud = hud
        return self._tl

    def grids(self, i, st):
        """(letter ids R x C, colours R x C x 3) of the frame."""
        tl = self.timeline(st); ids = self.ids0.copy(); col = np.zeros((R, C, 3), np.float32); j = min(max(i, 0), tl['n'] - 1) if tl['n'] else 0
        for side in (0, 1):
            on = st['on'][side]; fl = st['flash'][side]; m = self.side == bool(side); c = float(tl['cnt'][side][j]) if tl['n'] else 0.0; u = float(tl['U'][side][j]) if tl['n'] else -1.0
            step = c if (u < 0 or u >= 1.0) else c - 1 + u * u * (3 - 2 * u)                       # the wind: one step a hop, eased, and it stays where it stopped
            band = (0.5 + 0.5 * np.sin(self.psi - 0.9 * step)) ** 1.6; sk = self.sky & m
            lo, hi = (np.array(mix(NAVY, self.cols[side], 0.10), np.float32) * (0.8 + 0.2 * fl), np.array(mix(NAVY, self.cols[side], 0.50), np.float32) * (0.74 + 0.26 * fl)) if on else self.grey_sky
            col[sk] = (lo + (hi - lo) * band[..., None])[sk]
            town = np.array(mix(NAVY, self.cols[side], 0.34) if on else (30, 33, 46), np.float32); lamp = np.array(shade(self.cols[side], 0.86) if on else (58, 62, 80), np.float32)
            col[m & (self.kind == 1)] = town; col[m & (self.kind == 2)] = lamp
        col[self.kind == 3] = (52, 58, 92)
        for s in self.stars:
            side = s['side']; on = st['on'][side]; egg = s['egg']; fl = st['flash'][side]
            h = height(at(st, 'E', i)) if egg else (height(at(st, 'LR'[side], i, s['lag'])) if on else 0.0)
            q = s['d'] / (s['r'] * (1 + 0.52 * h)); ok = s['ok']; I = ids[s['sl']]; K = col[s['sl']]
            if egg: tone = ((255, 255, 255), (236, 236, 236), (178, 178, 178))
            elif on: k = 0.8 + 0.2 * fl; tone = (shade(mix(self.cols[side], (255, 255, 255), 0.30), k), shade(self.cols[side], k), shade(self.cols[side], 0.62 * k))
            else: tone = ((84, 88, 108), (64, 68, 86), (46, 50, 64))
            for a, b, ch, t in ((0.70, 1.0, ':' if h > 0.35 else '.', 2), (0.36, 0.70, 'o', 1), (-1.0, 0.36, '@', 0)):
                w = ok & (q >= a) & (q < b); I[w] = self.gid[ch]; K[w] = tone[t]
            if h > 0.2: w = ok & (q >= 1.0) & (q < 1.32) & s['ray']; I[w] = self.gid['+']; K[w] = tone[2]      # a hop throws rays past the rim
        ids[0] = self._hud; col[0] = (150, 158, 182)
        tc = st.get('conf', -1.0)
        if tc >= 0:
            for x, delay, speed, ch, k in self.fall:
                row = int(speed * (tc - delay)) if tc >= delay else -1
                if 1 <= row < R: ids[row, x] = self.gid[ch]; col[row, x] = self.cols[k]
        return ids, col

    def draw(self, i, st):
        ids, col = self.grids(i, st); half = PW // 2
        mask = self.G[ids].transpose(0, 2, 1, 3).reshape(R * CH, C * CW)
        tint = cv2.resize(np.clip(col, 0, 255).astype(np.uint8), (C * CW, R * CH), interpolation=cv2.INTER_NEAREST)
        art = cv2.multiply(tint, cv2.merge([mask, mask, mask]), scale=1 / 255.0)
        art = cv2.add(art, cv2.multiply(tint, np.full_like(tint, 36), scale=1 / 255.0))          # the cell's colour faintly behind its letter (the page's backing)
        img = np.zeros((PH, PW, 3), np.uint8); img[:] = (0, 0, 0); img[OY:OY + R * CH, OX:OX + C * CW] = art
        for side in (0, 1):                                                                      # the glow, a sky at a time: none of it crosses into a dark one
            if not st['on'][side]: continue
            reg = img[:, side * half:(side + 1) * half]; q = cv2.resize(reg, (half // 4, PH // 4), interpolation=cv2.INTER_AREA); fl = st['flash'][side]
            glow = cv2.addWeighted(cv2.GaussianBlur(q, (0, 0), 1.6), 0.40 + 0.2 * fl, cv2.GaussianBlur(q, (0, 0), 7), 0.45 + 0.35 * fl, 0)
            reg[:] = cv2.add(reg, cv2.resize(glow, (half, PH), interpolation=cv2.INTER_LINEAR))
        return img

    def egg(self, i, st):
        e = self.e
        return (int(OX + e['x']), int(OY + e['y'] - e['r'] * (1 + 0.52 * height(at(st, 'E', i)))))
