#!/usr/bin/env python3
"""8bit.tests `finger` (2026-12-26): your finger goes back and forth and makes the beat, the song comes in on it, and your finger does not stop.

    python studio/finger_video.py SONG_DIR SEED OUT.mp4 [--frames 0,40,90]

Reference: instagram.com/reel/DfiHdWwhT-M (shiningpandasofficial, 31 K likes, 941 comments, about 8 s). Timed frame by frame: a dashed
finger swings between two spots in about .15 s and rests .2 s, one round trip every .65 to .7 s, about five of them on a closed door. The door
opens on a swing; the mascot holds out an ice cream; the outline goes away but YOUR finger keeps the rhythm, so the next swing knocks the
ice cream out and the one after slaps it. Then it cries at you.
Ours, on the grid of the song: the finger scratches a record (down on the beat, up on the offbeat). Every sound before the drop comes from
those strokes: the record's own sound at the speed the finger moves it, a thump where it lands and a click where it comes back. The song
drops in on that beat, a bear holds out a mixtape, and the same strokes go on hitting things on the beat until the lyric answers.
Drawn at 270 x 480 in hard pixels (the page's look). Only numpy, Pillow and ffmpeg."""
import json, math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); sys.path.insert(0, HERE)
import knobs as K
w, h, Z, FPS, SR, TAU = 270, 480, 4, 30, 44100, math.tau
# parts: whole bars of the song played one after the other (start, beats); scratch: a held vowel to move back and forth; say: the line that answers
SONGS = {'subway-maintenance': dict(beat=60 / 90, intro=6, parts=[(18.783, 4), (32.117, 7)], scratch=34.86, say=[('you', None), ('said', 33.37), ('loving', 33.69), ('me', 34.13), ('was', 34.33), ('a', 34.65), ('chore', 34.83)], rows=[3, 4])}
OUT = (34, 18, 40)
clamp = lambda v, a=0., b=1.: max(a, min(b, v))
smooth = lambda u: (lambda v: v * v * (3 - 2 * v))(clamp(u))
font = lambda n, s: ImageFont.truetype(os.path.join(REPO, 'fonts', n), s)


def load(p, a, d):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % a, '-t', '%.4f' % d, '-i', p, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True); return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()


def swing(b):
    """Where the finger is, b in beats: 0 = lower left (it lands there on the beat), 1 = upper right (on the offbeat). Quick swings, short rests."""
    u = (np.asarray(b, float) + 1e-9) % 1; q = .30; s = lambda v: (lambda x: x * x * (3 - 2 * x))(np.clip(v, 0, 1)); return s((u - (.5 - q)) / q) * (u < .5) + (1 - s((u - (1 - q)) / q)) * (u >= .5)


def band(x, a, b): X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < a) | (f > b)] = 0; return np.fft.irfft(X, len(x))


