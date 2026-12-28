#!/usr/bin/env python3
"""Tiny code: a program short enough to read in one glance, running to one song.

    python studio/tinycode_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]     (CQ_WINDOW="t0,t1")

The top of the screen is an editor holding the whole program (a few lines of numpy, a couple of hundred
characters); the square under it is what that program draws, frame by frame. The program shown is the program run:
each PROGRAMS entry is exec'd every frame with t (seconds), k (the kick, 0..1), b (the bass) and N in scope, and
returns points (x, y in -1..1) with a hue each, or (for the field ones) a brightness per pixel.
The picture runs from frame 0, always (2026-12-22): from 2026-11-27 the program typed itself in over an empty square, and
a third of the page's videos still opened on that blank box, or showed the picture for 6 frames and took it away. The
`opener` knob now only says how the program arrives over the running picture; the k token lights on every kick. Everything written sits inside Instagram's safe area (y 250-1500,
left of the right-hand 150 px): editor from y 330 in 38 px mono, lines at most 36 characters, credit at y 1478.
Knobs: program, palette, glow, trail. Since 2026-12-02 two programs end in a finished state (tiles: a 10 PRINT maze
flipped tile by tile into perfect diamonds; seeds: a sunflower disc filled seed by seed).
"""
import json, os, random, subprocess, sys, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import polish as _polish
import opener as _opener
import tinycode_fresh as FRESH

