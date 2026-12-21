#!/usr/bin/env python3
"""Touch: an ordinary first-person phone shot, until the hand touches something and the picture tears open from there.

    python studio/touch_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)

For @glitch.archive.exe, from the scout notes of 2026-12-21: the page's reference (@pixelord.eth, 27M) works because the
glitch has a cause. The first 1.5 s are plain and a little boring; at the touch, on a downbeat, the picture is torn
outward from the fingertips in rays, block by block, and from then on the clip arrives only as motion dragging the
broken picture (real P-frame arithmetic, as glitch_video's mode `full`). A clean second place, another touch, and this
tear opens onto the first melt. The last beat heals back into frame 0, so it loops. The song is muffled while the
picture is plain and opens up on each touch. Clips: studio/touch/clips.json (Dylan's own; no faces).
"""
import json, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K

W, H, FPS = 1080, 1920, 30
MB = 20                                                       # macroblock, px (1080 / 54, 1920 / 96)
BW, BH = W // MB, H // MB
LIB = os.environ.get('CQ_TOUCH_DIR') or os.path.join(HERE, 'touch', 'cache')
GX, GY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
BX, BY = np.meshgrid((np.arange(BW) + 0.5) * MB, (np.arange(BH) + 0.5) * MB)
CLEAN = 52                                                    # frames of plain picture before the first touch, about


