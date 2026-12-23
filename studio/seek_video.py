#!/usr/bin/env python3
"""zoom.into.art, style `seek`: find it before the camera has gone past (2026-12-22).

    python studio/seek_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]        (CQ_WINDOW="t0,t1")

Why: 43 dives (`zoom`) did 133 views a post and none passed 214. Their first frame is a painting with nothing asked of
you, and what the camera ends on was picked by a computer. What breaks out on the network has ONE thing to look for.
Here a crowded painting fills the screen from frame 0 under a plain order ("find the knight putting a bell on a cat"),
the camera crosses it once, and three rounds go by, each from the side the last one ended on, each thing out of sight
when its round starts. Nothing is ever circled or shown again: the answer is that you saw it. A round is a whole number
of the song's bars. Ends on the whole painting with its name; loops.

What to look for, where it stands and where that was checked: studio/detail/seek.json. The picture is `detail`'s own file
(the art-library release). Knobs: set (which three: the subject), work."""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import detail_video as D
K, audio, cv2 = D.K, D.audio, D.cv2
W, H, FPS = D.W, D.H, D.FPS
CARD = 228                                  # the question's card starts here: under Instagram's header
ROUND, END = 5.4, 2.6                      # seconds a round and the name want, before they are put on bar lines


def works():
    with open(os.path.join(HERE, 'detail', 'seek.json'), encoding='utf-8') as f: return json.load(f)['works']


def sets(): return {'%s%d' % (w['key'], k + 1): (w, s) for w in works() for k, s in enumerate(w['sets'])}


