"""`pads` (campaign cq_band): The beat being made on a desk, seen from above: a pad controller on the left whose pads
light on the drums' hits, a little bass synth on the right whose keys go down and whose knobs turn on the bass's notes.
Two hands finger-drum the pads, one plays the keys and one rides a knob; a friend leans over the desk nodding, another
films it on a phone, and the coffee ripples on the hits. A part not heard is its machine switched off and the hands and
people on that side are still. The one who never stops: the sequencer's step light, walking every beat."""
import math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, height, at, shade, confetti
from sideskins.rehearsal import Look, topdown, push, smooth, _v, unit, rot, P

CAMPAIGN = 'cq_band'
# A bedroom-studio desk at night: condensed labels like the print on gear, mono captions in capitals, near-black paper;
# the palettes are the backlit pad colours of a beat machine (the pads' colour, the synth's).
THEME = dict(font='BarlowCondensed-Medium.ttf', wt=None, cap='DejaVuSansMono-Bold.ttf', cwt=None, bg=(11, 12, 15), ink=(236, 238, 242), dim=(128, 134, 146), rule=(40, 44, 52), case='upper', px=1,
             palettes={'neon': ((255, 60, 170), (70, 230, 255)), 'acid': ((170, 255, 60), (255, 130, 40)), 'ice': ((120, 160, 255), (255, 226, 90))})
# Said the way you talk yourself through making a beat.
SAYS = dict(open=('Two hands on the desk.', 'Play only what lights up.'), left1=('Pads first.', 'Left hand plays the {L}.'), left2=('Right hand, wait.', 'Keys stay up.'),
            right1=('Lift off the pads.', 'Right hand, the {R} line.'), right2=('Now trade hands.', 'It gets faster.'), swap2='Pads, keys, two beats.', swap1='One beat a hand.',
            count='Hands off. Stop.', all='DROP IT IN.', egg=('One step light on the {side}', 'kept walking the whole time.'), ask=('Watch it in the silence.', 'It never stopped.'))

HW = PW // 2
BODY = (30, 31, 36); EDGE = (16, 16, 19); RUBBER = (58, 60, 66)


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

    def recent(self, key, i, n=3):
        """The last n hits of side `key` at frame i: [(hit number, frames since it)], newest first."""
        h = self.hits[key]; k = int(np.searchsorted(h, i, 'right')) - 1
        return [(q, i - int(h[q])) for q in range(k, max(-1, k - n), -1)]


def rbox(d, x0, y0, x1, y1, r, col):
    cv2.rectangle(d, (x0 + r, y0), (x1 - r, y1), col, -1); cv2.rectangle(d, (x0, y0 + r), (x1, y1 - r), col, -1)
    for x, y in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)): cv2.circle(d, (x, y), r, col, -1, cv2.LINE_AA)


