#!/usr/bin/env python3
"""A rhythm auto-runner to a song: a neon cube runs, and flips over a spike on every kick. "Geometry Dash" energy.

    python studio/rush_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/rush_video.py SONG_DIR SEED SHEET.png --frames 0,120,240

For physics.bounce.lab. A glowing cube sits at a fixed spot on screen while the neon world scrolls past it; on every
beat that carries a kick it launches into a full flip and clears a spike (or a block) that arrives under it exactly at
the top of the arc. The level is laid out from the song's own kick frames, so the jumps land on the music, and the
geometry is solved so every obstacle is cleared — the cube never clips one. A Geometry-Dash-style progress bar fills
across the top ("will it make it?"), the floor edge flashes on the beat, and the background pulses on the kick. Nothing
on screen asks for a comment. Everything is drawn in numpy/OpenCV (no game assets, no footage), so it runs anywhere the
other physics.bounce.lab renderers run.
Knobs (studio/knobs.py): palette (the neon scheme), scene (the backdrop behind the run), face (the cube's eyes on/off).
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
GY = int(H * 0.72)                    # the floor's top edge
X0 = int(W * 0.30)                    # the cube stays here; the world scrolls past it
S = 150                               # cube side, px
HJ = 360.0                            # jump peak height, px (spikes are ~0.55 of this, so every jump clears)

# palette: sky_top, sky_bot, accent (cube + neon), spike, floor, grid
PALETTES = {
    'synth':  dict(top=(26, 12, 54),  bot=(8, 6, 20),   accent=(46, 230, 255), spike=(255, 60, 170), floor=(18, 14, 40),  grid=(70, 50, 120)),
    'acid':   dict(top=(10, 34, 20),  bot=(6, 12, 8),   accent=(150, 255, 60), spike=(255, 230, 40), floor=(12, 26, 16),  grid=(40, 90, 50)),
    'sunset': dict(top=(60, 20, 60),  bot=(16, 8, 20),  accent=(255, 120, 60), spike=(255, 60, 120), floor=(34, 14, 30),  grid=(110, 50, 80)),
    'ice':    dict(top=(14, 28, 60),  bot=(6, 10, 22),  accent=(120, 220, 255), spike=(230, 245, 255), floor=(12, 22, 44), grid=(45, 80, 130)),
}
SCENES = ['grid', 'bars', 'skyline']


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def _glow(radius, col):
    """A soft round neon glow sprite (uint8 RGB) to add behind the cube; brightest at the centre."""
    y, x = np.mgrid[-radius:radius, -radius:radius].astype(np.float32)
    r = np.sqrt(x * x + y * y) / radius
    a = np.clip(1.0 - r, 0, 1) ** 2.2
    return (np.array(col, np.float32) * a[..., None]).astype(np.uint8)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        r = random.Random(seed); self.rng = np.random.default_rng(seed)
        self.pal = PALETTES[K.pick('palette', sorted(PALETTES), r, weights=[3, 2, 2, 2])]
        self.scene = K.pick('scene', SCENES, r, weights=[3, 2, 2])
        self.face = K.pick('face', [True, False], r, weights=[3, 1])

        a = audio.load(self.slug, t0, t1); self.n = n = a['n']; self.spb = a['spb']
        self.kick = audio.hits(a['kicks'], n, 7.0)
        self.beatline = audio.hits(np.array([int(round(f)) for _, f in a['beats']], int), n, 9.0)
        bf = [int(round(f)) for _, f in a['beats'] if 0 <= f < n]
        gaps = np.diff(bf) if len(bf) > 1 else [self.spb * FPS]
        self.gap = int(round(float(np.median(gaps))))                       # frames between beats
        # a flip needs room: on a fast song, jump on a coarser grid (every 2nd/4th beat) so the arc is tall enough and
        # the obstacle isn't on top of the cube at take-off. `eff` is the spacing a flip actually gets.
        eff = self.gap
        while eff < 13: eff *= 2
        self.eff = eff
        self.Tair = Tair = max(8, int(round(eff * 0.82)))                   # air time: lands before the next flip

        # the level: a jump on a beat that carries a kick (so the flips land on the music), at most one per `eff` window.
        # The obstacle arrives under the cube at the top of the arc, where clearance is greatest — the geometry is solved.
        kickset = set(int(k) for k in a['kicks'])
        win = max(2, int(round(0.12 * FPS)))
        def build(spacing, need_kick):
            out, last = [], -10 ** 9
            for b in bf:
                if b < int(0.8 * FPS) or b > n - Tair - 2: continue        # settle in at the start, room at the end
                if need_kick and not any(abs(b - k) <= win for k in kickset): continue
                if b - last < spacing - 1: continue                        # never two flips closer than `eff` (stays grounded)
                out.append((b, b + Tair // 2, r.choices(['spike', 'low', 'block'], weights=[5, 3, 3])[0])); last = b
            return out
        self.jumps = build(eff, True)
        if len(self.jumps) < 3: self.jumps = build(eff, False)             # a sparse stretch: drop the kick requirement
        if len(self.jumps) < 2:                                            # no usable beat grid on this stretch: no video
            print('no beat grid to build a run on this stretch: skipped'); sys.exit(3)

        # scroll fast enough that each obstacle clears the cube's x-band (half-width ~75 + spike ~45) within the airborne
        # window, so it never clips at take-off or landing. Obstacles are narrow single things, one per flip.
        need = (75 + self.SPIKE_W + 18) / max(Tair // 2, 1)                # px/frame the clearance geometry requires
        self.sx = float(max(np.clip(300.0 / max(self.gap, 1), 24.0, 40.0), need))
        self.glow = _glow(560, self.pal['accent'])
        self._backdrop(seed)
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        sans = next((p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') if os.path.exists(p)), None)
        self.f_small = ImageFont.truetype(sans, 32) if sans else font('Montserrat-ExtraBold.ttf', 34)   # DejaVu carries the ♪ glyph

    # ------------------------------------------------------------------ the cube's height at frame i
    def _yoff(self, i):
        """how far the cube's base is above the floor at frame i (0 on the ground), and its flip angle in radians."""
        for fj, _fo, _k in self.jumps:
            if fj <= i < fj + self.Tair:
                u = (i - fj) / self.Tair                                    # 0..1 across the arc
                return 4 * HJ * u * (1 - u), 2 * math.pi * u               # a parabola, and one full flip that lands flat
        return 0.0, 0.0

    # ------------------------------------------------------------------ the fixed backdrop
    def _backdrop(self, seed):
        r = np.random.default_rng(seed + 5)
        yy = np.linspace(0, 1, H)[:, None, None]
        img = (np.array(self.pal['top'], np.float32) * (1 - yy) + np.array(self.pal['bot'], np.float32) * yy) * np.ones((1, W, 1), np.float32)
        self.sky = np.ascontiguousarray(np.clip(img, 0, 255).astype(np.uint8))
        self.stars = [(int(r.uniform(0, W)), int(r.uniform(0, GY - 40)), float(r.uniform(0.3, 1.0)), float(r.uniform(0.2, 0.8))) for _ in range(90)]
        # a parallax skyline of neon towers behind the run (drawn once per frame, scrolled)
        self.towers = []
        x = -200
        while x < 4000:
            w = r.uniform(70, 170); h = r.uniform(120, 460); x += w + r.uniform(30, 120)
            self.towers.append((x, w, h))

    def _bg(self, i):
        img = self.sky.copy()
        k = float(self.kick[min(i, self.n - 1)])
        for sx_, sy_, sz, tw in self.stars:                                # a drifting dot field
            xx = int((sx_ - i * self.sx * 0.12 * sz) % W)
            c = int(120 * tw * (0.6 + 0.4 * k))
            cv2.circle(img, (xx, sy_), 1 + int(sz), (c, c, min(255, c + 40)), -1, cv2.LINE_AA)
        if self.scene in ('skyline', 'bars'):
            par = 0.35 if self.scene == 'skyline' else 0.55
            col = tuple(int(c * 0.5) for c in self.pal['grid'])
            span = self.towers[-1][0] + 400
            for tx, tw, th in self.towers:
                sx_ = int((tx - i * self.sx * par) % span)
                if -200 < sx_ < W + 10:
                    cv2.rectangle(img, (sx_, int(GY - th)), (sx_ + int(tw), GY), col, -1)
                    cv2.rectangle(img, (sx_, int(GY - th)), (sx_ + int(tw), GY), tuple(int(c) for c in self.pal['grid']), 2, cv2.LINE_AA)
        # the floor
        cv2.rectangle(img, (0, GY), (W, H), self.pal['floor'], -1)
        if self.scene in ('grid', 'skyline'):                              # a scrolling grid on the floor
            step = 120
            off = int((i * self.sx) % step)
            gcol = tuple(int(c) for c in self.pal['grid'])
            for gx in range(-off, W, step):
                cv2.line(img, (gx, GY), (gx, H), gcol, 1, cv2.LINE_AA)
            for gy in range(GY + 60, H, 110):
                cv2.line(img, (0, gy), (W, gy), tuple(int(c * 0.6) for c in self.pal['grid']), 1, cv2.LINE_AA)
        # the neon floor edge, flashing on the beat
        fl = self.pal['accent']; bf = float(self.beatline[min(i, self.n - 1)])
        edge = tuple(int(min(255, c + (255 - c) * 0.7 * bf)) for c in fl)
        cv2.line(img, (0, GY), (W, GY), edge, 5 + int(5 * bf), cv2.LINE_AA)
        return img

    # ------------------------------------------------------------------ obstacles
    def _obstacles(self, img, i):
        for fj, fo, kind in self.jumps:
            cx = int(X0 + (fo - i) * self.sx)                              # arrives under the cube (X0) at frame fo
            if cx < -200 or cx > W + 200: continue
            self._draw_obstacle(img, cx, kind)

    SPIKE_W = int(S * 0.3)                                                  # narrow enough to clear in one arc (see __init__ note)

    def _draw_obstacle(self, img, cx, kind):
        sp, dark = self.pal['spike'], tuple(int(c * 0.35) for c in self.pal['spike'])
        def spike(x, h):
            pts = np.array([[x - self.SPIKE_W, GY], [x + self.SPIKE_W, GY], [x, GY - h]], np.int32)
            cv2.fillPoly(img, [pts * 8], dark, cv2.LINE_AA, 3)
            cv2.polylines(img, [pts * 8], True, sp, 3, cv2.LINE_AA, 3)
            cv2.circle(img, (x, GY - h), 4, (255, 255, 255), -1, cv2.LINE_AA)
        if kind == 'spike':
            spike(cx, int(HJ * 0.42))
        elif kind == 'low':
            spike(cx, int(HJ * 0.31))
        else:                                                              # a narrow block to clear
            h = int(HJ * 0.40); w = self.SPIKE_W
            r0 = (cx - w, GY - h); r1 = (cx + w, GY)
            cv2.rectangle(img, r0, r1, dark, -1)
            cv2.rectangle(img, r0, r1, sp, 3, cv2.LINE_AA)

    # ------------------------------------------------------------------ the cube
    def _cube(self, img, i):
        yoff, ang = self._yoff(i)
        cy = GY - S / 2 - yoff
        ac = self.pal['accent']; dark = tuple(int(c * 0.22) for c in ac)
        # a fading trail of past positions, stretching back from the cube
        for t in range(1, 9):
            pi = i - t * 2
            if pi < 0: break
            py = GY - S / 2 - self._yoff(pi)[0]
            a = (1 - t / 9) * 0.5; s = int(S * (0.5 - t * 0.03))
            if s < 6: continue
            ov = img.copy(); cv2.rectangle(ov, (int(X0 - s), int(py - s)), (int(X0 + s), int(py + s)), ac, -1)
            cv2.addWeighted(ov, a * 0.35, img, 1 - a * 0.35, 0, img)
        # the glow behind the cube, pulsing on the kick
        k = float(self.kick[min(i, self.n - 1)]); gl = int(560)
        y0, y1 = int(cy) - gl, int(cy) + gl; x0, x1 = int(X0) - gl, int(X0) + gl
        gy0, gy1, gx0, gx1 = max(0, y0), min(H, y1), max(0, x0), min(W, x1)
        if gy1 > gy0 and gx1 > gx0:
            sub = self.glow[gy0 - y0:gy1 - y0, gx0 - x0:gx1 - x0]
            roi = img[gy0:gy1, gx0:gx1]
            cv2.addWeighted(roi, 1.0, sub, 0.25 + 0.6 * k, 0, roi)
        # the cube itself, rotated by the flip
        c, s = math.cos(ang), math.sin(ang); hs = S / 2
        corners = np.array([[-hs, -hs], [hs, -hs], [hs, hs], [-hs, hs]])
        R = np.array([[c, -s], [s, c]])
        pts = (corners @ R.T + [X0, cy])
        p8 = np.round(pts * 8).astype(np.int32)
        cv2.fillPoly(img, [p8], (245, 250, 255), cv2.LINE_AA, 3)
        inner = (corners * 0.74 @ R.T + [X0, cy])
        cv2.fillPoly(img, [np.round(inner * 8).astype(np.int32)], ac, cv2.LINE_AA, 3)
        cv2.polylines(img, [p8], True, tuple(min(255, int(x + 40)) for x in ac), 3, cv2.LINE_AA, 3)
        if self.face:
            for ex in (-0.22, 0.22):
                e = np.array([ex * S, -0.06 * S]) @ R.T + [X0, cy]
                cv2.circle(img, (int(round(e[0])), int(round(e[1]))), int(S * 0.08), dark, -1, cv2.LINE_AA)

    # ------------------------------------------------------------------ overlay
    def _overlay(self, img, i):
        # a Geometry-Dash progress bar across the very top
        y = 60; frac = (i + 1) / self.n
        cv2.rectangle(img, (60, y), (W - 60, y + 20), (40, 40, 55), -1)
        cv2.rectangle(img, (60, y), (60 + int((W - 120) * frac), y + 20), self.pal['accent'], -1)
        cv2.rectangle(img, (60, y), (W - 60, y + 20), (235, 240, 255), 2, cv2.LINE_AA)
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        d.text((W / 2, 1478), self.credit, font=self.f_small, fill=(245, 245, 245), anchor='mm', stroke_width=3, stroke_fill=(10, 10, 20))
        return np.asarray(im)

    def frame(self, i):
        img = self._bg(i)
        self._obstacles(img, i)
        self._cube(img, i)
        return self._overlay(img, i)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames;', len(self.jumps), 'jumps, gap', self.gap, 'air', self.Tair); return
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


Video.frame = _polish.wrap(Video.frame, 'rush')      # bloom, grain, grade, vignette: studio/polish.py

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
