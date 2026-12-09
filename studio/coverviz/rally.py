"""Hero scene: a tennis court at night under four floodlights, seen from behind the baseline; the ball is hit on every
beat of the song. Our own picture, drawn in 3D by the code below (studio/coverviz/space.py). The panel shows the code
under the rule.

Built 2026-12-09. The page's best-watched posts were the pixel tennis court and the subway (a thing that happens on
the beat, 479 and 554 views against 214 typical), and they were not ASCII; the reference page's are ASCII and are 3D.
This is that subject drawn the reference's way: the court's own lines run to the vanishing point, the surface is
strokes that lie on it, and the one bright thing to follow is the ball.
"""
FILE = 'rally.py'
TITLE, ARTIST, YEAR = 'Night rally', '', ''
PALETTE = dict(accent=(120, 200, 255), hud=(214, 224, 236))
CELL = (9, 16); GRID = (60, 120)
# ---
# a night rally: the ball is hit on every beat
import numpy as np
from ink import blank, mix, paint, lit
from space import camera, lines, ball, post, spot, stroke

HARD, GRASS, CHALK = (60, 128, 255), (30, 150, 110), (250, 252, 255)
LAMP, FUZZ, SKIN = (255, 232, 180), (226, 255, 70), (255, 200, 160)
LONG, ONE, TWO, BOX = 11.89, 4.11, 5.49, 6.40      # a court, metres
MASTS = [(-7.6, 9), (7.6, 9), (-7.6, -4), (7.6, -4)]
RED, CYAN = (255, 104, 92), (110, 230, 255)
SPARK = ((-1, -1), (-1, 1), (1, -1), (1, 1), (0, 2), (0, -2))


def setup(s):
    global S, eye, rays, stars, aim, step
    S = s
    bpm = 60 * (s.beat[-1] - s.beat[0]) / s.dur
    step = 2 if bpm > 104 else 1        # a fast song: every other beat
    eye, rays = camera(s.R, s.C, (0, 12.5, -25.8), (0, 0, -2.6), 39)
    stars = np.random.default_rng(s.seed).random((s.R, s.C))
    aim = np.random.default_rng(s.seed + 1).uniform(-3.2, 3.2, 999)


def flight(b):
    # where the ball is at beat b: out over the net, one bounce
    k = int(np.floor(b))
    u = b - k
    way = 1 if k % 2 == 0 else -1
    x = aim[k] + (aim[k + 1] - aim[k]) * u
    z = way * (LONG - .4) * (2 * u - 1)
    v = u / .68 if u < .68 else (u - .68) / .32
    y = 1 - v + 6.4 * v * (1 - v) if u < .68 else v + 2 * v * (1 - v)
    return np.array([x, max(y, .12), z])


def stand(b, mine):
    # a player runs to where the next ball will come
    k = int(np.floor((b - mine) / 2)) * 2 + mine
    u = np.clip((b - k) / 2 * 1.5, 0, 1)
    u = u * u * (3 - 2 * u)
    return aim[k] + (aim[k + 2] - aim[k]) * u


def player(ch, col, x, z, face, swing, kit):
    hit, n = post(eye, rays, x, z, .24, 0, 1.4)
    sun = np.clip(.6 - .4 * n[..., 0], .3, 1)
    paint(ch, col, hit < np.inf, '#', lit(kit, sun))
    hit, n = ball(eye, rays, (x, 1.68, z), .24)
    paint(ch, col, hit < np.inf, '@', SKIN)
    a = -1.9 + 3.0 * swing
    grip = np.array([x + .3, 1.25, z])
    head = grip + 1.1 * np.array([.5 * np.cos(a), np.sin(a), face * .3])
    stroke(ch, col, grip, head, CHALK, 2)
    r, c = spot(head)
    if 0 <= r < S.R and 0 <= c < S.C - 1:
        ch[r, c:c + 2] = 'O'
        col[r, c:c + 2] = CHALK