class Skin:
    """A desk from above. Left: a pad controller, sixteen rubber pads; on each of the drums' hits a pad (kick low, snare
    and hats higher) lights up and glows out. Right: a small bass synth; on each bass note its key goes down in colour,
    the cutoff and resonance knobs swing and the screen draws the note's wave. A machine whose part is not heard is
    switched off: grey, dark, still. The step light of the sequencer, white, walks one step every beat on the device of
    its side, whatever else happens."""
    PAD0, PADS, PADG = (70, 318), 88, 16
    KEYS = (50, 490, 478, 724)

    def __init__(self, seed, cols, egg_side):
        self.cols = [tuple(int(c) for c in col) for col in cols]; self.seed = seed; self.eside = 1 if egg_side == 'right' else 0
        r = random.Random(seed * 11 + 5)
        kick, snare, hats = [12, 13], [9, 10], [4, 5, 6, 7, 0, 1, 2, 3]
        self.pat = [r.choice(kick), r.choice(hats), r.choice(snare), r.choice(hats), r.choice(kick), r.choice(kick), r.choice(snare), r.choice(hats + [14, 15, 8, 11])]
        self.line = [r.choice([0, 0, 7, 5, 3, 7 + 12, 12, 10]) for _ in range(8)]; self.line[0] = 0
        self.f_lab = ImageFont.truetype(os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf'), 15)
        # the step row: eight LEDs on each device; on the egg's side it is the sequencer, on the other a level meter
        self.leds = [[(96 + 50 * k, 278) for k in range(8)], [(88 + 50 * k, 288) for k in range(8)]]
        self.skin = r.choice([(232, 186, 146), (204, 148, 104), (150, 98, 66), (110, 72, 52)]); self.sleeve = r.choice([(46, 48, 58), (120, 50, 60), (60, 90, 120), (70, 100, 80)])
        self.friends = (Look(r, style=r.choice(['curly', 'bun', 'beanie'])), Look(r, style='cap'))
        self.clock = Clock(); self.static = [self._desk(s) for s in (0, 1)]; self.off = [None, None]
        y = np.arange(PH, dtype=np.float32)[:, None]; x = np.arange(HW, dtype=np.float32)[None, :]
        m = 0.42 + 0.7 * np.exp(-((x - HW / 2) ** 2 + (y - 300) ** 2) / (2 * 340.0 ** 2))
        self.light = (np.clip(m, 0, 1) * 255).astype(np.uint8)[:, :, None].repeat(3, 2)
        self.tint = [(m[:, :, None] * np.array(c, np.float32) * 0.13).astype(np.uint8) for c in self.cols]

    # ---- the desk and the two machines, drawn once a half (in the half's own pixels)
    def _desk(self, side):
        r = random.Random(self.seed * 3 + side); d = np.zeros((PH, HW, 3), np.uint8); d[:] = (54, 38, 30)
        for k in range(46):                                                            # walnut grain
            y = r.uniform(-20, PH + 20); a = r.uniform(3, 12); ph = r.uniform(0, 6.3); col = shade((54, 38, 30), r.uniform(0.75, 1.2))
            xs = np.arange(0, HW + 20, 20); pts = np.stack([xs, y + a * np.sin(xs / r.uniform(60, 140) + ph)], 1).astype(np.int32)
            cv2.polylines(d, [pts], False, col, r.choice([1, 2, 3]), cv2.LINE_AA)
        if side == 0:
            cv2.line(d, (270, 0), (270, 140), EDGE, 9, cv2.LINE_AA)                     # the USB cable, off the top
            sh = d.copy(); rbox(sh, 44, 150, 506, 736, 28, (20, 14, 12)); d = cv2.addWeighted(sh, 0.6, d, 0.4, 0)
            rbox(d, 36, 140, 498, 726, 26, EDGE); rbox(d, 40, 144, 494, 720, 24, BODY)
            cv2.rectangle(d, (66, 172), (236, 240), (12, 14, 16), -1)                   # its screen
            for k in range(4): cv2.circle(d, (284 + 52 * k, 206), 20, (14, 14, 16), -1, cv2.LINE_AA); cv2.circle(d, (284 + 52 * k, 206), 16, (52, 54, 60), -1, cv2.LINE_AA)
            x0, y0 = self.PAD0
            for q in range(16):
                gx, gy = q % 4, q // 4; px, py = x0 + gx * (self.PADS + self.PADG), y0 + gy * (self.PADS + self.PADG)
                rbox(d, px - 3, py - 3, px + self.PADS + 3, py + self.PADS + 3, 12, (14, 14, 16))
        else:
            cv2.line(d, (440, 0), (440, 120), EDGE, 9, cv2.LINE_AA)
            sh = d.copy(); rbox(sh, 34, 132, 516, 746, 24, (20, 14, 12)); d = cv2.addWeighted(sh, 0.6, d, 0.4, 0)
            rbox(d, 26, 122, 508, 736, 22, EDGE); rbox(d, 30, 126, 504, 732, 20, (44, 44, 50))
            cv2.rectangle(d, (60, 160), (260, 250), (10, 12, 14), -1)                   # its screen
            for k in range(4): cv2.circle(d, (90 + 116 * k, 380), 40, (14, 14, 16), -1, cv2.LINE_AA)
            for k in range(3): cv2.circle(d, (318 + 66 * k, 205), 18, (14, 14, 16), -1, cv2.LINE_AA); cv2.circle(d, (318 + 66 * k, 205), 14, (70, 72, 78), -1, cv2.LINE_AA)
            x0, x1, y0, y1 = self.KEYS; cv2.rectangle(d, (x0 - 6, y0 - 10), (x1 + 6, y1 + 6), (12, 12, 14), -1)
        for (x, y) in self.leds[side]: cv2.circle(d, (x, y), 10, (14, 14, 16), -1, cv2.LINE_AA); cv2.circle(d, (x, y), 7, (40, 40, 44), -1, cv2.LINE_AA)
        im = Image.fromarray(d); dr = ImageDraw.Draw(im); lab = (150, 152, 160)
        if side == 0:
            dr.text((66, 248), 'STEP' if self.eside == 0 else 'LEVEL', font=self.f_lab, fill=lab); dr.text((68, 150), 'PAD BANK A', font=self.f_lab, fill=lab)
            for k, t in enumerate(('VOL', 'SWG', 'TUNE', 'DCY')): dr.text((284 + 52 * k - dr.textlength(t, font=self.f_lab) / 2, 230), t, font=self.f_lab, fill=lab)
        else:
            dr.text((60, 258), 'STEP' if self.eside == 1 else 'LEVEL', font=self.f_lab, fill=lab); dr.text((62, 134), 'MONO BASS', font=self.f_lab, fill=lab)
            for k, t in enumerate(('CUTOFF', 'RES', 'ENV', 'DRIVE')): dr.text((90 + 116 * k - dr.textlength(t, font=self.f_lab) / 2, 428), t, font=self.f_lab, fill=lab)
            for k, t in enumerate(('OCT', 'GLIDE', 'VOL')): dr.text((318 + 66 * k - dr.textlength(t, font=self.f_lab) / 2, 228), t, font=self.f_lab, fill=lab)
        return np.asarray(im).copy()

    # ---- what moves
    def _pads(self, d, i, st, live):
        c = self.cols[0]; x0, y0 = self.PAD0; light = np.zeros(16, np.float32)
        if live:
            for k, age in self.clock.recent('L', i, 4):
                if age >= 0: light[self.pat[k % 8]] = max(light[self.pat[k % 8]], math.exp(-age / 5.0))
        glow = np.zeros((PH // 4, HW // 4, 3), np.uint8)
        for q in range(16):
            gx, gy = q % 4, q // 4; px, py = x0 + gx * (self.PADS + self.PADG), y0 + gy * (self.PADS + self.PADG); v = float(light[q])
            if not live: col = RUBBER
            else: col = tuple(int(a + (b - a) * v) for a, b in zip(shade(c, 0.3), c)); col = tuple(int(x + (255 - x) * 0.35 * v * v) for x in col)
            inset = int(4 * v); rbox(d, px + inset, py + inset, px + self.PADS - inset, py + self.PADS - inset, 10, col)
            if live: cv2.line(d, (px + 12, py + 8), (px + self.PADS - 12, py + 8), shade(col, 1.25), 2, cv2.LINE_AA)
            if v > 0.05: rbox(glow, (px - 8) // 4, (py - 8) // 4, (px + self.PADS + 8) // 4, (py + self.PADS + 8) // 4, 5, shade(c, v))
        if live:
            for k in range(4):                                                          # the knobs (they turn with the level)
                a = math.radians(135 + 270 * min(1.0, 0.15 + 0.15 * k + 0.4 * float(st['level'][0]))); x, y = 284 + 52 * k, 206
                cv2.line(d, (x, y), (int(x + 13 * math.cos(a)), int(y + 13 * math.sin(a))), (230, 230, 236), 3, cv2.LINE_AA)
            k = self.clock.recent('L', i, 1); n = k[0][0] if k and k[0][0] >= 0 else 0
            cv2.putText(d, 'PAD %02d' % (self.pat[n % 8] + 1), (78, 216), cv2.FONT_HERSHEY_DUPLEX, 0.95, shade(c, 1.1), 2, cv2.LINE_AA)
        else:
            for k in range(4): x, y = 284 + 52 * k, 206; cv2.line(d, (x, y), (x - 9, y + 9), (90, 90, 96), 3, cv2.LINE_AA)
        return glow

    def _synth(self, d, i, st, live):
        c = self.cols[1]; u = at(st, 'R', i) if live else -1.0; rec = self.clock.recent('R', i, 1) if live else []
        hit = (1 - u) if (rec and rec[0][0] >= 0 and 0 <= u <= 1) else 0.0; note = self.line[rec[0][0] % 8] if hit else -1
        x0, x1, y0, y1 = self.KEYS; n = 14; w = (x1 - x0) / n; glow = np.zeros((PH // 4, HW // 4, 3), np.uint8)
        WHITE = [0, 2, 4, 5, 7, 9, 11]; BLACKS = {1: 0, 3: 1, 6: 3, 8: 4, 10: 5}
        for k in range(n):                                                              # the white keys
            semi = 12 * (k // 7) + WHITE[k % 7]; down = semi == note
            col = (shade(c, 0.85 + 0.3 * hit) if down else (226, 226, 222)) if live else (226, 226, 222)
            xa = int(x0 + k * w) + 1; xb = int(x0 + (k + 1) * w) - 1
            cv2.rectangle(d, (xa, y0), (xb, y1 - (0 if down else 8)), col, -1)
            if not down: cv2.rectangle(d, (xa, y1 - 8), (xb, y1), (150, 150, 146), -1)
            if down: rbox(glow, xa // 4 - 2, y0 // 4, xb // 4 + 2, y1 // 4 + 2, 2, c)
        for k in range(n):
            if k % 7 not in BLACKS.values(): continue
            semi = 12 * (k // 7) + WHITE[k % 7] + 1; down = semi == note
            xa = int(x0 + (k + 1) * w - w * 0.32); xb = int(x0 + (k + 1) * w + w * 0.32); yb = int(y0 + (y1 - y0) * 0.6)
            cv2.rectangle(d, (xa, y0), (xb, yb), (shade(c, 0.9) if down and live else (24, 24, 26)), -1)
            cv2.rectangle(d, (xa + 3, yb - (4 if down else 12)), (xb - 3, yb - 3), (70, 70, 74) if not down else shade(c, 1.2), -1)
        h = height(u) if live else 0.0; lv = float(st['level'][1]) if live else 0.0
        turns = (0.25 + 0.55 * hit, 0.2 + 0.5 * h, 0.4 + 0.3 * lv, 0.35 + 0.25 * hit)   # cutoff and env swing on the note
        for k, v in enumerate(turns):
            x, y = 90 + 116 * k, 380; a0 = math.radians(135); a = a0 + math.radians(270) * (v if live else 0.15)
            cv2.circle(d, (x, y), 34, (58, 60, 66) if live else (56, 56, 60), -1, cv2.LINE_AA); cv2.circle(d, (x, y), 26, (40, 42, 46), -1, cv2.LINE_AA)
            if live: cv2.ellipse(d, (x, y), (38, 38), 0, 135, math.degrees(a), shade(c, 1.0), 4, cv2.LINE_AA)
            cv2.line(d, (x, y), (int(x + 24 * math.cos(a)), int(y + 24 * math.sin(a))), (236, 236, 240), 4, cv2.LINE_AA)
        if live:                                                                        # the screen draws the note's wave
            xs = np.arange(66, 255, 3, dtype=np.float32); ph = (xs - 66) / 189 * 2 * math.pi * (2 + max(0, note) / 6.0)
            amp = 8 + 30 * hit; ys = 205 - amp * (((ph / math.pi) % 2) - 1)
            cv2.polylines(d, [np.stack([xs, ys], 1).astype(np.int32)], False, c, 2, cv2.LINE_AA)
        return glow

    def side(self, s, i, st):
        if not st['on'][s]:
            if self.off[s] is None:
                d = self.static[s].copy(); (self._pads if s == 0 else self._synth)(d, i, st, False); self._people(d, s, i, st, False)
                g = cv2.cvtColor(d, cv2.COLOR_RGB2GRAY); g = cv2.convertScaleAbs(g, alpha=0.42, beta=6)
                self.off[s] = np.dstack([g, g, cv2.add(g, 4)])
            return self.off[s]
        d = self.static[s].copy(); glow = (self._pads if s == 0 else self._synth)(d, i, st, True); fl = float(st['flash'][s]); self._people(d, s, i, st, True)
        c = self.cols[s]
        for k, (x, y) in enumerate(self.leds[s]):                                       # the other side's row: a level meter
            if s != self.eside and k < int(round(8 * min(1.0, float(st['level'][s]) * 1.2))): cv2.circle(d, (x, y), 7, c, -1, cv2.LINE_AA)
        d = cv2.multiply(d, self.light, scale=1 / 255.0); d = cv2.add(d, cv2.convertScaleAbs(self.tint[s], alpha=0.8 + 1.2 * fl))
        g = cv2.resize(cv2.GaussianBlur(glow, (0, 0), 4), (HW, PH)); d = cv2.add(d, cv2.convertScaleAbs(g, alpha=0.9))
        return push(d, 0.02 * fl, (HW // 2, 430))

    # ---- the people
    def pad_xy(self, q):
        x0, y0 = self.PAD0; return _v((x0 + (q % 4) * (self.PADS + self.PADG) + self.PADS / 2, y0 + (q // 4) * (self.PADS + self.PADG) + self.PADS / 2))

    def key_xy(self, semi):
        x0, x1, y0, y1 = self.KEYS; w = (x1 - x0) / 14; o, r = divmod(max(0, semi), 12); WHITE = [0, 2, 4, 5, 7, 9, 11]
        if r in WHITE: return _v((x0 + (o * 7 + WHITE.index(r) + 0.5) * w, y1 - 46))
        return _v((x0 + (o * 7 + WHITE.index(r - 1) + 1) * w, y0 + (y1 - y0) * 0.42))

    def hand(self, d, base, tip, lift=0.0, curl=1.0):
        """A hand from above coming in from the bottom of the desk: the index finger on `tip`, higher (bigger, its shadow
        further off) as `lift` goes to 1."""
        base = _v(base); tip = _v(tip); v = unit(tip - base); n = _v((-v[1], v[0])); k = 1.0 + 0.16 * lift; skin = self.skin
        tip = tip + v * 6 * lift; palm = tip - v * 62 * k; wrist = tip - v * 100 * k; off = _v((10, 16)) * (1 + 2.2 * lift); a = math.degrees(math.atan2(v[1], v[0]))
        cv2.line(d, P(base + off), P(wrist + off), (10, 8, 8), int(54 * k), cv2.LINE_AA); cv2.ellipse(d, P(palm + off), (int(38 * k), int(32 * k)), a, 0, 360, (10, 8, 8), -1, cv2.LINE_AA)
        cv2.line(d, P(base), P(wrist), self.sleeve, int(56 * k), cv2.LINE_AA); cv2.line(d, P(wrist - v * 8), P(wrist + v * 18), shade(skin, 0.86), int(40 * k), cv2.LINE_AA)
        fingers = ((-22, 34 * curl), (-7, None), (8, 40 * curl), (22, 32 * curl))
        for dx, L in fingers:
            root = palm + n * dx * k + v * 18 * k; end = tip if L is None else root + v * L * k
            cv2.line(d, P(root), P(end), shade(skin, 0.82), int(15 * k), cv2.LINE_AA); cv2.line(d, P(root), P(end - v * 2), skin, int(12 * k), cv2.LINE_AA)
        cv2.ellipse(d, P(palm), (int(36 * k), int(31 * k)), a, 0, 360, shade(skin, 0.85), -1, cv2.LINE_AA)
        cv2.ellipse(d, P(palm - n * 2 - v * 2), (int(32 * k), int(27 * k)), a, 0, 360, skin, -1, cv2.LINE_AA)
        th = palm + n * 34 * k - v * 6 * k; cv2.line(d, P(th), P(th + v * 26 * k + n * 6 * k), skin, int(14 * k), cv2.LINE_AA)
        cv2.circle(d, P(tip - v * 3), int(4 * k), shade(skin, 1.15), -1, cv2.LINE_AA)

    def _people(self, d, s, i, st, live):
        c = self.cols[s]; key = 'LR'[s]; h = height(at(st, key, i, 1)) if live else 0.0; u = at(st, key, i) if live else -1.0
        hit = (1 - u) if 0 <= u <= 1 else 0.0
        if s == 0:
            cup = _v((462, 74)); cv2.circle(d, P(cup + _v((5, 7))), 30, (20, 14, 12), -1, cv2.LINE_AA); cv2.circle(d, P(cup), 30, (214, 206, 190), -1, cv2.LINE_AA)
            cv2.ellipse(d, P(cup + _v((32, 4))), (12, 8), 0, -90, 90, (214, 206, 190), 5, cv2.LINE_AA); cv2.circle(d, P(cup), 23, (70, 42, 26), -1, cv2.LINE_AA)
            if hit > 0:
                for q in (0.0, 0.45):
                    p = min(1.0, (1 - hit) + q); cv2.circle(d, P(cup), int(4 + 17 * p), (140, 100, 70), 1, cv2.LINE_AA)
            f = self.friends[0]; c0 = _v((140, 40)); topdown(d, f, c0, math.pi / 2 - 0.15, 34, hands=(c0 + _v((-40, 72)), c0 + _v((44, 70))), nod=h)
            last = {0: (13, 9.0), 1: (14, 9.0)}                                         # two hands, the left two columns and the right two
            if live:
                for k, age in self.clock.recent('L', i, 6):
                    if k < 0: continue
                    q = self.pat[k % 8]; side = 0 if q % 4 < 2 else 1
                    if last[side][1] >= 9.0: last[side] = (q, age / 9.0)
            for side, base in ((0, (40, 880)), (1, (470, 890))):
                q, age = last[side]; lift = 0.55 if not live else smooth(age * 1.5)
                self.hand(d, base, self.pad_xy(q) + _v((0, 10)), lift)
        else:
            f = self.friends[1]; c0 = _v((404, 34)); ph = c0 + _v((-6 + 6 * h, 74))
            topdown(d, f, c0, math.pi / 2 + 0.1, 32, hands=(ph + _v((22, -4)), ph + _v((-22, -4))), nod=0.4 * h)
            box = [ph + _v((-26, -16)), ph + _v((26, 16))]
            cv2.rectangle(d, P(box[0] + _v((5, 7))), P(box[1] + _v((5, 7))), (12, 10, 10), -1); cv2.rectangle(d, P(box[0]), P(box[1]), (24, 24, 28), -1)
            cv2.rectangle(d, P(box[0] + _v((4, 4))), P(box[1] - _v((4, 4))), shade(c, 0.55 + 0.5 * hit) if live else (52, 54, 60), -1)
            if live: cv2.circle(d, P(ph + _v((16, -8))), 3, (240, 70, 60), -1, cv2.LINE_AA)
            rec = self.clock.recent('R', i, 1) if live else []
            note = self.line[rec[0][0] % 8] if rec and rec[0][0] >= 0 else 0
            lift = 0.55 if not live else (smooth((1 - hit) * 1.5) if hit else 1.0)
            self.hand(d, (170, 900), self.key_xy(note), lift)
            turn = 0.5 * hit if live else 0.0; kn = _v((438, 380))
            self.hand(d, (600, 870), kn + rot(_v((-6, 22)), turn), 0.25 if live else 0.4, curl=0.7)

    def step(self, i):
        b = self.clock.beat(i); return int(math.floor(b)) % 8, b - math.floor(b)

    def draw(self, i, st):
        self.clock.need(st); img = np.empty((PH, PW, 3), np.uint8)
        img[:, :HW] = self.side(0, i, st); img[:, HW:] = self.side(1, i, st)
        k, f = self.step(i); x, y = self.leds[self.eside][k]; x += HW * self.eside           # the step light, white, every beat
        e = height(at(st, 'E', i)); cv2.circle(img, (x, y), int(11 + 5 * e), (120, 120, 124), 2, cv2.LINE_AA)
        cv2.circle(img, (x, y), 8, (255, 255, 255), -1, cv2.LINE_AA)
        confetti(img, st, self.cols, self.seed)
        return img

    def egg(self, i, st):
        self.clock.need(st); k, f = self.step(i); x, y = self.leds[self.eside][k]; return (x + HW * self.eside, y - 12)
