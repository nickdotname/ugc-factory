"""`fretboard` (campaign cq_producer): The player's view, close up: a practice pad and a hi-hat on the left (sticks
coming in from your hands), a bass neck on the right (a fingertip on a fret, the plucked string drawn as a wave). A part
that is not heard is the instrument at rest under a dim light: sticks laid on the pad, strings straight. Your own hands
are in it (fists on the sticks, a fretting hand and a plucking hand on the bass) and, out of focus behind, friends on a
couch on the left and a friend filming and one listening on the right, moving with their side's part and still when it
is not heard."""
import math, os, random
import numpy as np
import cv2
from sideskins import PW, PH, REPO, height, at, shade, confetti
from sideskins.rehearsal import Look, Figure, push, smooth, motes, _v, unit, rot, P

CAMPAIGN = 'cq_producer'
# A gig-poster page: tall condensed title, warm black paper, cream ink; each palette is two stage gels.
THEME = dict(font='Anton-Regular.ttf', wt=None, cap='Figtree.ttf', cwt=700, bg=(14, 10, 8), ink=(246, 236, 222), dim=(164, 144, 124), rule=(56, 44, 36), case=None, px=1,
             palettes={'stage': ((255, 170, 60), (80, 200, 255)), 'neon': ((255, 80, 140), (110, 240, 190)), 'dusk': ((255, 120, 70), (170, 130, 255))})
# Said like a bandleader counting people in and out.
SAYS = dict(open=('Two players. Pick one.', 'Play only when yours is lit.'), left1=('Drummer, count it in.', 'Just the {L}.'), left2=('Bass, hands off.', 'Let it ring out.'),
            right1=('Sticks down.', 'Bass, take it.'), right2=('That was the warm-up.', 'Now trade it off.'), swap2='Two beats each.', swap1='Now one beat each.',
            count='Everybody drop out.', all='FULL BAND.', egg=('One thing on the {side}', 'kept time the whole way.'), ask=('Did it stop', 'when you all dropped out?'))

HOPF = 9                                                   # frames a hop lasts (0.3 s at 30 fps)


def starts(a):
    a = np.asarray(a, np.float32); prev = np.concatenate([[-1.0], a[:-1]])
    return np.where((a >= 0) & ((prev < 0) | (a < prev)))[0]


def dim(a):
    """The instrument at rest under a dim light: grey, a little cold."""
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32)
    return np.clip(np.dstack([g * 0.40 + 6, g * 0.42 + 7, g * 0.48 + 11]), 0, 255).astype(np.uint8)


def pool(cx, cy, r, col):
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32); d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r)
    k = np.exp(-d2 * 1.6)[..., None]
    return (k * np.array(col, np.float32)).astype(np.uint8)


