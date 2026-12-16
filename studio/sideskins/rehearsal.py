"""`rehearsal` (campaign cq_band): The band's rehearsal room seen from the front, one bulb a half: a drum kit on the left, a
bass on its stand and an amp on the right. A half whose part is heard has its light on and its gear moves; the other is
the room with the light off. The one who never stops: a metronome on a stool."""
import math, os, random
import numpy as np
import cv2
from sideskins import PW, PH, REPO, height, at, shade, confetti

CAMPAIGN = 'cq_band'
# The band's own page: warm, a room at night. A serif title like a gig poster, condensed captions; the palettes are
# coloured light gels on a warm bulb (the drums' gel, the bass's gel).
THEME = dict(font='Fraunces.ttf', wt=900, cap='BarlowCondensed-Medium.ttf', cwt=None, bg=(20, 15, 12), ink=(246, 234, 214), dim=(160, 140, 118), rule=(58, 46, 38), case=None, px=1,
             palettes={'tungsten': ((255, 168, 72), (96, 196, 255)), 'gels': ((255, 84, 96), (130, 130, 255)), 'moss': ((236, 210, 90), (110, 220, 170))})
# Said the way a band leader calls it in the room.
SAYS = dict(open=('Full band. Play when lit.', 'Your light on, you play.'), left1=('Drummer, you are up.', 'Just the {L}.'), left2=('Bass, hands off.', 'Let the kit breathe.'),
            right1=('Drummer, sticks down.', 'Bass, take it.'), right2=('Good. Now trade.', 'Listen for your cue.'), swap2='Two beats each.', swap1='One beat each. Stay tight.',
            count='Everybody drop out.', all='FULL BAND.', egg=('The metronome on the {side}', 'never stopped ticking.'), ask=('Did it skip a beat', 'when the room went dark?'))

HW = PW // 2
CREAM = (232, 222, 200); CHROME = (176, 178, 184); BRASS = (214, 170, 82); BLACK = (24, 22, 24)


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
        """Number of the hit of side `key` that is sounding at frame i (-1: none yet)."""
        return int(np.searchsorted(self.hits[key], i, 'right')) - 1


