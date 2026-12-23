#!/usr/bin/env python3
"""retro.vibes.arcade, style `brick`: a pixel-art brick breaker played to the song, one brick a beat, and behind the wall
the song's title, read one brick at a time.

    python studio/brick_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/brick_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

Why (docs/brain/reviews/2026-12-16-page-formats.md): the page was paused after its model-made PS2 clips got ~0 views;
everything on it has to be drawn by us. Balls that bounce to a song are a whole short-form genre ("bouncing ball but it
plays [song]") and brick breakers set to music are a small genre of their own (rhythm and "ASMR" brick-breaker apps).
This is the page's sand garden: one continuous process (the wall comes down), readable in the first frame (a paddle,
a ball, a wall, "ONE BRICK EVERY BEAT"), a payoff (the last brick falls on the last beat, the title behind the wall is
whole, STAGE CLEAR) and a seam-free loop (the last 9 frames fade back into frame 0, the full wall).

The game is ours: our own pixel font and drawing, no game's name, logo, sprites or sounds. It is scripted, not
simulated: the ball leaves the paddle on every beat, hits the next brick exactly half a beat later and is back on the
paddle on the next beat. The wall comes down row by row from the bottom, so every path runs through empty space; a hit
brick bursts into pixels that fall, the screen jumps a pixel on kicks, and the score counts 100 a brick.
Drawn at 270 x 480 and shown at four times the size (nearest neighbour), with faint scanlines.
Knobs: palette (arcade, pocket, neon), order (sweep: left to right along a row / zigzag / scatter). Exits 3 under 8 s.
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
from pixel import G

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
LW, LH, UP = 270, 480, 4
COLS, BW, BH = 7, 35, 24                         # bricks: 7 across, 35 x 24 (with a 2 px seam); 34 x 18 until 2026-12-21
WX = (LW - COLS * (BW + 2)) // 2 + 1             # the wall's left edge
WY = 119                                         # its top (everything with words sits inside Instagram's safe area, y 250-1500 px)
PY = 352                                         # the paddle's top
PW, PH, BALL = 40, 6, 6
FADE = 9
PALETTES = {'arcade': dict(bg=(8, 8, 18), frame=(90, 90, 120), text=(240, 240, 250), dim=(120, 120, 150), ball=(255, 255, 255), paddle=(220, 220, 235),
                           rows=[(255, 72, 72), (255, 150, 40), (255, 220, 60), (90, 220, 90), (60, 170, 255), (160, 100, 255), (255, 110, 200)], hidden=(255, 230, 120)),
            'pocket': dict(bg=(15, 56, 15), frame=(48, 98, 48), text=(155, 188, 15), dim=(100, 140, 20), ball=(155, 188, 15), paddle=(139, 172, 15),
                           rows=[(139, 172, 15), (110, 150, 20), (139, 172, 15), (110, 150, 20), (139, 172, 15), (110, 150, 20), (139, 172, 15)], hidden=(155, 188, 15)),
            'neon': dict(bg=(14, 8, 40), frame=(80, 50, 150), text=(240, 230, 255), dim=(150, 120, 210), ball=(255, 255, 255), paddle=(90, 240, 255),
                         rows=[(255, 60, 170), (255, 90, 200), (200, 90, 255), (140, 110, 255), (90, 160, 255), (60, 220, 255), (90, 255, 220)], hidden=(255, 240, 120))}


def text(c, s, x, y, sc, col, align='c'):
    """A line in our 5x7 pixel font; (x, y) is its top-centre (or -left / -right)."""
    s = s.upper(); w = (len(s) * 6 - 1) * sc; x0 = int(x - w / 2) if align == 'c' else int(x - w) if align == 'r' else int(x)
    for j, ch in enumerate(s):
        g = G.get(ch, G[' '])
        for k, v in enumerate(g):
            if v == '#':
                px, py = x0 + (j * 6 + k % 5) * sc, y + (k // 5) * sc
                if 0 <= py < c.shape[0] - sc and 0 <= px < c.shape[1] - sc: c[py:py + sc, px:px + sc] = col
    return w


def fit_title(t):
    t = ''.join(ch for ch in t.upper() if ch in G)
    return t.strip() or 'PLAY'


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0 = t0; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.palette = K.pick('palette', ['arcade', 'arcade', 'neon', 'pocket'], r); self.order = K.pick('order', ['sweep', 'zigzag', 'scatter'], r)
        self.P = PALETTES[self.palette]
        a = audio.load(self.slug, t0, min(t1, t0 + 16.5)); n = a['n']
        spb = a['spb'] * FPS
        while spb < 11: spb *= 2
        while spb > 22: spb /= 2
        self.spb = spb; self.first = float(a['beats'][0][1]) if a['beats'] else 0.0
        beats = int((n - self.first - 1.4 * FPS - FADE) // spb)                  # hits that fit, leaving the end for STAGE CLEAR
        rows = min(6, beats // COLS)
        if rows < 2: print('not rendered: %d beats is too short' % beats); sys.exit(3)
        self.rows = rows; self.N = rows * COLS
        self.t_last = self.first + (self.N - 0.5) * spb                         # the last brick is hit half a beat after the last launch
        self.n = int(min(n, math.ceil(self.first + self.N * spb + 1.4 * FPS + FADE))); self.t1 = t0 + self.n / FPS
        if self.n < 8 * FPS: print('not rendered: too short'); sys.exit(3)
        self.kick = audio.hits(a['kicks'], self.n, 9.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        self.title = fit_title(song.get('title', self.slug)); self.credit = '%s - CLOSE QUARTERS' % self.title
        rr = random.Random(seed * 17 + 3)
        # the order: row by row from the bottom; inside a row as the knob says
        order = []
        for k, row in enumerate(range(rows - 1, -1, -1)):
            cs = list(range(COLS))
            if self.order == 'zigzag' and k % 2: cs = cs[::-1]
            if self.order == 'scatter': rr.shuffle(cs)
            order += [(row, c) for c in cs]
        self.hits = order                                                      # brick hit on launch k
        self.hit_t = [self.first + (k + 0.5) * spb for k in range(self.N)]
        # the paddle sits under each brick when the ball comes back (a little off-centre, so the ball goes up at an angle)
        self.pad_x = [WX + c * (BW + 2) + BW / 2 + rr.uniform(-12, 12) for (_, c) in order] + [LW / 2]
        self.pad_x = [min(LW - 12 - PW / 2, max(12 + PW / 2, x)) for x in self.pad_x]
        self.debris = []
        for k, (row, c) in enumerate(order):                                   # the pixels each brick bursts into
            x0, y0 = self.brick_xy(row, c); col = self.P['rows'][row % len(self.P['rows'])]
            for q in range(14):
                self.debris.append((self.hit_t[k], x0 + rr.uniform(0, BW), y0 + rr.uniform(0, BH), rr.uniform(-1.6, 1.6), rr.uniform(-2.5, -0.5), col))

    def brick_xy(self, row, c):
        return WX + c * (BW + 2), WY + row * (BH + 2)

    # ------------------------------------------------------------ the script
    def launch(self, k):
        return self.first + k * self.spb

    def ball(self, i):
        """Where the ball is (centre) at frame i."""
        if i < self.first:                                                     # waiting on the paddle for the first beat
            return self.pad_x[0], PY - BALL / 2 - 1
        k = int((i - self.first) // self.spb)
        if k >= self.N: return self.pad_x[-1], PY - BALL / 2 - 1
        row, c = self.hits[k]; bx, by = self.brick_xy(row, c)
        top = (bx + BW / 2 + (self.pad_x[k] - (bx + BW / 2)) * 0.35, by + BH + BALL / 2)       # the brick's bottom face
        start = (self.pad_x[k], PY - BALL / 2 - 1); end = (self.pad_x[k + 1], PY - BALL / 2 - 1)
        u = (i - self.launch(k)) / self.spb
        if u < 0.5: s = u / 0.5; a, b = start, top
        else: s = (u - 0.5) / 0.5; a, b = top, end
        return a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s

    def paddle(self, i):
        if i < self.first: return self.pad_x[0]
        k = int((i - self.first) // self.spb)
        if k >= self.N: return self.pad_x[-1]
        u = (i - self.launch(k)) / self.spb
        s = float(np.clip((u - 0.15) / 0.75, 0, 1)); s = s * s * (3 - 2 * s)
        return self.pad_x[k] + (self.pad_x[k + 1] - self.pad_x[k]) * s

    def broken(self, i):
        return sum(1 for t in self.hit_t if t <= i)

    # ------------------------------------------------------------ drawing
    def small(self, i):
        P = self.P; c = np.empty((LH, LW, 3), np.uint8); c[:] = P['bg']
        done = self.broken(i); clear = done >= self.N
        # the frame of the playfield
        c[111:113, 5:LW - 5] = P['frame']; c[111:PY + 20, 5:7] = P['frame']; c[111:PY + 20, LW - 7:LW - 5] = P['frame']
        # HUD
        text(c, 'SCORE', 12, 101, 1, P['dim'], 'l'); text(c, '%06d' % (done * 100), 46, 101, 1, P['text'], 'l')
        text(c, 'STAGE 1', LW - 12, 101, 1, P['dim'], 'r')
        text(c, 'ONE BRICK', LW // 2, 63, 2, P['text']); text(c, 'EVERY BEAT', LW // 2, 80, 2, P['text'])
        # what is behind the wall: the song's title, two lines if it must
        words = self.title.split(); lines = [self.title] if len(self.title) * 12 <= LW - 30 else [' '.join(words[:len(words) // 2]), ' '.join(words[len(words) // 2:])]
        sc = 3 if max(len(l) for l in lines) * 18 <= LW - 30 else 2
        hy = WY + self.rows * (BH + 2) // 2 - len(lines) * (7 * sc + 4) // 2
        for q, l in enumerate(lines): text(c, l, LW // 2, hy + q * (7 * sc + 4), sc, P['hidden'])
        # bricks still standing
        gone = set(self.hits[:done])
        for row in range(self.rows):
            for col in range(COLS):
                if (row, col) in gone: continue
                x0, y0 = self.brick_xy(row, col); colr = np.array(P['rows'][row % len(P['rows'])])
                c[y0:y0 + BH, x0:x0 + BW] = colr
                c[y0:y0 + 2, x0:x0 + BW] = np.minimum(255, colr + 60); c[y0 + BH - 2:y0 + BH, x0:x0 + BW] = (colr * 0.6).astype(np.uint8)
        # a brick just hit: a white flash where it was
        for k in range(max(0, done - 2), done):
            age = i - self.hit_t[k]
            if age < 4:
                x0, y0 = self.brick_xy(*self.hits[k]); c[y0:y0 + BH, x0:x0 + BW] = (255, 255, 255) if age < 2 else P['rows'][self.hits[k][0] % 7]
        # debris
        for (t, x, y, vx, vy, col) in self.debris:
            age = i - t
            if 0 <= age < 40:
                px, py = int(x + vx * age), int(y + vy * age + 0.12 * age * age)
                if 8 < px < LW - 10 and 127 < py < PY + 22: c[py:py + 2, px:px + 2] = col
        # paddle and ball
        px = int(round(self.paddle(i) - PW / 2)); c[PY:PY + PH, px:px + PW] = P['paddle']; c[PY:PY + 1, px:px + PW] = np.minimum(255, np.array(P['paddle']) + 30)
        for q, fade in ((3, 0.25), (2, 0.45), (1, 0.7)):                       # a short trail behind the ball
            tx, ty = self.ball(i - q * 0.7); tx, ty = int(round(tx - BALL / 2)), int(round(ty - BALL / 2))
            if i - q * 0.7 >= self.first:
                c[ty + 1:ty + BALL - 1, tx + 1:tx + BALL - 1] = (np.array(P['bg']) * (1 - fade) + np.array(P['ball']) * fade).astype(np.uint8)
        bx, by = self.ball(i); bx, by = int(round(bx - BALL / 2)), int(round(by - BALL / 2))
        c[by:by + BALL, bx + 1:bx + BALL - 1] = P['ball']; c[by + 1:by + BALL - 1, bx:bx + BALL] = P['ball']
        if clear:
            age = i - self.hit_t[-1]
            if (age // 6) % 2 == 0 or age > 30: text(c, 'STAGE CLEAR', LW // 2, PY - 50, 2, P['text'])
        if self.credit: text(c, self.credit[:40], LW // 2, 360, 1, P['dim'])
        return c

    def raw(self, i):
        c = self.small(i)
        sh = 1 if self.kick[min(i, self.n - 1)] > 0.6 else 0                  # the screen jumps a pixel on a kick
        if sh: c = np.roll(c, 1, axis=0)
        f = cv2.resize(c, (W, H), interpolation=cv2.INTER_NEAREST)
        f[3::UP] = (f[3::UP] * 0.78).astype(np.uint8)                          # scanlines
        return f

    def frame(self, i):
        f = self.raw(i); k = i - (self.n - FADE)
        if k >= 0:
            if not hasattr(self, '_f0'): self._f0 = self.raw(0).astype(np.float32)
            u = (k + 1) / (FADE + 1); f = (f * (1 - u) + self._f0 * u).astype(np.uint8)
        return f

    def render(self, out):
        if '--frames' in sys.argv:
            from PIL import Image
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((540, 960), Image.NEAREST) for f in fs]
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames,', self.N, 'bricks, beat %.1f' % self.spb); return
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
        rec = K.record(); rec['plan'] = dict(caption='one brick every beat', bricks=self.N, seconds=round(self.n / FPS, 2))
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'brick')

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
