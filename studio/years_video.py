#!/usr/bin/env python3
"""vintage.media.archive, style `years`: film from before 1931, one year a cut, in our own frame.

    python studio/years_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/years_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

The page was paused on 2026-11-27 for Instagram's originality notice: it posted old prints as they were. This style
does not repost a film, it builds a sequence of its own out of short pieces of many: the public-domain films of the
footage library (theme `silent`, published 1905-1930, studio/footage.py), one film per year, in order of year, a cut
every two beats (four if the song is fast), so 1905 runs up to 1929 across the clip. Ours: the layout (a projector
gate with sprocket strips, a year counter whose digits roll over on each cut, a museum label under the picture with
the film's real title, year and source), the grade (tint, contrast, grain, flicker, weave and dust, made in code), the
order and the timing. The year and title on screen are the library's record of that film (index.json), nothing else.

Knobs: tint (silver, sepia, cyan: the tinted-stock blue), gate (strip, card). Never a film the page has shown
(CQ_USED); exits 3 with fewer than 5 years free or a stretch under 10 s. CQ_FOOTAGE_NOPULL=1 reads only the clips
already in studio/footage/cache (a cloud session cannot pull the whole library).
"""
import json, math, os, random, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import footage as FT
import used as _used

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
FADE = 9; NO_VIDEO = 3
PW, PH = 920, 690                                   # the picture (4:3)
PX, PY = (W - PW) // 2, 612
BG = (20, 19, 18); CREAM = (240, 232, 214); DIM = (150, 142, 128)
TINTS = {'silver': ((10, 10, 12), (236, 234, 228)), 'sepia': ((30, 20, 12), (244, 226, 192)), 'cyan': ((8, 22, 34), (196, 226, 236))}


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def clips():
    idx = json.load(open(FT.INDEX)).get('clips', [])
    if os.environ.get('CQ_FOOTAGE_NOPULL'):
        have = [e for e in idx if os.path.exists(os.path.join(FT.CACHE, e['asset']))]
    else: have = FT.pull(themes=('silent',))
    return [e for e in have if e.get('theme') == 'silent' and e.get('year') and int(e['year']) <= 1930]



def clean_title(t):
    """An archive record's title as a museum label would give it: no cast lists, alternative names or brackets."""
    t = re.sub(r'\s+(starring|featuring|with)\s+.*$', '', t, flags=re.I)
    t = re.sub(r'\s+(AKA|a\.k\.a\.)\s+.*$', '', t, flags=re.I)
    t = re.sub(r'\s*\(\s*\d{4}\s*\)', '', t).strip()
    t = t.strip('[]').strip().strip('"\u201c\u201d').strip()
    t = re.sub(r'^(Charlie Chaplin|Buster Keaton|Harold Lloyd)\'s\s+', '', t)
    return t.strip().strip('"\u201c\u201d') or 'Untitled'

