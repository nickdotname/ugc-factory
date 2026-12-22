#!/usr/bin/env python3
"""zoom.into.art, the games: a public-domain painting you have to work out, or see changed, before it is named.

    python studio/artplay_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/artplay_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

Why (Dylan, 2026-12-08): "I really like this zoom into art puzzle kind of thing. Maybe we should make it more about
revealing the painting ... putting multiple paintings together ... changing the style of a painting. That account has
a lot to choose from and vary while it's figuring everything out." The dives (studio/zoom_video.py) go on; this file
is four more things to do with the same library (studio/art.py: public domain / CC0 works). Knob `play`:

  reveal   the picture starts as a handful of colour blocks and doubles its detail every two beats
  puzzle   35 pieces lie scattered round the wall and snap into place one hit at a time, the middle last
  restyle  the same painting as pixel art, halftone dots, a mosaic, cut paper and a pencil sketch, a bar each, then itself
  swap     two paintings hang together and trade colours on the drop (each keeps its drawing, takes the other's palette)

The top line says what to do or what is happening; the plate under the picture stays "? ? ?" in reveal and puzzle
(puzzles never show the answer) and names the work in the other two (title, artist, date, museum, from its record). A work this account has shown is not shown again.
"""
import json, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import art
import used as _used
import zoom_video as Z

W, H, FPS = 1080, 1920, 30
NO_VIDEO = 3                                  # nightly's exit code for "no video"
PLAYS = ['reveal', 'puzzle', 'restyle', 'swap']
WALL = (26, 24, 30)
BOX = dict(x=540, y=900, w=980, h=880)        # the picture fits in here (two pictures share it in `swap`), under the top lines, over the plate
HOOKS = {'reveal': ['name this painting before it is clear', 'how early can you name it?', 'six levels. which painting?'],
         'puzzle': ['name the painting before the last piece', 'which painting is this?', '35 pieces. one painting'],
         'restyle': ['one painting, five ways', 'the same painting, redrawn five times', 'which version would you hang?'],
         'swap': ['two paintings trade colours', 'same drawing, the other one\'s colours', 'they swap palettes on the drop']}
STYLES = [('pixel', 'as pixel art'), ('dots', 'as halftone dots'), ('mosaic', 'as a mosaic'), ('paper', 'as cut paper'), ('pencil', 'as a pencil sketch')]


COLOURFUL = 16.0                              # how much colour a work needs to be picked first


def colour(e):
    """How many colours a work has, not how tinted it is: the spread of red-green and yellow-blue over a small copy
    (a sepia print is all one brown, about 6; an oil painting is 20-40)."""
    img = cv2.imread(os.path.join(art.CACHE, e['asset']), cv2.IMREAD_REDUCED_COLOR_8)
    if img is None: return 0.0
    b, g, r_ = (img[..., k].astype(np.float32) for k in range(3))
    return float(np.hypot((r_ - g).std(), (0.5 * (r_ + g) - b).std()))


def fit(img, w, h):
    s = min(w / img.shape[1], h / img.shape[0]); return cv2.resize(img, (max(2, int(img.shape[1] * s)), max(2, int(img.shape[0] * s))), interpolation=cv2.INTER_AREA)


def quantise(img, k, seed=0):
    """The picture in k colours (k-means on a small copy)."""
    small = cv2.resize(img, (96, max(2, int(96 * img.shape[0] / img.shape[1]))), interpolation=cv2.INTER_AREA).reshape(-1, 3).astype(np.float32)
    cv2.setRNGSeed(seed + 1)
    _c, _l, centres = cv2.kmeans(small, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 12, 1.0), 2, cv2.KMEANS_PP_CENTERS)
    d = ((img.astype(np.float32)[:, :, None, :] - centres[None, None]) ** 2).sum(-1)
    return centres[d.argmin(-1)].astype(np.uint8)


