"""`bars` (campaign algo_races): The page's race, four sorting algorithms on the same shuffled numbers, two lanes a side. A lane takes steps of its sort
only on its own part's hits (and its bars stretch up on them); a side that is not heard stands grey with its sort where it was.
The sorts finish in the last section, one after another, and get their places as on the page. One white bar, sorted
along with the rest of its lane, stretches on every beat whatever its side is doing."""
import math, os, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from sideskins import PW, PH, REPO, OFF, height, at, shade, confetti

CAMPAIGN = 'algo_races'
# the race kit's `synth` page (studio/mathviz/kit.py THEMES): its paper, its lilac ink, Montserrat in lower case
THEME = dict(font='Montserrat-ExtraBold.ttf', wt=None, cap='Montserrat-ExtraBold.ttf', cwt=None, bg=(18, 8, 32), ink=(245, 235, 255), dim=(170, 150, 200), rule=(44, 22, 70), case='lower', px=1,
             palettes={'synth': ((255, 90, 220), (80, 220, 255)),        # the two ends of the page's bars: pink and cyan
                       'midnight': ((46, 196, 182), (255, 99, 146)),     # the kit's midnight accents
                       'dusk': ((150, 130, 255), (120, 235, 170))})      # the violet of a finished lane, and a green
SAYS = dict(open=('pick a side.', 'yours sorts only when lit.'), egg=('one bar on the {side}', 'never stopped.'), ask=('did you spot it', 'during the freeze?'))

HOT = (255, 200, 90)                                   # the two bars a sort is looking at (the kit's highlight)
PANEL, PANEL_OFF = (32, 22, 45), (20, 18, 26)          # a lane: the paper with 6 % of the ink; asleep, without its violet
MUTED, ASLEEP = (170, 150, 200), (92, 90, 108)


def bubble(a):
    n = len(a)
    for end in range(n - 1, 0, -1):
        moved = False
        for j in range(end):
            yield j, j + 1, False
            if a[j] > a[j + 1]: moved = True; yield j, j + 1, True
        if not moved: return


def selection(a):
    n = len(a)
    for i in range(n - 1):
        m = i
        for j in range(i + 1, n):
            yield m, j, False
            if a[j] < a[m]: m = j
        if m != i: yield i, m, True


def insertion(a):
    for i in range(1, len(a)):
        j = i
        while j > 0:
            yield j - 1, j, False
            if a[j - 1] <= a[j]: break
            yield j - 1, j, True; j -= 1


def shaker(a):
    lo, hi = 0, len(a) - 1
    while lo < hi:
        for j in range(lo, hi):
            yield j, j + 1, False
            if a[j] > a[j + 1]: yield j, j + 1, True
        hi -= 1
        for j in range(hi, lo, -1):
            yield j - 1, j, False
            if a[j - 1] > a[j]: yield j - 1, j, True
        lo += 1


ALGOS = {'bubble sort': bubble, 'selection sort': selection, 'insertion sort': insertion, 'cocktail shaker': shaker}


def trace(algo, values):
    """(every array the sort passes through, the two places it touched at each)."""
    a = list(values); states = [a[:]]; touch = [()]
    for i, j, swap in algo(a):                         # the generator reads `a` as it goes: swaps are made here
        if swap: a[i], a[j] = a[j], a[i]
        states.append(a[:]); touch.append((i, j))
    return np.array(states, np.int16), touch


