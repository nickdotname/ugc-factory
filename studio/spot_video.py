#!/usr/bin/env python3
"""zoom.into.art, style `spot`: spot the difference in a public-domain painting.

    python studio/spot_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/spot_video.py SONG_DIR SEED SHEET.png --frames 0,200,420

The page's zoom and artplay styles show a painting; this one makes the viewer look at it. The same CC0 museum work
(studio/art.py's library) hangs twice, one above the other; the lower copy has N small changes made in code (a detail
mirrored, a patch recoloured, a detail painted out, a patch copied from beside it), each in a busy spot and each
checked to be visible (mean change over its patch >= MIN_CHANGE). A timer runs while you look; then the changes are
circled one per beat on both copies, the last on a bar line, and the work's title, artist and museum come up.

Knobs: count (3, 5), frame (gilt, plain), work (the painting; never one the page has shown, like zoom/artplay).
Exits 3 when every wide work has been shown or the stretch is under 12 s. CQ_ART_NOPULL=1 reads only the works
already in studio/art/cache (a cloud session cannot download the whole library).
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import art
import used as _used

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
FADE = 9; NO_VIDEO = 3
TOP, BOTTOM, GAP = 372, 1420, 54          # the two copies sit between these
MIN_CHANGE = 13.0
BG, INKC, DIM, RING = (24, 22, 20), (246, 240, 228), (170, 160, 146), (255, 64, 64)


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def shown(path=os.path.join(REPO, 'campaigns', 'museum_zoom', 'recipes.json')):
    try: rows = json.load(open(path)).get('nightly') or []
    except (OSError, ValueError): return set()
    return {(e.get('knobs') or {}).get('work') for e in rows} - {None}


def works():
    if os.environ.get('CQ_ART_NOPULL'):
        idx = json.load(open(art.INDEX)).get('works', [])
        return [e for e in idx if os.path.exists(os.path.join(art.CACHE, e['asset']))]
    return art.pull()


# ------------------------------------------------------------ the changes
def busy(img):
    g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32)
    lap = np.abs(cv2.Laplacian(g, cv2.CV_32F, ksize=3))
    return cv2.GaussianBlur(lap, (0, 0), 9)


def feather(h, w, k=0.22):
    y = np.minimum(np.arange(h), np.arange(h)[::-1]) / (h * k); x = np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * k)
    return np.clip(np.minimum(y[:, None], x[None, :]), 0, 1)[..., None]


def change(img, x, y, s, op, rng):
    """img with one change in the s x s patch at (x, y); returns the new image (img untouched)."""
    out = img.copy(); p = img[y:y + s, x:x + s].astype(np.float32)
    if op == 'flip': q = p[:, ::-1]
    elif op == 'hue':
        hsv = cv2.cvtColor(p.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.int32)
        hsv[..., 0] = (hsv[..., 0] + rng.choice([25, 35, 150, 155])) % 180; hsv[..., 1] = np.clip(hsv[..., 1] * 1.15, 0, 255)
        q = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
    elif op == 'erase':
        g = cv2.cvtColor(p.astype(np.uint8), cv2.COLOR_RGB2GRAY)
        e = cv2.Canny(g, 60, 140); m = np.zeros_like(e); c = s // 2; r = int(s * 0.3)
        cv2.circle(m, (c, c), r, 255, -1); m = cv2.dilate(e & m, np.ones((5, 5), np.uint8), iterations=2)
        q = cv2.inpaint(p.astype(np.uint8), m, 7, cv2.INPAINT_TELEA).astype(np.float32)
    else:                                                                  # clone: a patch from one patch-width away
        dx = s if x + 2 * s < img.shape[1] else -s
        q = img[y:y + s, x + dx:x + dx + s].astype(np.float32)
    f = feather(s, s)
    out[y:y + s, x:x + s] = np.clip(p * (1 - f) + q * f, 0, 255).astype(np.uint8)
    return out


def plan_changes(img, n, rng):
    """n changes, each in a busy spot, far apart, each visible; [(x, y, s, op)]."""
    h, w = img.shape[:2]; s = int(max(46, min(w, h) * 0.13)); B = busy(img)
    m = 0.04 * min(w, h)
    cand = []
    for _ in range(600):
        x, y = rng.randint(int(m), int(w - s - m)), rng.randint(int(m), int(h - s - m))
        cand.append((float(B[y + s // 2, x + s // 2]), x, y))
    cand.sort(reverse=True)
    out = []; cur = img
    ops = ['flip', 'hue', 'erase', 'clone']
    for score, x, y in cand:
        if len(out) == n: break
        if any(math.hypot(x - a, y - b) < 2.2 * s for a, b, _s, _o in out): continue
        used_ = [o for *_r, o in out]
        order = sorted(rng.permutation(['flip', 'erase', 'clone']), key=lambda o: used_.count(o)) + ['hue']   # a different kind each time; recolouring last (the easy one)
        for op in order:
            nxt = change(cur, x, y, s, op, rng)
            d = np.abs(nxt[y:y + s, x:x + s].astype(np.float32) - cur[y:y + s, x:x + s].astype(np.float32)).mean()
            if d >= MIN_CHANGE: out.append((x, y, s, str(op))); cur = nxt; break
    return out, cur


# ------------------------------------------------------------ the video
class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0 = t0; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        ws = [e for e in works() if e['w'] >= 1.2 * e['h'] and not art.blocked('%s %s' % (e.get('title'), e.get('artist')))]
        U = _used.load(); seen = shown()
        fresh = {e['key']: e for e in ws if e['key'] not in seen and not _used.seen(U, e['key'])}
        if not fresh: print('skip: every wide work has been shown'); sys.exit(NO_VIDEO)
        self.count = int(K.pick('count', ['3', '3', '5'], r))
        self.frame_k = K.pick('frame', ['gilt', 'plain'], r)
        pick = K.pick('work', sorted(fresh), r); self.work = fresh[pick]
        a = audio.load(self.slug, t0, min(t1, t0 + 20.0)); self.n = n = a['n']
        if n < 12 * FPS: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(NO_VIDEO)
        self.t1 = t0 + n / FPS
        self.beats = [(b, f) for b, f in a['beats'] if f >= 0]
        self.kick = audio.hits(a['kicks'], n, decay=7.0) if len(a.get('kicks', [])) else np.zeros(n)
        self.title = song.get('title', self.slug); self.credit = '♪ %s – Close Quarters' % self.title
        # the timeline: the reveal's last circle on the last bar line that leaves ~3 s for the name
        downs = [f for b, f in self.beats if b % 4 == 0 and f <= n - 3.0 * FPS]
        last = downs[-1] if downs else n - 3.0 * FPS
        bts = [f for b, f in self.beats if f <= last]
        self.ring_at = [int(round(f)) for f in bts[-self.count:]] if len(bts) >= self.count else [int(last)] * self.count
        self.hunt_end = self.ring_at[0] - 2
        self.name_at = int(round(last)) + int(0.4 * FPS)
        # the picture: sized so both copies fit between TOP and BOTTOM
        img = cv2.cvtColor(cv2.imread(os.path.join(art.CACHE, self.work['asset']), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
        avail_h = (BOTTOM - TOP - GAP) / 2; ar = img.shape[1] / img.shape[0]
        pw = int(min(960, avail_h * ar)); ph = int(pw / ar)
        self.pw, self.ph = pw, ph
        self.a_img = cv2.resize(img, (pw, ph), interpolation=cv2.INTER_AREA)
        rng = np.random.RandomState((seed * 11 + 3) % 2**32)
        self.changes, self.b_img = plan_changes(self.a_img, self.count, rng)
        if len(self.changes) < self.count: print('not rendered: only %d visible changes found' % len(self.changes)); sys.exit(NO_VIDEO)
        self.x0 = (W - pw) // 2; self.ya = TOP + int((avail_h - ph) / 2); self.yb = self.ya + ph + GAP
        self.base = self.compose()

    def compose(self):
        f = np.empty((H, W, 3), np.uint8); f[:] = BG
        Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
        glow = np.exp(-(((X - W / 2) / 700) ** 2 + ((Y - 900) / 900) ** 2)) * 26     # a gallery light on the wall
        f = np.clip(f.astype(np.float32) + glow[..., None], 0, 255).astype(np.uint8)
        for img, y in ((self.a_img, self.ya), (self.b_img, self.yb)):
            if self.frame_k == 'gilt':
                b = 14; cv2.rectangle(f, (self.x0 - b, y - b), (self.x0 + self.pw + b, y + self.ph + b), (176, 136, 60), -1)
                cv2.rectangle(f, (self.x0 - b, y - b), (self.x0 + self.pw + b, y + self.ph + b), (226, 190, 110), 3)
                cv2.rectangle(f, (self.x0 - 4, y - 4), (self.x0 + self.pw + 4, y + self.ph + 4), (90, 66, 30), -1)
            else:
                cv2.rectangle(f, (self.x0 - 6, y - 6), (self.x0 + self.pw + 6, y + self.ph + 6), (236, 230, 218), -1)
            f[y:y + self.ph, self.x0:self.x0 + self.pw] = img
        return f

    def text(self, im, i):
        d = ImageDraw.Draw(im, 'RGBA')
        fb = font('Montserrat-ExtraBold.ttf', 58)
        found = sum(1 for t in self.ring_at if i >= t)
        line = '%d differences' % self.count if i < self.hunt_end else '%d of %d' % (found, self.count)
        if i < self.name_at: d.text(((W - d.textlength(line, font=fb)) / 2, 262), line, font=fb, fill=INKC)
        # the timer: a bar that runs out at the first reveal, ticking on the beats
        if i < self.hunt_end:
            u = 1 - i / max(1, self.hunt_end); x0, x1, y = 160, 920, 338
            d.rounded_rectangle((x0, y, x1, y + 12), 6, fill=(70, 64, 58, 255))
            d.rounded_rectangle((x0, y, x0 + max(12, (x1 - x0) * u), y + 12), 6, fill=(255, 196, 80, 255))
            secs = max(0, (self.hunt_end - i) / FPS); fs = font('Figtree.ttf', 26)
            s = '%d s' % math.ceil(secs); d.text((x1 + 14, y - 8), s, font=fs, fill=DIM)
        if i >= self.name_at:
            u = min(1, (i - self.name_at) / 8); fa = int(255 * u)
            e = self.work; t = e['title'] if len(e['title']) < 46 else e['title'][:44].rsplit(' ', 1)[0] + '…'
            ft = font('Fraunces.ttf', 34); fs = font('Figtree.ttf', 26)
            s2 = '%s, %s · %s' % (e['artist'], e.get('date') or e.get('year') or '', e['museum'])
            while d.textlength(s2, font=fs) > 960 and fs.size > 18: fs = font('Figtree.ttf', fs.size - 1)
            ft = font('Fraunces.ttf', 46)
            while d.textlength(t, font=ft) > 960 and ft.size > 26: ft = font('Fraunces.ttf', ft.size - 2)
            d.text(((W - d.textlength(t, font=ft)) / 2, 262), t, font=ft, fill=INKC + (fa,))
            d.text(((W - d.textlength(s2, font=fs)) / 2, 322), s2, font=fs, fill=DIM + (fa,))
        if self.credit:
            dv = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
            fc = ImageFont.truetype(dv, 26) if os.path.exists(dv) else font('Figtree.ttf', 26)
            txt = self.credit if os.path.exists(dv) else self.credit.replace('♪ ', '')
            d.text(((W - d.textlength(txt, font=fc)) / 2, 1478), txt, font=fc, fill=DIM)

    def spots(self):
        if hasattr(self, '_spots'): return self._spots
        rng = np.random.RandomState((self.seed * 5 + 1) % 2**32); out = []
        while len(out) < 200:
            x, y = rng.uniform(0.12, 0.88) * self.pw, rng.uniform(0.15, 0.85) * self.ph
            if all(math.hypot(x - (cx + s_ / 2), y - (cy + s_ / 2)) > 1.6 * s_ for cx, cy, s_, _ in self.changes): out.append((x, y))
        self._spots = out; return out

    def loupe(self, f, i):
        bf = [fr for b, fr in self.beats]; k = int(np.searchsorted(bf, i, 'right')); sp = self.spots()
        a, b = sp[k % len(sp)], sp[(k + 1) % len(sp)]
        t0 = bf[k - 1] if k >= 1 else 0; t1 = bf[k] if k < len(bf) else t0 + 15
        u = min(1, max(0, (i - t0) / max(1, (t1 - t0)) * 2.2)); u = u * u * (3 - 2 * u)
        cx, cy = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
        R, Z = 92, 2.2
        src = self.b_img
        M = np.float32([[Z, 0, R - Z * cx], [0, Z, R - Z * cy]])
        mag = cv2.warpAffine(src, M, (2 * R, 2 * R), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        m = np.zeros((2 * R, 2 * R), np.float32); cv2.circle(m, (R * 16, R * 16), (R - 2) * 16, 1.0, -1, cv2.LINE_AA, 4); m = m[..., None]
        X, Y = int(self.x0 + cx - R), int(self.yb + cy - R)
        x0, y0, x1, y1 = max(0, X), max(0, Y), min(W, X + 2 * R), min(H, Y + 2 * R)
        reg = f[y0:y1, x0:x1].astype(np.float32); mm = m[y0 - Y:y1 - Y, x0 - X:x1 - X]; mg = mag[y0 - Y:y1 - Y, x0 - X:x1 - X]
        f[y0:y1, x0:x1] = (reg * (1 - mm) + mg * mm).astype(np.uint8)
        cv2.circle(f, (int((self.x0 + cx) * 16), int((self.yb + cy) * 16)), R * 16, (246, 240, 228), 5, cv2.LINE_AA, 4)
        h0 = (int(self.x0 + cx + R * 0.7), int(self.yb + cy + R * 0.7))
        cv2.line(f, h0, (h0[0] + 60, h0[1] + 60), (246, 240, 228), 14, cv2.LINE_AA)
        return f

    def frame_raw(self, i):
        f = self.base.copy()
        k = float(self.kick[min(i, self.n - 1)])
        for j, (x, y, s, op) in enumerate(self.changes):
            t = self.ring_at[j]
            if i < t: continue
            u = min(1.0, (i - t) / 6.0)
            for yy in (self.ya, self.yb):
                cx, cy = self.x0 + x + s // 2, yy + y + s // 2; r = int(s * 0.72 * (1.25 - 0.25 * u) + 2 * k)
                ov = f.copy(); cv2.ellipse(ov, (cx * 16, cy * 16), (r * 16, r * 16), -90, 0, 360 * u, RING, 7, cv2.LINE_AA, 4)
                f = ov
                if u >= 1:
                    cv2.circle(f, (cx + r - 4, cy - r + 4), 22, RING, -1, cv2.LINE_AA)
                    cv2.putText(f, str(j + 1), (cx + r - 12, cy - r + 15), cv2.FONT_HERSHEY_DUPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)
        # while you hunt, a loupe roams the lower copy, a new spot each beat (never parked on a change)
        if i < self.hunt_end - 4:
            f = self.loupe(f, i)
        # a slow push on the beat while you hunt (the zoom page's grammar), released at the reveal
        if i < self.hunt_end:
            z = 1 + 0.012 * k
            if z > 1.001:
                M = cv2.getRotationMatrix2D((W / 2, 900), 0, z); f = cv2.warpAffine(f, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
        im = Image.fromarray(f); self.text(im, i)
        return np.asarray(im).copy()

    def frame(self, i):
        f = self.frame_raw(i); k = i - (self.n - FADE)
        if k >= 0:
            if not hasattr(self, '_f0'): self._f0 = self.frame_raw(0).astype(np.float32)
            u = (k + 1) / (FADE + 1); f = (f * (1 - u) + self._f0 * u).astype(np.uint8)
        return f

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((540, 960), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames, rings at', self.ring_at, self.changes); return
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
        rec = K.record(); rec['footage'] = [self.work['key']]
        rec['plan'] = dict(work=self.work['key'], changes=[list(map(lambda v: v if isinstance(v, str) else int(v), c)) for c in self.changes], seconds=round(self.n / FPS, 2))
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'spot', look=dict(cy=1490))

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 50.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
