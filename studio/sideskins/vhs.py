"""`vhs` (campaign nostalgia): A room nobody is in, on a tape: two racks of old television sets either side of a doorway.
A rack plays only on its part: its tube lights come on, its screens glow and trace the hits, its sets jump on their shelves,
and its half of the tape crawls with noise. The other rack is a paused picture with the lights out. One set has a white
screen and never stops. No brand, no channel, no programme: a set is a box, a tube, two knobs and a speaker."""
import math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, OFF, height, at, shade, confetti

CAMPAIGN = 'nostalgia'
# the page is the VCR's own blue screen with its block capitals; the colours are the account's rooms: the rink's neon
# carpet, the play place's ball pit, the doorway at dusk
THEME = dict(font='DejaVuSansMono-Bold.ttf', wt=None, cap='DejaVuSansMono-Bold.ttf', cwt=None, bg=(16, 22, 138), ink=(242, 242, 242), dim=(150, 158, 232), rule=(58, 68, 190), case='upper', px=2,
             palettes={'rink': ((255, 84, 170), (70, 235, 240)), 'playplace': ((255, 214, 60), (255, 108, 70)), 'dusk': ((255, 165, 70), (110, 240, 190))})
# said the way a VCR says things; the members are sets, so they play, pause and are switched off
SAYS = dict(open=('pick a rack of sets.', 'yours only plays its own part.'), left1=('left rack, press play.', 'you get the {L}.'), left2=('right rack, stay off.', 'no signal yet.'),
            right1=('left rack, pause.', 'right rack, the {R} is yours.'), right2=('that was slow motion.', 'now fast forward.'), swap2='two beats a rack.', swap1='one beat a rack.',
            count='pause. every set holds.', all='play all.', egg=('one set on the {side}', 'was never switched off.'), ask=('rewind to the pause.', 'it was still playing.'))

SW, SH, TOP = 96, 90, 26                            # a set's box, and the room above it in its sprite for the aerial
ROWS = (216, 348, 480, 612)                         # the shelves (where the sets' feet are)
X0 = (28, 632); CELL = 105                          # where each rack starts; a set every CELL
WALL0, WALL1 = 74, 640                              # the back wall, between ceiling and floor
DOOR = (472, 300, 608, 640)
HOP = 24                                            # pixels a set leaves its shelf
MON = ('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC')


def _mix(a, b, k):
    return tuple(int(round(x * (1 - k) + y * k)) for x, y in zip(a, b))


def _grey(c, k):
    g = 0.3 * c[0] + 0.5 * c[1] + 0.2 * c[2]
    return tuple(int(g * k + 6) for _ in range(3))


