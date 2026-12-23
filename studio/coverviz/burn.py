"""The page catches fire: the page is this file's own code; one letter lights on the first beat and the fire climbs and
spreads through the rest, each letter charring as it goes, sparks rising on the kicks. Our own picture, drawn by the
code below. The panel shows the code under the rule. Built 2026-12-21, see horizon.py for why.
"""
FILE = 'burn.py'
TITLE, ARTIST, YEAR = 'Burn after reading', '', ''
PALETTE = dict(accent=(255, 120, 40), hud=(240, 230, 220))
CELL = (9, 16); GRID = (60, 120)
WASH = 0
INK = 1.05
# ---
# burn after reading: this page is on fire
import cv2
import numpy as np
from ink import blank, noise, ramp

PAPER, CHAR = (214, 220, 236), (74, 40, 34)
FLAME = np.array([(20, 4, 10), (120, 14, 16), (226, 50, 14),
                  (255, 128, 20), (255, 206, 70), (255, 250, 214)],
                 np.float32)


def setup(s):
    global S, page, r, done, fuel, heat, embers, when
    S = s
    text = ' '.join(open(__file__).read().split('# ---\n')[-1].split())
    page = np.full((s.R, s.C), ' ', '<U1')
    wide = s.C - 8
    for row in range(8, s.R - 1):
        at = (row - 8) * wide % len(text)
        page[row, 4:4 + wide] = list((text * 2)[at:at + wide])
    r = np.random.default_rng(s.seed)
    fuel = (page != ' ') * r.uniform(.75, 1.25, page.shape)
    # when the edge of the fire gets to each letter: it starts low,
    # climbs three times as fast as it sinks, and frays as it goes
    y, x = np.mgrid[0:s.R, 0:s.C].astype(np.float32)
    high = np.where(y < 50, 50 - y, 3 * (y - 50))
    away = np.hypot((x - 46) * .5, high)
    when = away / 62 + .30 * (noise(x / 26, y / 15, 0, s.seed, 4) - .5)
    when = when - when[49, 46]
    when = .01 + .90 * np.clip(when / when.max(), 0, 1) ** .8
    heat, done, embers = np.zeros(page.shape, np.float32), -1, []


def step(i):
    global heat, embers
    # fire rises, leans in the wind, and cools on its way up
    wind = 1.1 * np.sin(i * .045) + .5 * np.sin(i * .13)
    lift = .62 + .5 * S.pulse[i]
    up = np.float32([[1, 0, wind * .35], [0, 1, -lift]])
    rise = cv2.warpAffine(heat, up, (S.C, S.R))
    lick = cv2.blur(r.random(heat.shape).astype(np.float32), (5, 3))
    heat = np.clip(rise * (1 - .24 * lick), 0, 1)
    # what the edge has reached burns, and burns itself away
    alight = (i / S.n + .07 > when) & (fuel > 0)
    heat[alight] = np.maximum(heat[alight], .60 + .75 * lick[alight])
    fuel[alight] = np.maximum(fuel[alight] - .030, 0)
    # sparks on the kick
    hot = np.argwhere(heat > .8)
    for _ in range(int(9 * S.kick[i]) if len(hot) else 0):
        y, x = hot[r.integers(len(hot))]
        drift, speed = r.uniform(-.5, .5), r.uniform(.5, 1.2)
        embers.append([y, x, drift, speed, 1.])
    for e in embers:
        e[0] -= e[3]
        e[1] += e[2] + wind * .3 + .4 * np.sin(i * .3 + e[3] * 9)
        e[4] -= .022
    embers = [e for e in embers
              if e[4] > 0 and e[0] > 1 and 0 < e[1] < S.C - 1]


def draw(i):
    global done
    if i < done:
        setup(S)                  # asked for an earlier frame: rerun
    if done < 0:                  # it is already alight at frame 0
        for _ in range(45):
            step(0)
    while done < i:
        done += 1
        step(done)
    ch, col = blank(S.R, S.C)
    left = (page != ' ') & (fuel > 0)
    ch[left], col[left] = page[left], PAPER
    ash = (page != ' ') & (fuel <= 0)          # what it leaves
    ch[ash], col[ash] = page[ash], CHAR
    # the fire lights the paper round it
    glow = cv2.GaussianBlur(heat, (0, 0), 7)[..., None]
    col[left | ash] += (glow * (260, 60, -90))[left | ash]
    lit = heat > .16
    k = np.clip(heat * 1.12, 0, 1) * 5
    lo = np.minimum(k.astype(int), 4)
    fire = FLAME[lo] + (FLAME[lo + 1] - FLAME[lo]) * (k - lo)[..., None]
    tongue = ramp(heat, '.:^*)(%#&@')
    ch[lit] = np.where(left, page, tongue)[lit]
    col[lit] = fire[lit]
    for y, x, _, _, life in embers:
        ch[int(y), int(x)] = "*" if life > .5 else "."
        col[int(y), int(x)] = FLAME[2] + (FLAME[5] - FLAME[2]) * life
    return ch, np.clip(col, 0, 255)
