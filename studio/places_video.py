#!/usr/bin/env python3
"""sonic.dancer, style `places` (2026-12-22): the same song heard from seven places. It never stops; where you are changes every
two bars (one in slow songs): a phone, a car outside, next door, a club bathroom, someone else's earbuds, under water, the studio.

    python studio/places_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]     (CQ_WINDOW="t0,t1")

After a reel Dylan sent (vrtonung: one song through five headphones, 19K likes): one unbroken song, one thing changing, a question
at the end. Ours has places instead of other people's products, so there is nothing to get wrong about a brand, and it says
"simulated". Every place keeps enough between 250 and 900 Hz to be heard on a phone (2026-12-22: the first mix was all bass, silence for most viewers).
What you hear is made here: an equaliser (CURVE, the line drawn on screen is this filter's own response), a room
(a decaying noise burst folded over the song), width and drive. Knobs: order (which places; SUBJECT), ask (the last line)."""
import json, math, os, random, subprocess, sys, tempfile
import numpy as np, cv2, cairocffi as cairo
from scipy import signal
import soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(HERE, 'mathviz')]
import knobs as K, pagetake as PT

W, H, FPS, SR = 1080, 1920, 30, 48000
# name on screen, page colours (back, glow, ink), curve (Hz: dB), room (seconds, share), width (0 mono .. 1 as mixed), drive, level (dB)
P = {
    'phone':  ("your phone's speaker", ('#ff5a3c', '#ff8a5c', '#fff3e6'), {20: -60, 180: -42, 350: -16, 700: -2, 1500: 4, 3000: 6, 5000: 1, 9000: -8, 16000: -24}, (0, 0), 0, 2.4, -3),
    'car':    ('the car outside', ('#1b1f4a', '#3a3f9a', '#ffd257'), {20: -10, 50: 2, 90: 4, 180: 3, 320: 6, 600: -1, 1100: -14, 2500: -28, 6000: -46, 16000: -70}, (.22, .18), .1, 3.4, 1),
    'wall':   ('next door, 2 am', ('#2f6b5e', '#4d9a86', '#ffe9c4'), {20: -14, 60: -4, 120: -2, 250: 6, 420: 5, 650: -6, 1200: -20, 4000: -42, 16000: -70}, (.5, .34), 0, 1.0, -2),
    'club':   ('the club bathroom', ('#5a1a6e', '#b03ac0', '#7df0e0'), {20: -10, 60: -2, 120: 0, 300: 5, 700: 5, 1300: 0, 2600: -8, 5000: -17, 16000: -40}, (1.5, .58), .8, 1.0, 0),
    'buds':   ("someone else's earbuds", ('#ffd23f', '#ffe682', '#2a2320'), {20: -70, 300: -48, 800: -26, 2000: -9, 4000: 2, 7000: 5, 10000: 3, 16000: -6}, (.12, .08), 0, 1.0, -7),
    'water':  ('under water', ('#0a5a8a', '#1f9ac0', '#e2fbff'), {20: -14, 80: -6, 200: 2, 400: 6, 800: 2, 1300: -10, 2200: -26, 5000: -50, 16000: -75}, (2.4, .62), .5, 1.0, 0),
    'studio': ('the studio', ('#161314', '#c23a2a', '#fff3e6'), {20: 0, 16000: 0}, (0, 0), 1, 1.0, 0),
}
ORDERS = {'phone first': ['phone', 'car', 'wall', 'club', 'buds', 'water', 'studio'], 'car first': ['car', 'buds', 'club', 'phone', 'water', 'wall', 'studio'], 'wall first': ['wall', 'phone', 'water', 'car', 'buds', 'club', 'studio']}
ASKS = ['where would you stay?', 'where did you hear it best?', 'which one is your life?']
hexa = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
F = np.geomspace(28, 16000, 260)
smooth = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a))))


def fir(curve):
    f = sorted(curve); g = np.interp(np.log(np.maximum(np.linspace(0, SR / 2, 2049), 15)), np.log(f), [curve[k] for k in f]); return signal.firwin2(4095, np.linspace(0, 1, 2049), 10 ** (g / 20))