def cyl(d, x0, x1, top, h, shell, head):
    """A drum seen from the front, a little above: its shell, hoops and the head on top."""
    w = x1 - x0; cx = (x0 + x1) // 2; eh = max(6, int(w * 0.16))
    cv2.ellipse(d, (cx, top + h), (w // 2, eh), 0, 0, 180, shade(shell, 0.55), -1, cv2.LINE_AA)
    cv2.rectangle(d, (x0, top), (x1, top + h), shell, -1)
    for k, kk in ((0.0, 0.7), (0.12, 0.82), (0.78, 1.18), (0.9, 0.8)):            # the shell's light: dark edges, a shine
        xa = int(x0 + k * w); xb = int(x0 + (k + 0.1) * w); cv2.rectangle(d, (xa, top), (xb, top + h), shade(shell, kk), -1)
    for y in (top + 4, top + h - 4): cv2.line(d, (x0, y), (x1, y), CHROME, 3, cv2.LINE_AA)
    for k in range(1, 6):                                                          # tension rods
        x = int(x0 + k * w / 6); cv2.line(d, (x, top + 4), (x, top + h - 4), shade(CHROME, 0.8), 2, cv2.LINE_AA)
    cv2.ellipse(d, (cx, top), (w // 2, eh), 0, 0, 360, CHROME, -1, cv2.LINE_AA)
    cv2.ellipse(d, (cx, top), (w // 2 - 4, eh - 3), 0, 0, 360, head, -1, cv2.LINE_AA)


def stand(d, x, y0, y1, spread=34):
    cv2.line(d, (x, y0), (x, y1 - 30), CHROME, 4, cv2.LINE_AA)
    for dx in (-spread, 0, spread): cv2.line(d, (x, y1 - 30), (x + dx, y1), shade(CHROME, 0.8), 3, cv2.LINE_AA)


class Skin:
    """The rehearsal room from the front, one bulb a half. Left: a drum kit; its kick head ripples and the pedal goes
    down, the snare and toms flash, the hi-hat closes and the cymbals wobble on the drums' hits. Right: a bass on its
    stand and an amp; the string being played shakes with a dot at its fret, the speaker cones push and the air rings.
    A half that is not heard is the room with the light off: grey, at rest, still. A metronome on a stool, white, swings
    on every beat through all of it."""
    FLOOR = 585

    def __init__(self, seed, cols, egg_side):
        self.cols = [tuple(int(c) for c in col) for col in cols]; self.seed = seed; self.eside = 1 if egg_side == 'right' else 0
        r = random.Random(seed * 7 + 3)
        self.kit = [r.choice(['kick', 'kick', 'snare', 'tom']) for _ in range(8)]; self.kit[0] = 'kick'; self.kit[2] = 'snare'; self.kit[6] = 'snare'
        self.strings = [r.choice([0, 0, 1, 1, 2, 3]) for _ in range(8)]; self.frets = [r.choice([3, 5, 5, 7, 2, 0]) for _ in range(8)]
        self.mx = 474 if self.eside == 0 else HW + 66; self.my = 690 if self.eside == 0 else 640     # the metronome's pivot
        self.clock = Clock(); self.static = [self._room(s) for s in (0, 1)]
        y = np.arange(PH, dtype=np.float32)[:, None]; x = np.arange(HW, dtype=np.float32)[None, :]
        m = 0.30 + 0.8 * np.exp(-((x - HW / 2) ** 2) / (2 * 230.0 ** 2) - ((y - 330) ** 2) / (2 * 420.0 ** 2))
        self.light = (np.clip(m, 0, 1) * 255).astype(np.uint8)[:, :, None].repeat(3, 2)
        self.tint = [(m[:, :, None] * np.array(c, np.float32) * 0.2).astype(np.uint8) for c in self.cols]
        self.off = [None, None]

    # ---- the room, drawn once a half (in the half's own pixels)
    def _room(self, side):
        d = np.zeros((PH, HW, 3), np.uint8); d[:] = (44, 38, 36); F = self.FLOOR
        for px0 in ((34, 214) if side == 0 else (40, 220)):                            # wedge foam on the wall
            for gy in range(5):
                for gx in range(4):
                    x0 = px0 + gx * 44; y0 = 70 + gy * 44
                    cv2.rectangle(d, (x0, y0), (x0 + 42, y0 + 42), (62, 56, 58), -1)
                    pts = np.array([(x0, y0), (x0 + 42, y0), (x0, y0 + 42)] if (gx + gy) % 2 else [(x0 + 42, y0), (x0 + 42, y0 + 42), (x0, y0 + 42)], np.int32)
                    cv2.fillPoly(d, [pts], (46, 42, 46), cv2.LINE_AA)
        if side == 1:                                                                  # a blank set list taped to the wall
            cv2.rectangle(d, (330, 90), (420, 210), (196, 190, 176), -1); [cv2.line(d, (342, y), (342 + (60 if k % 3 else 44), y), (120, 116, 110), 3) for k, y in enumerate(range(108, 200, 14))]
            cv2.rectangle(d, (366, 84), (384, 96), (220, 210, 150), -1)
        d[F:] = (66, 48, 38)
        for k, y in enumerate(range(F, PH, 34)):
            cv2.line(d, (0, y), (HW, y), (46, 34, 28), 2)
            for x in range((k * 97) % 160, HW, 160): cv2.line(d, (x, y), (x, y + 34), (52, 38, 30), 2)
        cv2.rectangle(d, (0, F - 8), (HW, F), (30, 26, 26), -1)
        cv2.line(d, (HW // 2, 0), (HW // 2, 26), (30, 30, 30), 3)                     # the bulb's cord
        if side == 0: self._kit_static(d)
        else: self._bass_static(d)
        if side == self.eside:                                                         # the metronome's stool
            x, y = self.mx - (0 if side == 0 else HW), self.my
            cv2.rectangle(d, (x - 52, y + 6), (x + 52, y + 20), (96, 62, 40), -1, cv2.LINE_AA)
            for dx in (-44, 44): cv2.line(d, (x + dx, y + 20), (x + int(dx * 1.15), PH - 6), (80, 52, 34), 7, cv2.LINE_AA)
            cv2.line(d, (x - 46, y + 80), (x + 46, y + 80), (80, 52, 34), 4)
        return d

    def _kit_static(self, d):
        c = self.cols[0]
        cv2.fillPoly(d, [np.array([(10, 640), (530, 640), (540, 810), (0, 810)], np.int32)], (98, 34, 38), cv2.LINE_AA)
        cv2.polylines(d, [np.array([(26, 652), (514, 652), (522, 798), (18, 798)], np.int32)], True, (150, 112, 62), 3, cv2.LINE_AA)
        stand(d, 140, 230, 745, 40); stand(d, 438, 260, 745, 40); stand(d, 84, 330, 748, 30)       # crash, ride, hi-hat
        stand(d, 88, 560, 748, 30)                                                     # snare
        for x in (200, 340): cv2.line(d, (x, 470), (270, 520), CHROME, 6, cv2.LINE_AA)  # tom mounts
        cv2.circle(d, (270, 615), 138, shade(c, 0.6), -1, cv2.LINE_AA); cv2.circle(d, (270, 615), 132, c, -1, cv2.LINE_AA)
        cv2.circle(d, (270, 615), 122, CHROME, 5, cv2.LINE_AA)
        for k in range(10):
            a = 2 * math.pi * k / 10; cv2.circle(d, (int(270 + 128 * math.cos(a)), int(615 + 128 * math.sin(a))), 6, CHROME, -1, cv2.LINE_AA)
        for dx in (-90, 90): cv2.line(d, (270 + dx, 700), (270 + int(dx * 1.6), 760), CHROME, 5, cv2.LINE_AA)
        cyl(d, 145, 252, 390, 74, c, CREAM); cyl(d, 290, 397, 390, 74, c, CREAM)
        cyl(d, 404, 528, 520, 128, c, CREAM)
        for dx in (412, 520): cv2.line(d, (dx, 640), (dx + (-6 if dx < 450 else 6), 752), CHROME, 4, cv2.LINE_AA)
        cyl(d, 22, 154, 512, 50, shade(CHROME, 0.9), CREAM)                            # the snare: a metal shell

    def _bass_static(self, d):
        c = self.cols[1]; ax0, ax1 = 300, 526
        cv2.rectangle(d, (ax0 - 4, 384), (ax1 + 4, 776), (16, 15, 16), -1)
        cv2.rectangle(d, (ax0, 388), (ax1, 772), (34, 32, 34), -1); cv2.rectangle(d, (ax0 + 14, 400), (ax1 - 14, 760), (22, 22, 24), -1)
        for cy in (488, 672): cv2.circle(d, (413, cy), 84, (70, 70, 74), -1, cv2.LINE_AA); cv2.circle(d, (413, cy), 84, (100, 100, 106), 3, cv2.LINE_AA)
        for x, y in ((ax0, 388), (ax1 - 16, 388), (ax0, 756), (ax1 - 16, 756)): cv2.rectangle(d, (x, y), (x + 16, y + 16), CHROME, -1)
        cv2.rectangle(d, (ax0 + 6, 302), (ax1 - 6, 384), (34, 32, 34), -1); cv2.rectangle(d, (ax0 + 16, 318), (ax1 - 16, 370), (150, 148, 150), -1)
        for k in range(6): cv2.circle(d, (ax0 + 66 + k * 30, 344), 9, BLACK, -1, cv2.LINE_AA); cv2.line(d, (ax0 + 66 + k * 30, 344), (ax0 + 66 + k * 30, 336), (200, 200, 200), 2)
        cv2.circle(d, (ax0 + 34, 344), 6, BLACK, -1, cv2.LINE_AA)                     # input jack
        cv2.line(d, (ax0 + 120, 302), (ax0 + 120, 290), (30, 30, 30), 3); cv2.line(d, (ax0 + 106, 290), (ax0 + 134, 290), (30, 30, 30), 5)
        cx = 186                                                                       # the bass: body, guard, pickups, bridge
        P = np.array([(-18, 540), (-34, 524), (-48, 498), (-64, 486), (-80, 502), (-86, 546), (-78, 592), (-96, 640), (-98, 690), (-80, 726), (-40, 744), (0, 748),
                      (40, 744), (80, 726), (98, 690), (96, 642), (80, 600), (78, 560), (68, 524), (54, 508), (40, 516), (28, 534), (18, 540)], np.float32)
        for _ in range(3):                                                              # rounded off (Chaikin)
            Q = np.roll(P, -1, 0); P = np.concatenate([0.75 * P + 0.25 * Q, 0.25 * P + 0.75 * Q], 1).reshape(-1, 2)
        body = np.zeros((PH, HW), np.uint8); cv2.fillPoly(body, [(P + [cx, 0]).astype(np.int32)], 255, cv2.LINE_AA)
        sh = cv2.dilate(body, np.ones((7, 7), np.uint8)); d[sh > 0] = shade(c, 0.42); d[body > 0] = c
        cv2.ellipse(d, (cx + 26, 640), (52, 64), 0, 0, 360, shade(c, 1.18), -1, cv2.LINE_AA)
        cv2.fillPoly(d, [np.array([(cx - 60, 560), (cx - 10, 540), (cx + 30, 600), (cx + 24, 708), (cx - 54, 690), (cx - 74, 610)], np.int32)], (226, 220, 206), cv2.LINE_AA)
        cv2.rectangle(d, (cx - 34, 600), (cx + 30, 616), BLACK, -1); cv2.rectangle(d, (cx - 38, 646), (cx + 34, 662), BLACK, -1)
        cv2.rectangle(d, (cx - 36, 694), (cx + 36, 708), CHROME, -1)
        for k in range(2): cv2.circle(d, (cx + 58, 672 + 24 * k), 8, BLACK, -1, cv2.LINE_AA)
        cv2.rectangle(d, (cx - 17, 150), (cx + 17, 560), (40, 28, 22), -1)            # the neck
        self.fy = [150]
        for k in range(1, 15):
            y = int(150 + 560 * (1 - 2 ** (-k / 12.0)) * 1.08); self.fy.append(y)
            if y < 548: cv2.line(d, (cx - 17, y), (cx + 17, y), (168, 168, 172), 2)
        for k in (3, 5, 7, 9): yy = (self.fy[k - 1] + self.fy[k]) // 2; cv2.circle(d, (cx, yy), 4, (220, 214, 200), -1, cv2.LINE_AA)
        cv2.fillPoly(d, [np.array([(cx - 19, 150), (cx + 19, 150), (cx + 24, 70), (cx - 10, 60), (cx - 24, 78)], np.int32)], shade(c, 0.8), cv2.LINE_AA)
        for k in range(4): cv2.circle(d, (cx + (-26 if k < 2 else 26), 86 + (k % 2) * 34), 7, CHROME, -1, cv2.LINE_AA)
        cv2.line(d, (cx - 19, 150), (cx + 19, 150), (230, 224, 208), 4)
        for dx in (-70, 70): cv2.line(d, (cx + int(dx * 0.4), 726), (cx + dx, 790), (60, 60, 64), 6, cv2.LINE_AA)
        cv2.line(d, (cx - 40, 726), (cx + 40, 726), (60, 60, 64), 6)
        bez = [(cx + 74, 700), (cx + 96, 790), (ax0 - 40, 800), (ax0 + 2, 772)]; tt = np.linspace(0, 1, 30)[:, None]
        P = np.array(bez, np.float32); pts = ((1 - tt) ** 3 * P[0] + 3 * (1 - tt) ** 2 * tt * P[1] + 3 * (1 - tt) * tt ** 2 * P[2] + tt ** 3 * P[3]).astype(np.int32)
        cv2.polylines(d, [pts], False, (18, 18, 20), 7, cv2.LINE_AA)
        self.sx = [(cx - 12 + 8 * k, cx - 21 + 14 * k) for k in range(4)]            # each string: x at the nut, x at the bridge

    # ---- what moves
    def _kit(self, d, i, st, live):
        c = self.cols[0]; k = self.clock.hit('L', i) if live else -1; u = at(st, 'L', i) if live else -1.0
        piece = self.kit[k % 8] if k >= 0 and 0 <= u <= 1 else None; hit = (1 - u) if piece else 0.0; h = height(u) if live else 0.0
        warm = lambda base, a: tuple(int(b + (255 - b) * a) for b in base)
        head = warm(CREAM, 0.6 * hit if piece == 'kick' else 0.0)
        cv2.circle(d, (270, 615), 118, head, -1, cv2.LINE_AA); cv2.circle(d, (304, 668), 22, shade(CREAM, 0.35), -1, cv2.LINE_AA)
        if piece == 'kick':
            for q in (0.0, 0.33):
                rr = int(20 + 98 * min(1.0, u + q)); cv2.circle(d, (270, 615), rr, shade(c, 0.9), max(1, int(6 * (1 - u))), cv2.LINE_AA)
        press = 18 * hit if piece == 'kick' else 0.0                                    # the pedal: toe down on a kick
        cv2.fillPoly(d, [np.array([(248, 800), (292, 800), (286, int(752 + press)), (254, int(752 + press))], np.int32)], (58, 58, 62), cv2.LINE_AA)
        cv2.rectangle(d, (240, 798), (300, 806), (40, 40, 44), -1)
        for name, (x0, x1, top) in (('snare', (22, 154, 512)), ('tom', (145, 252, 390)), ('tom2', (290, 397, 390)), ('floor', (404, 528, 520))):
            on = piece == 'snare' and name == 'snare' or piece == 'tom' and name in ('tom2', 'floor')
            w = x1 - x0; eh = max(6, int(w * 0.16)); cx = (x0 + x1) // 2
            cv2.ellipse(d, (cx, top), (w // 2 - 4, eh - 3), 0, 0, 360, warm(CREAM, 0.75 * hit) if on else CREAM, -1, cv2.LINE_AA)
            if on:
                cv2.ellipse(d, (cx, top), (int(w * (0.55 + 0.5 * u)), int(eh * (1.6 + 2.4 * u))), 0, 0, 360, shade(c, 1.1), max(1, int(5 * (1 - u))), cv2.LINE_AA)
        hh = 322 + int(10 * hit) if piece else 322                                   # the hi-hat closes on the hits
        cv2.ellipse(d, (84, 338), (64, 10), 0, 0, 360, BRASS, -1, cv2.LINE_AA)
        cv2.ellipse(d, (84, hh), (64, 10), 0, 0, 360, shade(BRASS, 1.12), -1, cv2.LINE_AA); cv2.ellipse(d, (84, hh), (64, 10), 0, 0, 360, shade(BRASS, 0.6), 2, cv2.LINE_AA)
        uc = at(st, 'L', i, 1) if live else -1.0; ur = at(st, 'L', i, 2) if live else -1.0   # the cymbals wobble after the hit
        for (cx, cy, ax, base, uu, amp) in ((140, 222, 104, -10, uc, 16), (438, 252, 100, 8, ur, 9)):
            wob = amp * (1 - uu) * math.sin(uu * math.pi * 5) if 0 <= uu <= 1 else 0.0
            minor = int(20 + 10 * abs(wob) / max(1, amp))
            cv2.ellipse(d, (cx, cy), (ax, minor), base + wob, 0, 360, shade(BRASS, 0.75), -1, cv2.LINE_AA)
            cv2.ellipse(d, (cx, cy - 2), (ax - 6, minor - 5), base + wob, 0, 360, shade(BRASS, 1.05 + (0.25 * (1 - uu) if 0 <= uu <= 1 else 0)), -1, cv2.LINE_AA)
            cv2.ellipse(d, (cx, cy - 4), (16, 6), base + wob, 0, 360, shade(BRASS, 0.7), -1, cv2.LINE_AA)
        return h

    def _bass(self, d, i, st, live):
        c = self.cols[1]; k = self.clock.hit('R', i) if live else -1; u = at(st, 'R', i) if live else -1.0
        hit = (1 - u) if (k >= 0 and 0 <= u <= 1) else 0.0; s = self.strings[k % 8] if hit else -1; fret = self.frets[k % 8] if hit else 0
        for cy in (488, 672):                                                          # the cones
            push = 0.0 if not hit else hit ** 1.5
            cv2.circle(d, (413, cy), 74, (30, 30, 32), -1, cv2.LINE_AA)
            for rr, kk in ((66, 0.9), (54, 1.1), (42, 1.25)): cv2.circle(d, (413, cy), rr + int(4 * push), shade((40, 40, 44), kk + 0.6 * push), 2, cv2.LINE_AA)
            cv2.circle(d, (413, cy), int(22 + 9 * push), shade((92, 92, 98), 1 + 0.9 * push), -1, cv2.LINE_AA)
            cv2.circle(d, (413 - 6, cy - 6), int(7 + 3 * push), (150, 150, 156), -1, cv2.LINE_AA)
            if hit:
                for q in (0.0, 0.4):
                    uu = min(1.0, u + q); cv2.circle(d, (413, cy), int(84 + 70 * uu), shade(c, 1.0 - 0.6 * uu), max(1, int(5 * (1 - uu))), cv2.LINE_AA)
        cv2.circle(d, (300 + 220 - 40, 344), 7, shade(c, 1.4) if live else (70, 70, 70), -1, cv2.LINE_AA)   # the jewel
        if live: cv2.circle(d, (300 + 220 - 40, 344), 12, shade(c, 0.9), 2, cv2.LINE_AA)
        ys = np.linspace(150, 700, 40)
        for q, (xn, xb) in enumerate(self.sx):
            xs = xn + (xb - xn) * (ys - 150) / 550.0
            amp = (9 * hit ** 1.2 if q == s else 1.5 * hit) * math.cos(2.7 * i + q)
            yf = self.fy[fret] if (q == s and fret) else 150; sp = np.clip((ys - yf) / max(1.0, 700 - yf), 0, 1)
            pts = np.stack([xs + amp * np.sin(math.pi * sp), ys], 1).astype(np.int32)
            if q == s and hit > 0.05:
                cv2.polylines(d, [np.stack([xs + 9 * hit * np.sin(math.pi * sp), ys], 1).astype(np.int32)], False, shade(c, 0.8), 2, cv2.LINE_AA)
                cv2.polylines(d, [np.stack([xs - 9 * hit * np.sin(math.pi * sp), ys], 1).astype(np.int32)], False, shade(c, 0.8), 2, cv2.LINE_AA)
            cv2.polylines(d, [pts], False, (232, 232, 236) if q == s and hit > 0.05 else (196, 196, 200), 2 if q < 2 else 1, cv2.LINE_AA)
            if q == s and fret and hit > 0.05:
                yy = (self.fy[fret - 1] + self.fy[fret]) // 2; xx = int(xn + (xb - xn) * (yy - 150) / 550.0)
                cv2.circle(d, (xx, yy), int(7 + 5 * hit), shade(c, 1.3), -1, cv2.LINE_AA)
        return hit

    def _bulb(self, d, on, fl):
        x, y = HW // 2, 40
        if on:
            cv2.circle(d, (x, y), int(40 + 10 * fl), (255, 238, 200), 2, cv2.LINE_AA)
            cv2.circle(d, (x, y), 18, (255, 250, 230), -1, cv2.LINE_AA)
        else: cv2.circle(d, (x, y), 18, (60, 58, 56), -1, cv2.LINE_AA)
        cv2.rectangle(d, (x - 8, 16), (x + 8, 26), (40, 40, 40), -1)

    def side(self, s, i, st):
        if not st['on'][s]:
            if self.off[s] is None:
                d = self.static[s].copy(); (self._kit if s == 0 else self._bass)(d, i, st, False)
                g = cv2.cvtColor(d, cv2.COLOR_RGB2GRAY); g = cv2.convertScaleAbs(g, alpha=0.36, beta=8)
                d = np.dstack([g, g, cv2.add(g, 5)]); self._bulb(d, False, 0); self.off[s] = d
            return self.off[s]
        d = self.static[s].copy(); (self._kit if s == 0 else self._bass)(d, i, st, True); fl = float(st['flash'][s])
        d = cv2.multiply(d, self.light, scale=1 / 255.0); d = cv2.add(d, cv2.convertScaleAbs(self.tint[s], alpha=0.8 + 1.2 * fl))
        self._bulb(d, True, fl); return d

    def pendulum(self, i):
        a = math.radians(30) * math.cos(math.pi * self.clock.beat(i)); L = 104
        return a, (int(self.mx + L * math.sin(a)), int(self.my - 16 - L * math.cos(a)))

    def draw(self, i, st):
        self.clock.need(st); img = np.empty((PH, PW, 3), np.uint8)
        img[:, :HW] = self.side(0, i, st); img[:, HW:] = self.side(1, i, st)
        x, y = self.mx, self.my; lit = st['on'][self.eside]                             # the metronome, white, on every beat
        body = np.array([(x - 40, y + 6), (x + 40, y + 6), (x + 14, y - 122), (x - 14, y - 122)], np.int32)
        cv2.fillPoly(img, [body], (40, 40, 44), cv2.LINE_AA); cv2.fillPoly(img, [body + [[0, -2]]], (226, 226, 222) if lit else (196, 196, 194), cv2.LINE_AA)
        cv2.fillPoly(img, [np.array([(x - 10, y - 8), (x + 10, y - 8), (x + 5, y - 108), (x - 5, y - 108)], np.int32)], (70, 70, 74), cv2.LINE_AA)
        a, (tx, ty) = self.pendulum(i); px, py = x, y - 16
        cv2.line(img, (px, py), (tx, ty), (255, 255, 255), 4, cv2.LINE_AA)
        wx, wy = int(px + 62 * math.sin(a)), int(py - 62 * math.cos(a)); cv2.circle(img, (wx, wy), 9, (255, 255, 255), -1, cv2.LINE_AA)
        cv2.circle(img, (px, py), 5, (255, 255, 255), -1, cv2.LINE_AA)
        confetti(img, st, self.cols, self.seed)
        return img

    def egg(self, i, st):
        self.clock.need(st); return self.pendulum(i)[1]
