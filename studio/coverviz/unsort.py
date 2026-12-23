"""A famous painting, sorted by colour, puts itself back together. Frame 0 is every mark of the picture (96 x 108 of them) in
order: hue across, light down, a smooth sheet of the painter's own palette. Then marks trade places, one swap at a time, each
swap putting one mark where it belongs, a wave of them a beat, from the edges to the subject; the last ones land on a bar line,
the picture is whole, and only then does the paint begin to run (brush.py). Nothing is cross-faded: the first frame and the
finished picture are the same marks, and the count under the picture is the real number of swaps made.

Built 2026-12-22 for @ascii.cinema.tty: its paintings were whole from frame 0 and rippled, so there was nothing to wait for
(median 117-125 views). Public-domain paintings only (studio/coverart, studio/art). Scenes: sorted_<painting>.
"""
import brush
CELL, GRID = brush.CELL, brush.GRID
BACKING, INK = .5, 1.1
FILE, TITLE, ARTIST, YEAR = 'unsort.py', '', '', ''
PALETTE = dict(accent=(255, 200, 80), hud=(226, 228, 236))


# where the last mark lands: the claw of the wave, the face, the cypress...
LASTS = dict(great_wave=(.30, .34), scream=(.55, .48), wheat_cypresses=(.82, .5), fuji_red=(.72, .3), starry_night=(.5, .35), water_pitcher=(.5, .3), water_lilies=(.5, .3))


def choose(scene, slug, strength=0):
    global FILE, TITLE, ARTIST, YEAR, LAST
    LAST = LASTS.get(scene[len('sorted_'):], (.5, .5))
    brush.choose(scene[len('sorted_'):], slug, strength)
    FILE, TITLE, ARTIST, YEAR = 'un' + scene.replace('starry_night', 'starry_rhone') + '.py', brush.TITLE, brush.ARTIST, brush.YEAR


def meta(): return brush.meta()


# ---
# a painting sorted by colour goes back to being a painting
import colorsys
import numpy as np, cv2
from ink import blank, slope, noise


def setup(s):
    global S, ch, rgb, who, end, start, swaps, sheet
    S = s
    brush.setup(s)                 # the painting, and its strokes
    rgb = cv2.resize(brush.pic, (s.C, s.R),
                     interpolation=cv2.INTER_AREA).reshape(-1, 3)
    a = cv2.resize(np.cos(2 * brush.angle), (s.C, s.R))
    b = cv2.resize(np.sin(2 * brush.angle), (s.C, s.R))
    ch = slope(np.arctan2(b, a) / 2).ravel()     # a mark a stroke
    sheet = by_colour(rgb)
    # which mark goes home when: the edges first, the subject last
    y, x = np.mgrid[0:s.R, 0:s.C] / np.float32([[[s.R]], [[s.C]]])
    d = np.hypot(x - LAST[0], y - LAST[1])
    d += .30 * (noise(x, y, 0, s.seed, 3) - .5)
    turn = np.argsort(-d.ravel(), kind='stable')
    # swap by swap: put mark m in its own place, and send whatever
    # was there to the place m came from
    here = sheet.copy()            # here[place] = the mark in it
    at = np.argsort(here)          # at[mark] = the place it is in
    swaps = []
    for m in turn:
        p, q = at[m], here[m]
        if p != m:
            swaps.append((m, p, q))
            here[m], here[p], at[m], at[q] = m, q, m, p
    swaps = np.array(swaps)
    # the last swap lands on a bar line, two bars from the end
    start = s.beat[0]
    end = np.floor((s.beat[-1] - 6) / 4) * 4
    if end - start < 4:            # a very slow song: the bar after
        end = np.floor((s.beat[-1] - 2) / 4) * 4


def by_colour(rgb):
    # hue across, light down: columns of one hue, bright at the top
    hsv = np.array([colorsys.rgb_to_hsv(*c) for c in rgb / 255])
    light = rgb.mean(-1)
    hue = (hsv[:, 0] + .08) % 1
    grey = hsv[:, 1] < .16         # the greys get their own columns
    line = np.argsort(np.where(grey, 1 + light / 999, hue))
    line = line.reshape(S.C, S.R)
    for c in range(S.C):
        line[c] = line[c][np.argsort(-light[line[c]])]
    return line.T.ravel()


def made(b):
    # how many swaps by beat b: a wave of them every beat
    u = (b - start) / (end - start) * (k := round(end - start))
    n = np.floor(u) + 1 - (1 - u % 1) ** 2.2
    return int(len(swaps) * np.clip(n / k, 0, 1))


def draw(i):
    b = S.beat[i]
    n, trail = made(b), made(S.beat[max(i - 9, 0)])
    here = sheet.copy()
    # replay the swaps so far (each place: the last mark put in it)
    for m, p, q in swaps[:n]:
        here[m], here[p] = m, q
    now, col = ch[here].reshape(S.R, S.C), rgb[here].copy()
    # the marks that have just moved are still lit, and still flying
    fresh = swaps[trail:n]
    if len(fresh):
        age = np.arange(len(fresh), 0, -1) / len(fresh)
        hot = (1 - age)[:, None]
        col[fresh[:, 0]] += (255 - col[fresh[:, 0]]) * hot * .8
        fly = fresh[::3]
        u = np.clip(age[::3] * 1.15, 0, 1)
        r0, c0 = np.divmod(fly[:, 1], S.C)
        r1, c1 = np.divmod(fly[:, 0], S.C)
        bow = 9 * np.sin(np.pi * u)
        r = (r0 + (r1 - r0) * u - bow).astype(int) % S.R
        c = (c0 + (c1 - c0) * u).astype(int)
        col[r * S.C + c] = rgb[fly[:, 0]] * .5 + 128
    col = col.reshape(S.R, S.C, 3)
    won = b - end
    if won >= 0:                   # whole: a flash, then the paint runs
        ran, wet = brush.draw(i)
        k = np.clip(won / 1.5, 0, 1)
        col = col + (wet - col) * k
        col = col * (1 + .9 * np.exp(-won * 3))
    return now, np.clip(col * 1.08 + 8, 0, 255)


def count(i):
    n = made(S.beat[i])
    if n >= len(swaps):
        return 'UNSORTED  %s swaps' % format(n, ',')
    return 'swap %s / %s' % (format(n, ','), format(len(swaps), ','))
