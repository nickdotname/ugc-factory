"""The page is a pane of glass: this file's own code printed on it, and a steel ball that hits it on every bar line. Each
hit drives the cracks further, light leaks through them, and on the last one the pane gives way: every shard turns in the
air with its piece of the code still on it, and the morning that was behind it all along floods in. Our own picture, drawn
by the code below. The panel shows the code under the rule.

Built 2026-12-22 on what the page's best scene does (spill.py: the page itself is destroyed), with ONE moment to wait for
and a count of the hits.
"""
FILE = 'glass.py'
TITLE, ARTIST, YEAR = 'Glass', '', ''
PALETTE = dict(accent=(255, 176, 60), hud=(236, 238, 246))
CELL = (9, 16); GRID = (60, 120)
WASH = .22; INK = 1.0
# ---
# this page is printed on glass, and the ball never misses
import numpy as np
from ink import blank, slope, ramp, mix, noise

TYPE, GLASS, LEAK = (150, 170, 226), (52, 74, 120), (255, 196, 96)
EYE = 900.                        # how far we stand from the pane
SHARDS = 90


def setup(s):
    global S, page, hits, spot, piece, mid, edge, lean, away, cut, free
    S = s
    text = ' '.join(open(__file__).read().split('# ---\n')[-1].split())
    page = np.full((s.R, s.C), ' ', '<U1')
    for row in range(8, s.R):
        at = (row - 8) * s.C % len(text)
        page[row] = list((text * 2)[at:at + s.C])
    # a hit on every bar line; the last leaves time to see it fall
    first = np.ceil(s.beat[0] / 4 - .1) * 4
    last = np.floor((s.beat[-1] - 7.5) / 4) * 4
    hits = np.arange(min(first, last), last + 1, 4)
    r = np.random.default_rng(s.seed)
    spot = np.array([r.uniform(-90, 90), r.uniform(-20, 60)])
    # the shards: small round the hit, big at the corners
    far, a = 760 * r.random(SHARDS) ** 1.35, r.uniform(0, 6.283, SHARDS)
    mid = spot + np.stack([far * np.cos(a), far * np.sin(a)], 1)
    x, y = place()
    gap = np.hypot(x[..., None] - mid[:, 0], y[..., None] - mid[:, 1])
    piece = gap.argmin(-1)
    near = np.sort(gap, -1)
    edge = near[..., 1] - near[..., 0] < 13    # cells on a crack
    two = np.argsort(gap, -1)[..., :2]
    gx = mid[two[..., 1]] - mid[two[..., 0]]
    cut = slope(np.arctan2(gx[..., 1], gx[..., 0]) + np.pi / 2)
    # each turns round its own axis and flies out and at us
    lean = r.normal(0, 1, (SHARDS, 3)) * (1, 1, .35)
    lean /= np.linalg.norm(lean, axis=1)[:, None]
    push = np.exp(-far / 420)
    away = np.stack([(mid[:, 0] - spot[0]) * (.35 + push),
                     (mid[:, 1] - spot[1]) * (.35 + push),
                     -r.uniform(60, 420, SHARDS) * (.4 + push)], 1)


    # every hit after the first knocks a few out; the last, the rest
    rank = np.argsort(np.argsort(far)) / SHARDS
    k = np.ceil((rank / .38) ** .67 * (len(hits) - 2)).astype(int)
    free = hits[np.clip(k, 1, len(hits) - 1)]


def place():
    # the middle of every letter, in pixels from the pane's centre
    y, x = np.mgrid[0:S.R, 0:S.C]
    return x * 9. + 4.5 - S.C * 4.5, y * 16. + 8 - S.R * 8


def morning(t, won):
    # what is behind the glass: a sun, a sky, a sea
    x, y = place()
    up = np.clip((190 - y) / 640, 0, 1)
    sky = mix((255, 150, 60), (190, 50, 130), np.clip(up * 2, 0, 1))
    sky = mix(sky, (54, 50, 170), np.clip(up * 2 - .8, 0, 1))
    d = np.hypot(x, y - 90)
    near = np.exp(-np.maximum(d - 190, 0) / 90)
    sky = mix(sky, (255, 214, 120), near)
    ch = ramp(.45 + .4 * noise(x / 420, y / 90, .5 * t, 5, 3), '-=+*#')
    sky[d < 190], ch[d < 190] = (255, 244, 190), '@'
    sea = y > 190
    swell = np.sin(y * .21 + 2 * np.sin(x * .011 + t) - 2.4 * t)
    path = np.exp(-(x / (90 + .9 * (y - 190))) ** 2)
    wet = mix((40, 44, 140), (255, 190, 90),
              np.clip(path * (.6 + .5 * swell), 0, 1))
    ch[sea] = np.where(swell > .2, '~', '-')[sea]
    sky[sea] = wet[sea]
    return ch, sky * (1 + .5 * np.exp(-won * 1.6))


