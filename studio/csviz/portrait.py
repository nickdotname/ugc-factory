"""A public-domain portrait drawn by Fourier circles (fourier.reveal, after Dylan's 2026-12-17 reference): the picture
becomes one closed line (lineart.py), x(t) and y(t) each a sum of circles. One chain of circles along the top draws
x, one down the left draws y, dashed lines meet at the pen. Six passes, each with more harmonics (3 ... 2,000); the
count is the big number, each pass's line stays behind faintly. It never says who it is: no name, no painting, no
artist, at the end or anywhere else (puzzle formats do not show the answer).
Works: studio/csviz/portraits.json (CC0/public-domain PAINTINGS of historical people, with a crop to the head)."""
import io, json, math, os
import numpy as np
import cv2
import cairocffi as cairo
from core import *

HERE = os.path.dirname(os.path.abspath(__file__))
STAGES = [3, 10, 30, 100, 400, 2000]            # 16,384 looked the same as 2,000: a pass in which nothing happened
SPAN = 3.4                          # beats per pass
T0 = 1.0                            # the first pass starts on beat 1
BOX = (230, 600, 990, 1350)        # where the drawing sits
NCIRC = 90                          # circles drawn per chain (the rest are too small to see; the pen uses all)


def formula():
    """x_N(t) and y_N(t) as Fourier sums, typeset by matplotlib's mathtext in Computer Modern, as a cairo surface."""
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams['mathtext.fontset'] = 'cm'
    fig = plt.figure(figsize=(5.4, 1.3), dpi=100)
    fig.text(0.0, 0.62, r'$x_N(t)=a_0+\sum_{k=1}^{N}\,(a_k\cos 2\pi kt+b_k\sin 2\pi kt)$', fontsize=16, color='#d8dbe2')
    fig.text(0.0, 0.08, r'$y_N(t)=c_0+\sum_{k=1}^{N}\,(c_k\cos 2\pi kt+d_k\sin 2\pi kt)$', fontsize=16, color='#d8dbe2')
    buf = io.BytesIO(); fig.savefig(buf, format='png', transparent=True); plt.close(fig)
    a = cv2.imdecode(np.frombuffer(buf.getvalue(), np.uint8), cv2.IMREAD_UNCHANGED)          # BGRA
    a = a.astype(np.float32); a[..., :3] *= a[..., 3:4] / 255.0                               # cairo wants premultiplied
    a = np.ascontiguousarray(a.astype(np.uint8)); h, w = a.shape[:2]
    return cairo.ImageSurface.create_for_data(memoryview(a.reshape(-1)), cairo.FORMAT_ARGB32, w, h, w * 4), a


