"""`skyline` (campaign nyc_daily): An avenue at night, looked up from the middle of the road: the West Side on the left, the
East Side on the right, a full moon over the far end. A side's windows are lit and its buildings bounce on its part's
hits; the other side is a grey block with every light out. One top-floor window is white and never stops. Nothing here
is a real building, sign or logo: every tower is drawn from a width, a height and a grid of windows."""
import math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, OFF, height, at, shade, confetti

CAMPAIGN = 'nyc_daily'
# the page is the account's meme: a white bar, black Poppins in lower case, the city under it. The colours are its grades
# (teal shadows and warm lights; tail lights and cold glass; the minutes after sunset), dark enough to be read on white.
THEME = dict(font='Poppins-Bold.ttf', wt=None, cap='Poppins-Bold.ttf', cwt=None, bg=(255, 255, 255), ink=(12, 12, 14), dim=(118, 120, 130), rule=(224, 225, 230), case='lower', px=1,
             palettes={'cine': ((236, 122, 16), (0, 152, 168)), 'night': ((226, 44, 60), (38, 104, 232)), 'sunset': ((214, 56, 142), (238, 150, 0))})
# looking uptown, the West Side is on the left and the East Side on the right; the members are buildings, so nobody "dances"
SAYS = dict(open=('west side or east side?', 'yours lights up on its own part.'), left1=('west side, on the left: go.', 'you get the {L}.'), left2=('east side, lights out.', 'not your stop yet.'),
            right1=('west side, go dark.', 'east side, the {R} is yours.'), right2=('that was the local.', 'this one runs express.'), swap2='two beats a side.', swap1='now every beat.',
            count='blackout. nobody moves.', all='the whole avenue. go.', egg=('one window on the {side}', 'never went dark.'), ask=('the city that never sleeps.', 'go back and find who.'))

MOON = (540, 190, 130)                              # the countdown digit is black on this page: it is drawn on the moon
BASE = (704, 742)                                   # where the back row and the front row stand
STRIP = 738                                         # from here down is the pavement, in front of everything
LIFT = 34                                           # pixels a building leaves the ground at the top of a bounce


def _mix(a, b, k):
    return tuple(int(round(x * (1 - k) + y * k)) for x, y in zip(a, b))


