#!/usr/bin/env python3
"""Touch: an ordinary first-person phone shot, until the hand touches something and the picture tears open from there.

    python studio/touch_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)

For @glitch.archive.exe, from the scout notes of 2026-12-21: the page's reference (@pixelord.eth, 27M) works because the
glitch has a cause. The first ~1.5 s are plain and a little boring, the song muffled; at the touch, on a downbeat, the
picture is torn outward from the fingertips in rays, block by block, and the song opens up. Then it glitches for a long
time (14 or 18 s) and hard, so it is about the music (Dylan, 2026-12-21): `storm`, where kicks throw the picture, bass
keeps it running, snares tear fresh pieces of the clip in, every bar moves another way and the colour turns further as
it builds. The last 9 frames rebuild frame 0, so it loops. `steady` keeps large areas from strobing. One clip, one touch
a video, each clip once (exit 3 when none is left). Clips: studio/touch/clips.json (Dylan's own; no faces).
"""
import json, os, random, subprocess, sys
import numpy as np, cv2, soundfile as sf
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import used

W, H, FPS = 1080, 1920, 30
MB = 20                                                       # macroblock, px (1080 / 54, 1920 / 96)
BW, BH = W // MB, H // MB
LIB = os.path.join(HERE, 'touch'); SKIP_EXIT = 3
GX, GY = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
BX, BY = np.meshgrid((np.arange(BW) + 0.5) * MB, (np.arange(BH) + 0.5) * MB)
CLEAN = 52                                                    # frames of plain picture before the first touch, about


