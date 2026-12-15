#!/usr/bin/env python3
"""The only thing that changes is the shadow: a ball that rolls away, then floats up, on the very same path
(@rotation.illusions, style `lift`).

    python studio/lift_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/lift_video.py SONG_DIR SEED SHEET.png --frames 0,40,115,300

After a reel Dylan sent (2026-12-15, "The only thing that ever changes is the shadow"), measured before this was written
(Kersten's ball-in-a-box, 1997). In it, at 720 wide: a red ball of constant radius (28 px, never smaller with distance)
slides along one straight line on the screen, from low left (135, 853) to high right (552, 568) and back, eased like a
cosine, every 75 frames. Its shadow (87 x 32 px, about 55 of 255 darker, also constant) does one of two things, changing
each time the ball is back at the start, where the two agree: it stays under the ball, touching (the ball rolls away
along the floor), or it slides along one level line under it (the ball rises into the air). A checkerboard floor in
perspective, the horizon 37% down the picture, a plain sky.

Here: the same construction with our own floor, colours and words. The ball is one sprite pasted at positions that
depend only on the phase of the cycle, never on the mode, so its pixels are identical in both readings; only the
shadow is drawn differently. One there-and-back every four beats (1.9-3.7 s; the reel's is 2.5).
  0 s      "rolling away, or floating up?"                   shadow under the ball, then level, in turn
  ~2 of 6  "same ball. same path. every time."               the path is drawn as a dotted line
  ~4 of 6  "only the shadow changes."
tests/test_lift.py checks it on the frames: the ball's pixels are the same in a rolling pass and a floating pass, the
shadow is not, and the two shadows meet where the mode changes (no jump).
Knobs (studio/knobs.py): palette (the subject), floor (checker, grid), way (which side it starts on).
Exits 3 (no video) under 8 s.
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
Y0, Y1 = 470, 1480                               # the picture
HORIZON = Y0 + 372                               # 37% down, as measured
R = 46                                           # the ball's radius: the same everywhere on its path
A, B = (172, 1268), (854, 857)                   # the two ends of the ball's path (its centre), for way = right
SH = (71, 26, 67)                                # the shadow: half-width, half-height, how far under the ball's centre
DARK = 0.42                                      # how much of the floor's light the shadow's middle takes away
PALETTES = {     # sky top, sky at the horizon, floor light, floor dark, ball
    'stone': ((122, 130, 158), (176, 172, 172), (200, 192, 172), (112, 108, 100), (196, 30, 36)),
    'night': ((12, 16, 40), (60, 70, 110), (120, 150, 190), (26, 36, 70), (250, 196, 60)),
    'mint': ((150, 200, 196), (214, 232, 222), (226, 240, 226), (96, 150, 136), (236, 96, 60)),
    'rose': ((70, 30, 60), (190, 120, 130), (240, 200, 196), (130, 60, 84), (60, 200, 210)),
    'paper': ((228, 222, 208), (236, 232, 222), (240, 236, 226), (150, 146, 138), (40, 70, 200))}
FLOORS = ['checker', 'grid']
ASK = ['rolling away, or floating up?', 'same ball. same path. every time.', 'only the shadow changes.']


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p if os.path.exists(p) else '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size)


def floor(kind, light, dark, haze):
    """The floor in perspective, drawn once: every pixel under the horizon looks at a point (X, Z) of the ground (a camera
    one unit up, looking level), coloured by the pattern there; drawn at twice the size and averaged down, and faded
    into the horizon's colour where the squares get smaller than a pixel."""
    S = 2; ys, xs = np.mgrid[0:(Y1 - HORIZON) * S, 0:W * S].astype(np.float32)
    dy = (ys + 0.5) / S + 0.5; Z = 900.0 / dy; X = ((xs + 0.5) / S - W / 2) / dy
    u, v = X / 0.26, Z / 0.26
    if kind == 'grid':
        fu, fv = np.abs(u - np.round(u)), np.abs(v - np.round(v)); m = (np.minimum(fu, fv) < 0.06).astype(np.float32)   # lines on a plain floor
        m = 1 - m
    else:
        m = ((np.floor(u) + np.floor(v)) % 2).astype(np.float32)
    m = cv2.resize(m, (W, Y1 - HORIZON), interpolation=cv2.INTER_AREA)
    d = (np.arange(Y1 - HORIZON, dtype=np.float32) + 0.5)[:, None]
    fade = np.clip(1 - d / 150.0, 0, 1) ** 1.5                                   # the far squares melt into the haze
    m = m * (1 - fade) + 0.5 * fade
    img = np.array(dark, np.float32) + (np.array(light, np.float32) - np.array(dark, np.float32)) * m[..., None]
    img = img * (1 - 0.55 * fade[..., None]) + np.array(haze, np.float32) * 0.55 * fade[..., None]
    return img.astype(np.uint8)