class Skin:
    """The room is painted three times a half (lights out; on; on a hit) and never moves. Each set is a sprite pasted where
    its hop puts it, its tube filled each frame. Then the half goes through the tape: colour bleed, soft edges, noise that
    only crawls while the half plays, a tracking tear on its hardest hits, scan lines."""

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; r = random.Random(seed); self.sets = []
        self.mono = ImageFont.truetype(os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf'), 34)
        for side in (0, 1):
            for row in range(4):
                for c in range(4):
                    self.sets.append(dict(side=side, row=row, x=X0[side] + c * CELL + 4, y=ROWS[row] - SH, lag=r.choice([0, 0, 1, 1, 2]), gain=r.uniform(0.75, 1.0), ph=r.uniform(0, 6.3), waves=r.choice([2, 3, 3, 4]),
                                          body=r.choice([(190, 180, 160), (190, 180, 160), (66, 62, 64), (128, 90, 60), (150, 152, 150)]), wide=r.random() < 0.4, ears=row == 0 and r.random() < 0.5, egg=False))
        want = 1 if egg_side == 'right' else 0
        e = next(s for s in self.sets if s['side'] == want and s['row'] == 1 and s['x'] == X0[want] + (2 if want else 1) * CELL + 4); e.update(egg=True, lag=0, gain=1.0, body=(66, 62, 64)); self.e = e
        for s in self.sets: self.sprite(s)
        self.bg = [[self.room(side, state) for state in range(3)] for side in (0, 1)]
        g = np.random.default_rng(seed + 5); hw = PW // 2; self.npos, self.nneg = [], []           # six fields of tape noise; a half that is not playing keeps the first
        for k in range(6):
            n = cv2.resize(g.normal(0, 7.5, (PH // 2, hw // 2)).astype(np.float32), (hw, PH), interpolation=cv2.INTER_LINEAR)
            self.npos.append(np.repeat(np.clip(n, 0, 255).astype(np.uint8)[..., None], 3, 2)); self.nneg.append(np.repeat(np.clip(-n, 0, 255).astype(np.uint8)[..., None], 3, 2))
        self.osd = {k: self.label(k) for k in ('PLAY', 'PAUSE')}
        year = 1994 + seed % 8; self.stamp = self.text(['%s %02d %d' % (MON[(seed * 7) % 12], 1 + (seed * 13) % 28, year), 'PM %d:%02d' % (1 + seed % 9, (seed * 17) % 60)])

    # ---- the type the machine and the camera put over the picture
    def text(self, rows):
        im = Image.new('L', (420, 44 * len(rows)), 0); d = ImageDraw.Draw(im)
        for k, s in enumerate(rows): d.text((2, 2 + 44 * k), s, font=self.mono, fill=255)
        return np.asarray(im).copy()

    def label(self, kind):
        m = self.text([kind]); x = int(self.mono.getlength(kind)) + 18
        if kind == 'PLAY': cv2.fillPoly(m, [np.array([(x, 9), (x + 24, 22), (x, 35)], np.int32)], 255, cv2.LINE_AA)
        else: cv2.rectangle(m, (x, 9), (x + 7, 35), 255, -1); cv2.rectangle(m, (x + 14, 9), (x + 21, 35), 255, -1)
        return m

    def put(self, img, m, x, y):
        roi = img[y:y + m.shape[0], x:x + m.shape[1]]; k = m[..., None].astype(np.uint16)
        roi[:] = ((roi * (255 - k) + 240 * k) // 255).astype(np.uint8)

    # ---- one set
    def sprite(self, s):
        H = TOP + SH; shape = np.zeros((H, SW), np.uint8); cv2.rectangle(shape, (4, TOP + 6), (SW - 5, H - 7), 255, -1)
        cv2.rectangle(shape, (0, TOP + 8), (SW - 1, H - 9), 255, -1)
        for cx, cy in ((7, TOP + 7), (SW - 8, TOP + 7), (7, H - 12), (SW - 8, H - 12)): cv2.circle(shape, (cx, cy), 7, 255, -1)
        cv2.rectangle(shape, (10, H - 6), (22, H - 1), 255, -1); cv2.rectangle(shape, (SW - 23, H - 6), (SW - 11, H - 1), 255, -1)       # feet
        if s['ears']: cv2.line(shape, (SW // 2, TOP + 2), (SW // 2 - 26, 2), 255, 2); cv2.line(shape, (SW // 2, TOP + 2), (SW // 2 + 26, 2), 255, 2); cv2.circle(shape, (SW // 2, TOP), 5, 255, -1)
        scr = (9, TOP + 9, 87, TOP + 64) if s['wide'] else (8, TOP + 10, 70, TOP + 78)           # the tube: wide with the knobs under it, or square with them beside it
        glass = np.zeros((H, SW), np.uint8); cv2.rectangle(glass, (scr[0] + 5, scr[1]), (scr[2] - 5, scr[3]), 255, -1); cv2.rectangle(glass, (scr[0], scr[1] + 5), (scr[2], scr[3] - 5), 255, -1)
        for cx, cy in ((scr[0] + 5, scr[1] + 5), (scr[2] - 5, scr[1] + 5), (scr[0] + 5, scr[3] - 5), (scr[2] - 5, scr[3] - 5)): cv2.circle(glass, (cx, cy), 5, 255, -1)
        s['shape'] = shape; s['scr'] = scr; y0, y1, x0, x1 = scr[1], scr[3] + 1, scr[0], scr[2] + 1; s['gmask'] = np.ascontiguousarray(glass[y0:y1, x0:x1])
        yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0].astype(np.float32); cx, cy = (x1 - x0) / 2, (y1 - y0) / 2
        tube = 1.0 - 0.42 * (((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2) / 2; tube[1::3] *= 0.84                                  # brighter in the middle; its own lines
        s['tube'] = tube[..., None].astype(np.float32)
        s['im'] = []
        for state in range(2):                                                                     # the box with the room's lights out, and with them on
            body = _grey(s['body'], 0.34) if state == 0 else s['body']; a = np.zeros((H, SW, 3), np.uint8); a[:] = body
            a[TOP + 6:TOP + 9] = shade(body, 1.18); a[H - 12:] = shade(body, 0.7); a[:TOP + 6] = shade(body, 0.55)
            cv2.rectangle(a, (scr[0] - 3, scr[1] - 3), (scr[2] + 3, scr[3] + 3), shade(body, 0.5), -1)
            dark = (15, 17, 18) if state == 0 else (22, 27, 27); a[glass > 0] = dark
            cv2.line(a, (scr[0] + 8, scr[1] + 16), (scr[0] + 20, scr[1] + 6), shade(dark, 2.6), 2, cv2.LINE_AA)                      # the room in the dead glass
            knob = shade(body, 0.45) if sum(s['body']) > 300 else shade(body, 1.9)
            if s['wide']:
                for kx in (18, 34): cv2.circle(a, (kx, H - 17), 5, knob, -1, cv2.LINE_AA)
                for lx in range(52, 86, 5): cv2.line(a, (lx, H - 22), (lx, H - 12), knob, 2)
            else:
                for ky in (TOP + 20, TOP + 38): cv2.circle(a, (82, ky), 5, knob, -1, cv2.LINE_AA)
                for ly in range(TOP + 52, TOP + 76, 5): cv2.line(a, (76, ly), (89, ly), knob, 2)
            s['im'].append(a)

    # ---- the room
    def room(self, side, state):
        """(PH, PW / 2, 3): this half of the ceiling, the wall with its doorway, the rack and the floor, in one of three lights."""
        hw = PW // 2; ox = side * hw; col = np.array(self.cols[side], np.float32); lit = state > 0; k = (0.0, 0.10, 0.24)[state]
        tone = lambda c: _grey(c, 0.30) if not lit else tuple(int(min(255, v * (1.0 if state == 1 else 1.1) * (1 - k) + cv * k)) for v, cv in zip(c, col))
        yy, xx = np.mgrid[0:PH, 0:hw].astype(np.float32); xx += ox; a = np.zeros((PH, hw, 3), np.float32)
        wall = np.array(tone((176, 164, 140)), np.float32); a[:] = wall * (0.86 + 0.14 * np.clip((yy - WALL0) / 300.0, 0, 1))[..., None]
        band = (yy > 548) & (yy < 566); a[band] = tone((120, 70, 60))                                                         # the stripe every such room has at hand height
        # the floor: two tones of tile running to the wall
        z = 240.0 / np.maximum(1.0, yy - 400.0); chk = ((np.floor((xx - 540.0) * z / 240.0 / 0.25) + np.floor(z / 0.25 * 2.2)) % 2 == 0)
        fl = np.where(chk[..., None], np.array(tone((198, 188, 160)), np.float32), np.array(tone((96, 124, 126)), np.float32)) * (0.72 + 0.28 * np.clip((yy - WALL1) / 170.0, 0, 1))[..., None]
        a = np.where((yy >= WALL1)[..., None], fl, a)
        # the ceiling: tiles, and one long tube light over this rack
        zc = 326.0 / np.maximum(1.0, 400.0 - yy); grid = (np.abs(((xx - 540.0) * zc / 326.0 / 0.28) % 1.0 - 0.5) > 0.47) | (np.abs((zc / 0.28 * 3.0) % 1.0 - 0.5) > 0.44)
        ce = np.where(grid[..., None], np.array(tone((150, 144, 130)), np.float32), np.array(tone((206, 200, 184)), np.float32)) * (0.8 + 0.2 * yy / WALL0)[..., None]
        a = np.where((yy < WALL0)[..., None], ce, a)
        a = np.clip(a, 0, 255).astype(np.uint8)
        cv2.line(a, (0, WALL0), (hw, WALL0), tone((120, 112, 96)), 2); cv2.rectangle(a, (0, WALL1 - 10), (hw, WALL1), tone((92, 80, 66)), -1)
        pts = [(140, 62), (400, 62), (378, 14), (82, 14)]; pts = [((x if side == 0 else PW - x) - ox, y) for x, y in pts]
        lamp = (58, 58, 62) if not lit else tuple(int(v) for v in np.clip(255 * (1 - (0.25, 0.45)[state - 1]) + col * (0.25, 0.45)[state - 1], 0, 255))
        cv2.fillPoly(a, [np.array(pts, np.int32)], lamp, cv2.LINE_AA); cv2.polylines(a, [np.array(pts, np.int32)], True, tone((110, 104, 92)), 2, cv2.LINE_AA)
        if lit:                                                                                    # its light on the wall under it
            wash = np.exp(-((xx - (270 if side == 0 else 810)) / 300.0) ** 2 - ((yy - WALL0) / (260.0 if state == 1 else 380.0)) ** 2)[..., None] * (yy >= WALL0)[..., None] * (yy < WALL1)[..., None]
            a = np.clip(a + wash * (np.array((255, 250, 235), np.float32) * 0.10 + col * (0.10, 0.24)[state - 1]), 0, 255).astype(np.uint8)
        # the doorway and the corridor behind it: the same doorway again and again, smaller, with a light on at the far end
        x0, y0, x1, y1 = DOOR; cv2.rectangle(a, (x0 - 10 - ox, y0 - 10), (x1 + 10 - ox, y1), tone((104, 90, 72)), -1)
        for q in range(7):
            t = 1 - 0.74 ** q; cx, cy = 540, 500; bx0, by0, bx1, by1 = x0 + (cx - x0) * t, y0 + (cy - y0) * t, x1 + (cx - x1) * t, y1 + (cy - y1) * t
            c = tone(_mix((62, 58, 52), (150, 138, 112), q / 6.0)) if q % 2 == 0 else tone(_mix((40, 38, 36), (112, 102, 84), q / 6.0))
            cv2.rectangle(a, (int(bx0) - ox, int(by0)), (int(bx1) - ox, int(by1)), c, -1)
        cv2.rectangle(a, (int(bx0) + 3 - ox, int(by0) + 3), (int(bx1) - 3 - ox, int(by1) - 3), (34, 34, 38) if not lit else (226, 206, 160), -1)
        # the rack: posts, shelves, the shade under each set
        metal = tone((122, 124, 130)); rx0, rx1 = X0[side] - ox - 6, X0[side] + 4 * CELL - ox + 2
        for px in (rx0, rx1 - 6): cv2.rectangle(a, (px, 96), (px + 6, WALL1), shade(metal, 0.8), -1)
        for y in ROWS:
            cv2.rectangle(a, (rx0, y), (rx1, y + 7), metal, -1); cv2.rectangle(a, (rx0, y + 7), (rx1, y + 13), shade(tuple(int(v) for v in wall), 0.62), -1)
            for c in range(4): cv2.ellipse(a, (X0[side] - ox + c * CELL + 4 + SW // 2, y + 1), (40, 3), 0, 0, 360, shade(metal, 0.55), -1, cv2.LINE_AA)
        return a

    def hop(self, s, i, st):
        on = st['on'][s['side']] or s['egg']
        return height(at(st, 'E' if s['egg'] else 'LR'[s['side']], i, s['lag'])) if on else 0.0

    def draw(self, i, st):
        hw = PW // 2; img = np.empty((PH, PW, 3), np.uint8); f = [float(st['flash'][0]), float(st['flash'][1])]; on = st['on']
        for side in (0, 1):
            half = img[:, side * hw:(side + 1) * hw]
            if not on[side]: half[:] = self.bg[side][0]
            else: cv2.addWeighted(self.bg[side][1], 1 - f[side], self.bg[side][2], f[side], 0, dst=half)
        lit = np.zeros((PH // 4, PW // 4, 3), np.uint8)
        for s in self.sets:
            side = s['side']; h = self.hop(s, i, st); y = s['y'] - TOP - int(round(HOP * s['gain'] * h)); x = s['x']
            cv2.copyTo(s['im'][1 if on[side] else 0], s['shape'], img[y:y + TOP + SH, x:x + SW])
            if not (on[side] or s['egg']): continue
            sx0, sy0, sx1, sy1 = s['scr']; col = (250, 250, 250) if s['egg'] else shade(self.cols[side], 0.66 + 0.34 * f[side]); roi = img[y + sy0:y + sy1 + 1, x + sx0:x + sx1 + 1]
            cv2.copyTo((s['tube'] * np.array(col, np.float32)).astype(np.uint8), s['gmask'], roi)
            w = sx1 - sx0; cy = (sy1 - sy0) / 2.0; amp = (0.06 + 0.94 * h) * cy * 0.62; xs = np.arange(4, w - 3, 3)                # the trace: flat until a hit lifts it
            ys = cy + amp * np.sin(xs / w * 2 * math.pi * s['waves'] + s['ph']) * np.sin(np.pi * xs / w)
            cv2.polylines(roi, [np.stack([xs, ys], 1).astype(np.int32)], False, (96, 98, 104) if s['egg'] else _mix(col, (255, 255, 255), 0.8), 2, cv2.LINE_AA)
            cv2.rectangle(lit, ((x + sx0) // 4, (y + sy0) // 4), ((x + sx1) // 4, (y + sy1) // 4), shade(col, 0.42 if s['egg'] else 0.5), -1)
        for side in (0, 1):                                                                          # each half's glow stays on its half
            q = PW // 8; half = img[:, side * hw:(side + 1) * hw]
            cv2.add(half, cv2.resize(cv2.GaussianBlur(np.ascontiguousarray(lit[:, side * q:(side + 1) * q]), (0, 0), 5), (hw, PH)), dst=half)
        confetti(img, st, self.cols, self.seed)
        for side in (0, 1): self.tape(img[:, side * hw:(side + 1) * hw], on[side], f[side], i, side)
        self.put(img, self.osd['PLAY' if (on[0] or on[1]) else 'PAUSE'], 34, 20); self.put(img, self.stamp, 34, PH - 104)
        return img

    def tape(self, a, on, flash, i, side):
        """One half through the tape. Everything here is the same from frame to frame unless the half is playing."""
        red = a[:, :, 0].copy(); a[:, 3:, 0] = red[:, :-3]; blue = a[:, :, 2].copy(); a[:, :-3, 2] = blue[:, 3:]                   # colour runs sideways
        a[:] = cv2.blur(a, (3, 1))
        k = (i % 6) if on else 0; cv2.add(a, self.npos[k], dst=a); cv2.subtract(a, self.nneg[k], dst=a)
        if on and flash > 0.8:                                                                       # the tracking slips on the hardest hits
            r = random.Random(self.seed * 31 + i * 2 + side); y0 = r.randrange(40, PH - 60); n = r.randrange(8, 16)
            a[y0:y0 + n] = cv2.add(np.roll(a[y0:y0 + n], r.randrange(10, 34), 1), (26, 26, 26, 0))
        a[::2] = cv2.convertScaleAbs(np.ascontiguousarray(a[::2]), alpha=0.9)                        # scan lines

    def egg(self, i, st):
        s = self.e
        return (s['x'] + SW // 2, s['y'] - int(round(HOP * s['gain'] * self.hop(s, i, st))) + 4)