class Skin:
    """Four lanes, two a side, as the page stacks them: name top left, steps top right, the bars on the lane's floor."""
    N = 18; X = ((12, 528), (552, 1068)); Y = ((8, 398), (412, 802)); TOP = 92; HOPPX = 22; EGGPX = 34

    def __init__(self, seed, cols, egg_side):
        self.cols = cols; self.seed = seed; r = random.Random(seed); N = self.N; want = 1 if egg_side == 'right' else 0
        values = list(range(1, N + 1)); r.shuffle(values)                          # the same shuffled numbers in every lane
        names = sorted(ALGOS); r.shuffle(names); late = [0.30, 0.46, 0.62, 0.80]; r.shuffle(late)
        self.f_name = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), 30); self.f_num = ImageFont.truetype(os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf'), 22)
        self.f_place = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), 62)
        self.lanes = []
        for side in (0, 1):
            for row in (0, 1):
                k = len(self.lanes); states, touch = trace(ALGOS[names[k]], values); (x0, x1), (y0, y1) = self.X[side], self.Y[row]
                self.lanes.append(dict(side=side, row=row, name=names[k], states=states, touch=touch, late=late[k], box=(x0, y0, x1, y1), egg=None,
                                       label=[self.tile(names[k], self.f_name, c, p) for c, p in ((ASLEEP, PANEL_OFF), (THEME['ink'], PANEL))]))
        # the white bar: a middling number in one lane of its side. In a top lane it must never pass under the countdown's
        # digit (the middle of the panel), so there only a number whose whole road through the sort keeps clear of it.
        row = r.choice([0, 1]); ln = next(l for l in self.lanes if l['side'] == want and l['row'] == row); S = ln['states']
        where = {v: np.argmax(S == v, axis=1) for v in range(1, N + 1)}; clear = (lambda ix: ix.max() <= N - 4) if want == 0 else (lambda ix: ix.min() >= 3)
        ok = [v for v in range(N // 3 + 1, 3 * N // 4 + 1) if row == 1 or clear(where[v])] or [v for v in range(2, N) if clear(where[v])]
        if not ok: ln = next(l for l in self.lanes if l['side'] == want and l['row'] == 1); S = ln['states']; where = {v: np.argmax(S == v, axis=1) for v in range(1, N + 1)}; ok = list(range(N // 3 + 1, 3 * N // 4 + 1))
        ln['egg'] = r.choice(ok); ln['eggix'] = where[ln['egg']]; self.e = ln
        t = (np.arange(1, N + 1) - 1) / (N - 1.0)
        self.ramp = [[tuple(int(lo + (hi - lo) * q) for lo, hi in zip(shade(tuple((a + b) // 2 for a, b in zip(c, (120, 96, 235))), 0.62), c)) for q in t] for c in cols]      # low numbers deeper and towards violet, high ones the side's colour
        self.grey = [tuple(int(a + (b - a) * q) for a, b in zip((33, 35, 49), (61, 64, 84))) for q in t]
        bg = np.zeros((PH, PW, 3), np.uint8); bg[:] = THEME['bg']
        for l in self.lanes: x0, y0, x1, y1 = l['box']; bg[y0:y1, x0:x1] = PANEL_OFF
        self.bg = bg; self._num = {}; self._tl = None; self._stamps = {}

    def tile(self, s, font, col, paper):
        im = Image.new('RGB', (int(font.getlength(s)) + 4, int(font.size * 1.42)), paper); ImageDraw.Draw(im).text((2, 0), s, font=font, fill=col)
        return np.asarray(im)

    def num(self, s, col, paper):
        key = (s, col, paper)
        if key not in self._num:
            if len(self._num) > 2500: self._num.clear()
            self._num[key] = self.tile(s, self.f_num, col, paper)
        return self._num[key]

    def stamp(self, place, col):
        """'1st' ... '4th' with a dark edge, as (rgb, alpha) ready to lay over the bars."""
        key = (place, col)
        if key not in self._stamps:
            s = {1: '1st', 2: '2nd', 3: '3rd'}.get(place, '%dth' % place); w = int(self.f_place.getlength(s)) + 16
            im = Image.new('RGBA', (w, 86), (0, 0, 0, 0)); ImageDraw.Draw(im).text((8, 4), s, font=self.f_place, fill=col + (255,), stroke_width=4, stroke_fill=(8, 10, 16, 255))
            a = np.asarray(im); self._stamps[key] = (a[..., :3].astype(np.float32), a[..., 3:].astype(np.float32) / 255.0)
        return self._stamps[key]

    def timeline(self, st):
        """Once a video, from the hop phases: how many hops each side has had by each frame, where the last section starts
        (after the longest stretch in which neither side hops: the countdown), and on which hop each lane's sort is done,
        so the four finish one after another inside the last section."""
        if self._tl is None:
            U = [np.asarray(st['u'][k], np.float32) for k in 'LR']; start = [u == 0.0 for u in U]; cnt = [np.cumsum(s) for s in start]
            any_ = np.nonzero(start[0] | start[1])[0]; n = len(U[0])
            if len(any_) > 1: g = int(np.argmax(np.diff(any_))); fa = int(any_[g + 1])
            else: fa = n
            fin = []
            for l in self.lanes:
                s = l['side']; total = int(cnt[s][-1]) if n else 0; before = int(cnt[s][fa - 1]) if 0 < fa <= n else 0
                l['target'] = max(1, before + max(1, int(round(l['late'] * (total - before)))) if total > before else total)
                f0 = int(np.argmax(cnt[s] >= l['target'])) if total >= l['target'] and total else n
                rest = np.nonzero((U[s][f0:] < 0) | (U[s][f0:] >= 1.0) | (cnt[s][f0:] > l['target']))[0]; l['fin'] = f0 + int(rest[0]) if len(rest) else n
                fin.append((l['fin'], l['late'], id(l)))
            for p, (_f, _l, key) in enumerate(sorted(fin)): next(l for l in self.lanes if id(l) == key)['place'] = p + 1
            self._tl = dict(cnt=cnt, U=U, n=n)
        return self._tl

    def step(self, l, i, st):
        """Which state of its sort a lane is in at frame i: the same number of steps on every hop of its side, spread over the hop."""
        tl = self.timeline(st); s = l['side']; j = min(max(i, 0), tl['n'] - 1); c = float(tl['cnt'][s][j]); u = float(tl['U'][s][j])
        p = c if (u < 0 or u >= 1.0) else c - 1 + u; last = len(l['states']) - 1
        return last if p >= l['target'] else int(last * p / l['target'])

    def geom(self, l, k):
        """(x left, x right, floor y, bar height) of the bar in place k of a lane holding value v there."""
        x0, y0, x1, y1 = l['box']; bw = (x1 - x0 - 28) / self.N; xa = int(x0 + 14 + k * bw + 2); xb = int(x0 + 14 + (k + 1) * bw - 2)
        return xa, xb, y1 - 14

    def tall(self, l, v):
        x0, y0, x1, y1 = l['box']; return int(18 + (y1 - 14 - y0 - self.TOP - 18) * (v - 1) / (self.N - 1.0))

    def draw(self, i, st):
        img = self.bg.copy(); N = self.N; half = PW // 2; beat = height(at(st, 'E', i))
        for l in self.lanes:
            side = l['side']; on = st['on'][side]; fl = st['flash'][side]; x0, y0, x1, y1 = l['box']; s = self.step(l, i, st); arr = l['states'][s]
            done = s == len(l['states']) - 1 and i >= l['fin']; hot = set(l['touch'][s]) if (on and not done) else ()
            if on: img[y0:y1, x0:x1] = PANEL
            hops = [self.HOPPX * height(at(st, 'LR'[side], i, lag)) if on else 0.0 for lag in range(3)]       # a wave along the lane, three frames end to end
            sweep = (i - l['fin']) / 14.0 if done else -1.0
            for k in range(N):
                v = int(arr[k]); xa, xb, fy = self.geom(l, k); h = self.tall(l, v); egg = l['egg'] == v
                if egg: c = (255, 255, 255); up = self.EGGPX * beat
                elif not on: c = self.grey[v - 1]; up = 0.0
                else:
                    c = HOT if k in hot else self.ramp[side][v - 1]; up = hops[k * 3 // N]
                    q = 0.80 + 0.20 * fl + (0.5 * math.exp(-((k / N - sweep * 1.2 + 0.1) * 7) ** 2) if 0 <= sweep < 1.3 else 0.0)      # the finishing sweep along a sorted lane
                    c = tuple(int(min(255, x * q)) for x in c)
                img[fy - h - int(round(up)):fy, xa:xb] = c                # a hop is a stretch: the foot stays on the lane's floor
            lab = l['label'][1 if on else 0]; img[y0 + 10:y0 + 10 + lab.shape[0], x0 + 14:x0 + 14 + lab.shape[1]] = lab
            n = self.num('%d steps' % s, MUTED if on else ASLEEP, PANEL if on else PANEL_OFF); img[y0 + 16:y0 + 16 + n.shape[0], x1 - 14 - n.shape[1]:x1 - 14] = n
            if done and on:                                                         # its place, popped in over the tall end of the lane
                rgb, a = self.stamp(l['place'], self.cols[side] if l['place'] == 1 else (226, 214, 240)); e = min(1.0, (i - l['fin']) / 6.0); sh, sw = a.shape[:2]
                x = x1 - 18 - sw; y = y0 + 44 - int(10 * (1 - e)); reg = img[y:y + sh, x:x + sw]; reg[:] = (reg * (1 - a * e) + rgb * (a * e)).astype(np.uint8)
        for side in (0, 1):                                                         # the page's glow, a side at a time: a dark side gets none of its neighbour's light
            if not st['on'][side]: continue
            reg = img[:, side * half:(side + 1) * half]; small = cv2.resize(reg, (half // 4, PH // 4), interpolation=cv2.INTER_AREA)
            glow = cv2.GaussianBlur(cv2.subtract(small, np.full_like(small, 70)), (0, 0), 5); reg[:] = cv2.add(reg, cv2.resize((glow * (0.22 + 0.30 * st['flash'][side])).astype(np.uint8), (half, PH)))
        confetti(img, st, self.cols, self.seed, size=6)
        return img

    def egg(self, i, st):
        l = self.e; k = int(l['eggix'][self.step(l, i, st)]); xa, xb, fy = self.geom(l, k)
        return ((xa + xb) // 2, int(round(fy - self.EGGPX * height(at(st, 'E', i)))) - self.tall(l, l['egg']))