class Film:
    def __init__(self, d, seed):
        slug = os.path.basename(d.rstrip('/')); self.song = json.load(open(os.path.join(d, 'song.json'))); S = self.S = SONGS[slug]; B = self.B = S['beat']; self.E = S['intro'] * B; self.nb = S['intro'] + sum(n for _, n in S['parts']); self.dur = self.nb * B; self.n = int(self.dur * FPS); self.r = random.Random(seed)
        find = lambda p: next(p + e for e in ('.ogg', '.flac', '.wav') if os.path.exists(p + e)); N = int(self.dur * SR); y = np.zeros((N + SR, 2)); rng = np.random.default_rng(7); add = lambda t, x, g=1.: y.__setitem__(slice(int(t * SR), int(t * SR) + len(x)), y[int(t * SR):int(t * SR) + len(x)] + (x[:, None] if x.ndim == 1 else x) * g)
        # the strokes: a held vowel of the song under the needle, moved exactly as the finger moves
        v = load(find(os.path.join(d, 'stems', 'Vocals')), S['scratch'], .30).mean(1); v = v / (np.abs(v).max() + 1e-9); fade = int(.004 * SR); v[:fade] *= np.linspace(0, 1, fade); m = int((self.E + 4.02 * B) * SR); t = np.arange(m) / SR; s = swing(t / B); sp = np.gradient(s) * SR; pos = .03 + .2 * s; sc = np.interp(pos * SR, np.arange(len(v)), v) * np.clip(np.abs(sp) / 6, 0, 1); hiss = band(rng.normal(0, 1, m), 900, 7000) * np.clip(np.abs(sp) / 8, 0, 1) ** 1.3 * .35; self.scr = (sc * .8 + hiss * .55); on = (t < self.E + .02); y[:m] += (self.scr * np.where(on, 1, 0))[:, None] * .66
        q = np.arange(int(.22 * SR)) / SR; thump = np.sin(TAU * (52 * q + 3.2 * (1 - np.exp(-q * 45))) + .6) * np.exp(-q * 15) + band(rng.normal(0, 1, len(q)), 1500, 6000) * np.exp(-q * 240) * .5; q2 = q[:int(.12 * SR)]; click = band(rng.normal(0, 1, len(q2)), 1400, 9000) * np.exp(-q2 * 48) * .9 + np.sin(TAU * 210 * q2) * np.exp(-q2 * 60) * .5
        for k in range(S['intro']): add(k * B, thump, .8); add((k + .5) * B, click, .5 if k % 2 == 0 else .75)
        # the song, whole bars on the same beat
        x = self.E; M = find(os.path.join(d, 'master'))
        for a, n in S['parts']:
            c = load(M, a - .006, n * B + .012); f = int(.006 * SR); c[:f] *= np.linspace(0, 1, f)[:, None]; c[-f:] *= np.linspace(1, 0, f)[:, None]; add(x - .006, c, .92); x += n * B
        # and what the strokes hit
        def slap(g=1.): p = np.arange(int(.16 * SR)) / SR; return (band(rng.normal(0, 1, len(p)), 700, 7500) * np.exp(-p * 42) * 1.1 + np.sin(TAU * 185 * p) * np.exp(-p * 38) * .8) * g
        def clack(): p = np.arange(int(.2 * SR)) / SR; return sum(np.sin(TAU * f * p) * np.exp(-p * k) * g for f, k, g in ((820, 40, .5), (1730, 55, .4), (2900, 70, .3))) + band(rng.normal(0, 1, len(p)), 2500, 9000) * np.exp(-p * 60) * .6
        def splash(): p = np.arange(int(.3 * SR)) / SR; return band(rng.normal(0, 1, len(p)), 900, 5200) * np.exp(-p * 15) * .7 + np.sin(TAU * (500 * p + 900 * p * p)) * np.exp(-p * 24) * .4
        self.hits = [(2.0, 'tape'), (2.5, 'cup'), (3.0, 'phones'), (3.5, 'cheek'), (4.0, 'cheek')]
        for b, k in self.hits: add(self.E + b * B - .004, dict(tape=clack, cup=splash, phones=clack, cheek=slap)[k](), dict(tape=.6, cup=.5, phones=.55, cheek=.75)[k])
        p = y[:N]; tail = int(.12 * SR); p[-tail:] *= np.linspace(1, 0, tail)[:, None]; self.audio = np.tanh(p * .98) * .8
        # when each word of the answer is sung, on the video's clock
        a, n = S['parts'][-1]; t0 = self.dur - n * B; V = load(find(os.path.join(d, 'stems', 'Vocals')), a, 1.3).mean(1); e = np.sqrt(np.convolve(V ** 2, np.ones(441) / 441, 'same')); first = a + float(np.argmax(e > .25 * e.max())) / SR; self.say = [(x, t0 + (first if s is None else s) - a) for x, s in S['say']]

    # ------------------------------------------------------------------ the finger
    def tip(self, b):
        s = float(swing(b)); a = math.radians(90 - 104 * s); return 50 + 158 * math.cos(a), 215 + 158 * math.sin(a), s

    def finger(self, im, b, alpha=1.):
        """A finger in dashes from the lower right corner, big enough for a real one to lie on."""
        x, y, s = self.tip(b); bx, by = 306 - 40 * s, 500 + 80 * s; a = math.atan2(by - y, bx - x); L = math.hypot(bx - x, by - y); r0, r1 = 26, 46; nx, ny = -math.sin(a), math.cos(a); cx, cy = x + r0 * math.cos(a), y + r0 * math.sin(a); wd = lambda u: r0 + (r1 - r0) * u ** 1.5 + 2.6 * math.exp(-((u - .30) / .07) ** 2); sag = lambda u: 16 * math.sin(math.pi * u) * (1 if s < .5 else -1) * abs(2 * s - 1); at = lambda u, k: (cx + L * u * math.cos(a) + nx * (k * wd(u) + sag(u)), cy + L * u * math.sin(a) + ny * (k * wd(u) + sag(u)))
        P = [at(u, 1) for u in np.linspace(1, 0, 40)] + [(cx + r0 * math.cos(a + math.pi / 2 + math.pi * j / 18), cy + r0 * math.sin(a + math.pi / 2 + math.pi * j / 18)) for j in range(1, 18)] + [at(u, -1) for u in np.linspace(0, 1, 40)]
        o = Image.new('RGBA', (w, h)); d = ImageDraw.Draw(o); d.polygon(P, fill=(255, 232, 220, int(105 * alpha))); g = 0.
        nail = [(x + (17 - 11 * math.cos(j / 14 * TAU)) * math.cos(a) + nx * 13 * math.sin(j / 14 * TAU), y + (17 - 11 * math.cos(j / 14 * TAU)) * math.sin(a) + ny * 13 * math.sin(j / 14 * TAU)) for j in range(15)]; kn = [[(at(u, 0)[0] + nx * q * 10, at(u, 0)[1] + ny * q * 10) for q in (-1, 1)] for u in (.27, .33)]; A = int(255 * alpha)
        for pts in [P, nail] + kn:
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                n = max(1, int(math.hypot(x1 - x0, y1 - y0)))
                for j in range(n):
                    g += 1
                    if g % 11 < 6.5: px, py = x0 + (x1 - x0) * j / n, y0 + (y1 - y0) * j / n; d.rectangle([px - 1, py, px + 2, py + 3], fill=(40, 10, 24, A)); d.rectangle([px - 1, py - 1, px + 1, py + 1], fill=(255, 48, 80, A))
        im.alpha_composite(o)

    # ------------------------------------------------------------------ before the drop: the record under your finger
    def record(self, b):
        im = Image.new('RGBA', (w, h), (30, 150, 142)); d = ImageDraw.Draw(im); cx, cy, R = 50, 215, 226; x, y, s = self.tip(b); th = math.atan2(y - cy, x - cx); land = math.exp(-9 * (b % 1)); C = lambda r, **q: d.ellipse([cx - r, cy - r, cx + r, cy + r], **q)
        for k in range(0, h, 8): d.rectangle([0, k, w, k], fill=(34, 160, 151))
        C(R + 14, fill=(16, 96, 98)); C(R + 11, fill=(196, 204, 218)); [d.rectangle([cx + (R + 7) * math.cos(a) - 1, cy + (R + 7) * math.sin(a) - 1, cx + (R + 7) * math.cos(a) + 1, cy + (R + 7) * math.sin(a) + 1], fill=(90, 98, 120)) for a in [th + k * TAU / 90 for k in range(90)]]; C(R + 2, fill=(12, 10, 18)); C(R, fill=(26, 23, 34))
        for r in range(84, R, 5): C(r, outline=(39, 35, 50) if r % 2 else (33, 30, 43))
        for r in (118, 162, 200): C(r, outline=(16, 14, 22), width=3)
        for a0, wd in ((-.86, .30), (2.28, .30), (1.0, .10)):                                                                  # the light on the grooves stays where it is
            for r in range(82, R - 2, 4): j = .05 * math.sin(r * 1.7); d.arc([cx - r, cy - r, cx + r, cy + r], math.degrees(a0 + j), math.degrees(a0 + wd + j), fill=(84, 78, 106) if r % 3 else (112, 106, 140))
        P = lambda r, a: (cx + r * math.cos(th + a), cy + r * math.sin(th + a))
        d.polygon([P(76, -.055), P(R - 6, -.02), P(R - 6, .02), P(76, .055)], fill=(255, 244, 220)); d.line([P(78, 0), P(R - 8, 0)], fill=(255, 90, 92), width=2)      # a DJ's marker, so that you see it turn
        for k in range(12): r = 96 + (k * 53) % 118; q = P(r, .5 + k * .47); d.rectangle([q[0] - 1, q[1] - 1, q[0] + 1, q[1] + 1], fill=(128, 120, 150))
        C(76, fill=(12, 10, 18)); C(74, fill=(255, 122, 61)); [d.pieslice([cx - 74, cy - 74, cx + 74, cy + 74], math.degrees(th + k * TAU / 8), math.degrees(th + k * TAU / 8 + TAU / 16), fill=(255, 206, 84)) for k in range(8)]; C(44, fill=(255, 240, 214)); hx, hy = P(0, 0)
        self.heart(d, cx, cy + 2, 2.6, (255, 60, 92), th - math.pi / 2); C(4, fill=(30, 22, 34))
        if land > .1 and b >= 0:                                                                                               # a ring where it lands
            r = 30 + 34 * (1 - land); x0, y0, _ = self.tip(0); d.ellipse([x0 + 14 - r, y0 + 8 - r, x0 + 14 + r, y0 + 8 + r], outline=(255, 255, 255), width=3)
        return im

    def heart(self, d, x, y, s, c, a=0., edge=None):
        Q = [(16 * math.sin(t) ** 3, -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, TAU, 40)]; R = lambda k: [(x + s * k * (p * math.cos(a) - q * math.sin(a)) * .62, y + s * k * (p * math.sin(a) + q * math.cos(a)) * .62) for p, q in Q]
        if edge: d.polygon(R(1.22), fill=edge)
        d.polygon(R(1), fill=c)

    # ------------------------------------------------------------------ after it: the bear
    def blob(self, d, shapes, c, o=2):
        """Shapes that read as one: a dark edge round all of them, then the colour."""
        for g, p in [(o, OUT), (0, c)]:
            for kind, q in shapes:
                if kind == 'e': d.ellipse([q[0] - g, q[1] - g, q[2] + g, q[3] + g], fill=p)
                elif kind == 'l': d.line(q[0], fill=p, width=q[1] + 2 * g, joint='curve'); [d.ellipse([x - q[1] / 2 - g, y - q[1] / 2 - g, x + q[1] / 2 + g, y + q[1] / 2 + g], fill=p) for x, y in q[0]]
                else: d.rounded_rectangle([q[0] - g, q[1] - g, q[2] + g, q[3] + g], q[4], fill=p)

    def head(self, mood, red, phones, t, look=0):
        """Drawn upright on its own sheet, turned by whoever hits it."""
        im = Image.new('RGBA', (180, 170)); d = ImageDraw.Draw(im); c, dk, lt = (178, 112, 68), (124, 72, 46), (240, 204, 160); X, Y = 90, 92; f = look
        self.blob(d, [('e', (X - 58, Y - 58, X - 20, Y - 20)), ('e', (X + 20, Y - 58, X + 58, Y - 20)), ('e', (X - 60, Y - 48, X + 60, Y + 46))], c); [d.ellipse([X + q * 39 - 11, Y - 50, X + q * 39 + 11, Y - 29], fill=(236, 150, 140)) for q in (-1, 1)]; d.ellipse([X - 56, Y - 45, X + 56, Y + 20], fill=c)
        d.ellipse([X - 46, Y - 42, X + 10, Y - 26], fill=(194, 128, 82))
        for q, r in zip((-1, 1), red):
            if r > 0: d.ellipse([X + q * 41 - 15, Y + 2, X + q * 41 + 15, Y + 24], fill=tuple(int(a + (b - a) * r) for a, b in zip(c, (244, 74, 84)))); [d.line([X + q * 41 - 8 + 6 * j, Y + 8, X + q * 41 - 11 + 6 * j, Y + 18], fill=(190, 34, 60), width=2) for j in range(3) if r > .7]
        d.ellipse([X - 26 + f, Y - 4, X + 26 + f, Y + 32], fill=lt); d.ellipse([X - 11 + f, Y - 6, X + 11 + f, Y + 8], fill=OUT); d.rectangle([X - 6 + f, Y - 4, X - 1 + f, Y - 2], fill=(255, 255, 255))
        for q in (-1, 1):
            ex, ey = X + q * 28 + f, Y - 12
            if mood == 'wince': d.line([(ex - 10, ey - 8 if q < 0 else ey), (ex + 10 if q < 0 else ex - 10, ey) if q < 0 else (ex + 10, ey - 8)], fill=OUT, width=5); d.line([(ex - 10, ey + 8 if q < 0 else ey), (ex + 10, ey if q < 0 else ey + 8)], fill=OUT, width=5)
            elif mood == 'joy': d.arc([ex - 12, ey - 8, ex + 12, ey + 14], 190, 350, fill=OUT, width=5)
            else:
                big = 13 if mood in ('shock', 'cry') else 12; d.ellipse([ex - big - 1, ey - big - 1, ex + big + 1, ey + big + 1], fill=OUT); d.ellipse([ex - big + 1, ey - big + 1, ex + big - 1, ey + big - 1], fill=(255, 255, 255)); p = 6 if mood == 'shock' else 9; d.ellipse([ex - p, ey - p + 1, ex + p, ey + p + 1], fill=(38, 22, 36)); d.ellipse([ex - p + 1, ey - p + 2, ex - p + 7, ey - p + 8], fill=(255, 255, 255)) if p > 6 else d.rectangle([ex - 3, ey - 3, ex - 1, ey - 1], fill=(255, 255, 255))
                if mood == 'cry': d.ellipse([ex + 1, ey + 3, ex + 6, ey + 8], fill=(255, 255, 255)); d.chord([ex - big, ey - big, ex + big, ey + big], 20, 160, fill=(130, 214, 255)); d.line([(ex - 13 * q - 2, ey - 26 + 0), (ex + 9 * q, ey - 18)], fill=dk, width=5)
        my = Y + 17
        if mood in ('smile', 'joy'): d.chord([X - 13 + f, my - 9, X + 13 + f, my + 11], 0, 180, fill=(120, 30, 50)); d.chord([X - 8 + f, my + 3, X + 8 + f, my + 11], 0, 180, fill=(255, 122, 130))
        elif mood == 'shock': d.ellipse([X - 8 + f, my - 4, X + 8 + f, my + 13], fill=(120, 30, 50))
        elif mood == 'wince': d.line([(X - 13 + f + 5 * j, my + 2 + 5 * (j % 2)) for j in range(6)], fill=OUT, width=3)
        else: d.line([(X - 14 + f + 4 * j, my + 5 + 2.6 * math.sin(j * 1.8 + t * 17)) for j in range(8)], fill=OUT, width=3); d.arc([X - 7 + f, my + 9, X + 7 + f, my + 17], 200, 340, fill=(196, 150, 112), width=2)
        if mood == 'cry':
            for q in (-1, 1):
                for j in range(2): u = (t * .85 + j * .5 + (.25 if q > 0 else 0)) % 1; x, y = X + q * (30 + 5 * u) + f, Y + 2 + 40 * u; r = 4 if u < .8 else 3; d.polygon([(x - r - 1, y), (x + r + 1, y), (x, y - 11)], fill=OUT); d.ellipse([x - r - 1, y - r - 1, x + r + 1, y + r + 1], fill=OUT); d.polygon([(x - r + 1, y), (x + r - 1, y), (x, y - 8)], fill=(130, 214, 255)); d.ellipse([x - r, y - r, x + r, y + r], fill=(130, 214, 255)); d.rectangle([x - 2, y - 1, x - 1, y], fill=(255, 255, 255))
        if phones: self.phones(im, X, Y - 6)
        return im

    def phones(self, im, X, Y, a=0.):
        o = Image.new('RGBA', (170, 170)); d = ImageDraw.Draw(o); d.arc([22, 28, 148, 150], 180, 360, fill=OUT, width=11); d.arc([25, 31, 145, 150], 180, 360, fill=(74, 66, 104), width=5)
        for q in (-1, 1): self.blob(d, [('r', (85 + q * 60 - 10, 74, 85 + q * 60 + 10, 112, 7))], (255, 60, 92)); d.rectangle([85 + q * 60 - 5, 80, 85 + q * 60 - 3, 104], fill=(255, 150, 164))
        o = o.rotate(a, Image.NEAREST); im.alpha_composite(o.crop((max(0, 85 - int(X)), max(0, 90 - int(Y)), 170, 170)), (max(0, int(X) - 85), max(0, int(Y) - 90))) if X > -80 and Y > -80 else None

    def tape(self, im, x, y, a, s=1.):
        o = Image.new('RGBA', (110, 110)); d = ImageDraw.Draw(o); self.blob(d, [('r', (15, 28, 95, 82, 5))], (250, 246, 236)); d.rectangle([21, 34, 89, 60], fill=(255, 122, 160)); d.rectangle([21, 40, 89, 42], fill=(255, 176, 196)); d.rounded_rectangle([30, 48, 80, 68], 6, fill=(56, 40, 66)); [d.ellipse([q - 7, 51, q + 7, 65], fill=(250, 246, 236)) for q in (41, 69)]; [d.ellipse([q - 3, 55, q + 3, 61], fill=(56, 40, 66)) for q in (41, 69)]; d.polygon([(32, 82), (38, 73), (72, 73), (78, 82)], fill=(206, 198, 196)); self.heart(d, 55, 40, 1.0, (255, 48, 80), 0, (255, 255, 255))
        o = o.rotate(a, Image.NEAREST); o = o.resize((int(110 * s),) * 2, Image.NEAREST) if s != 1 else o; q = o.width // 2; im.alpha_composite(o, (int(x) - q, int(y) - q)) if 0 <= x - q and 0 <= y - q and x + q <= im.width and y + q <= im.height else im.paste(o, (int(x) - q, int(y) - q), o)

    def star(self, d, x, y, r, k):
        for c, m in ((OUT, 1.18), ((255, 255, 255), 1.), ((255, 226, 92), .55)): d.polygon([(x + r * m * (1 if j % 2 == 0 else .42) * (1 + .25 * math.sin(j * 5 + k)) * math.cos(j * TAU / 18 + k), y + r * m * (1 if j % 2 == 0 else .42) * (1 + .25 * math.sin(j * 5 + k)) * math.sin(j * TAU / 18 + k)) for j in range(18)], fill=c)

    def room(self, e, t):
        """e = beats since the drop. The strokes go on: down on the beat, up on the offbeat."""
        im = Image.new('RGBA', (w, h), (44, 26, 72)); d = ImageDraw.Draw(im); hit = e >= 2; bob = 0 if hit else -5 * abs(math.sin(math.pi * e)); sad = smooth((e - 4.6) / .8)
        for y in range(0, 330, 12): d.rectangle([0, y, w, y + 11], fill=(50 + y // 12, 26 + y // 26, 86 + y // 9))
        for k in range(30): x, y = (k * 97 + int(e * (0 if hit else 5))) % w, 20 + (k * 53) % 250; c = [(255, 214, 92), (255, 122, 160), (110, 230, 220)][k % 3]; d.rectangle([x, y, x + 4, y + 4], fill=c)
        for k in range(9): x = 4 + 32 * k; y = 12 + int(7 * math.sin(k * .8)); d.polygon([(x, y), (x + 21, y + 2), (x + 10, y + 22)], fill=[(255, 90, 120), (255, 214, 92), (110, 230, 220), (150, 220, 90)][k % 4])
        for k, (kind, x, y, s, c) in enumerate([('cat', 34, 224, 1.25, (250, 160, 70)), ('duck', 238, 226, 1.2, (255, 220, 80)), ('rabbit', 74, 196, .95, (240, 232, 240)), ('frog', 200, 194, .98, (110, 200, 90)), ('ghost', 16, 292, 1.3, (206, 226, 255)), ('pig', 256, 294, 1.3, (255, 158, 178))][2:4] + [('cat', 34, 226, 1.25, (250, 160, 70)), ('duck', 238, 228, 1.2, (255, 220, 80)), ('ghost', 14, 296, 1.35, (206, 226, 255)), ('pig', 257, 298, 1.35, (255, 158, 178))]): self.animal(d, kind, x, y + bob * (1 if k % 2 else .6), s, c, t, k, hit)
        if sad > 0: o = Image.new('RGBA', (w, h), (18, 8, 40, int(150 * sad))); g = ImageDraw.Draw(o); g.polygon([(105, 0), (165, 0), (236, h), (34, h)], fill=(18, 8, 40, int(36 * sad))); im.alpha_composite(o); d = ImageDraw.Draw(im)
        # the bear
        A = 0.; dx = 0.; mood = 'joy' if e < .45 else 'smile'; red = [0., 0.]
        if e >= 2: mood = 'shock'
        for b, s, i in ((3.5, 1, 0), (4.0, -1, 1)):
            if e >= b: v = (e - b); A = -s * 30 * math.exp(-3.2 * v) * math.cos(5 * v); dx = s * 20 * math.exp(-3. * v); mood = 'wince'; red[i] = 1.
        if e >= 4.85: mood = 'cry'
        if 2 <= e < 3.5: dx = 3 * math.exp(-5 * ((e - 2) % .5)) * (-1 if int((e - 2) * 2) % 2 == 0 else 1)
        x, y = 135, 236 + bob * .8 + 7 * sad; body = (178, 112, 68); hx, hy = x + dx, y - 6; reach = smooth((e - .7) / .35) * (e < 2); up = 1 - reach
        self.blob(d, [('e', (x - 46, y + 18, x + 46, y + 140))], body); d.ellipse([x - 27, y + 44, x + 27, y + 130], fill=(240, 204, 160)); arm = lambda P: self.blob(d, [('l', (P, 20))], body)
        if e < 2: gx, gy = x + 4 * reach, y + 92 - 20 * reach + (2 * math.sin(e * 12) if e > .7 else 0); gs = 1 + .34 * reach
        else: gx = gy = None
        H = self.head(mood, red, e < 3, t); H = H.rotate(A, Image.NEAREST, center=(90, 130)); im.alpha_composite(H, (int(hx - 90), int(hy - 92))); d = ImageDraw.Draw(im)
        if e < 2: arm([(x - 40, y + 58), (x - 48, y + 92), (gx - 40 * gs, gy + 4)]); arm([(x + 40, y + 58), (x + 48, y + 92), (gx + 40 * gs, gy + 4)]); self.tape(im, gx, gy, 5 * math.sin(e * 6), gs); d = ImageDraw.Draw(im); [self.blob(d, [('e', (gx + q * 40 * gs - 11, gy - 5, gx + q * 40 * gs + 11, gy + 15))], (196, 128, 82)) for q in (-1, 1)]
        elif e < 4.7: q = smooth((e - 2) / .2); arm([(x - 40, y + 58), (x - 62, y + 74 - 14 * q), (x - 64, y + 50 - 14 * q)]); arm([(x + 40, y + 58), (x + 62, y + 74 - 14 * q), (x + 64, y + 50 - 14 * q)])
        else: arm([(x - 40, y + 58), (x - 44, y + 90), (x - 16, y + 104)]); arm([(x + 40, y + 58), (x + 44, y + 90), (x + 16, y + 104)])
        # his desk
        T = 352; d.rectangle([0, T - 3, w, h], fill=OUT); d.rectangle([0, T, w, T + 44], fill=(38, 168, 158)); d.rectangle([0, T, w, T + 3], fill=(116, 226, 208)); d.rectangle([0, T + 44, w, T + 48], fill=(16, 96, 98)); d.rectangle([0, T + 48, w, h], fill=(27, 122, 122))
        for k in range(4): X = 12 + 66 * k; d.rounded_rectangle([X, T + 58, X + 50, h + 20], 6, fill=(20, 100, 102)); [d.ellipse([X + 25 - r, T + 90 - r, X + 25 + r, T + 90 + r], fill=c) for r, c in ((20, (16, 80, 84)), (15 + (2 if (e % 1) < .2 else 0), (44, 38, 58)), (6, (90, 82, 112)))]
        cx, cy, rx, ry = 135, T + 20, 74, 17; E = lambda p, **q: d.ellipse([cx - rx * p, cy - ry * p, cx + rx * p, cy + ry * p], **q); E(1.08, fill=(16, 96, 98)); E(1, fill=(26, 23, 34)); [E(p, outline=(50, 45, 64)) for p in (.9, .78, .66, .54)]; E(.36, fill=(255, 122, 61)); a = t * TAU * .75; [d.line([(cx + rx * .4 * math.cos(a + q), cy + ry * .4 * math.sin(a + q)), (cx + rx * .95 * math.cos(a + q), cy + ry * .95 * math.sin(a + q))], fill=(255, 244, 220), width=2) for q in (0,)]; d.ellipse([cx - 2, cy - 2, cx + 2, cy + 1], fill=OUT)
        cup = lambda X, Y, a: self.cup(im, X, Y, a)
        if e < 2.5: cup(232, T - 14, 0)
        # what flew
        g = lambda v, x0, y0, vx, vy, G=190: (x0 + vx * v, y0 + vy * v + G * v * v)
        if e >= 2:
            v = e - 2; X, Y = g(v, x, y + 72, -72, -70); end = 1.03
            if v < end: self.tape(im, X, Y, 340 * v, 1.2)
            else: X, Y = g(end, x, y + 72, -72, -70); self.tape(im, 58, T + 14, 14, .95)
            d = ImageDraw.Draw(im); P = [(x - 6 + (min(X, 200) - x) * u + 9 * math.sin(u * 17 + v * 2), y + 74 + (Y - y - 74) * u + 11 * math.cos(u * 13)) for u in np.linspace(0, 1, 26)] if v < end else [(58 + 86 * u + 10 * math.sin(u * 19), T + 22 + 14 * u + 11 * math.cos(u * 23)) for u in np.linspace(0, 1, 40)]; d.line(P, fill=OUT, width=4); d.line(P, fill=(122, 74, 62), width=2)
        if e >= 2.5:
            v = e - 2.5
            if v < 1.1:
                X, Y = g(v, 232, T - 14, 40, -330, 300); cup(X, Y, -420 * v); d = ImageDraw.Draw(im)
                for k in range(9): X, Y = g(v, 226, T - 34, 90 * math.sin(k * 2.4), -150 - 23 * k, 330); d.ellipse([X - 4, Y - 4, X + 4, Y + 4], fill=OUT); d.ellipse([X - 3, Y - 3, X + 3, Y + 3], fill=(255, 122, 200))
            d = ImageDraw.Draw(im)
            if v > .4: d.ellipse([196, T + 8, 262, T + 24], fill=OUT); d.ellipse([198, T + 9, 260, T + 22], fill=(255, 122, 200))
        if 3 <= e < 4.3: v = e - 3; X, Y = g(v, x, y - 6, -150, -150, 210); self.phones(im, X, Y, 300 * v); d = ImageDraw.Draw(im)
        # each stroke, seen for a moment: the way it went and where it hit
        spot = dict(tape=(x, y + 74), cup=(230, T - 26), phones=(x + 40, y - 58)); chk = {3.5: (x - 40, y + 12), 4.0: (x + 40, y + 12)}
        for b, k in self.hits:
            v = e - b
            if 0 <= v < .30:
                X, Y = chk.get(b) or spot[k]; dn = b % 1 == 0; q = v / .3
                if v < .2: o = Image.new('RGBA', (w, h)); g2 = ImageDraw.Draw(o); [g2.line([(X + (90 if dn else -90) * (1 - u) + j * 5, Y + (-110 if dn else 90) * (1 - u) + j * 6) for u in np.linspace(q, 1, 8)], fill=(255, 255, 255, 150 - 30 * abs(j)), width=5) for j in (-2, 0, 2)]; im.alpha_composite(o); d = ImageDraw.Draw(im)
                self.star(d, X, Y, 34 * (1 - .35 * q), b)
        return im

    def cup(self, im, X, Y, a):
        o = Image.new('RGBA', (70, 70)); d = ImageDraw.Draw(o); d.line([(37, 20), (46, 4)], fill=OUT, width=6); d.line([(37, 20), (46, 4)], fill=(255, 90, 92), width=3); d.polygon([(20, 18), (50, 18), (45, 56), (25, 56)], fill=OUT); d.polygon([(23, 21), (47, 21), (43, 53), (27, 53)], fill=(255, 122, 200)); d.rectangle([22, 20, 48, 24], fill=(255, 255, 255)); self.heart(d, 35, 38, .7, (255, 255, 255)); o = o.rotate(a, Image.NEAREST); im.paste(o, (int(X) - 35, int(Y) - 35), o)

    def animal(self, d, kind, x, y, s, c, u, k, gasp):
        S = lambda *v: [int(round(x + a * s)) if i % 2 == 0 else int(round(y + a * s)) for i, a in enumerate(v)]; dk = tuple(int(v * .62) for v in c); E = lambda *v, **q: d.ellipse(S(*v), **q); blink = (u + k * .37) % 2.3 < .1
        E(-18, 24, 18, 34, fill=(48, 26, 70)); 
        if kind == 'ghost': d.rectangle(S(-16, -18, 16, 22), fill=c); E(-16, -34, 16, 0, fill=c); [E(-16 + 11 * j, 16, -6 + 11 * j, 28, fill=c) for j in range(3)]
        else: E(-15, -4, 15, 30, fill=dk); E(-14, -6, 14, 28, fill=c); E(-8, 2, 8, 26, fill=tuple(min(255, int(v * 1.0 + 50)) for v in c)); [E(q * 12 - 5, 22, q * 12 + 5, 32, fill=dk) for q in (-1, 1)]; [E(q * 17 - 5, 0, q * 17 + 5, 16, fill=c) for q in (-1, 1)]
        if kind != 'ghost':
            if kind == 'cat': [d.polygon(S(q * 17, -40, q * 17, -22, q * 5, -32), fill=c) for q in (-1, 1)]
            if kind == 'rabbit': [E(q * 8 - 5, -60, q * 8 + 5, -26, fill=c) for q in (-1, 1)]; [E(q * 8 - 2, -55, q * 8 + 2, -32, fill=(255, 170, 190)) for q in (-1, 1)]
            if kind in ('bear', 'pig'): [E(q * 14 - 7, -42, q * 14 + 7, -28, fill=c) for q in (-1, 1)]; [E(q * 14 - 3, -39, q * 14 + 3, -32, fill=dk) for q in (-1, 1)]
            if kind == 'frog': [E(q * 10 - 8, -42, q * 10 + 8, -26, fill=c) for q in (-1, 1)]
            E(-19, -37, 19, -2, fill=c)
        ey = -34 if kind == 'frog' else -22; q0 = 9
        for q in (-1, 1):
            if blink: d.line(S(q * q0 - 5, ey, q * q0 + 5, ey), fill=(30, 20, 34), width=max(1, int(s * 1.4)))
            else: E(q * q0 - 7, ey - 7, q * q0 + 7, ey + 7, fill=(255, 255, 255)); E(q * q0 - 3, ey - 2, q * q0 + 3, ey + 4, fill=(24, 16, 30)); E(q * q0 - 2, ey - 1, q * q0 - 0, ey + 1, fill=(255, 255, 255))
        if kind == 'duck': E(-9, -17, 9, -8, fill=(255, 140, 40)); d.line(S(-7, -12, 7, -12), fill=(200, 90, 20))
        elif kind == 'pig': E(-8, -17, 8, -6, fill=(255, 190, 204)); [E(q * 3 - 1, -13, q * 3 + 1, -10, fill=(200, 90, 120)) for q in (-1, 1)]
        elif kind == 'bear': E(-10, -18, 10, -4, fill=(232, 190, 150)); E(-4, -18, 4, -12, fill=(40, 24, 26))
        elif kind != 'frog': E(-2, -15, 2, -12, fill=(230, 100, 120))
        my = -6 if kind == 'frog' else -5
        if gasp: E(-3, my - 3, 3, my + 4, fill=(90, 30, 50))
        elif kind != 'duck': d.arc(S(-5, my - 6, 5, my + 1), 10, 170, fill=(70, 30, 50), width=max(1, int(s * 1.6)))
        if kind in ('cat', 'pig', 'rabbit') : px = 0; d.polygon(S(-7, -36, 7, -36, 1, -56 if kind != 'rabbit' else -50), fill=[(255, 90, 120), (110, 230, 220), (255, 214, 92)][k % 3])

    # ------------------------------------------------------------------ one picture
    def frame(self, f):
        t = f / FPS; b = t / self.B; e = b - self.S['intro']; shake = 0
        if e < 0: im = self.record(b); self.finger(im, b)
        else:
            im = self.room(e, t)
            if e < 1.62: self.finger(im, b, clamp((1.62 - e) / .25))                                # it keeps time with the song for a beat and a half, then only yours does
            z = 1 + .10 * math.exp(-e * 5) + .42 * smooth((e - 4.9) / 4.2); H2, W2 = h / z, w / z; cy = 240 + (238 - 240) * smooth((e - 4.9) / 2) + 8 * smooth((e - 4.9) / 3); im = im.crop((int(135 - W2 / 2), int(cy - H2 / 2), int(135 - W2 / 2) + int(W2), int(cy - H2 / 2) + int(H2))).resize((w, h), Image.NEAREST); v = [e - x for x, _ in self.hits if 0 <= e - x < .22]; shake = int(5 * (1 - v[-1] / .22)) * (1 if f % 2 else -1) if v else 0
        im = im.convert('RGB').resize((w * Z, h * Z), Image.NEAREST)
        if shake: a = np.pad(np.asarray(im), ((24, 24), (24, 24), (0, 0)), 'edge'); im = Image.fromarray(a[24 + shake * 2:24 + shake * 2 + h * Z, 24 + shake * Z:24 + shake * Z + w * Z])
        d = ImageDraw.Draw(im); F = font('Montserrat-ExtraBold.ttf', 84)
        def words(s, y, F, fill=(255, 255, 255)): [d.text((540, y + 98 * j), l, font=F, fill=fill, anchor='mm', stroke_width=11, stroke_fill=(20, 12, 24)) for j, l in enumerate(s.split('\n'))]
        if e < .5: words('move your finger\nlike this', 300, F)
        elif e < 2:
            q = smooth((e - .5) / .15); x0, y0, x1, y1 = 60, 250 - 20 * q, 700, 470 - 20 * q; d.rounded_rectangle([x0 - 10, y0 - 10, x1 + 10, y1 + 10], 58, fill=(20, 12, 24)); d.polygon([(400, y1), (520, y1), (520, y1 + 84)], fill=(20, 12, 24)); d.rounded_rectangle([x0, y0, x1, y1], 50, fill=(255, 255, 255)); d.polygon([(418, y1 - 4), (505, y1 - 4), (508, y1 + 60)], fill=(255, 255, 255)); [d.text((380, y0 + 68 + 84 * j), l, font=font('Montserrat-ExtraBold.ttf', 68), fill=(40, 24, 44), anchor='mm') for j, l in enumerate(('i made you', 'a mixtape!'))]
        got = [x for x, s in self.say if t >= s - .03]
        if got:
            i = 0; L = font('Montserrat-ExtraBold.ttf', 96)
            for j, n in enumerate(self.S['rows']):
                row = [x for x, _ in self.say][i:i + n]; W = [d.textlength(x + ' ', font=L) for x in row]; X = 540 - (sum(W) - d.textlength(' ', font=L)) / 2
                for k, x in enumerate(row):
                    if i + k < len(got): d.text((X, 300 + 116 * j), x, font=L, fill=(255, 226, 92) if i + k == len(got) - 1 and t < self.say[-1][1] + .6 else (255, 255, 255), anchor='lm', stroke_width=12, stroke_fill=(20, 12, 24))
                    X += W[k]
                i += n
        d.text((70, 1608), '♪', font=font('LiberationSans-Regular.ttf', 36), fill=(255, 255, 255), anchor='ls', stroke_width=4, stroke_fill=(20, 12, 24)); d.text((104, 1608), self.song['title'].replace('’', "'") + ' · @close__quarters', font=font('Inter-Bold.otf', 31), fill=(255, 255, 255), anchor='ls', stroke_width=4, stroke_fill=(20, 12, 24)); return im


def main():
    d, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); F = Film(d, seed); print('finger: %d strokes to the beat, song in at %.2f, %.2f s; says %s' % (F.S['intro'], F.E, F.dur, ' '.join('%s@%.2f' % x for x in F.say)), flush=True)
    if '--frames' in sys.argv:
        ims = [F.frame(int(x)).resize((360, 640), Image.LANCZOS) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; c = min(6, len(ims)); s = Image.new('RGB', (360 * c, 640 * ((len(ims) + c - 1) // c))); [s.paste(m, (360 * (i % c), 640 * (i // c))) for i, m in enumerate(ims)]; s.save(out); return
    tmp = out[:-4] + '.wav'; o = wave.open(tmp, 'wb'); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(F.audio, -1, 1) * 32000).astype('<i2').tobytes()); o.close()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (w * Z, h * Z), '-r', str(FPS), '-i', '-', '-i', tmp, '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(F.n): p.stdin.write(F.frame(f).tobytes())
    p.stdin.close(); p.wait(); os.remove(tmp); K.pick('gag', ['mixtape'], random.Random(seed)); json.dump(dict(K.record(), plan=dict(t0=F.S['parts'][0][0], t1=F.S['parts'][-1][0] + F.S['parts'][-1][1] * F.B)), open(out[:-4] + '.json', 'w')); print('done', out)


if __name__ == '__main__': main()
