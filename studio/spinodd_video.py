#!/usr/bin/env python3
"""Sixty-four cats, and one of them turns the wrong way (rotation.illusions, style `spinodd`).

    python studio/spinodd_video.py SONG_DIR SEED OUT.mp4               (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/spinodd_video.py SONG_DIR SEED SHEET.png --frames 0,20,60

A lettered and numbered page of one small object, printed in ink on paper, every copy turning on the spot at the same speed
the same way round, but for one. The page's own shapes (studio/illusion_video.py `shape`), made solid and lit, so which way
each one turns is really there to be seen: this is the page's puzzle, not one of its two-way illusions. The idea of one
wrong turner in a moving grid is common to puzzle pages (8bit.tests has its own flat, pixel one, `oddone`); the objects, the
print and the page are ours. The answer is never shown and never asked for: the clip is whole turns, 6-10 s, so it loops
without a seam, and the odd cell is only in the recipe (`plan.answer`).
Knobs: thing (the object), field (how the starting angles run across the page), size (8 or 9 a side), ink (the print's colours).
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import illusion_video as IV

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
ANGLES = 120                             # drawings of the object round one turn
THINGS = {'cat': 'cats', 'elephant': 'elephants', 'dino': 'dinosaurs', 'swan': 'swans', 'teapot': 'teapots', 'chair': 'chairs', 'sailboat': 'sailboats'}
FIELDS = ['wave', 'swirl', 'scatter']
INKS = {'indigo': ((244, 237, 221), (38, 44, 92), (206, 74, 52)), 'brick': ((247, 236, 216), (150, 50, 36), (40, 60, 84)),
        'forest': ((238, 238, 220), (28, 78, 62), (204, 110, 34)), 'plum': ((246, 234, 226), (96, 36, 84), (214, 120, 40))}
NUM = {64: 'Sixty-four', 81: 'Eighty-one'}
SAY = ['{n} {things}.\nOne is turning the wrong way.', 'All {n} {things} turn the same way,\nexcept one.', 'One of these {things}\nis going round backwards.']
X0, Y0, SIDE = 116, 500, 912             # the grid's corner and its side, px


def font(name, size, wght=None):
    p = os.path.join(REPO, 'fonts', name); f = ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()
    if wght:
        try: f.set_variation_by_axes([{b'Weight': wght}.get(a.get('name'), a.get('default')) for a in f.get_variation_axes()])
        except Exception: pass
    return f


def drawings(thing, px, ink, paper):
    """ANGLES pictures (px x px x 4: colour, cover) of the solid object, one step of a turn apart, seen from a little above:
    dense surface dots into a depth map, shaded from it, then three tones of ink, the middle one hatched."""
    q = 3; n = px * q; p = IV.shape(thing, 60000, 4); p = p - [(p[:, 0].max() + p[:, 0].min()) / 2, (p[:, 1].max() + p[:, 1].min()) / 2, 0]
    e = 0.36; ra = np.hypot(p[:, 0], p[:, 2])
    p = p / (max(ra.max(), (np.abs(p[:, 1]) * math.cos(e) + ra * math.sin(e)).max()) * 1.02); out = np.zeros((ANGLES, px, px, 4), np.float32)
    yy, xx = np.mgrid[0:n, 0:n]; hatch = ((xx + yy) % (3 * q) < 1.25 * q)
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)); L = np.array([-0.45, 0.62, 0.64])
    for a in range(ANGLES):
        th = 2 * math.pi * a / ANGLES; x = p[:, 0] * math.cos(th) + p[:, 2] * math.sin(th); z = -p[:, 0] * math.sin(th) + p[:, 2] * math.cos(th)
        y = p[:, 1] * math.cos(e) - z * math.sin(e); d = p[:, 1] * math.sin(e) + z * math.cos(e)
        u = np.clip(((x * 0.49 + 0.5) * n).astype(int), 0, n - 1); v = np.clip(((0.5 - y * 0.49) * n).astype(int), 0, n - 1)
        D = np.full(n * n, -9.0, np.float32); np.maximum.at(D, v * n + u, d.astype(np.float32)); D = cv2.dilate(D.reshape(n, n), ker, iterations=2)
        m = cv2.morphologyEx((D > -5).astype(np.uint8), cv2.MORPH_CLOSE, ker); D[D < -5] = np.nan
        f = np.where(np.isnan(D), 0, D); w = cv2.GaussianBlur((~np.isnan(D)).astype(np.float32), (0, 0), 3.2); S = cv2.GaussianBlur(f.astype(np.float32), (0, 0), 3.2) / np.maximum(w, 1e-3)
        gx = cv2.Sobel(S, cv2.CV_32F, 1, 0, ksize=3) / 8 * n * 0.49; gy = cv2.Sobel(S, cv2.CV_32F, 0, 1, ksize=3) / 8 * n * 0.49
        nz = 1 / np.sqrt(1 + gx * gx + gy * gy); lum = (-gx * L[0] + gy * L[1] + L[2]) * nz
        edge = cv2.dilate(m, ker) - cv2.erode(m, ker); step = (np.abs(cv2.Laplacian(cv2.GaussianBlur(f.astype(np.float32), (0, 0), 1.2), cv2.CV_32F)) > 0.055) & (m > 0)
        dark = (edge > 0) | step | (m > 0) & ((lum < 0.18) | ((lum < 0.60) & hatch))
        rgb = np.where(dark[..., None], np.array(ink, np.float32), np.array(paper, np.float32) * 0.985); cov = np.maximum(m, edge).astype(np.float32)
        im = np.dstack([rgb * cov[..., None], cov]).astype(np.float32); out[a] = cv2.resize(im, (px, px), interpolation=cv2.INTER_AREA)
    return out


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed; r = random.Random(seed)
        self.thing = K.pick('thing', sorted(THINGS), r); self.field = K.pick('field', FIELDS, r); self.size = int(K.pick('size', ['8', '9'], r)); self.ink = K.pick('ink', sorted(INKS), r)
        a = audio.load(self.slug, t0, t1); spb = a['spb']; n = a['n']
        bars = [float(f) for b, f in a['beats'] if b % 4 == 0 and 0 <= f <= 4 * spb * FPS + 1]; f0 = bars[0] if bars else 0.0
        self.rev = 4 * spb if spb * 4 >= 1.8 else 8 * spb                       # one turn a bar (two on a fast song): the turns land on the bar lines
        turns = int(min((n - f0) / FPS + 0.05, 10.0) / self.rev)
        if turns * self.rev < 5.5: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(3)
        self.turns = turns; self.t0 = t0 + f0 / FPS; self.n = int(round(turns * self.rev * FPS)); self.t1 = self.t0 + self.n / FPS
        self.kick = audio.hits([k - f0 for k in a['kicks']], self.n + 8, 7.0)
        s = self.size; g = random.Random(seed * 17 + 3); self.way = g.choice([1, -1])
        self.odd = (g.randrange(1, s - 1), g.randrange(1, s - 1))                 # column, row: never on the edge, where the eye goes first
        ph = np.random.default_rng(seed).random((s, s)); yy, xx = np.mgrid[0:s, 0:s] / (s - 1)
        if self.field == 'wave': ph = 0.95 * xx + 0.55 * yy
        elif self.field == 'swirl': ph = np.arctan2(yy - 0.47, xx - 0.52) / (2 * np.pi) + 0.8 * np.hypot(yy - 0.47, xx - 0.52)
        self.ph = ph; self.cell = SIDE / s; paper, ink, self.accent = INKS[self.ink]; self.px = int(self.cell * 0.94)
        self.art = drawings(self.thing, self.px, ink, paper)
        rng = np.random.default_rng(3); tex = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 1.1); fib = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), sigmaX=9, sigmaY=1.2)
        base = np.array(paper, np.float32) + (tex / tex.std() * 1.7 + fib / fib.std() * 1.5)[..., None]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); base *= (1 - 0.10 * np.clip(np.hypot((xx - 540) / 900, (yy - 900) / 1300), 0, 1.3) ** 3)[..., None]
        im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); song = json.load(open(os.path.join(song_dir, 'song.json')))
        k = s * s; line = SAY[seed % len(SAY)]; line = line.format(n=NUM[k] if line.startswith('{n}') else NUM[k].lower(), things=THINGS[self.thing]); self.line = line
        fs = 64
        while fs > 44 and max(d.textlength(x, font=font('Fraunces.ttf', fs, 700)) for x in line.split('\n')) > 940: fs -= 2
        d.multiline_text((W / 2, 340), line, font=font('Fraunces.ttf', fs, 700), fill=ink, anchor='mm', align='center', spacing=14)
        f = font('Fraunces.ttf', 34, 600)
        for j in range(s):
            c = (j + 0.5) * self.cell; d.text((X0 + c, Y0 - 26), chr(65 + j), font=f, fill=self.accent, anchor='mm'); d.text((X0 - 34, Y0 + c), str(j + 1), font=f, fill=self.accent, anchor='mm')
        for j in range(s + 1):
            c = j * self.cell; line_ = tuple(int(p_ * 0.80 + i_ * 0.20) for p_, i_ in zip(paper, ink)); d.line([(X0 + c, Y0), (X0 + c, Y0 + SIDE)], fill=line_, width=2); d.line([(X0, Y0 + c), (X0 + SIDE, Y0 + c)], fill=line_, width=2)
        d.text((W / 2, 1476), '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower()), font=font('DejaVuSansMono-Bold.ttf', 28), fill=ink, anchor='mm')
        self.base = np.asarray(im).astype(np.float32)

    def angle(self, c, r, i):
        """The drawing number (float) of cell (column, row) at frame i: one steady speed, the odd one the other way."""
        way = self.way * (-1 if (c, r) == self.odd else 1)
        return (self.ph[r, c] + way * i / FPS / self.rev) % 1.0 * ANGLES

    def frame(self, i):
        out = self.base.copy(); s = self.size; k = float(self.kick[min(i, len(self.kick) - 1)]); lift = int(round(4 * k))
        for r in range(s):
            for c in range(s):
                a = self.angle(c, r, i); a0 = int(a) % ANGLES; u = a - int(a); im = self.art[a0] * (1 - u) + self.art[(a0 + 1) % ANGLES] * u
                x = int(X0 + (c + 0.5) * self.cell - self.px / 2); y = int(Y0 + (r + 0.5) * self.cell - self.px / 2) - lift
                q = out[y:y + self.px, x:x + self.px]; q[:] = q * (1 - im[..., 3:]) + im[..., :3]
        return np.clip(out, 0, 255).astype(np.uint8)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((540, 960), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', self.turns, 'turns', 'odd', self.odd); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '9M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '18M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['pictures'] = 'drawn in code'; rec['plan'] = dict(t0=round(self.t0, 3), t1=round(self.t1, 3), turns=self.turns, line=self.line, answer='%s%d' % (chr(65 + self.odd[0]), self.odd[1] + 1))
        with open(out[:-4] + '.json', 'w') as fh: json.dump(rec, fh)
        print('done', out, rec['knobs'], rec['plan'])


if __name__ == '__main__':                  # no `credit` card: the page is a print, its credit is set at the foot
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 42.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
