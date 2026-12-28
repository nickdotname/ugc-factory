#!/usr/bin/env python3
"""A toy turning behind a sunlit paper screen: which way? Then the screen goes up (@rotation.illusions, style `shadowplay`).

    python studio/shadowplay_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/shadowplay_video.py SONG_DIR SEED SHEET.png --frames 0,130,250,400

The shadow is the toy's own (studio/realkit/toys.py: silhouette, level parallel light, no perspective, no shading, one even softness), and
it is the same picture whether the toy turns right or its depth-mirrored twin turns left: tests/test_realkit.py draws both. So every video
is undecidable until the screen lifts, and either way can be the true one (knob `way`).
  frame 0      "which way / does it turn?"                   a turn is 4, 8 or 16 whole beats, about four seconds
  third bar    "see it go right →", a bar later "now left ←"
  the drop     the screen goes up; the toy is there, at the angle its shadow had, at the same speed: "it goes left."
  last bar     the screen comes down again: "still see it / go left?" (whole turns, so the loop closes)
The toy, the screen and the room are photographed by Blender Cycles (studio/realkit/shadow_scene.py): three stills of the room at 1080 x 1920
and one turn of the toy, cropped, at 720 x 1280. Knobs: toy (the subject), way, place. Exits 3 without Blender (bpy)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'spheres')); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'realkit'))
from drop import *
from onewait import W, H, main
import math, cv2, numpy as np, json
import film
import toys as T

TOYS = {'horse': 'nursery', 'dancer': 'dresser', 'elephant': 'veranda', 'birds': 'window'}
IT = {'birds': ('do they turn?', 'they go', 'see them go', 'still see them')}
BOX, PX = (-1.7, -.06, 1.7, 4.7), 280                     # the shadow's picture: toy units, pixels a unit


def turn_beats(spb): return min((4, 8, 16), key=lambda b: abs(b * spb - 4.1))


class Video(Drop):
    STYLE, AFTER = 'shadowplay', 8.0

    def lead(self, spb): return 2 * turn_beats(spb)

    def plan(self, r):
        self.toy = K.pick('toy', list(TOYS), r); self.way = K.pick('way', ['right', 'left'], r); self.place = K.pick('place', [TOYS[self.toy]], r)
        spb = self.beatf(8) / 8 / FPS; b = turn_beats(spb); more = 2 if b * spb < 4.8 else 1; self.n = int(round(self.beatf(self.leadn + more * b))); self.t1 = self.t0 + self.n / FPS
        self.N = int(round(self.n / (2 + more)))                                            # pictures in one turn
        self.rise = (self.land - 1, self.land + max(12, int(round(min(self.beatf(1), .62 * FPS))))); beat = self.beatf(self.leadn + more * b) - self.beatf(self.leadn + more * b - 1)
        self.fall = (int(round(self.beatf(self.leadn + more * b - 4))) if more == 2 else self.n - int(round(2 * beat)), 0); self.fall = (self.fall[0], self.fall[0] + self.rise[1] - self.rise[0])
        self.start = r.randrange(8) / 8
        self.facts = dict(getattr(self, 'facts', {}), truth=self.way, turn_beats=b, caption='the same shadow for both ways')

    def phase(self, i): return int(round((i / (self.n / round(self.n / self.N)) + self.start) * self.N)) % self.N      # which picture of the turn: whole turns over the video

    def lift(self, i):
        """How far up the screen is, 0..1."""
        a, b = self.rise; c, d = self.fall
        return ease((i - a) / (b - a)) if i < c else 1 - ease((i - c) / (d - c))

    def rewind(self):
        i = [min(int(x), self.n - 1) if int(x) >= 0 else self.n + int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')] + [0] if '--frames' in sys.argv else range(self.n)
        sg = 1 if self.way == 'right' else -1; ks = sorted({self.phase(k) for k in i if self.lift(k) > 0})
        shots = [('lit', 'lit', 100, 24), ('dim', 'dim', 100, 16), ('room', 'room', 100, 24)] + [('t%03d' % k, sg * 2 * math.pi * k / self.N, 67, 14) for k in ks]
        self.film = film.Film('shadow_scene.py', dict(toy=self.toy, way=self.way, place=self.place, seed=self.seed % 1000, res=[W, H], samples=16), shots)
        with open(os.path.join(self.film.dir, 'geo.json')) as fh: self.geo = json.load(fh)
        self.mesh = T.make(self.toy)[:2]; self.mesh = self.mesh if self.way == 'right' else T.flip(*self.mesh); self.shades = {}
        q = lambda x, z: ((x - BOX[0]) * PX, (BOX[3] - z) * PX); self.M = cv2.getPerspectiveTransform(np.float32([q(-1, 3), q(1, 3), q(1, 0), q(-1, 0)]), np.float32(self.geo['toy']))
        s = np.float32(self.geo['screen']); c = np.zeros((H, W), np.float32); cv2.fillConvexPoly(c, np.round(s * 16).astype(np.int32), 1.0, cv2.LINE_AA, 4); self.whole = c[..., None]; self.edge = cv2.GaussianBlur(cv2.dilate(c, np.ones((25, 25))), (0, 0), 14)[..., None]
        w = s[1, 0] - s[0, 0]; b = self.geo['rail'] * w * .97; p = s + np.float32([[b, b], [-b, b], [-b, -b], [b, -b]]); c = np.zeros((H, W), np.float32); cv2.fillConvexPoly(c, np.round(p * 16).astype(np.int32), 1.0, cv2.LINE_AA, 4); self.sheet = cv2.GaussianBlur(c, (0, 0), 1.2)[..., None]
        self.lit, self.dim, self.room = (self.film[k].astype(np.float32) for k in ('lit', 'dim', 'room')); self.glow(s); self.far = float(s[2, 1]) + 40

    def glow(self, s):
        """The sun through the paper: brightest where it stands behind, deeper and redder to the corners; and a shadow is a shadow."""
        cx, cy = s[:, 0].mean(), s[:, 1].mean() - .06 * (s[2, 1] - s[1, 1]); y, x = np.mgrid[0:H, 0:W].astype(np.float32); d = ((x - cx) / (s[1, 0] - s[0, 0])) ** 2 + ((y - cy) / (s[2, 1] - s[1, 1])) ** 2
        f = np.clip(d / .5, 0, 1)[..., None] ** .85; self.lit = self.lit * (1 - self.sheet) + np.minimum(self.lit * (np.float32([1.05, 1.02, .93]) * (1 - f) + np.float32([.93, .74, .50]) * f), 252) * self.sheet
        self.dim = self.dim * (1 - self.sheet * (1 - np.float32([.50, .41, .38]) * (1.08 - .30 * f)))

    def shade(self, k):
        """The toy's shadow k steps into the turn, on the picture: 0..1."""
        if k not in self.shades:
            m = T.silhouette(*self.mesh, (1 if self.way == 'right' else -1) * 2 * math.pi * k / self.N, BOX, PX, 2); m = cv2.warpPerspective(m, self.M, (W, H), flags=cv2.INTER_LINEAR); self.shades[k] = np.round(cv2.GaussianBlur(m, (0, 0), 3.4) * 255).astype(np.uint8)
        return self.shades[k].astype(np.float32)[..., None] / 255

    def there(self, k):
        """The room with the toy in it."""
        a = self.film.raw('t%03d' % k); x0, x1, y0, y1 = self.geo['crop']; x0, x1, t, b = round(x0 * W), round(x1 * W), round((1 - y1) * H), round((1 - y0) * H); a = film.crisp(cv2.resize(a, (x1 - x0, b - t), interpolation=cv2.INTER_CUBIC)).astype(np.float32)
        o = self.room.copy(); f = np.ones((b - t, x1 - x0), np.float32); e = 26; r = np.linspace(0, 1, e, dtype=np.float32)
        f[:, :e] *= r; f[:, -e:] *= r[::-1]; f[-e:] *= r[::-1, None]
        if t > 0: f[:e] *= r[:, None]
        o[t:b, x0:x1] += (a - o[t:b, x0:x1]) * f[..., None]; return o

    def screen(self, i, k):
        s = self.dim + (self.lit - self.dim) * (1 - .97 * self.shade(k) * self.sheet); return s

    def picture(self, i):
        k = self.phase(i); u = self.lift(i)
        if u <= 0: o = self.screen(i, k)
        else:
            o = self.there(k)
            if u < 1:
                near = min(1, u / .35); out = (1 - self.edge) * (1 - near); o = o * (1 - out) + self.lit * out          # the table's light changes as the paper leaves
                # the screen on its way, blurred along the way by its own speed; the shadow stays where the toy is, the paper slides past it
                dy = u * self.far; L = 1 + 2 * int(round(abs(self.lift(i + .45) - self.lift(i - .45)) * self.far / 2)); sh = self.shade(k); m = np.float32([[1, 0, 0], [0, 1, -dy]])
                def w(a): a = cv2.warpAffine(a, m, (W, H), flags=cv2.INTER_LINEAR); a = cv2.blur(a, (1, L), borderType=cv2.BORDER_CONSTANT); return a if a.ndim == 3 else a[..., None]
                al, s_, l, d = w(self.whole), w(self.sheet), w(self.lit * self.whole), w(self.dim * self.whole); o = o * (1 - al) + d + (l - d) * (1 - .97 * sh * s_)
        img = film.breathe(np.clip(o, 0, 255).astype(np.uint8), i, self.n, self.kick[min(i, len(self.kick) - 1)])
        it = IT.get(self.toy, ('does it turn?', 'it goes', 'see it go', 'still see it')); q = self.leadn; f = lambda b: int(round(self.beatf(b))); ar = {'right': 'right →', 'left': '← left'}
        cues = [(0, ('which way', it[0])), (f(q / 2), (it[2], 'right →')), (f(q * 3 / 4), ('now ' + it[2], '← left')), (self.land + 4, ('%s %s.' % (it[1], self.way),)), (self.fall[0], (it[3], 'go %s?' % self.way))]
        at, s = [c for c in cues if c[0] <= i][-1]; return film.words(img, s, self.credit, 1.0 if at == 0 else min(1, (i - at + 1) / 5), y=205 if len(s) == 2 else 250, cy=1552)


if __name__ == '__main__': main(Video)
