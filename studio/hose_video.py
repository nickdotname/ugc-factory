#!/usr/bin/env python3
"""rubberhose.radio, style `hose`: our own 1930s rubber-hose cartoon band, drawn in code, dancing to the song.

    python studio/hose_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/hose_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

Why: the page's `toon` style cuts public-domain cartoons, which every rubber-hose page reposts. This one draws its own
cast the way the Fleischer and early Disney animators built theirs: circles and noodles. Black bodies, white faces,
pie-cut eyes (a black pupil with a wedge cut out), white four-finger gloves with three stitch lines, big black shoes,
arms and legs as bendy hoses with no elbows or knees. Nothing is traced from or modelled on a real studio's
character; the cast is ours:
  drum     a bass drum with a face on its skin, sticks in both gloves, hitting the rim on every kick and snare
  horn     a round black fellow in a bow tie blowing a trumpet; cheeks puff on the beat, notes float out of the bell
  sun      a sun with a face bobbing over the hills; two trees sway and squash on the beat (the "everything dances" trope)
Everything moves on the song's measured beats: the bounce (squash on the beat, stretch in the air), the limbs (left
and right alternate beat by beat), the blinks (on bar lines), the marquee bulbs (chasing on eighths). The print:
sepia (or plain black and white, or a two-strip tint), grain, flicker, gate weave, scratches and dust, a soft vignette;
an iris opens on frame 0 already half open (motion from frame 1) and closes on the song's title card at the end.

Knobs: tint (sepia, mono, twostrip), stage (hills, theatre), lead (drum, horn: who stands in front). Exits 3 under 10 s.
Per-pixel work is numpy/OpenCV (anti-aliased cv2 polygons at 1/16 px); ~0.1 s a frame on one core.
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
SH = 4; ONE = 1 << SH
INK, PAPER = 18.0, 238.0
FADE = 9
FLOOR = 1340
TINTS = {'sepia': ((38, 26, 16), (246, 232, 205)), 'mono': ((14, 14, 14), (240, 240, 236)), 'twostrip': ((40, 22, 30), (250, 214, 176))}


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


# ------------------------------------------------------------ drawing primitives (grey canvas, 0 ink .. 255 paper)
def P(pts): return np.round(np.asarray(pts, float) * ONE).astype(np.int32)


def fillp(c, pts, v): cv2.fillPoly(c, [P(pts)], float(v), cv2.LINE_AA, SH)


def line(c, pts, v, w, closed=False): cv2.polylines(c, [P(pts)], closed, float(v), int(max(1, w)), cv2.LINE_AA, SH)


def ell(cx, cy, rx, ry, rot=0.0, a0=0.0, a1=2 * math.pi, n=72):
    t = np.linspace(a0, a1, n); x, y = rx * np.cos(t), ry * np.sin(t); cr, sr = math.cos(rot), math.sin(rot)
    return np.stack([cx + x * cr - y * sr, cy + x * sr + y * cr], 1)


def blob(c, cx, cy, rx, ry, fill, rot=0.0, edge=8):
    e = ell(cx, cy, rx, ry, rot); fillp(c, e, fill)
    if edge: line(c, e, INK, edge, True)


def bez(p0, p1, p2, p3, n=28):
    t = np.linspace(0, 1, n)[:, None]; p0, p1, p2, p3 = (np.asarray(p, float) for p in (p0, p1, p2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


def hose(c, a, b, bend, w=15):
    """A rubber-hose limb from a to b: one smooth curve, no joints, bowed sideways by `bend` (px)."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d) + 1e-6; nrm = np.array([-d[1], d[0]]) / L
    pts = bez(a, a + d * 0.33 + nrm * bend, a + d * 0.66 + nrm * bend, b); line(c, pts, INK, w)


def glove(c, x, y, ang, s=1.0, fist=False):
    """A white four-finger glove: palm, fingers as bumps, thumb, three stitch lines, a flared cuff toward the arm."""
    ca, sa = math.cos(ang), math.sin(ang)
    R = lambda px, py: (x + (px * ca - py * sa) * s, y + (px * sa + py * ca) * s)
    cuff = [R(-34, -16), R(-34, 16), R(-14, 12), R(-14, -12)]
    fillp(c, cuff, PAPER); line(c, cuff, INK, 6, True)
    if fist: blob(c, *R(6, 0), 26 * s, 24 * s, PAPER, ang, 6)
    else:
        for k, oy in enumerate((-15, -5, 5, 15)):
            blob(c, *R(26 + (4 if 0 < k < 3 else 0), oy), 14 * s, 7 * s, PAPER, ang, 5)
        blob(c, *R(4, 0), 24 * s, 21 * s, PAPER, ang, 6)
        blob(c, *R(4, -22), 11 * s, 8 * s, PAPER, ang - 0.6, 5)
    for oy in (-7, 0, 7): line(c, [R(-6, oy), R(8, oy * 0.8)], INK, 3)