def restyle(img, kind, seed=0):
    """One painting drawn another way, in code (no model): the same size, RGB uint8."""
    h, w = img.shape[:2]; rng = np.random.default_rng(seed)
    if kind == 'pixel':
        n = 44; small = cv2.resize(img, (n, max(2, int(n * h / w))), interpolation=cv2.INTER_AREA)
        return cv2.resize(quantise(small, 14, seed), (w, h), interpolation=cv2.INTER_NEAREST)
    if kind == 'dots':
        step = max(10, w // 46); out = np.full((h, w, 3), (244, 238, 222), np.uint8)
        for y in range(step // 2, h, step):
            for x in range(step // 2 + (step // 2 if (y // step) % 2 else 0), w, step):
                c = img[min(h - 1, y), min(w - 1, x)].astype(np.float32); dark = 1 - c.mean() / 255.0
                r = int(step * 0.62 * (0.25 + 0.75 * dark))
                if r > 0: cv2.circle(out, (x, y), r, tuple(int(v) for v in np.clip(c * 0.9, 0, 255)), -1, cv2.LINE_AA)
        return out
    if kind == 'mosaic':
        n = 1100; pts = np.stack([rng.uniform(0, w, n), rng.uniform(0, h, n)], 1).astype(np.float32)
        yy, xx = np.mgrid[0:h:2, 0:w:2].astype(np.float32); lab = np.zeros(yy.shape, np.int32); best = np.full(yy.shape, 1e12, np.float32); second = best.copy()
        for j, (px, py) in enumerate(pts):
            d = (xx - px) ** 2 + (yy - py) ** 2; closer = d < best
            second = np.where(closer, best, np.minimum(second, d)); lab = np.where(closer, j, lab); best = np.where(closer, d, best)
        small = img[::2, ::2][:yy.shape[0], :yy.shape[1]].astype(np.float32)
        cnt = np.bincount(lab.ravel(), minlength=n).astype(np.float32) + 1e-6
        col = np.stack([np.bincount(lab.ravel(), small[..., k].ravel(), minlength=n) / cnt for k in range(3)], 1)
        out = col[lab]; grout = (np.sqrt(second) - np.sqrt(best)) < 1.6; out[grout] = out[grout] * 0.25 + 18
        return cv2.resize(out.astype(np.uint8), (w, h), interpolation=cv2.INTER_LINEAR)
    if kind == 'paper':
        flat = quantise(cv2.medianBlur(img, 15), 6, seed); flat = cv2.medianBlur(flat, 9)
        edge = cv2.Canny(cv2.cvtColor(flat, cv2.COLOR_RGB2GRAY), 20, 60); edge = cv2.GaussianBlur(cv2.dilate(edge, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 3) / 255.0
        return np.clip(flat.astype(np.float32) * (1 - 0.35 * edge[..., None]), 0, 255).astype(np.uint8)       # a soft shadow under each sheet
    if kind == 'pencil':
        g = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY).astype(np.float32); blur = cv2.GaussianBlur(255 - g, (0, 0), 9)
        dodge = np.clip(g * 255.0 / np.maximum(255 - blur, 1), 0, 255); tone = np.clip((dodge / 255.0) ** 2.2, 0, 1)
        paper = np.array((244, 240, 228), np.float32); lead = np.array((52, 50, 62), np.float32)
        return (lead + (paper - lead) * tone[..., None]).astype(np.uint8)
    return img


def trade(a, b):
    """Picture a in picture b's colours: each Lab channel moved to b's mean and spread (the drawing stays a's)."""
    la, lb = cv2.cvtColor(a, cv2.COLOR_RGB2LAB).astype(np.float32), cv2.cvtColor(b, cv2.COLOR_RGB2LAB).astype(np.float32)
    out = (la - la.mean((0, 1))) / (la.std((0, 1)) + 1e-6) * lb.std((0, 1)) + lb.mean((0, 1))
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        r = random.Random(seed); self.r = r; self.seed = seed
        works = art.pull()
        if not works: sys.exit('the art library is empty: run the art workflow first')
        by = {w['key']: w for w in works if w['key'] not in Z.LEFT_OUT}
        U = _used.load(); shown = Z.shown_works()
        fresh = {k: w for k, w in by.items() if not _used.seen(U, k) and k not in shown}
        self.play = K.pick('play', PLAYS, r)
        if len(fresh) < (2 if self.play == 'swap' else 1):
            print('skip: every work in the art library has been shown: run the art workflow for more', flush=True); sys.exit(NO_VIDEO)
        # a picture that fills the wall: upright ones for one picture, wide ones for the two that hang together
        tall = {k: w for k, w in fresh.items() if (w['h'] >= 0.95 * w['w']) != (self.play == 'swap')}
        if len(tall) >= (2 if self.play == 'swap' else 1): fresh = tall
        pick = K.pick('work', sorted(by), r)
        if pick not in fresh or colour(fresh[pick]) < COLOURFUL:       # these games want paint, not a pencil study: the first of a
            order = sorted(fresh); r.shuffle(order)                     # shuffled dozen with colour in it
            pick = next((k for k in order[:12] if colour(fresh[k]) >= COLOURFUL), order[0]); K.CHOSEN['work'] = pick
        self.works = [fresh[pick]]
        if self.play == 'swap':                                   # a second work of about the same shape hangs beside it
            a = fresh[pick]; shape = lambda e: e['w'] / e['h']
            rest = sorted((k for k in fresh if k != pick), key=lambda k: (abs(np.log(shape(fresh[k]) / shape(a))), k))
            rich = [k for k in rest[:10] if colour(fresh[k]) >= COLOURFUL] or rest[:6]
            self.works.append(fresh[r.choice(rich)])
        load = lambda e: cv2.cvtColor(cv2.imread(os.path.join(art.CACHE, e['asset']), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']; self.spb = a['spb']
        self.beats = sorted(int(round(f)) for _b, f in a['beats'] if 0 <= f < n) or list(range(0, n, 15))
        self.kick = audio.hits([int(k) for k in a['kicks'] if 0 <= int(k) < n], n, 6.0)
        self.name_at = next((f for f in self.beats if f >= 0.74 * n), int(0.78 * n))      # the frame the name is given on
        steps = [f for f in self.beats if 12 <= f < self.name_at]
        self.hook = r.choice(HOOKS[self.play])
        if self.play == 'swap':
            hh = (BOX['h'] - 40) // 2; self.P = [fit(load(e), BOX['w'], hh) for e in self.works]
            self.T = [trade(self.P[0], self.P[1]), trade(self.P[1], self.P[0])]
            self.at = next((f for f in self.beats if f >= 0.3 * n), int(0.3 * n)); self.back = self.name_at
        else:
            self.P = [fit(load(self.works[0]), BOX['w'], BOX['h'])]; p = self.P[0]; ph, pw = p.shape[:2]
            if self.play == 'reveal':
                widths = [4, 7, 12, 22, 40, 72]; marks = [steps[min(len(steps) - 1, int(j * len(steps) / len(widths)))] for j in range(1, len(widths))] if steps else []
                self.levels = [(0, widths[0])] + list(zip(marks, widths[1:]))
                self.blocks = {wd: cv2.resize(cv2.resize(p, (wd, max(2, int(wd * ph / pw))), interpolation=cv2.INTER_AREA), (pw, ph), interpolation=cv2.INTER_NEAREST) for wd in widths}
            elif self.play == 'puzzle':
                cols, rows = 5, 7; xs = np.linspace(0, pw, cols + 1).astype(int); ys = np.linspace(0, ph, rows + 1).astype(int)
                tiles = [(xs[c], ys[q], xs[c + 1], ys[q + 1]) for q in range(rows) for c in range(cols)]
                order = sorted(range(len(tiles)), key=lambda j: -((tiles[j][0] + tiles[j][2]) / 2 - pw / 2) ** 2 - ((tiles[j][1] + tiles[j][3]) / 2 - ph / 2) ** 2 + r.uniform(0, 0.2 * pw * pw))
                span = max(1, self.name_at - 14); self.tiles = []
                for rank, j in enumerate(order):                   # edges first, the middle last; each lands on the grid of beats
                    land = 14 + int(span * (rank + 1) / len(order)); land = min(self.beats + [land], key=lambda f: abs(f - land)) if rank % 3 == 0 else land
                    self.tiles.append((tiles[j], land, (r.uniform(110, W - 110), r.uniform(BOX['y'] - BOX['h'] / 2 + 60, BOX['y'] + BOX['h'] / 2 - 60)), r.uniform(-25, 25)))
            else:
                bars = [steps[min(len(steps) - 1, int(j * len(steps) / len(STYLES)))] for j in range(1, len(STYLES))] if steps else []
                order = STYLES[:]; r.shuffle(order)
                self.looks = [(f, restyle(p, kind, seed), label) for f, (kind, label) in zip([0] + bars, order)]
        self.f_hook, self.f_title, self.f_small, self.f_credit = Z.font('Montserrat-ExtraBold.ttf', 54), Z.font('Fraunces.ttf', 46), Z.font('Figtree.ttf', 32), Z.font('Figtree.ttf', 28)
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '%s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        self.f_note = Z.font('DejaVuSansMono-Bold.ttf', 26); self.f_two = Z.font('Figtree.ttf', 29)

    # ---------------------------------------------------------------- the picture
    def hang(self, canvas, img, cx, cy, glow=0.0):
        h, w = img.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
        canvas[y0 - 10:y0 + h + 10, x0 - 10:x0 + w + 10] = np.array((196, 160, 92), np.float32) * (0.8 + 0.4 * glow)     # a thin gilt frame
        canvas[y0 - 3:y0 + h + 3, x0 - 3:x0 + w + 3] = 12
        canvas[y0:y0 + h, x0:x0 + w] = img
        return x0, y0

    def picture(self, i):
        c = np.zeros((H, W, 3), np.float32) + np.array(WALL, np.float32)
        yy = np.arange(H, dtype=np.float32)[:, None, None]; c *= 0.75 + 0.45 * np.exp(-((yy - 820) / 620) ** 2)          # a lamp on the wall
        k = float(self.kick[i]); named = i >= self.name_at; label = None
        if self.play == 'swap':
            hh = (BOX['h'] - 40) // 2; on = self.at <= i < self.back
            u = min(1.0, (i - self.at) / 8.0) if on else (1 - min(1.0, (i - self.back) / 8.0) if i >= self.back else 0.0)
            for j, cy in enumerate((BOX['y'] - hh / 2 - 20, BOX['y'] + hh / 2 + 20)):
                p = self.P[j]; cut = int(p.shape[1] * u); img = p.copy(); img[:, :cut] = self.T[j][:, :cut]                   # the new colours wipe across
                self.hang(c, img, BOX['x'], cy, k)
            label = 'in each other\'s colours' if on else None
        else:
            p = self.P[0]; ph, pw = p.shape[:2]
            if self.play == 'reveal':
                wd = [w_ for f, w_ in self.levels if f <= i][-1]; lv = [f for f, _w in self.levels if f <= i]
                img = p if named else self.blocks[wd]; label = None if named else 'level %d of %d' % (len(lv), len(self.levels))
                self.hang(c, img, BOX['x'], BOX['y'], k)
            elif self.play == 'restyle':
                f0, img, label = [L for L in self.looks if L[0] <= i][-1]
                if named: img, label = p, 'the original'
                x0, y0 = self.hang(c, img, BOX['x'], BOX['y'], k)
                since = i - (self.name_at if named else f0)
                if 0 <= since < 4: c[y0:y0 + ph, x0:x0 + pw] = c[y0:y0 + ph, x0:x0 + pw] * (0.6 + 0.1 * since) + 255 * (0.4 - 0.1 * since)   # a flash on the change
            else:
                x0, y0 = int(BOX['x'] - pw / 2), int(BOX['y'] - ph / 2)
                c[y0 - 10:y0 + ph + 10, x0 - 10:x0 + pw + 10] = (196, 160, 92); c[y0 - 3:y0 + ph + 3, x0 - 3:x0 + pw + 3] = 12
                c[y0:y0 + ph, x0:x0 + pw] = np.array(WALL, np.float32) * 0.6
                flying = []
                for (a, b, a2, b2), land, (sx, sy), _rot in self.tiles:
                    tile = p[b:b2, a:a2]; th, tw = tile.shape[:2]
                    if i >= land: c[y0 + b:y0 + b2, x0 + a:x0 + a2] = tile; continue
                    u = max(0.0, 1 - (land - i) / 9.0); u = 1 - (1 - u) ** 3
                    tx = (sx - tw / 2) * (1 - u) + (x0 + a) * u; ty = (sy - th / 2) * (1 - u) + (y0 + b) * u
                    flying.append((u, int(tx), int(ty), tile))
                for u, tx, ty, tile in sorted(flying, key=lambda t: t[0]):
                    th, tw = tile.shape[:2]; X0, Y0, X1, Y1 = max(0, tx), max(0, ty), min(W, tx + tw), min(H, ty + th)
                    if X1 <= X0 or Y1 <= Y0: continue
                    c[max(0, Y0 - 3):min(H, Y1 + 3), max(0, X0 - 3):min(W, X1 + 3)] *= 0.55                                   # its shadow on the wall
                    c[Y0:Y1, X0:X1] = tile[Y0 - ty:Y1 - ty, X0 - tx:X1 - tx].astype(np.float32) * (0.78 + 0.22 * u)
                left = sum(1 for t in self.tiles if i < t[1]); label = None if named else '%d pieces to go' % left
        return c, label

    def frame(self, i):
        c, label = self.picture(i)
        out = Image.fromarray(np.clip(c * (1 + 0.05 * float(self.kick[i])), 0, 255).astype(np.uint8)); d = ImageDraw.Draw(out)
        words, rows = self.hook.split(), ['']
        for w_ in words:
            t = (rows[-1] + ' ' + w_).strip()
            if d.textlength(t, font=self.f_hook) <= W - 200 or not rows[-1]: rows[-1] = t
            else: rows.append(w_)
        rows = rows[:2]; y0 = Z.SAFE_TOP + (76 if len(rows) == 1 else 42)
        for j, row in enumerate(rows): d.text((W / 2, y0 + 64 * j), row, font=self.f_hook, fill=(255, 255, 255), anchor='mm', stroke_width=6, stroke_fill=(0, 0, 0))
        if label: d.text((W / 2, 424), label, font=self.f_small, fill=(236, 206, 130), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
        y = 1426                                                                 # the plate: the name, when it is given
        guess = self.play in ('reveal', 'puzzle')                                # a puzzle never shows its answer, at the end either
        if i >= self.name_at and not guess:
            where = lambda e: e['museum'].replace('The ', '')
            if len(self.works) == 1:
                e = self.works[0]
                d.text((W / 2, y - 34), self.cut(d, e['title'], self.f_title, W - 140), font=self.f_title, fill=(250, 244, 230), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0))
                by = ', '.join(x for x in (e.get('artist'), e.get('date')) if x)
                d.text((W / 2, y + 16), self.cut(d, by, self.f_small, W - 140 - d.textlength(' · ' + where(e), font=self.f_small)) + ' · ' + where(e), font=self.f_small, fill=(226, 220, 206), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
            else:                         # two works, two museums: a row each, the name shortened before the painter or the museum is
                for j, e in enumerate(self.works):
                    tail = ' · %s · %s' % ((e.get('artist') or 'unknown').split(' (')[0], where(e)); f = self.f_two
                    row = self.cut(d, e['title'].split(' (')[0], f, max(200, W - 90 - d.textlength(tail, font=f))) + tail
                    d.text((W / 2, y - 36 + 42 * j), self.cut(d, row, f, W - 70), font=f, fill=(250, 244, 230) if j == 0 else (226, 220, 206), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
        elif guess:
            d.text((W / 2, y - 20), '?  ?  ?', font=self.f_title, fill=(236, 206, 130), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0))
        # the song. Figtree has no ♪ (it drew an empty box, 2026-12-08), so the note is set in DejaVu and the words follow it
        nw, tw = d.textlength('\u266a ', font=self.f_note), d.textlength(self.credit, font=self.f_credit); x = (W - nw - tw) / 2
        d.text((x, H - 432), '\u266a ', font=self.f_note, fill=(230, 230, 236), anchor='lm', stroke_width=3, stroke_fill=(0, 0, 0))
        d.text((x + nw, H - 432), self.credit, font=self.f_credit, fill=(230, 230, 236), anchor='lm', stroke_width=3, stroke_fill=(0, 0, 0))
        return np.asarray(out)

    @staticmethod
    def cut(d, text, font, width):
        """`text` as it is if it fits `width`, else shortened at a word with an ellipsis: never chopped mid-word or
        mid-name the way a fixed number of letters did ("National Gallery of A", 2026-12-08)."""
        if d.textlength(text, font=font) <= width: return text
        words = text.split()
        while len(words) > 1 and d.textlength(' '.join(words).rstrip(',;:') + '…', font=font) > width: words.pop()
        out = ' '.join(words).rstrip(',;:')
        while len(out) > 4 and d.textlength(out + '…', font=font) > width: out = out[:-1]
        return out.rstrip() + '…'

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [self.n - 1 if int(x) < 0 else min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(f)).resize((540, 960), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs']); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '10M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '20M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        json.dump(dict(K.record(), footage=[e['key'] for e in self.works], plan=dict(play=self.play, hook=self.hook)), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


import opener as _opener
_opener.attach(Video, 'artplay')          # the `opener` knob: the picture settles, or a gallery light glints across it (studio/opener.py)

if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 45.0)
    Video(song_dir, seed, t0, t1).render(out)
