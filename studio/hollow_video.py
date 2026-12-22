#!/usr/bin/env python3
"""The hollow face: a mask that turns one way the whole time and will not look like it (rotation.illusions, style `hollow`).

    python studio/hollow_video.py SONG_DIR SEED OUT.mp4               (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/hollow_video.py SONG_DIR SEED SHEET.png --frames 0,60,120

The hollow-face illusion (Gregory 1970): the inside of a mask is seen as a face that sticks out, because every face you
have ever met did. Once it looks like it sticks out it also has to look like it turns the other way. The mask here is ours:
a face built from formulas (a heightfield, one thin shell, the same paint on both sides), lit from the viewer's side so
no shadow gives it away, turning at one steady speed, one turn in two bars.
Four parts, each starting on a bar line: the question; a ball on a rod fixed to the mask (the ball keeps going round while the
face seems to turn back); the camera lifts and looks over the edge into the hollow; then down again, and it still works.
The clip is whole turns, so it loops.
Knobs: paint (the mask's colours), way (which way it turns), line (the opening question).
"""
import json, math, os, random, subprocess, sys, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from numba import njit, prange

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
SPP = int(os.environ.get('CQ_HOLLOW_SPP', '4'))
G = 900                                  # the mask's grid: x, y in -1.1..1.1
SC = 455.0; CX, CY = 540.0, 905.0        # px a unit, and where the mask's middle is
DIST = 9.0                               # the camera's distance in units: long, so perspective gives little away
# skin, blush, lips, brows and lines, iris, backdrop (centre, edge)
PAINTS = {'terracotta': ((226, 150, 112), (214, 96, 70), (176, 44, 44), (52, 26, 30), (38, 120, 132), (38, 92, 96), (8, 24, 30)),
          'porcelain': ((240, 236, 228), (236, 150, 150), (206, 40, 60), (34, 40, 74), (52, 104, 190), (74, 88, 150), (16, 18, 44)),
          'jade': ((134, 190, 160), (88, 160, 130), (196, 84, 60), (22, 58, 52), (226, 176, 70), (120, 66, 52), (32, 14, 16)),
          'gold': ((232, 188, 96), (222, 146, 62), (160, 44, 40), (74, 34, 26), (30, 90, 110), (96, 40, 62), (26, 8, 18))}
ASKS = {'turn': 'it only ever\nturns one way', 'which': 'which way\nis it turning?', 'watch': 'watch the face\nturn back'}
SAYS = {'ball': 'the ball never\nchanges direction', 'over': 'look inside:\nit is hollow', 'again': 'now you know.\nit still turns back'}


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def smooth(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)


def face():
    """(heights, inside 0..1) of the mask on the grid. y up, z towards whoever the face looks at."""
    g = np.linspace(-1.1, 1.1, G); x, y = np.meshgrid(g, -g); ax = np.abs(x)
    wx = 0.74 - 0.20 * smooth((-y - 0.1) / 0.9) ** 1.2 + 0.02 * np.exp(-((y - 0.35) / 0.3) ** 2)
    q = (ax / wx) ** 2.2 + (np.abs(y - 0.0) / 0.99) ** 2.4; ins = np.clip((1 - q) * 60, 0, 1)
    b = lambda cx, cy, sx, sy, a, sym=True: a * np.exp(-(((ax if sym else x) - cx) / sx) ** 2 - ((y - cy) / sy) ** 2)
    z = 0.66 * np.clip(1 - q, 0, 1) ** 0.56
    ny = np.clip((0.34 - y) / 0.50, 0, 1); on = smooth((0.42 - y) / 0.14) * smooth((y + 0.215) / 0.075)                    # the nose: a ridge that grows to the tip, then drops
    z += on * (0.05 + 0.20 * ny ** 1.4) * np.exp(-(ax / (0.055 + 0.065 * ny ** 2)) ** 2) + b(0.095, -0.135, 0.05, 0.05, 0.055)
    z += b(0.25, 0.37, 0.20, 0.06, 0.055) - b(0.275, 0.20, 0.15, 0.10, 0.12) + b(0.275, 0.175, 0.115, 0.075, 0.075)      # brow, socket, lid
    z += b(0.36, -0.12, 0.16, 0.15, 0.05) - b(0.30, -0.46, 0.13, 0.16, 0.045)
    z += b(0, -0.405, 0.15, 0.040, 0.075) - b(0, -0.392, 0.03, 0.03, 0.02) + b(0, -0.505, 0.125, 0.045, 0.080) - b(0, -0.452, 0.19, 0.012, 0.045)
    z += -b(0, -0.60, 0.13, 0.045, 0.045) + b(0, -0.76, 0.15, 0.10, 0.070) - b(0, -0.29, 0.03, 0.06, 0.018)
    z = cv2.GaussianBlur(z.astype(np.float32), (0, 0), 2.2)
    return z.astype(np.float32), ins.astype(np.float32)


