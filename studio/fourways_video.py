#!/usr/bin/env python3
"""Four ways to paint the same famous painting, mark for mark: which one gets closest? (@zoom.into.art, style `fourways`).

    python studio/fourways_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,60,200,-10        (CQ_WINDOW="t0,t1")

The race of vacuum_video.py (548,000) in the art page's own subject. Four empty canvases, one public-domain painting, 4,624 marks each, the same
number of them a frame. Only the method differs, and each one is really run:
  dots     round dabs, big to small, each where the canvas is furthest from the painting so far
  strokes  brush strokes that follow the painting's own edges, big to small, chosen the same way (after Hertzmann 1998)
  line     one line that never lifts, round and round from one point outwards, thick where the painting is dark (after Mellan's engraving, 1649)
  rows     small squares from the top left to the bottom right, like a printer
  blocks   one big square, and the worst one is cut in four, over and over
"N%" is likeness: the correlation of the canvas's detail with the painting's (colour and light, broad tones taken out, as if from a step back).
Everybody's last mark lands on a bar line; then all four are looked at from close up, at the same spot.
Knobs: work (the subject), lineup, palette."""
import art, coverart, heapq
from onewait import *

SIDE, Z = 476, 2; S = SIDE * Z                                # a canvas on screen, and how much finer it is drawn (for the look from close up)
GRID = 68; MARKS = GRID * GRID; HEAD_START = 60              # marks already down on frame 0, for everybody
GROUND = np.float32([238, 230, 212])
PALS = {'studio': [(255, 184, 77), (120, 200, 255), (255, 128, 128), (150, 224, 150)], 'poster': [(255, 214, 72), (255, 120, 180), (96, 214, 232), (190, 160, 255)]}
# work -> where the picture is, middle x, y and side of the square (shares of the picture), the point the line starts at and the last look goes to (shares of the square), its name in the headline
WORKS = {'van_gogh': ('nga:106382', .5, .33, .85, (.455, .47), 'van gogh'), 'scream': (None, .54, .64, .72, (.49, .33), 'the scream'), 'great_wave': (None, .37, .5, 1.0, (.33, .3), 'the great wave'),
         'mousme': ('nga:46626', .5, .25, .6, (.5, .4), "van gogh's girl"), 'water_pitcher': (None, .42, .4, .62, (.45, .3), 'a vermeer')}
NAME = {'dots': 'dots', 'strokes': 'brush strokes', 'line': 'one line', 'rows': 'row by row', 'blocks': 'blocks'}
LINEUPS = ['dots-line-rows-strokes', 'blocks-line-rows-strokes', 'blocks-dots-line-strokes']
Q = 119; C = S // Q                                          # the coarse map that says where the canvas is furthest off


def scan(ref, key):
    """The file: in the repo (coverart) or in the art-library release (studio/art.py)."""
    if not ref: return coverart.path(key)
    name = next(e for e in art.index()['works'] if e['key'] == ref)['asset']; p = os.path.join(art.CACHE, name)
    if not os.path.exists(p):
        got = art.download(name); assert got, 'no picture: ' + name; os.makedirs(art.CACHE, exist_ok=True)
        with open(p, 'wb') as f: f.write(got)
    return p


def load(key):
    ref, fx, fy, k, _, _ = WORKS[key]; im = cv2.imread(scan(ref, key))[..., ::-1]; h, w = im.shape[:2]; s = int(min(h, w) * k)
    x, y = int(np.clip(fx * w - s / 2, 0, w - s)), int(np.clip(fy * h - s / 2, 0, h - s)); return cv2.resize(im[y:y + s, x:x + s], (S, S), interpolation=cv2.INTER_AREA if s > S else cv2.INTER_CUBIC)