class Scene:
    beats = 24

    def __init__(self, r, work=None):
        import knobs as K, lineart
        works = json.load(open(os.path.join(HERE, 'portraits.json')))
        self.work = work or K.pick('work', [w['key'] for w in works], r)
        self.work = next(w for w in works if w['key'] == self.work) if isinstance(self.work, str) else self.work
        face = os.path.join(HERE, 'faces', self.work['key'].replace(':', '_'))
        z, self.jump = lineart.from_drawing(face + '.png')                 # line art made once by faceprep.py
        n = len(z)
        # fit the drawing into BOX
        x0, y0, x1, y1 = BOX; pmin = complex(z.real.min(), z.imag.min())
        sc = min((x1 - x0) / np.ptp(z.real), (y1 - y0) / np.ptp(z.imag))
        off = complex(x0 + ((x1 - x0) - np.ptp(z.real) * sc) / 2, y0 + ((y1 - y0) - np.ptp(z.imag) * sc) / 2)
        z = (z - pmin) * sc + off
        self.z = z; self.n = n
        X, Y = np.fft.fft(z.real) / n, np.fft.fft(z.imag) / n
        self.cx, self.cy = X[0].real, Y[0].real
        fr = np.fft.fftfreq(n, 1.0 / n).astype(int)
        self.curves, self.chains = [], []
        for K_ in STAGES:
            keep = (np.abs(fr) <= K_) & (fr != 0)
            xs = np.fft.ifft(np.where(keep, X, 0)).real * n; ys = np.fft.ifft(np.where(keep, Y, 0)).real * n
            self.curves.append(np.stack([xs + self.cx, ys + self.cy], 1))
            def chain(S):
                ks = fr[keep]; cs = S[keep]; o = np.argsort(-np.abs(cs))[:NCIRC]
                return ks[o], cs[o]
            self.chains.append((chain(X), chain(Y)))
        self.fsurf, self._fa = formula()

    T_FIRST = 0.6                      # how much of the 10-harmonic scribble shows behind the question on frame 0

    def stage(self, b):
        k = int(clamp((b - T0) // SPAN, 0, len(STAGES) - 1)); return k, clamp((b - T0 - k * SPAN) / SPAN)

    def pen_line(self, c, pts, upto, col, a, width, lift):
        m = int(len(pts) * upto)
        if m < 2: return
        P = pts[:m]; J = self.jump[:m] if lift else None
        step = max(1, m // 9000)                            # ~9,000 vertices are plenty on screen
        c.new_path(); down = False
        for i in range(0, m, step):
            if J is not None and J[i]: down = False; continue
            if down: c.line_to(P[i, 0], P[i, 1])
            else: c.move_to(P[i, 0], P[i, 1]); down = True
        stroke(c, col, width, a)

    def chain(self, c, ks, cs, th, origin, rot, a):
        """Circles tip to tail from origin; rot 1 for x (real part lands on the tip), 1j for y."""
        p = complex(*origin); pts = [p]
        for k, v in zip(ks, cs):
            q = p + rot * v * np.exp(1j * k * th)
            r = abs(v)
            if r > 0.6:
                c.arc(p.real, p.imag, r, 0, 2 * math.pi); stroke(c, C['white'], 1.2, a * (0.42 if r > 4 else 0.25))
            pts.append(q); p = q
        c.new_path(); c.move_to(pts[0].real, pts[0].imag)
        for q in pts[1:]: c.line_to(q.real, q.imag)
        stroke(c, C['white'], 1.4, a * 0.6)
        if len(cs): c.arc(pts[0].real, pts[0].imag, abs(cs[0]), 0, 2 * math.pi); stroke(c, C['yellow'], 2.2, a * 0.7)
        return p

    def draw(self, c, b, f):
        kick = f['kick']
        k, t = self.stage(b)
        final = smooth(ramp(b, T0 + SPAN * len(STAGES) - 0.4, T0 + SPAN * len(STAGES) + 0.8))
        gold, orange = (232, 190, 120), (244, 138, 92)
        if b < T0 + 1.5:                                    # frame 0 is not an empty page: the whole drawing as a scribble, going as the first pass starts
            self.pen_line(c, self.curves[1], 1.0, orange, self.T_FIRST * (1 - smooth(ramp(b, T0, T0 + 1.5))), 1.8, False)
        # earlier passes stay behind faintly
        for j in range(k):
            self.pen_line(c, self.curves[j], 1.0, orange, 0.08 + 0.05 * (j == k - 1), 1.6, j >= 3)
        pts = self.curves[k]; done = t if b < T0 + SPAN * len(STAGES) else 1.0
        if b < T0: done = 0.0
        self.pen_line(c, pts, done, orange, 0.95, 2.4 if k < 4 else 1.8, k >= 3)
        if final < 1:
            i = min(int(done * self.n), self.n - 1); th = 2 * math.pi * i / self.n
            (kx, cxs), (ky, cys) = self.chains[k]
            a = 1 - final
            px = self.chain(c, kx, cxs, th, (self.cx, 450), 1, a)
            py = self.chain(c, ky, cys, th, (130, self.cy), 1j, a)
            pen = pts[i]
            c.set_dash([6, 8]); c.move_to(px.real, px.imag); c.line_to(pen[0], pen[1]); stroke(c, C['white'], 1.2, 0.45 * a)
            c.move_to(py.real, py.imag); c.line_to(pen[0], pen[1]); stroke(c, C['white'], 1.2, 0.45 * a); c.set_dash([])
            c.arc(pen[0], pen[1], 5 + 2 * kick, 0, 2 * math.pi); fill(c, (255, 236, 200), a)
        # the count
        pop = out_back(ramp(b - T0 - k * SPAN, 0, 0.5)) if b >= T0 else 1
        cnt = 1
        text(c, 'Harmonics', W / 2, 1408, 'tex', 34, C['grey'], cnt)
        text(c, '{:,}'.format(STAGES[k]), W / 2, 1466, 'tex', 72, orange, cnt, scale=0.85 + 0.15 * pop + 0.03 * kick)
        c.save(); c.set_source_surface(self.fsurf, 50, 60); c.paint_with_alpha(0.85); c.restore()
        q = 1
        text(c, 'GUESS WHO', W / 2, 250, 'bold', 76, C['white'], q, track=2, scale=1 + 0.02 * kick)
        text(c, 'how many waves until you know?', W / 2, 330, 'semi', 38, orange, q)