def sphere(colour):
    """The ball: one shaded sprite (RGB, alpha), lit from the upper left, with a soft highlight. Drawn once."""
    S = 4; n = (2 * R + 4) * S; y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / S - (R + 2)
    rr = np.sqrt(x * x + y * y) / R; inside = rr <= 1; z = np.sqrt(np.clip(1 - rr * rr, 0, 1))
    L = np.array([-0.45, -0.62, 0.64], np.float32); L /= np.linalg.norm(L)
    lam = np.clip((x / R) * L[0] + (y / R) * L[1] + z * L[2], 0, 1)
    spec = np.clip((x / R) * L[0] * 0.6 + (y / R) * L[1] * 0.6 + z * 0.9, 0, 1) ** 26
    c = np.array(colour, np.float32)
    rgb = c * (0.22 + 0.78 * lam[..., None]) + 255 * 0.55 * spec[..., None] + 14 * (1 - z[..., None])      # a little rim light from the floor
    rgb = np.clip(rgb, 0, 255) * inside[..., None]
    rgb = cv2.resize(rgb, (2 * R + 4, 2 * R + 4), interpolation=cv2.INTER_AREA); a = cv2.resize(inside.astype(np.float32), (2 * R + 4, 2 * R + 4), interpolation=cv2.INTER_AREA)
    return rgb, a


