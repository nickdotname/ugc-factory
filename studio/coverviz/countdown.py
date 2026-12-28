"""New Year's Eve over a river city: rockets go up a moment early so that each one opens exactly on the song's own drums, and
the big one at the head of every bar opens as a number: 5, 4, 3, 2, 1, then the year. Something to wait for, and it is only true
for a few days, so the piece is drawn by name and never by the dice (cover_video.PIECES weight 0). Our own picture,
painted by the code below (studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-26)"""
FILE = 'newyear.py'
TITLE, ARTIST, YEAR = 'New Year', '', ''
PALETTE = dict(accent=(255, 196, 70), hud=(226, 222, 240))
CELL = (9, 16); GRID = (60, 120)
# ---
# new year's eve: every firework opens on a drum hit
import numpy as np
from scenery import sheet, fog, blend, over, light, dots, poly, person, rgb
from shade import letters
import stars

GOLD, WHITE = rgb(1.9, 1.05, .25), rgb(1.6, 1.6, 1.7)
TONES = [rgb(1.9, .28, .22), rgb(.30, .85, 1.9), rgb(1.7, .35, 1.3),
         rgb(.35, 1.7, .60), GOLD, rgb(.85, .50, 2.0)]
RIVER, YEAR_NAME = -.47, '2027'


def setup(s):
    global S, X, Y, shells, tower, window, roof
    S = s
    X, Y = sheet(s)
    r = np.random.default_rng(s.seed)
    shells = []
    # the big ones: a number at the head of every bar
    bars = int(round(s.beat[-1] - s.beat[0])) // 4
    bar = s.dur / bars
    for k in range(bars):
        f = int(np.argmin(abs(s.beat - s.beat[0] - 4 * k)))
        f = f if k else -5     # the first is already open
        left = bars - 2 - k
        if left > 0:
            shells.append(stars.sign(str(left), f, TONES[k % 4], r,
                                     bar * .70))
        elif left == 0:
            shells.append(stars.sign(YEAR_NAME, f, GOLD, r, 99))
    # the small ones: the kick opens a ball, the snare a crackle
    last = bars * 4 - 8 + s.beat[0]
    for f, loud in stars.hits(s.kick, s.snare):
        end = s.beat[f] >= last
        for side in ((-1, 1) if end else (r.choice((-1, 1)),)):
            x = side * r.uniform(.52, .88)
            y = r.choice((-.17, .72)) if end else r.uniform(.05, .62)
            tone = TONES[r.integers(6)]
            shells.append(stars.ball(x, y, f, loud, tone, r))
    # a city, and somebody's roof
    tower, window = np.zeros_like(X), np.zeros_like(X)
    x = -1.05
    while x < 1.05:
        w = r.uniform(.05, .13)
        top = RIVER + r.uniform(.07, .30) * (1.25 - .5 * abs(x))
        m = (X >= x) & (X < x + w) & (Y < top) & (Y > RIVER)
        lit = r.random((90, 120))[
            (Y * 38).astype(int) % 90, (X * 34).astype(int) % 120]
        tower[m], window[m] = 1, (lit[m] > .80) * lit[m]
        x += w + r.uniform(0, .02)
    roof = poly([(-1.1, -.74), (-.10, -.74), (-.10, -1), (-1.1, -1)])
    for at, tall in ((-.60, .235), (-.47, .215)):
        roof = np.maximum(roof, person(at, -.75, tall))


def draw(i):
    t = i / S.fps
    img = blend(rgb(.16, .070, .17), rgb(.006, .006, .030),
                (Y + .45) * 1.25)
    smoke = fog(X * 2.2 + .05 * t, Y * 3 - .06 * t, 4, .05 * t)
    # what is burning now lights the smoke behind it
    for q in shells:
        glow = q.glow(t)
        if glow > .01:
            d = np.hypot(X - q.x, (Y - q.y) * 1.05)
            light(img, q.tone * .30, glow * np.exp(-3.2 * d)
                  * (.25 + 1.3 * smoke))
    for q in sorted(shells, key=lambda q: q.size):
        x, y, tone = q.sparks(t)
        dots(img, x, y, tone, q.size)
    # the city
    flash = min(1.2, sum(q.glow(t) for q in shells))
    over(img, rgb(.006, .006, .016) + rgb(.03, .02, .04) * flash,
         tower)
    light(img, rgb(1.0, .62, .22), window * .34)
    # the river: the sky upside down, broken by ripples
    r0 = np.argmin(np.abs(Y[:, 0] - RIVER))
    rows = np.arange(r0, img.shape[0])
    deep = rows - r0
    wob = np.round(2.4 * np.sin(deep * .9 - 4 * t)
                   * (1 + deep / 12)).astype(int)
    up = np.clip(r0 - (deep * 2.3).astype(int) + wob // 2, 0, r0)
    cols = (np.arange(img.shape[1])[None] + wob[:, None]).clip(
        0, img.shape[1] - 1)
    band = fog(X[rows] * 5, Y[rows] * 46 + t, 2)
    img[rows] = (img[up[:, None], cols] * .60
                 + rgb(.004, .006, .02)) * (.45 + band)[..., None]
    # two people who came up to watch
    over(img, rgb(.004, .004, .010), roof)
    return letters(img)
