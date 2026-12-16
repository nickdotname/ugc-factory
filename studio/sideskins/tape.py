"""`tape` (campaign cq_producer): A 1970s multitrack room: a reel-to-reel machine above a desk with two channel strips,
DRUMS on the left and BASS on the right. A channel that is heard has its fader up, its ON lamp lit, its VU needle swinging
and its reel turning; a channel that is not is grey: fader down, lamp off, needle at rest, reel still."""
import math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, height, at, shade, confetti

CAMPAIGN = 'cq_producer'
# A 70s studio page: a soft heavy serif title on brown-black, cream ink, console-label captions; palettes from 70s gear.
THEME = dict(font='Fraunces.ttf', wt=900, cap='BarlowCondensed-Medium.ttf', cwt=None, bg=(20, 16, 11), ink=(244, 230, 200), dim=(172, 152, 118), rule=(62, 50, 36), case=None, px=1,
             palettes={'harvest': ((240, 150, 40), (80, 190, 170)), 'avocado': ((206, 204, 70), (236, 110, 60)), 'disco': ((244, 92, 112), (120, 180, 255))})
# Said like an engineer at the desk during a take.
SAYS = dict(open=('Two channels. Pick one.', 'Ride yours when it lights up.'), left1=('Drums channel, up.', 'Only the {L} on tape.'), left2=('Bass fader stays down.', 'Not a flicker.'),
            right1=('Pull the drums down.', 'Bass channel, up.'), right2=('Now we punch in.', 'Faster every pass.'), swap2='Two beats a channel.', swap1='One beat a channel.',
            count='All faders down.', all='EVERYTHING UP.', egg=('One thing on the {side}', 'kept rolling the whole take.'), ask=('Still counting', 'with every fader down?'))


def dim(a):
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32)
    return np.clip(np.dstack([g * 0.42 + 6, g * 0.43 + 7, g * 0.48 + 10]), 0, 255).astype(np.uint8)


def pool(cx, cy, r, col):
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32); k = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r) * 1.5)[..., None]
    return (k * np.array(col, np.float32)).astype(np.uint8)


def sector(c, r0, r1, a0, a1, n=24):
    a = np.radians(np.linspace(a0, a1, n)); out = [(c[0] + r1 * math.cos(t), c[1] + r1 * math.sin(t)) for t in a] + [(c[0] + r0 * math.cos(t), c[1] + r0 * math.sin(t)) for t in a[::-1]]
    return np.array(out, np.int32)