def blob():
    """The shadow's shape: a soft ellipse, 0..1."""
    hw, hh = SH[0] + 14, SH[1] + 14; m = np.zeros((2 * hh, 2 * hw), np.float32)
    cv2.ellipse(m, (hw, hh), (SH[0] - 6, SH[1] - 5), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    return cv2.GaussianBlur(m, (0, 0), 5)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.palette = K.pick('palette', sorted(PALETTES), r); self.floor_kind = K.pick('floor', FLOORS, r); self.way = K.pick('way', ['right', 'left'], r)
        a = audio.load(self.slug, t0, t1); self.n = n = min(a['n'], int(15.5 * FPS))
        if n < 8 * FPS: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(3)
        self.t1 = t0 + n / FPS
        per = 4 * a['spb'] * FPS                                                 # there and back in four beats, kept to 1.9-3.7 s
        while per >= 112: per /= 2
        while per < 56: per *= 2
        self.period = per; self.first = float(a['beats'][0][1]) if a['beats'] else 0.0
        while self.first > 0: self.first -= per                                  # the cycle is already under way at frame 0, on the beat grid
        self.title = song.get('title', self.slug); self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        p0 = self.first + per; passes = (n - p0) / per                           # p0: the first time the ball is back at its start (frame 0, give or take)
        self.f_path = int(round(p0 + 2 * per)); self.f_end = int(round(p0 + 2 * per * max(2, round(0.62 * passes / 2))))    # after one roll and one float; then two more
        if self.f_end > n - 2 * FPS: self.f_end = int(round(p0 + 3 * per))
        flip = lambda p: (W - p[0], p[1]) if self.way == 'left' else p
        self.a, self.b = flip(A), flip(B)
        top, hz, light, dark, ball = PALETTES[self.palette]
        base = np.full((H, W, 3), 8, np.uint8)
        g = np.linspace(0, 1, HORIZON - Y0, dtype=np.float32)[:, None, None] ** 1.4
        base[Y0:HORIZON] = (np.array(top, np.float32) * (1 - g) + np.array(hz, np.float32) * g).astype(np.uint8)
        base[HORIZON:Y1] = floor(self.floor_kind, light, dark, hz)
        self.base = base; self.ball, self.alpha = sphere(ball); self.blob = blob()
        self.f_ask = font('Fraunces.ttf', 58); self.f_credit = font('DejaVuSansMono-Bold.ttf', 26)
        self.caption = 'the ball does the same thing every time. only the shadow changes'

    # where things are: the ball by the phase alone, the shadow by the phase and the mode
    def phase(self, i):
        return ((i - self.first) / self.period) % 1.0

    def mode(self, i):
        """'roll' (the shadow stays under the ball) or 'float' (the shadow keeps to one level line), changing each
        time the ball is back at its start."""
        return 'roll' if int(math.floor((i - self.first) / self.period)) % 2 == 0 else 'float'

    def ball_at(self, i):
        u = (1 - math.cos(2 * math.pi * self.phase(i))) / 2
        return (self.a[0] + (self.b[0] - self.a[0]) * u, self.a[1] + (self.b[1] - self.a[1]) * u)

    def shadow_at(self, i):
        x, y = self.ball_at(i)
        return (x, y + SH[2]) if self.mode(i) == 'roll' else (x, self.a[1] + SH[2])

    def panel(self, i):
        img = self.base.copy()
        sx, sy = self.shadow_at(i); bh, bw = self.blob.shape; x0, y0 = int(round(sx)) - bw // 2, int(round(sy)) - bh // 2
        roi = img[y0:y0 + bh, x0:x0 + bw]; m = self.blob.copy()
        m[:max(0, HORIZON - y0)] = 0                                            # a shadow lies on the floor, never on the sky
        roi[:] = (roi.astype(np.float32) * (1 - DARK * m[..., None])).astype(np.uint8)
        if i >= self.f_path:                                                     # the path, drawn in over half a second: the same line in both readings
            u = min(1.0, (i - self.f_path) / (0.5 * FPS)); k = int(28 * u)
            for q in range(k + 1):
                t = q / 28.0; cv2.circle(img, (int(self.a[0] + (self.b[0] - self.a[0]) * t), int(self.a[1] + (self.b[1] - self.a[1]) * t)), 4, (255, 255, 255), -1, cv2.LINE_AA)
        bx, by = self.ball_at(i); n = self.ball.shape[0]; x0, y0 = int(round(bx)) - n // 2, int(round(by)) - n // 2
        roi = img[y0:y0 + n, x0:x0 + n]; a = self.alpha[..., None]
        roi[:] = (roi.astype(np.float32) * (1 - a) + self.ball).astype(np.uint8)
        return img

    def frame(self, i):
        im = Image.fromarray(self.panel(i)); d = ImageDraw.Draw(im)
        line = ASK[0] if i < self.f_path else ASK[1] if i < self.f_end else ASK[2]
        d.text((W / 2, 320), line, font=self.f_ask, fill=(240, 238, 232), anchor='mm')
        u = (i + 1) / self.n; d.rounded_rectangle((340, 1556, 740, 1564), 4, fill=(40, 40, 46)); d.rounded_rectangle((340, 1556, 340 + 400 * u, 1564), 4, fill=(200, 200, 206))
        d.text((W / 2, 1650), self.credit, font=self.f_credit, fill=(170, 170, 176), anchor='mm')
        return np.asarray(im)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', 'period %.1f first %.1f; path' % (self.period, self.first), self.f_path, 'end', self.f_end); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(caption=self.caption)
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'lift')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
