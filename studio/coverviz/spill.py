"""Letters with weight: the page is this file's own code, and a ball bounces through it. Every letter it touches comes
loose, falls, and piles up at the bottom like sand, coloured by when it fell. The ball reaches a side wall on every
other beat. Our own picture, drawn by the code below. The panel shows the code under the rule.

Built 2026-12-10 after a reference Dylan sent (a creature swimming through a typed receipt and pushing the type
aside, docs/brain/research/ascii.md, fifth pass). What is taken from it: type is a material, a plain document is the
world, and one moving body disturbs it. What is ours: the document is the program itself, and the letters obey
gravity and stack, so the frame ends as a heap of the code that drew it.
"""
FILE = 'spill.py'
TITLE, ARTIST, YEAR = 'Spill', '', ''
PALETTE = dict(accent=(226, 255, 70), hud=(214, 222, 236))
CELL = (9, 16); GRID = (60, 120)
WASH = .22
# ---
# a ball in a page of code: what it touches falls and piles up
import colorsys
import numpy as np
from ink import blank

TYPE, FUZZ = (176, 194, 238), (226, 255, 70)
BIG = 3.4                         # the ball, in rows
G = .05                           # gravity, rows a frame a frame


def setup(s):
    global S, page, there, heap, tint, loose, done
    S = s
    # the page: this file, run together and wrapped to the frame
    text = ' '.join(open(__file__).read().split('# ---\n')[-1].split())
    page = np.full((s.R, s.C), ' ', '<U1')
    wide = s.C - 8
    for r in range(8, s.R - 17):
        at = (r - 8) * wide % len(text)
        page[r, 4:4 + wide] = list((text * 2)[at:at + wide])
    there = page != ' '           # letters still on the page
    heap = np.full((s.R, s.C), ' ', '<U1')
    tint = np.zeros((s.R, s.C, 3), np.float32)
    loose, done = [], -1          # falling letters; the last frame run


def ball(b):
    # side to side in two beats; up and down a little slower each
    # time, so it never takes the same path twice
    tri = lambda v: 1 - abs(v % 2 - 1)
    return (BIG + 2 + (S.R - 2 * BIG - 20) * tri(b / 3.37 + .3),
            8 + (S.C - 16) * tri(b / 2))


def step(i):
    # one frame of the world: knock letters loose, let them fall
    y, x = ball(S.beat[i])
    rr, cc = np.mgrid[0:S.R, 0:S.C]
    hit = there & (np.hypot(rr - y, (cc - x) * 9 / 16) < BIG + .5)
    hue = colorsys.hsv_to_rgb(.52 + .62 * i / S.n, .62, 1)
    for r, c in zip(*np.where(hit)):
        push = np.array([r - y, (c - x) * .5])
        push /= np.hypot(*push) + .01
        loose.append([float(r), float(c), .4 * push[0] - .3,
                      .45 * push[1], page[r, c], hue])
    there[hit] = False
    for p in loose[:]:
        p[2] += G
        p[0] = max(p[0] + p[2], 0)
        p[1] = min(max(p[1] + p[3], 1), S.C - 2)
        p[3] *= .96
        r, c = min(int(p[0]), S.R - 1), int(round(p[1]))
        if r < S.R - 1 and heap[r + 1, c] == ' ':
            continue                       # still in the air
        # it has landed on the floor or the heap: like sand, it
        # rolls off a peak to whichever side is lower, else it stays
        side = [k for k in (c - 1, c + 1) if 0 < k < S.C - 1
                and r < S.R - 1 and heap[r + 1, k] == ' ']
        if side:
            p[1] = side[(i + r) % len(side)]
            p[3] = 0
            continue
        while r > 0 and heap[r, c] != ' ':
            r -= 1
        heap[r, c] = p[4]
        tint[r, c] = np.array(p[5]) * 255
        loose.remove(p)


def draw(i):
    global done
    if i < done:
        setup(S)                  # asked for an earlier frame: rerun
    while done < i:
        done += 1
        step(done)
    ch, col = blank(S.R, S.C)
    ch[there] = page[there]
    col[there] = TYPE
    digit = there & np.isin(page, list('0123456789'))
    col[digit] = (255, 150, 90)
    pile = heap != ' '
    ch[pile] = heap[pile]
    col[pile] = tint[pile]
    for r, c, _, _, letter, hue in loose:
        ch[int(r), int(round(c))] = letter
        col[int(r), int(round(c))] = np.array(hue) * 255
    y, x = ball(S.beat[i])
    rr, cc = np.mgrid[0:S.R, 0:S.C]
    d = np.hypot(rr - y, (cc - x) * 9 / 16)
    on = d < BIG
    lit = 1 - .5 * np.hypot(rr - y + 1.2, (cc - x) * 9 / 16 + 1.2) / BIG
    ch[on] = np.where(lit > .75, '@', np.where(lit > .5, '#', '+'))[on]
    col[on] = (np.array(FUZZ) * np.clip(lit, .35, 1)[..., None])[on]
    return ch, col