class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0 = t0; self.seed = seed
        r = random.Random(seed); song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.tint = K.pick('tint', ['sepia', 'sepia', 'silver', 'cyan'], r)
        self.gate = K.pick('gate', ['strip', 'card'], r)
        U = _used.load()
        free = [e for e in clips() if not _used.seen(U, e['key'])]
        by = {}
        for e in free: by.setdefault(int(e['year']), []).append(e)
        if len(by) < 5: print('skip: only %d years of unseen film' % len(by)); sys.exit(NO_VIDEO)
        a = audio.load(self.slug, t0, min(t1, t0 + 18.0)); self.n = n = a['n']
        if n < 10 * FPS: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(NO_VIDEO)
        self.t1 = t0 + n / FPS
        beats = [f for b, f in a['beats'] if f >= 0]
        per = 2 if a['spb'] >= 0.42 else 4                                 # a cut every ~0.8-1.6 s
        cuts = [0] + [int(round(f)) for f in beats[per::per] if f < n - 0.8 * FPS]
        years = sorted(by)
        k = min(len(cuts), len(years))
        if k < len(cuts):                                                  # more cuts than years: hold each year longer
            step = len(cuts) / k; cuts = [cuts[int(j * step)] for j in range(k)]
        pick_years = [years[int(round(j * (len(years) - 1) / max(1, k - 1)))] for j in range(k)]
        pick_years = sorted(set(pick_years)); k = len(pick_years); cuts = cuts[:k]
        rr = random.Random(seed * 3 + 1)
        self.segs = []
        for j, y in enumerate(pick_years):
            e = max(by[y], key=lambda c: c.get('motion', 0) + rr.uniform(0, 2))
            start = cuts[j]; end = cuts[j + 1] if j + 1 < k else n
            self.segs.append(dict(year=y, clip=e, f0=start, f1=end, off=rr.uniform(0, 3.0)))
        self.kick = audio.hits(a['kicks'], n, decay=8.0) if len(a.get('kicks', [])) else np.zeros(n)
        self.title = song.get('title', self.slug); self.credit = '♪ %s – Close Quarters' % self.title
        self.caps = {}
        Y, X = np.mgrid[0:PH, 0:PW].astype(np.float32)
        self.vig = np.clip(1 - 0.6 * (((X - PW / 2) / (PW * 0.62)) ** 2 + ((Y - PH / 2) / (PH * 0.62)) ** 2), 0.3, 1)
        self.base = self.backdrop()

    # ------------------------------------------------------------ pictures
    def seg_at(self, i):
        for s in self.segs:
            if s['f0'] <= i < s['f1']: return s
        return self.segs[-1]

    def film_frame(self, s, i):
        """The clip's frame for video frame i, grey, at the picture's size (sequential reads, seeks only when asked out of order)."""
        path = os.path.join(FT.CACHE, s['clip']['asset'])
        cap, pos, fps = self.caps.get(path, (None, -1, 24.0))
        if cap is None:
            cap = cv2.VideoCapture(path); fps = cap.get(cv2.CAP_PROP_FPS) or 24.0; pos = -1
        want = int((s['off'] + (i - s['f0']) / FPS) * fps)
        if want != pos + 1: cap.set(cv2.CAP_PROP_POS_FRAMES, want); pos = want - 1
        ok, fr = cap.read()
        if not ok:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0); ok, fr = cap.read(); want = 0
        self.caps[path] = (cap, want, fps)
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY) if ok else np.zeros((480, 640), np.uint8)
        h, w = g.shape; ar = PW / PH                                       # fill the 4:3 gate
        if w / h > ar: cw = int(h * ar); g = g[:, (w - cw) // 2:(w - cw) // 2 + cw]
        else: ch = int(w / ar); g = g[(h - ch) // 2:(h - ch) // 2 + ch]
        return cv2.resize(g, (PW, PH), interpolation=cv2.INTER_LINEAR)

    def grade(self, g, i, s):
        rng = np.random.RandomState((self.seed * 7919 + i) % 2**32)
        x = g.astype(np.float32) / 255
        x = np.clip((x - 0.06) / 0.88, 0, 1); x = x * x * (3 - 2 * x) * 0.75 + x * 0.25       # an S curve: deeper blacks
        x *= 1 + 0.04 * math.sin(i * 2.3) + rng.uniform(-0.025, 0.025)                        # flicker
        gr = cv2.resize(rng.normal(0, 1, (PH // 3, PW // 3)).astype(np.float32), (PW, PH))
        x += gr * 0.035
        for _ in range(rng.randint(0, 3)):                                                     # dust
            cv2.circle(x, (rng.randint(PW), rng.randint(PH)), rng.randint(1, 5), float(rng.rand() < 0.5), -1, cv2.LINE_AA)
        if rng.rand() < 0.25: xx = rng.randint(PW); x[:, xx:xx + 2] = x[:, xx:xx + 2] * 0.6 + 0.4  # a scratch
        x *= self.vig
        flash = max(0.0, 1 - (i - s['f0']) / 3.0) if s['f0'] > 0 else 0.0                     # the splice flashes
        x = x * (1 - 0.5 * flash) + 0.5 * flash
        lo, hi = (np.array(v, np.float32) for v in TINTS[self.tint])
        return (lo + (hi - lo) * np.clip(x, 0, 1)[..., None]).astype(np.uint8)

    def backdrop(self):
        f = np.empty((H, W, 3), np.uint8); f[:] = BG
        rng = np.random.RandomState(5); tex = cv2.GaussianBlur(rng.normal(0, 1, (H // 4, W // 4)).astype(np.float32), (0, 0), 1.2)
        f = np.clip(f.astype(np.float32) + cv2.resize(tex, (W, H))[..., None] * 4, 0, 255).astype(np.uint8)
        if self.gate == 'strip':                                            # the film strip: black stock, sprocket holes
            cv2.rectangle(f, (PX - 70, PY - 40), (PX + PW + 70, PY + PH + 40), (8, 8, 8), -1)
            for y in range(PY - 30, PY + PH + 30, 46):
                for x in (PX - 50, PX + PW + 22):
                    cv2.rectangle(f, (x, y), (x + 28, y + 26), (52, 50, 46), -1, cv2.LINE_AA)
        else:                                                               # a museum mat
            cv2.rectangle(f, (PX - 34, PY - 34), (PX + PW + 34, PY + PH + 34), CREAM, -1)
            cv2.rectangle(f, (PX - 6, PY - 6), (PX + PW + 6, PY + PH + 6), (60, 56, 50), 2, cv2.LINE_AA)
        return f

    # ------------------------------------------------------------ type
    def counter(self, d, i, s):
        """The year, its digits rolling over from the last year on the cut."""
        j = self.segs.index(s); prev = self.segs[j - 1]['year'] if j else s['year']
        u = min(1.0, (i - s['f0']) / 7.0); u = 1 - (1 - u) ** 3
        f = font('Anton-Regular.ttf', 176); a, b = str(prev), str(s['year'])
        cw = max(d.textlength(c, font=f) for c in '0123456789') * 0.92
        x0 = (W - cw * 4) / 2; y = -14                                      # in the band's own coordinates
        for k in range(4):
            if a[k] == b[k] or j == 0: d.text((x0 + k * cw + (cw - d.textlength(b[k], font=f)) / 2, y), b[k], font=f, fill=CREAM)
            else:
                dy = 226 * u
                d.text((x0 + k * cw + (cw - d.textlength(a[k], font=f)) / 2, y - dy), a[k], font=f, fill=CREAM + (int(255 * (1 - u)),))
                d.text((x0 + k * cw + (cw - d.textlength(b[k], font=f)) / 2, y + 226 - dy), b[k], font=f, fill=CREAM + (int(255 * u),))

    def text(self, im, i, s):
        d = ImageDraw.Draw(im, 'RGBA')
        f = font('BarlowCondensed-Medium.ttf', 40); y0, y1 = self.segs[0]['year'], self.segs[-1]['year']
        line = 'FILM, ONE YEAR A CUT  ·  %d–%d' % (y0, y1)
        d.text(((W - d.textlength(line, font=f)) / 2, 268), line, font=f, fill=DIM)
        band = Image.new('RGBA', (W, 226), BG + (255,)); self.counter(ImageDraw.Draw(band, 'RGBA'), i, s)
        im.paste(band, (0, 330))                                            # the rolling digits stay inside the band
        e = s['clip']; t = re.sub(r'\s*[\(\[]?\b1[89]\d\d\b[\)\]]?\s*$', '', e['title'].strip()).strip().strip('"')
        t = clean_title(t)
        ft = font('Fraunces.ttf', 36); room = PW - 120 - 48                # inside the label, with margins
        while d.textlength(t, font=ft) > room and ft.size > 26: ft = font('Fraunces.ttf', ft.size - 2)
        while d.textlength(t, font=ft) > room and ' ' in t: t = t.rsplit(' ', 1)[0].rstrip(',:;-–/') + '…'
        src = '%s · public domain (%d)' % ('Library of Congress' if e.get('source') == 'loc' else 'Internet Archive', s['year'])
        fs = font('Figtree.ttf', 26)
        ly = PY + PH + 70
        d.rounded_rectangle((PX + 60, ly, PX + PW - 60, ly + 104), 10, fill=CREAM + (255,))
        d.text(((W - d.textlength(t, font=ft)) / 2, ly + 14), t, font=ft, fill=(30, 28, 26))
        d.text(((W - d.textlength(src, font=fs)) / 2, ly + 62), src, font=fs, fill=(96, 90, 82))
        if self.credit:
            dv = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
            fc = ImageFont.truetype(dv, 26) if os.path.exists(dv) else font('Figtree.ttf', 26)
            txt = self.credit if os.path.exists(dv) else self.credit.replace('♪ ', '')
            d.text(((W - d.textlength(txt, font=fc)) / 2, 1500), txt, font=fc, fill=DIM)

    def frame_raw(self, i):
        s = self.seg_at(i); f = self.base.copy()
        pic = self.grade(self.film_frame(s, i), i, s)
        rng = np.random.RandomState((self.seed + i * 31) % 2**32)
        dx, dy = int(rng.randint(-2, 3)), int(rng.randint(-2, 3)) + int(round(3 * float(self.kick[min(i, self.n - 1)])))   # gate weave, a jolt on the kick
        f[PY + dy:PY + dy + PH, PX + dx:PX + dx + PW] = pic
        im = Image.fromarray(f)
        self.text(im, i, s)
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
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', [(s['year'], s['f0']) for s in self.segs]); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '20'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record()
        rec['segments'] = [[s['clip']['key'], round(s['clip'].get('start', 0) + s['off'], 2), round(s['clip'].get('start', 0) + s['off'] + (s['f1'] - s['f0']) / FPS, 2)] for s in self.segs]
        rec['plan'] = dict(years=[s['year'] for s in self.segs], seconds=round(self.n / FPS, 2))
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'years', look=dict(cy=1512))

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 48.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
