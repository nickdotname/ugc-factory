"""The scope's screen for every picture of the film, drawn from the arrays that are heard (sound.build): what is on the glass at picture i ends at
the sample that plays at picture i. Gold = the guitar, teal = its copy (in the hall: up to 160 of the real copies, each as late and as loud as it is).

    python studio/seesound/scope.py SONG_DIR OUT_DIR   ->  scope.mp4 (960 x 840), film.json (lamps, knob), film.wav"""
import json, os, subprocess, sys
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sound as S
W, H, FPS = 960, 840, 30; N = int(np.ceil(S.T_END * FPS)); SS = 3
GOLD, TEAL, GRID = np.array((1., .66, .16)), np.array((.10, .95, .82)), np.array((.16, .42, .38))
FONT = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'fonts', 'JetBrainsMono-Bold.ttf')


def span(t):
    """Seconds of sound across the glass: it opens up with the delay, so the copy's step to the right stays a step you can see."""
    s = .026 + 2.6e-3 * S.knob(t); q = S.smooth(t, S.HOOK[2] - .1, S.HOOK[2] + .3) * (1 - S.smooth(t, 2.9, 3.4)); s = np.exp(np.log(s) * (1 - q) + np.log(1.1) * q); b = S.smooth(t, S.T_BAND - .02, S.T_BAND + .10); return float(np.exp(np.log(s) * (1 - b) + np.log(.110) * b))


