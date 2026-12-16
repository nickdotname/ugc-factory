"""`looper` (campaign cq_band): Pedals on a rug, seen from above and cabled up: a beat pedal on the left for the drums, an
octave pedal on the right for the bass. A pedal whose part is heard lights its LEDs, swings its VU needle and sends a
glow down its cables; the player's sneaker stomps it on the hits and a friend sat on the rug nods and claps along. A
pedal not heard is switched off and everyone by it is still. The one who never stops: the looper's record light."""
import math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, height, at, shade, confetti
from sideskins.rehearsal import Look, topdown, push, smooth, _v, unit, P

CAMPAIGN = 'cq_band'
# A living-room jam: a round sans in lower case like hand-labelled tape on a pedalboard, plum-black paper; the palettes
# are the pedals' paint (the beat pedal's, the octave pedal's).
THEME = dict(font='Poppins-Bold.ttf', wt=None, cap='Figtree.ttf', cwt=600, bg=(20, 11, 16), ink=(248, 236, 228), dim=(168, 140, 146), rule=(60, 36, 46), case='lower', px=1,
             palettes={'fuzz': ((255, 122, 44), (80, 220, 200)), 'velvet': ((236, 72, 120), (160, 140, 255)), 'brass': ((250, 200, 80), (110, 210, 120))})
# Said the way you call it with your feet on the board.
SAYS = dict(open=('Two pedals. Two parts.', 'Each plays when it glows.'), left1=('Stomp the beat pedal.', 'Only the {L} now.'), left2=('Bass pedal stays off.', 'Feet still.'),
            right1=('Beat pedal off.', 'Bass pedal, your {R}.'), right2=('Now switch with your feet.', 'Faster each time.'), swap2='Switch every two beats.', swap1='Every beat. Stomp.',
            count='Cut everything.', all='ALL PEDALS ON.', egg=('The loop light on the {side}', 'never stopped recording.'), ask=('Still going in the silence?', 'Look again.'))

HW = PW // 2
CHROME = (190, 192, 198); JACK = (120, 122, 128); FACE = (236, 226, 200)


def _starts(a):
    a = np.asarray(a, np.float32); prev = np.concatenate([[-1.0], a[:-1]])
    return np.where((a >= 0) & ((prev < 0) | (a < prev)))[0]


class Clock:
    """The song's time read once from the hop phases: the beat position of every frame, and each side's hits (frame starts)."""
    def __init__(self): self.key = None

    def need(self, st):
        E = st['u']['E']
        if self.key is E: return
        self.key = E; n = len(E); b = _starts(E); f = np.arange(n, dtype=np.float64)
        if len(b) >= 2:
            pos = np.interp(f, b, np.arange(len(b))); g0, g1 = float(b[1] - b[0]), float(b[-1] - b[-2])
            pos = np.where(f < b[0], (f - b[0]) / g0, np.where(f > b[-1], len(b) - 1 + (f - b[-1]) / g1, pos))
        else: pos = f / 15.0
        self.pos = pos; self.hits = {k: _starts(st['u'][k]) for k in ('L', 'R')}

    def beat(self, i):
        return float(self.pos[min(max(i, 0), len(self.pos) - 1)])

    def hit(self, key, i):
        return int(np.searchsorted(self.hits[key], i, 'right')) - 1


def bez(P, n=40):
    P = np.array(P, np.float32); t = np.linspace(0, 1, n, dtype=np.float32)[:, None]
    return (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t ** 2 * P[2] + t ** 3 * P[3]


def rbox(d, x0, y0, x1, y1, r, col):
    cv2.rectangle(d, (x0 + r, y0), (x1 - r, y1), col, -1); cv2.rectangle(d, (x0, y0 + r), (x1, y1 - r), col, -1)
    for x, y in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)): cv2.circle(d, (x, y), r, col, -1, cv2.LINE_AA)


