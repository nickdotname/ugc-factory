#!/usr/bin/env python3
"""zoom.into.art, style `flight`: a famous painting cut into planes, and a camera that flies in along one unbroken path,
led by a small bird that takes off on frame 0.

    python studio/flight_video.py SONG_DIR SEED OUT.mp4           (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/flight_video.py SONG_DIR SEED SHEET.png --frames 0,90,200     (a contact sheet)

Why (review 2026-12-21, /docs/brain/styles.md): the page's reference moves THROUGH a painting; ours panned over a flat
scan. The work's own file (studio/flight/<key>.json) names its planes from far to near. A plane is a flat surface in
space, written as 1/depth = a + b*u + c*v over the picture (u, v from the middle, in picture widths): b = c = 0 stands
up like a card, c > 0 lies down like the ground. Moving the camera by t moves a plane's picture by the homography
H = I - t n^T (n = (b, c, a)), exact perspective, so at t = 0 every plane falls back on the painting and frame 0 is
the painting itself, untouched. Behind each plane the picture is filled in from around the gap (fill()), which only
shows for the moment something in front slides off it.

The path is a list of keys (seconds, position, where it looks, how much of the picture's width is seen), joined by a
monotone cubic so the camera never stops or cuts; the last key is the first, so it loops. The bird flies its own path
in the same space, ahead of the camera, and lands back where it began. No words but the work's name and the song's."""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import art

W, H, FPS = 1080, 1920, 30
WORKS = ['hunters']
DIR = os.path.join(HERE, 'flight')


def spec(key):
    with open(os.path.join(DIR, key + '.json'), encoding='utf-8') as f: return json.load(f)


def path_of(key): return os.path.join(art.CACHE, 'flight_%s.jpg' % key)


def ready(key):
    """The painting's file, from the art-library release if it is not here yet; None when the library has no such work."""
    p = path_of(key)
    if not os.path.exists(p):
        os.makedirs(art.CACHE, exist_ok=True)
        subprocess.run(['gh', 'release', 'download', art.RELEASE, '-R', art.REPO, '-p', os.path.basename(p), '-D', art.CACHE, '--skip-existing'], capture_output=True)
    return p if os.path.exists(p) else None


def fill(img, hole, strokes=True):
    """The picture with `hole` painted over from beside it. Two things are mixed: the colours around the gap, closed in by
    a pyramid (each level takes what it lacks from the coarser one), and the painting's own brushwork mirrored into the
    gap from its left, right and top edges, the nearer edge counting more, so a wide gap reads as more of the same
    snow and scrub and not as fog."""
    a = (~hole).astype(np.float32); lv = [(img.astype(np.float32) * a[..., None], a)]
    while min(lv[-1][1].shape) > 4: lv.append((cv2.pyrDown(lv[-1][0]), cv2.pyrDown(lv[-1][1])))
    out = lv[-1][0] / np.maximum(lv[-1][1], 1e-4)[..., None]
    for c, w in reversed(lv[:-1]):
        up = cv2.resize(out, (w.shape[1], w.shape[0]), interpolation=cv2.INTER_LINEAR); k = np.clip(w, 0, 1)[..., None]
        out = c / np.maximum(w, 1e-4)[..., None] * k + up * (1 - k)
    h, w = hole.shape; yy, xx = np.nonzero(hole); f = img.astype(np.float32)
    if not len(yy): return img
    if not strokes: f[yy, xx] = out[yy, xx]; return np.clip(f, 0, 255).astype(np.uint8)      # open sky: the colours alone
    def last(m, axis):                                               # the nearest painted pixel before each one, along an axis
        v = np.arange(h)[:, None] if axis == 0 else np.arange(w)[None]; return np.maximum.accumulate(np.where(m, -1, v), axis)
    right = last(hole[:, ::-1], 1)[:, ::-1]; right = np.where(right < 0, -1, w - 1 - right)
    tot = np.zeros(len(yy), np.float32); mix = np.zeros((len(yy), 3), np.float32)
    for axis, E in ((1, last(hole, 1)), (1, right), (0, last(hole, 0))):
        e = E[yy, xx]; p, top = (yy, h) if axis == 0 else (xx, w); m = 2 * e - p; ok = (e >= 0) & (m >= 0) & (m < top); m = np.clip(m, 0, top - 1)
        sy, sx = (m, xx) if axis == 0 else (yy, m); ok &= ~hole[sy, sx]; q = np.where(ok, 1.0 / (np.abs(p - e) + 1.0) ** 3, 0).astype(np.float32); mix += f[sy, sx] * q[:, None]; tot += q
    o = f.copy(); base = out[yy, xx]; o[yy, xx] = np.where(tot[:, None] > 0, .9 * mix / np.maximum(tot, 1e-20)[:, None] + .1 * base, base)
    return np.clip(o, 0, 255).astype(np.uint8)