MODES = ['rays', 'swirl', 'slices', 'drip', 'tunnel', 'shatter']   # how the storm moves; a new one every bar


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
        seen = {} if '--frames' in sys.argv else used.load()                 # a clip is shown once on the page (studio/used.py)
        fresh = [c for c in clips if not used.seen(seen, 'touch:' + c['id'])]
        if not fresh: print('no unseen touch clip left: film more (studio/touch/clips.json)'); sys.exit(SKIP_EXIT)
        self.clip = K.pick('clip', [c['id'] for c in fresh], r); self.A = Clip(next(c for c in clips if c['id'] == self.clip))
        # the song moves, not the picture: the window starts so that a hard downbeat falls on the first touch
        song = json.load(open(os.path.join(song_dir, 'song.json'))); dur = float(sf.info(os.path.join(song_dir, 'master.ogg')).duration)
        t0 = max(0.0, min(t0, dur - 38)); t1 = min(dur - 1, t0 + 36)          # room for the whole storm, whatever stretch nightly booked
        a = audio.load(self.slug, t0, t1); lead = min(CLEAN, self.A.touch - self.A.first)
        downs = [f for b, f in a['beats'] if b % 4 == 0 and lead <= f < min(a['n'] - 21 * FPS, lead + 14 * FPS)] or [lead]
        bass = np.asarray(a['bass'], float); full = np.asarray(a.get('rms', a['bass']), float)
        lift = lambda f: float(bass[int(f):int(f) + 20].mean() - 0.7 * bass[max(0, int(f) - 45):int(f)].mean() + 0.3 * full[int(f):int(f) + 20].mean())
        hit = max(downs, key=lift); self.t0 = t0 + (hit - lead) / FPS
        a = audio.load(self.slug, self.t0, self.t0 + 24)
        beats = [int(round(f)) for _b, f in a['beats'] if f >= 0]; self.kicks = set(int(k) for k in a['kicks'])
        self.bass = np.convolve(a['bass'], np.ones(5) / 5, 'same'); spb = a['spb'] * FPS; self.spb = spb
        self.T1 = lead
        secs = float(K.pick('storm', ['14', '18'], r, weights=[1, 2]))
        downs = [int(round(f)) for b, f in a['beats'] if b % 4 == 0]
        self.n = min([d for d in downs if d > self.T1 + 200] or [a['n'] - 2], key=lambda d: abs(d - self.T1 - secs * FPS))
        self.heal = self.n - 9
        P = audio.project(self.slug, self.t0, self.t0 + 24) or {}         # the song's own hits where it has a project
        fr = lambda role, alt: sorted(set(int(round(t * FPS)) for t, _s in P.get(role, []))) or [int(x) for x in a[alt]]
        self.kk, self.sn = [k for k in fr('kick', 'kicks') if k < a['n']], [k for k in fr('snare', 'snares') if k < a['n']]
        live = lambda xs: sum(self.T1 <= k < self.n for k in xs); bars = max(1, (self.n - self.T1) / (4 * spb))
        if live(self.kk) < 2 * bars:                                      # few kicks heard (evil close quarters: 3 in 18 s): every drum hit throws it
            hits = sorted(set(self.kk) | set(int(x) for x in a['onsets']) | set(fr('drums', 'onsets')))
            self.kk = [h for q, h in enumerate(hits) if h < a['n'] and (q == 0 or h - hits[q - 1] >= 4)]
        if live(self.kk) < 2 * bars: self.kk = sorted(set(self.kk) | {b for b in beats if b < a['n'] and all(abs(b - h) >= 4 for h in self.kk)})   # still too few: the beat itself
        self.ek, self.es = audio.hits(self.kk, a['n'], 7.0), audio.hits(self.sn, a['n'], 7.0)
        self.loud = np.convolve(np.maximum(a['drums'], np.maximum(a['bass'], np.maximum(a['vocals'], a['other']))), np.ones(7) / 7, 'same')
        self.bars = [d for d in downs if d >= self.T1]; self.half = [int(round(f)) for b, f in a['beats'] if b % 2 == 0 and f >= self.T1]
        order = MODES[:]; r.shuffle(order); self.modes = ['rays'] + [m for m in order if m != 'rays'] + order
        self.g = np.random.default_rng(seed + 9); self.dir = 1; self.j = self.A.touch; self.hue = 0.0
        c = self.A.c.get('storm') or (self.A.c['touch'] - 1, self.A.c['to']); self.span = int(c[0] * FPS), min(self.A.last, int(c[1] * FPS))
        g = np.random.default_rng(seed); v = np.interp(np.linspace(0, 1, 720), np.linspace(0, 1, 48), np.r_[g.random(47), 0])
        v[-15:] = np.linspace(v[-16], v[0], 15); self.ray = 0.35 + 1.3 * v ** 1.6
        self.jag = np.random.default_rng(seed + 2).random((BH, BW)); self.order = cv2.GaussianBlur(np.random.default_rng(seed + 3).random((BH, BW)), (0, 0), 1.2)
        self.order = np.argsort(np.argsort(self.order.ravel())).reshape(BH, BW) / (BW * BH)
        self.acc = None
        self.credit = '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        sans = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
        self.f_credit = ImageFont.truetype(sans, 30) if os.path.exists(sans) else ImageFont.load_default()

    def tear(self, i):
        """The first half second: the picture is torn outward from the fingertips, k frames after the touch."""
        clip = self.A; k = i - self.T1; j = clip.touch + k; cur = clip.f[j].astype(np.float32)
        if k == 0:
            self.P = np.array(clip.c['at'], float) * (W, H); self.acc = cur.copy(); self.pulse = 1.0
        fl = clip.flow(j)
        px, py = int(np.clip(self.P[0] / MB, 1, BW - 2)), int(np.clip(self.P[1] / MB, 1, BH - 2))
        self.P = np.clip(self.P + np.median(fl[py - 1:py + 2, px - 1:px + 2].reshape(-1, 2), axis=0), (60, 60), (W - 60, H - 60))   # the wound follows the thing touched
        dx, dy = BX - self.P[0], BY - self.P[1]; rad = np.hypot(dx, dy) + 1e-3
        ray = self.ray[((np.arctan2(dy, dx) / (2 * np.pi) + 0.5) * 719).astype(int)]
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
        mask = cv2.resize(inside.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)[..., None] > 0
        self.acc = np.where(mask, moved, cur)
        return self.acc

    def patch(self, a, b, x):
        """b arriving through a in blocks, x from 0 to 1 (the key frame coming back)."""
        m = cv2.resize((self.order < x).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)[..., None] > 0
        return np.where(m, b, a)

    def picture(self, i):
        A = self.A
        if i < self.T1: return A.f[A.touch - self.T1 + i].astype(np.float32)
        out = self.tear(i) if i < self.T1 + 14 else self.storm(i)
        return self.home(out, i) if i >= self.heal else out

    def step(self):
        """The clip runs to its end and back for as long as the storm lasts: (frame, the motion into it)."""
        A = self.A; lo, hi = self.span
        if self.j + self.dir > hi or self.j + self.dir < lo: self.dir = -self.dir
        was, self.j = self.j, self.j + self.dir
        return self.j, was, A.flow(self.j) if self.dir > 0 else -A.flow(was)

    def field(self, mode, i, k):
        """One frame of the storm's own movement, a vector a block, about 1 px long before the music scales it."""
        cx, cy = self.P; dx, dy = BX - cx, BY - cy; rad = np.hypot(dx, dy) + 1; ux, uy = dx / rad, dy / rad
        if i in self.kk or not hasattr(self, 'rnd'):                         # each kick throws new dice
            g = self.g; v = np.interp(np.linspace(0, 1, 720), np.linspace(0, 1, 40), g.random(40)); v[-20:] = np.linspace(v[-21], v[0], 20)
            rows = np.repeat(g.normal(0, 1, BH), g.integers(1, 9, BH))[:BH]; cols = np.repeat(g.random(BW) ** 2, g.integers(1, 5, BW))[:BW]
            pts = g.random((26, 2)) * (W, H); cell = np.argmin((BX[..., None] - pts[:, 0]) ** 2 + (BY[..., None] - pts[:, 1]) ** 2, -1)
            ang = g.random(26) * 2 * np.pi; self.rnd = dict(ray=v, rows=rows, cols=cols, cell=np.dstack([np.cos(ang)[cell], np.sin(ang)[cell]]),
                                                            sg=g.choice([-1, 1]), ph=g.random() * 6)
        q = self.rnd
        if mode == 'rays': a = 0.3 + 1.4 * q['ray'][((np.arctan2(dy, dx) / (2 * np.pi) + .5) * 719).astype(int)] ** 1.5; return np.dstack([ux * a, uy * a])
        if mode == 'swirl': a = q['sg'] * (0.4 + np.sin(rad / 190 - k / 7)); return np.dstack([-uy * a + .35 * ux, ux * a + .35 * uy]) * 1.1
        if mode == 'slices': return np.dstack([np.repeat(q['rows'][:, None], BW, 1), 0 * BX]) * 1.2
        if mode == 'drip': return np.dstack([0.25 * np.sin(BY / 130 + q['ph']), np.repeat(q['cols'][None], BH, 0) * 2.2 * q['sg']])
        if mode == 'tunnel': a = rad / 700; return np.dstack([ux * a - uy * a * .6 * q['sg'], uy * a + ux * a * .6 * q['sg']]) * 1.2
        return q['cell'] * 1.0                                               # shatter: every shard its own way

    def storm(self, i):
        """The song takes over: nothing ever settles. The clip is only a source of motion and colour now; what moves the
        picture is the kick (throws it), the bass (keeps it running) and the snare (tears fresh pieces of the clip in)."""
        k = i - self.T1; A = self.A; e = min(1.0, float(self.loud[i])); rise = min(1.0, k / (0.8 * (self.n - self.T1)))
        if k == 14: self.j = A.touch + 13
        j, was, fl = self.step(); cur = A.f[j].astype(np.float32); bar = sum(1 for d in self.bars if d <= i) - 1
        px, py = int(np.clip(self.P[0] / MB, 1, BW - 2)), int(np.clip(self.P[1] / MB, 1, BH - 2)); want = np.array([W * (.5 + .3 * np.sin(k / 41)), H * (.46 + .22 * np.sin(k / 57 + 1))])
        self.P = self.P + 0.05 * (want - self.P)                             # the eye of it wanders over the middle of the screen
        mode = self.modes[max(0, bar) % len(self.modes)]; amp = 5 + 9 * float(self.bass[i]) + (46 + 34 * rise) * float(self.ek[i]) + 22 * float(self.es[i]) * (mode in ('slices', 'shatter'))
        v = self.field(mode, i, k) * amp * (0.5 + 0.5 * e) + fl * (1.0 + 1.2 * e)
        if rise > 0.55 and self.ek[i] > .3: v = v + self.field(self.modes[(bar + 2) % len(self.modes)], i, k) * amp * .5     # late on, two at once
        v = np.round(np.clip(v, -170, 170) / 2) * 2
        res = cur - push(A.f[was].astype(np.float32), fl); self.acc = np.clip(push(self.acc, v) + 0.9 * res, 0, 255)
        new = 0.0                                                            # fresh pieces of the clip, or the storm turns to mud
        if i in self.sn: new = 0.24 + 0.12 * rise
        if i in self.half: new = max(new, 0.30)
        if i in self.bars: new = 0.46
        if new:
            n = cv2.GaussianBlur(self.g.random((BH, BW)), (0, 0), float(self.g.choice([1.0, 2.5, 4.5]))); hit = n > np.quantile(n, 1 - new)
            src = A.f[int(self.g.integers(*self.span))].astype(np.float32) if self.g.random() < .5 else cur
            if self.g.random() < .5: src = src[:, ::-1]
            self.tint = float(self.g.uniform(-1, 1)) * (0.4 + 1.5 * rise)
            src = self.turn(src, self.tint, 1.25)
            self.acc = np.where(cv2.resize(hit.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)[..., None] > 0, src, self.acc)
        if k % 3 == 0:                                                       # keep the range open: repeated moves average a picture to grey
            lo, hi = np.percentile(self.acc[::16, ::16].mean(-1), (3, 97)); t = np.clip((self.acc - lo) * (225 / max(60, hi - lo)) + 12, 0, 255); self.acc = self.acc * .88 + t * .12
        if i in self.half: self.hue += float(self.g.uniform(.35, .9)) * rise * 1.6
        out = self.turn(self.acc, self.hue, 1.25 + .35 * rise, push_c=v * (0.8 + 1.6 * rise))
        z = 0.035 * float(self.ek[i]) * (.5 + e)                              # the whole screen kicks
        if z > .004: out = cv2.warpAffine(out, np.float32([[1 + z, 0, -z * W / 2], [0, 1 + z, -z * H / 2]]), (W, H), borderMode=cv2.BORDER_REFLECT)
        return self.steady(self.steady(out, 0), 1)                          # twice: one pass left 43% of a busy drum part flickering (limit 25%)

    def steady(self, out, p):
        """No strobing (photosensitive viewers): how bright each area is may only drift, however hard the picture moves.
        Detail and colour stay; the area's brightness follows at most 5 levels a frame."""
        L = cv2.resize(out, (27, 48), interpolation=cv2.INTER_AREA).mean(-1)
        lum = self.__dict__.setdefault('lum', {}); lum[p] = L if p not in lum else lum[p] + np.clip(0.25 * (L - lum[p]), -5, 5)
        g = np.clip((lum[p] + 10) / (L + 10), 0.35, 2.6)
        return np.clip(out * cv2.resize(g.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)[..., None], 0, 255)

    @staticmethod
    def turn(img, angle, sat, push_c=None):
        """Turn the colours by `angle` (radians on the chroma plane), more colour by `sat`, and drag the colour off the picture by push_c."""
        y = cv2.cvtColor(np.clip(img, 0, 255).astype(np.uint8), cv2.COLOR_BGR2YCrCb).astype(np.float32)
        c = (push(y, push_c) if push_c is not None else y)[..., 1:] - 128; ca, sa = np.cos(angle) * sat, np.sin(angle) * sat
        y[..., 1] = 128 + c[..., 0] * ca - c[..., 1] * sa; y[..., 2] = 128 + c[..., 0] * sa + c[..., 1] * ca
        return cv2.cvtColor(np.clip(y, 0, 255).astype(np.uint8), cv2.COLOR_YCrCb2BGR).astype(np.float32)

    def home(self, out, i):
        """Back to frame 0, in blocks, for the loop."""
        return self.patch(out, self.A.f[self.A.touch - self.T1].astype(np.float32), ((i - self.heal + 1) / (self.n - self.heal)) ** 1.5)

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
            sheet.save(out); print('sheet', out, dict(T1=self.T1, n=self.n, t0=round(self.t0, 2)), K.record()['knobs']); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                              '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', '19', '-maxrate', '14M',   # not nightly's cap: this much detail turns to blocks at 6M
                              '-bufsize', '28M', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close()
        if p.wait(): sys.exit('ffmpeg failed')
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t0 + self.n / FPS, aud)
        # muffled while the picture is plain, open from the touch
        plain = 'between(t,0,%.3f)' % (self.T1 / FPS)
        af = ("[1:a]asplit[d][w];[w]lowpass=f=420,lowpass=f=420,volume='0.85*(%s)':eval=frame[lo];[d]volume='1-(%s)':eval=frame[hi];[lo][hi]amix=inputs=2:normalize=0[a]" % (plain, plain))
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-filter_complex', af, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k',
                            '-t', '%.3f' % (self.n / FPS), '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        json.dump(dict(K.record(), footage=['touch:' + self.clip], own_credit=True, plan=dict(t0=round(self.t0, 3), t1=round(self.t0 + self.n / FPS, 3))), open(out[:-4] + '.json', 'w'))
        print('done', out, dict(T1=self.T1, n=self.n), K.record()['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW', '20,40').split(',')
    Video(sys.argv[1], int(sys.argv[2]), float(w[0]), float(w[1])).render(sys.argv[3])