def shoe(c, x, y, facing, s=1.0, lift=0.0):
    blob(c, x + 24 * facing * s, y - lift, 42 * s, 22 * s, INK, -0.12 * facing * min(1, lift / 20), 0)
    blob(c, x + 40 * facing * s, y - 8 * s - lift, 12 * s, 6 * s, PAPER, 0, 0)          # the shine


def pie_eye(c, x, y, rx, ry, look=(0, 0), blink=0.0, wedge=0.0):
    if blink > 0.6:
        line(c, bez((x - rx, y), (x - rx / 2, y + ry * 0.5), (x + rx / 2, y + ry * 0.5), (x + rx, y), 12), INK, 6); return
    ry2 = ry * (1 - blink)
    blob(c, x, y, rx, ry2, PAPER, 0, 6)
    px, py = x + look[0] * rx * 0.35, y + look[1] * ry2 * 0.3
    pr, pry = rx * 0.62, ry2 * 0.72
    fillp(c, ell(px, py, pr, pry), INK)
    a = -2.1 + wedge                                                    # the pie cut: a wedge of paper out of the pupil
    fillp(c, [(px, py)] + list(ell(px, py, pr * 1.02, pry * 1.02, 0, a, a + 0.75, 10)), PAPER)


def smile(c, x, y, w, open_=0.5, s=1.0):
    h = w * (0.25 + 0.55 * open_)
    top = bez((x - w, y - 6), (x - w * 0.4, y + 6), (x + w * 0.4, y + 6), (x + w, y - 6), 18)
    bot = bez((x + w, y - 6), (x + w * 0.5, y + h * 1.4), (x - w * 0.5, y + h * 1.4), (x - w, y - 6), 18)
    m = np.concatenate([top, bot]); fillp(c, m, INK)
    fillp(c, ell(x, y + h * 0.75, w * 0.42, h * 0.32), 120)                        # the tongue, mid grey
    line(c, bez((x - w - 10, y - 14), (x - w - 4, y - 2), (x - w + 2, y + 2), (x - w + 8, y), 6), INK, 5)
    line(c, bez((x + w + 10, y - 14), (x + w + 4, y - 2), (x + w - 2, y + 2), (x + w - 8, y), 6), INK, 5)