def paint(name):
    """The mask's paint on the same grid, the same on both sides of the shell."""
    skin, blush, lips, ink, iris, _, _ = PAINTS[name]; n = G * 2
    im = np.empty((n, n, 3), np.float32); im[:] = skin; g = np.linspace(-1.1, 1.1, n); x, y = np.meshgrid(g, -g); ax = np.abs(x)
    for cx, cy, sx, sy, a in ((0.38, -0.13, 0.15, 0.12, 0.75), (0.28, 0.24, 0.17, 0.09, 0.45)):
        m = (a * np.exp(-((ax - cx) / sx) ** 2 - ((y - cy) / sy) ** 2))[..., None]; im = im * (1 - m) + np.array(blush, np.float32) * m
    im = im.astype(np.uint8); P = lambda pts: np.round((np.array([(px / 2.2 + 0.5, 0.5 - py / 2.2) for px, py in pts])) * n * 16).astype(np.int32)
    def poly(pts, c): cv2.fillPoly(im, [P(pts)], c, cv2.LINE_AA, 4)
    def line(pts, w, c): cv2.polylines(im, [P(pts)], False, c, int(w * n / 2.2), cv2.LINE_AA, 4)
    t = np.linspace(0, 1, 40)
    for s in (1, -1):
        e = lambda px, py: (s * px, py)
        up = [(0.13 + 0.30 * u, 0.155 + 0.085 * math.sin(math.pi * u ** 0.85)) for u in t]; lo = [(0.13 + 0.30 * u, 0.155 - 0.055 * math.sin(math.pi * u)) for u in t]
        poly([e(*p) for p in up + lo[::-1]], (250, 248, 242)); m = np.zeros((n, n), np.uint8); cv2.fillPoly(m, [P([e(*p) for p in up + lo[::-1]])], 255, cv2.LINE_8, 4)
        k = im.copy(); c = tuple(int(v) for v in P([e(0.275, 0.170)])[0]); cv2.circle(k, c, int(0.068 / 2.2 * n * 16), iris, -1, cv2.LINE_AA, 4); cv2.circle(k, c, int(0.034 / 2.2 * n * 16), (14, 12, 16), -1, cv2.LINE_AA, 4)
        im[m > 0] = k[m > 0]; line([e(*p) for p in up], 0.020, ink); line([e(*p) for p in lo], 0.008, ink); line([e(0.43, 0.155), e(0.50, 0.185)], 0.014, ink)
        poly([e(0.09 + 0.37 * u, 0.335 + 0.085 * math.sin(math.pi * (0.15 + 0.72 * u)) + 0.028 * (1 - u)) for u in t] + [e(0.46 - 0.37 * u, 0.335 + 0.085 * math.sin(math.pi * (0.87 - 0.72 * u)) - 0.022 * u) for u in t], ink)
        for r, w in ((0.0, 0.012), (0.055, 0.012)):               # two lines round the edge, and three dots on the cheek
            q = []
            for u in np.linspace(-0.93, 0.93, 90):
                yy = 0.93 * math.sin(u * math.pi / 2); w0 = 0.74 - 0.20 * float(smooth((-yy - 0.1) / 0.9)) ** 1.2 + 0.02 * math.exp(-((yy - 0.35) / 0.3) ** 2)
                q.append(e((w0 - 0.045 - r) * max(0.0, 1 - (abs(yy) / 0.99) ** 2.4) ** (1 / 2.2), yy * (1 - 0.06 - r)))
            line(q, w, ink)
        for k_ in range(3): cv2.circle(im, tuple(int(v) for v in P([e(0.33 + 0.065 * k_, -0.24 - 0.022 * k_ ** 2)])[0]), int(0.013 / 2.2 * n * 16), ink, -1, cv2.LINE_AA, 4)
    poly([(-0.19 + 0.38 * u, -0.452 + 0.055 * math.sin(math.pi * u) - 0.02 * math.exp(-((u - .5) / .09) ** 2)) for u in t] + [(0.19 - 0.38 * u, -0.452 - 0.072 * math.sin(math.pi * u)) for u in t], lips); line([(-0.19 + 0.38 * u, -0.452 + 0.006 * math.sin(2 * math.pi * abs(u - .5))) for u in t], 0.009, ink)
    poly([(0, 0.83), (0.055, 0.68), (0, 0.53), (-0.055, 0.68)], lips); poly([(0, 0.76), (0.026, 0.68), (0, 0.60), (-0.026, 0.68)], skin)
    im = cv2.resize(im, (G, G), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return im ** 2.2


@njit(cache=True, fastmath=True)
def _at(A, x, y):
    n = A.shape[0]; u = min(max((x / 2.2 + 0.5) * (n - 1), 0.0), n - 1.001); v = min(max((0.5 - y / 2.2) * (n - 1), 0.0), n - 1.001)
    i, j = int(v), int(u); f, g = v - i, u - j
    return (A[i, j] * (1 - g) + A[i, j + 1] * g) * (1 - f) + (A[i + 1, j] * (1 - g) + A[i + 1, j + 1] * g) * f


@njit(cache=True, parallel=True, fastmath=True)
def trace(Z, IN, NX, NY, C, th, el, ball, dim, jit, y0, y1, w):
    """The mask turned by th and seen from el above: (colour, cover) of rows y0..y1. ball 0..1: how much of the rod and ball is there."""
    out = np.zeros((y1 - y0, w, 4), np.float32); spp = jit.shape[0]; ct, st, ce, se = math.cos(th), math.sin(th), math.cos(el), math.sin(el)
    ZMAX = 0.95; bx, br = 1.04, 0.09 * ball
    for py in prange(y0, y1):
        for px in range(w):
            for s in range(spp):
                u = (px + jit[s, 0] - CX) / SC; v = (CY - py - jit[s, 1]) / SC
                # a ray from the camera at DIST through (u, v) on the plane through the mask's middle
                q = 1 / math.sqrt(u * u + v * v + DIST * DIST); dx, dy, dz = u * q, v * q, -DIST * q; ox, oy, oz = 0.0, 0.0, DIST
                oy, oz, dy, dz = oy * ce + oz * se, -oy * se + oz * ce, dy * ce + dz * se, -dy * se + dz * ce           # the camera lifted by el
                ox, oz, dx, dz = ox * ct - oz * st, ox * st + oz * ct, dx * ct - dz * st, dx * st + dz * ct            # into the mask's own frame
                best = 1e9; r = g = b = 0.0; hit = False
                # the slab |y| < 1.05, -0.02 < z < ZMAX, |x| < 0.85
                t0, t1 = 0.0, 1e9
                for o, d, lo, hi in ((ox, dx, -0.85, 0.85), (oy, dy, -1.05, 1.05), (oz, dz, -0.03, ZMAX)):
                    if abs(d) < 1e-9:
                        if o < lo or o > hi: t1 = -1.0
                        continue
                    a, c = (lo - o) / d, (hi - o) / d
                    if a > c: a, c = c, a
                    t0 = max(t0, a); t1 = min(t1, c)
                if t1 > t0:
                    n = 70; h = (t1 - t0) / n; pt = t0; x, y, z = ox + pt * dx, oy + pt * dy, oz + pt * dz; pf = z - _at(Z, x, y); pin = _at(IN, x, y) > 0.5
                    for k in range(1, n + 1):
                        t = t0 + k * h; x, y, z = ox + t * dx, oy + t * dy, oz + t * dz; f = z - _at(Z, x, y); inn = _at(IN, x, y) > 0.5
                        if (inn or pin) and (f > 0) != (pf > 0):
                            a, c, fa = pt, t, pf
                            for _ in range(9):
                                m = 0.5 * (a + c); fm = oz + m * dz - _at(Z, ox + m * dx, oy + m * dy)
                                if (fm > 0) == (fa > 0): a, fa = m, fm
                                else: c = m
                            t = 0.5 * (a + c); x, y = ox + t * dx, oy + t * dy
                            if _at(IN, x, y) > 0.5:
                                nx, ny = _at(NX, x, y), _at(NY, x, y); nz = 1.0; q = 1 / math.sqrt(nx * nx + ny * ny + 1); nx *= q; ny *= q; nz *= q
                                if nx * dx + ny * dy + nz * dz > 0: nx, ny, nz = -nx, -ny, -nz
                                # light from the viewer's side only, a shade left of the lens: it favours neither reading
                                lx, ly, lz = -dx, -dy, -dz; nl = max(0.0, nx * lx + ny * ly + nz * lz); i = int((0.5 - y / 2.2) * (C.shape[0] - 1) + 0.5); j = int((x / 2.2 + 0.5) * (C.shape[1] - 1) + 0.5)
                                sh = 0.16 + 0.92 * nl ** 1.25; sp = 0.20 * nl ** 40
                                if pf < 0: sh *= dim; sp *= dim            # the inside: in its own shade while the camera looks in
                                r, g, b = C[i, j, 0] * sh + sp, C[i, j, 1] * sh + sp, C[i, j, 2] * sh + sp; best = t; hit = True; break
                        pf, pt, pin = f, t, inn
                if br > 0.005:
                    # the ball, then the rod that holds it (from the mask's edge out along x)
                    cx_, cz_ = ox - bx, oz - 0.02; B = cx_ * dx + oy * dy + cz_ * dz; D = B * B - (cx_ * cx_ + oy * oy + cz_ * cz_ - br * br)
                    if D > 0:
                        t = -B - math.sqrt(D)
                        if 0 < t < best: nl = max(0.0, -((cx_ + t * dx) * dx + (oy + t * dy) * dy + (cz_ + t * dz) * dz) / br); best = t; hit = True; r, g, b = 0.85 * (0.12 + nl) + 0.4 * nl ** 40, 0.05 * nl + 0.4 * nl ** 40, 0.06 * nl + 0.4 * nl ** 40
                    qa = dy * dy + dz * dz; qb = oy * dy + (oz - 0.02) * dz; rr = 0.018; D = qb * qb - qa * (oy * oy + (oz - 0.02) ** 2 - rr * rr)
                    if D > 0:
                        t = (-qb - math.sqrt(D)) / qa; x = ox + t * dx
                        if 0 < t < best and 0.70 < x < 0.70 + (bx - 0.70) * ball: best = t; hit = True; nl = max(0.0, -((oy + t * dy) * dy + (oz - 0.02 + t * dz) * dz) / rr); r, g, b = 0.5 * nl, 0.5 * nl, 0.52 * nl
                if hit: out[py - y0, px, 0] += r; out[py - y0, px, 1] += g; out[py - y0, px, 2] += b; out[py - y0, px, 3] += 1.0
            for c in range(4): out[py - y0, px, c] /= spp
    return out


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed; r = random.Random(seed)
        self.paint = K.pick('paint', sorted(PAINTS), r); self.way = K.pick('way', ['left', 'right'], r); self.ask = K.pick('ask', sorted(ASKS), r)
        a = audio.load(self.slug, t0, t1); self.spb = a['spb']; n = a['n']
        bars = [float(f) for b, f in a['beats'] if b % 4 == 0 and 0 <= f <= 4 * self.spb * FPS + 1]; f0 = bars[0] if bars else 0.0
        self.rev = 8 * self.spb                                                # one turn in two bars; four on a fast song
        if self.rev < 3.2: self.rev *= 2
        turns = int(((n - f0) / FPS + 0.05) / self.rev)
        turns = min(turns, max(4, int(18.0 / self.rev)))
        if turns < 4: print('not rendered: %.1f s holds under four turns of %.1f s' % (n / FPS, self.rev)); sys.exit(3)
        self.turns = turns; self.t0 = t0 + f0 / FPS; self.n = int(round(turns * self.rev * FPS)); self.t1 = self.t0 + self.n / FPS
        self.kick = audio.hits([k - f0 for k in a['kicks']], self.n + 8, 7.0)
        self.marks = [self.rev * (1 if turns < 5 else 1.5), self.rev * (turns - 2), self.rev * (turns - 1)]      # the ball, the camera's lift, down again
        z, ins = face(); d = 2.2 / (G - 1); gy, gx = np.gradient(z, d); self.Z, self.IN, self.NX, self.NY = z, ins, (-gx).astype(np.float32), gy.astype(np.float32); self.C = paint(self.paint)
        bg0, bg1 = (np.array(c, np.float32) / 255 for c in PAINTS[self.paint][5:7]); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); m = np.exp(-(((xx - CX) / 620) ** 2 + ((yy - CY) / 760) ** 2))[..., None]; self.bg = (bg1 + (bg0 - bg1) * m) ** 2.2
        self.jit = np.array([(0.125, 0.625), (0.375, 0.125), (0.625, 0.875), (0.875, 0.375)] * 2, np.float64)[:SPP]
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.title = song.get('title', self.slug); self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        self.f_big = font('Montserrat-ExtraBold.ttf', 66); self.f_credit = font('DejaVuSansMono-Bold.ttf', 28)

    def says(self, t):
        a, b, c = self.marks
        return ASKS[self.ask] if t < a else SAYS['ball'] if t < b else SAYS['over'] if t < c else SAYS['again']

    def view(self, t):
        """(angle, how far the camera is lifted, how much of the ball is there) at time t. The angle runs at one speed throughout."""
        a, b, c = self.marks; sg = 1 if self.way == 'right' else -1; end = self.n / FPS
        th = sg * (2 * math.pi * t / self.rev) + 0.35 * sg
        el = 0.98 * float(smooth((t - b) / 0.9)) * (1 - float(smooth((t - (c - 0.35)) / 0.9)))
        ball = float(smooth((t - a) / 0.25)) * (1 - float(smooth((t - (end - 0.5)) / 0.4)))
        return th, el, ball

    def frame(self, i):
        t = i / FPS; th, el, ball = self.view(t); y0, y1 = 380, 1440
        p = trace(self.Z, self.IN, self.NX, self.NY, self.C, th, el, ball, 1 - 0.62 * min(1.0, el / 0.8), self.jit, y0, y1, W)
        out = self.bg * (1 + 0.25 * float(self.kick[min(i, len(self.kick) - 1)])); m = p[..., 3:]; out[y0:y1] = out[y0:y1] * (1 - m) + p[..., :3]
        out = np.where(out < 0.75, out, 0.75 + 0.25 * (1 - np.exp(-(out - 0.75) / 0.25))); x = np.clip(out, 0, 1) ** (1 / 2.2) + np.random.default_rng(self.seed + i).standard_normal((H, W, 1)).astype(np.float32) * 0.008
        im = Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)); d = ImageDraw.Draw(im)
        d.multiline_text((W / 2, 318), self.says(t), font=self.f_big, fill=(255, 255, 255), anchor='mm', align='center', spacing=12, stroke_width=4, stroke_fill=(10, 10, 14))
        d.text((W / 2, 1476), self.credit, font=self.f_credit, fill=(205, 205, 212), anchor='mm')
        return np.asarray(im)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; T = time.time()
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640), Image.LANCZOS) for f in fs]; sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', self.turns, 'turns', 'marks', [round(m * FPS) for m in self.marks], '%.2f s/frame' % ((time.time() - T) / len(fs))); return
        T = time.time(); tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['pictures'] = 'a mask drawn and ray traced in code'; rec['plan'] = dict(t0=round(self.t0, 3), t1=round(self.t1, 3), turns=self.turns, turn_s=round(self.rev, 3), s_per_frame=round((time.time() - T) / max(1, self.n), 2))
        with open(out[:-4] + '.json', 'w') as fh: json.dump(rec, fh)
        print('done', out, rec['knobs'], rec['plan'])


_credit.attach(Video, 'hollow')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 48.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
