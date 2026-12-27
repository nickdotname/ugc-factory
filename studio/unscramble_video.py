#!/usr/bin/env python3
"""One picture shuffled to static, four sorting algorithms, the same shuffle: which one gets the picture back first? (@glitch.archive.exe, `unscramble`).

    python studio/unscramble_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,60,200,-10        (CQ_WINDOW="t0,t1")

The race of vacuum_video.py (548,000) in the glitch page's own subject. A NASA photo or a public-domain painting is cut into small squares and the
squares of every line are shuffled: the same shuffle for all four, and every line is put in order by a sorting algorithm that is really run.
One look at two squares is one step, putting a square somewhere is one step, and every line of every picture gets the same number of steps a
frame. Nothing is drawn on: what each one does to the picture on the way is what that algorithm does.
  merge    small groups, then bigger ones: 16 thin copies of the picture, 8, 4, 2, one. Looks lost until the last pass
  quick    picks a square, everything darker (earlier) left, the rest right, and again: it comes into focus in blocks
  shell    far neighbours first, then closer: the whole picture sharpens at once
  heap     finds the last square, then the one before it: solid from the right edge
  comb     like bubble, with a wide comb that narrows
  bubble   swaps neighbours, one at a time: it never gets there
"N%" is the share of squares in their own place now. Frame 0 is the whole picture, torn into the shuffle in half a second. The first to have every line done lands on a bar line; the others go on until the end.
Knobs: picture (the subject), lineup, grid, palette."""
import coverart
from onewait import *

PALS = {'signal': [(64, 238, 255), (255, 72, 180), (255, 224, 64), (124, 255, 122)], 'tube': [(255, 96, 82), (90, 220, 140), (110, 150, 255), (255, 190, 80)], 'acid': [(204, 255, 60), (255, 92, 214), (82, 214, 255), (255, 150, 60)]}
# picture -> (what it is, middle x, y and height of the square cut, in shares of the picture's width / height)
PICTURES = {'blue_marble': ('The Blue Marble, Apollo 17, 1972', .5, .5, 1.0), 'moon_man': ('Buzz Aldrin on the Moon, 1969', .5, .46, .92), 'saturn': ('Saturn, Cassini, 2004', .5, .5, 1.0),
            'jupiter': ('Jupiter, Cassini, 2000', .5, .5, .8), 'great_wave': ('The Great Wave, Hokusai, c. 1831', .37, .5, 1.0), 'scream': ('The Scream, Munch, 1893', .54, .64, .6),
            'bootprint': ('A bootprint on the Moon, 1969', .5, .5, .79), 'starry_night': ('Starry Night Over the Rhône, 1888', .5, .5, 1.0)}
WEIGHTS = {'blue_marble': 5, 'moon_man': 5, 'saturn': 3, 'jupiter': 3, 'great_wave': 3, 'scream': 3, 'bootprint': 1, 'starry_night': 1}
NAME = {'merge': 'merge sort', 'quick': 'quicksort', 'shell': 'shell sort', 'heap': 'heapsort', 'comb': 'comb sort', 'bubble': 'bubble sort'}
LINEUPS = ['merge-quick-shell-heap', 'merge-quick-shell-bubble', 'merge-quick-comb-heap', 'merge-quick-heap-bubble', 'quick-shell-comb-bubble']
GRIDS = {'fine': 4, 'chunky': 7}                           # the side of a square in px; a picture is 476 px
SIDE = 476; TEAR = 15                                      # frames: whole on frame 0, shuffled by frame 15, then the race


class Tape:
    """A list that counts: a look at two squares is a step, putting a square somewhere is a step. Every write is kept."""
    def __init__(self, a): self.a = list(a); self.n = 0; self.w = []
    def less(self, x, y): self.n += 1; return x < y
    def put(self, i, v): self.n += 1; self.a[i] = v; self.w.append((self.n, i, v))
    def swap(self, i, j): x, y = self.a[i], self.a[j]; self.put(i, y); self.put(j, x)


def merge(t):
    a = t.a; n = len(a); w = 1
    while w < n:
        for lo in range(0, n, 2 * w):
            m, h = min(lo + w, n), min(lo + 2 * w, n); L, R = a[lo:m], a[m:h]; i = j = 0
            for k in range(lo, h):
                if j >= len(R) or (i < len(L) and not t.less(R[j], L[i])): t.put(k, L[i]); i += 1
                else: t.put(k, R[j]); j += 1
        w *= 2