def smooth_path(keys, t):
    """Every number of the keys at time t: a monotone cubic (Fritsch and Carlson), so nothing overshoots or stops."""
    T = np.array([k[0] for k in keys], float); V = np.array([k[1:] for k in keys], float); h = np.diff(T); d = np.diff(V, axis=0) / h[:, None]
    m = np.zeros_like(V)
    for i in range(1, len(T) - 1):
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; same = d[i - 1] * d[i] > 0
        with np.errstate(divide='ignore', invalid='ignore'): hm = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
        m[i] = np.where(same, hm, 0)
    i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(h) - 1)); s = np.clip((t - T[i]) / h[i], 0, 1); a = h[i]
    return (2 * s**3 - 3 * s**2 + 1) * V[i] + (s**3 - 2 * s**2 + s) * a * m[i] + (-2 * s**3 + 3 * s**2) * V[i + 1] + (s**3 - s**2) * a * m[i + 1]


class Scene:
    """The painting as planes, seen from a camera."""
    def __init__(self, key, small=1.0):
        s = self.s = spec(key); p = ready(key)
        if not p: print('skip: the art library has no %s yet: run the art workflow' % key, flush=True); sys.exit(3)
        img = cv2.imread(p, cv2.IMREAD_COLOR)
        if small < 1: img = cv2.resize(img, None, fx=small, fy=small, interpolation=cv2.INTER_AREA)
        self.w = img.shape[1]; self.hw = img.shape[0] / self.w; self.pyr = [img]
        while self.pyr[-1].shape[1] > 1100: self.pyr.append(cv2.pyrDown(self.pyr[-1]))
        fw = 3000; fh = int(round(fw * self.hw)); base = cv2.resize(img, (fw, fh), interpolation=cv2.INTER_AREA); front = np.zeros((fh, fw), np.uint8)
        if s.get('sprite'):                                          # the bird is lifted out of the picture, and the sky closed behind it
            b = cv2.imread(os.path.join(DIR, s['sprite']), cv2.IMREAD_GRAYSCALE); ys, xs = np.where(b > 20); y0, y1, x0, x1 = ys.min() - 6, ys.max() + 7, xs.min() - 6, xs.max() + 7; k = self.w / b.shape[1]
            cut = img[int(y0 * k):int(y1 * k), int(x0 * k):int(x1 * k)]; al = cv2.resize(b[y0:y1, x0:x1], (cut.shape[1], cut.shape[0]), interpolation=cv2.INTER_CUBIC)
            self.sprite = np.dstack([cut, al]); self.sprite_k = 1 / self.w; self.sprite_c = ((x0 + x1) / 2 / b.shape[1] - .5, ((y0 + y1) / 2 - b.shape[0] / 2) / b.shape[1]); front = cv2.dilate(cv2.resize(b, (fw, fh)), np.ones((13, 13), np.uint8))
        masks = []
        for L in s['layers']:
            m = cv2.imread(os.path.join(DIR, L['mask']), cv2.IMREAD_GRAYSCALE) if L.get('mask') else np.full((8, 8), 255, np.uint8)
            masks.append(m)
        self.layers = []                                            # far to near: plane, where it is, where its own paint shows, the picture filled in behind what is in front
        for j in reversed(range(len(masks))):
            m = cv2.resize(masks[j], (fw, fh), interpolation=cv2.INTER_LINEAR); hole = cv2.dilate(front, np.ones((9, 9) if j else (19, 19), np.uint8)) > 40
            ext = np.full_like(m, 255) if j == 0 else m
            need = hole | (cv2.dilate(m, np.ones((5, 5), np.uint8)) < 128) if j else hole
            self.layers.append(dict(name=s['layers'][j]['name'], n=np.array([s['layers'][j]['plane'][1], s['layers'][j]['plane'][2], s['layers'][j]['plane'][0]], float),
                                    ext=ext, own=np.where(hole, 0, 255).astype(np.uint8), fill=fill(base, need, j > 0)))
            front = np.maximum(front, m)
        self.layers.reverse()

    def M(self, t, look, width, n, src_w):
        """From a point of a source picture src_w wide to the screen."""
        k = W / width; K_ = np.array([[k, 0, W / 2 - k * look[0]], [0, k, H / 2 - k * look[1]], [0, 0, 1.0]])
        A = np.array([[1 / src_w, 0, -.5 + .5 / src_w], [0, 1 / src_w, -.5 * self.hw + .5 / src_w], [0, 0, 1.0]])
        return K_ @ (np.eye(3) - np.outer(t, n)) @ A

    def draw(self, t, look, width, between=None):
        out = None; k = W / width
        for j, L in enumerate(self.layers):
            n = L['n']; w = 1 - t[2] * (n[2] + n[0] * look[0] + n[1] * look[1]); lies = abs(n[1]) > .1; near = float(np.clip((w - .10) / .16, 0, 1)) if j and not lies else 1.0     # a card the camera is passing through thins out
            if near > 0:
                zoom = k / max(w, .12); lv = 0                       # screen px per picture width, against each level's own px per width
                while lv + 1 < len(self.pyr) and self.pyr[lv + 1].shape[1] >= zoom * .95: lv += 1
                P = self.pyr[lv]; f = cv2.INTER_CUBIC if zoom > P.shape[1] else cv2.INTER_LINEAR
                q = lambda im, fl=cv2.INTER_LINEAR, b=0, mode=cv2.BORDER_CONSTANT: cv2.warpPerspective(im, self.M(t, look, width, n, im.shape[1]), (W, H), flags=fl, borderMode=mode, borderValue=b)
                own = q(L['own']).astype(np.float32)[..., None] / 255; back = q(L['fill'], mode=cv2.BORDER_REPLICATE).astype(np.float32); sharp = q(P, f, mode=cv2.BORDER_REPLICATE).astype(np.float32)
                col = back * (1 - own) + sharp * own
                if j == 0: out = col
                else:
                    if lies:                                         # ground runs under the camera: only what is still ahead of it is there
                        G = np.linalg.inv(np.array([[k, 0, W / 2 - k * look[0]], [0, k, H / 2 - k * look[1]], [0, 0, 1.0]]) @ (np.eye(3) - np.outer(t, n)))
                        ahead = G[2, 0] * np.arange(W)[None] + G[2, 1] * np.arange(H)[:, None] + G[2, 2]; near = np.clip((40 - ahead) / 15, 0, 1) * (ahead > 0); near = near[..., None].astype(np.float32)
                    a = q(L['ext']).astype(np.float32)[..., None] / 255 * near; out = out * (1 - a) + col * a
            if between: out = between(j, out)
        return out

    def place(self, p, t, look, width):
        """Where a point (u, v at the picture, its 1/depth) is on screen, and how much larger than at t = 0."""
        u, v, q = p; X = np.array([u, v, 1.0]) - np.array(t) * q; k = W / width
        return W / 2 + k * (X[0] / X[2] - look[0]), H / 2 + k * (X[1] / X[2] - look[1]), k / X[2]


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); r = random.Random(seed); key = K.pick('work', WORKS, r)
        s = self.s = spec(key); self.dur = s['path'][-1][0]
        if t1 - t0 < self.dur * .6: print('skip: %.1f s is too short' % (t1 - t0), flush=True); sys.exit(3)
        a = audio.load(self.slug, t0, t0 + min(self.dur, t1 - t0)); self.n = a['n']; self.t0, self.t1 = t0, t0 + self.n / FPS; self.speed = self.dur / (self.n / FPS)
        self.kick = audio.hits(a['kicks'], self.n, 7.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        self.scene = Scene(key, .4 if '--frames' in sys.argv else 1.0); rr = np.random.default_rng(seed)
        self.snow = np.c_[rr.uniform(-1.6, 1.6, 420), rr.uniform(0, 1, 420), rr.uniform(.35, 5.0, 420), rr.uniform(0, 6.28, 420)]
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.credit = '\u266a %s \u2014 %s' % (song.get('title', self.slug), song.get('artist', 'Close Quarters'))

    def camera(self, t):
        """Where the camera is, where it looks and how wide, at t; the look is held inside the painting's own edges."""
        x, y, z, u, v, q, width = smooth_path(self.s['path'], t); c = np.array([x, y, z])
        at = lambda u, v, q: (np.array([u, v]) - c[:2] * q) / (1 - z * q)
        look = at(u, v, q); half = np.array([width / 2, width / 2 * H / W]); hw = self.scene.hw / 2; lo = np.full(2, -9.0); hi = np.full(2, 9.0)
        for L in self.scene.layers[:2]:                               # the far planes are the last thing behind everything
            n = L['n']; f = lambda a, b: n[2] + n[0] * a + n[1] * b
            if L['name'] == 'sky': lo = np.array([at(-.5, 0, f(0, 0))[0], at(0, -hw, f(0, 0))[1]]) + half; hi[0] = at(.5, 0, f(0, 0))[0] - half[0]
            elif 1 - z * f(0, hw) > .05: hi[1] = max(at(0, hw, f(0, hw))[1] - half[1], lo[1])
        self.over = float(max((lo - look).max(), (look - hi).max())); return c, np.clip(look, lo, np.maximum(lo, hi)), width

    def bird(self, t, out):
        x, y, size, tilt, _ = smooth_path(self.s['bird'], t); a, b = smooth_path(self.s['bird'], min(t + .05, self.dur))[:2], smooth_path(self.s['bird'], max(t - .05, 0))[:2]
        vx = a[0] - b[0]; turn = math.tanh((vx + (9 if t < .25 or t > self.dur - .25 else 0)) / 3.0)     # it banks round: narrow while it turns, never a flip in one frame
        beat = t * 2.6 * 2 * math.pi; on = min(1, t / .25, (self.dur - t) / .25) * (.5 + .5 * math.sin(t * 1.3) if t > 2.2 else 1); wing = 1 - on * (.36 - .36 * math.cos(beat)) ; y += 10 * on * math.sin(beat)
        S = self.scene.sprite; k = W / self.s['path'][0][7] * self.scene.sprite_k * size; th = math.radians(tilt * (1 if turn > 0 else -1)); face_ = math.copysign(max(abs(turn), .28), turn)
        h, w = S.shape[:2]; A = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]]) @ np.diag([k * face_, k * wing]); o = np.array([x, y]) - A @ np.array([w / 2, h / 2]); M = np.c_[A, o].astype(np.float32)
        src = S.astype(np.float32); src = np.dstack([src[..., :3] * src[..., 3:] / 255, src[..., 3]]) if not hasattr(self, '_sp') else self._sp; self._sp = src
        im = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_AREA if k < .5 else cv2.INTER_LINEAR); al = im[..., 3:] / 255; return out * (1 - al) + im[..., :3]

    def flakes(self, t, cam, out):
        a = min(1, max(0, (t - .6) / 2), max(0, (self.dur - .6 - t) / 2))
        if a <= 0: return out
        c, look, width = cam; k = W / width; m = np.zeros((H, W), np.float32)
        for x, p, z, ph in self.snow:
            zz = (z - c[2]) % 5.0 + .25; X = c[0] + (x + .12 * math.sin(ph + t * .7)) * zz / 2.2; Y = c[1] + ((p + round(3 + 2.2 / zz) * t / self.dur) % 1 - .5) * 1.5 * zz
            u, v = W / 2 + k * ((X - c[0]) / zz - look[0]), H / 2 + k * ((Y - c[1]) / zz - look[1])
            if -9 < u < W + 9 and -9 < v < H + 9: cv2.circle(m, (int(u * 8), int(v * 8)), int(8 * min(7.5, 3.4 / zz + 1.2)), float(min(.85, .35 + .25 / zz)) * min(1, zz / .5), -1, cv2.LINE_AA, 3)
        m = (cv2.GaussianBlur(m, (0, 0), 1.3) * a)[..., None]; return out * (1 - m) + np.array([238, 240, 240], np.float32) * m

    def frame(self, i):
        t = min(self.dur, i / FPS * self.speed) if i < self.n - 1 else self.dur; cam = self.camera(t); front = smooth_path(self.s['bird'], t)[4] > .5; names = [L['name'] for L in self.scene.layers]
        at = names.index('trees') - 1 if not front and 'trees' in names else len(names) - 1
        out = self.scene.draw(*cam, between=lambda j, o: self.bird(t, o) if j == at else o); out = self.flakes(t, cam, out)
        im = Image.fromarray(np.clip(out[..., ::-1], 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); s = self.s
        F = lambda f, z: ImageFont.truetype(os.path.join(REPO, 'fonts', f), z); sans = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; words = lambda y, x, f, a: d.text((W / 2, y), x, font=f, fill=(255, 252, 244), anchor='mm', stroke_width=max(2, f.size // 16), stroke_fill=(20, 22, 20)) if a > .5 else None
        h = max(1 - max(0, t - 2.2) / .25, 1 - (self.dur - t) / .25)          # three words on frame 0, then only the painting
        if h > 0:
            over = im.copy(); ImageDraw.Draw(over).text((W / 2, 1290), s['hook'], font=F('Montserrat-ExtraBold.ttf', 88), fill=(255, 255, 255), anchor='mm', stroke_width=6, stroke_fill=(20, 22, 20)); im = Image.blend(im, over, min(1, h)); d = ImageDraw.Draw(im)
        words(1424, s['title'], F('Fraunces.ttf', 40), 1); words(1464, '%s, %s' % (s['artist'], s['date']), F('Figtree.ttf', 27), 1); words(1500, self.credit, ImageFont.truetype(sans, 23) if os.path.exists(sans) else F('Figtree.ttf', 23), 1)
        return np.asarray(im)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; sheet = Image.new('RGB', (300 * len(fs), 533))
            for j, i in enumerate(fs): sheet.paste(Image.fromarray(self.frame(i)).resize((300, 533), Image.LANCZOS), (300 * j, 0)); print(i, 'look past the edge by %.3f' % self.over)
            sheet.save(out); print('sheet', out, self.s['key'], self.n, 'frames'); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '10M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '20M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close(); p.wait(); aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out]); os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        json.dump(dict(K.record(), footage=['flight:' + self.s['key']]), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'], '%.1f s' % (self.n / FPS))


if __name__ == '__main__':
    w_ = os.environ.get('CQ_WINDOW'); t0_, t1_ = (float(x) for x in w_.split(',')) if w_ else (30.0, 60.0)
    Video(sys.argv[1], int(sys.argv[2]), t0_, t1_).render(sys.argv[3])
