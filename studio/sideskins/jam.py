"""`jam` (campaign cq_band): A garage jam seen from the ceiling: a drummer and a bassist facing each other across a round
rug, each in a pool of light, three friends on a couch by the door, a friend dancing by the kit, another filming the
bassist on a phone, and a dog lying on the rug. A player plays (arms swing, the instrument shakes) and the friends on
that side nod, clap and dance only while their part is heard; the other side sits under a dim light, grey and still."""
import math, os, random
import numpy as np
import cv2
from sideskins import PW, PH, REPO, height, at, shade, confetti
from sideskins.rehearsal import Look, topdown, push, smooth, _v, unit

CAMPAIGN = 'cq_band'
# A friendly page: rounded heavy title, lower case, a warm night-garage paper; palettes are two stage bulbs.
THEME = dict(font='Poppins-Bold.ttf', wt=None, cap='Figtree.ttf', cwt=650, bg=(17, 15, 20), ink=(250, 244, 232), dim=(162, 152, 144), rule=(54, 48, 54), case='lower', px=1,
             palettes={'garage': ((255, 184, 60), (90, 200, 255)), 'bubblegum': ((255, 110, 170), (110, 230, 160)), 'sunset': ((255, 122, 80), (156, 140, 255))})
# Said like someone running the jam.
SAYS = dict(open=('a jam in the garage.', 'pick who you play with.'), left1=('drummer, you are up.', 'just the {L} for a bit.'), left2=('bass, hands off.', 'let the {L} breathe.'),
            right1=('drums, lay out.', 'bass, your turn.'), right2=('now pass it back and forth.', 'keep up.'), swap2='trade every two beats.', swap1='now every beat.',
            count='everybody drop out.', all='full band. go.', egg=('someone on the {side}', 'never stopped the whole jam.'), ask=('even when it went quiet.', 'look at the rug again.'))

HOPF = 9
SKIN_T = (226, 182, 140)


def starts(a):
    a = np.asarray(a, np.float32); prev = np.concatenate([[-1.0], a[:-1]])
    return np.where((a >= 0) & ((prev < 0) | (a < prev)))[0]


def dim(a):
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32)
    return np.clip(np.dstack([g * 0.40 + 7, g * 0.41 + 7, g * 0.47 + 12]), 0, 255).astype(np.uint8)


def pool(cx, cy, r, col):
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32); d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    k = np.clip(1.25 - d, 0, 1) ** 1.4
    return (k[..., None] * np.array(col, np.float32)).astype(np.uint8)


def P(p):
    return (int(round(p[0])), int(round(p[1])))