def lab(a, sigma, n): a = cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA); return cv2.cvtColor(cv2.GaussianBlur(a, (0, 0), sigma).astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
def detail(a): a = lab(a, .8, 238); return a - cv2.GaussianBlur(a, (0, 0), 9)
def likeness(c, T): h = detail(c); return 100 * float(max(0, (h * T).sum() / math.sqrt((h * h).sum() * (T * T).sum() + 1e-9)))


def canvas(): c = np.empty((S, S, 3), np.uint8); c[:] = GROUND; return c
def tone(P, x, y, k): x, y, k = int(x), int(y), max(1, int(k)); return P[max(0, y - k):y + k + 1, max(0, x - k):x + k + 1].reshape(-1, 3).mean(0)


def worst(c, L, rng, n=40):
    """n places to put the next marks, more often where the canvas is further from the painting."""
    e = np.linalg.norm(lab(c, 1.0, Q) - L, axis=2) ** 1.5; q = rng.choice(Q * Q, n, p=(e / e.sum()).ravel()); return (q % Q) * C + rng.integers(0, C, n), (q // Q) * C + rng.integers(0, C, n)


def dots(P, L, rng, at):
    c = canvas()
    for i in range(MARKS):
        r = Z * (3.0 + 24 * (1 - i / MARKS) ** 3.2)
        if i % 40 == 0: X, Y = worst(c, L, rng)
        x, y = X[i % 40], Y[i % 40]; cv2.circle(c, (int(x), int(y)), int(round(r)), tuple(np.clip(tone(P, x, y, r / 2) + rng.normal(0, 9, 3), 0, 255)), -1, cv2.LINE_AA); yield c


def strokes(P, L, rng, at):
    c = canvas(); g = cv2.GaussianBlur(cv2.cvtColor(P, cv2.COLOR_RGB2GRAY).astype(np.float32), (0, 0), 1.5 * Z); gx, gy = cv2.Sobel(g, 5, 1, 0), cv2.Sobel(g, 5, 0, 1); B = lambda v: cv2.GaussianBlur(v, (0, 0), 7 * Z)
    F = .5 * np.arctan2(2 * B(gx * gy), B(gx * gx) - B(gy * gy)) + math.pi / 2                                    # along the edges, not across them
    for i in range(MARKS):
        w = Z * (3 + 19 * (1 - i / MARKS) ** 3.0)
        if i % 40 == 0: X, Y = worst(c, L, rng)
        x, y = float(X[i % 40]), float(Y[i % 40]); col = tone(P, x, y, w / 3 if w > 6 * Z else 1); way = []
        for sg in (1, -1):
            a, b, d, h = x, y, None, []
            for _ in range(int(.73 * w / Z + 3)):
                t = F[int(np.clip(b, 0, S - 1)), int(np.clip(a, 0, S - 1))]; u, v = math.cos(t), math.sin(t); k = sg if d is None else (1 if u * d[0] + v * d[1] >= 0 else -1); d = (u * k, v * k); a += d[0] * 3 * Z; b += d[1] * 3 * Z
                if not (0 <= a < S and 0 <= b < S) or np.abs(P[int(b), int(a)] - col).sum() > 70 + 3 * w / Z: break
                h.append((a, b))
            way.append(h)
        line = np.array(way[1][::-1] + [(x, y)] + way[0]); n = F[int(y), int(x)] + math.pi / 2; nb = max(2, int(w / Z / 1.8)); col = col * rng.uniform(.93, 1.07)      # the hairs of one brush, each a shade off
        for b in range(nb):
            o = (b - (nb - 1) / 2) * w / nb; cv2.polylines(c, [((line + (o * math.cos(n), o * math.sin(n))) * 8).astype(np.int32)], False, tuple(np.clip(col * (1 + rng.normal(0, .055)), 0, 255)), max(1, int(round(w / nb + 1))), cv2.LINE_AA, 3)
        yield c


def line(P, L, rng, at):
    c = canvas(); T = cv2.GaussianBlur(P, (0, 0), 1.6 * Z).astype(np.float32); pitch = 7.0 * Z; cx, cy = at[0] * S, at[1] * S; R = max(math.hypot(cx - a, cy - b) for a in (0, S) for b in (0, S)); th = 2.0
    long = math.pi * R * R / pitch / MARKS; k = max(1, int(long / (2 * Z))); old = None
    for i in range(MARKS):
        for _ in range(k):
            th += long / k / max(pitch * th / (2 * math.pi), 2 * Z); r = pitch * th / (2 * math.pi); x, y = cx + r * math.cos(th), cy + r * math.sin(th); t = T[int(np.clip(y, 0, S - 1)), int(np.clip(x, 0, S - 1))]
            w = float(np.clip(Z * (1.2 + (1 - t.mean() / 240) * 8.5), 1.2 * Z, pitch + .8 * Z)); f = min(1, w / pitch); col = .75 * np.clip((t - (1 - f) * GROUND) / f, 0, 255) + .25 * t       # darker ink where the paper shows, so that the two together are the painting's tone
            if old: cv2.line(c, (int(old[0] * 16), int(old[1] * 16)), (int(x * 16), int(y * 16)), tuple(map(float, col)), max(1, int(round(w))), cv2.LINE_AA, 4)
            old = x, y
        yield c


def rows(P, L, rng, at):
    c = canvas(); s = S // GRID; M = cv2.resize(P, (GRID, GRID), interpolation=cv2.INTER_AREA)
    for i in range(MARKS): y, x = divmod(i, GRID); c[y * s:y * s + s, x * s:x * s + s] = M[y, x] * .88; c[y * s:y * s + s - 1, x * s:x * s + s - 1] = M[y, x]; yield c


def blocks(P, L, rng, at):
    c = canvas(); I, I2 = [np.pad(np.cumsum(np.cumsum(P.astype(np.float64) ** p, 0), 1), ((1, 0), (1, 0), (0, 0))) for p in (1, 2)]; H_ = []; n = 0
    def put(x, y, w, h):
        a = w * h; f = lambda J: J[y + h, x + w] - J[y, x + w] - J[y + h, x] + J[y, x]; m = f(I) / a; e = float((f(I2) - a * m * m).sum()); c[y:y + h, x:x + w] = m * .88; c[y:y + h - 1, x:x + w - 1] = m; heapq.heappush(H_, (-e if min(w, h) > 5 * Z else 0.0, x, y, w, h))
    put(0, 0, S, S); n = 1; yield c
    while n < MARKS:
        _, x, y, w, h = heapq.heappop(H_); a, b = w // 2, h // 2
        for q in ((x, y, a, b), (x + a, y, w - a, b), (x, y + b, a, h - b), (x + a, y + b, w - a, h - b)):
            if n < MARKS: put(*q); n += 1; yield c


HOW = dict(dots=dots, strokes=strokes, line=line, rows=rows, blocks=blocks)


class Video(Base):
    STYLE, SECS, AFTER, BG = 'fourways', (14.0, 19.0), 3.4, (18, 17, 20)

    def plan(self, r):
        self.key = K.pick('work', sorted(WORKS), r, weights=[3 if k in ('van_gogh', 'scream', 'great_wave') else 1 for k in sorted(WORKS)]); order = K.pick('lineup', LINEUPS, r).split('-'); self.pal = PALS[K.pick('palette', sorted(PALS), r)]; r.shuffle(order); self.how = order
        self.P = load(self.key); self.L = lab(self.P, 1.0, Q); self.T = detail(self.P); self.spot = WORKS[self.key][4]; self.at = [(48, 372), (556, 372), (48, 916), (556, 916)]
        self.rewind(); step = max(1, self.land // 40); way = []
        for i in range(0, self.land + step, step): self.paint(min(i, self.land)); way.append([likeness(c, self.T) for c in self.now])                                  # the whole race once, to know its end
        self.last = way[-1]; self.win = int(np.argmax(self.last)); self.second = sorted(range(4), key=lambda j: -self.last[j])[1]; lead = [int(np.argmax(v)) for v in way]; back = [k for k, j in enumerate(lead) if j != self.win]
        self.facts = dict(winner=order[self.win], marks=MARKS, likeness={p: round(v, 1) for p, v in zip(order, self.last)}, took_the_lead=round((back[-1] + 1) / (len(way) - 1), 2) if back else 0.0, led_most=order[max(set(lead), key=lead.count)]); self.rewind()

    def rewind(self): self.gen = [HOW[p](self.P, self.L, np.random.default_rng(self.seed * 7 + j), self.spot) for j, p in enumerate(self.how)]; self.now = [canvas() for _ in range(4)]; self.done = 0

    def marks(self, i): u = min(1.0, i / float(self.land)); return int(round(HEAD_START + (MARKS - HEAD_START) * u ** 1.4))

    def paint(self, i):
        n = self.marks(i)
        while self.done < n:
            for j, g in enumerate(self.gen): self.now[j] = next(g)
            self.done += 1

    def picture(self, i):
        self.paint(i); o = np.empty((H, W, 3), np.uint8); o[:] = self.BG; end = i >= self.land; k = (i - self.land - 12) / float(self.n - self.land - 12); z = 1 + 1.9 * ease(k * 1.15); words = []
        for j, c in enumerate(self.now):
            v = S / z; cx, cy = self.spot[0] * S, self.spot[1] * S; x0, y0 = np.clip((cx * (1 - 1 / z), cy * (1 - 1 / z)), 0, S - v)                              # the spot stays where it is while everything round it grows
            T = cv2.warpAffine(c, np.float32([[v / SIDE, 0, x0 + v / SIDE / 2 - .5], [0, v / SIDE, y0 + v / SIDE / 2 - .5]]), (SIDE, SIDE), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE) if z > 1 else cv2.resize(c, (SIDE, SIDE), interpolation=cv2.INTER_AREA)
            x, y = self.at[j]; won = end and j == self.win; b = 7 if won else 3; col = self.pal[j]; cv2.rectangle(o, (x - b, y + 62 - b), (x + SIDE + b - 1, y + 62 + SIDE + b - 1), tuple(col), -1); o[y + 62:y + 62 + SIDE, x:x + SIDE] = T
            words.append((j, x, y, self.last[j] if end else likeness(c, self.T), col, won))
        im = Image.fromarray(o); d = ImageDraw.Draw(im)
        for j, x, y, pc, col, won in words:
            nm = NAME[self.how[j]].upper(); d.text((x, y + 28), nm, font=fit(nm, HEAD, 38, 330), fill=tuple(col), anchor='lm'); d.text((x + SIDE, y + 27), '%d%%' % pc, font=font(HEAD, 48), fill=(255, 255, 255), anchor='rm')
            if won: cy = y + 62 + SIDE - 63; d.rounded_rectangle((x + SIDE / 2 - 118, cy - 49, x + SIDE / 2 + 118, cy + 49), 20, fill=tuple(col)); d.text((x + SIDE / 2, cy - 1), '1st', font=font(HEAD, 74), fill=(16, 14, 18), anchor='mm')
        n = '%s of %s marks each' % (format(self.done, ','), format(MARKS, ',')); return self.type(np.asarray(im), [(self.headline(end), HEAD, 54, (255, 255, 255), W / 2, 296), (n, HEAD, 34, (226, 224, 220), W / 2, 1492)], credit=(170, 174, 188), cy=1540)

    def headline(self, end):
        if not end: return 'four ways to paint %s.\nwhich one gets closest?' % WORKS[self.key][5]
        A = NAME[self.how[self.win]].capitalize(); f = self.facts; return A + (' got closest.\nit took the lead at the very end.' if f['took_the_lead'] >= .85 else ' got closest.\n%s had %d%%.' % (NAME[self.how[self.second]], self.last[self.second]))


if __name__ == '__main__': main(Video)
