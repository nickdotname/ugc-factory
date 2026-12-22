#!/usr/bin/env python3
"""museum-zoom page: a public-domain painting or print, then a dive into one small detail of it on the drop.

    python studio/zoom_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/zoom_video.py SONG_DIR SEED SHEET.png --frames 0,200,300 [--full]   (a contact sheet instead)

Works come from the art library (studio/art.py: The Met, Cleveland and the Art Institute of Chicago, public domain /
CC0, full size). The detail is found in the picture itself: a small face (a tiny figure far from the middle is the
best find), else the busiest patch of brushwork away from the edges. Its place is said in words ("the bottom left
corner"), so the hook is always true of the picture. Title, artist, date and museum come from the museum's record.

The camera: the whole work on a wall for a second, then on a bar line (or beat) 1-2.2 s in it dives
in (6-20x) and drifts across the detail with the kick; it pulls back out at the end so the video loops. Knobs:
  dive    snap (0.4 s) or glide (1.3 s)
  mark    a ring is drawn round the spot a beat before the dive, or nothing gives it away
  wall    a gallery wall with a gilt frame, or the picture blurred and enlarged behind itself
  hook    which true line sits at the top (the artist and year, the age, or where to look)
  tour    one detail, or a second one on the next phrase
  build   none, or tiles: 20 scattered pieces snap into place (the detail's piece last) before the dive (2026-12-02)
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import polish as _polish
import art
import used as _used

W, H, FPS = 1080, 1920, 30
SKIP = 3                                      # nightly's exit code for "no video"
# Works seen on review and left out: sketch sheets with little to find, a closed book, a bathing scene.
LEFT_OUT = {'cleveland:675346', 'cleveland:675347', 'cleveland:675348', 'cleveland:95343', 'cleveland:140492'}
SAFE_TOP, SAFE_BOTTOM = 250, H - 420
MAX_S = 12.0                                  # a dive holds a still picture: nightly's 20-26 s windows left 16 s of nothing happening
CY = 930                                      # where the picture's centre sits on screen at the start
BOX_W, BOX_H = 1030, 1180                      # the picture fits inside this at the start


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def ease(u): return u * u * (3 - 2 * u)


def place(cx, cy, w, h):
    """Where a point is in the picture, in words."""
    col = 'left' if cx < w / 3 else 'right' if cx > 2 * w / 3 else ''
    row = 'top' if cy < h / 3 else 'bottom' if cy > 2 * h / 3 else ''
    # a corner is said only for a real one (inside the outer quarter both ways): "look at the top left corner" once dived into a
    # face a third of the way in, past an empty corner (William Constable, 2026-12-18)
    corner = min(cx, w - cx) < w / 4 and min(cy, h - cy) < h / 4
    if row and col: return ('%s %s corner' if corner else '%s %s') % (row, col)
    if row: return '%s edge' % row if row == 'top' else 'bottom'
    if col: return '%s side' % col
    return 'middle'


def details(img, rng, n=2):
    """Up to n (cx, cy, size) spots worth diving into, in the picture's own pixels."""
    h, w = img.shape[:2]; s = 1600 / max(h, w); sm = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
    grey = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY); sh, sw = grey.shape
    found = []
    for name in ('haarcascade_frontalface_default.xml', 'haarcascade_profileface.xml'):
        path = os.path.join(getattr(getattr(cv2, 'data', None), 'haarcascades', ''), name)
        casc = cv2.CascadeClassifier(path) if os.path.exists(path) else None
        if casc is None or casc.empty(): continue                                  # an OpenCV without the face models: brushwork only
        for x, y, fw, fh in casc.detectMultiScale(grey, 1.08, 6, minSize=(14, 14), maxSize=(sw // 8, sh // 8)):
            cx, cy = x + fw / 2, y + fh / 2
            off = math.hypot(cx / sw - 0.5, cy / sh - 0.5)
            found.append((off - fw / sw, cx / s, cy / s, max(fw / s * 7, 0.6 * W)))
    found.sort(key=lambda f: -f[0])
    spots = [(cx, cy, size) for _sc, cx, cy, size in found[:6]]
    rng.shuffle(spots)
    lap = cv2.GaussianBlur(np.abs(cv2.Laplacian(grey.astype(np.float32), cv2.CV_32F)), (0, 0), sw / 40)
    m = int(0.1 * min(sh, sw)); lap[:m] = 0; lap[-m:] = 0; lap[:, :m] = 0; lap[:, -m:] = 0
    for _ in range(4):
        y, x = np.unravel_index(int(np.argmax(lap)), lap.shape)
        spots.append((x / s, y / s, max(w / 10, 0.6 * W)))
        r = int(sw / 6); lap[max(0, y - r):y + r, max(0, x - r):x + r] = 0
    out = []
    for cx, cy, size in spots:                                                  # far enough apart to be two places
        if all(math.hypot(cx - ox, cy - oy) > max(w, h) / 6 for ox, oy, _s in out): out.append((cx, cy, min(size, w / 3)))
        if len(out) == n: break
    return out


def shown_works(path=os.path.join(REPO, 'campaigns', 'museum_zoom', 'recipes.json')):
    """The works of every zoom video already made for the account (recipes.json, read only)."""
    try: rows = json.load(open(path)).get('nightly') or []
    except (OSError, ValueError): return set()
    return {(e.get('knobs') or {}).get('work') for e in rows if e.get('style') == 'zoom'} - {None}


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        t1 = min(t1, t0 + MAX_S)
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        r = random.Random(seed); self.r = r
        works = art.pull()
        if not works: sys.exit('the art library is empty: run the art workflow first')
        by = {w['key']: w for w in works if w['key'] not in LEFT_OUT}                                         # the work is a knob: nightly.py's FRESH rule keeps it from repeating
        # a work this account has shown is never shown again (studio/used.py: nightly's record, plus the works of every
        # video rendered before the record existed): Instagram recommends only the first of near-identical videos
        U = _used.load(); shown = shown_works()
        fresh = {k: w for k, w in by.items() if not _used.seen(U, k) and k not in shown}
        if not fresh:
            print('skip: every work in the art library has been shown: run the art workflow for more', flush=True); sys.exit(SKIP)
        pick = K.pick('work', sorted(by), r)
        if pick not in fresh: pick = r.choice(sorted(fresh)); K.CHOSEN['work'] = pick
        self.work = e = fresh[pick]
        img = cv2.imread(os.path.join(art.CACHE, e['asset']), cv2.IMREAD_COLOR)
        self.ih, self.iw = img.shape[:2]
        self.pyr = [img]
        while max(self.pyr[-1].shape[:2]) > 900: self.pyr.append(cv2.pyrDown(self.pyr[-1]))
        self.dive = K.pick('dive', ['snap', 'glide'], r)
        self.mark = K.pick('mark', ['ring', 'none'], r, weights=[2, 3])
        self.wall = K.pick('wall', ['gallery', 'blur'], r, weights=[3, 2])
        self.tour = K.pick('tour', ['one', 'two'], r, weights=[1, 3])            # 3 : 2 the other way until 2026-12-21
        # `build` (2026-12-02, docs/brain/research/satisfying-artsy.md), on its own dice so older seeds come out as before:
        # none = the work hangs whole from frame 0; tiles = it starts as 20 scattered pieces that snap into place one after
        # another (the piece holding the detail last), the frame flashes on when it is whole, and the dive follows.
        self.build = K.pick('build', ['none', 'tiles'], random.Random(seed * 17 + 3))
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']
        self.kick = audio.hits(a['kicks'], n, 6.0)
        bars = [int(round(fr)) for b, fr in a['beats'] if b % 4 == 0 and 0 <= fr < n]
        # The dive inside 1-2.2 s: the cut to the detail IS the hook (it was the first bar after 30% of the clip, ~6 s of
        # push-in; then "the first bar after 1.5 s", which on a slow song is 3.5-4 s). A bar line in that span, else a
        # beat, else 1.5 s flat.
        early = lambda fs: [f for f in fs if 1.0 * FPS <= f <= 2.2 * FPS]
        beats = [int(round(fr)) for b, fr in a['beats'] if 0 <= fr < n]
        self.drop = (early(bars) or early(beats) or [int(1.5 * FPS)])[0]
        self.built = 0
        if self.build == 'tiles':                                                  # the last piece lands ~2 s in; the dive on the
            self.built = int(2.0 * FPS)                                            # first beat at least 0.3 s after it, by 3.2 s
            after = [f for f in beats if self.built + 0.3 * FPS <= f <= 3.2 * FPS]
            self.drop = after[0] if after else self.built + int(0.4 * FPS)
        later = [f for f in bars if f >= self.drop + 3 * FPS and f < n - 2.5 * FPS]
        self.second = later[0] if (self.tour == 'two' and later) else None
        self.spots = details(img, r, 2 if self.second else 1)
        if self.second and len(self.spots) < 2: self.second = None
        if self.build == 'tiles': self.plan_tiles(random.Random(seed * 17 + 4))
        self.fit = max(self.iw / BOX_W, self.ih / BOX_H)                          # picture px per screen px at the start
        self.out_at = n - int(0.8 * FPS)
        cx, cy, _s = self.spots[0]
        year = e.get('year'); kind = 'painting' if 'paint' in (e.get('kind') or '') else 'print' if 'print' in (e.get('kind') or '') else 'picture'
        who = e.get('artist') or ''
        opts = ['where']
        if who and year: opts.append('who')
        if year and year < 1900: opts.append('age')
        self.hook_kind = K.pick('hook', opts, r)
        spot = place(cx, cy, self.iw, self.ih)
        self.hook = {'who': '%s, %d. look at the %s.' % (who, year, spot) if who and year else '',
                     'age': 'this %s is %d years old. look at the %s.' % (kind, 2026 - (year or 2026), spot),
                     'where': 'keep your eye on the %s.' % spot}[self.hook_kind]
        self.f_hook = font('Montserrat-ExtraBold.ttf', 58); self.f_title = font('Fraunces.ttf', 50); self.f_meta = font('BarlowCondensed-Medium.ttf', 38)
        sans = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
        self.f_credit = ImageFont.truetype(sans, 30) if os.path.exists(sans) else self.f_meta
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        mean = self.pyr[-1].reshape(-1, 3).mean(0)
        self.wall_c = np.clip(mean * 0.35 + np.array([30, 32, 36]), 0, 255)       # BGR, a wall that suits the picture
        if self.wall == 'blur':
            sm = self.pyr[-1]; s = max(W / sm.shape[1], H / sm.shape[0]) * 1.15
            bg = cv2.resize(sm, (int(sm.shape[1] * s), int(sm.shape[0] * s)))
            y0, x0 = (bg.shape[0] - H) // 2, (bg.shape[1] - W) // 2
            self.bg = cv2.GaussianBlur(bg[y0:y0 + H, x0:x0 + W], (0, 0), 30).astype(np.float32) * 0.45
        else:
            self.bg = np.zeros((H, W, 3), np.float32) + self.wall_c
            yy = np.arange(H, dtype=np.float32)[:, None, None]
            self.bg *= np.clip(1.15 - ((yy - CY) / H) ** 2 * 1.4, 0.55, 1.15)     # a lamp over the picture

    def plan_tiles(self, r):
        """20 pieces (a 4 x 5 grid on the picture, 5 x 4 on a wide one), each scattered on frame 0 and snapped home on
        its own frame; the piece holding the detail lands last, the farthest first."""
        cols, rows = (4, 5) if self.ih >= self.iw else (5, 4)
        tx, ty, _s = self.spots[0]; pcs = []
        for gy in range(rows):
            for gx in range(cols):
                cx, cy = (gx + 0.5) / cols * self.iw, (gy + 0.5) / rows * self.ih
                pcs.append(dict(g=(gx, gy), d=math.hypot((cx - tx) / self.iw, (cy - ty) / self.ih)))
        pcs.sort(key=lambda p: -p['d'])
        n = len(pcs); fly = 7
        for k, p in enumerate(pcs):                                                # landings spread evenly from 0.4 s to `built`
            p['land'] = int(round(0.4 * FPS + (self.built - 0.4 * FPS) * k / (n - 1))); p['go'] = p['land'] - fly
            ang = r.uniform(0, 2 * math.pi); dist = r.uniform(140, 420)
            p['off'] = (math.cos(ang) * dist, math.sin(ang) * dist); p['rot'] = r.uniform(-28, 28); p['sc'] = r.uniform(0.72, 0.9)
        self.tiles, self.grid = pcs, (cols, rows)

    def assemble(self, img, rect, i):
        """The picture as pieces at frame i: landed pieces in place, the rest scattered or flying home."""
        x0, y0, x1, y1 = rect; cols, rows = self.grid; out = self.bg.copy(); flying = []
        for p in self.tiles:
            gx, gy = p['g']; a = (int(round(x0 + (x1 - x0) * gx / cols)), int(round(y0 + (y1 - y0) * gy / rows)))
            b = (int(round(x0 + (x1 - x0) * (gx + 1) / cols)), int(round(y0 + (y1 - y0) * (gy + 1) / rows)))
            u = 1.0 if i >= p['land'] else 0.0 if i <= p['go'] else (i - p['go']) / (p['land'] - p['go'])
            if u >= 1:
                ya, yb, xa, xb = max(0, a[1]), min(H, b[1]), max(0, a[0]), min(W, b[0])
                if yb > ya and xb > xa: out[ya:yb, xa:xb] = img[ya:yb, xa:xb]
            else: flying.append((p, a, b, u))
        flash = []
        for p, a, b, u in sorted(flying, key=lambda f: f[3]):                     # the ones about to land on top
            e = 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2 if u > 0 else 0.0       # ease out with a small overshoot: a snap
            cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            ox, oy = p['off'][0] * (1 - e), p['off'][1] * (1 - e)
            if u == 0: ox += 10 * math.sin(i / 7 + p['rot']); oy += 8 * math.cos(i / 9 + p['rot'])   # pieces bob while they wait
            M = cv2.getRotationMatrix2D((cx, cy), p['rot'] * (1 - e), p['sc'] + (1 - p['sc']) * e); M[0, 2] += ox; M[1, 2] += oy
            m = np.zeros((H, W), np.float32); m[max(0, a[1]):b[1], max(0, a[0]):b[0]] = 1
            wm = cv2.warpAffine(m, M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
            wi = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR)
            sh = cv2.warpAffine(m, M, (W, H), flags=cv2.INTER_LINEAR); sh = cv2.GaussianBlur(np.roll(sh, (14, 10), (0, 1)), (0, 0), 9)[..., None]
            out = out * (1 - 0.45 * sh * (1 - wm)) ; out = out * (1 - wm) + wi * wm
        for p in self.tiles:                                                       # a white edge on the piece that just landed
            if 0 <= i - p['land'] < 5:
                gx, gy = p['g']; a = (x0 + (x1 - x0) * gx / cols, y0 + (y1 - y0) * gy / rows); b = (x0 + (x1 - x0) * (gx + 1) / cols, y0 + (y1 - y0) * (gy + 1) / rows)
                flash.append((a, b, 1 - (i - p['land']) / 5))
        return out, flash

    def camera(self, i):
        """(centre x, centre y, picture px per screen px) at frame i."""
        n = self.n; c0 = (self.iw / 2, self.ih / 2, self.fit)
        cx, cy, size = self.spots[0]; c1 = (cx, cy, size / W)
        L = int((0.4 if self.dive == 'snap' else 1.3) * FPS)
        drift = lambda c, t: (c[0] + math.sin(t * 0.7) * c[2] * 40, c[1] + math.cos(t * 0.5) * c[2] * 30, c[2] * (1 - 0.06 * min(1.0, t / 4)))
        def mix(a, b, u):
            u = ease(min(1.0, max(0.0, u)))
            return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, math.exp(math.log(a[2]) + (math.log(b[2]) - math.log(a[2])) * u))
        if i < self.drop:
            u = i / max(1, self.drop)
            return mix(c0, (c0[0] + (cx - c0[0]) * 0.12, c0[1] + (cy - c0[1]) * 0.12, c0[2] * 0.86), u)
        pre = mix(c0, (c0[0] + (cx - c0[0]) * 0.12, c0[1] + (cy - c0[1]) * 0.12, c0[2] * 0.86), 1.0)
        at = drift(c1, (i - self.drop) / FPS)
        cam = mix(pre, at, (i - self.drop) / L)
        if self.second and i >= self.second:
            x2, y2, s2 = self.spots[1]; c2 = drift((x2, y2, s2 / W), (i - self.second) / FPS)
            cam = mix(at, c2, (i - self.second) / (1.0 * FPS))
        if i >= self.out_at:
            cam = mix(cam, c0, (i - self.out_at) / (self.n - 1 - self.out_at))
        return cam

    def frame(self, i):
        cx, cy, s = self.camera(i)
        s = s / (1 + 0.025 * float(self.kick[i]))
        lvl = max(0, min(len(self.pyr) - 1, int(math.floor(math.log2(max(1.0, s))))))
        src = self.pyr[lvl]; f = 2 ** lvl; sl = s / f                                   # src px per screen px
        # screen (x, y) <- source (cx/f + (x - W/2) * sl, cy/f + (y - CY) * sl)
        M = np.float32([[1 / sl, 0, W / 2 - cx / f / sl], [0, 1 / sl, CY - cy / f / sl]])
        pic = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
        inside = cv2.warpAffine(np.ones(src.shape[:2], np.uint8) * 255, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0).astype(np.float32)[..., None] / 255
        img = self.bg * (1 - inside) + pic.astype(np.float32) * inside
        x0, y0 = W / 2 - cx / s, CY - cy / s; x1, y1 = x0 + self.iw / s, y0 + self.ih / s
        flash = []; building = self.build == 'tiles' and i < self.built
        if building: img, flash = self.assemble(img, (x0, y0, x1, y1), i)
        out = Image.fromarray(np.clip(img[..., ::-1], 0, 255).astype(np.uint8)); d = ImageDraw.Draw(out)
        for a, b, v in flash:
            d.rectangle([a[0], a[1], b[0], b[1]], outline=tuple(int(255 * v + 60 * (1 - v)) for _ in range(3)), width=max(2, int(6 * v)))
        if self.build == 'tiles' and 0 <= i - self.built < 8:                       # whole: one white flash round the work
            v = 1 - (i - self.built) / 8; g = int(14 * v) + 2
            d.rectangle([x0 - g, y0 - g, x1 + g, y1 + g], outline=(255, 255, 255), width=max(2, int(8 * v)))
        if self.wall == 'gallery' and x1 - x0 < W * 1.5 and not building:           # the gilt frame, while the edges are in view (not over loose pieces)
            t = max(6, int(28 * (self.fit / s)))
            for k, col in enumerate(((120, 86, 34), (196, 158, 82), (148, 110, 48))):
                o = t - k * t // 3
                d.rectangle([x0 - o, y0 - o, x1 + o, y1 + o], outline=col, width=max(2, t // 3))
        if self.mark == 'ring' and self.drop - int(0.6 * FPS) <= i < self.drop + 3:
            tx, ty, size = self.spots[0]
            rx, ry = W / 2 + (tx - cx) / s, CY + (ty - cy) / s; rr = max(26, size / s / 2)
            for k, a in ((6, (255, 60, 60)),):
                d.ellipse([rx - rr, ry - rr, rx + rr, ry + rr], outline=a, width=k)
        if i < self.drop + int(2.5 * FPS) and self.hook:
            y = SAFE_TOP + 60
            for row in self.wrap(self.hook, self.f_hook, W - 220):
                d.text((W / 2, y), row, font=self.f_hook, fill=(255, 255, 255), anchor='mm', stroke_width=6, stroke_fill=(0, 0, 0)); y += 72
        e = self.work
        if i >= self.drop + int(2.5 * FPS) or not self.hook:                       # the museum label once the hook has gone
            y = SAFE_BOTTOM - 190
            title = e.get('title') or ''
            for row in self.wrap(title, self.f_title, W - 260)[:2]:
                d.text((W / 2, y), row, font=self.f_title, fill=(250, 246, 236), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0)); y += 56
            meta = ' · '.join(x for x in (e.get('artist'), e.get('date'), e.get('museum')) if x)
            d.text((W / 2, y + 4), meta[:60], font=self.f_meta, fill=(230, 224, 210), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
        d.text((W / 2, SAFE_BOTTOM - 24), self.credit, font=self.f_credit, fill=(240, 236, 226), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
        return np.asarray(out)

    def wrap(self, txt, fnt, width):
        rows, cur = [], ''
        for w in txt.split():
            t = (cur + ' ' + w).strip()
            if fnt.getlength(t) <= width or not cur: cur = t
            else: rows.append(cur); cur = w
        return rows + ([cur] if cur else [])

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; ims = []
            for i in fs:
                fr = self.frame(min(i, self.n - 1)); ims.append(Image.fromarray(fr).resize((360, 640)))
                if '--full' in sys.argv: Image.fromarray(fr).save(out[:-4] + '_f%d.png' % i)
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.work['title'], self.spots, 'drop', self.drop); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '10M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '20M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        json.dump(dict(K.record(), footage=[self.work['key']]), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


Video.frame = _polish.wrap(Video.frame, 'zoom')      # bloom, grain, grade, vignette: studio/polish.py
import opener as _opener
_opener.attach(Video, 'zoom', None)      # the `opener` knob: what moves in the first 1.2 s (studio/opener.py)
_credit.attach(Video, 'zoom')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 45.0)
    Video(song_dir, seed, t0, t1).render(out)