class Skin:
    """Pedals on a rug from above, cabled in a chain. Left: the beat pedal (a VU meter, eight step buttons, three knobs, a
    footswitch) and a small drive; on each of the drums' hits a step button and the LEDs light, the needle kicks and a
    glow runs out of it down the cables. Right: the octave pedal and a small sub; on each bass note the same, slower,
    the knobs turned. A board whose part is not heard is switched off, grey and still. The looper at the foot of the egg's
    side: its ring's record light, white, runs once round every bar, a quarter a beat, through everything."""

    def __init__(self, seed, cols, egg_side):
        self.cols = [tuple(int(c) for c in col) for col in cols]; self.seed = seed; self.eside = 1 if egg_side == 'right' else 0
        F = lambda n, s: ImageFont.truetype(os.path.join(REPO, 'fonts', n), s); self.f_lab = F('Poppins-Bold.ttf', 22); self.f_sm = F('Figtree.ttf', 15)
        # each half's pedals in its own pixels: big (with VU), small, foot (the looper on the egg's side)
        self.big = [(48, 104, 318, 468), (222, 104, 492, 468)]; self.small = [(352, 160, 494, 420), (46, 160, 188, 420)]; self.foot = [(110, 520, 430, 794), (110, 520, 430, 794)]
        self.ring = [(270, 626), (270, 626)]
        self.paths = []                                                                # the cables a glow runs down: big -> small -> foot -> off the edge
        for s in (0, 1):
            b, sm, ft = self.big[s], self.small[s], self.foot[s]
            if s == 0: c1 = bez([(b[2], 200), (b[2] + 30, 190), (sm[0] - 30, 220), (sm[0], 230)]); c2 = bez([(sm[0] + 70, sm[3]), (sm[0] + 70, sm[3] + 70), (ft[2] + 30, ft[1] - 10), (ft[2] - 40, ft[1])])
            else: c1 = bez([(b[0], 200), (b[0] - 30, 190), (sm[2] + 30, 220), (sm[2], 230)]); c2 = bez([(sm[0] + 70, sm[3]), (sm[0] + 70, sm[3] + 70), (ft[0] - 30, ft[1] - 10), (ft[0] + 40, ft[1])])
            c3 = bez([(ft[0], 690), (ft[0] - 60, 700), (40 if s == 0 else 500, 760), (20 if s == 0 else 520, PH + 10)])
            self.paths.append(np.concatenate([c1, c2, c3]))
        self.inlet = [bez([(183, -10), (190, 40), (160, 60), (183, 104)]), bez([(357, -10), (350, 40), (380, 60), (357, 104)])]
        r = random.Random(seed * 13 + 1); self.shoe = r.choice([((214, 70, 60), (236, 232, 222)), ((60, 70, 140), (230, 226, 214)), ((40, 40, 44), (226, 226, 220))])
        self.jeans = r.choice([(54, 74, 112), (44, 48, 60), (92, 80, 64)]); self.friends = (Look(r, phones=False), Look(r))
        self.clock = Clock(); rug = self._rug(); self.static = [self._board(rug[:, s * HW:(s + 1) * HW].copy(), s) for s in (0, 1)]; self.off = [None, None]
        y = np.arange(PH, dtype=np.float32)[:, None]; x = np.arange(HW, dtype=np.float32)[None, :]
        m = 0.36 + 0.75 * np.exp(-((x - HW / 2) ** 2 + (y - 360) ** 2) / (2 * 330.0 ** 2))
        self.light = (np.clip(m, 0, 1) * 255).astype(np.uint8)[:, :, None].repeat(3, 2)
        self.tint = [(m[:, :, None] * np.array(c, np.float32) * 0.14).astype(np.uint8) for c in self.cols]

    def _rug(self):
        """One rug under both boards: a navy border of ivory diamonds, a madder field with a lattice and a medallion."""
        d = np.zeros((PH, PW, 3), np.uint8); d[:] = (40, 26, 30)
        FIELD, BORD, IVORY, GOLD, INK = (132, 40, 44), (34, 42, 78), (214, 196, 160), (198, 142, 62), (60, 20, 26)
        rbox(d, 12, 12, PW - 12, PH - 12, 10, BORD); cv2.rectangle(d, (60, 60), (PW - 60, PH - 60), FIELD, -1)
        for x in range(36, PW, 48):
            for y in (36, PH - 36): cv2.fillPoly(d, [np.array([(x, y - 14), (x + 14, y), (x, y + 14), (x - 14, y)], np.int32)], IVORY, cv2.LINE_AA)
        for y in range(84, PH - 36, 48):
            for x in (36, PW - 36): cv2.fillPoly(d, [np.array([(x, y - 14), (x + 14, y), (x, y + 14), (x - 14, y)], np.int32)], IVORY, cv2.LINE_AA)
        for x in range(60, PW - 59, 90):                                               # the field's lattice
            for y in range(60, PH - 59, 90):
                cv2.fillPoly(d, [np.array([(x, y - 16), (x + 16, y), (x, y + 16), (x - 16, y)], np.int32)], INK, cv2.LINE_AA)
                cv2.circle(d, (x, y), 5, GOLD, -1, cv2.LINE_AA)
        for k in range(6):
            rr = 300 - k * 46; cv2.fillPoly(d, [np.array([(PW // 2, PH // 2 - rr), (PW // 2 + int(rr * 1.4), PH // 2), (PW // 2, PH // 2 + rr), (PW // 2 - int(rr * 1.4), PH // 2)], np.int32)],
                                            (INK, shade(GOLD, 0.8), FIELD, BORD, shade(IVORY, 0.7), FIELD)[k], cv2.LINE_AA)
        for k in (4, 8): cv2.rectangle(d, (60 - k * 2, 60 - k * 2), (PW - 60 + k * 2, PH - 60 + k * 2), GOLD, 2)
        return cv2.convertScaleAbs(d, alpha=0.62)                                       # worn and in shadow: the pedals are what is lit

    def _pedal(self, d, box, col, name):
        x0, y0, x1, y1 = box; sh = d.copy(); rbox(sh, x0 + 8, y0 + 10, x1 + 8, y1 + 10, 16, (10, 6, 8)); d[:] = cv2.addWeighted(sh, 0.65, d, 0.35, 0)
        rbox(d, x0, y0, x1, y1, 16, shade(col, 0.55)); rbox(d, x0 + 3, y0 + 3, x1 - 3, y1 - 6, 14, col)
        cv2.line(d, (x0 + 16, y0 + 5), (x1 - 16, y0 + 5), shade(col, 1.25), 2, cv2.LINE_AA)
        for y in (y0 + 40, y1 - 40):
            for x in (x0 - 6, x1 + 6): cv2.rectangle(d, (min(x, x + 1) - 6, y - 9), (x + 6, y + 9), JACK, -1)
        fx, fy = (x0 + x1) // 2, y1 - 52; cv2.circle(d, (fx, fy), 30, shade(CHROME, 0.6), -1, cv2.LINE_AA); cv2.circle(d, (fx, fy), 25, CHROME, -1, cv2.LINE_AA)
        cv2.circle(d, (fx - 7, fy - 7), 9, (232, 234, 240), -1, cv2.LINE_AA)
        return name

    def _board(self, d, s):
        c = self.cols[s]; paint = [shade(c, 0.78), (52, 52, 58)]
        for path in (self.paths[s], self.inlet[s]):                                    # the cables, under the pedals
            cv2.polylines(d, [path.astype(np.int32)], False, (8, 8, 10), 11, cv2.LINE_AA); cv2.polylines(d, [path.astype(np.int32)], False, (34, 34, 38), 7, cv2.LINE_AA)
        self._pedal(d, self.big[s], paint[0], ''); self._pedal(d, self.small[s], (60, 60, 66) if s == 0 else shade(c, 0.5), '')
        ft = self.foot[s]; self._pedal(d, ft, (44, 44, 48) if s == self.eside else shade(c, 0.42), '')
        x0, y0, x1, y1 = self.big[s]; cv2.rectangle(d, (x0 + 24, y0 + 22), (x1 - 24, y0 + 132), (20, 18, 18), -1); cv2.rectangle(d, (x0 + 28, y0 + 26), (x1 - 28, y0 + 128), FACE, -1)
        vx, vy = (x0 + x1) // 2, y0 + 150                                              # the VU's scale
        for k in range(11):
            a = math.radians(-90 - 50 + 10 * k); r0, r1 = 92, 104 if k % 5 == 0 else 99
            cv2.line(d, (int(vx + r0 * math.cos(a)), int(vy + r0 * math.sin(a))), (int(vx + r1 * math.cos(a)), int(vy + r1 * math.sin(a))), (200, 40, 40) if k > 7 else (40, 36, 34), 2, cv2.LINE_AA)
        cv2.ellipse(d, (vx, vy), (96, 96), 0, -140, -40, (40, 36, 34), 1, cv2.LINE_AA)
        if s == 0:                                                                     # the beat pedal's eight step buttons
            for k in range(8): bx, by = x0 + 34 + (k % 4) * 54, y0 + 160 + (k // 4) * 44; cv2.rectangle(d, (bx, by), (bx + 40, by + 32), (28, 28, 32), -1)
        else:
            for k in range(3): cv2.circle(d, (x0 + 70 + 66 * k, y0 + 200), 26, (24, 24, 28), -1, cv2.LINE_AA)
        for k in range(2):
            sx0, sy0, sx1, sy1 = self.small[s]; cv2.circle(d, ((sx0 + sx1) // 2 + (k * 2 - 1) * 32, sy0 + 60), 20, (24, 24, 28), -1, cv2.LINE_AA)
        if s == self.eside:
            rx, ry = self.ring[s]; cv2.circle(d, (rx, ry), 74, (18, 18, 20), -1, cv2.LINE_AA); cv2.circle(d, (rx, ry), 50, (44, 44, 48), -1, cv2.LINE_AA)
            for k in range(16):
                a = 2 * math.pi * k / 16 - math.pi / 2; cv2.circle(d, (int(rx + 62 * math.cos(a)), int(ry + 62 * math.sin(a))), 6, (64, 64, 70), -1, cv2.LINE_AA)
        else:
            rx, ry = self.ring[s]; cv2.circle(d, (rx, ry - 6), 46, (30, 30, 34), -1, cv2.LINE_AA)
        im = Image.fromarray(d); dr = ImageDraw.Draw(im)
        bx0, by0, bx1, by1 = self.big[s]; sx0, sy0, sx1, sy1 = self.small[s]; fx0, fy0, fx1, fy1 = self.foot[s]
        for (txt, x, y, col, f) in (('beat' if s == 0 else 'octave', (bx0 + bx1) / 2, by1 - 124, (24, 20, 20), self.f_lab), ('drive' if s == 0 else 'sub', (sx0 + sx1) / 2, sy0 + 100, (226, 222, 214), self.f_lab),
                                    ('loop' if s == self.eside else 'room', fx0 + 52, fy0 + 14, (226, 222, 214), self.f_lab)):
            dr.text((x - dr.textlength(txt, font=f) / 2, y), txt, font=f, fill=col)
        if s == self.eside: dr.text((fx1 - 62, fy0 + 20), 'rec', font=self.f_sm, fill=(170, 170, 176))
        return np.asarray(im).copy()

    # ---- what moves
    def _live(self, d, s, i, st, live):
        c = self.cols[s]; key = 'LR'[s]; k = self.clock.hit(key, i) if live else -1; u = at(st, key, i) if live else -1.0
        hit = (1 - u) if (k >= 0 and 0 <= u <= 1) else 0.0; lv = float(st['level'][s]) if live else 0.0
        glow = np.zeros((PH // 4, HW // 4, 3), np.uint8)
        x0, y0, x1, y1 = self.big[s]; vx, vy = (x0 + x1) // 2, y0 + 150
        v = min(1.0, 0.15 + 0.5 * lv + 0.45 * hit) if live else 0.0; a = math.radians(-140 + 100 * v)  # the needle
        cv2.line(d, (vx, vy), (int(vx + 102 * math.cos(a)), int(vy + 102 * math.sin(a))), (30, 24, 22), 3, cv2.LINE_AA)
        cv2.circle(d, (vx, y0 + 128), 10, (30, 28, 28), -1)
        ledc = shade(c, 1.4) if live else (70, 70, 72)                                  # the on LEDs
        for (lx, ly) in ((x1 - 30, y0 + 360), (sum(self.small[s][::2]) // 2, self.small[s][1] + 150)):
            cv2.circle(d, (lx, ly), 9, (20, 20, 22), -1, cv2.LINE_AA); cv2.circle(d, (lx, ly), 6, ledc, -1, cv2.LINE_AA)
            if live: cv2.circle(glow, (lx // 4, ly // 4), 4, shade(c, 0.6 + 0.4 * hit), -1)
        if s == 0:
            for q in range(8):
                bx, by = x0 + 34 + (q % 4) * 54, y0 + 160 + (q // 4) * 44; on = live and hit > 0 and q == k % 8
                cv2.rectangle(d, (bx + 3, by + 3), (bx + 37, by + 29), shade(c, 0.8 + 0.5 * hit) if on else ((90, 88, 92) if not live else shade(c, 0.35)), -1)
                if on: cv2.rectangle(glow, (bx // 4, by // 4), ((bx + 40) // 4, (by + 32) // 4), c, -1)
        else:
            for q in range(3):
                ax, ay = x0 + 70 + 66 * q, y0 + 200; t = (0.3, 0.55, 0.4)[q] + ((0.35 * hit, 0.2 * lv, 0.25 * hit)[q] if live else 0)
                aa = math.radians(135 + 270 * t); cv2.circle(d, (ax, ay), 20, (54, 54, 58), -1, cv2.LINE_AA)
                cv2.line(d, (ax, ay), (int(ax + 17 * math.cos(aa)), int(ay + 17 * math.sin(aa))), (240, 240, 240), 4, cv2.LINE_AA)
        for q in range(2):
            sx0, sy0, sx1, _ = self.small[s]; ax, ay = (sx0 + sx1) // 2 + (q * 2 - 1) * 32, sy0 + 60; aa = math.radians(135 + 270 * (0.45 + (0.2 * hit if live and q else 0)))
            cv2.circle(d, (ax, ay), 15, (54, 54, 58), -1, cv2.LINE_AA); cv2.line(d, (ax, ay), (int(ax + 13 * math.cos(aa)), int(ay + 13 * math.sin(aa))), (240, 240, 240), 3, cv2.LINE_AA)
        if s != self.eside:                                                             # the room pedal's knob
            rx, ry = self.ring[s]; aa = math.radians(135 + 270 * (0.4 + (0.3 * lv if live else 0)))
            cv2.circle(d, (rx, ry - 6), 38, (60, 58, 56), -1, cv2.LINE_AA); cv2.line(d, (rx, ry - 6), (int(rx + 34 * math.cos(aa)), int(ry - 6 + 34 * math.sin(aa))), (240, 240, 240), 5, cv2.LINE_AA)
        if live and hit > 0:                                                            # the glow down the cables
            path = self.paths[s]; n = len(path)
            for q in range(8):
                p = (1 - hit) - 0.035 * q
                if p < 0: continue
                x, y = path[min(n - 1, int(p * (n - 1)))]; w = 1 - q / 8
                cv2.circle(d, (int(x), int(y)), int(4 + 4 * w), shade(c, 0.7 + 0.6 * w), -1, cv2.LINE_AA); cv2.circle(glow, (int(x) // 4, int(y) // 4), 4, shade(c, w), -1)
            if hit > 0.6: cv2.polylines(d, [self.inlet[s].astype(np.int32)], False, shade(c, 0.9), 3, cv2.LINE_AA)
        h = height(at(st, key, i, 1)) if live else 0.0
        cup = (424, 120) if s == 0 else (116, 120)                                       # a glass of water on the rug
        cv2.circle(d, (cup[0] + 4, cup[1] + 6), 20, (14, 10, 12), -1, cv2.LINE_AA); cv2.circle(d, cup, 20, (170, 182, 196), -1, cv2.LINE_AA)
        cv2.circle(d, cup, 16, (96, 130, 160), -1, cv2.LINE_AA)
        if hit > 0:
            for q in (0.0, 0.45):
                p = min(1.0, (1 - hit) + q); cv2.circle(d, cup, int(3 + 12 * p), (214, 232, 244), 1, cv2.LINE_AA)
        fx = (54, 0) if s == 0 else (486, 0); ang = 1.15 if s == 0 else 1.99            # a friend on the rug, by the board
        f = _v((math.cos(ang), math.sin(ang))); n = _v((-f[1], f[0])); c0 = _v((fx[0], 54)); gap = 22 - 15 * hit if live else 24
        topdown(d, self.friends[s], c0, ang, 26, hands=(c0 + f * 50 + n * gap, c0 + f * 58 - n * gap), nod=h)
        self._foot(d, s, live, u, k)
        return glow

    def _foot(self, d, s, live, u, k):
        """The player's sneaker on the small pedal: down on the switch on a hit, lifting off until the next."""
        sw = _v(((self.small[s][0] + self.small[s][2]) // 2, self.small[s][3] - 52)); base = _v((548, PH + 30) if s == 0 else (-8, PH + 30))
        lift = 0.0 if not live or k < 0 else (1.0 if not (0 <= u <= 1) else smooth(u * 1.6))
        if not live: lift = 0.35
        v = unit(sw - base); toe = sw + v * 34 - _v((0, 40 * lift)) + v * (-10 * lift); sc = 1.0 + 0.16 * lift
        heel = toe - v * 92 * sc; nn = _v((-v[1], v[0]))
        off = _v((8, 10)) * (1 + 2.5 * lift)
        cv2.line(d, P(base + off), P(heel + off), (12, 8, 10), int(56 * sc), cv2.LINE_AA)
        cv2.ellipse(d, P((toe + heel) / 2 + off), (int(52 * sc), int(22 * sc)), math.degrees(math.atan2(v[1], v[0])), 0, 360, (12, 8, 10), -1, cv2.LINE_AA)
        cv2.line(d, P(base), P(heel + v * 6), shade(self.jeans, 0.8), int(58 * sc), cv2.LINE_AA)
        cv2.line(d, P(base), P(heel + v * 6), self.jeans, int(46 * sc), cv2.LINE_AA)
        body, trim = self.shoe; a = math.degrees(math.atan2(v[1], v[0]))
        cv2.ellipse(d, P((toe + heel) / 2), (int(54 * sc), int(24 * sc)), a, 0, 360, trim, -1, cv2.LINE_AA)
        cv2.ellipse(d, P((toe + heel) / 2 - v * 4), (int(46 * sc), int(19 * sc)), a, 0, 360, body, -1, cv2.LINE_AA)
        cv2.ellipse(d, P(toe - v * 14), (int(16 * sc), int(17 * sc)), a, 0, 360, trim, -1, cv2.LINE_AA)
        for q in range(4):
            m = heel + v * (40 + 10 * q) * sc; cv2.line(d, P(m + nn * 9 * sc), P(m - nn * 9 * sc), trim, 2, cv2.LINE_AA)

    def side(self, s, i, st):
        if not st['on'][s]:
            if self.off[s] is None:
                d = self.static[s].copy(); self._live(d, s, i, st, False)
                g = cv2.cvtColor(d, cv2.COLOR_RGB2GRAY); g = cv2.convertScaleAbs(g, alpha=0.4, beta=6)
                self.off[s] = np.dstack([g, g, cv2.add(g, 4)])
            return self.off[s]
        d = self.static[s].copy(); glow = self._live(d, s, i, st, True); fl = float(st['flash'][s])
        d = cv2.multiply(d, self.light, scale=1 / 255.0); d = cv2.add(d, cv2.convertScaleAbs(self.tint[s], alpha=0.7 + 1.2 * fl))
        g = cv2.resize(cv2.GaussianBlur(glow, (0, 0), 3), (HW, PH)); d = cv2.add(d, cv2.convertScaleAbs(g, alpha=1.1))
        return push(d, 0.02 * fl, (HW // 2, 420))

    def head(self, i):
        """The record light: a quarter of the ring a beat, from the top, clockwise."""
        a = 2 * math.pi * (self.clock.beat(i) % 4) / 4 - math.pi / 2; rx, ry = self.ring[self.eside]; rx += HW * self.eside
        return a, rx, ry

    def draw(self, i, st):
        self.clock.need(st); img = np.empty((PH, PW, 3), np.uint8)
        img[:, :HW] = self.side(0, i, st); img[:, HW:] = self.side(1, i, st)
        a, rx, ry = self.head(i); e = height(at(st, 'E', i))
        for q in range(6):                                                              # its tail, then its head
            aa = a - q * 0.16; w = 1 - q / 6
            cv2.circle(img, (int(rx + 62 * math.cos(aa)), int(ry + 62 * math.sin(aa))), max(2, int(7 * w)), shade((255, 255, 255), 0.45 + 0.55 * w), -1, cv2.LINE_AA)
        cv2.circle(img, (int(rx + 62 * math.cos(a)), int(ry + 62 * math.sin(a))), 9, (255, 255, 255), -1, cv2.LINE_AA)
        cv2.circle(img, (rx, ry), int(12 + 6 * e), (255, 255, 255), -1, cv2.LINE_AA)
        confetti(img, st, self.cols, self.seed)
        return img

    def egg(self, i, st):
        self.clock.need(st); a, rx, ry = self.head(i); return (int(rx + 62 * math.cos(a)), int(ry + 62 * math.sin(a)) - 10)
