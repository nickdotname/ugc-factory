#!/usr/bin/env python3
"""Santa & Navier-Stokes: a 2D buoyant smoke simulation of a blocked chimney flue — a build-up, then a blast — on a
snowy roof, with the equations shown. For physics.bounce.lab. Festive, seasonal.

    python studio/smoke_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/smoke_video.py SONG_DIR SEED SHEET.png --frames 0,120,240

A real stable-fluids solver (semi-Lagrangian advection, a Jacobi pressure projection, buoyancy and vorticity
confinement) runs over the sky above the chimney. The flue is capped, so warm smoke builds up under it (the pressure
rises on the beat); on a big kick the cap blows off and the smoke erupts in a plume that rises and curls. Santa throws
his arms up on the blast. The roof, chimney, Santa, moon and snow are drawn; the smoke is simulated. No assets, no
footage — Santa is the public-domain figure, drawn from scratch.
Knobs (studio/knobs.py): palette (the smoke's colour), snow (how hard it falls).
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import polish as _polish

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
MOUTH_Y = int(H * 0.56)                        # the chimney mouth: the sim is the sky above it
GW = 240; GH = int(round(GW * MOUTH_Y / W))    # sim grid (matches the sky's aspect)
CHX = 0.34                                     # chimney centre, as a fraction of width
CHW = 0.14                                     # chimney width

SMOKE_COL = {'ash': (238, 240, 248), 'warm': (255, 232, 200), 'ember': (255, 210, 170)}


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def equations():
    """The Boussinesq (buoyant) Navier-Stokes + heat equations, typeset white on clear (matplotlib mathtext)."""
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams['mathtext.fontset'] = 'cm'
    tex = (r'$\partial_t \mathbf{u} + (\mathbf{u}\cdot\nabla)\mathbf{u} = '
           r'-\nabla p + \nu\nabla^2\mathbf{u} + \beta T\,\hat{\mathbf{z}}$'
           '\n'
           r'$\nabla\cdot\mathbf{u} = 0 \qquad '
           r'\partial_t T + \mathbf{u}\cdot\nabla T = \kappa\nabla^2 T$')
    fig = plt.figure(figsize=(9.5, 2.0), dpi=120); fig.patch.set_alpha(0)
    fig.text(0.5, 0.5, tex, color='white', fontsize=27, ha='center', va='center', linespacing=1.7)
    fig.canvas.draw(); a = np.asarray(fig.canvas.buffer_rgba()).copy(); plt.close(fig)
    ys, xs = np.nonzero(a[..., 3] > 8)
    return a[ys.min() - 6:ys.max() + 7, xs.min() - 6:xs.max() + 7]


class Fluid:
    """A compact stable-fluids smoke solver on a GW x GH grid (x right, y down). Buoyancy lifts warm, light smoke up."""
    def __init__(self, seed):
        self.vx = np.zeros((GH, GW), np.float32); self.vy = np.zeros((GH, GW), np.float32)
        self.d = np.zeros((GH, GW), np.float32); self.T = np.zeros((GH, GW), np.float32)
        gx, gy = np.meshgrid(np.arange(GW, dtype=np.float32), np.arange(GH, dtype=np.float32))
        self.gx, self.gy = gx, gy
        self.solid = np.zeros((GH, GW), bool)
        self.rng = np.random.default_rng(seed)

    def _advect(self, q, dt, border=cv2.BORDER_REPLICATE):
        return cv2.remap(q, self.gx - self.vx * dt, self.gy - self.vy * dt, cv2.INTER_LINEAR, borderMode=border, borderValue=0)

    def _project(self, iters=28):
        div = 0.5 * (np.roll(self.vx, -1, 1) - np.roll(self.vx, 1, 1) + np.roll(self.vy, -1, 0) - np.roll(self.vy, 1, 0))
        div[self.solid] = 0
        p = np.zeros_like(div)
        for _ in range(iters):
            p = 0.25 * (np.roll(p, 1, 1) + np.roll(p, -1, 1) + np.roll(p, 1, 0) + np.roll(p, -1, 0) - div)
            p[self.solid] = 0
        self.vx -= 0.5 * (np.roll(p, -1, 1) - np.roll(p, 1, 1))
        self.vy -= 0.5 * (np.roll(p, -1, 0) - np.roll(p, 1, 0))
        self.vx[self.solid] = 0; self.vy[self.solid] = 0

    def _confine(self, eps=3.4):
        curl = 0.5 * (np.roll(self.vy, -1, 1) - np.roll(self.vy, 1, 1) - np.roll(self.vx, -1, 0) + np.roll(self.vx, 1, 0))
        ac = np.abs(curl)
        nx = 0.5 * (np.roll(ac, -1, 1) - np.roll(ac, 1, 1)); ny = 0.5 * (np.roll(ac, -1, 0) - np.roll(ac, 1, 0))
        n = np.hypot(nx, ny) + 1e-5; nx, ny = nx / n, ny / n
        self.vx += eps * (ny * curl); self.vy += eps * (-nx * curl)

    def step(self, dt=1.0, buoy=0.9, cool=0.985):
        self._confine()
        self.vy -= buoy * self.T                       # warm smoke rises (y is down, so up is negative)
        self.vx = self._advect(self.vx, dt); self.vy = self._advect(self.vy, dt)
        self.vx[self.solid] = 0; self.vy[self.solid] = 0
        self._project()
        self.d = self._advect(self.d, dt, cv2.BORDER_CONSTANT) * 0.991     # smoke flows out the top/sides and thins
        self.T = self._advect(self.T, dt, cv2.BORDER_CONSTANT) * cool
        self.d[self.solid] = 0; self.T[self.solid] = 0
        np.clip(self.vx, -7, 7, self.vx); np.clip(self.vy, -7, 7, self.vy)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        r = random.Random(seed); self.rng = np.random.default_rng(seed)
        self.palette = K.pick('palette', sorted(SMOKE_COL), r, weights=[3, 2, 2])
        self.snow = K.pick('snow', ['calm', 'blizzard'], r, weights=[2, 1])
        self.scol = np.array(SMOKE_COL[self.palette], np.float32)
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']
        self.kick = audio.hits(a['kicks'], n, 7.0)
        bf = [int(round(f)) for _, f in a['beats'] if 0 <= f < n]
        self.beats = set(bf)
        downs = [int(round(f)) for b, f in a['beats'] if b % 4 == 0 and 0.45 * n <= f <= 0.62 * n]
        self.blast = downs[len(downs) // 2] if downs else int(0.55 * n)   # the flue blows on a downbeat, ~mid clip
        self.fluid = Fluid(seed)
        self.texf = self.rng.random((GH, GW)).astype(np.float32)           # a noise field, carried along by the flow -> wisps
        # the cap over the flue (solid) and the source at the mouth, in grid cells
        self.sx0, self.sx1 = int((CHX - CHW / 2) * GW), int((CHX + CHW / 2) * GW)
        self.cap_y = GH - 14
        self._set_cap(True)
        self.snowx = self.rng.uniform(0, W, 240); self.snowy = self.rng.uniform(0, H, 240)
        self.snowv = self.rng.uniform(0.5, 1.4, 240)
        self.eqs = equations()
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        self.f_title = font('Fraunces_144pt-SemiBold.ttf', 60) if os.path.exists(os.path.join(REPO, 'fonts', 'Fraunces_144pt-SemiBold.ttf')) else font('Montserrat-ExtraBold.ttf', 56)
        self.f_sub = font('Montserrat-ExtraBold.ttf', 38); self.f_small = font('Montserrat-ExtraBold.ttf', 30)
        self._warm()

    def _set_cap(self, on):
        self.fluid.solid[:] = False
        if on:
            self.fluid.solid[self.cap_y:self.cap_y + 4, self.sx0 - 3:self.sx1 + 3] = True

    def _emit(self, hot):
        f = self.fluid; y0 = GH - 8; wsl = slice(self.sx0, self.sx1)
        f.d[y0:GH, wsl] = np.maximum(f.d[y0:GH, wsl], 1.0)
        f.T[y0:GH, wsl] = np.maximum(f.T[y0:GH, wsl], 1.0 if hot else 0.6)
        f.vy[y0:GH, wsl] -= 0.6 if hot else 0.2
        f.vx[y0:GH, wsl] += 0.35 * (self.rng.random((GH - y0, self.sx1 - self.sx0)).astype(np.float32) - 0.5)   # a tiny wobble, no bias

    def _warm(self):
        for _ in range(40):                                  # some smoke already built up under the cap at frame 0
            self._emit(False); self.fluid.step(buoy=0.6)

    def _advance(self, i):
        f = self.fluid
        if i == self.blast:                                  # the cap blows off: a hard impulse and a dense, hot burst
            self._set_cap(False)
            f.vy[self.cap_y - 28:self.cap_y + 2, self.sx0 - 3:self.sx1 + 3] -= 6.0
            f.d[self.cap_y - 20:self.cap_y + 2, self.sx0 - 2:self.sx1 + 2] = 1.0
            f.T[self.cap_y - 20:self.cap_y + 2, self.sx0:self.sx1] = 1.7
        hot = i >= self.blast
        self._emit(hot)
        if i < self.blast and (i in self.beats):             # under the cap, each beat packs more in (pressure builds)
            f.d[self.cap_y - 12:self.cap_y, self.sx0:self.sx1] = 1.0
            f.T[self.cap_y - 12:self.cap_y, self.sx0:self.sx1] += 0.6
        f.step(buoy=1.35 if hot else 0.8)
        self.texf = cv2.remap(self.texf, f.gx - f.vx, f.gy - f.vy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) * 0.9 \
            + self.rng.random((GH, GW)).astype(np.float32) * 0.1           # carried by the flow, refreshed a little

    # ---- scene ----
    def _sky(self):
        img = np.empty((H, W, 3), np.float32)
        top = np.array([8, 12, 34], np.float32); bot = np.array([26, 32, 68], np.float32)
        yy = np.linspace(0, 1, H)[:, None, None]
        img[:] = top * (1 - yy) + bot * yy
        for (sxp, syp) in self.rng.uniform(0, 1, (70, 2)) * [W, MOUTH_Y]:
            cv2.circle(img, (int(sxp), int(syp)), 1, (200, 210, 240), -1)
        cv2.circle(img, (int(W * 0.8), int(H * 0.14)), 60, (250, 248, 232), -1, cv2.LINE_AA)   # the moon
        cv2.circle(img, (int(W * 0.8), int(H * 0.14)), 92, (250, 248, 232), 2, cv2.LINE_AA)
        return img

    def _roof(self, img):
        ry = int(H * 0.74)
        cv2.rectangle(img, (0, ry), (W, H), (18, 22, 40), -1)                 # the house
        pts = np.array([[0, ry], [W, ry], [W, ry - 70], [0, ry - 30]], np.int32)
        cv2.fillPoly(img, [pts], (54, 60, 86))                                # the sloped roof
        snowpts = np.array([[0, ry - 20], [W, ry - 60], [W, ry - 72], [0, ry - 32]], np.int32)
        cv2.fillPoly(img, [snowpts], (236, 240, 250))                         # snow on the roof
        cxp = int(W * CHX); cw = int(W * CHW)
        cv2.rectangle(img, (cxp - cw // 2, MOUTH_Y), (cxp + cw // 2, ry - 10), (96, 54, 44), -1)   # the brick chimney
        for by in range(MOUTH_Y, ry, 22):                                     # bricks
            cv2.line(img, (cxp - cw // 2, by), (cxp + cw // 2, by), (60, 34, 28), 2)
        cv2.rectangle(img, (cxp - cw // 2 - 8, MOUTH_Y - 14), (cxp + cw // 2 + 8, MOUTH_Y + 6), (70, 40, 34), -1)   # the cap/lip
        cv2.rectangle(img, (cxp - cw // 2 - 8, MOUTH_Y - 20), (cxp + cw // 2 + 8, MOUTH_Y - 14), (236, 240, 250), -1)  # snow on it
        return img

    def _santa(self, img, i):
        x = int(W * 0.60); y = int(H * 0.70); s = 1.0
        up = i >= self.blast
        red = (206, 46, 52); white = (248, 250, 252); skin = (236, 196, 176); black = (24, 22, 26)
        cv2.ellipse(img, (x, y), (46, 58), 0, 0, 360, red, -1, cv2.LINE_AA)            # body
        cv2.rectangle(img, (x - 46, y + 6), (x + 46, y + 20), black, -1)               # belt
        cv2.rectangle(img, (x - 10, y + 6), (x + 10, y + 20), (226, 190, 48), -1)      # buckle
        cv2.circle(img, (x, y - 66), 30, skin, -1, cv2.LINE_AA)                        # face
        cv2.ellipse(img, (x, y - 50), (30, 20), 0, 0, 180, white, -1, cv2.LINE_AA)     # beard
        cv2.ellipse(img, (x, y - 86), (30, 16), 0, 180, 360, red, -1, cv2.LINE_AA)     # hat
        cv2.circle(img, (x + 24, y - 96), 8, white, -1, cv2.LINE_AA)                   # pompom
        cv2.rectangle(img, (x - 32, y - 72), (x + 32, y - 64), white, -1)              # hat brim
        ay = y - 40 if up else y - 6                                                   # arms (up on the blast)
        cv2.line(img, (x - 36, y - 6), (x - 60, ay), red, 16, cv2.LINE_AA)
        cv2.line(img, (x + 36, y - 6), (x + 60, ay), red, 16, cv2.LINE_AA)
        cv2.circle(img, (x - 60, ay), 10, white, -1, cv2.LINE_AA)
        cv2.circle(img, (x + 60, ay), 10, white, -1, cv2.LINE_AA)
        return img

    def _snowfall(self, img, i):
        hard = self.snow == 'blizzard'; k = float(self.kick[min(i, self.n - 1)])
        for j in range(len(self.snowx)):
            yy = (self.snowy[j] + i * self.snowv[j] * (2.2 if hard else 1.3)) % H
            xx = (self.snowx[j] + (6 if hard else 2) * math.sin(0.02 * i + j)) % W
            cv2.circle(img, (int(xx), int(yy)), 2 if hard else 1, (235, 240, 250), -1)
        return img

    def frame(self, i):
        self._advance(i)
        img = self._sky()
        # the smoke, upscaled from the sim into the sky rectangle, with a soft glow
        d = np.clip(self.fluid.d, 0, 1)
        sm = cv2.resize(d, (W, MOUTH_Y), interpolation=cv2.INTER_CUBIC)
        tex = cv2.resize(self.texf, (W, MOUTH_Y), interpolation=cv2.INTER_CUBIC)
        sm = np.clip(sm * (0.55 + 0.75 * tex), 0, 1)[..., None]             # fine texture breaks the blob into wisps
        glow = cv2.GaussianBlur(sm[..., 0], (0, 0), 4)[..., None] * 0.35
        warm = np.clip(cv2.resize(self.fluid.T, (W, MOUTH_Y), interpolation=cv2.INTER_CUBIC), 0, 1)[..., None]
        col = self.scol[None, None, :] * (0.72 + 0.28 * warm)
        sky = img[:MOUTH_Y]
        a = np.clip(sm + glow, 0, 1)
        img[:MOUTH_Y] = sky * (1 - a) + col * a
        self._roof(img); self._santa(img, i); self._snowfall(img, i)
        # the equations, bottom
        e = self.eqs; eh, ew = e.shape[:2]; sc = min(1.0, 940 / ew); ew2, eh2 = int(ew * sc), int(eh * sc)
        er = cv2.resize(e, (ew2, eh2), interpolation=cv2.INTER_AREA).astype(np.float32)
        ex, ey = (W - ew2) // 2, int(H * 0.80); al = er[..., 3:] / 255 * 0.92
        img[ey:ey + eh2, ex:ex + ew2] = img[ey:ey + eh2, ex:ex + ew2] * (1 - al) + er[..., :3] * al
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d2 = ImageDraw.Draw(im)
        sh = dict(stroke_width=4, stroke_fill=(10, 12, 24))
        d2.text((W / 2, 150), 'Santa & Navier–Stokes', font=self.f_title, fill=(246, 248, 255), anchor='mm', **sh)
        sub = 'the cap blows — the blast' if i >= self.blast else 'a blocked flue — pressure building'
        d2.text((W / 2, 220), sub, font=self.f_sub, fill=(210, 216, 236), anchor='mm', stroke_width=3, stroke_fill=(10, 12, 24))
        d2.text((W / 2, int(H * 0.775)), '2D smoke simulation · buoyant Navier–Stokes', font=self.f_small, fill=(196, 202, 224), anchor='mm', stroke_width=3, stroke_fill=(10, 12, 24))
        d2.text((W / 2, 1486), self.credit, font=self.f_small, fill=(196, 202, 224), anchor='mm', stroke_width=3, stroke_fill=(10, 12, 24))
        return np.asarray(im)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            keep = {}
            for i in range(max(fs) + 1):                     # the sim advances each frame, so step through in order
                fr = self.frame(i)
                if i in fs: keep[i] = fr
            ims = [Image.fromarray(keep[f]).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'blast', self.blast); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        json.dump(K.record(), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


Video.frame = _polish.wrap(Video.frame, 'smoke')

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