class Skin:
    """Left: hi-hat (top cymbal wobbles on its strokes), practice pad (ripples where the stick lands), two sticks that
    strike in turn on the drums' hits and hover up between them. Right: a bass neck in perspective, a fingertip on the
    note being played (a new note on every bass hit) and that string vibrating as a wave down to the pickups.
    The one who never stops: a white metronome standing in its half, its arm crossing over on every beat."""
    HAT = (175, 218); PAD = (330, 522); NECK = 810; HAT_HIT = (246, 236); PAD_HIT = (372, 508)
    ROI = ((300, 0, 540, 420), (544, 0, 1080, 600))
    G1, G2 = (-40, 870), (570, 880)

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; self.side_e = 1 if egg_side == 'right' else 0; r = random.Random(seed)
        root_s = r.choice([0, 1]); f0 = r.choice([3, 4, 5]); shapes = [(0, 0), (0, 0), (1, 2), (0, 3), (1, 2), (0, 0), (1, 0), (0, 5)]
        r.shuffle(shapes[2:]); self.riff = [(min(3, root_s + ds), min(10, f0 + df)) for ds, df in shapes]
        self.metro = (468, 352) if self.side_e == 0 else (992, 352)
        self._st = None
        self.skin = r.choice([(234, 190, 150), (206, 150, 106), (156, 102, 70), (112, 74, 54)]); self.sleeve = r.choice([(40, 42, 52), (110, 44, 52), (52, 78, 110), (64, 90, 70)])
        self.crowd = [[Figure(Look(r, long=False), 24), Figure(Look(r), 24)], [Figure(Look(r, style='cap'), 22), Figure(Look(r), 22)]]
        base = self._room(); room = base.copy()
        self._static(base); self.fg = [(np.abs(base.astype(np.int16) - room).max(-1) > 0)[y0:y1, x0:x1] for (x0, y0, x1, y1) in self.ROI]
        self.pools = (pool(280, 470, 380, cols[0]), pool(810, 430, 380, cols[1]))
        rest = base.copy(); self._sticks(rest, None); self._hat(rest, 0.0, 0.0); self._strings(rest, None); self._bass_hands(rest, None, 0)
        for side in (0, 1): self._crowd(rest, room, side, 0, None, False)
        self.dark = dim(rest)
        self.lit = cv2.add(base, cv2.addWeighted(self.pools[0], 0.34, self.pools[1], 0.34, 0))
        self.room = room
        self.half = (slice(0, PW // 2), slice(PW // 2, PW))

    # ---- the still parts
    def _room(self):
        g = np.linspace(1.0, 0.45, PH, dtype=np.float32)[:, None, None]
        img = (np.array((40, 29, 23), np.float32) * g * np.ones((PH, PW, 3), np.float32)).astype(np.uint8)
        for k in range(-PH, PW, 46):                                         # floor boards, faint
            cv2.line(img, (k, PH), (k + PH // 2, 0), (30, 22, 18), 2, cv2.LINE_AA)
        cv2.line(img, (PW // 2, 0), (PW // 2, PH), (8, 6, 5), 3)
        return img

    def fret_y(self, n):
        return -232 + 1584 * (1 - 2 ** (-n / 12.0))

    def hw(self, y):
        return 100 + 0.05 * y

    def string_x(self, s, y):
        return self.NECK + self.hw(y) * (-0.72, -0.24, 0.24, 0.72)[s]

    def _static(self, img):
        # hi-hat: stand and the bottom cymbal
        hx, hy = self.HAT
        cv2.line(img, (hx, hy + 20), (hx, 480), (96, 96, 100), 7, cv2.LINE_AA)
        for k in (-1, 1): cv2.line(img, (hx, 470), (hx + 70 * k, 560), (80, 80, 86), 6, cv2.LINE_AA)
        cv2.ellipse(img, (hx, hy + 16), (128, 46), 0, 0, 360, (120, 86, 34), -1, cv2.LINE_AA)
        cv2.ellipse(img, (hx, hy + 16), (128, 46), 0, 0, 360, (70, 50, 22), 2, cv2.LINE_AA)
        # practice pad on its stand
        px, py = self.PAD
        cv2.line(img, (px, py + 100), (px, PH), (90, 90, 96), 9, cv2.LINE_AA)
        cv2.ellipse(img, (px, py + 30), (184, 112), 0, 0, 360, (16, 14, 14), -1, cv2.LINE_AA)
        cv2.rectangle(img, (px - 184, py + 6), (px + 184, py + 30), (16, 14, 14), -1)
        cv2.ellipse(img, (px, py + 6), (184, 112), 0, 0, 360, (52, 44, 40), -1, cv2.LINE_AA)
        cv2.ellipse(img, (px, py + 2), (150, 90), 0, 0, 360, shade(self.cols[0], 0.42), -1, cv2.LINE_AA)
        cv2.ellipse(img, (px, py + 2), (150, 90), 0, 0, 360, shade(self.cols[0], 0.26), 3, cv2.LINE_AA)
        cv2.ellipse(img, (px - 40, py - 30), (70, 26), -8, 0, 360, shade(self.cols[0], 0.5), -1, cv2.LINE_AA)
        # bass: body (sunburst), pickguard, pickup, then the neck in perspective
        body = np.zeros((PH, PW), np.uint8); cv2.ellipse(body, (self.NECK, 930), (250, 340), 0, 0, 360, 255, -1, cv2.LINE_AA)
        yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32); d = np.sqrt(((xx - self.NECK) / 250) ** 2 + ((yy - 930) / 340) ** 2)
        burst = np.clip(1.15 - d, 0, 1)[..., None]; sun = (np.array((70, 22, 10), np.float32) + burst * np.array((170, 110, 30), np.float32))
        a = (body.astype(np.float32) / 255)[..., None]; img[:] = (img * (1 - a) + sun * a).astype(np.uint8)
        cv2.ellipse(img, (self.NECK + 40, 860), (170, 200), 0, 180, 360, (26, 22, 22), -1, cv2.LINE_AA)
        cv2.rectangle(img, (self.NECK - 120, 694), (self.NECK + 120, 736), (14, 12, 12), -1, cv2.LINE_AA)
        for s in range(4):
            for dx in (-8, 8): cv2.circle(img, (int(self.string_x(s, 715)) + dx, 715), 5, (170, 170, 176), -1, cv2.LINE_AA)
        top, bot = -10, 640
        poly = np.array([(self.NECK - self.hw(top) - 8, top), (self.NECK + self.hw(top) + 8, top), (self.NECK + self.hw(bot) + 8, bot), (self.NECK - self.hw(bot) - 8, bot)], np.int32)
        cv2.fillPoly(img, [poly], (196, 160, 110), cv2.LINE_AA)
        poly = np.array([(self.NECK - self.hw(top), top), (self.NECK + self.hw(top), top), (self.NECK + self.hw(bot), bot), (self.NECK - self.hw(bot), bot)], np.int32)
        cv2.fillPoly(img, [poly], (66, 40, 30), cv2.LINE_AA)
        for n in range(3, 13):
            y = self.fret_y(n)
            if y > bot - 6: break
            y0 = self.fret_y(n - 1); m = (y + y0) / 2
            if n in (3, 5, 7, 9): cv2.circle(img, (self.NECK, int(m)), 14, (232, 226, 212), -1, cv2.LINE_AA)
            if n == 12:
                for dx in (-56, 56): cv2.circle(img, (self.NECK + dx, int(m)), 13, (232, 226, 212), -1, cv2.LINE_AA)
            yi = int(round(y)); cv2.line(img, (int(self.NECK - self.hw(y)), yi), (int(self.NECK + self.hw(y)), yi), (176, 176, 184), 6, cv2.LINE_AA)
            cv2.line(img, (int(self.NECK - self.hw(y)), yi - 1), (int(self.NECK + self.hw(y)), yi - 1), (236, 236, 240), 1, cv2.LINE_AA)
        cv2.rectangle(img, (self.NECK - 150, 784), (self.NECK + 150, PH), (150, 150, 156), -1)      # bridge
        for s in range(4): cv2.rectangle(img, (int(self.string_x(s, 790)) - 10, 786), (int(self.string_x(s, 790)) + 10, 800), (110, 110, 116), -1)

    # ---- the parts that move
    def _stick(self, img, g, t, size=1.0):
        g = np.array(g, np.float32); t = np.array(t, np.float32); v = t - g; L = float(np.linalg.norm(v)); n = np.array((-v[1], v[0])) / L
        w0, w1 = 11 * size, 6 * size
        poly = np.array([g + n * w0, t + n * w1, t - n * w1, g - n * w0], np.int32)
        cv2.fillPoly(img, [poly], (214, 182, 134), cv2.LINE_AA); cv2.polylines(img, [poly], True, (120, 92, 60), 2, cv2.LINE_AA)
        cv2.line(img, tuple((g + n * w0 * 0.4).astype(int)), tuple((t + n * w1 * 0.4).astype(int)), (240, 220, 186), 2, cv2.LINE_AA)
        cv2.ellipse(img, tuple(t.astype(int)), (int(11 * size), int(8 * size)), math.degrees(math.atan2(v[1], v[0])), 0, 360, (236, 212, 170), -1, cv2.LINE_AA)

    def _sticks(self, img, lifts):
        if lifts is None:                                                    # at rest: laid across the pad
            self._stick(img, (180, 560), (470, 470)); self._stick(img, (196, 470), (462, 578)); return
        for (g, hit, lift, sc) in ((self.G1, self.HAT_HIT, lifts[0], (150, 110, 44)), (self.G2, self.PAD_HIT, lifts[1], shade(self.cols[0], 0.3))):
            t = (hit[0] + 10 * lift, hit[1] - 150 * lift)
            sh = int(30 * (1 - 0.5 * lift)); cv2.ellipse(img, hit, (sh, max(4, sh // 3)), 0, 0, 360, sc, -1, cv2.LINE_AA)
            self._stick(img, g, t, 1.0 + 0.25 * lift); self._fist(img, g, t, 1.0 + 0.25 * lift)

    def _fist(self, img, g, t, k):
        """Your hand round the stick, a forearm going off the bottom of the picture."""
        g = _v(g); t = _v(t); v = unit(t - g); n = _v((-v[1], v[0])); c = g + (t - g) * 0.27
        cv2.line(img, P(c - v * 20), P(c - v * 400), (12, 8, 8), int(78 * k), cv2.LINE_AA)
        cv2.line(img, P(c - v * 30), P(c - v * 400), self.sleeve, int(70 * k), cv2.LINE_AA)
        cv2.line(img, P(c - v * 34), P(c - v * 56), shade(self.skin, 0.85), int(54 * k), cv2.LINE_AA)
        cv2.ellipse(img, P(c), (int(44 * k), int(36 * k)), math.degrees(math.atan2(v[1], v[0])), 0, 360, shade(self.skin, 0.78), -1, cv2.LINE_AA)
        cv2.ellipse(img, P(c - n * 3), (int(40 * k), int(32 * k)), math.degrees(math.atan2(v[1], v[0])), 0, 360, self.skin, -1, cv2.LINE_AA)
        for q in range(4):
            kn = c + n * 24 * k + v * (-24 + 15 * q) * k; cv2.circle(img, P(kn), int(10 * k), shade(self.skin, 1.08), -1, cv2.LINE_AA)
            cv2.circle(img, P(kn + n * 3), int(10 * k), shade(self.skin, 0.8), 1, cv2.LINE_AA)
        th = c - n * 20 * k + v * 10 * k; cv2.line(img, P(th - v * 18 * k), P(th + v * 14 * k), shade(self.skin, 0.95), int(16 * k), cv2.LINE_AA)

    def _hat(self, img, tilt, bounce):
        hx, hy = self.HAT; c = (hx, int(hy - bounce))
        cv2.ellipse(img, c, (130, 48), tilt, 0, 360, (192, 146, 58), -1, cv2.LINE_AA)
        for k in range(1, 7): cv2.ellipse(img, c, (int(130 * k / 7), int(48 * k / 7)), tilt, 0, 360, (214, 168, 74) if k % 2 else (176, 132, 52), 2, cv2.LINE_AA)
        cv2.ellipse(img, c, (130, 48), tilt, 200, 320, (246, 214, 140), 3, cv2.LINE_AA)
        cv2.ellipse(img, (c[0], c[1] - 8), (36, 15), tilt, 0, 360, (210, 170, 84), -1, cv2.LINE_AA)
        cv2.circle(img, (c[0], c[1] - 12), 7, (40, 36, 34), -1, cv2.LINE_AA)

    def _strings(self, img, play, i=0):
        """play None: straight strings. Else (string, fret, decay 0..1, colour): that fret pressed, that string ringing."""
        for s in range(4):
            w = (7, 6, 5, 4)[s]; col = (182, 170, 148) if s < 2 else (206, 206, 212)
            x0, x1 = self.string_x(s, -10), self.string_x(s, 790)
            if play and play[0] == s:
                yf = self.fret_y(play[1]) - 0.3 * (self.fret_y(play[1]) - self.fret_y(play[1] - 1))
                xf = self.string_x(s, yf)
                cv2.line(img, (int(x0) + 3, -10), (int(xf) + 3, int(yf)), (20, 14, 12), w, cv2.LINE_AA); cv2.line(img, (int(x0), -10), (int(xf), int(yf)), col, w, cv2.LINE_AA)
                A = 26 * play[2]; ys = np.linspace(yf, 790, 90); env = np.sin(np.pi * (ys - yf) / (790 - yf)); xs = np.array([self.string_x(s, y) for y in ys])
                cc = play[3]
                for ph, k, th in ((i * 2.3, 1.0, w), (i * 2.3 + math.pi, 0.75, max(2, w - 2))):
                    pts = np.stack([xs + A * k * env * np.sin(2 * np.pi * (ys - yf) / 120.0 + ph), ys], 1).astype(np.int32)
                    cv2.polylines(img, [pts], False, cc if k == 1.0 else shade(cc, 0.6), th, cv2.LINE_AA)
            else:
                cv2.line(img, (int(x0) + 3, -10), (int(x1) + 3, 790), (20, 14, 12), w, cv2.LINE_AA); cv2.line(img, (int(x0), -10), (int(x1), 790), col, w, cv2.LINE_AA)
                cv2.line(img, (int(x0) - 1, -10), (int(x1) - 1, 790), (240, 240, 236), 1, cv2.LINE_AA)
        if play:
            s, f = play[0], play[1]; yf = self.fret_y(f) - 0.3 * (self.fret_y(f) - self.fret_y(f - 1)); xf = self.string_x(s, yf); pop = play[4]
            if pop < 1: cv2.circle(img, (int(xf), int(yf)), int(30 + 46 * pop), shade(play[3], 1 - pop), 3, cv2.LINE_AA)
            r = int(27 + 9 * max(0.0, 1 - pop))
            cv2.circle(img, (int(xf), int(yf) + 4), r, (16, 10, 8), -1, cv2.LINE_AA)
            cv2.circle(img, (int(xf), int(yf)), r, play[3], -1, cv2.LINE_AA); cv2.circle(img, (int(xf), int(yf)), r, (250, 246, 240), 3, cv2.LINE_AA)
            cv2.circle(img, (int(xf) - r // 3, int(yf) - r // 3), max(3, r // 4), tuple(int(c + (255 - c) * 0.6) for c in play[3]), -1, cv2.LINE_AA)

    def _bass_hands(self, img, play, i):
        """The fretting hand round the neck (index finger on the note, the others on the next frets) and the plucking hand
        by the pickups (its fingers pull the string on the note). play None: both resting."""
        sk = self.skin; s, f, ring = (play[0], play[1], play[2]) if play else (1, 5, 0.0)
        yf = self.fret_y(f) - 0.3 * (self.fret_y(f) - self.fret_y(f - 1)); xf = self.string_x(s, yf); xl = self.NECK - self.hw(yf)
        palm = _v((xl - 40, yf + 34)); arm_end = _v((610, yf + 330))
        cv2.line(img, P(palm), P(arm_end), (12, 8, 8), 84, cv2.LINE_AA); cv2.line(img, P(palm + _v((-10, 30))), P(arm_end), self.sleeve, 74, cv2.LINE_AA)
        cv2.ellipse(img, P(palm), (46, 40), 30, 0, 360, shade(sk, 0.8), -1, cv2.LINE_AA); cv2.ellipse(img, P(palm - _v((3, 3))), (42, 36), 30, 0, 360, sk, -1, cv2.LINE_AA)
        for q in range(3, -1, -1):                                                     # pinky first, the index on top
            yq = self.fret_y(f + q) - 0.3 * (self.fret_y(f + q) - self.fret_y(f + q - 1)) if q else yf
            sq = s if q == 0 else min(3, s + (q % 2)); tip = _v((self.string_x(sq, yq), yq)) if play else _v((self.string_x(1 + q % 2, yq) - 6, yq))
            root = palm + _v((24, -22 + 15 * q)); kn = _v((xl + 4, (root[1] + tip[1]) / 2 - 10))          # over the edge of the neck, then down on the string
            for a, b in ((root, kn), (kn, tip)):
                cv2.line(img, P(a), P(b), shade(sk, 0.74), 25 - 2 * (q == 3), cv2.LINE_AA); cv2.line(img, P(a - _v((1, 2))), P(b - _v((1, 2))), sk, 19 - 2 * (q == 3), cv2.LINE_AA)
            cv2.circle(img, P(kn - _v((1, 3))), 8, shade(sk, 1.1), -1, cv2.LINE_AA)
            cv2.circle(img, P(tip), 11, shade(sk, 1.06), -1, cv2.LINE_AA)
        cv2.circle(img, P(_v((xf, yf)) + _v((-2, -2))), 6, shade(sk, 1.25), -1, cv2.LINE_AA)
        yp = 742; xp = self.string_x(s, yp); pull = 16 * ring * (1 if play else 0)   # the plucking hand
        ph = _v((xp + 92 - pull, 786))
        cv2.line(img, P(ph), P(_v((1120, 930))), (12, 8, 8), 86, cv2.LINE_AA); cv2.line(img, P(ph + _v((20, 10))), P(_v((1120, 930))), self.sleeve, 76, cv2.LINE_AA)
        cv2.ellipse(img, P(ph), (56, 34), -20, 0, 360, shade(sk, 0.8), -1, cv2.LINE_AA); cv2.ellipse(img, P(ph - _v((2, 3))), (52, 30), -20, 0, 360, sk, -1, cv2.LINE_AA)
        for q, (dx, dy) in enumerate(((-4, 0), (14, 10))):
            tip = _v((xp - pull * (1 - q * 0.4) + dx, yp + dy))
            cv2.line(img, P(ph + _v((-20 + 10 * q, -14))), P(tip), shade(sk, 0.78), 24, cv2.LINE_AA); cv2.line(img, P(ph + _v((-20 + 10 * q, -16))), P(tip - _v((1, 2))), sk, 19, cv2.LINE_AA)
        th = ph + _v((-40, -26)); cv2.line(img, P(th + _v((26, 10))), P(_v((self.string_x(0, 740) - 10, 742))), sk, 20, cv2.LINE_AA)

    def _crowd(self, img, room, side, i, st, live):
        """Friends behind, out of focus: on the left two on a couch, on the right one filming and one listening. Drawn on
        the bare room, blurred, and put back only where no instrument is in front."""
        x0, y0, x1, y1 = self.ROI[side]; bg = room[y0:y1, x0:x1].copy(); key = 'LR'[side]
        h = height(at(st, key, i, 1)) if live else 0.0; u = at(st, key, i) if live else -1.0; hit = (1 - u) if 0 <= u <= 1 else 0.0
        sw = 0.0
        if live:
            S = self.SL if side == 0 else self.SR; k = int(np.searchsorted(S, i, 'right')) - 1
            if k >= 0: sw = (1 if k % 2 else -1) * (-1 + 2 * smooth(u * 2.2) if 0 <= u <= 1 else 1.0)
        if side == 0:
            cv2.rectangle(bg, (40, 250), (240, 330), (70, 50, 44), -1); cv2.rectangle(bg, (40, 210), (240, 262), (84, 60, 50), -1)
            for q, F in enumerate(self.crowd[0]):
                F.pose((92 + 92 * q + 4 * sw, 296 + 3 * h), lean=0.1 * sw * (1 if q else -1), nod=h, seated=True); F.body(bg)
                for a in (0, 1):
                    if q == 1 and live: F.arm(bg, a, F.J['sh'][a] + _v(((-1, 1)[a] * 18, -36 - 12 * h)), bend=(-1, 1)[a])
                    else: F.arm(bg, a, F.J['hp'][a] + _v(((-1, 1)[a] * 10, 10)))
        else:
            F, G = self.crowd[1]
            F.pose((72 + 4 * sw, 330 + 3 * h), lean=0.05 * sw, nod=0.4 * h); F.body(bg)
            ph = F.J['head'] + _v((0, 34)); F.arm(bg, 0, ph + _v((-8, 6)), bend=1); F.arm(bg, 1, ph + _v((8, 6)), bend=-1)
            cv2.rectangle(bg, P(ph + _v((-12, -16))), P(ph + _v((12, 14))), (22, 22, 26), -1)
            G.pose((462 - 5 * sw, 330 + 4 * h), lean=-0.08 * sw, nod=h, tilt=0.4 * sw); G.body(bg)
            for a in (0, 1): G.arm(bg, a, G.J['hp'][a] + _v(((-1, 1)[a] * 8, 6 - 10 * h)))
        bg = cv2.GaussianBlur(bg, (0, 0), 3.2)
        if live and side < 2: bg = cv2.add(bg, cv2.convertScaleAbs(self.pools[side][y0:y1, x0:x1], alpha=0.34))
        roi = img[y0:y1, x0:x1]; fg = self.fg[side][:, :, None]; img[y0:y1, x0:x1] = np.where(fg, roi, (bg * 0.8).astype(np.uint8))

    def _metronome(self, img, ang):
        cx, by = self.metro
        cv2.ellipse(img, (cx + 6, by + 4), (54, 12), 0, 0, 360, (8, 6, 6), -1, cv2.LINE_AA)
        body = np.array([(cx - 44, by), (cx + 44, by), (cx + 17, by - 152), (cx, by - 170), (cx - 17, by - 152)], np.int32)
        cv2.fillPoly(img, [body], (218, 218, 212), cv2.LINE_AA); cv2.polylines(img, [body], True, (140, 140, 136), 2, cv2.LINE_AA)
        face = np.array([(cx - 26, by - 20), (cx + 26, by - 20), (cx + 9, by - 136), (cx - 9, by - 136)], np.int32)
        cv2.fillPoly(img, [face], (58, 58, 62), cv2.LINE_AA)
        for k in range(6): y = by - 34 - 18 * k; cv2.line(img, (cx - 6, y), (cx + 6, y), (150, 150, 150), 1)
        pv = (cx, by - 28); a = math.radians(ang); tip = (int(pv[0] + 134 * math.sin(a)), int(pv[1] - 134 * math.cos(a)))
        cv2.line(img, pv, tip, (252, 252, 252), 5, cv2.LINE_AA)
        wpos = (int(pv[0] + 88 * math.sin(a)), int(pv[1] - 88 * math.cos(a))); cv2.circle(img, wpos, 11, (246, 246, 246), -1, cv2.LINE_AA); cv2.circle(img, wpos, 11, (120, 120, 120), 1, cv2.LINE_AA)
        cv2.circle(img, pv, 6, (200, 200, 200), -1, cv2.LINE_AA)
        return tip

    # ---- the song's hits, read once
    def _read(self, st):
        if self._st is not None: return
        self.SL, self.SR, self.SE = (starts(st['u'][k]) for k in ('L', 'R', 'E')); self._st = True

    @staticmethod
    def last(S, i):
        k = int(np.searchsorted(S, i, 'right')) - 1
        return k, (int(S[k]) if k >= 0 else -10 ** 6)

    def angle(self, i, st):
        k, _s = self.last(self.SE, i); u = at(st, 'E', i)
        f = 1.0 if not (0.0 <= u <= 1.0) else (3 * u * u - 2 * u ** 3)
        return 30 * math.cos(math.pi * (k + f))

    def draw(self, i, st):
        self._read(st); img = self.lit.copy()
        for side in (0, 1):
            sl = self.half[side]
            if not st['on'][side]: img[:, sl] = self.dark[:, sl]; continue
            fl = float(st['flash'][side])
            self._crowd(img, self.room, side, i, st, True)
            if fl > 0.02: img[:, sl] = cv2.addWeighted(img[:, sl], 1.0, self.pools[side][:, sl], 0.5 * fl, 0)
            if side == 0:
                k, s = self.last(self.SL, i); kp = k if k % 2 == 0 else k - 1; kh = k if k % 2 else k - 1
                sp = int(self.SL[kp]) if kp >= 0 else -10 ** 6; sh = int(self.SL[kh]) if kh >= 0 else -10 ** 6
                pp, ph = (i - sp) / HOPF, (i - sh) / HOPF
                if ph < 1: self._hat(img, 7 * math.sin(ph * 4 * math.pi) * (1 - ph), 8 * (1 - ph))
                else: self._hat(img, 0.0, 0.0)
                if pp < 1:
                    for q in (0.0, 0.35):
                        p = pp - q
                        if 0 <= p < 1: cv2.ellipse(img, self.PAD_HIT, (int(20 + 110 * p), int(12 + 66 * p)), 0, 0, 360, shade(self.cols[0], 1.4 * (1 - p)), 3, cv2.LINE_AA)
                lift = lambda p: 1.0 if p >= 1 else max(0.0, p) ** 0.6
                self._sticks(img, (lift(ph), lift(pp)))
            else:
                k, s = self.last(self.SR, i); sn, fr = self.riff[max(0, k) % len(self.riff)]; age = (i - s) / HOPF
                ring = max(math.exp(-(i - s) / 16.0) if k >= 0 else 0.0, 0.3 * float(st['level'][1]))
                self._strings(img, (sn, fr, ring, shade(self.cols[1], 0.9 + 0.3 * fl), age if k >= 0 else 1.0), i)
                self._bass_hands(img, (sn, fr, ring), i)
            motes(img, self.seed * 3 + side, float(st['t']), (540 * side + 60, 40, 540 * side + 480, 700), shade(self.cols[side], 0.7), 22)
            if fl > 0.02: img[:, sl] = push(np.ascontiguousarray(img[:, sl]), 0.02 * fl, (270, 430))
        tip = self._metronome(img, self.angle(i, st))
        confetti(img, st, self.cols, self.seed)
        return img

    def egg(self, i, st):
        self._read(st); a = math.radians(self.angle(i, st)); cx, by = self.metro
        return (int(cx + 134 * math.sin(a)), int(by - 28 - 134 * math.cos(a)))