def quick(t):
    a = t.a; todo = [(0, len(a) - 1)]
    while todo:
        lo, hi = todo.pop()
        if lo >= hi: continue
        p = a[(lo + hi) // 2]; i, j = lo, hi
        while i <= j:
            while t.less(a[i], p): i += 1
            while t.less(p, a[j]): j -= 1
            if i <= j:
                if i < j: t.swap(i, j)
                i += 1; j -= 1
        todo += [(i, hi), (lo, j)]


def shell(t):
    a = t.a
    for g in (57, 23, 10, 4, 1):                            # Ciura's gaps
        for i in range(g, len(a)):
            v = a[i]; j = i
            while j >= g and t.less(v, a[j - g]): t.put(j, a[j - g]); j -= g
            if j != i: t.put(j, v)


def heap(t):
    a = t.a; n = len(a)
    def sift(i, n):
        while 2 * i + 1 < n:
            c = 2 * i + 1
            if c + 1 < n and t.less(a[c], a[c + 1]): c += 1
            if not t.less(a[i], a[c]): break
            t.swap(i, c); i = c
    for i in range(n // 2 - 1, -1, -1): sift(i, n)
    for e in range(n - 1, 0, -1): t.swap(0, e); sift(0, e)


def comb(t):
    a = t.a; g = len(a); again = True
    while g > 1 or again:
        g = max(1, int(g / 1.3)); again = False
        for i in range(len(a) - g):
            if t.less(a[i + g], a[i]): t.swap(i, i + g); again = True


def bubble(t):
    a = t.a; e = len(a) - 1
    while e > 0:
        last = 0
        for i in range(e):
            if t.less(a[i + 1], a[i]): t.swap(i, i + 1); last = i
        e = last


SORT = dict(merge=merge, quick=quick, shell=shell, heap=heap, comb=comb, bubble=bubble)


def run(plan, lines):
    """One algorithm on every line: its writes as (step, line, place, square), in the order of their step, and the step each line was done at."""
    w, done = [], []
    for r, a in enumerate(lines):
        t = Tape(a); SORT[plan](t); assert t.a == sorted(a); done.append(t.n); w += [(s, r, i, v) for s, i, v in t.w]
    w = np.array(w); return w[np.argsort(w[:, 0], kind='stable')], np.array(done)


def cut(key):
    """The square of the picture that is shuffled, SIDE px."""
    _, fx, fy, k = PICTURES[key]; im = cv2.imread(coverart.path(key))[..., ::-1]; h, w = im.shape[:2]; s = int(h * k)
    if s > w: s = w
    x, y = int(np.clip(fx * w - s / 2, 0, w - s)), int(np.clip(fy * h - s / 2, 0, h - s)); return cv2.resize(im[y:y + s, x:x + s], (SIDE, SIDE), interpolation=cv2.INTER_AREA)


class Video(Base):
    STYLE, SECS, AFTER, BG = 'unscramble', (14.0, 19.0), 3.4, (10, 10, 14)

    def plan(self, r):
        have = [k for k in PICTURES if os.path.exists(os.path.join(coverart.PICS, k + '.jpg'))]
        self.key = K.pick('picture', have, r, weights=[WEIGHTS[k] for k in have]); order = K.pick('lineup', LINEUPS, r).split('-'); self.c = GRIDS[K.pick('grid', list(GRIDS), r)]; self.pal = PALS[K.pick('palette', sorted(PALS), r)]
        r.shuffle(order); self.plans = order; c = self.c; N = self.N = SIDE // c; self.pic = cut(self.key); self.sq = self.pic.reshape(N, c, N, c, 3).transpose(0, 2, 1, 3, 4)
        g = random.Random(self.seed * 31 + 7)
        for _ in range(40):                                                     # another shuffle when two are done within a blink of each other
            self.lines = [g.sample(range(N), N) for _ in range(N)]; self.runs = [run(p, self.lines) for p in order]; ends = [int(d.max()) for _, d in self.runs]; two = sorted(ends)[:2]
            if two[1] > two[0] * 1.02: break
        self.win = int(np.argmin(ends)); E = self.E = ends[self.win]; assert two[1] > E, 'a dead heat'; self.steps = np.array([self.at_step(i) for i in range(self.n)])
        self.when = [int(np.searchsorted(self.steps, e - 1e-6)) for e in ends]; self.when[self.win] = self.land
        self.rank = {j: k for k, j in enumerate(sorted(range(4), key=lambda j: ends[j]))}; self.at = [(48, 372), (556, 372), (48, 916), (556, 916)]
        share = [self.share(self.state(j, E)) for j in range(4)]; self.second = max((j for j in range(4) if j != self.win), key=lambda j: share[j])
        way = [[self.share(self.state(j, int(E * q))) for j in range(4)] for q in (.3, .4, .5, .6, .7, .8)]; self.late = all(min(range(4), key=lambda j: v[j]) == self.win for v in way)       # last, really, for as long as the headline says
        self.facts = dict(winner=order[self.win], picture=PICTURES[self.key][0], steps=E, at_the_line={p: round(s, 3) for p, s in zip(order, share)}, at_80={p: round(s, 3) for p, s in zip(order, way[-1])}, was_last=self.late)
        self.rewind()

    def at_step(self, i):
        """Steps by frame i, the same for every line of every picture: quick at first (something to see in the first second), slower towards the bar line."""
        u = max(0, i - TEAR) / float(self.land - TEAR); return self.E * (1.55 * u - .55 * u * u) if u <= 1 else self.E * (1 + .85 * (u - 1))

    def state(self, j, step):
        a = np.array(self.lines); w = self.runs[j][0]
        for s, l, i, v in w[:np.searchsorted(w[:, 0], step, 'right')]: a[l, i] = v
        return a

    def share(self, a): return float((a == np.arange(self.N)).mean())

    def rewind(self): self.now = [np.array(self.lines) for _ in range(4)]; self.k = [0] * 4; self.hot = [np.zeros((self.N, self.N), np.float32) for _ in range(4)]

    def torn(self, i):
        """The picture on its way to the shuffle: every line swaps its squares into the shuffled places, one swap after another."""
        a = np.tile(np.arange(self.N), (self.N, 1)); n = int(self.N * ease((i + 1) / float(TEAR)))
        for l, row in enumerate(self.lines):
            at = list(range(self.N)); q = a[l]
            for p in random.Random(l).sample(range(self.N), self.N)[:n]: k = at[row[p]]; v = q[p]; q[p], q[k] = row[p], v; at[row[p]], at[v] = p, k
        return a

    def step(self, i):
        for j, (w, _) in enumerate(self.runs):
            e = int(np.searchsorted(w[:, 0], self.steps[i] + 1e-6, 'right')); self.hot[j] *= .62 if i < self.when[j] else .3
            for s, l, p, v in w[self.k[j]:e]: self.now[j][l, p] = v
            q = w[max(self.k[j], e - 4 * self.N):e]; self.hot[j][q[:, 1], q[:, 2]] = 1; self.k[j] = max(self.k[j], e)

    def picture(self, i):
        self.step(i); o = np.empty((H, W, 3), np.uint8); o[:] = self.BG; end = i >= self.land; N, c = self.N, self.c; words = []
        torn = self.torn(i) if i < TEAR else None
        for j, a in enumerate(self.now):
            a = a if torn is None else torn
            T = self.sq[np.arange(N)[:, None], a].transpose(0, 2, 1, 3, 4).reshape(SIDE, SIDE, 3).astype(np.float32); col = self.pal[j]; whole = i >= self.when[j]
            h = np.repeat(np.repeat(self.hot[j], c, 0), c, 1)[..., None] * .36; T = T * (1 - h) + np.float32(col) * h
            x, y = self.at[j]; b = 7 if whole and j == self.win else 3; cv2.rectangle(o, (x - b, y + 62 - b), (x + SIDE + b - 1, y + 62 + SIDE + b - 1), tuple(col), -1); o[y + 62:y + 62 + SIDE, x:x + SIDE] = np.clip(T, 0, 255)
            words.append((j, x, y, 100 if whole else min(99, int(100 * self.share(a))), col, whole))
        im = Image.fromarray(o); d = ImageDraw.Draw(im)
        for j, x, y, pc, col, whole in words:
            nm = NAME[self.plans[j]].upper(); d.text((x, y + 28), nm, font=fit(nm, HEAD, 38, 330), fill=tuple(col), anchor='lm'); d.text((x + SIDE, y + 27), '%d%%' % pc, font=font(HEAD, 48), fill=(255, 255, 255), anchor='rm')
            if whole and self.rank[j] < 3:
                k = self.rank[j]; big = k == 0; w2, h2 = (118, 49) if big else (74, 33); cy = y + 62 + SIDE - h2 - 14; d.rounded_rectangle((x + SIDE / 2 - w2, cy - h2, x + SIDE / 2 + w2, cy + h2), 20, fill=tuple(col)); d.text((x + SIDE / 2, cy - 1), ('1st', '2nd', '3rd')[k], font=font(HEAD, 74 if big else 46), fill=(12, 12, 16), anchor='mm')
        return self.type(np.asarray(im), [(self.headline(end), HEAD, 54, (255, 255, 255), W / 2, 296)], credit=(170, 174, 188), cy=1476)

    def headline(self, end):
        if not end: return 'same picture, same shuffle.\nwhich one gets it back first?'
        A = NAME[self.plans[self.win]].capitalize(); s = int(100 * self.facts['at_the_line'][self.plans[self.second]])
        return A + (' wins.\nit was last until the final pass.' if self.late else ' wins.\n%s had %d%%.' % (NAME[self.plans[self.second]], s))


if __name__ == '__main__': main(Video)