def pane(b):
    # the shards in the air now: the letter and light in each cell
    x, y = place()
    ch, col = blank(S.R, S.C)
    depth = np.full(x.shape, 1e9)
    ray = np.stack([x, y, 0 * x + EYE], -1).reshape(-1, 3)
    for k in np.nonzero(free <= b)[0]:
        won = b - free[k]
        go = .9 * won / (1 + .50 * won)        # fast, then floating
        a = go * (.35 + .5 * abs(away[k, 2]) / 420)
        X, Y, Z = lean[k]
        K = np.array([[0, -Z, Y], [Z, 0, -X], [-Y, X, 0]])
        turn = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
        at = np.append(mid[k], EYE) + away[k] * go
        at[1] += 5 * won * won                 # and down
        # the ray through a cell meets the shard's plane: where?
        n = turn[:, 2]
        z = (n @ at) / (ray @ n + 1e-6)
        q = (ray * z[:, None] - at) @ turn[:, :2] + mid[k]
        c = np.floor(q[:, 0] / 9 + S.C / 2).astype(int)
        r = np.floor(q[:, 1] / 16 + S.R / 2).astype(int)
        ok = (z > .1) & (r >= 0) & (r < S.R) & (c >= 0) & (c < S.C)
        ok[ok] = piece[r[ok], c[ok]] == k
        ok &= z < depth.ravel()
        r, c, cell = r[ok], c[ok], np.nonzero(ok)[0]
        shine = abs(n @ (.48, -.6, .64)) ** 8  # it flashes as it turns
        tone = np.where((page[r, c] == ' ')[:, None], GLASS, TYPE)
        tone = mix(tone, (255, 250, 235), .15 + .85 * shine)
        tone[edge[r, c]] = (255, 255, 255)
        letter = np.where(page[r, c] == ' ', ':', page[r, c])
        letter = np.where(edge[r, c], cut[r, c], letter)
        ch.ravel()[cell] = letter
        col.reshape(-1, 3)[cell] = tone
        depth.ravel()[cell] = z[ok]
    return ch, col


def draw(i):
    b, t = S.beat[i], i / S.fps
    x, y = place()
    won = b - hits[-1]                          # beats since it broke
    n = (hits <= b).sum()
    ch, col = morning(t, won if won > 0 else 9)
    hold = free[piece] > b                      # still in the frame
    if hold.any():
        type_ = np.tile(np.float32(TYPE), (S.R, S.C, 1))
        # the cracks so far: each hit drives them further out
        since = b - hits[n - 1] if n else 9
        jump = 1 - np.exp(-7 * since)
        far = 110 + 640 * (n - 1 + jump) / len(hits)
        d = np.hypot(x - spot[0], y - spot[1])
        on = edge & (d < far)
        letter = np.where(on, cut, page)
        glow = np.clip(1.25 - .8 * d / far + .5 * np.exp(-since), 0, 1)
        soft = np.exp(-d / 130) * n / len(hits)
        type_ = mix(type_, LEAK, np.where(on, glow, soft * .7))
        ch[hold], col[hold] = letter[hold], type_[hold]
    c2, k2 = pane(b)
    on = c2 != ' '
    ch[on], col[on] = c2[on], k2[on]
    # the ball: out towards us and back, once a bar; then through
    u = ((b - hits[0]) % 4) / 4
    out = 4 * u * (1 - u) * 520 if won < 0 else -900 * won
    big = EYE / (EYE - out)
    bx = (spot[0] + 150 * np.sin(6.283 * u) * (won < 0)) * big
    by = (spot[1] + .18 * max(out, 0)) * big
    d = np.hypot(x - bx, y - by) / (74 * big)
    ball = (d < 1) & (big > .3)
    nx, ny = (x - bx) / (74 * big), (y - by) / (74 * big)
    nz = np.sqrt(np.clip(1 - d * d, 0, 1))
    sun = np.clip(-.5 * nx - .62 * ny + .6 * nz, 0, 1)
    tone = mix((70, 30, 20), (255, 120, 36), .25 + .75 * sun)
    tone = mix(tone, (255, 255, 255), sun ** 18)
    if won < 0:                                 # its shadow, closing in
        s = np.hypot(x - bx - out * .3, y - by - out * .3) < 74
        col[s & ~ball] *= .35
    ch[ball] = ramp(.25 + .75 * sun, '=+*#%@')[ball]
    col[ball] = tone[ball]
    return ch, np.clip(col, 0, 255)


def count(i):
    n = int((hits <= S.beat[i]).sum())
    return 'HIT %d / %d' % (n, len(hits)) if n < len(hits) else 'BROKEN'