# ------------------------------------------------------------ the video
class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0 = t0; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.tint = K.pick('tint', ['sepia', 'sepia', 'mono', 'twostrip'], r)
        self.stage = K.pick('stage', ['hills', 'theatre'], r)
        self.lead = K.pick('lead', ['drum', 'horn'], r)
        a = audio.load(self.slug, t0, min(t1, t0 + 18.0)); self.n = n = a['n']
        if n < 10 * FPS: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(3)
        self.t1 = t0 + n / FPS
        self.beats = [(b, f) for b, f in a['beats']]
        bf = np.array([f for b, f in self.beats], float)
        self.spb = a['spb'] * FPS
        if len(bf) < 2: bf = np.arange(0, n + self.spb, self.spb)
        self.bf = bf; self.bidx = np.array([b for b, f in self.beats]) if self.beats else np.arange(len(bf))
        self.kick = audio.hits(a['kicks'], n, decay=9.0) if len(a.get('kicks', [])) else np.zeros(n)
        self.snare = audio.hits(a['snares'], n, decay=10.0) if len(a.get('snares', [])) else np.zeros(n)
        self.hitf = sorted(set(int(x) for x in list(a.get('kicks', [])) + list(a.get('snares', []))))
        self.vox = a['vocals']
        self.title = song.get('title', self.slug); self.credit = '♪ %s – Close Quarters' % self.title
        self.rng = np.random.RandomState((seed) % 2**32)
        self.notes = []                                                  # (born frame, x drift, kind)
        for b, f in self.beats:
            if b % 2 == 0: self.notes.append((f, self.rng.uniform(-1, 1), self.rng.randint(2)))
        self.scratch = [(self.rng.randint(n), self.rng.randint(60, W - 60), self.rng.randint(2, 6)) for _ in range(n // 20)]
        self.bg = self.background()
        self.iris_end = n - FADE - int(2.0 * FPS)

    # beat clock
    def phase(self, i):
        """(beats since the stretch began as a float, index of the beat): the bounce runs on this."""
        bf = self.bf; k = int(np.searchsorted(bf, i, 'right') - 1)
        if k < 0: return (i - bf[0]) / self.spb, -1
        if k >= len(bf) - 1: return k + (i - bf[-1]) / self.spb, k
        return k + (i - bf[k]) / (bf[k + 1] - bf[k]), k

    def bounce(self, i, off=0.0):
        """Height (0..1) and squash (+ on the ground, - stretched) for a character a beat-fraction `off` behind."""
        x, _ = self.phase(i); u = (x - off) % 1.0
        h = math.sin(math.pi * u) ** 0.8                               # up between beats, down on them
        sq = math.exp(-u * 9) - 0.35 * math.sin(math.pi * u) ** 6     # squash just after the landing, stretch at the top
        return h, sq, int(math.floor(x - off))

    # ------------------------------------------------------------ the set
    def background(self):
        c = np.full((H, W), PAPER, np.float32)
        if self.stage == 'theatre':
            for k in range(14):                                          # the back curtain's folds
                x = k * W / 13; line(c, [(x, 260), (x + 10, 1250)], 200, 6)
            c[FLOOR - 10:] = 214
            for side in (-1, 1):                                         # front curtains, gathered
                x0 = 0 if side < 0 else W
                pts = [(x0, 220), (x0 - side * 230, 220), (x0 - side * 140, 700), (x0 - side * 175, 1350), (x0, 1350)]
                fillp(c, bez(pts[1], pts[2], pts[3], pts[4], 30).tolist() + [(x0, 1350), (x0, 220)], 70); line(c, bez(pts[1], pts[2], pts[3], pts[4], 30), INK, 8)
                for f in range(3):
                    xx = x0 - side * (40 + 50 * f); line(c, bez((xx, 230), (xx - side * 20, 600), (xx + side * 10, 1000), (xx - side * 10, 1340), 20), 40, 5)
            fillp(c, [(0, FLOOR - 10), (W, FLOOR - 10), (W, FLOOR + 2), (0, FLOOR + 2)], INK)
        else:
            for a_, b_, cc, d_, v in (((520, 1130), (760, 960), (960, 1030), (1120, 1080), 196), ((-40, 1140), (260, 980), (520, 1120), (760, 1060), 212)):
                hill = bez(a_, b_, cc, d_, 40); fillp(c, np.concatenate([hill, [(d_[0], FLOOR), (a_[0], FLOOR)]]), v); line(c, hill, INK, 8)
            c[FLOOR - 10:] = 226
            fillp(c, [(0, FLOOR - 10), (W, FLOOR - 10), (W, FLOOR), (0, FLOOR)], INK)
            for k in range(9): line(c, [(40 + k * 130, FLOOR + 50 + (k % 2) * 40), (70 + k * 130, FLOOR + 48 + (k % 2) * 40)], 150, 5)   # ground dashes
        return c

    def tree(self, c, x, base, s, i, side):
        h, sq, k = self.bounce(i, 0.25)
        sway = math.sin(math.pi * (self.phase(i)[0] % 2.0)) * 26 * side
        top = (x + sway, base - 430 * s - 20 * h)
        trunk = np.concatenate([bez((x - 26 * s, base), (x - 20 * s, base - 160 * s), top[0] - 30 * s, top[1] + 40 * s if False else (top[0] - 30 * s, top[1] + 60 * s), 20) if False else
                                bez((x - 26 * s, base), (x - 20 * s, base - 160 * s), (top[0] - 30 * s, top[1] + 110 * s), (top[0] - 18 * s, top[1] + 60 * s), 20),
                                bez((top[0] + 18 * s, top[1] + 60 * s), (top[0] + 30 * s, top[1] + 110 * s), (x + 20 * s, base - 160 * s), (x + 26 * s, base), 20)])
        fillp(c, trunk, INK)
        for k2, (dx, dy, r) in enumerate(((-70, 10, 85), (70, 5, 85), (0, -60, 105), (-40, 60, 70), (45, 60, 70))):
            rr = r * s * (1 + 0.06 * sq)
            blob(c, top[0] + dx * s, top[1] + dy * s, rr, rr * (0.9 - 0.06 * sq), 205, 0, 7)
        # a face in the leaves
        fx, fy = top[0], top[1] + 10 * s
        bl = 1.0 if (self.phase(i)[0] % 8) > 7.8 else 0.0
        pie_eye(c, fx - 26 * s, fy - 10 * s, 15 * s, 22 * s, (side * 0.3, 0), bl)
        pie_eye(c, fx + 26 * s, fy - 10 * s, 15 * s, 22 * s, (side * 0.3, 0), bl)
        smile(c, fx, fy + 30 * s, 26 * s, 0.3 + 0.4 * h)

    def sun(self, c, i):
        h, sq, k = self.bounce(i, 0.5)
        x, y = 190, 640 - 22 * h; rot = self.phase(i)[0] * 0.25
        for j in range(12):
            a = rot + j * math.pi / 6; r0, r1 = 92, 132 + 10 * (j % 2)
            line(c, [(x + r0 * math.cos(a), y + r0 * math.sin(a)), (x + r1 * math.cos(a), y + r1 * math.sin(a))], INK, 8)
        blob(c, x, y, 84, 84 * (1 - 0.05 * sq), PAPER, 0, 8)
        pie_eye(c, x - 28, y - 14, 13, 18, (-0.4, 0.2), 1.0 if (self.phase(i)[0] % 4) > 3.85 else 0.0)
        pie_eye(c, x + 28, y - 14, 13, 18, (-0.4, 0.2), 1.0 if (self.phase(i)[0] % 4) > 3.85 else 0.0)
        smile(c, x, y + 26, 30, 0.2 + 0.5 * h)

    def marquee(self, c, i):
        """An arched sign over the stage with the song's title; its bulbs chase on the eighths."""
        x0, x1, y0, y1 = 110, 970, 300, 480
        arch = bez((x0, y1), (x0 + 40, y0 - 120), (x1 - 40, y0 - 120), (x1, y1), 40)
        shape = np.concatenate([arch, [(x1, y1 + 10), (x0, y1 + 10)]])
        fillp(c, shape, INK)
        inner = bez((x0 + 26, y1 - 8), (x0 + 60, y0 - 86), (x1 - 60, y0 - 86), (x1 - 26, y1 - 8), 40)
        fillp(c, np.concatenate([inner, [(x1 - 26, y1 - 6), (x0 + 26, y1 - 6)]]), PAPER)
        x, _ = self.phase(i); eighth = int(math.floor(x * 2))
        for j, (bx, by) in enumerate(arch[2:-2:2]):
            on = (j + eighth) % 3 == 0
            blob(c, bx, by, 9, 9, PAPER if on else 120, 0, 3)

    def marquee_text(self, im, i):
        d = ImageDraw.Draw(im)
        t = self.title.upper(); f = font('Anton-Regular.ttf', 92)
        while d.textlength(t, font=f) > 640: f = font('Anton-Regular.ttf', f.size - 4)
        h = self.bounce(i, 0.0)[0]
        d.text(((W - d.textlength(t, font=f)) / 2, 356 - 4 * h), t, font=f, fill=int(INK))
        f2 = font('Fraunces.ttf', 30); s = 'CLOSE QUARTERS  PICTURES'
        d.text(((W - d.textlength(s, font=f2)) / 2, 316 - 4 * h), s, font=f2, fill=int(INK))

    # ------------------------------------------------------------ the cast
    def drum(self, c, x, base, s, i):
        h, sq, k = self.bounce(i, 0.0)
        y = base - 150 * s - 70 * s * h
        rx, ry = 120 * s * (1 + 0.10 * sq), 128 * s * (1 - 0.10 * sq)
        # legs: hoses down to the shoes, kicking out on alternate beats
        kick = 1 if k % 2 else -1
        for side in (-1, 1):
            up = (side == kick) * 26 * h
            hip = (x + side * 50 * s, y + ry * 0.8); foot = (x + side * (70 + 30 * (side == kick) * h) * s, base - 12 - up)
            hose(c, hip, foot, -side * 22 * (1 - h), 15); shoe(c, foot[0], foot[1] + 6, side, s, 0)
        # the shell: a cylinder seen from the front: a band of ink, zigzag rope, white skin with the face
        body = ell(x, y, rx, ry); fillp(c, body, INK)
        blob(c, x, y, rx * 0.86, ry * 0.86, PAPER, 0, 7)
        zz = [(x + rx * 0.93 * math.cos(a), y + ry * 0.93 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 37)]
        line(c, [zz[j] if j % 2 else (x + rx * 0.99 * math.cos(a), y + ry * 0.99 * math.sin(a)) for j, a in enumerate(np.linspace(0, 2 * math.pi, 37))], 200, 3)
        look = (math.sin(i / 23.0) * 0.6, 0.2)
        bl = 1.0 if (self.phase(i)[0] % 4) > 3.82 else 0.0
        pie_eye(c, x - 40 * s, y - 30 * s, 24 * s, 34 * s, look, bl)
        pie_eye(c, x + 40 * s, y - 30 * s, 24 * s, 34 * s, look, bl)
        blob(c, x, y + 8 * s, 14 * s, 10 * s, INK, 0, 0)                         # the nose
        smile(c, x, y + 44 * s, 52 * s, 0.25 + 0.6 * float(self.kick[min(i, self.n - 1)]))
        # arms: sticks come down on every hit, left and right alternating
        last = max([f for f in self.hitf if f <= i] or [-99]); age = i - last
        hand_side = -1 if (self.hitf.index(last) % 2 if last >= 0 and last in self.hitf else 0) else 1
        for side in (-1, 1):
            down = math.exp(-age / 3.0) if side == hand_side else 0.0
            sh = (x + side * rx * 0.92, y - 10 * s)
            hand = (x + side * (150 - 40 * down) * s, y - (120 - 110 * down) * s - 40 * h * s)
            hose(c, sh, hand, side * 30, 15)
            ang = math.atan2(hand[1] - sh[1], hand[0] - sh[0])
            aim = np.array([x + side * 40 * s, y - ry * 0.9]) - np.array(hand); aim /= (np.linalg.norm(aim) + 1e-6)
            tip = (hand[0] + aim[0] * 115 * s, hand[1] + aim[1] * 115 * s)
            line(c, [hand, tip], INK, 9); blob(c, tip[0], tip[1], 13 * s, 13 * s, PAPER, 0, 5)
            glove(c, hand[0], hand[1], ang, 0.9 * s, fist=True)
        if age < 5 and last >= 0:                                                # a hit: impact lines off the rim
            for a in (-0.5, 0, 0.5):
                cx_ = x + hand_side * 90 * s; cy_ = y - ry * 0.95
                line(c, [(cx_ + 40 * math.sin(a), cy_ - 30 - 20 * math.cos(a)), (cx_ + 70 * math.sin(a), cy_ - 60 - 40 * math.cos(a))], INK, 6)

    def horn(self, c, x, base, s, i):
        h, sq, k = self.bounce(i, 0.5)
        y = base - 230 * s - 60 * s * h
        rx, ry = 92 * s * (1 + 0.1 * sq), 110 * s * (1 - 0.1 * sq)
        step = 1 if k % 2 else -1
        for side in (-1, 1):
            up = (side == step) * 40 * h
            hip = (x + side * 36 * s, y + ry * 0.85); foot = (x + side * 60 * s + (side == step) * 30 * h, base - 12 - up)
            hose(c, hip, foot, side * 26 * (0.5 - h), 15); shoe(c, foot[0], foot[1] + 6, side, s, 0)
        blob(c, x, y, rx, ry, INK, 0, 0)                                               # the body
        hy = y - ry - 70 * s                                                         # the head
        blob(c, x, hy, 78 * s, 74 * s, INK, 0, 0)
        blob(c, x, hy + 8 * s, 64 * s, 58 * s, PAPER, 0, 0)                     # a round white face
        # a derby hat, tipped on the off-beat
        tip_ = 0.18 * math.sin(math.pi * self.phase(i)[0])
        hx, hyy = x - 6 * s, hy - 62 * s
        brim = ell(hx, hyy + 6 * s, 82 * s, 13 * s, tip_); fillp(c, brim, INK)
        crown = ell(hx, hyy - 26 * s, 52 * s, 44 * s, tip_, math.pi, 2 * math.pi, 30)
        fillp(c, np.concatenate([crown, [(hx + 52 * s, hyy + 4 * s), (hx - 52 * s, hyy + 4 * s)]]), INK)
        line(c, [(hx - 50 * s, hyy - 4 * s), (hx + 50 * s, hyy - 4 * s)], 150, 6)
        bl = 1.0 if (self.phase(i)[0] % 4) > 1.85 and (self.phase(i)[0] % 4) < 2.0 else 0.0
        pie_eye(c, x - 22 * s, hy - 16 * s, 16 * s, 26 * s, (0.5, 0), bl)
        pie_eye(c, x + 22 * s, hy - 16 * s, 16 * s, 26 * s, (0.5, 0), bl)
        puff = float(self.vox[min(i, self.n - 1)]) * 0.5 + 0.5 * float(self.kick[min(i, self.n - 1)])
        for side in (-1, 1): blob(c, x + side * 40 * s, hy + 24 * s, (14 + 12 * puff) * s, (12 + 10 * puff) * s, PAPER, 0, 4)
        blob(c, x + 6 * s, hy + 26 * s, 12 * s, 9 * s, INK, 0, 0)                 # lips on the mouthpiece
        # the bow tie
        ty = y - ry + 6 * s
        for side in (-1, 1): fillp(c, [(x, ty), (x + side * 38 * s, ty - 18 * s), (x + side * 38 * s, ty + 18 * s)], PAPER); line(c, [(x, ty), (x + side * 38 * s, ty - 18 * s), (x + side * 38 * s, ty + 18 * s)], INK, 5, True)
        blob(c, x, ty, 10 * s, 10 * s, INK, 0, 0)
        # the trumpet: from the lips out to the right, tilting up on the beat
        tilt = -0.25 - 0.25 * h
        mp = np.array([x + 12 * s, hy + 26 * s]); dirv = np.array([math.cos(tilt), math.sin(tilt)])
        nrm = np.array([-dirv[1], dirv[0]])
        bell = mp + dirv * 190 * s
        line(c, [mp, mp + dirv * 150 * s], INK, 12)
        for v in (0.45, 0.6, 0.75): line(c, [mp + dirv * 150 * v * s - nrm * 4, mp + dirv * 150 * v * s - nrm * 24 * s], INK, 7)
        cone = [mp + dirv * 140 * s + nrm * 8 * s, bell + nrm * 42 * s, bell - nrm * 42 * s, mp + dirv * 140 * s - nrm * 8 * s]
        fillp(c, cone, PAPER); line(c, cone, INK, 7, True)
        fillp(c, ell(*bell, 12 * s, 42 * s, tilt), INK)
        # arms to the valves
        for side, (px, py) in ((-1, mp + dirv * 80 * s + nrm * 30 * s), (1, mp + dirv * 112 * s + nrm * 30 * s)):
            sh = (x + side * rx * 0.8, y - ry * 0.3)
            hose(c, sh, (px, py), -26 * side, 15)
            glove(c, px, py, -1.2, 0.8 * s, fist=False)
        self.bell = bell; self.dirv = dirv

    def notes_layer(self, c, i):
        if not hasattr(self, 'bell'): return
        for f0, drift, kind in self.notes:
            age = i - f0
            if age < 0 or age > 50: continue
            u = age / 50.0
            p = self.bell + self.dirv * (40 + 220 * u) + np.array([drift * 60 * u, -260 * u + 30 * math.sin(age / 4)])
            r = 15 * (1 - 0.3 * u); v = INK if u < 0.8 else INK + (PAPER - INK) * (u - 0.8) / 0.2
            blob(c, p[0], p[1], r * 1.2, r, v, -0.4, 0)
            line(c, [(p[0] + r * 1.05, p[1] - 2), (p[0] + r * 1.05, p[1] - 70)], v, 6)
            if kind: line(c, [(p[0] + r * 1.05, p[1] - 70), (p[0] + r * 1.05 + 28, p[1] - 48)], v, 8)

    # ------------------------------------------------------------ the print
    def film(self, g, i):
        rng = np.random.RandomState((self.seed * 1000 + i) % 2**32)
        dx, dy = int(rng.randint(-2, 3)), int(rng.randint(-3, 4))                  # gate weave
        g = np.roll(np.roll(g, dy, 0), dx, 1)
        flick = 1 + 0.035 * math.sin(i * 1.7) + rng.uniform(-0.02, 0.02)
        g = g * flick
        gr = cv2.resize(rng.normal(0, 1, (H // 4, W // 4)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        g += gr * 9
        for f0, x, w in self.scratch:                                                 # scratches live a few frames
            if 0 <= i - f0 < 4: g[:, x:x + w] = g[:, x:x + w] * 0.55 + (PAPER if (x % 2) else INK) * 0.45
        for _ in range(rng.randint(0, 4)):                                            # dust
            cx, cy, r = rng.randint(W), rng.randint(H), rng.randint(2, 7)
            cv2.circle(g, (cx, cy), r, float(INK if rng.rand() < 0.7 else PAPER), -1, cv2.LINE_AA)
        if not hasattr(self, 'vig'):
            Y, X = np.mgrid[0:H, 0:W].astype(np.float32); vv = 1 - 0.55 * (((X - W / 2) / (W * 0.75)) ** 2 + ((Y - H / 2) / (H * 0.62)) ** 2)
            self.vig = (np.clip(vv, 0.25, 1),)
        g = g * self.vig[0]
        lo, hi = (np.array(v, np.float32) for v in TINTS[self.tint])
        u = np.clip(g / 255.0, 0, 1)[..., None]
        return (lo + (hi - lo) * u).astype(np.uint8)

    def iris(self, f, i):
        """Opening (half open on frame 0) and the closing iris on the title card."""
        if i < 12: r = 700 + 900 * (i / 12)
        elif i >= self.iris_end: u = min(1.0, (i - self.iris_end) / (0.8 * FPS)); r = 300 + 1300 * (1 - u) ** 2   # closes on the card and holds
        else: return f
        cx, cy = 540, 900
        m = np.zeros((H, W), np.uint8); cv2.circle(m, (cx * 16, cy * 16), int(r * 16), 255, -1, cv2.LINE_AA, 4)
        a = (m.astype(np.float32) / 255)[..., None]
        return (f * a).astype(np.uint8)

    def raw(self, i):
        c = self.bg.copy()
        if self.stage == 'hills': self.sun(c, i)
        self.tree(c, 70, FLOOR - 4, 0.95, i, -1); self.tree(c, 1010, FLOOR - 4, 0.95, i, 1)
        self.marquee(c, i)
        # shadows under the cast
        for x in (330, 760): fillp(c, ell(x, FLOOR + 12, 190, 24), 150)
        if self.lead == 'drum': self.horn(c, 740, FLOOR + 4, 1.3, i); self.drum(c, 330, FLOOR + 4, 1.35, i)
        else: self.drum(c, 330, FLOOR + 4, 1.35, i); self.horn(c, 740, FLOOR + 4, 1.3, i)
        self.notes_layer(c, i)
        im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8), 'L'); self.marquee_text(im, i)
        if i >= self.iris_end - 2:                                                    # the end card inside the iris
            d = ImageDraw.Draw(im); u = min(1, (i - self.iris_end + 2) / 6)
            if u > 0:
                fb = font('Anton-Regular.ttf', 110); s = 'THE END'
                d.rounded_rectangle((540 - 200, 820, 540 + 200, 980), 30, fill=int(PAPER), outline=int(INK), width=8)
                d.text((540 - d.textlength(s, font=fb) / 2, 828), s, font=fb, fill=int(INK))
        if self.credit:
            dv = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
            d = ImageDraw.Draw(im); fc = ImageFont.truetype(dv, 30) if os.path.exists(dv) else font('Fraunces.ttf', 30)
            txt = self.credit if os.path.exists(dv) else self.credit.replace('♪ ', '')
            d.text(((W - d.textlength(txt, font=fc)) / 2, 1452), txt, font=fc, fill=60)
        g = np.asarray(im).astype(np.float32)
        return self.iris(self.film(g, i), i)

    def frame(self, i):
        f = self.raw(i); k = i - (self.n - FADE)
        if k >= 0:
            if not hasattr(self, '_f0'): self._f0 = self.raw(0).astype(np.float32)
            u = (k + 1) / (FADE + 1); f = (f * (1 - u) + self._f0 * u).astype(np.uint8)
        return f

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((540, 960), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames'); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '20'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(seconds=round(self.n / FPS, 2))
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'hose', look=dict(cy=1470))

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 48.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