def push(img, fl):
    """Move the picture by one vector a block. Nearest neighbour: pixels move whole, edges stay hard."""
    f = cv2.resize(fl.astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
    return cv2.remap(img, GX - f[..., 0], GY - f[..., 1], cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT)


class Clip:
    def __init__(self, c):
        self.c = c; cap = cv2.VideoCapture(os.path.join(LIB, c['asset'])); self.f = []
        while True:
            ok, f = cap.read()
            if not ok: break
            self.f.append(f if f.shape[:2] == (H, W) else cv2.resize(f, (W, H), interpolation=cv2.INTER_AREA))
        cap.release()
        if not self.f: sys.exit('no such clip: ' + c['asset'])
        self.first, self.touch = int(c['from'] * FPS), int(round(c['touch'] * FPS)); self.last = min(len(self.f) - 1, int(c['to'] * FPS))
        self.dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); self.g = {}

    def grey(self, j):
        if j not in self.g: self.g[j] = cv2.cvtColor(cv2.resize(self.f[j], (W // 4, H // 4), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        return self.g[j]

    def flow(self, j):
        """Motion into frame j, one vector a block, in pixels."""
        f = self.dis.calc(self.grey(max(0, j - 1)), self.grey(j), None)
        return cv2.resize(f, (BW, BH), interpolation=cv2.INTER_AREA) * 4.0


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); r = random.Random(seed)
        clips = json.load(open(os.path.join(HERE, 'touch', 'clips.json')))['clips']
        ids = [c['id'] for c in clips]
        a_id = K.pick('first', ids, r); b_id = r.choice([i for i in ids if i != a_id]); K.CHOSEN['second'] = b_id
        self.A, self.B = (Clip(next(c for c in clips if c['id'] == i)) for i in (a_id, b_id))
        # the song moves, not the picture: the window starts so that a hard downbeat falls on the first touch
        a = audio.load(self.slug, t0, t1); lead = min(CLEAN, self.A.touch - self.A.first)
        downs = [f for b, f in a['beats'] if b % 4 == 0 and lead <= f < min(a['n'] - 330, lead + 10 * FPS)] or [lead]
        bass = np.asarray(a['bass'], float); full = np.asarray(a.get('rms', a['bass']), float)
        lift = lambda f: float(bass[int(f):int(f) + 20].mean() - 0.7 * bass[max(0, int(f) - 45):int(f)].mean() + 0.3 * full[int(f):int(f) + 20].mean())
        hit = max(downs, key=lift); self.t0 = t0 + (hit - lead) / FPS
        a = audio.load(self.slug, self.t0, self.t0 + 16)
        beats = [int(round(f)) for _b, f in a['beats'] if f >= 0]; self.kicks = set(int(k) for k in a['kicks'])
        self.bass = np.convolve(a['bass'], np.ones(5) / 5, 'same'); spb = a['spb'] * FPS; self.spb = spb
        near = lambda x: min(beats, key=lambda b: abs(b - x))
        self.T1 = lead; self.cut = near(self.T1 + min(self.A.last - self.A.touch, 68))
        while self.cut - self.T1 > self.A.last - self.A.touch: self.cut = max(b for b in beats if b < self.cut)
        room = self.B.touch - self.B.first
        self.T2 = max([b for b in beats if 40 <= b - self.cut <= min(room, 78)] or [self.cut + min(60, room)])
        self.heal = near(self.T2 + min(self.B.last - self.B.touch, 125) - spb)
        self.n = max(b for b in beats + [int(self.heal + spb)] if b <= self.heal + 1.3 * spb)
        self.ray = {}
        for nm, s in (('A', seed), ('B', seed + 1)):               # each tear has its own rays
            g = np.random.default_rng(s); x = np.linspace(0, 1, 721)[:720]
            v = np.interp(x, np.linspace(0, 1, 48), np.r_[g.random(47), 0]); v[-15:] = np.linspace(v[-16], v[0], 15)
            self.ray[nm] = 0.35 + 1.3 * v ** 1.6
        self.jag = np.random.default_rng(seed + 2).random((BH, BW)); self.order = cv2.GaussianBlur(np.random.default_rng(seed + 3).random((BH, BW)), (0, 0), 1.2)
        self.order = np.argsort(np.argsort(self.order.ravel())).reshape(BH, BW) / (BW * BH)
        self.acc = None; self.under = None
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        sans = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
        self.f_credit = ImageFont.truetype(sans, 30) if os.path.exists(sans) else ImageFont.load_default()

    def tear(self, i, clip, T, name):
        """One frame of the broken picture: k frames after the touch at T."""
        k = i - T; j = clip.touch + k; cur = clip.f[j].astype(np.float32)
        if k == 0:
            self.P = np.array(clip.c['at'], float) * (W, H); self.acc = cur.copy(); self.pulse = 1.0
        fl = clip.flow(j)
        px, py = int(np.clip(self.P[0] / MB, 1, BW - 2)), int(np.clip(self.P[1] / MB, 1, BH - 2))
        self.P = np.clip(self.P + np.median(fl[py - 1:py + 2, px - 1:px + 2].reshape(-1, 2), axis=0), (60, 60), (W - 60, H - 60))   # the wound follows the thing touched
        dx, dy = BX - self.P[0], BY - self.P[1]; rad = np.hypot(dx, dy) + 1e-3
        ray = self.ray[name][((np.arctan2(dy, dx) / (2 * np.pi) + 0.5) * 719).astype(int)]
        front = 150 + 85 * k + 2.0 * k * k                                    # how far the tear has got, px
        inside = rad < front * (0.45 + 0.75 * ray) * (0.85 + 0.3 * self.jag)
        if i in self.kicks and k > 8: self.pulse = max(self.pulse, 0.62)
        speed = (125 if k < 9 else 60) * self.pulse * ray * np.exp(-rad / 1300) * np.minimum(1, rad / 60); self.pulse *= 0.89
        m = float(np.median(np.hypot(fl[..., 0], fl[..., 1])))
        gain = min(2.6, max(1.0 + 0.7 * float(self.bass[min(i, len(self.bass) - 1)]), 2.2 / max(m, 0.2)))
        v = fl * gain + np.dstack([dx / rad * speed, dy / rad * speed])
        v = np.round(np.clip(v, -150, 150) / 2) * 2                            # a codec stores coarse vectors
        moved = push(self.acc, v)
        if k > 6:                                                            # what the motion did not predict: the hand stays readable
            res = cur - push(clip.f[j - 1].astype(np.float32), fl)
            moved = np.clip(moved + 0.75 * res, 0, 255)
            err = cv2.resize(np.abs(res).mean(-1), (BW, BH), interpolation=cv2.INTER_AREA)
            whole = (err > max(34.0, float(np.percentile(err, 97)))) & (self.jag < 0.6)       # intra blocks
            moved = np.where(cv2.resize(whole.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)[..., None] > 0, cur, moved)
        if self.under is not None and k < 40:                                # the second tear opens onto the first melt
            hole = rad < (front - 200) * (0.10 + 0.34 * ray) * (0.7 + 0.6 * self.jag)
            self.under = push(self.under, v * 0.5)
            moved = np.where(cv2.resize(hole.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)[..., None] > 0, self.under, moved)
        mask = cv2.resize(inside.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)[..., None] > 0
        self.acc = np.where(mask, moved, cur)
        out = self.acc
        c = min(1.0, max(0.0, (k - 14) / 70))                                # errors pile up as colour, more and more
        if c > 0:
            ycc = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2YCrCb).astype(np.float32)
            sh = push(ycc, v * (1.0 + 2.5 * c)); ycc[..., 1:] = 128 + (sh[..., 1:] - 128) * (1 + 0.75 * c)
            out = cv2.cvtColor(np.clip(ycc, 0, 255).astype(np.uint8), cv2.COLOR_YCrCb2BGR).astype(np.float32)
            self.shown = out
            out = np.where(mask, out, cur)
        return out

    def patch(self, a, b, x):
        """b arriving through a in blocks, x from 0 to 1 (the key frame coming back)."""
        m = cv2.resize((self.order < x).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)[..., None] > 0
        return np.where(m, b, a)

    def picture(self, i):
        A, B = self.A, self.B
        if i < self.T1: return A.f[A.touch - self.T1 + i].astype(np.float32)
        if i < self.cut: return self.tear(i, A, self.T1, 'A')
        if i < self.T2:
            cur = B.f[B.touch - self.T2 + i].astype(np.float32); k = i - self.cut
            if k == 0: self.under = self.shown.copy(); self.old = self.shown.copy()
            if k < 7:                                                        # the second place lands in blocks over 7 frames
                self.old = push(self.old, B.flow(B.touch - self.T2 + i) * 2); return self.patch(self.old, cur, (k + 1) / 7)
            return cur
        out = self.tear(i, B, self.T2, 'B')
        if i >= self.heal:                                                   # back to frame 0, in blocks, for the loop
            out = self.patch(out, A.f[A.touch - self.T1].astype(np.float32), ((i - self.heal + 1) / (self.n - self.heal)) ** 1.5)
        return out

    def frame(self, i):
        img = Image.fromarray(cv2.cvtColor(np.clip(self.picture(i), 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(img)
        d.text((96, H - 444), self.credit, font=self.f_credit, fill=(240, 240, 240), anchor='ls', stroke_width=3, stroke_fill=(0, 0, 0))
        return img

    def render(self, out):
        if '--frames' in sys.argv:
            v = sys.argv[sys.argv.index('--frames') + 1]
            want = list(range(0, self.n, max(1, self.n // 24))) if v == 'auto' else [int(x) for x in v.split(',')]
            ims = []
            for i in range(max(want) + 1):
                f = self.frame(i)
                if i in want: ims.append(f.resize((270, 480)))
            cols = min(8, len(ims)); sheet = Image.new('RGB', (270 * cols, 480 * -(-len(ims) // cols)))
            for j, im in enumerate(ims): sheet.paste(im, (270 * (j % cols), 480 * (j // cols)))
            sheet.save(out); print('sheet', out, dict(T1=self.T1, cut=self.cut, T2=self.T2, heal=self.heal, n=self.n, t0=round(self.t0, 2)), K.record()['knobs']); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                              '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'), '-maxrate', os.environ.get('CQ_MAXRATE', '14M'),
                              '-bufsize', os.environ.get('CQ_BUFSIZE', '28M'), '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close()
        if p.wait(): sys.exit('ffmpeg failed')
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t0 + self.n / FPS, aud)
        # muffled while the picture is plain, open from each touch
        plain = 'between(t,0,%.3f)+between(t,%.3f,%.3f)' % (self.T1 / FPS, self.cut / FPS, self.T2 / FPS)
        af = ("[1:a]asplit[d][w];[w]lowpass=f=420,lowpass=f=420,volume='0.85*(%s)':eval=frame[lo];[d]volume='1-(%s)':eval=frame[hi];[lo][hi]amix=inputs=2:normalize=0[a]" % (plain, plain))
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-filter_complex', af, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k',
                            '-t', '%.3f' % (self.n / FPS), '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        K.save(out) if hasattr(K, 'save') else None
        print('done', out, dict(T1=self.T1, cut=self.cut, T2=self.T2, n=self.n))


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW', '20,40').split(',')
    Video(sys.argv[1], int(sys.argv[2]), float(w[0]), float(w[1])).render(sys.argv[3])
