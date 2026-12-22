#!/usr/bin/env python3
"""The notes pages, styles sign_him / sign_college / sign_her / sign_date: the line is on a real-looking thing, and the
thing moves to give you the rest of it.

    python studio/sign_him_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]        (CQ_WINDOW="t0,t1")

2026-12-21. A line on a gradient does 85-216 views on these pages whatever it says. The text posts that travel put the
words on a thing, hide some of them, clear by 2-3.5 s, and let the picture be half of the joke (scout notes). Ours:

    him      paint marker on a skateboard's grip. The board kickflips by itself and lands with the answer on it
    college  chalk on a lecture hall's sliding board. The front board goes up; the sting was behind it
    her      the sign over a supermarket aisle. It turns round on its chains; the back is honest
    date     a motel's letter board at dusk. A truck goes by; now it says something else

The things are Blender/Cycles renders made once (studio/signs/plates.py): an empty surface, and the same frames with the
surface covered in ink. Here the words choose between the two, so the paint takes the scene's light, shadow and motion
blur, and a new line costs seconds. The landing is on a beat about 2.2 s in; the last move brings frame 0 back, so it
loops. No song name, no end card. Bank: studio/notes/signs.json. Knobs: sign (which pair), hue (the ink).
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K

PAGE = 'him'
W, H, FPS = 1080, 1920, 30
HIT, READ, LENGTH = 2.2, 2.9, 6.8                  # s: the thing has moved; the least time the sting stands; about how long in all
# scene, the frame of the move that is the hit, font, line pitch, how the answer's colour may differ
LOOK = {'him': ('deck', 18, 'PermanentMarker-Regular.ttf', 1.06), 'college': ('chalk', 19, 'CoveredByYourGrace.ttf', .92),
        'her': ('aisle', 10, 'BarlowCondensed-Bold.ttf', 1.12), 'date': ('motel', 10, 'Anton-Regular.ttf', 1.25)}
HUE = {'white': (1, 1, 1), 'yellow': (1, .84, .22), 'pink': (1, .52, .66), 'blue': (.55, .82, 1)}
HUES = {'him': ['white', 'yellow', 'pink'], 'college': ['white', 'yellow', 'pink', 'blue'], 'her': ['yellow', 'white'], 'date': ['red', 'black']}


def bank(page):
    with open(os.path.join(HERE, 'notes', 'signs.json'), encoding='utf-8') as f: rows = json.load(f)[page]
    return {'%s%d' % (page, k + 1): r for k, r in enumerate(rows)}


def breaks(text):
    """Every way to break a line into rows: '|' fixes them."""
    if '|' in text: return [text.split('|')]
    w = text.split(); out = []
    for m in range(1 << (len(w) - 1)):
        rows, cur = [], [w[0]]
        for k in range(1, len(w)):
            if m >> (k - 1) & 1: rows.append(' '.join(cur)); cur = []
            cur.append(w[k])
        out.append(rows + [' '.join(cur)])
    return out


def quad(q): return np.float32(q)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); r = random.Random(seed); self.rng = np.random.default_rng(seed)
        self.scene, hit, font, self.pitch = LOOK[PAGE]; self.font = os.path.join(REPO, 'fonts', font); self.plates()
        song = json.load(open(os.path.join(song_dir, 'song.json'))); at = lambda b: float(audio.time_of_beat(song, b))
        b0 = int(math.ceil(audio.beat_of_time(song, t0) / 4 - 1e-6)) * 4; self.t0 = at(b0)
        done = min((at(b0 + k) - self.t0 for k in range(1, 40)), key=lambda t: abs(t - HIT)); self.go = max(1, int(round(done * FPS)) - hit)          # the move's first frame
        need = (self.go + self.N) / FPS + READ
        ends = [at(b0 + 4 * k) - self.t0 for k in range(1, 14)]; ends = [e for e in ends if e >= need + self.N / FPS] or ends[-1:]
        end = min(ends, key=lambda e: abs(e - LENGTH)); self.t1 = self.t0 + end; self.n = int(round(end * FPS)); self.back = self.n - self.N
        a = audio.load(self.slug, self.t0, self.t1); self.kick = audio.hits([k for k in a['kicks'] if 0 <= k < self.n], self.n, 6.0); self.hit = self.go + hit
        rows = bank(PAGE); self.id = K.pick('sign', list(rows), r); self.setup, self.sting = rows[self.id]
        self.hue = K.pick('hue', HUES[PAGE], r, weights={'him': [3, 2, 1], 'college': [3, 2, 1, 1], 'her': [3, 1], 'date': [3, 1]}[PAGE])
        self.A, self.B = self.paint(self.setup, 'a', 'white' if PAGE != 'date' else 'black'), self.paint(self.sting, 'a' if PAGE != 'college' else 'b', self.hue)
        if PAGE == 'college': self.old = self.leftovers()
        self.still = {}

    def plates(self):
        d = os.environ.get('CQ_SIGN_PLATES') or os.path.join(HERE, 'signs'); self.meta = json.load(open(os.path.join(d, self.scene + '.json'))); self.N = self.meta['frames']
        cap = cv2.VideoCapture(os.path.join(d, self.scene + '.mp4')); fs = []
        while True:
            ok, f = cap.read()
            if not ok: break
            fs.append(f[..., ::-1] if f.shape[1] == W else cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC)[..., ::-1])
        cap.release(); need = self.N + len(self.meta['ink'])
        if len(fs) != need: sys.exit('plates %s: %d frames, not %d' % (self.scene, len(fs), need))
        self.base = fs[:self.N]; self.ink = dict(zip(self.meta['ink'], fs[self.N:]))

    # ------------------------------------------------------------ the words, flat
    def paint(self, text, panel, hue):
        """(mask, colour, corners in the texture): the words as a texture the size the panel has on screen."""
        q = quad(self.meta['panels'][panel][0][self.meta['sub'] // 2]); w = int(np.hypot(*(q[1] - q[0])) * 1.3); h = int(np.hypot(*(q[3] - q[0])) * 1.3)
        rows, size, heads = self.fit(text, w, h); M = Image.new('L', (w, h), 0); C = np.zeros((h, w, 3), np.float32); C[:] = HUE.get(hue, (1, 1, 1))
        f = [ImageFont.truetype(self.font, s) for s in size]; tall = [s * self.pitch for s in size]; y = (h - sum(tall)) / 2
        if PAGE == 'date':                                            # the letters stand on the board's own rails: a row a bay, four bays
            bay = h / 4; cap = ImageFont.truetype(self.font, 100).getbbox('H', anchor='ls'); size = [min(s, int(bay * .80 / (-cap[1] / 100))) for s in size]; size = [min(size)] * len(size)
            f = [ImageFont.truetype(self.font, s) for s in size]; tall = [bay] * len(rows); y = bay * ((4 - len(rows)) // 2)
        for k, row in enumerate(rows):
            tone = HUE.get(hue, (1, 1, 1)); y0 = y
            if PAGE == 'her':
                x = w / 2; tone = HUE['yellow' if (k == 0 and heads) else 'white'] if hue == 'yellow' else HUE['white']
                ImageDraw.Draw(M).text((x, y + tall[k] * .80), row, font=f[k], fill=255, anchor='ms')
                if k == 0 and heads: y += size[0] * .20; ImageDraw.Draw(M).rectangle((w * .06, y + tall[0] * .86, w * .94, y + tall[0] * .86 + 7), fill=255)
            elif PAGE == 'date':
                # loose plastic letters on a rail: even slots, each a hair off
                wide = [f[k].getlength(c) + size[k] * .075 if c != ' ' else size[k] * .30 for c in row]; x = w / 2 - sum(wide) / 2
                for c, ww in zip(row, wide):
                    if c != ' ':
                        g = Image.new('L', (int(size[k] * 1.6), int(size[k] * 2)), 0); ImageDraw.Draw(g).text((size[k] * .8, size[k] * 1.45), c, font=f[k], fill=255, anchor='ms')
                        g = g.rotate(float(self.rng.normal(0, .9)), resample=Image.BICUBIC, center=(size[k] * .8, size[k] * 1.45)); at = (int(x + ww / 2 - size[k] * .8), int(y + bay - 7 - size[k] * 1.45 + self.rng.normal(0, .8)))
                        M.paste(255, at, g)
                    x += ww
            else:                                                     # by hand: every letter a touch crooked, rows climbing a little
                x = w / 2 - f[k].getlength(row) / 2; lean = self.rng.normal(-.6, .7)
                for j, c in enumerate(row):
                    if c != ' ':
                        g = Image.new('L', (int(size[k] * 1.8), int(size[k] * 2)), 0); ImageDraw.Draw(g).text((size[k] * .4, size[k] * 1.4), c, font=f[k], fill=255, anchor='ls', stroke_width=max(1, int(size[k] * (.012 if PAGE == 'him' else .02))), stroke_fill=255)
                        g = g.rotate(float(self.rng.normal(0, 2.0)), resample=Image.BICUBIC, center=(size[k] * .7, size[k] * 1.2)); xx = x + f[k].getlength(row[:j])
                        M.paste(255, (int(xx - size[k] * .4), int(y + tall[k] * .84 - size[k] * 1.4 - math.tan(math.radians(-lean)) * (xx - w / 2) + self.rng.normal(0, size[k] * .014))), g)
            C[max(0, int(y0)):] = tone; y += tall[k]
        m = np.asarray(M, np.float32) / 255
        if PAGE == 'him':                                             # marker on sandpaper: solid, broken at its edges and a little thin inside
            n = self.rng.normal(0, 1, m.shape).astype(np.float32); s = cv2.GaussianBlur(m, (0, 0), 1.6); m = np.clip((s - .47 + .10 * cv2.GaussianBlur(n, (0, 0), 1.1) * 2.2) * 4.5 + .4, 0, 1) * (.90 + .10 * np.clip(cv2.GaussianBlur(n, (0, 0), 5) * 9, -1, 1))
        if PAGE == 'college':                                         # chalk: the slate's grain shows through, streaked, dust around it
            n = cv2.GaussianBlur(self.rng.normal(0, 1, m.shape).astype(np.float32), (0, 0), 1.0) * 3.2; st = cv2.GaussianBlur(self.rng.normal(0, 1, m.shape).astype(np.float32), (0, 0), sigmaX=9, sigmaY=1.2) * 6
            m = np.clip(cv2.GaussianBlur(m, (0, 0), 1.3) * (.86 + .13 * n + .17 * st), 0, .97) + .055 * cv2.GaussianBlur(m, (0, 0), 16)
        return np.clip(m, 0, 1), C, quad([(0, 0), (w, 0), (w, h), (0, h)])

    def fit(self, text, w, h):
        """The break that lets the words be biggest: (rows, a size each, is the first row a head?)."""
        if PAGE == 'her':
            rows = text.split('|'); heads = len(rows) > 1; fn = lambda s: ImageFont.truetype(self.font, s); big = 330 if len(rows) < 3 else 250
            while big > 40 and fn(big).getlength(rows[0]) > w * .92: big -= 3
            small = min(int(big * (.96 if len(rows) > 2 else .74)), 200)
            while small > 40 and max([fn(small).getlength(x) for x in rows[1:]] + [0]) > w * .90: small -= 3
            while (big + small * (len(rows) - 1)) * self.pitch + big * .2 > h * .97: big -= 3; small = min(small, int(big * .86))
            return rows, [big] + [small] * (len(rows) - 1), heads
        best = None; f = ImageFont.truetype(self.font, 100); cap = {'him': 300, 'college': 330, 'date': 330}[PAGE]; full = w * (.93 if PAGE == 'college' else .97); even = 1.0 if PAGE == 'date' else 1.55
        for rows in breaks(text):
            if len(rows) > 6: continue
            fill = [full / (f.getlength(x) + (7.5 * len(x) if PAGE == 'date' else 0)) * 100 for x in rows]          # by hand, a short row is written bigger, up to half as big again
            low = min(fill); size = [min(q, low * even, cap) for q in fill]; k = min(1.0, h * .96 / (self.pitch * sum(size))); size = [q * k for q in size]
            score = sum(q * f.getlength(x) / 100 * q for q, x in zip(size, rows)) ** .5 + min(size) * 1.2 - 30 * sum(len(x) < 3 for x in rows)
            if best is None or score > best[0]: best = (score, rows, size)
        return best[1], [int(q) for q in best[2]], False

    def leftovers(self):
        """What the last class left on the board above, wiped with a dry eraser."""
        q = quad(self.meta['panels']['top'][0][3]); w, h = int(np.hypot(*(q[1] - q[0]))), int(np.hypot(*(q[3] - q[0]))); M = Image.new('L', (w, h), 0); d = ImageDraw.Draw(M); f = ImageFont.truetype(self.font, 96)
        for k, t in enumerate(['x(t) = A sin(wt + p)', 'lim  (1 + 1/n)^n = e', '2, 3, 5, 7, 11 ...  why?', 'dS = dQ / T']): d.text((40 + 47 * (k % 3), 24 + 128 * k), t, font=f, fill=255)
        m = np.asarray(M, np.float32) / 255; n = cv2.GaussianBlur(self.rng.normal(0, 1, m.shape).astype(np.float32), (0, 0), sigmaX=60, sigmaY=14) * 40
        return np.clip(cv2.GaussianBlur(m, (0, 0), 1.5) * .7 + cv2.GaussianBlur(m, (0, 0), sigmaX=22, sigmaY=5) * .7, 0, 1) * np.clip(.15 + .07 * n, .03, .30), np.ones((h, w, 3), np.float32), quad([(0, 0), (w, 0), (w, h), (0, h)])

    # ------------------------------------------------------------ the words, on the thing
    def lay(self, tex, corners):
        M = cv2.getPerspectiveTransform(tex[2], corners); return cv2.warpPerspective(tex[0], M, (W, H), flags=cv2.INTER_AREA), cv2.warpPerspective(tex[1], M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    @staticmethod
    def faces(q):
        """Is this side of the thing towards us? (its corners still run clockwise)"""
        a = q[1] - q[0]; b = q[3] - q[0]; return a[0] * b[1] - a[1] * b[0] > 40

    def sheet(self, k, first, second):
        """Plate k of the move with its words: `first` is what the thing says before it, `second` after."""
        P = self.meta['panels']; S = self.meta['sub']; m = np.zeros((H, W), np.float32); c = np.zeros((H, W, 3), np.float32); subs = range(S) if 0 < k else [S // 2]
        for q in subs:
            got = []
            if PAGE == 'him': got = [(first if k < 11 else second, P['a'][k][q], None)]
            elif PAGE == 'her': got = [(first, P['a'][k][q], None), (second, P['b'][k][q], None)]
            elif PAGE == 'college':
                cv = quad(P['cover'][k][q]); hide = lambda z: cv2.fillConvexPoly(z, np.int32(cv), 0)
                got = [(self.old, P['top'][k][q], hide), (second, P['b'][k][q], hide), (first, P['a'][k][q], None)]
            else:
                lead, trail = P['edge'][k][q][0][0], P['edge'][k][q][1][0]
                def left(z, x=lead): z[:, int(np.clip(x, 0, W)):] = 0
                def right(z, x=trail): z[:, :int(np.clip(x, 0, W))] = 0
                got = [(first, P['a'][k][q], left), (second, P['a'][k][q], right)]
            for tex, corners, cut in got:
                corners = quad(corners)
                if not self.faces(corners): continue
                a, b = self.lay(tex, corners)
                if cut: cut(a)
                m += a / len(subs); c += b * (a / len(subs))[..., None]
        c = c / np.maximum(m, 1e-4)[..., None]; m = np.clip(m, 0, 1)[..., None]; base = self.base[k].astype(np.float32)
        if PAGE == 'date':
            dark = np.float32([.035, .03, .03]); ink = np.where(self.which(k, first, second, P, S), base * (np.float32([.80, .035, .03]) if self.hue == 'red' else dark), base * dark)
        else: ink = np.minimum(self.inked(k, base) * {'her': 1.28, 'college': 1.14}.get(PAGE, 1.06), 250) * c
        return base * (1 - m) + ink * m

    def inked(self, k, base):
        """Plate k as if its surface were covered in ink: the inked frame, carried along with the surface and lit as the
        bare surface is lit now (their ratio, softened, so the grain of the bare surface does not print through)."""
        if k in self.ink: return self.ink[k].astype(np.float32)
        P = self.meta['panels']; mid = self.meta['sub'] // 2; out = np.zeros_like(base); soft = lambda f: cv2.GaussianBlur(cv2.resize(f, (W // 4, H // 4), interpolation=cv2.INTER_AREA).mean(-1), (0, 0), 7)
        for name in {'him': ('a',), 'her': ('a', 'b'), 'college': ('b', 'top', 'a')}[PAGE]:
            ref = max(self.ink) if name in ('b', 'top') and PAGE == 'college' else min(self.ink); q = quad(P[name][k][mid])
            if not self.faces(q): continue
            q0 = quad(P['a' if PAGE == 'her' else name][ref][mid]); grow = lambda z: z.mean(0) + (z - z.mean(0)) * 1.04; M = cv2.getPerspectiveTransform(grow(q0), grow(q))
            go = lambda f: cv2.warpPerspective(f.astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR); on = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(on, np.int32(grow(q)), 1)
            gain = cv2.resize(np.clip((soft(base) + 3) / (soft(go(self.base[ref])) + 3), .1, 1.5) ** .72, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
            out = np.where(on[..., None] > 0, go(self.ink[ref]) * gain, out)
        return np.clip(out, 0, 255)

    def which(self, k, first, second, P, S):
        """date: where the words now showing are the sting's (it may be red; the setup is always black)."""
        lead, trail = P['edge'][k][S // 2][0][0], P['edge'][k][S // 2][1][0]; z = np.zeros((H, W, 1), bool)
        if first is self.B: z[:, :int(np.clip(lead + 200, 0, W))] = True
        if second is self.B: z[:, int(np.clip(trail - 200, 0, W)):] = True
        return z

    def picture(self, i):
        if i < self.go: key = (0, 'A')
        elif i < self.go + self.N: key = (i - self.go, 'AB')
        elif i < self.back: key = (0, 'B') if PAGE != 'college' else (self.N - 1, 'AB')
        else: key = (i - self.back, 'BA') if PAGE != 'college' else (self.n - 1 - i, 'AB')
        if key not in self.still:
            k, w = key; f = self.sheet(k, *{'A': (self.A, self.B), 'AB': (self.A, self.B), 'B': (self.B, self.A), 'BA': (self.B, self.A)}[w])
            if (k not in (0, self.N - 1)): return f
            self.still[key] = f
        return self.still[key]

    def frame(self, i):
        """The picture through a hand-held phone: a slow drift that closes on the loop, a knock when the thing lands."""
        img = self.picture(i); p = 2 * math.pi * i / self.n; j = i - self.hit; k = math.exp(-j / 3.2) * (j >= 0) * {'him': 1.0, 'college': .5, 'her': .25, 'date': .6}[PAGE]
        dx = 5 * math.sin(p) + 2.5 * math.sin(3 * p + 1) - 2.5 * math.sin(1) + 9 * k * math.sin(j * 2.4); dy = 4 * math.sin(2 * p) + 2 * math.sin(5 * p) + 15 * k * math.cos(j * 2.1)
        a = math.radians(.12 * math.sin(p) + .25 * k * math.sin(j * 1.7)); z = 1.026 + .004 * float(self.kick[i]); M = np.float32([[z * math.cos(a), -z * math.sin(a), 0], [z * math.sin(a), z * math.cos(a), 0]])
        M[:, 2] = np.float32([W / 2 + dx, H / 2 + dy]) - M[:, :2] @ np.float32([W / 2, H / 2]); img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        g = np.random.default_rng(i % 11).normal(0, 3.0, (H // 2, W // 2)).astype(np.float32); return np.clip(img + cv2.resize(g, (W, H))[..., None], 0, 255).astype(np.uint8)

    def record(self):
        say = lambda t: t.replace('|', ' ' if PAGE != 'her' else ', ').lower()
        return dict(K.record(), plan=dict(caption=say(self.setup), sting=say(self.sting), scene=self.scene, page=PAGE, t0=self.t0, t1=self.t1, hit=self.hit / FPS))

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; sheet = Image.new('RGB', (360 * len(fs), 640))
            for j, f in enumerate(fs): sheet.paste(Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640), Image.LANCZOS), (360 * j, 0))
            sheet.save(out); print('sheet', out, self.record()['knobs'], self.record()['plan'], 'go', self.go, 'hit', self.hit, 'back', self.back, 'frames', self.n); return
        tmp, aud = out[:-4] + '.part.mp4', out[:-4] + '.m4a'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                              '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'), '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close()
        if p.wait(): sys.exit('encode failed')
        audio.audio_clip(self.slug, self.t0, self.t0 + self.n / FPS, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        with open(out[:-4] + '.json', 'w') as fh: json.dump(self.record(), fh)
        print('done', out, K.record()['knobs'])


def run():
    w = os.environ.get('CQ_WINDOW'); a, b = (float(x) for x in w.split(',')) if w else (20.0, 32.0)
    Video(sys.argv[1], int(sys.argv[2]), a, b).render(sys.argv[3])