W, H, FPS = 1080, 1920, 30
MONO = next(p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', os.path.join(REPO, 'fonts', 'DejaVuSansMono.ttf')) if os.path.exists(p))

# Each program sets x, y (points) and c (a hue 0..1 per point), or F (a field over the grid u, v).
PROGRAMS = {
    'sunflower': """i = arange(N)
r = sqrt(i / N) * (1 + .25 * k)
a = i * 2.39996 + t * (1 - r)
w = .2 * sin(9 * a + 3 * t)
x = r * cos(a) * (1 + w)
y = r * sin(a) * (1 - w)
c = r + .1 * t""",
    'knot': """s = linspace(0, 2 * pi, N)
p, q = 3, 5 + 2 * round(k)
R = cos(q * s) + 2
x = R * cos(p * s + t) / 3.2
y = R * sin(p * s + t) / 3.2
y += .3 * sin(q * s - t) * (.6 + k)
c = s / 2 / pi + .2 * sin(t)""",
    'ridges': """i = arange(N)
row = i // 1500
s = i % 1500 / 750 - 1
z = exp(-6 * s * s)
z *= sin(row * 1.7 + 3 * t + 7 * s)
x = s * .9
y = row / 20 - 1
y += .3 * abs(z) * (1 + 2 * k)
c = row / 40 + .1 * t""",
    'orbits': """i = arange(N)
m = i % 7 + 1
a = i * .013 + t * m / 4
r = .2 + .11 * m
w = .04 * (1 + 3 * k)
r += w * sin(3 * m * a)
x, y = r * cos(a), r * sin(a) * .8
c = m / 7 + .03 * t""",
    'interference': """g = linspace(-1, 1, 1000)
u, v = meshgrid(g, g)
a = hypot(u - .4 * sin(t), v - .3)
b = hypot(u + .4*cos(.7*t), v + .3)
F = sin(30 * a - 5 * t)
F += sin(30 * b - 5 * t)
F = (F / 2) ** 2 * (.7 + .6 * k)
C = .5 + .5 * sin(3 * (a - b) + t)""",
    'lissajous': """s = linspace(0, 2 * pi, N)
a, b = 3, 4 + round(k)
x = sin(a * s + t)
x *= 1 - .3 * k * sin(9 * s)
y = sin(b * s) * cos(s + t / 3)
c = s / 2 / pi + .1 * t""",
    'rose': """s = linspace(0, 2 * pi, N)
n = 5 + 2 * sin(t / 4)
r = cos(n * s) * (.8 + .2 * k)
r += .03 * sin(60 * s + 9 * t)
x = r * cos(s + t / 5)
y = r * sin(s + t / 5)
c = abs(r) + .05 * t""",
    'spirograph': """s = linspace(0, 40 * pi, N)
R, r = 1, .37 + .02 * sin(t / 3)
d = .6 + .25 * k
q = (R - r) / r * s
x = (R - r) * cos(s) + d * cos(q)
y = (R - r) * sin(s) - d * sin(q)
x, y = x / 1.4, y / 1.4
c = s / 40 / pi""",
    'attractor': """x = y = linspace(-1, 1, N)
a = -1.4 + .1 * sin(t / 3)
b = 1.6 + .2 * k
for _ in range(24):
    x2 = sin(a * y) + cos(a * x)
    y = sin(b * x) + .7 * cos(b * y)
    x = x2
c = .3 * x + .05 * t
x, y = x / 2.2, y / 2""",
    'plasma': """g = linspace(-1, 1, 1000)
u, v = meshgrid(g, g)
F = sin(9 * u + t) + sin(8 * v - t)
F += sin(7 * (u + v) + 2 * t)
F += sin(11 * hypot(u, v) - 3 * t)
C = F / 8 + .1 * t
F = .5 + .4 * (F / 4) ** 2 + .2 * k""",
    'tunnel': """g = linspace(-1, 1, 1000)
u, v = meshgrid(g, g)
r = hypot(u, v) + .01
a = arctan2(v, u)
z = 1 / r + 2 * t
F = sin(6 * a + 4 * z) > .3 - .4 * k
F = F * 1.4 * r
C = z / 6 + a / 2 / pi""",
    'metaballs': """g = linspace(-1, 1, 1000)
u, v = meshgrid(g, g)
F = 0 * u
for j in range(6):
    p = .6 * sin(t*(.5 + j/7) + j)
    q = .6 * cos(t*(.4 + j/9) + 2*j)
    d = (u - p) ** 2 + (v - q) ** 2
    F += .05 * (1 + k) / d
C = .2 * sin(F) + .05 * t
F = (F > 1) * .9 + .2 * tanh(F / 6)""",
    # 2026-12-02 (satisfying, docs/brain/research/satisfying-artsy.md): two programs with a process that ENDS. tiles: a
    # 12 x 12 grid of 10 PRINT diagonals, half of them the wrong way round, and a wave from the middle flips each wrong
    # one over like a card (a domino run) until every line joins its neighbours in perfect diamonds; seeds: 1,200 seeds fly in one after another and
    # land in the sunflower's golden-angle spiral until the disc is full.
    'tiles': """g = linspace(0, 12, 1000)
u, v = meshgrid(g, g)
i, j = u // 1, v // 1
s = clip(2*t-hypot(i-6, j-6), 0, 1)
w = sin(9*i + 7*j) * 99 % 1 < .5
x = (u%1 - .5) / cos(pi * w * (1-s))
x *= (-1) ** (i + j)
F = abs(x - v%1 + .5) < .1 + .04*k
C = hypot(i - 6, j - 6) / 9 + t / 9""",
    'seeds': """i = arange(N) // 50
r = sqrt(i / 1200) * (1 + .04*k)
e = clip(5*t - i / 60, 0, 1)
R = r + (1.6 - r) * (1 - e) ** 2
a = i * 2.39996 + 3 * (1 - e)
m = arange(N) % 50 * 2.4
x = R * cos(a) + .016 * cos(m)
y = R * sin(a) + .016 * sin(m)
c = r + .05 * t""",
    'galaxy': """i = arange(N)
arm = i % 4
r = (i / N) ** .6
a = arm * pi / 2 + 4 * r - t / 3
a += .4 * sin(i * 7.31) * (1 - r)
x, y = r * cos(a), .6 * r * sin(a)
c = arm / 4 + r / 2 + .3 * k""",
    # 2026-12-14 audit: the page's winners are dense and moving (plasma, metaballs, attractor ~1,500) or a process that
    # ENDS (seeds, tiles ~1,600); the thin line drawings are the floor (lissajous, orbits, spirograph under 200). Six
    # more of the two kinds that win: julia, voronoi, kaleido, flow (dense) and sort, heart (they finish).
    'julia': """g = linspace(-1.4, 1.4, 600)
z = g + 1j * g[:, None]
c = .79 * exp(1j * (2 + t / 4))
F = 0 * z.real
for _ in range(32):
    z = where(abs(z)<4, z*z+c, z)
    F += abs(z) < 4
C = F / 32 + .05 * t
F = (F / 32) ** .5 + .3 * k""",
    'voronoi': """g = linspace(-1, 1, 1000)
z = g + 1j * g[:, None]
F, C = 9 + 0 * g, 0
for j in range(14):
    a = j * 2.4 + t * (.2 + j / 40)
    p = sin(a) + 1j * cos(1.7 * a)
    d = abs(z - .9 * p)
    C = where(d < F, j / 14, C)
    F = minimum(F, d)
F = 1 - F + .3 * k""",
    'kaleido': """g = linspace(-1, 1, 1000)
u, v = meshgrid(g, g)
r = hypot(u, v)
a = arctan2(v, u) * 4 / pi + t / 5
a = abs(a % 2 - 1)
F = sin(14 * r * a + 3 * t)
F += sin(9 * r - 2 * t) * cos(6 * a)
C = r + a / 3 + .1 * t
F = .5 + .4 * F * (.7 + k)""",
    'flow': """i = arange(N)
x = sin(i * 12.9898)
y = sin(i * 78.233)
for _ in range(24):
    a = 3*sin(2*x+t/4) + 3*cos(2*y)
    x = x + .012 * (1 + k) * cos(a)
    y = y + .012 * (1 + k) * sin(a)
c = a / 9 + .05 * t""",
    'sort': """i = arange(N) // 36
u = sin(i * 12.9) * 4e4 % 40
v = sin(i * 78.2) * 4e4 % 40
e = clip(t%7 / 2 - i / 900, 0, 1) ** 2
X = u + (i % 40 - u) * e
Y = v + (i // 40 - v) * e
m = arange(N) % 36
x = (X + m % 6 / 7) / 20 - 1
y = 1 - (Y + m // 6 / 7) / 20
c = i / 1600 + .02 * k""",
    'heart': """i = arange(N)
a = i * 2.39996
e = clip(3 * t - 4 * i / N, 0, 1)
s = sqrt(i / N) + 2 * (1 - e) ** 2
s *= 1 + .06 * k
x = s * sin(a) ** 3
y = 13 * cos(a) - 5 * cos(2 * a)
y = s*(y - 2*cos(3*a) - cos(4*a))/17
c = i / N / 2 + .9 + .03 * t""",
    # 2026-12-21 (network review): the winners are dense fields and things that finish; thin lines never win. Three more
    # worlds and one more process: a dive into the Mandelbrot set, a lace of circles folded into itself, a banded
    # planet turning, and quarter-circle tiles that turn one by one, corner to corner, into a wall of rings.
    'mandelbrot': """g = linspace(-1.5, 1.5, 420)
c = (g + 1j*g[:,None]) * exp(-t/2)
c += -.7436439 + .1318259j
z, F = 0 * c, 0 * g
for _ in range(110):
    z = where(abs(z)<9, z*z+c, z)
    F = F + (abs(z) < 9)
C = F / 24 + .1 * t
F = (F < 110) * (.8 + .4 * k)""",
    'lace': """g = linspace(-1.1, 1.1, 900)
u, v = meshgrid(g, g)
s = 1
for _ in range(7):
    u = (u + 1 + .02 * t) % 2 - 1
    v = (v + 1) % 2 - 1
    q = 1.1 / (u*u + v*v + .02)
    u, v, s = u * q, v * q, s * q
C = .13 * log(s) + .06 * t
F = exp(-9*abs(v) / s**.7) + .3*k""",
    # ... and two that end as something with a name (the scout's note of 2026-12-21: abstract loops stay small, a result people
    # recognise travels): a night city that goes up block by block, and a sun coming up out of the sea.
    'city': """g = linspace(0, 1, 960)
u, v = meshgrid(g, 1 - g)
b = u * 12 // 1
h = .2 + .65 * (sin(b*9) * 99 % 1)
h *= clip(.8+.9*t - b/5, 0, 1)**.4
w = sin(u*48//1*9+v*32//1*7)*99%1
q = (u*48%1 > .4) * (v*32%1 > .45)
q = q * (v < h) * (w > .6 - .3*k)
F = q + (v >= h) * .6 * (1.1 - v)**2
F, C = F + .05, .45 + q*(.4 + .1*w)""",
    # 2026-12-21, second pass (Dylan: "falling short of its references"): two faces. Nothing is recognised faster; both
    # look at you from frame 0 and their pupils open on the kick.
    'eye': """g = linspace(-1, 1, 1000)
u, v = meshgrid(g, g)
x = u - .2 * sin(1.6 * t)
r, a = hypot(x, v), arctan2(v, x)
i = .7 + .4*sin(40*a + 5*sin(9*r))
F = where(r < .42, 2.6*r*i, .75)
F = F * (r > .14 + .1*k)
b = clip(9*abs(t % 3 - 1.5), 0, 1)
F = F * (abs(v) < .66*b*cos(1.6*u))
C = where(r < .42, .45 + r/3, .95)""",
    'cat': """g = linspace(-1.1, 1.1, 1000)
u, v = meshgrid(g, -g)
x, y = abs(u), v + .3 + .04*k
h = hypot(x, 1.2*y) < .6
h |= (y>.2)*(y+3*abs(x-.32) < .94)
x, q = x-.24, 1.5+20*(t%3 > 2.8)
e = hypot(x, q*(y - .07)) < .16
p = abs(x-.05*sin(t)) < .015+.07*k
F = where(h, e & ~p, hypot(u,v) < 1)
C = where(h, .45, .1 + .1*v)""",
    'sunrise': """g = linspace(-1, 1, 1000)
u, v = meshgrid(g, -g)
s = .95 * clip(t / 5, 0, 1)**.7 - .5
y = abs(v)
x = u + (v<0)*.05*sin(9/(.1+y)+5*t)
d = hypot(x, y - s)
F = 1.1*(d < .4) + .8*exp(-2.5*d)
F = F * (1 - .4*(v<0)) + .06 + .1*k
C = .22 * tanh(2 * d) + .1 * y""",
    'planet': """g = linspace(-1.1, 1.1, 1000)
u, v = meshgrid(g, g)
z = sqrt(clip(1 - u*u - v*v, 0, 1))
a = arctan2(u, z) + .5 * t
w = v + .05*sin(5*a + 2*sin(9*v+t))
C = .3 * sin(14*w) + .12*sin(33*w)
F = clip(.8*z - .6*u - .3*v, .04, 1)
F = F * (z > 0) * (1.1 + .4 * k)""",
    'truchet': """g = linspace(0, 8, 1000)
u, v = meshgrid(g, g)
n = u // 1 + v // 1
w = sin(9*(u//1) + 7*(v//1))*99%1<.5
w = w * clip(1 + n/3 - 1.1*t, 0, 1)
a = pi/2 * (n % 2 + w)
h = .5 + .5j
z = (u%1 + 1j*(v%1) - h)*exp(1j*a)
d = minimum(abs(z + h), abs(z - h))
F, C = abs(d-.5) < .15+.05*k, n/20""",
}
NOUNS = {'city': 'city', 'sunrise': 'sunrise', 'eye': 'eye', 'cat': 'cat', 'heart': 'heart', 'planet': 'planet', 'sunflower': 'sunflower', 'seeds': 'sunflower', 'tiles': 'maze',
         'rose': 'rose', 'galaxy': 'galaxy', 'knot': 'knot', 'mandelbrot': 'fractal', 'julia': 'fractal', 'sort': 'rainbow', 'flow': 'storm'}
PALETTES = {                                    # iq's cosine palettes: colour(h) = a + b * cos(2π(c * h + d))
    'neon': ([.5, .5, .5], [.5, .5, .5], [1, 1, 1], [0, .33, .67]),
    'sunset': ([.5, .5, .5], [.5, .5, .5], [1, .7, .4], [0, .15, .20]),
    'ice': ([.5, .5, .5], [.5, .5, .5], [1, 1, .5], [.8, .9, .3]),
    'acid': ([.5, .5, .5], [.5, .5, .5], [2, 1, 0], [.5, .2, .25]),
}
# Seconds the clock has already run at frame 0: these start from nothing (no seed has landed, the sun is under the sea).
# 2026-12-27: sort was plain noise for its first two seconds, tiles had one crossed line, metaballs four small blobs on black.
AHEAD = {'seeds': 1.3, 'heart': 0.9, 'sunrise': 0.9, 'city': 0.6, 'sort': 2.3, 'tiles': 0.6, 'metaballs': 1.0}
NS = {k: getattr(np, k) for k in ('arange', 'sqrt', 'sin', 'cos', 'exp', 'hypot', 'linspace', 'meshgrid', 'pi', 'round', 'abs', 'tanh', 'arctan2', 'clip', 'minimum', 'where', 'log')}
NS['round'] = round
NS['range'] = range
# ---- 2026-12-23: sixteen new subjects (studio/tinycode_fresh.py). OFF until Dylan has seen the sheet: weight 0 here and
# on the `retire` list in nightly.yaml. They read a few more numpy names, B (beats) and s (notes).
PROGRAMS.update(FRESH.PROGRAMS); AHEAD.update(FRESH.AHEAD); NOUNS.update(FRESH.NOUNS)
NS.update({k: getattr(np, k) for k in ('array', 'sign', 'angle', 'histogram2d', 'gradient', 'indices', 'zeros', 'ones', 'kron', 'maximum', 'roll')})
NS.update(int=int, sum=sum)


def notes(song_dir, t0, n, count=28, low=48, back=60):
    """How loud each of `count` semitones from C3 up is in the song itself, at each frame (and `back` frames before): the piano's s."""
    y, sr = audio.stretch(song_dir, 'Other', max(0, t0), t0 + n / FPS); size = 4096; y = np.pad(y.astype(np.float32), (size // 2, size))
    f = 440 * 2 ** ((np.arange(low - 1, low + count + 1) - 69) / 12.0); win = np.hanning(size)
    E = (win * np.exp(-2j * np.pi * f[:, None] * np.arange(size) / sr)).astype(np.complex64)
    A = np.stack([np.abs(E @ y[int(i * sr / FPS):int(i * sr / FPS) + size]) for i in range(n)])
    A = np.clip(A[:, 1:-1] - .5 * np.maximum(A[:, :-2], A[:, 2:]), 0, None)           # a note, not the leak of its neighbour
    A = np.clip(A / (np.percentile(A.max(1), 80) + 1e-9), 0, 1) ** .7
    return np.concatenate([np.zeros((back, count)), A])


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        r = random.Random(seed)
        self.prog = K.pick('program', sorted(PROGRAMS), r, weights=[2 if p in FRESH.PROGRAMS else 2 if p in ('tunnel', 'rose', 'metaballs', 'plasma', 'attractor', 'tiles', 'seeds', 'julia', 'voronoi', 'kaleido', 'flow', 'sort', 'heart', 'mandelbrot', 'lace', 'planet', 'truchet', 'city', 'eye', 'cat', 'sunrise') else 1 for p in sorted(PROGRAMS)])   # the dense, fast ones x2 (review 2026-11-26); the satisfying two x2 (2026-12-02)
        self.pal = K.pick('palette', sorted(PALETTES), r)
        self.look = None
        if self.prog in FRESH.LOOKS:                    # its own colours; the palette knob is not on the record, as it does nothing here
            self.look = np.float32(random.Random(seed * 31 + 7).choice(FRESH.LOOKS[self.prog])); K.drop('palette')
        self.glow = float(K.pick('glow', [0.6, 1.0, 1.5], r))
        self.trail = float(K.pick('trail', [0.0, 0.55, 0.8], r, weights=[1, 2, 1]))
        if self.look is not None: self.glow, self.trail = .7, FRESH.TRAIL.get(self.prog, 0.0); K.drop('glow'); K.drop('trail')
        self.code = PROGRAMS[self.prog]; self.compiled = compile(self.code, self.prog, 'exec')
        # 'wide' (2026-12-21): the picture the full width of the phone on top, the program under it, and `t`, the number that
        # moves it, large. 'editor' keeps the page's own look; nightly.yaml retires `wide` until Dylan has seen the two together.
        self.layout = K.pick('layout', ['editor', 'wide'], r, weights=[1, 0]); self.wide = self.layout == 'wide'
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']; self.beats = [f for _b, f in a.get('beats') or []]
        self.kick = audio.hits(a['kicks'], n, 5.0); self.bass = np.convolve(a['bass'], np.ones(3) / 3, 'same')
        song = self.song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — close quarters' % song.get('title', self.slug).lower()
        self.lines = self.code.split('\n'); self.lh = 50 if len(self.lines) <= 8 else 44
        fresh = self.prog in FRESH.PROGRAMS                  # longer programs: 40 letters a line in a smaller face, so the picture stays big
        if fresh: self.lh = 38
        self.ey = 330; eh = self.lh * len(self.lines) + 36                                   # the editor, under the header line at y 290
        self.S = int(min(1000, 1440 - (self.ey + eh) - 24)) // 2 * 2; self.cy = self.ey + eh + 20   # the square, inside the safe area
        if self.wide: self.S = W; self.cy = 0; self.lh = min(40, 366 // len(self.lines)); self.ey = 1148
        self.prev = np.zeros((self.S, self.S, 3), np.float32)
        self.f_code = ImageFont.truetype(MONO, (33 if fresh else 38) if not self.wide else int(self.lh * 0.84)); self.f_t = ImageFont.truetype(MONO, 46); self.f_ui = ImageFont.truetype(MONO, 24); self.f_credit = ImageFont.truetype(MONO, 28)
        self.f_wide = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), 39)
        self.f_head = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), 36) if os.path.exists(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf')) else self.f_credit
        # typing: two lines a beat from frame 0 (one a beat would take 2-3 bars on the longer programs), each line typed
        # across its half beat, faster when that would take more than 1.5 s; the picture lands on the first kick within a
        # beat of the last line, else on the next beat, else right then. 2026-11-28: it waited for the first kick however
        # far off (a stretch with one kick held a typed program over an empty square from 1.5 s to 4.2 s), and an 8-line
        # program at 100 BPM typed for 2.7 s: the account's median watch is 3.5 s, so the picture has to be up by ~2 s.
        self.opener = _opener.Opener('tinycode', seed, program=self.prog)       # the `opener` knob (studio/opener.py): picked here, before the typing pace it sets
        # 'fast' types the whole program in 0.6 s (not ~1.5 s), so the picture lands about a second sooner
        half = min(a['spb'] * FPS / 2, (18.0 if self.opener.kind == 'fast' else 45.0) / len(self.lines)); self.typed_at = [(j + 1) * half for j in range(len(self.lines))]
        done = self.typed_at[-1]; soon = lambda fs: [int(f) for f in fs if done - 2 <= f <= done + min(a['spb'] * FPS, 15)]
        kicks, beats = soon(a['kicks']), soon(f for _b, f in a.get('beats') or [])
        self.land = min(kicks[0] if kicks else beats[0] if beats else int(done), max(0, n - 1))
        if self.opener.kind == 'none': self.land = 0; self.typed_at = [0.0] * len(self.lines)
        self.ahead = AHEAD.get(self.prog, 0.0)
        self.b0 = audio.beat_of_time(a['song'], t0); self.notes = notes(song_dir, t0, n) if self.prog == 'piano' else None
        self.kick_frames = set(int(f) for f in a['kicks'])
        self._editor = {}
        # the `opener` knob (studio/opener.py), over a picture that is running: 'none' has the whole program there on frame 0,
        # 'live' types it in over 1.5 s, 'fast' in 0.6 s (above). Own dice, so the other knobs come out as before.

    def colour(self, h):
        if self.look is not None:
            at = np.linspace(0, 1, len(self.look)); h = np.asarray(h, np.float32); lut = np.stack([np.interp(np.linspace(0, 1, 512), at, self.look[:, q]) for q in range(3)], -1).astype(np.float32)
            return lut[np.clip(np.nan_to_num(h) * 511, 0, 511).astype(int)]
        a, b, c, d = (np.array(x, np.float32) for x in PALETTES[self.pal])
        h = np.asarray(h, np.float32)[..., None]
        return np.clip(a + b * np.cos(2 * np.pi * (c * h + d)), 0, 1) * 255

    def typed(self, i):
        """How many characters of the program are on screen at frame i: every line types in across its half beat."""
        n = 0
        for j, line in enumerate(self.lines):
            a = self.typed_at[j] - (self.typed_at[1] - self.typed_at[0]); u = (i - a) / max(1.0, self.typed_at[j] - a)
            n += len(line) + 1 if u >= 1 else max(0, int(len(line) * u)) if u > 0 else 0
            if u < 1: break
        return n

    def draw_editor(self, chars, flash):
        """The editor with the first `chars` characters typed; the k token lit when flash (a kick)."""
        key = (chars, flash)
        if key in self._editor: return self._editor[key]
        if len(self._editor) > 400: self._editor.clear()
        lines = self.lines; lh = self.lh
        im = Image.new('RGB', (W - 80, lh * len(lines) + 36), (18, 20, 26)); d = ImageDraw.Draw(im)
        kw = {'for', 'in', 'def', 'return'}; left = chars; cursor = True
        for j, line in enumerate(lines):
            d.text((12, 18 + j * lh), '%2d' % (j + 1), font=self.f_code, fill=(70, 76, 90))
            show = line[:max(0, left)]; left -= len(line) + 1
            x = 64
            for tok in __import__('re').findall(r"\d*\.?\d+|[A-Za-z_]+|\s+|.", show):
                col = (230, 232, 240)
                if tok[:1].isdigit() or tok[:1] == '.' and tok[1:2].isdigit(): col = (255, 184, 108)
                elif tok in NS or tok in ('linspace', 'meshgrid'): col = (130, 200, 255)
                elif tok in ('t', 'k', 'N', 'B'): col = (255, 121, 198)
                elif tok in kw: col = (255, 121, 198)
                if tok == 'k' and flash:                                               # the drum pushes this variable: light it
                    d.rounded_rectangle((x - 4, 14 + j * lh, x + self.f_code.getlength(tok) + 4, 14 + j * lh + lh - 6), 6, fill=(255, 121, 198)); col = (18, 20, 26)
                d.text((x, 18 + j * lh), tok, font=self.f_code, fill=col); x += self.f_code.getlength(tok)
            if cursor and show != line:                                           # the cursor on the line being typed
                if (chars // 8) % 2 == 0: d.rectangle((x + 2, 20 + j * lh, x + 20, 20 + j * lh + lh - 14), fill=(230, 232, 240))
                cursor = False
        self._editor[key] = np.asarray(im); return self._editor[key]

    def canvas(self, i):
        t = i / FPS + self.ahead; S = self.S
        ns = dict(NS, t=t, k=float(self.kick[i]), b=float(self.bass[i]), N=60000, B=audio.beat_of_time(self.song, self.t0 + i / FPS) - self.b0)
        if self.notes is not None: ns['s'] = self.notes[i + 1:i + 61][::-1]
        exec(self.compiled, ns)
        if 'F' in ns:
            F = np.clip(ns['F'], 0, 1.5); C = ns.get('C', F)
            img = self.colour(C) * F[..., None]
            img = cv2.resize(img.astype(np.float32), (S, S), interpolation=cv2.INTER_CUBIC)
        else:
            x, y, c = (np.asarray(ns[k], np.float32).ravel() for k in ('x', 'y', 'c'))
            fx = (x * 0.47 + 0.5) * S - .5; fy = (-y * 0.47 + 0.5) * S - .5          # each point shared over its four pixels: smooth, not stair-stepped
            px = np.floor(fx).astype(np.int32); py = np.floor(fy).astype(np.int32); ax = fx - px; ay = fy - py
            ok = (px >= 0) & (px < S - 1) & (py >= 0) & (py < S - 1)
            px, py, ax, ay = px[ok], py[ok], ax[ok], ay[ok]; col = self.colour(c[ok]) * (0.55 * 60000 / max(len(x), 1))
            img = np.zeros((S, S, 3), np.float32)
            for dx, dy, wgt in ((0, 0, (1 - ax) * (1 - ay)), (1, 0, ax * (1 - ay)), (0, 1, (1 - ax) * ay), (1, 1, ax * ay)):
                idx = (py + dy) * S + px + dx
                for ch in range(3): img[..., ch] += np.bincount(idx, col[:, ch] * wgt, S * S).reshape(S, S)
            img = cv2.GaussianBlur(img, (0, 0), .8) * 2.2
        small = cv2.resize(img, (S // 4, S // 4), interpolation=cv2.INTER_AREA)
        img = img + cv2.resize(cv2.GaussianBlur(small, (0, 0), 6), (S, S)) * self.glow * (0.8 + 0.8 * max(self.kick[i], 1 - i / 15))      # frame 0 glows as on a kick (2026-12-27): it is the cover, and it was the dimmest frame of the first bar
        img = np.maximum(img, self.prev * self.trail); self.prev = img
        return 255 * (1 - np.exp(-np.clip(img, 0, None) / 160))     # soft tone-map: dense areas glow instead of clipping

    def wide_frame(self, i):
        """The picture on top at the phone's full width, fading into the page; the program under it, one line lit a beat."""
        pic = self.canvas(i); out = np.full((H, W, 3), 8, np.float32); out[:W] = pic
        far = cv2.resize(cv2.GaussianBlur(cv2.resize(pic[W // 2:][::-1], (54, 27), interpolation=cv2.INTER_AREA), (0, 0), 5), (W, H - W), interpolation=cv2.INTER_CUBIC)
        fall = np.linspace(1, 0, H - W)[:, None, None] ** 1.5; out[W:] += far * 0.30 * fall; e = np.linspace(0, 1, 70)[:, None, None]; e = e * e * (3 - 2 * e); out[W - 70:W] = out[W - 70:W] * (1 - e) + (8 + far[:1] * 0.30) * e
        chars = len(self.code) + 1 if i >= self.land else self.typed(i); x0 = 64
        im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im, 'RGBA'); fs = self.f_code; left = chars
        on = (int(np.searchsorted(self.beats, i, side='right')) - 1) % len(self.lines) if i >= self.land else -1
        if on >= 0:
            y = self.ey + on * self.lh; f = max(0.35, 1 - 0.10 * (i - max([b for b in self.beats if b <= i] or [i]))); d.rounded_rectangle((28, y - 1, 900, y + self.lh - 1), 8, fill=(255, 121, 198, int(66 * f))); d.rectangle((28, y - 1, 34, y + self.lh - 1), fill=(255, 121, 198, 255))
        for j, line in enumerate(self.lines):
            show = line[:max(0, left)]; left -= len(line) + 1; x = x0; y = self.ey + j * self.lh
            for tok in __import__('re').findall(r"\d*\.?\d+|[A-Za-z_]+|\s+|.", show):
                num = tok[:1].isdigit() or tok[:1] == '.' and tok[1:2].isdigit()
                col = (255, 184, 108) if num else (130, 200, 255) if tok in NS else (255, 121, 198) if tok in ('t', 'k', 'N', 'B', 'for', 'in') else (236, 238, 245)
                if tok == 'k' and self.kick[i] > 0.6 and i >= self.land: d.rounded_rectangle((x - 3, y + 1, x + fs.getlength(tok) + 3, y + self.lh - 3), 5, fill=(255, 121, 198)); col = (18, 20, 26)
                d.text((x, y), tok, font=fs, fill=col); x += fs.getlength(tok)
            if show != line:
                if left <= 0: d.rectangle((x + 2, y + 4, x + 16, y + self.lh - 6), fill=(236, 238, 245))
                break
        noun = NOUNS.get(self.prog); head = '%d lines of python %s' % (len(self.lines), 'draw this ' + noun if noun else 'draw all of this')
        room = 1036 - d.textlength('t = 00.00', font=self.f_t) - 28 - 40; wide = d.textlength(head, font=self.f_wide)       # never into the clock
        d.text((40, 1112), head, font=self.f_wide if wide <= room else self.f_wide.font_variant(size=int(self.f_wide.size * room / wide)), fill=(250, 250, 252), anchor='lm')
        d.text((1036, 1112), 't = %5.2f' % (i / FPS + self.ahead), font=self.f_t, fill=(255, 121, 198), anchor='rm')
        d.text((40, 1536), self.credit, font=self.f_ui, fill=(214, 216, 226), anchor='lm')
        return np.asarray(im)

    def frame(self, i):
        if self.wide: return self.wide_frame(i)
        out = np.full((H, W, 3), 8, np.float32)
        chars = len(self.code) + 1 if i >= self.land else self.typed(i)
        e = self.draw_editor(chars, i in self.kick_frames or self.kick[i] > 0.85); ey = self.ey
        out[ey:ey + e.shape[0], 40:40 + e.shape[1]] = e
        S = self.S; cy = self.cy; x0 = (W - S) // 2
        out[cy:cy + S, x0:x0 + S] = self.canvas(i)
        im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        d.text((40, 290), '%d lines of python. this is all of it.' % len(self.lines), font=self.f_head, fill=(235, 236, 242), anchor='lm')
        d.text((40, 1442), '%s.py · %d chars · %s' % (self.prog, len(self.code), 'running' if self.notes is None else 's = song'), font=self.f_ui,
               fill=(126, 231, 135) if (i // 15) % 2 == 0 else (80, 160, 95), anchor='lm')
        d.text((930, 1442), 't = %5.2f   k = %.2f' % (i / FPS + self.ahead, self.kick[i]), font=self.f_ui, fill=(120, 124, 136), anchor='rm')
        d.text((40, 1478), self.credit, font=self.f_credit, fill=(225, 225, 232), anchor='lm')
        return np.asarray(im)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = []
            for f in range(max(fs) + 1):
                if f in fs: ims.append(Image.fromarray(self.frame(f)).resize((360, 640)))
                elif self.trail: self.canvas(f)              # keep the trail honest
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], 'land', self.land, 'square', self.S); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '9M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '18M'),        # the fine fractals ran to 15 Mb/s
                              '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        json.dump(K.record(), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


Video.frame = _polish.wrap(_opener.wrap(Video.frame), 'tinycode')      # bloom, grain, grade, vignette: studio/polish.py
_credit.attach(Video, 'tinycode', look=lambda v: dict(top=1522) if v.wide else {})      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 45.0)
    Video(song_dir, seed, t0, t1).render(out)
