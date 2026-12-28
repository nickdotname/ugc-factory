#!/usr/bin/env python3
"""zoom.into.art, style `artstory` (2026-12-27): one person in one famous painting, told in eight short lines.

    python studio/artstory_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,100,200        (CQ_KNOBS='{"work":"van_gogh_blue"}')

What wins on art pages (docs/brain/reviews/2026-12-27-niches): a story about somebody, a line at a time, the camera going to the thing each line
names, a turn near the end, the painter's name last (11.7M, 4.3M, 1.6M on two pages with the same build). Ours were effects and puzzles.
The film picks its own stretch of the song: the `turn` line lands on the beat where the song steps up the most, every other line on a bar line.
One unbroken camera over the museum's own scan. A lamp goes slowly round the paint: its relief is guessed from the scan's light and dark.
`violet` tints the background towards what the painter called it; roughly, and only where the source says the colour has changed.
Stories: studio/artstory/works.json. Say only what `src` says. Knob: work (the subject)."""
import json, math, os, random, subprocess, sys, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'mathviz'), os.path.join(HERE, 'csviz')]
from PIL import Image, ImageDraw, ImageFilter
import knobs as K, art, loopend, pagetake as PT
from pens_video import drop_of
from onewait import font, fit, ease

W, H, FPS, CY = 1080, 1920, 30, 800
TAIL = 10


def works():
    with open(os.path.join(HERE, 'artstory', 'works.json')) as f: return json.load(f)['works']


def scan(ref):
    name = next(e for e in art.index()['works'] if e['key'] == ref)['asset']; p = os.path.join(art.CACHE, name)
    if not os.path.exists(p):
        got = art.download(name)
        if not got: print('skip: the art library has no', name); sys.exit(3)
        os.makedirs(art.CACHE, exist_ok=True)
        with open(p, 'wb') as f: f.write(got)
    return cv2.imread(p)