class Skin:
    """The machine: a reel over each channel (it turns while its channel plays, with a lurch on each hit), the heads and
    the tape path between them, still. The desk: two strips, each a backlit VU meter, knobs, an ON lamp, a long fader and
    a strip of masking tape with the part's name. The one who never stops: the tape counter in its half, white digits
    rolling one number on every beat."""
    REEL = ((270, 212), (810, 212)); RR = 150; PACK = (128, 92); DESK = 452

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; self.side_e = 1 if egg_side == 'right' else 0; r = random.Random(seed)
        self.count0 = r.randint(120, 860); self.reel0 = (r.uniform(0, 120), r.uniform(0, 120))
        F = lambda n, s: ImageFont.truetype(os.path.join(REPO, 'fonts', n), s)
        self.f_lab, self.f_small, self.f_tape = F('BarlowCondensed-Medium.ttf', 22), F('BarlowCondensed-Medium.ttf', 18), F('BarlowCondensed-Medium.ttf', 46)
        self.digits = []
        f = F('DejaVuSansMono-Bold.ttf', 34)
        for d in range(10):
            im = Image.new('L', (28, 42), 0); ImageDraw.Draw(im).text((14, 21), str(d), font=f, fill=255, anchor='mm'); self.digits.append(np.asarray(im).astype(np.float32) / 255)
        self.cnt = (70, 376) if self.side_e == 0 else (PW - 70 - 4 * 30, 376)
        self.names = None; self._st = None

    def _build(self, names):
        self.names = names
        on = self._scene(True); off = self._scene(False)
        self.pools = (pool(270, 330, 430, self.cols[0]), pool(810, 330, 430, self.cols[1]))
        self.lit = cv2.add(on, cv2.addWeighted(self.pools[0], 0.26, self.pools[1], 0.26, 0))
        for side in (0, 1): self._reel(off, side, self.reel0[side])
        for side in (0, 1): self._needle(off, side, -50)
        self.dark = dim(off)

    # ---- the still parts, in both states (on: fader up, lamp lit, meter backlit)
    def _scene(self, on):
        img = np.zeros((PH, PW, 3), np.uint8); img[:] = (22, 18, 14)
        # the machine: brushed metal face between walnut cheeks
        r = np.random.RandomState(self.seed); y0, y1 = 14, 432
        tex = (150 + 14 * r.randn(y1 - y0, 1)).clip(110, 190).astype(np.float32) * np.linspace(1.05, 0.82, y1 - y0, dtype=np.float32)[:, None]
        face = np.repeat(np.repeat(tex[:, :, None], PW - 2 * 56, 1), 3, 2) * np.array((1.0, 1.0, 1.04), np.float32)
        img[y0:y1, 56:PW - 56] = face.clip(0, 255).astype(np.uint8)
        for x0 in (22, PW - 56):
            img[y0:y1, x0:x0 + 34] = (92, 52, 28); cv2.rectangle(img, (x0, y0), (x0 + 33, y1 - 1), (60, 32, 16), 2)
            for k in range(5): cv2.line(img, (x0 + 6 + 6 * k, y0 + 4), (x0 + 4 + 6 * k, y1 - 4), (108, 64, 36), 1)
        # heads block and the tape path
        cv2.rectangle(img, (432, 330), (648, 414), (38, 38, 42), -1); cv2.rectangle(img, (432, 330), (648, 414), (20, 20, 22), 2)
        for k, hx in enumerate((480, 540, 600)):
            cv2.rectangle(img, (hx - 20, 352), (hx + 20, 384), (170, 170, 178), -1); cv2.line(img, (hx, 352), (hx, 384), (60, 60, 66), 2)
        for gx in (408, 672): cv2.circle(img, (gx, 368), 16, (196, 196, 204), -1, cv2.LINE_AA); cv2.circle(img, (gx, 368), 5, (60, 60, 66), -1, cv2.LINE_AA)
        tape = (84, 50, 30)
        cv2.line(img, (self.REEL[0][0] + 90, self.REEL[0][1] + 92), (400, 383), tape, 5, cv2.LINE_AA)
        cv2.line(img, (self.REEL[1][0] - 66, self.REEL[1][1] + 66), (680, 383), tape, 5, cv2.LINE_AA)
        cv2.line(img, (400, 384), (680, 384), tape, 5, cv2.LINE_AA)
        # the desk
        cv2.rectangle(img, (0, self.DESK - 8), (PW, PH), (30, 26, 22), -1)
        cv2.rectangle(img, (0, self.DESK - 8), (PW, self.DESK + 4), (96, 54, 30), -1)
        for side in (0, 1): self._strip(img, side, on)
        pil = Image.fromarray(img); d = ImageDraw.Draw(pil)
        for side in (0, 1):
            x0 = side * PW // 2
            for txt, (x, y) in (('GAIN', (80, 724)), ('HI', (170, 724)), ('LO', (260, 724)), ('PAN', (385, 544)), ('SEND', (385, 634)), ('ON', (385, 680))):
                d.text((x0 + x, y), txt, font=self.f_small, fill=(206, 210, 214), anchor='mm')
            for k, db in enumerate(('+10', '0', '-10', '-20', '-30', '-40', '-oo')):
                d.text((x0 + 432, 500 + 44 * k), db, font=self.f_small, fill=(176, 180, 186), anchor='rm')
            mx = x0 + 170; my = 600
            d.text((mx, 590), 'VU', font=self.f_lab, fill=(40, 30, 20) if on else (90, 90, 90), anchor='mm')
            # masking tape with the part's name in marker
            d.polygon([(x0 + 48, 752), (x0 + 296, 746), (x0 + 298, 796), (x0 + 50, 802)], fill=(226, 214, 176))
            d.text((x0 + 172, 774), self.names[side].upper(), font=self.f_tape, fill=(30, 30, 46), anchor='mm')
        cw = 4 * 30 + 12; cx, cy = self.cnt; ox = (PW - 76 - cw + 12) if self.side_e == 0 else 64
        d.rectangle([ox, cy, ox + cw, cy + 48], fill=(54, 54, 58)); d.text((ox + cw / 2, cy + 24), '15 IPS', font=self.f_lab, fill=(200, 200, 204), anchor='mm')
        img = np.asarray(pil).copy()
        cv2.rectangle(img, (cx - 6, cy - 4), (cx + cw - 6, cy + 50), (24, 24, 26), -1)
        return img

    def _strip(self, img, side, on):
        x0 = side * PW // 2; col = self.cols[side]
        cv2.rectangle(img, (x0 + 22, self.DESK + 14), (x0 + 518, PH - 4), (58, 66, 76), -1); cv2.rectangle(img, (x0 + 22, self.DESK + 14), (x0 + 518, PH - 4), (34, 38, 46), 2)
        # the VU meter
        cv2.rectangle(img, (x0 + 36, 470), (x0 + 304, 636), (16, 14, 12), -1)
        cv2.rectangle(img, (x0 + 46, 480), (x0 + 294, 626), (236, 206, 140) if on else (120, 116, 108), -1)
        pv = (x0 + 170, 700)
        for a in range(-50, 51, 10):
            t = math.radians(a - 90); r0 = 150 if a % 20 == 10 else 142
            cv2.line(img, (int(pv[0] + r0 * math.cos(t)), int(pv[1] + r0 * math.sin(t))), (int(pv[0] + 166 * math.cos(t)), int(pv[1] + 166 * math.sin(t))), (190, 40, 30) if a > 20 else (40, 30, 20), 3, cv2.LINE_AA)
        cv2.ellipse(img, pv, (166, 166), -90, -50, 22, (40, 30, 20), 2, cv2.LINE_AA); cv2.ellipse(img, pv, (166, 166), -90, 22, 50, (200, 40, 30), 6, cv2.LINE_AA)
        # knobs
        for (kx, ky), cap in (((80, 690), (200, 60, 48)), ((170, 690), (60, 110, 186)), ((260, 690), (60, 110, 186)), ((385, 510), (220, 220, 214)), ((385, 600), (200, 60, 48))):
            cv2.circle(img, (x0 + kx, ky + 3), 27, (20, 20, 24), -1, cv2.LINE_AA); cv2.circle(img, (x0 + kx, ky), 26, (36, 36, 40), -1, cv2.LINE_AA)
            cv2.circle(img, (x0 + kx, ky), 14, cap, -1, cv2.LINE_AA); cv2.line(img, (x0 + kx, ky), (x0 + kx + 14, ky - 18), (240, 240, 240), 3, cv2.LINE_AA)
        # the ON lamp
        cv2.rectangle(img, (x0 + 350, 698), (x0 + 420, 744), (24, 24, 28), -1)
        cv2.rectangle(img, (x0 + 356, 704), (x0 + 414, 738), tuple(col) if on else (52, 50, 48), -1)
        if on: cv2.rectangle(img, (x0 + 362, 708), (x0 + 380, 716), tuple(int(c + (255 - c) * 0.7) for c in col), -1)
        # the fader: its slot, its scale, its cap (up when on, down when not)
        fx = x0 + 470; cv2.rectangle(img, (fx - 5, 488), (fx + 5, 790), (12, 12, 14), -1)
        for k in range(7): cv2.line(img, (fx - 26, 500 + 44 * k), (fx - 14, 500 + 44 * k), (170, 174, 180), 2)
        fy = 522 if on else 772
        cv2.rectangle(img, (fx - 30, fy - 20 + 4), (fx + 30, fy + 20 + 4), (12, 12, 14), -1)
        cv2.rectangle(img, (fx - 30, fy - 20), (fx + 30, fy + 20), (46, 46, 50), -1); cv2.rectangle(img, (fx - 30, fy - 20), (fx + 30, fy - 12), (90, 90, 96), -1)
        cv2.line(img, (fx - 30, fy), (fx + 30, fy), (250, 250, 250), 3)

    # ---- the parts that move
    def _reel(self, img, side, ang):
        c = self.REEL[side]; R = self.RR; P = self.PACK[side]
        cv2.circle(img, (c[0] + 4, c[1] + 6), R, (60, 60, 64), -1, cv2.LINE_AA)
        cv2.circle(img, c, R, (204, 206, 212), -1, cv2.LINE_AA)
        for k in range(3):
            a0 = ang + 120 * k
            cv2.fillPoly(img, [sector(c, 46, R - 14, a0, a0 + 78)], (30, 28, 28), cv2.LINE_AA)
            cv2.fillPoly(img, [sector(c, 46, P, a0, a0 + 78)], (96, 58, 34), cv2.LINE_AA)
            cv2.ellipse(img, c, (P - 10, P - 10), 0, a0 + 4, a0 + 74, (128, 82, 50), 2, cv2.LINE_AA)
        cv2.circle(img, c, R, (120, 122, 128), 3, cv2.LINE_AA); cv2.circle(img, c, R - 14, (170, 172, 178), 1, cv2.LINE_AA)
        cv2.circle(img, c, 34, (54, 54, 60), -1, cv2.LINE_AA)
        for k in range(3):
            t = math.radians(ang + 60 + 120 * k); cv2.line(img, c, (int(c[0] + 30 * math.cos(t)), int(c[1] + 30 * math.sin(t))), (214, 214, 220), 6, cv2.LINE_AA)
        cv2.circle(img, c, 9, (230, 230, 234), -1, cv2.LINE_AA)

    def _needle(self, img, side, a):
        pv = (side * PW // 2 + 170, 700); t = math.radians(a - 90)
        cv2.line(img, (int(pv[0] + 82 * math.cos(t)), int(pv[1] + 82 * math.sin(t))), (int(pv[0] + 160 * math.cos(t)), int(pv[1] + 160 * math.sin(t))), (20, 16, 14), 3, cv2.LINE_AA)
        x0 = side * PW // 2; cv2.rectangle(img, (x0 + 36, 612), (x0 + 304, 636), (16, 14, 12), -1)
        cv2.ellipse(img, (pv[0], 622), (40, 18), 0, 180, 360, (40, 38, 36), -1, cv2.LINE_AA)

    def _counter(self, img, i, st):
        """Four white wheels; the last rolls one number on every beat (and carries)."""
        if self._st is None:
            a = np.asarray(st['u']['E'], np.float32); prev = np.concatenate([[-1.0], a[:-1]]); self.SE = np.where((a >= 0) & ((prev < 0) | (a < prev)))[0]; self._st = True
        k = int(np.searchsorted(self.SE, i, 'right')); u = at(st, 'E', i)
        roll = 0.0 if not (0.0 <= u <= 1.0) else min(1.0, u * 2.2); roll = 3 * roll * roll - 2 * roll ** 3
        n = self.count0 + max(0, k - 1); n1 = n + 1 if k >= 1 else n
        if k >= 1 and roll >= 1.0: n, roll = n1, 0.0
        cx, cy = self.cnt; s0, s1 = '%04d' % (n % 10000), '%04d' % (n1 % 10000)
        for q in range(4):
            x = cx + q * 30; win = img[cy:cy + 42, x:x + 28].astype(np.float32); win[:] = (8, 8, 9)
            if s0[q] == s1[q] or roll == 0.0: m = self.digits[int(s0[q])]
            else:
                off = int(round(roll * 42)); m = np.zeros((42, 28), np.float32); a, b = self.digits[int(s0[q])], self.digits[int(s1[q])]
                m[:42 - off] = a[off:]; m[42 - off:] = b[:off]
            shadeb = np.concatenate([np.linspace(0.55, 1, 10), np.ones(22), np.linspace(1, 0.55, 10)]).astype(np.float32)[:, None]
            win = win + (m * shadeb)[..., None] * (np.array((246, 246, 246), np.float32) - win)
            img[cy:cy + 42, x:x + 28] = win.astype(np.uint8)
        cv2.rectangle(img, (cx - 2, cy + 20), (cx + 4 * 30 - 2, cy + 21), (60, 60, 60), 1)

    def draw(self, i, st):
        if self.names is None: self._build(tuple(st['names']))
        img = self.lit.copy()
        for side in (0, 1):
            sl = slice(0, PW // 2) if side == 0 else slice(PW // 2, PW)
            if not st['on'][side]: img[:, sl] = self.dark[:, sl]; continue
            fl = float(st['flash'][side]); u = at(st, 'LR'[side], i)
            if fl > 0.02: img[:, sl] = cv2.addWeighted(img[:, sl], 1.0, self.pools[side][:, sl], 0.45 * fl, 0)
            self._reel(img, side, self.reel0[side] + 150 * st['t'] + 26 * height(u))
            hit = (1.0 - u) ** 1.15 if 0.0 <= u <= 1.0 else 0.0
            v = min(1.08, max(0.62 * float(st['level'][side]), 0.95 * hit, 0.8 * fl))
            self._needle(img, side, -50 + 96 * v + 1.5 * math.sin(i * 1.7))
            if fl > 0.05:
                x0 = side * PW // 2; cv2.rectangle(img, (x0 + 356, 704), (x0 + 414, 738), tuple(int(c + (255 - c) * 0.5 * fl) for c in self.cols[side]), -1)
        self._counter(img, i, st)
        confetti(img, st, self.cols, self.seed)
        return img

    def egg(self, i, st):
        return (self.cnt[0] + 60, self.cnt[1])