class Skin:
    """Two blocks of towers, two rows deep, either side of the road. Each tower is a sprite drawn three times (lights out;
    lit; lit on a hit, with more windows on) and pasted where its bounce puts it."""

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; r = random.Random(seed); self.blds = []
        for side in (0, 1):
            x0, x1 = (8, 462) if side == 0 else (618, 1072)
            for row, (wlo, whi, hlo, hhi) in enumerate(((60, 92, 300, 545), (54, 86, 135, 300))):
                x = x0 + r.randrange(0, 6); k = 0
                while x < x1 - 40:
                    w = min(r.randrange(wlo, whi), x1 - x); h = r.randrange(hlo, hhi)
                    if row == 0 and k % 2 == 1: h = max(hlo, int(h * 0.8))                       # a skyline goes up and down
                    if row == 0 and (x + w > 462 - 96 if side == 0 else x < 618 + 96): h = min(h, 372)      # the towers by the road leave the moon in the sky
                    self.blds.append(dict(side=side, row=row, x=x, w=w, h=h, base=BASE[row], gain=r.uniform(0.62, 0.8) if row == 0 else r.uniform(0.82, 1.0),
                                          lag=r.choice([0, 0, 1, 1, 2]) + (1 if row == 0 else 0), seed=r.randrange(1 << 30), egg=False))
                    x += w + r.randrange(3, 9); k += 1
        want = 1 if egg_side == 'right' else 0; tx = 842 if want else 238
        e = min((b for b in self.blds if b['side'] == want and b['row'] == 1 and b['w'] >= 60), key=lambda b: abs(b['x'] + b['w'] / 2 - tx)); e.update(egg=True, lag=0, gain=1.0, h=max(e['h'], 215)); self.e = e
        for b in self.blds: self.sprite(b)
        self.blds.sort(key=lambda b: (b['row'], b['egg'], b['x']))
        self.bg = [[self.street(side, state) for state in range(3)] for side in (0, 1)]             # [side][lights out, lit, lit on a hit]: sky, moon, road, pavement
        hw = PW // 2; self.nobloom = []
        for side in (0, 1):
            m = np.zeros((PH // 4, hw // 4), np.uint8); cv2.circle(m, ((MOON[0] - side * hw) // 4, MOON[1] // 4), MOON[2] // 4 + 2, 255, -1); self.nobloom.append(m > 0)

    # ---- one tower
    def sprite(self, b):
        r = random.Random(b['seed']); w, h = b['w'], b['h']; top = 46; H = top + h + 70                # 70 px of it stand below the pavement line: a bounce shows no gap
        shape = np.zeros((H, w), np.uint8); shape[top:, :] = 255
        inset = 0
        if h > 240 and r.random() < 0.6:                                                             # a setback crown: the top floors are narrower
            inset = r.randrange(8, 15); ch = r.randrange(34, 80); shape[top:top + ch, :inset] = 0; shape[top:top + ch, w - inset:] = 0
        kind = 'none' if b['egg'] else r.choice(['tank', 'tank', 'mast', 'none', 'box'])
        if kind in ('tank', 'box') and w - 2 * inset < 30: kind = 'none'                                      # too narrow for a tank (2026-12-17: randrange crash)
        if kind == 'tank':                                                                           # a rooftop water tank on legs, with its cone
            cx = r.randrange(inset + 14, w - inset - 13); cv2.rectangle(shape, (cx - 9, top - 26), (cx + 9, top - 8), 255, -1)
            cv2.fillPoly(shape, [np.array([(cx - 11, top - 26), (cx + 11, top - 26), (cx, top - 36)], np.int32)], 255)
            for lx in (cx - 8, cx, cx + 8): cv2.line(shape, (lx, top - 8), (lx, top), 255, 1)
        elif kind == 'mast': cx = w // 2; cv2.line(shape, (cx, top - 40), (cx, top), 255, 2); cv2.rectangle(shape, (cx - 6, top - 10), (cx + 6, top), 255, -1)
        elif kind == 'box': cx = r.randrange(inset + 12, w - inset - 11); cv2.rectangle(shape, (cx - 11, top - 14), (cx + 11, top), 255, -1)
        ww, wh = r.choice([(8, 12), (9, 13), (10, 14), (7, 11)]); gx, gy = r.randrange(6, 10), r.randrange(8, 12); frac = r.uniform(0.42, 0.68)
        ncol = max(1, (w - 2 * inset - 10 + gx) // (ww + gx)); xs0 = (w - (ncol * (ww + gx) - gx)) // 2; wins = []
        for q in range((h - 14) // (wh + gy)):
            y = top + 12 + q * (wh + gy)
            for c in range(ncol):
                x = xs0 + c * (ww + gx)
                if shape[y, x] and shape[y, x + ww - 1]:
                    u = r.random(); wins.append((x, y, 'lit' if u < frac else 'hit' if u < frac + 0.2 else 'out', r.uniform(0.7, 1.0)))
        v = r.randrange(-4, 7); col = self.cols[b['side']]; glass = _mix(col, (255, 244, 216), 0.28)
        if b['egg']:                                                                                 # every light in it is out but one, on the top floor, white
            top_row = [q for q in wins if q[1] == wins[0][1]]; ex, ey = top_row[len(top_row) // 2][:2]; wins = [(x, y, 'out', k) for x, y, _s, k in wins if (x, y) != (ex, ey)]
            b['win'] = (ex, ey, ww, wh)
        b['shape'] = shape; b['top'] = top; b['im'] = []
        for state in range(3):
            face = ((25 + v, 26 + v, 31 + v), _mix((17 + v, 21 + v, 40 + v), col, 0.07), _mix((22 + v, 27 + v, 50 + v), col, 0.13))[state]
            a = np.zeros((H, w, 3), np.uint8); a[:] = face; a[:, :3] = shade(face, 1.35); a[:, w - 2:] = shade(face, 0.7)
            a[top:top + 3] = shade(face, 1.5)
            for x, y, s, k in wins:
                if state == 0: c = shade((54, 56, 66) if s == 'lit' else (36, 37, 44), 0.8 + 0.2 * k)
                elif s == 'out' or (s == 'hit' and state == 1): c = shade(face, 0.62)
                else: c = shade(glass, k * (0.68 if state == 1 else 1.0 if s == 'lit' else 0.92))
                a[y:y + wh, x:x + ww] = c
            if b['egg']:
                ex, ey, _w, _h = b['win']; a[ey - 1:ey + wh + 1, ex - 1:ex + ww + 1] = (255, 255, 255)
            b['im'].append(a)

    # ---- what does not bounce
    def street(self, side, state):
        """(PH, PW / 2, 3): this half of the sky, the moon, the far end of the avenue, the road and the pavement, in one of the three lights."""
        hw = PW // 2; ox = side * hw; col = np.array(self.cols[side], np.float32); r = random.Random(self.seed * 3 + 11)
        yy, xx = np.mgrid[0:PH, 0:hw].astype(np.float32); xx += ox
        g = np.clip(yy / 640.0, 0, 1)[..., None]
        if state == 0: a = np.array((9, 10, 14), np.float32) + g * (np.array((30, 31, 38), np.float32) - (9, 10, 14))
        else:
            a = np.array((7, 11, 30), np.float32) + g * (np.array((34, 40, 82), np.float32) - (7, 11, 30))
            haze = np.exp(-((640 - yy) / (150.0 if state == 1 else 190.0)) ** 2)[..., None] * (yy < 640)[..., None]      # the block's own light on the air behind it
            a = a + haze * col * (0.20 if state == 1 else 0.36)
        for _k in range(70):                                                                         # the same few stars in every light
            sx, sy, sv = r.randrange(PW), r.randrange(0, 330), r.choice([70, 90, 120, 160])
            if ox <= sx < ox + hw: a[sy, sx - ox] = np.maximum(a[sy, sx - ox], sv * (0.55 if state == 0 else 1.0))
        a = np.clip(a, 0, 255).astype(np.uint8)
        mx, my, mr = MOON; moon = np.zeros((PH, hw, 3), np.uint8); cv2.circle(moon, (mx - ox, my), mr, (232, 224, 198), -1, cv2.LINE_AA)
        for cx, cy, cr in ((-42, -30, 30), (36, 28, 40), (52, -52, 16), (-20, 62, 20), (-70, 34, 12)): cv2.circle(moon, (mx - ox + cx, my + cy), cr, (212, 203, 176), -1, cv2.LINE_AA)
        m = np.zeros((PH, hw), np.uint8); cv2.circle(m, (mx - ox, my), mr, 255, -1, cv2.LINE_AA)
        halo = np.exp(-np.clip(np.hypot(xx - mx, yy - my) - mr, 0, None) / 26.0)[..., None] * np.array((60, 58, 52), np.float32) * (0.6 if state == 0 else 1.0)      # its glow is painted once: it does not bloom
        a = np.clip(a + halo, 0, 255); a = (a * (1 - m[..., None] / 255.0) + moon * (m[..., None] / 255.0)).astype(np.uint8)
        far = random.Random(self.seed * 5 + 3); x = 452                                              # the far end of the avenue: small, plain, in every light the same
        while x < 628:
            w = far.randrange(14, 30); h = far.randrange(40, 150); cv2.rectangle(a, (x - ox, 650 - h), (x + w - ox, 660), (13, 15, 24) if state == 0 else (12, 16, 34), -1)
            for _q in range(h // 16):
                wx, wy = x + far.randrange(2, max(3, w - 3)), 650 - far.randrange(4, max(5, h - 2)); cv2.rectangle(a, (wx - ox, wy), (wx + 1 - ox, wy + 2), (60, 62, 70) if state == 0 else (150, 140, 110), -1)
            x += w + far.randrange(0, 4)
        pave = (20, 21, 25) if state == 0 else (16, 18, 30); road = (30, 31, 36) if state == 0 else (27, 30, 44)
        cv2.rectangle(a, (0, 652), (hw, PH), pave, -1)
        cv2.fillPoly(a, [np.array([(528 - ox, 652), (552 - ox, 652), (668 - ox, PH), (412 - ox, PH)], np.int32)], road, cv2.LINE_AA)
        for k in range(7):                                                                           # the dashes down the middle, closer together far away
            z0, z1 = 0.06 + 0.94 * (k / 7.0) ** 2.0, 0.06 + 0.94 * ((k + 0.5) / 7.0) ** 2.0; y0, y1 = 652 + (PH - 652) * z0, 652 + (PH - 652) * z1
            cv2.fillPoly(a, [np.array([(540 - 1 - 4 * z0 - ox, y0), (540 + 1 + 4 * z0 - ox, y0), (540 + 1 + 4 * z1 - ox, y1), (540 - 1 - 4 * z1 - ox, y1)], np.int32)], (86, 86, 90) if state == 0 else (170, 160, 120), cv2.LINE_AA)
        cv2.line(a, (0, STRIP), (hw, STRIP), shade(pave, 1.7), 2)
        lamp = (92, 94, 104) if state == 0 else tuple(int(v) for v in np.clip(col * (0.75 if state == 1 else 1.0) + 40, 0, 255))
        for lx in (range(40, 400, 90) if side == 0 else range(680, 1060, 90)):                       # street lamps: a post and its lamp, the block's colour, out with the block
            cv2.line(a, (lx - ox, STRIP + 2), (lx - ox, STRIP + 46), shade(pave, 2.2), 2); cv2.circle(a, (lx - ox, STRIP + 2), 4, lamp, -1, cv2.LINE_AA)
        return a

    def y_of(self, b, i, st):
        on = st['on'][b['side']] or b['egg']
        return int(round(LIFT * b['gain'] * height(at(st, 'E' if b['egg'] else 'LR'[b['side']], i, b['lag'])))) if on else 0

    def draw(self, i, st):
        hw = PW // 2; img = np.empty((PH, PW, 3), np.uint8); f = [float(st['flash'][0]), float(st['flash'][1])]
        for side in (0, 1):
            half = img[:, side * hw:(side + 1) * hw]
            if not st['on'][side]: half[:] = self.bg[side][0]
            else: cv2.addWeighted(self.bg[side][1], 1 - f[side], self.bg[side][2], f[side], 0, dst=half)
        back = img[STRIP:].copy()                                                                    # the pavement is in front of the towers' feet
        for b in self.blds:
            side = b['side']; y = b['base'] - b['h'] - b['top'] - self.y_of(b, i, st); w = b['w']; sh = b['shape']
            a = b['im'][0] if not st['on'][side] else cv2.addWeighted(b['im'][1], 1 - f[side], b['im'][2], f[side], 0)
            y0 = max(0, y); y1 = min(PH, y + sh.shape[0])
            cv2.copyTo(a[y0 - y:y1 - y], sh[y0 - y:y1 - y], img[y0:y1, b['x']:b['x'] + w])
        img[STRIP:] = back
        for side in (0, 1):                                                                          # halation: what is bright blooms, each half on its own
            half = img[:, side * hw:(side + 1) * hw]
            small = cv2.subtract(cv2.resize(half, (hw // 4, PH // 4), interpolation=cv2.INTER_AREA), (96, 96, 96, 0)); small[self.nobloom[side]] = 0
            cv2.addWeighted(half, 1.0, cv2.resize(cv2.GaussianBlur(small, (0, 0), 4), (hw, PH)), 1.5, 0, dst=half)
        confetti(img, st, self.cols, self.seed)
        return img

    def egg(self, i, st):
        b = self.e; ex, ey, ww, wh = b['win']
        return (int(b['x'] + ex + ww / 2), int(b['base'] - b['h'] - b['top'] - self.y_of(b, i, st) + ey - 6))