def draw(i):
    b = S.beat[i] / step
    kick = S.pulse[i]
    ch, col = blank(S.R, S.C)
    paint(ch, col, stars > .992, '.', lit(CHALK, stars ** 30))
    # the ground: strokes that run up the court, four pools of light
    down = rays[..., 1] < -1e-3
    far = np.where(down, -eye[1] / np.minimum(rays[..., 1], -1e-3), 1e9)
    p = eye + rays * far[..., None]
    x, z = p[..., 0], p[..., 2]
    grain, letter, crowd = lines(x / .68)
    glow = sum(1 / (1 + ((x - a) ** 2 + (z - c) ** 2) / 90)
               for a, c in MASTS)
    glow = np.clip(.42 + .55 * glow * (.9 + .3 * kick), 0, 1)
    inside = (np.abs(x) < TWO) & (np.abs(z) < LONG)
    apron = (np.abs(x) < 10.5) & (np.abs(z) < 19.5)
    tone = mix(lit(GRASS, .55), HARD, inside)
    tone = lit(tone, glow * (.45 + .55 * grain))
    letter = np.where(crowd > .8, ':', letter)
    paint(ch, col, down & apron, letter, tone)
    # the lines, a little wider far away so they never break
    w = .05 + .0035 * far
    ax, az = np.abs(x), np.abs(z)
    chalk = (np.abs(ax - TWO) < w) | (np.abs(ax - ONE) < w)
    chalk |= (np.abs(az - LONG) < 1.7 * w) & (ax < TWO)
    chalk |= (np.abs(az - BOX) < 2.2 * w) & (ax < ONE)
    chalk |= (ax < w) & (az < BOX)
    chalk &= inside | (np.abs(az - LONG) < 1.7 * w) & (ax < TWO + w)
    paint(ch, col, down & chalk, '#', lit(CHALK, .35 + .65 * glow))
    # the masts and their lamps
    for a, c in MASTS:
        hit, n = post(eye, rays, a, c, .13, 0, 4.4)
        paint(ch, col, hit < far, '|', lit(CHALK, .3))
        r, k = spot((a, 4.7, c))
        if 1 <= r < S.R and 3 <= k < S.C - 3:
            ch[r - 1:r + 1, k - 3:k + 4] = '@'
            col[r - 1:r + 1, k - 3:k + 4] = lit(LAMP, .7 + .3 * kick)
    at = flight(b)
    swing = np.clip((b % 1) / (.16 / step), 0, 1)
    back = int(np.floor(b)) % 2 == 1
    arm = swing if back else 1
    player(ch, col, stand(b, 1), LONG + .7, -1, arm, CYAN)
    # the net: a mesh you can see through, a white tape on top
    reach = -eye[2] / rays[..., 2]
    q = eye + rays * reach[..., None]
    high = q[..., 1]
    net = (np.abs(q[..., 0]) < 6.2) & (high > 0) & (high < .99)
    mesh = net & ((np.indices(ch.shape).sum(0) % 2) == 0)
    paint(ch, col, mesh, 'x', lit(CHALK, .42))
    paint(ch, col, net & (high > .72), '=', lit(CHALK, .95))
    # the ball: its shadow on the court, a short tail, then itself
    r, c = spot((at[0], 0, at[2]))
    if 0 <= r < S.R and 1 <= c < S.C - 1:
        col[r, c - 1:c + 2] *= .25
    for j in range(5, 0, -1):
        r, c = spot(flight(b - .028 * j / step))
        if 0 <= r < S.R and 0 <= c < S.C:
            ch[r, c] = '.' if j > 2 else 'o'
            col[r, c] = np.array(FUZZ) * (1 - .15 * j)
    hit, n = ball(eye, rays, at, .27)
    paint(ch, col, hit < np.inf, '@', FUZZ)
    r, c = spot(at)
    if 0 <= r < S.R and 0 <= c < S.C:
        ch[r, c] = '@'
        col[r, c] = FUZZ
        if b % 1 < .1 / step:               # the hit: a spark
            for dr, dc in SPARK:
                if 0 <= r + dr < S.R and 0 <= c + dc < S.C:
                    ch[r + dr, c + dc] = '*'
                    col[r + dr, c + dc] = CHALK
    arm = 1 if back else swing
    player(ch, col, stand(b, 0), -LONG - .7, 1, arm, RED)
    return ch, col