def heard(y, name, rng):
    """The song (n x 2) as it sounds from there, and the filter's own response in dB at F."""
    _n, _c, curve, (rt, wet), width, drive, level = P[name]
    h = fir(curve); w, r = signal.freqz(h, worN=F, fs=SR); db = 20 * np.log10(np.abs(r) + 1e-6)
    if name == 'studio': return y * 1.75, db * 0      # the pay-off: the biggest of the seven, on a phone too
    m = y.mean(1, keepdims=True); x = m + (y - m) * width; x = np.stack([signal.fftconvolve(x[:, c], h, 'full')[2047:2047 + len(y)] for c in (0, 1)], 1)
    if name == 'water': t = np.arange(len(x)) / SR; at = np.clip(np.arange(len(x)) - (.0045 + .0035 * np.sin(2 * np.pi * .9 * t)) * SR, 0, len(x) - 1); x = np.stack([np.interp(at, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1)      # it wobbles down there
    if wet:
        n = int(rt * 1.3 * SR); t = np.arange(n) / SR; ir = rng.normal(0, 1, (n, 2)) * np.exp(-6.9 * t / rt)[:, None]; ir *= np.minimum(1, t / .012)[:, None]; ir /= np.sqrt((ir ** 2).sum(0)); s = np.stack([signal.fftconvolve(x[:, c], ir[:, c], 'full')[:len(y)] for c in (0, 1)], 1)
        x = x * (1 - wet) + s * wet * 1.1
    q = np.sqrt((x ** 2).mean()) + 1e-9; x = x / q * .16
    if drive > 1: x = np.tanh(x * drive * 1.6) / 1.6; x = x / (np.sqrt((x ** 2).mean()) + 1e-9) * .16
    return x * 10 ** (level / 20), db


class Run:
    def __init__(self, song_dir, seed):
        r = random.Random(seed * 7919 + 307); self.order = ORDERS[K.pick('order', list(ORDERS), r)]; self.ask = K.pick('ask', ASKS, r); self.song = PT.song_of(song_dir); rng = np.random.default_rng(seed)
        w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 30.0; bt = [b for b in self.song['beat_times'] if b >= t0 - .01]; spb = bt[1] - bt[0]; each = 8 if spb * 8 < 5.2 else 4
        n = len(self.order) * each; assert len(bt) > n + 2, 'the song ends too soon'; self.beats = np.array(bt[:n + 1]) - bt[0]; self.t0 = bt[0]; self.cut = [self.beats[i * each] for i in range(len(self.order) + 1)]; self.dur = self.cut[-1]; self.n = int(self.dur * FPS)
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % self.t0, '-t', '%.4f' % (self.dur + .1), '-i', PT.master_of(song_dir), '-ar', str(SR), '-ac', '2', '-f', 'f32le', '-'], capture_output=True).stdout; y = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)
        N = int(self.dur * SR); y = y[:N]; y = y / (np.sqrt((y ** 2).mean()) + 1e-9) * .16; out = np.zeros_like(y); self.db = {}; fade = int(.012 * SR)
        for i, name in enumerate(self.order):
            z, self.db[name] = heard(y, name, rng); a, b = int(self.cut[i] * SR), min(len(y), int(self.cut[i + 1] * SR)); e = np.ones(len(y)); e[:max(0, a - fade)] = 0; e[b:] = 0
            if i: e[a - fade:a] = np.linspace(0, 1, fade)
            if i < len(self.order) - 1: e[b - fade:b] = np.linspace(1, 0, fade)
            out += z * e[:, None]
        out *= .98 / max(1, np.abs(out).max() / 1.25); self.audio = np.tanh(out * 1.15) * .84; self.audio[-int(.25 * SR):] *= np.linspace(1, 0, int(.25 * SR))[:, None]
        k = SR // FPS; m = self.audio.mean(1); L = np.array([np.sqrt((m[i * k:(i + 1) * k] ** 2).mean()) if i * k < len(m) else 0 for i in range(self.n)]); B, A = signal.butter(2, 150 / (SR / 2)); lo = signal.lfilter(B, A, y.mean(1)); Lo = np.array([np.sqrt((lo[i * k:(i + 1) * k] ** 2).mean()) for i in range(self.n)])
        self.lev = np.clip(L / (np.percentile(L, 92) + 1e-9), 0, 1.3); self.low = np.clip(Lo / (np.percentile(Lo, 94) + 1e-9), 0, 1.25)

    # ------------------------------------------------------------ drawing
    def frame(self, i):
        t = i / FPS; s = max(0, min(len(self.order) - 1, int(np.searchsorted(self.cut, t + 1e-6)) - 1)); name = self.order[s]; a = t - self.cut[s]; label, cols, *_ = P[name]; bg, glow, ink = map(hexa, cols); lev, low = float(self.lev[i]), float(self.low[i]); b = int(np.searchsorted(self.beats, t + 1e-6)) - 1; kick = math.exp(-6 * (t - self.beats[b]))
        A = np.zeros((H, W, 4), np.uint8); sf_ = cairo.ImageSurface.create_for_data(memoryview(A.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4); c = cairo.Context(sf_); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); self.c = c
        g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *bg); g.add_color_stop_rgb(1, *[v * .78 for v in bg]); c.set_source(g); c.paint()
        rg = cairo.RadialGradient(540, 800, 60, 540, 800, 640 + 120 * low); rg.add_color_stop_rgba(0, *glow, .9); rg.add_color_stop_rgba(1, *glow, 0); c.set_source(rg); c.paint()
        for k in range(4): r = 330 + 95 * k + 60 * ((t * 1.2) % 1) ; c.arc(540, 800, r, 0, 2 * math.pi); c.set_source_rgba(*ink, .10 * (1 - k / 5) * (.4 + lev)); c.set_line_width(5); c.stroke()
        pop = 1 + .10 * math.exp(-9 * a) * math.cos(a * 22); c.save(); c.translate(540, 800); c.scale(pop, pop); getattr(self, name)(c, t, lev, low, kick, ink, bg, glow); c.restore()
        # the filter's own curve, drawn as it changes from the last place's
        prev = self.db[self.order[s - 1]] if s else self.db[name] * 0; q = smooth(0, .28, a); d = np.clip(prev * (1 - q) + self.db[name] * q, -42, 12); X = 90 + 900 * np.arange(len(F)) / (len(F) - 1); Y = 1262 - d * 3.4 - 6 * lev * np.sin(np.arange(len(F)) * .5 + t * 30) * np.clip((d + 42) / 42, 0, 1)
        c.set_source_rgba(*ink, .28); c.set_line_width(3); c.move_to(90, 1262); c.line_to(990, 1262); c.stroke(); c.move_to(X[0], 1408); [c.line_to(x, y) for x, y in zip(X, Y)]; c.line_to(X[-1], 1408); c.close_path(); c.set_source_rgba(*ink, .20); c.fill(); c.move_to(X[0], Y[0]); [c.line_to(x, y) for x, y in zip(X, Y)]; c.set_source_rgb(*ink); c.set_line_width(9); c.stroke()
        # where we are in the video
        n = len(self.order); w = 900 / n
        for k in range(n):
            x = 90 + k * w; c.rectangle(x + 5, 1446, w - 10, 16); c.set_source_rgba(*ink, .25); c.fill(); u = min(1, max(0, (t - self.cut[k]) / (self.cut[k + 1] - self.cut[k])))
            if u > 0: c.rectangle(x + 5, 1446, (w - 10) * u, 16); c.set_source_rgb(*ink); c.fill()
        sf_.flush(); im = A[..., 2::-1].copy(); last = s == n - 1 and a > (self.cut[-1] - self.cut[-2]) * .5
        return self.words(im, label, ink, bg, a, last)

    def words(self, im, label, ink, bg, a, last):
        from PIL import Image, ImageDraw, ImageFont
        if not hasattr(self, 'ft'): f = os.path.join(REPO, 'fonts', 'Poppins-Bold.ttf'); self.ft = lambda s: ImageFont.truetype(f, s); self.c_ = {}
        p = Image.fromarray(im); d = ImageDraw.Draw(p); I = tuple(int(v * 255) for v in ink); top = self.ask if last else 'the same song, from'; s = 84
        while d.textlength(label, font=self.ft(s)) > 960: s -= 4
        s2 = int(s * (1 + .10 * math.exp(-12 * a))); d.text((540, 262), top, font=self.ft(48), fill=I, anchor='mm'); d.text((540, 350), label, font=self.ft(s2), fill=I, anchor='mm')
        d.text((540, 1506), '%s - Close Quarters  (simulated)' % self.song['title'], font=self.ft(28), fill=I, anchor='mm'); return np.asarray(p)

    # each place, about 640 x 640 around the middle. ink on the page's own colour
    def rr(self, x, y, w, h, r): c = self.c; c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2); c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

    def fs(self, fill, line=None, w=10): c = self.c; c.set_source_rgb(*fill); (c.fill_preserve if line else c.fill)(); line and (c.set_source_rgb(*line), c.set_line_width(w), c.stroke())

    def phone(self, c, t, lev, low, kick, ink, bg, glow):
        dk = (.16, .10, .10); c.rotate(-.12 + .012 * math.sin(t * 60) * lev); self.rr(-165, -310, 330, 620, 52); self.fs(dk, ink, 12); self.rr(-138, -270, 276, 520, 26); self.fs(glow)
        for k in range(9): h = 40 + 170 * lev * (.4 + .6 * abs(math.sin(k * 1.7 + t * 11))); self.rr(-112 + k * 25.5, -20 - h / 2, 16, h, 8); self.fs(ink)
        for k in range(6): c.arc(-50 + k * 20, 282, 5.5, 0, 6.3); self.fs(ink)
        for k in range(3): c.arc(0, 300, 110 + 75 * k + 30 * lev, .75, 2.39); c.set_source_rgba(*ink, .9 - .25 * k); c.set_line_width(14); c.stroke()

    def car(self, c, t, lev, low, kick, ink, bg, glow):
        y = -26 * low; c.save(); c.translate(0, y); body = (.90, .27, .24)
        c.move_to(-330, 90); c.curve_to(-335, -10, -260, -40, -190, -46); c.curve_to(-130, -160, -80, -178, 20, -178); c.curve_to(130, -178, 170, -110, 205, -50); c.curve_to(300, -40, 335, -10, 332, 90); c.close_path(); self.fs(body, ink, 11)
        for pts in ([(-150, -52), (-92, -138), (-14, -142), (-14, -52)], [(18, -52), (18, -142), (100, -128), (150, -52)]): c.move_to(*pts[0]); [c.line_to(*q) for q in pts[1:]]; c.close_path(); self.fs((1, .86, .42) if kick > .35 else (.98, .70, .30), ink, 9)
        c.arc(306, 26, 20, 0, 6.3); self.fs((1, .95, .7)); c.restore()
        for x in (-195, 195): c.arc(x, 96, 74, 0, 6.3); self.fs((.10, .09, .16), ink, 10); c.arc(x, 96, 30, 0, 6.3); self.fs(ink)
        for k in range(3): c.arc(0, y - 60, 300 + 60 * k + 50 * low, 3.5 + .1 * k, 5.92 - .1 * k); c.set_source_rgba(*ink, (.85 - .25 * k) * min(1, low)); c.set_line_width(13); c.stroke()
        c.move_to(-420, 176); c.line_to(420, 176); c.set_source_rgb(*ink); c.set_line_width(8); c.stroke()

    def wall(self, c, t, lev, low, kick, ink, bg, glow):
        j = 9 * low * math.sin(t * 40); c.rectangle(-40, -340, 54, 690); self.fs(tuple(v * .55 for v in bg), ink, 8)                      # you on the left, them on the right
        self.rr(-360, 110, 300, 70, 26); self.fs(ink); c.rectangle(-350, 170, 280, 60); self.fs(tuple(v * .6 for v in bg)); self.rr(-352, 60, 104, 66, 24); self.fs((1, 1, 1)); c.arc(-290, 70, 50, 0, 6.3); self.fs((.93, .70, .53), tuple(v * .5 for v in bg), 7)
        for x in (-308, -272): c.move_to(x - 10, 66); c.line_to(x + 10, 66); c.set_source_rgb(.16, .1, .1); c.set_line_width(6); c.stroke()
        c.move_to(-302, 94); c.line_to(-280, 92); c.stroke(); self.rr(-250, 96, 170, 74, 30); self.fs((.95, .45, .35))
        c.save(); c.translate(-190 + j * .4, -190); c.rotate(.05 * low * math.sin(t * 34)); self.rr(-62, -78, 124, 156, 6); self.fs((1, .93, .78), ink, 7); c.arc(0, -8, 34, 0, 6.3); self.fs((.95, .45, .35)); c.restore()
        for k in range(3): c.arc(40, -20, 60 + 60 * k + 26 * low, 2.45, 3.83); c.set_source_rgba(*ink, (.9 - .25 * k) * min(1, .3 + low)); c.set_line_width(12); c.stroke()
        for k, x in enumerate((130, 235, 335)): q = -34 * abs(math.sin(t * 6.2 + k * 1.3)); arm = .9 * math.sin(t * 6.2 + k); c.arc(x, 20 + q, 36, 0, 6.3); self.fs(ink); self.rr(x - 32, 62 + q, 64, 130, 26); self.fs([(.95, .45, .35), (1, .80, .35), (.55, .85, .95)][k]); [(c.move_to(x + s * 26, 84 + q), c.line_to(x + s * 66, 10 + q - 40 * arm * s), c.set_source_rgb(*ink), c.set_line_width(15), c.stroke()) for s in (-1, 1)]; [(c.move_to(x + s * 14, 190 + q), c.line_to(x + s * 18, 236), c.set_line_width(17), c.stroke()) for s in (-1, 1)]
        c.move_to(-400, 240); c.line_to(400, 240); c.set_source_rgb(*ink); c.set_line_width(8); c.stroke()

    def club(self, c, t, lev, low, kick, ink, bg, glow):
        hue = [(.49, .94, .88), (1, .42, .72), (1, .84, .35)][int(t * 2) % 3]
        for x in (-330, -110, 110): c.rectangle(x, -300, 206, 560); self.fs(tuple(v * .62 for v in bg), ink, 9); c.arc(x + 172, -10, 11, 0, 6.3); self.fs(ink)
        c.move_to(110, -300); c.line_to(316, -300); c.line_to(316, 260); c.line_to(110, 260); c.close_path(); c.set_source_rgb(*hue); c.fill(); c.move_to(110, -300); c.line_to(210 - 26 * low, -262); c.line_to(210 - 26 * low, 292); c.line_to(110, 260); c.close_path(); self.fs(tuple(v * .8 for v in bg), ink, 9)           # the door to the floor, open a crack
        for k in range(3): x = 238 + 34 * k; q = -20 * abs(math.sin(t * 6.4 + k)); c.arc(x, 90 + q, 24, 0, 6.3); c.set_source_rgba(.12, .03, .16, .9); c.fill(); self.rr(x - 24, 114 + q, 48, 150, 20); c.set_source_rgba(.12, .03, .16, .9); c.fill()
        for x, w in ((-240, 'was'), (-10, 'here')): c.save(); c.translate(x, -120); c.rotate(-.12); c.select_font_face('DejaVu Sans', cairo.FONT_SLANT_ITALIC, cairo.FONT_WEIGHT_BOLD); c.set_font_size(52); c.move_to(-60, 0); c.set_source_rgba(*ink, .85); c.show_text(w); c.restore()
        self.rr(-300, 292, 400, 46, 20); self.fs((1, 1, 1)); c.move_to(-100, 292); c.curve_to(-100, 240, -40, 240, -40, 268); c.set_source_rgb(*ink); c.set_line_width(14); c.stroke(); q = (t * 1.4) % 1; c.arc(-40, 276 + 24 * q * q, 7, 0, 6.3); self.fs((.5, .9, 1))
        c.rectangle(-420, 338, 840, 9); self.fs(ink)

    def buds(self, c, t, lev, low, kick, ink, bg, glow):
        n = .05 * math.sin(t * 6.3); c.save(); c.translate(0, 60); c.rotate(n)                                     # someone's head from the side, nodding
        c.move_to(-60, 300); c.line_to(-66, 170); c.curve_to(-250, 130, -236, -220, 20, -236); c.curve_to(190, -236, 214, -90, 206, -40); c.line_to(252, 34); c.line_to(208, 52); c.curve_to(212, 150, 180, 178, 92, 172); c.line_to(98, 300); c.close_path(); self.fs((.93, .66, .47), ink, 11)
        c.move_to(-128, 60); c.curve_to(-280, -60, -190, -290, 20, -274); c.curve_to(170, -270, 224, -190, 206, -110); c.curve_to(120, -150, 60, -140, 34, -110); c.curve_to(40, -60, 0, -30, -20, -30); c.curve_to(-60, -30, -80, 20, -128, 60); c.close_path(); self.fs((.20, .13, .12))
        c.move_to(128, -34); c.line_to(170, -34); c.set_source_rgb(*ink); c.set_line_width(9); c.stroke(); c.move_to(150, 112); c.curve_to(168, 118, 184, 112, 196, 104); c.stroke(); c.arc(-6, 10, 44, 0, 6.3); self.fs((.88, .58, .40), ink, 9); c.arc(4, 8, 24, 0, 6.3); self.fs((1, 1, 1), ink, 7); self.rr(-6, 14, 20, 84, 10); self.fs((1, 1, 1), ink, 7); c.restore()
        for k in range(5): u = (t * 1.1 + k * .2) % 1; x = -40 - 330 * u; y = 60 - 150 * u + 50 * math.sin(k * 2.4 + t * 2); c.arc(x, y, 9, 0, 6.3); c.set_source_rgba(*ink, (1 - u) * min(1, lev)); c.fill(); c.move_to(x + 8, y); c.line_to(x + 8, y - 44); c.set_line_width(5); c.set_source_rgba(*ink, (1 - u) * min(1, lev)); c.stroke()

    def water(self, c, t, lev, low, kick, ink, bg, glow):
        for k in range(3): c.move_to(-560, -330 + 26 * k + 10 * math.sin(t * 2 + k)); [c.line_to(x, -330 + 26 * k + 16 * math.sin(x * .014 + t * (2 - .4 * k) + k)) for x in range(-560, 570, 20)]; c.set_source_rgba(*ink, .85 - .28 * k); c.set_line_width(9); c.stroke()
        for k in range(4): c.move_to(-380 + 210 * k, -320); c.line_to(-300 + 210 * k, -320); c.line_to(-200 + 230 * k + 20 * math.sin(t + k), 380); c.line_to(-380 + 230 * k + 20 * math.sin(t + k), 380); c.close_path(); c.set_source_rgba(*ink, .07 + .05 * low); c.fill()
        c.save(); c.translate(0, 40 + 20 * math.sin(t * 1.3)); c.rotate(.08 * math.sin(t * .9)); sk = (.93, .70, .53)
        for s in (-1, 1): c.move_to(s * 70, 90); c.curve_to(s * 190, 60 + 50 * math.sin(t * 2.2), s * 230, -40, s * 250, -90 + 40 * math.sin(t * 2.2)); c.set_source_rgb(*sk); c.set_line_width(44); c.stroke(); c.move_to(s * 34, 250); c.curve_to(s * 50, 310, s * (70 + 26 * math.sin(t * 5 + s)), 340, s * 60, 390); c.stroke()
        self.rr(-80, 60, 160, 210, 66); self.fs((.98, .45, .30)); c.arc(0, -40, 104, 0, 6.3); self.fs(sk)
        for k in range(9): a = -2.9 + k * .33; c.move_to(100 * math.cos(a), -40 + 100 * math.sin(a)); c.curve_to(130 * math.cos(a), -60 + 130 * math.sin(a), 150 * math.cos(a + .2 * math.sin(t * 2 + k)), -70 + 160 * math.sin(a), 150 * math.cos(a) + 16 * math.sin(t * 2.4 + k), -80 + 175 * math.sin(a)); c.set_source_rgb(.26, .14, .10); c.set_line_width(32); c.stroke()
        for s in (-1, 1): c.arc(s * 38, -46, 13, 0, 6.3); self.fs((.1, .1, .15)); c.arc(s * 108, -30, 0, 0, 0)
        c.arc(-78, 0, 34, 0, 6.3); self.fs((.98, .76, .58)); c.arc(78, 0, 34, 0, 6.3); self.fs((.98, .76, .58)); c.arc(0, 14, 9, 0, 6.3); self.fs((.4, .15, .15)); c.restore()
        for k in range(12): u = (t * .42 + k * .083 * 1.7) % 1; x = 30 * math.sin(k * 3 + t * 2) + 26 * (k % 5 - 2); c.arc(x, 40 - 400 * u, 8 + 9 * (k % 3) * (.5 + u), 0, 6.3); c.set_source_rgba(*ink, .8 * (1 - u)); c.set_line_width(5); c.stroke()

    def studio(self, c, t, lev, low, kick, ink, bg, glow):
        for s in (-1, 1): self.rr(s * 215 - 125, -300, 250, 470, 20); self.fs((.11, .09, .09), ink, 10); c.arc(s * 215, 40, 92 + 9 * low, 0, 6.3); self.fs((.24, .20, .20), ink, 8); c.arc(s * 215, 40, 34 + 13 * low, 0, 6.3); self.fs(glow); c.arc(s * 215, -170, 42 + 3 * lev, 0, 6.3); self.fs((.24, .20, .20), ink, 7); c.arc(s * 215, -170, 14, 0, 6.3); self.fs(glow)
        c.move_to(-400, 190); c.line_to(400, 190); c.line_to(440, 350); c.line_to(-440, 350); c.close_path(); self.fs((.20, .15, .14), ink, 10)
        for k in range(12): x = -365 + k * 66; h = .5 + .45 * math.sin(k * 1.9 + .3 * t); c.move_to(x, 214); c.line_to(x, 330); c.set_source_rgba(*ink, .3); c.set_line_width(6); c.stroke(); self.rr(x - 18, 214 + 90 * h, 36, 22, 6); self.fs(ink); v = lev * (.6 + .4 * abs(math.sin(k * 2.3 + t * 9))); self.rr(x + 20, 326 - 100 * min(1, v), 8, 100 * min(1, v), 3); self.fs((.45, .92, .52) if v < .8 else (1, .5, .3))


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); R = Run(song_dir, seed)
    if '--frames' in sys.argv:
        a = sys.argv[sys.argv.index('--frames') + 1]; fr = [int((R.cut[i] + (.35 if i < 6 else .8) * (R.cut[i + 1] - R.cut[i])) * FPS) for i in range(len(R.order))] if a == 'auto' else [int(x) for x in a.split(',')]
        cv2.imwrite(out, np.hstack([cv2.resize(R.frame(min(R.n - 1, f)), (360, 640), interpolation=cv2.INTER_AREA) for f in fr])[..., ::-1]); print('sheet', out, '%.1f s' % R.dur, K.record()['knobs']); return
    tmp = tempfile.mkdtemp(prefix='places-'); wav = os.path.join(tmp, 'a.wav'); sf.write(wav, R.audio, SR)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '224k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(R.n): p.stdin.write(R.frame(i).tobytes())
    p.stdin.close(); p.wait()
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(K.record(), plan=dict(t0=round(R.t0, 3), t1=round(R.t0 + R.dur, 3), places=R.order)), f)
    print('done', out, K.record()['knobs'], '%.1f s' % R.dur)


if __name__ == '__main__': main()