class Skin:
    """Left: a drum kit seen from above (shells in the side's colour, brass cymbals); on each drum hit one arm strikes the
    next piece of a little pattern, the piece shakes and rings. Right: a bassist with an amp; on each bass hit the bass
    jolts, its strings wave, the fretting hand jumps to the next note and the amp pushes a ring of sound. On the couch,
    the friend on each side nods with that side. The one who never stops: the dog's white tail, wagging on every beat."""
    RUG = (540, 450); RR = 300
    DSH = ((126, 392), (126, 470))                                   # drummer's shoulders: north (left hand), south (right hand)
    KIT = dict(hihat=((172, 300), 46, 'brass', 0), crash=((302, 284), 62, 'brass', 0), snare=((214, 372), 40, 'head', 0),
               tom=((272, 404), 32, 'head', 1), floor=((216, 520), 50, 'head', 1), ride=((326, 548), 68, 'brass', 1))
    BSH = ((954, 388), (954, 474)); BASS = (884, 404)

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; self.side_e = 1 if egg_side == 'right' else 0; r = random.Random(seed)
        pat = ['snare', 'hihat', 'snare', 'tom', 'hihat', 'floor', 'crash', 'ride']; tail = pat[1:]; r.shuffle(tail); self.pat = [pat[0]] + tail
        self.notes = [r.choice([0.32, 0.42, 0.52, 0.62, 0.74]) for _ in range(8)]
        self.dog = (402, 694, 1) if self.side_e == 0 else (678, 694, -1)
        self.drummer = Look(r, style=r.choice(['beanie', 'cap', 'curly']), long=False); self.bassist = Look(r, style=r.choice(['bun', 'long', 'short']), long=True)
        self.mid = Look(r, shirt=(84, 132, 164)); self.couch = (Look(r, shirt=(196, 90, 80)), Look(r, shirt=(126, 156, 92)))
        self.dancer = Look(r, long=False); self.filmer = Look(r, style='cap')
        self._st = None
        base = self._room()
        rest = base.copy(); self._left(rest, None, None, rest=True); self._right(rest, None, None, rest=True)
        self.dark = dim(rest)
        self.pools = (pool(250, 430, 290, cols[0]), pool(850, 430, 290, cols[1]))
        self.lit = cv2.add(base, cv2.addWeighted(self.pools[0], 0.42, self.pools[1], 0.42, 0))
        self.half = (slice(0, PW // 2), slice(PW // 2, PW))

    # ---- the still parts
    def _room(self):
        rs = np.random.RandomState(self.seed)
        n = cv2.resize(rs.rand(PH // 24, PW // 24).astype(np.float32), (PW, PH), interpolation=cv2.INTER_CUBIC)
        img = np.clip(np.array((70, 70, 74), np.float32) * (0.85 + 0.3 * n)[..., None], 0, 255).astype(np.uint8)
        for y in (250, 560): cv2.line(img, (0, y), (PW, y), (52, 52, 56), 2)
        for x in (270, 810): cv2.line(img, (x, 60), (x, PH), (52, 52, 56), 2)
        for (cx, cy, a, b) in ((140, 700, 60, 30), (960, 150, 46, 22)): cv2.ellipse(img, (cx, cy), (a, b), 20, 0, 360, (58, 58, 62), -1, cv2.LINE_AA)
        cv2.rectangle(img, (0, 0), (PW, 58), (150, 152, 158), -1)                                     # the garage door, shut
        for y in range(8, 58, 12): cv2.line(img, (0, y), (PW, y), (118, 120, 126), 2)
        cv2.rectangle(img, (0, 56), (PW, 62), (40, 40, 44), -1)
        # the rug
        c = self.RUG; R = self.RR
        for k in range(0, 360, 4):
            t = math.radians(k); cv2.line(img, P((c[0] + R * math.cos(t), c[1] + R * math.sin(t))), P((c[0] + (R + 14) * math.cos(t), c[1] + (R + 14) * math.sin(t))), (214, 196, 160), 2, cv2.LINE_AA)
        for rad, col in ((R, (124, 44, 40)), (R - 20, (176, 132, 72)), (R - 30, (104, 36, 34)), (R - 110, (44, 62, 76)), (R - 122, (176, 132, 72)), (R - 132, (118, 42, 38)), (64, (176, 132, 72)), (48, (44, 62, 76))):
            cv2.circle(img, c, rad, col, -1, cv2.LINE_AA)
        for k in range(24):
            t = math.radians(k * 15); cv2.circle(img, P((c[0] + (R - 70) * math.cos(t), c[1] + (R - 70) * math.sin(t))), 11, (176, 132, 72), -1, cv2.LINE_AA)
        # the amp, behind the bassist
        cv2.rectangle(img, (978, 180), (1066, 266), (16, 16, 18), -1); cv2.rectangle(img, (984, 186), (1060, 260), (30, 30, 34), -1)
        cv2.line(img, (1002, 222), (1042, 222), (70, 70, 74), 6); cv2.line(img, (972, 214), (972, 232), (190, 190, 196), 4)
        # the couch and its three friends (the middle one never moves)
        cv2.rectangle(img, (372, 70), (708, 178), (110, 86, 42), -1); cv2.rectangle(img, (372, 70), (708, 100), (132, 104, 52), -1)
        for x0 in (372, 684): cv2.rectangle(img, (x0, 70), (x0 + 24, 178), (132, 104, 52), -1)
        for x0 in (400, 494, 588): cv2.rectangle(img, (x0, 102), (x0 + 92, 174), (156, 124, 62), -1); cv2.rectangle(img, (x0, 102), (x0 + 92, 174), (100, 78, 38), 2)
        for x, shirt, pants in ((446, (196, 90, 80), (60, 70, 100)), (540, (84, 132, 164), (50, 50, 56)), (634, (126, 156, 92), (90, 70, 60))):
            for dx in (-14, 14): cv2.rectangle(img, (x + dx - 9, 140), (x + dx + 9, 214), pants, -1); cv2.ellipse(img, (x + dx, 216), (10, 13), 0, 0, 360, (30, 30, 32), -1, cv2.LINE_AA)
        topdown(img, self.mid, (540, 126), math.pi / 2, 19, hands=((522, 168), (558, 168)))
        for (cx, cy) in ((64, 560), (1040, 318)): cv2.circle(img, (cx, cy + 3), 17, (20, 20, 22), -1, cv2.LINE_AA); cv2.circle(img, (cx, cy), 17, (190, 196, 204), -1, cv2.LINE_AA)
        # the dog lying on the rug (its tail is drawn every frame)
        dx0, dy0, s = self.dog
        for px, py in ((24, -24), (24, 24), (-30, -22), (-30, 22)): cv2.ellipse(img, (dx0 + s * px, dy0 + py), (12, 7), 0, 0, 360, (186, 146, 98), -1, cv2.LINE_AA)
        cv2.ellipse(img, (dx0, dy0), (58, 28), 0, 0, 360, (214, 176, 124), -1, cv2.LINE_AA)
        cv2.ellipse(img, (dx0 - s * 8, dy0 - 4), (28, 14), 0, 0, 360, (190, 150, 102), -1, cv2.LINE_AA)
        hx = dx0 + s * 62; cv2.circle(img, (hx, dy0 - 6), 24, (220, 184, 132), -1, cv2.LINE_AA)
        for ey in (-26, 14): cv2.ellipse(img, (hx - s * 6, dy0 + ey), (11, 8), 0, 0, 360, (128, 86, 52), -1, cv2.LINE_AA)
        cv2.ellipse(img, (hx + s * 22, dy0 - 6), (13, 10), 0, 0, 360, (236, 206, 160), -1, cv2.LINE_AA); cv2.circle(img, (hx + s * 33, dy0 - 6), 5, (30, 24, 22), -1, cv2.LINE_AA)
        return img

    def _head(self, img, c, r, hair):
        cv2.circle(img, (c[0], c[1] + 3), r, (24, 22, 24), -1, cv2.LINE_AA)
        cv2.circle(img, c, r, SKIN_T, -1, cv2.LINE_AA); cv2.circle(img, (c[0], c[1] - 3), r - 3, hair, -1, cv2.LINE_AA)

    # ---- the drummer
    def _piece(self, img, name, shake):
        (x, y), r, kind, _arm = self.KIT[name]; j = shake
        x, y = x + 3 * j * math.sin(17 * j + len(name)), y + 3 * j * math.cos(13 * j)
        if kind == 'brass':
            ry = int(r * (1 - 0.18 * j))
            cv2.ellipse(img, P((x + 3, y + 5)), (r, ry), 0, 0, 360, (30, 28, 30), -1, cv2.LINE_AA)
            cv2.ellipse(img, P((x, y)), (r, ry), 0, 0, 360, (198, 154, 62), -1, cv2.LINE_AA)
            for k in range(2, 7): cv2.ellipse(img, P((x, y)), (int(r * k / 7), int(ry * k / 7)), 0, 0, 360, (220, 176, 82) if k % 2 else (176, 134, 52), 2, cv2.LINE_AA)
            cv2.circle(img, P((x, y)), r // 4, (226, 188, 98), -1, cv2.LINE_AA); cv2.circle(img, P((x, y)), 5, (40, 36, 34), -1, cv2.LINE_AA)
        else:
            cv2.circle(img, P((x + 3, y + 5)), r + 7, (30, 28, 30), -1, cv2.LINE_AA)
            cv2.circle(img, P((x, y)), r + 7, shade(self.cols[0], 0.8), -1, cv2.LINE_AA); cv2.circle(img, P((x, y)), r + 1, (196, 198, 204), -1, cv2.LINE_AA)
            cv2.circle(img, P((x, y)), r - 3, (236, 232, 220), -1, cv2.LINE_AA)
            for k in range(6): t = k * math.pi / 3; cv2.circle(img, P((x + (r + 4) * math.cos(t), y + (r + 4) * math.sin(t))), 3, (210, 212, 218), -1, cv2.LINE_AA)

    def _hand(self, sh, tip):
        sh = np.array(sh, np.float32); tip = np.array(tip, np.float32); return sh + 0.58 * (tip - sh)

    def _arm(self, img, sh, tip, lift, skin):
        sh = np.array(sh, np.float32); tip = np.array(tip, np.float32); hand = self._hand(sh, tip)
        t = tip - (tip - hand) * 0.42 * lift
        cv2.line(img, P(t + (4 + 10 * lift, 6 + 12 * lift)), P(hand + (4, 6)), (34, 30, 30), 5, cv2.LINE_AA)               # its shadow, further off as it rises
        cv2.line(img, P(hand), P(t), (232, 204, 150), 6, cv2.LINE_AA); cv2.circle(img, P(t), 5, (246, 226, 186), -1, cv2.LINE_AA)
        cv2.circle(img, P(hand), 10, skin, -1, cv2.LINE_AA)

    def _left(self, img, i, st, rest=False):
        shirt = (52, 62, 84); hair = (60, 40, 30)
        cv2.rectangle(img, (176, 400), (306, 464), (30, 28, 30), -1)
        cv2.rectangle(img, (172, 396), (302, 460), shade(self.cols[0], 0.8), -1); cv2.rectangle(img, (172, 396), (302, 460), shade(self.cols[0], 0.5), 3)
        cv2.ellipse(img, (302, 428), (8, 32), 0, 0, 360, (232, 228, 216), -1, cv2.LINE_AA)
        shakes = {n: 0.0 for n in self.KIT}; arms = [(self.KIT['snare'][0], 1.0), (self.KIT['tom'][0], 1.0)]; rings = []; nod = 0.0
        if not rest:
            k = int(np.searchsorted(self.SL, i, 'right')) - 1; done = [False, False]
            for q in range(k, max(-1, k - 12), -1):
                name = self.pat[q % len(self.pat)]; arm = self.KIT[name][3]
                if done[arm]: continue
                done[arm] = True; p = (i - int(self.SL[q])) / HOPF
                arms[arm] = (self.KIT[name][0], 1.0 if p >= 1 else max(0.0, p) ** 0.6)
                if p < 1: shakes[name] = 1 - p; rings.append((name, p))
                if all(done): break
            nod = height(at(st, 'L', i, 2))
        cv2.ellipse(img, (118, 432), (24, 26), 0, 0, 360, (40, 38, 40), -1, cv2.LINE_AA)                     # the throne
        for n in ('snare', 'tom', 'floor'): self._piece(img, n, shakes[n])
        for name, p in rings:
            (x, y), r, _k, _a = self.KIT[name]; cv2.circle(img, (x, y), int(r + 10 + 38 * p), shade(self.cols[0], 1.3 * (1 - p)), 3, cv2.LINE_AA)
        for n in ('hihat', 'crash', 'ride'): self._piece(img, n, shakes[n])
        L = self.drummer; hands = [self._hand(self.DSH[1], arms[1][0]), self._hand(self.DSH[0], arms[0][0])]
        topdown(img, L, (126 + 3 * nod, 431), 0.0, 28, hands=hands, nod=nod)
        for a in (0, 1): self._arm(img, self.DSH[a], arms[a][0], arms[a][1], L.skin)
        self._friends(img, 0, i, st, rest)

    def _friends(self, img, side, i, st, rest):
        """The friends on a side: on the couch (nods, claps on the hits), the dancer by the kit or the one filming the bass;
        a cup on the floor whose water rings on the hits. At rest when the side is dark."""
        key = 'LR'[side]; h = 0.0 if rest else height(at(st, key, i, 1)); u = -1.0 if rest else at(st, key, i)
        hit = (1 - u) if 0 <= u <= 1 else 0.0
        if rest: sw = 0.0
        else:
            k = int(np.searchsorted(self.SL if side == 0 else self.SR, i, 'right')) - 1
            sw = 0.0 if k < 0 else (-1 + 2 * smooth(u * 2.2) if 0 <= u <= 1 else 1.0) * (1 if k % 2 else -1)
        cx = (446, 634)[side]; gap = 22 - 15 * hit                                               # the couch friend claps
        topdown(img, self.couch[side], (cx, 126), math.pi / 2, 19, hands=((cx + gap, 160 - 6 * hit), (cx - gap, 160 - 6 * hit)), nod=h)
        cup = ((64, 560), (1040, 318))[side]
        cv2.circle(img, cup, 13, (120, 150, 170), -1, cv2.LINE_AA)
        if hit > 0:
            for q in (0.0, 0.45):
                p = min(1.0, (1 - hit) + q); cv2.circle(img, cup, int(3 + 10 * p), (220, 236, 246), 1, cv2.LINE_AA)
        if side == 0:                                                                            # the dancer by the kit
            c = _v((150 + 10 * sw, 704)); ang = -0.9 + 0.12 * sw; f = _v((math.cos(ang), math.sin(ang))); n = _v((-f[1], f[0]))
            up = 0.0 if rest else 1.0
            hands = (c + f * (14 + 26 * h * up) + n * (30 + 6 * sw), c + f * (14 + 26 * h * up) - n * (30 - 6 * sw)) if up else (c + n * 34 + f * 4, c - n * 34 + f * 4)
            topdown(img, self.dancer, c, ang, 22, hands=hands, nod=h, bends=(-1, 1))
        else:                                                                                    # the friend filming the bassist
            c = _v((1004 + 4 * sw, 664)); ang = -2.35 + 0.05 * sw; f = _v((math.cos(ang), math.sin(ang))); n = _v((-f[1], f[0])); ph = c + f * 44
            topdown(img, self.filmer, c, ang, 22, hands=(ph + n * 13, ph - n * 13), nod=0.3 * h)
            box = np.array([ph + n * 16 + f * 9, ph - n * 16 + f * 9, ph - n * 16 - f * 9, ph + n * 16 - f * 9], np.int32)
            cv2.fillPoly(img, [box], (22, 22, 26), cv2.LINE_AA)
            inner = np.array([ph + n * 13 + f * 6, ph - n * 13 + f * 6, ph - n * 13 - f * 6, ph + n * 13 - f * 6], np.int32)
            cv2.fillPoly(img, [inner], (60, 64, 70) if rest else shade(self.cols[1], 0.7 + 0.5 * hit), cv2.LINE_AA)

    # ---- the bassist
    def _right(self, img, i, st, rest=False):
        i = i or 0; jolt = 0.0; ring = 0.0; note = 0.5; age = 1.0; nod = 0.0
        if not rest:
            k = int(np.searchsorted(self.SR, i, 'right')) - 1; s = int(self.SR[k]) if k >= 0 else -10 ** 6
            age = (i - s) / HOPF; jolt = max(0.0, 1 - age) if k >= 0 else 0.0
            ring = max(math.exp(-(i - s) / 14.0) if k >= 0 else 0.0, 0.3 * float(st['level'][1])); note = self.notes[max(0, k) % len(self.notes)]
            nod = height(at(st, 'R', i, 2))
            if age < 1:
                for q in (0.0, 0.3):
                    p = age - q
                    if 0 <= p < 1: cv2.ellipse(img, (980, 236), (int(50 + 120 * p), int(50 + 120 * p)), 0, 100, 250, shade(self.cols[1], 1.3 * (1 - p)), 4, cv2.LINE_AA)
        a = math.radians(122 + 4 * jolt * math.sin(i * 2.1)); d = np.array((math.cos(a), math.sin(a)), np.float32); n = np.array((-d[1], d[0]), np.float32)
        B = np.array(self.BASS, np.float32) + d * (3 * jolt)
        body = [B + d * (72 * math.cos(t)) + n * (54 * math.sin(t)) * (1.0 if math.cos(t) < 0.3 else 0.8) for t in np.linspace(0, 2 * math.pi, 40)]
        horn = [B + d * 36 + n * 36, B + d * 84 + n * 40, B + d * 52 + n * 8]
        cv2.fillPoly(img, [np.array(body, np.int32) + 4], (28, 26, 28), cv2.LINE_AA)
        cv2.fillPoly(img, [np.array(body, np.int32)], shade(self.cols[1], 0.85), cv2.LINE_AA); cv2.fillPoly(img, [np.array(horn, np.int32)], shade(self.cols[1], 0.85), cv2.LINE_AA)
        cv2.fillPoly(img, [np.array([B - d * 10 + n * 22, B + d * 30 + n * 22, B + d * 30 - n * 10, B - d * 24 - n * 18], np.int32)], (236, 232, 222), cv2.LINE_AA)
        nut, head_end = B + d * 224, B + d * 264
        neck = np.array([B + d * 44 + n * 12, nut + n * 10, nut - n * 10, B + d * 44 - n * 12], np.int32); cv2.fillPoly(img, [neck], (92, 58, 36), cv2.LINE_AA)
        cv2.fillPoly(img, [np.array([nut + n * 10, head_end + n * 14, head_end - n * 8, nut - n * 10], np.int32)], (40, 30, 28), cv2.LINE_AA)
        for q in range(4): cv2.circle(img, P(nut + d * (8 + 9 * q) + n * (16 if q % 2 else -16)), 5, (210, 210, 216), -1, cv2.LINE_AA)
        cv2.rectangle(img, P(B - d * 2 - n * 12), P(B + d * 6 + n * 12), (20, 20, 22), -1)
        fret = B + d * (50 + 150 * note); bridge = B - d * 26
        for q, off in enumerate((-6, -2, 2, 6)):
            a0 = bridge + n * off; a1 = nut + n * off * 0.8
            if q == 1 and ring > 0.02:
                ts = np.linspace(0, 1, 40)[:, None]; env = np.sin(np.pi * ts); L = float(np.linalg.norm(fret - bridge))
                pts = bridge + n * off + (fret - bridge) * ts + n * (7 * ring * env * np.sin(ts * L / 14.0 + i * 2.4))
                cv2.polylines(img, [pts.astype(np.int32)], False, shade(self.cols[1], 1.4), 3, cv2.LINE_AA); cv2.line(img, P(fret + n * off), P(a1), (220, 220, 226), 2, cv2.LINE_AA)
            else: cv2.line(img, P(a0), P(a1), (220, 220, 226), 2, cv2.LINE_AA)
        pluck = B - d * 14 + n * (-4 + 12 * jolt)
        jack = B + d * -40 + n * -30; amp = np.array((978, 266), np.float32); mid = (jack + amp) / 2 + np.array((18 * jolt, 30), np.float32)   # the cable, kicked by the notes
        tt = np.linspace(0, 1, 20)[:, None]; pts = ((1 - tt) ** 2 * jack + 2 * (1 - tt) * tt * mid + tt ** 2 * amp).astype(np.int32)
        cv2.polylines(img, [pts], False, (20, 20, 22), 4, cv2.LINE_AA)
        topdown(img, self.bassist, (954 - 4 * nod, 431), math.pi, 28, hands=(pluck, fret + n * 6), nod=nod)
        self._friends(img, 1, i, st, rest)

    # ---- the dog's tail
    def tail(self, i, st):
        k = int(np.searchsorted(self.SE, i, 'right')) - 1; u = at(st, 'E', i)
        f = 1.0 if not (0.0 <= u <= 1.0) else 3 * u * u - 2 * u ** 3
        w = 40 * math.cos(math.pi * (k + f)); dx0, dy0, s = self.dog; base = np.array((dx0 - s * 54, dy0), np.float32); pts = [base]
        for j in range(1, 7):
            t = math.radians(w * (0.5 + 0.12 * j)); step = np.array((-s * math.cos(t), math.sin(t)), np.float32) * 9; pts.append(pts[-1] + step)
        return np.array(pts)

    def draw(self, i, st):
        if self._st is None: self.SL, self.SR, self.SE = (starts(st['u'][k]) for k in ('L', 'R', 'E')); self._st = True
        img = self.lit.copy()
        for side in (0, 1):
            sl = self.half[side]
            if not st['on'][side]: img[:, sl] = self.dark[:, sl]; continue
            fl = float(st['flash'][side])
            if fl > 0.02: img[:, sl] = cv2.addWeighted(img[:, sl], 1.0, self.pools[side][:, sl], 0.4 * fl, 0)
            (self._left if side == 0 else self._right)(img, i, st)
            if fl > 0.02: img[:, sl] = push(np.ascontiguousarray(img[:, sl]), 0.02 * fl, (270, 430))
        t = self.tail(i, st).astype(np.int32)
        cv2.polylines(img, [t], False, (150, 150, 150), 14, cv2.LINE_AA); cv2.polylines(img, [t], False, (250, 250, 250), 10, cv2.LINE_AA)
        confetti(img, st, self.cols, self.seed)
        return img

    def egg(self, i, st):
        if self._st is None: self.SL, self.SR, self.SE = (starts(st['u'][k]) for k in ('L', 'R', 'E')); self._st = True
        x, y = self.tail(i, st)[-1]; return (int(x), int(y) - 8)