class Draw:
    def __init__(self, s):
        from scipy.signal import butter, sosfiltfilt
        from PIL import ImageFont
        self.s, self.g = s, s['dry']; self.wet = s['wet'].mean(1); self.gain = s['gain']; self.low = sosfiltfilt(butter(2, 240, fs=S.SR, output='sos'), self.g); self.band = s['band']; self.keep = np.zeros((H, W, 3), 'f4'); self.d, self.a, _ = S.taps()
        e = np.sqrt(np.convolve(self.g ** 2, np.ones(441) / 441, 'same')) + 1e-5; q = 20 * np.log10(e[::220]); up = q[4:] - q[:-4]; self.on = [(i + 3) * 220 / S.SR for i in range(12, len(up) - 12) if up[i] > 4.5 and up[i] == up[i - 12:i + 13].max() and q[i + 4] > -30]
        self.f = ImageFont.truetype(FONT, 66); self.fs = ImageFont.truetype(FONT, 30); yy, xx = np.mgrid[0:H, 0:W]; gr = np.zeros((H, W), 'f4')
        for k in range(1, 10): gr[:, k * W // 10 - 1:k * W // 10 + 1] = .5
        for k in range(1, 8): gr[k * H // 8 - 1:k * H // 8 + 1] = .5
        for k in range(1, 50): gr[H // 2 - 6:H // 2 + 7, k * W // 50] = .7
        self.back = gr[..., None] * GRID * .34 + np.array((.006, .030, .030)) * (1.25 - .7 * (((xx - W / 2) / W) ** 2 + ((yy - H / 2) / H) ** 2) * 2)[..., None]

    def line(self, y, mid, amp, thick, w=1.):
        """One trace as light. y: samples across the glass (any number)."""
        n = W * 2; k = len(y) / n; im = np.zeros((H, W), 'u1'); mid = mid * H; amp = amp * H
        if k > 3:                                                                       # many samples a point: the beam goes up and down inside it
            y = y[:len(y) // n * n] if len(y) % n == 0 else np.interp(np.linspace(0, len(y) - 1, n * int(np.ceil(k))), np.arange(len(y)), y); q = y.reshape(n, -1); a, b = q.max(1), q.min(1); x = np.linspace(0, W, n); z = np.empty(2 * n); z[::2], z[1::2] = a, b; x = np.repeat(x, 2)
        else: x = np.linspace(0, W, n); z = np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y)
        p = np.stack([x, mid - amp * np.tanh(z)], -1); q = lambda v: [np.round(v * 16).astype('i4')]
        if k <= 3: cv2.polylines(im, q(p), False, 255, thick, cv2.LINE_AA, 4); return im.astype('f4') * (w / 255)
        cv2.polylines(im, q(p), False, 105, max(1, thick - 2), cv2.LINE_AA, 4); e = np.zeros((H, W), 'u1')                     # a crowded beam: dim inside, bright along its edge
        for o in (0, 1): z_ = p[o::2].copy(); z_[:, 1] = np.convolve(np.pad(z_[:, 1], 3, 'edge'), np.ones(7) / 7, 'valid'); cv2.polylines(e, q(z_), False, 235, max(1, thick - 1), cv2.LINE_AA, 4)
        return np.maximum(im, e).astype('f4') * (w / 255)

    def at(self, sig, t, sp, late=0.):
        """The stretch of a signal that ends `late` before the end of the glass."""
        b = int(round((t - late) * S.SR)); n = max(16, int(sp * S.SR)); i = np.arange(b - n, b); ok = (i >= 0) & (i < len(sig)); o = np.zeros(n); o[ok] = sig[i[ok]]; L = round(8 * S.BAR * S.SR); j = i[i < 0]; o[i < 0] = self.g[np.clip(j + L - (882 if sig is self.wet else 0), 0, None)]; return o            # before the first note: the end of the same take (it goes round)

    def trig(self, t, sp):
        """Short spans end on a rising zero of the lowest note, so the picture stands still; at most 12 ms before now."""
        if sp > .5: return t
        i = int(t * S.SR); q = self.low if t < S.T_BAND else self.band.mean(1); lo = max(1, i - int(.012 * S.SR)); z = np.where((q[lo:i] > 0) & (q[lo - 1:i - 1] <= 0))[0]; return (lo + z[-1]) / S.SR if len(z) else t

    def frame(self, i):
        t = i / FPS + .5 / FPS; t = min(t, S.T_END - 1e-3); sp = span(t); e = self.trig(t, sp); d = float(S.knob(t)); light = np.zeros((H, W, 3), 'f4'); k = (6.4 if sp < .2 else 4.6) * self.gain[int(t * S.SR)] * .55; n = S.copies(t) if t > S.T_HALL else 1
        hook3 = S.HOOK[2] - .02 < t < S.HOOK[3] + .55; mult = n if t > S.T_HALL else (S.COPIES if hook3 else 1); spread = float(S.smooth(t, S.T_HALL - .1, S.T_HALL + 1.2)) if t > 5 else float(S.smooth(t, S.HOOK[2] - .1, S.HOOK[2] + .15) * (1 - S.smooth(t, 2.8, 3.3)))
        if t < S.T_BAND:
            two = float((1 - S.smooth(t, 2.9, 3.4)) + S.smooth(t, S.T_COPY - .05, S.T_COPY + .35)); two = min(1, two); gm = .5 - .23 * two - .10 * spread; ga = .26 - .06 * two - .07 * spread
            light += self.line(self.at(self.g, e, sp) * k, gm, ga, 4)[..., None] * GOLD
            if mult == 1 and two > .02: light += self.line(self.at(self.wet, e, sp) * k, .5 + .20 * two, .20, 4, two)[..., None] * TEAL
            elif mult > 1:
                m = min(mult, 40); fade = 1 if t > 5 else float(1 - S.smooth(t, S.HOOK[3] + .1, S.HOOK[3] + .55)); o = np.argsort(self.d[:mult]); o = o[np.round(np.linspace(0, len(o) - 1, m)).astype(int)]      # real copies, the soonest on top: where the guitar stops, they stop one after the other
                for r, j in enumerate(o):
                    v = (abs(self.a[j]) / abs(self.a[0])) ** .5; light += self.line(self.at(self.g, e, sp, self.d[j]) * k * 1.25, .355 + .50 * (r + .5) / m, min(.12, .30 / m ** .9) * min(1.25, v), 3 if m < 12 else 2, fade * float(np.clip(v, .35, 1)))[..., None] * TEAL
            # rungs: the same moment in the guitar and in its copy
            if (two > .9 and spread < .05 and t > S.T_COPY + .5):
                rung = np.zeros((H, W), 'u1'); X = lambda s: (s - (e - sp)) / sp * W; short = sp < .45; base = [e - sp * .62] if short else [o for o in self.on if e - sp < o < e]
                if short: j = int(base[0] * S.SR); z = np.where((self.low[j:j + 700] > 0) & (self.low[j - 1:j + 699] <= 0))[0]; base = [(j + z[0]) / S.SR] if len(z) else base
                dd = (d + float(S.drift(t))) / 1e3
                last = -9
                for o in base:
                    if o + dd > e or o < last + dd + .06: continue
                    last = o
                    a, b = (X(o), .485 * H), (X(o + dd), .485 * H); cv2.line(rung, (int(a[0] * 16), int(.12 * H * 16)), (int(a[0] * 16), int(.50 * H * 16)), 150, 2, cv2.LINE_AA, 4); cv2.line(rung, (int(b[0] * 16), int(.47 * H * 16)), (int(b[0] * 16), int(.87 * H * 16)), 150, 2, cv2.LINE_AA, 4); cv2.line(rung, (int(a[0] * 16), int(a[1] * 16)), (int(b[0] * 16), int(b[1] * 16)), 255, 5, cv2.LINE_AA, 4)
                light += rung.astype('f4')[..., None] / 255 * .85 * float(S.smooth(t, S.T_COPY + .5, S.T_COPY + .9))
        else:
            for c, col, m in ((0, GOLD, .36), (1, TEAL, .64)): light += self.line(self.at(self.band[:, c], e, sp) * 1.5, m, .30, 4)[..., None] * col
        glow = cv2.GaussianBlur(light, (0, 0), 5) * .55 + cv2.GaussianBlur(cv2.resize(light, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 7).repeat(4, 0).repeat(4, 1) * .55
        beam = light + glow; self.keep = np.maximum(self.keep * (.60 if sp < .2 else .30), beam * .72); pic = self.back + np.maximum(beam, self.keep); return self.words(np.clip(pic, 0, 1.6), t, d, n)

    def words(self, pic, t, d, n):
        from PIL import Image, ImageDraw
        im = Image.new('L', (W, H)); q = ImageDraw.Draw(im)
        if S.T_FLANGE + .2 < t < S.T_BAND:
            d = d + float(S.drift(t)) * 0; a, b = ('%.1f ms' % d if d < 9.95 else '%.0f ms' % d, 'LATE') if t < S.T_HALL else ('{:,}'.format(n), 'COPIES')
            q.text((W - 34, H - 18), a, font=self.f, fill=255, anchor='rs'); q.text((W - 34, H - 84), b, font=self.fs, fill=200, anchor='rs'); w = np.asarray(im, 'f4') / 255; box = q.textbbox((W - 34, H - 18), a, font=self.f, anchor='rs'); x0 = box[0] - 22; pic[H - 124:, x0:] *= .22; g = cv2.GaussianBlur(w, (0, 0), 6); pic = pic + (w + .4 * g)[..., None] * np.array((1., 1., .94))
        return pic


def lamps(s):
    """How bright the two lamps on the box are, 0..1 a picture: the loudness of the guitar and of its copies over the last 30 ms."""
    out = []
    for x in (s['dry'], s['wet'].mean(1) if 0 else np.sqrt((s['wet'] ** 2).mean(1))):
        e = np.sqrt(np.array([np.mean(x[max(0, int((i / FPS - .02) * S.SR)):int((i / FPS + .02) * S.SR)] ** 2) for i in range(N)])); out.append(np.clip(e / .13, 0, 1) ** 1.2)
    b = np.array([np.sqrt(np.mean(s['band'][max(0, int((i / FPS - .02) * S.SR)):int((i / FPS + .02) * S.SR)] ** 2)) if i / FPS > S.T_BAND else 0 for i in range(N)]); b = np.clip(b / .33, 0, 1); return [np.maximum(o * (np.arange(N) / FPS < S.T_BAND), b) for o in out]


def main(song, out, only=None):
    os.makedirs(out, exist_ok=True); s = S.build(song); D = Draw(s)
    if only:
        for i in only:
            for j in range(max(0, i - 5), i + 1): p = D.frame(j)
            cv2.imwrite(os.path.join(out, 's%04d.png' % i), (np.clip(p, 0, 1)[..., ::-1] * 255).astype('u1'))
        return
    import soundfile as sf
    sf.write(os.path.join(out, 'film.wav'), s['mix'], S.SR, subtype='PCM_24'); g, c = lamps(s); json.dump(dict(mark=S.mark(s), fps=FPS, n=N, gold=[round(float(v), 3) for v in g], teal=[round(float(v), 3) for v in c]), open(os.path.join(out, 'film.json'), 'w'))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv444p', os.path.join(out, 'scope.mp4')], stdin=subprocess.PIPE)
    for i in range(N): p.stdin.write((np.clip(D.frame(i), 0, 1)[..., ::-1] * 255).astype('u1').tobytes())
    p.stdin.close(); p.wait()


if __name__ == '__main__': main(sys.argv[1], sys.argv[2], [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None)