class Film:
    def __init__(self, song_dir, seed):
        r = random.Random(seed); all_ = works(); key = K.pick('work', [w['key'] for w in all_], r); self.w = next(w for w in all_ if w['key'] == key); st = self.st = self.w['stops']
        s = self.song = PT.song_of(song_dir); bt = s['beat_times']; bar = 240 / float(s['tempo']); per = max(1, round(3.5 / bar)); turn = next(j for j, q in enumerate(st) if q.get('turn')); after = len(st) - turn
        k = drop_of(song_dir, s, turn * per, after * per + 2)
        if k is None: print('skip: no stretch of this song has room for the story'); sys.exit(3)
        q = lambda j: bt[k + 4 * (j - turn) * per]; self.t0 = q(0); self.dur = bt[min(len(bt) - 1, k + 4 * (after * per + 2))] - self.t0; self.n = int(round(self.dur * FPS)); self.drop = bt[k]
        self.cuts = [int(round((q(j) - self.t0) * FPS)) for j in range(len(st))] + [int(round((bt[k + 4 * after * per] - self.t0) * FPS))]          # when each line lands; the last one is the name's
        im = scan(self.w['art']); self.ih, self.iw = im.shape[:2]; self.pyr = [im]
        while self.pyr[-1].shape[1] > 700: self.pyr.append(cv2.pyrDown(self.pyr[-1]))
        self.tinted = [self.violet(p) for p in self.pyr] if any(q.get('violet') for q in st) else None
        self.views = [self.view(q) for q in st]; self.credit = '♪ %s · %s' % (s['title'], s.get('artist', 'Close Quarters')); self.first = None
        z = self.pyr[-1]; k = max(W / z.shape[1], H / z.shape[0]); z = cv2.resize(z, None, fx=k, fy=k)[:H, :W]; self.back = cv2.GaussianBlur(z, (0, 0), 60).astype(np.float32) * .28

    def view(self, q):
        """Middle, the scan's px for one on screen (log), where on screen the middle goes, where the dark under the words begins. Inside the picture, unless
        `at` puts a spot near the edge higher up or `whole` shows all of it."""
        s = q['w'] * self.iw / W if q.get('whole') or 'at' in q else min(q['w'] * self.iw / W, self.ih / H); at = q.get('at', CY); x = q['x'] * self.iw; y = q['y'] * self.ih
        if 'at' not in q: y = np.clip(y, at * s, self.ih - (H - at) * s)
        return np.array([np.clip(x, W / 2 * s, self.iw - W / 2 * s), y, math.log(s), at, q.get('dark', 1000)], float)

    def violet(self, im):
        """The background as violet as he called it: the blue paint round the figure, its red put back (a guess at how much)."""
        lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); h, w = im.shape[:2]; m = np.zeros((h, w), np.float32); P = self.w.get('figure') or FIGURE; cv2.fillPoly(m, [np.int32([(x * w, y * h) for x, y in P])], 1.0); m = 1 - cv2.GaussianBlur(m, (0, 0), w * .004)
        blue = np.clip((124 - lab[..., 2]) / 14, 0, 1); m *= blue; lab[..., 1] += 27 * m; lab[..., 2] -= 3 * m; lab[..., 0] -= 8 * m; return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)

    def camera(self, i):
        """One path: a slow push while a line is up, then an even glide that arrives as the next line lands."""
        j = max(0, sum(1 for c in self.cuts[:len(self.views)] if i >= c) - 1); a = self.views[j].copy(); t0 = self.cuts[j]; nxt = self.cuts[j + 1] if j + 1 < len(self.cuts) else self.n; far = j + 1 < len(self.views)
        hold = lambda v, t: v + (0, 0, (-.02 if self.st[j].get('whole') else -.045) * t / FPS / 3.5, 0, 0); v = hold(a, i - t0)
        if far:
            b = self.views[j + 1]; fly = min(int(1.35 * FPS), int((nxt - t0) * .45)); u = ease((i - (nxt - fly)) / float(fly))
            if u > 0: d = np.hypot(*(b[:2] - v[:2])) / (W * math.exp(max(v[2], b[2]))); v = v + (b - v) * u; v[2] += min(.4, .2 * d) * math.sin(math.pi * u) ** 2       # a long way: the camera leans back on the way there
        s = min(math.exp(v[2]), self.iw / W); v[2] = math.log(s); v[1] = max(v[1], v[3] * s); v[0] = np.clip(v[0], W / 2 * s, self.iw - W / 2 * s) if W * s < self.iw else self.iw / 2
        return v, j

    def look(self, i):
        v, j = self.camera(i); s = math.exp(v[2]); lvl = max(0, min(len(self.pyr) - 1, int(math.floor(math.log2(max(1.0, s)))))); f = 2.0 ** lvl
        M = np.float32([[s / f, 0, (v[0] - W / 2 * s) / f], [0, s / f, (v[1] - v[3] * s) / f]]); get = lambda p: cv2.warpAffine(p[lvl], M, (W, H), flags=(cv2.INTER_CUBIC if s < 1 else cv2.INTER_LINEAR) | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        o = get(self.pyr)
        if self.tinted:
            k = next(q for q, x in enumerate(self.st) if x.get('violet')); a = ease((i - self.cuts[k] - 6) / 26.0) * (1 - ease((i - self.cuts[k + 1] + 34) / 30.0))
            if a > 0: o = cv2.addWeighted(o, 1 - a, get(self.tinted), a, 0)
        y0, y1 = v[3] - v[1] / s, v[3] + (self.ih - v[1]) / s                                        # where the picture ends on screen: round it, its own colours out of focus
        if y0 > 0 or y1 < H:
            yy = np.arange(H, dtype=np.float32)[:, None, None]; m = np.clip(yy - y0 + .5, 0, 1) * np.clip(y1 - yy + .5, 0, 1); o = np.clip(o * m + self.back * (1 - m), 0, 255).astype(np.uint8)
        g = cv2.GaussianBlur(cv2.cvtColor(o, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.3); g -= cv2.GaussianBlur(cv2.resize(cv2.resize(g, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (W, H)), (0, 0), 6); gx, gy = cv2.Sobel(g, 5, 1, 0) / 8, cv2.Sobel(g, 5, 0, 1) / 8
        yy = np.arange(H, dtype=np.float32)[:, None, None]; shade = 1 - .55 * np.clip((yy - v[4]) / 420, 0, 1) - .2 * np.clip((yy - 1480) / 400, 0, 1)
        th = 2.3 + 2 * math.pi * i / self.n; lit = np.clip(1 - .026 * (gx * math.cos(th) + gy * math.sin(th)), .72, 1.4)[..., None]; return np.clip(o.astype(np.float32) * lit * shade, 0, 255)[..., ::-1].astype(np.uint8), j

    def words(self, im, t, y, size, a, face='Figtree.ttf'):
        """White words with a soft dark round them."""
        if a <= 0: return im
        f = fit(t, face, size, 900); lay = Image.new('L', (W, H), 0); ImageDraw.Draw(lay).multiline_text((W / 2, y), t, font=f, fill=255, anchor='mm', align='center', spacing=14); box = (0, int(y) - 200, W, int(y) + 200); lay = lay.crop(box); sh = np.asarray(lay.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(7)), np.float32) / 255
        k = np.asarray(lay, np.float32) / 255 * a; o = np.asarray(im).copy(); p = o[box[1]:box[3]].astype(np.float32); p *= (1 - np.clip(sh * 1.5, 0, .82) * a)[..., None]; p += (255 - p) * k[..., None]; o[box[1]:box[3]] = p; return o

    def raw(self, i):
        o, j = self.look(i); q = self.st[j]; t = i - self.cuts[j]; end = self.cuts[j + 1]
        if i >= self.cuts[-1]:
            a = ease((i - self.cuts[-1]) / 10.0); o = self.words(o, self.w['title'], 1480, 60, a); o = self.words(o, '%s, %s · %s' % (self.w['artist'], self.w['date'], self.w['museum']), 1532, 34, a)
        else: o = self.words(o, q['say'], q['ty'], 66, (1 if j == 0 else ease((t + 5) / 8.0)) * (1 - ease((i - end + 24) / 9.0)))
        return self.words(o, self.credit, 1612, 24, .8, 'DejaVuSansMono-Bold.ttf')

    def frame(self, i):
        o = self.raw(i)
        if i >= self.n - TAIL:
            if self.first is None: self.first = self.raw(0).astype(np.float32)
            o = loopend.turn(o, self.first, (i - (self.n - TAIL) + 1) / (TAIL + 1.0))
        return o


# the man and his coat, as shares of the picture: what is outside is background
FIGURE = [(.0, .69), (.13, .84), (.17, .80), (.215, .66), (.34, .575), (.37, .53), (.33, .43), (.29, .31), (.285, .265), (.315, .20), (.335, .13), (.37, .065), (.46, .05), (.57, .06), (.68, .12), (.77, .20), (.775, .24), (.755, .33), (.745, .40), (.715, .45), (.755, .50), (.79, .57), (1.0, .69), (1.0, 1.0), (.0, 1.0)]


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); F = Film(song_dir, seed)
    if '--frames' in sys.argv:
        ims = [cv2.resize(F.frame(min(F.n - 1, int(x)) if int(x) >= 0 else F.n + int(x)), (360, 640), interpolation=cv2.INTER_AREA) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; ims += [ims[0] * 0] * (-len(ims) % 6)
        cv2.imwrite(out, np.vstack([np.hstack(ims[a:a + 6]) for a in range(0, len(ims), 6)])[..., ::-1]); print('sheet', out, 'frames', F.n, 'lines', F.cuts, 'song', round(F.t0, 2), round(F.drop, 2)); return
    vid = out[:-4] + '.v.mp4'; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'), '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    for i in range(F.n):
        p.stdin.write(F.frame(i).tobytes())
        if i % 150 == 0: print(i, '/', F.n, flush=True)
    p.stdin.close(); p.wait()
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-ss', '%.4f' % F.t0, '-t', '%.4f' % (F.n / FPS), '-i', PT.master_of(song_dir), '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-af', 'afade=t=in:d=0.03,afade=t=out:st=%.3f:d=0.35' % (F.n / FPS - .35), '-movflags', '+faststart', out]); os.remove(vid)
    if r.returncode: sys.exit('mux failed')
    rec = dict(K.record(), own_credit=True, plan=dict(t0=round(F.t0, 3), t1=round(F.t0 + F.dur, 3), drop=round(F.drop, 3), painting='%s, %s, %s' % (F.w['title'], F.w['artist'], F.w['date']), lines=[q['say'].replace('\n', ' ') for q in F.st])); json.dump(rec, open(out[:-4] + '.json', 'w'), ensure_ascii=False); print('done', out, K.record()['knobs'])


if __name__ == '__main__': main()