class Video(D.Video):
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); menu = sets()
        self.id = K.pick('set', list(menu), random.Random(seed)); self.work, ids = menu[self.id]
        by = {t['id']: t for t in self.work['things']}; self.things = [by[i] for i in ids]
        p = D.ready(self.work['key'])
        if not p: print('skip: the art library has no %s yet: run the art workflow' % self.work['key'], flush=True); sys.exit(3)
        with open(os.path.join(song_dir, 'song.json')) as f: song = json.load(f)
        at = lambda b: float(audio.time_of_beat(song, b)); b0 = int(math.ceil(audio.beat_of_time(song, t0) / 4 - 1e-6)) * 4; self.t0 = at(b0); bar = at(b0 + 4) - self.t0
        r, e = max(1, round(ROUND / bar)), max(1, round(END / bar)); marks = [at(b0 + 4 * r * k) - self.t0 for k in range(1, 4)]
        self.cuts = [int(round(m * FPS)) for m in marks]; self.t1 = at(b0 + 4 * (3 * r + e)); self.n = int(round((self.t1 - self.t0) * FPS))
        a = audio.load(self.slug, self.t0, self.t1); self.kick = audio.hits([k for k in a['kicks'] if 0 <= k < self.n], self.n, 7.0)
        img = cv2.imread(p, cv2.IMREAD_COLOR); self.ih, self.iw = img.shape[:2]; self.pyr = [img]
        while max(self.pyr[-1].shape[:2]) > 700: self.pyr.append(cv2.pyrDown(self.pyr[-1]))
        sm = self.pyr[-1]; s = max(W / sm.shape[1], H / sm.shape[0]) * 1.1; bg = cv2.resize(sm, None, fx=s, fy=s); y, x = (bg.shape[0] - H) // 2, (bg.shape[1] - W) // 2
        self.bg = cv2.GaussianBlur(bg[y:y + H, x:x + W], (0, 0), 38).astype(np.float32) * .38
        self.s = self.ih / H * .985; half = W / 2 * self.s; self.ends = (half / self.iw, 1 - half / self.iw)      # the picture's height fills the screen
        self.left = self.things[0]['x'] > .5                                                 # the first thing is at the far side
        self.credit = 'song: %s, by %s' % (song.get('title', self.slug), song.get('artist', 'Close Quarters'))

    def sides(self, j):
        """(from, to) of round j's crossing, as shares of the picture's width."""
        a, b = self.ends if self.left == (j % 2 == 0) else self.ends[::-1]; return a, b

    def view_x(self, i):
        j = sum(1 for c in self.cuts if i >= c); lo = self.cuts[j - 1] if j else 0; hi = self.cuts[min(j, 2)]
        if j > 2: return None, j
        u = (i - lo) / max(1, hi - lo); hold = .14; u = min(1.0, max(0.0, (u - hold) / (1 - hold - .03)))                  # read first, then the camera goes
        v = u + .035 * math.sin(2 * math.pi * u - math.pi) if 0 < u < 1 else u; a, b = self.sides(j); return a + (b - a) * v, j

    @staticmethod
    def card(t):
        """The question's rows, as even as they can be, and their font."""
        f = D.font('Montserrat-ExtraBold.ttf', 82); ws = ('find ' + t['find']).split(); best = None
        for m in range(1 << (len(ws) - 1)):
            rows, cur = [], [ws[0]]
            for k in range(1, len(ws)):
                if m >> (k - 1) & 1: rows.append(' '.join(cur)); cur = []
                cur.append(ws[k])
            rows.append(' '.join(cur)); wide = max(f.getlength(r) for r in rows)
            if wide <= 890 and (best is None or (len(rows), wide) < best[:2]): best = (len(rows), wide, rows)
        return best[2], f

    def raw(self, i):
        x, j = self.view_x(i); k = float(self.kick[min(i, self.n - 1)])
        if j > 2:
            cam = self.cam(self.iw / 2, self.ih / 2, max(self.iw / 1000.0, self.ih / 1150.0)); img = self.picture(cam); im = Image.fromarray(np.clip(img[..., ::-1], 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); w = self.work
            self.words(im, w['last'], 300, 66)
            d.text((W / 2, 1330), w['title'], font=self.fitted('Fraunces.ttf', 68, w['title']), fill=(250, 246, 236), anchor='mm', stroke_width=3, stroke_fill=(12, 10, 12))
            s = '%s, %s · %s' % (w['artist'], w['date'], w['museum']); d.text((W / 2, 1396), s, font=self.fitted('Figtree.ttf', 36, s), fill=(226, 220, 208), anchor='mm')
            d.text((W / 2, 1456), self.credit, font=D.font('Figtree.ttf', 30), fill=(214, 208, 198), anchor='mm'); return np.asarray(im)
        cam = self.cam(x * self.iw, D.CY * self.s + self.ih * .0075, self.s); cam = (cam[0], cam[1] / (1 + .008 * k)); im = Image.fromarray(np.clip(self.picture(cam)[..., ::-1], 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im, 'RGBA')
        t = self.things[j]; lo = self.cuts[j - 1] if j else 0; since = i - lo; pop = 1.0 if j == 0 else D.ease(since / 6)
        rows, f = self.card(t); y0 = CARD - int(60 * (1 - pop)); y1 = y0 + 40 + len(rows) * 94
        d.rounded_rectangle((50, y0, 1030, y1 + 26), 34, fill=(255, 252, 244, 255))
        for q, row in enumerate(rows): d.text((W / 2, y0 + 66 + 94 * q), row, font=f, fill=(20, 16, 18), anchor='mm')
        left = 1 - since / (self.cuts[j] - lo)                                                # three bars, one a round: the running one empties
        for q in range(3):
            x0 = 90 + 306 * q; d.rounded_rectangle((x0, y1, x0 + 288, y1 + 10), 5, fill=(222, 214, 200)); full = 1 if q > j else 0 if q < j else left
            if full > .02: d.rounded_rectangle((x0, y1, x0 + max(10, 288 * full), y1 + 10), 5, fill=(214, 52, 40))
        return np.asarray(im)


if __name__ == '__main__':
    w_ = os.environ.get('CQ_WINDOW'); t0_, t1_ = (float(x) for x in w_.split(',')) if w_ else (30.0, 50.0)
    Video(sys.argv[1], int(sys.argv[2]), t0_, t1_).render(sys.argv[3])
