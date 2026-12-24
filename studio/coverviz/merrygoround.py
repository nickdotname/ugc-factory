"""A carousel at night: it turns once every four bars, the horses go up and down on the beat, the bulbs chase. Our own
picture, painted by the code below (studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'carousel.py'
TITLE, ARTIST, YEAR = 'Carousel', '', ''
PALETTE = dict(accent=(255, 170, 200), hud=(255, 236, 220))
CELL = (9, 16); GRID = (60, 120)
# ---
# a carousel: ten horses, one turn every four bars
import numpy as np
from scenery import sheet, fog, blend, over, light, poly, line
from scenery import dots, rgb
from shade import letters

PINK, CREAM = rgb(.85, .10, .28), rgb(1.0, .82, .55)
GOLD, TEAL = rgb(1.4, .72, .16), rgb(.03, .38, .42)
WIDE, DEEP = .74, .17  # the ring, and how round it looks
COATS = [rgb(.95, .92, .88), rgb(.32, .13, .05), rgb(.85, .62, .32),
         rgb(.10, .09, .12), rgb(.9, .5, .55)]
# one horse, nose to the right: neck, back, tail, legs in a gallop
HORSE = np.float32([
    (.50, .30), (.53, .22), (.47, .19), (.38, .22), (.32, .10),
    (.40, .02),
    (.52, -.06), (.47, -.17), (.42, -.15), (.44, -.07), (.28, -.05),
    (.10, -.08), (-.12, -.06), (-.30, -.10), (-.46, -.22), (-.53, -.17),
    (-.40, -.02), (-.34, .10), (-.50, .06), (-.62, -.06), (-.60, .10),
    (-.46, .19), (-.28, .20), (-.05, .15), (.10, .19), (.20, .34),
    (.31, .42), (.34, .47), (.38, .40)])


def setup(s):
    global S, X, Y, stars
    S = s
    X, Y = sheet(s)
    r = np.random.default_rng(s.seed)
    stars = r.random(X.shape) > .994


def ring(a, y, r=WIDE):
    # a place on the turning floor: x, y, how near (-1 .. 1)
    return r * np.sin(a), y - DEEP * r / WIDE * np.cos(a), np.cos(a)


def horse(img, a, k, b):
    x, y, near = ring(a, -.30, .60)
    size = .36 * (1 + .30 * near)
    up = .055 * np.sin(np.pi * b + k * 2.4)  # one goes up as one lands
    turn = np.cos(a) + .0001                     # side on in front
    turn = np.sign(turn) * max(abs(turn), .22)
    dim = .30 + .70 * (near + 1) / 2
    x0, top, foot = x, .33, y - .10
    over(img, GOLD * dim, line([(x0, top), (x0, foot)], 2 + near))
    p = HORSE * (size * turn, size) + (x, y + .13 + up)
    m = poly(p)
    coat = COATS[k % 5]
    lit = .45 + .9 * np.clip((Y - y - .02 - up) / size * 1.5, 0, 1)
    over(img, coat * (lit * dim)[..., None], m)
    q = lambda *c: np.float32(c) * \
                              (size * turn, size) + (x, y + .13 + up)
    over(img, PINK * dim * 1.3,
         poly(q((-.16, .19), (.12, .21), (.10, .02), (-.13, .02))))
    over(img, GOLD * dim, poly(q((-.08, .19), (.07, .20), (.04, .27),
                                 (-.09, .25))))
    mane = q((.10, .20), (.20, .36), (.33, .47))
    over(img, TEAL * 1.6 * dim, line(mane, 3 + near))
    over(img, PINK * dim, line(q((.33, .10), (.47, .22)), 1))


def draw(i):
    t, b, kick = i / S.fps, S.beat[i], S.pulse[i]
    turn = 2 * np.pi * b / 16
    img = blend(rgb(.10, .03, .16), rgb(.008, .008, .05), Y + .55)
    img[stars & (Y > .1)] = .5
    # the ground, wet, holding the lights
    wet = fog(X * 5, Y * 26, 3)
    low = -.62 - .02 * np.cos(X)
    floor = GOLD * .32 * (wet ** 2 * np.exp(-(X / .7) ** 2))[..., None]
    over(img, floor + rgb(.012, .008, .03), (low - Y) * 50)
    # the drum in the middle: panels and mirrors going round
    u = np.arcsin(np.clip(X / .27, -1, 1)) + turn
    panel = (u * 8 / np.pi) % 2
    drum = np.where((panel < 1)[..., None], CREAM * .55, PINK * .6)
    oval = np.hypot((panel % 1 - .5) * 1.5, Y * 1.6 - .02) < .42
    drum[oval] = GOLD * .8
    drum *= (np.sqrt(np.clip(1 - (X / .27) ** 2, 0, 1)) + .1)[..., None]
    deck(img, turn, kick)
    over(img, drum, (np.abs(X) < .27) & (Y > -.34) & (Y < .36))
    order = sorted(
    range(10),
    key=lambda k: np.cos(
        turn +
        k *
        np.pi /
         5))
    for k in order:
        horse(img, turn + k * np.pi / 5, k, b)
    roof(img, turn, b, kick)
    glow = np.exp(-((X / .8) ** 2 + ((Y - .1) / .45) ** 2) * 1.5)
    light(img, GOLD, glow * .05 * (1 + kick))
    return letters(img)


def deck(img, turn, kick):
    # the round floor, its boards, and the lit edge under it
    y = Y + .37
    d = np.hypot(X / .80, y / .22)
    a = np.arctan2(X / .80, -y / .22) - turn
    board = np.where(np.sin(a * 20) > 0, .34, .24)
    edge = (np.abs(X) < .80) & (y < 0)
    low = -.22 * np.sqrt(np.clip(1 - (X / .8) ** 2, 0, 1))
    skirt = edge & (y > low - .11)
    v = np.arcsin(np.clip(X / .8, -1, 1)) - turn
    tone = np.where((np.sin(v * 16) > 0)[..., None], PINK, CREAM * .8)
    over(img, tone * .75, skirt)
    over(img, rgb(.75, .36, .16) * board[..., None] * 1.6, d < 1)
    over(img, GOLD, edge & (np.abs(y - low) < .012))


def roof(img, turn, b, kick):
    # a striped cone, a scalloped edge, two rows of bulbs that chase
    h = (Y - .40) / .36  # 0 at the eave, 1 on top
    wide = .90 * np.clip(1 - h, .0, 1) ** .8
    bow = .07 * np.sqrt(np.clip(1 - (X / .9) ** 2, 0, 1))
    u = np.arcsin(np.clip(X / np.maximum(wide, .01), -1, 1)) + turn
    stripe = np.sin(u * 8) > 0
    lit = .30 + .75 * np.clip(np.cos(u - turn + .5), 0, 1)
    cone = np.where(stripe[..., None], PINK, CREAM) * lit[..., None]
    over(img, cone, (np.abs(X) < wide) & (h > -.1) & (h < 1))
    v = np.arcsin(np.clip(X / .9, -1, 1)) + turn
    lip = .43 - bow
    drop = .075 + .025 * np.abs(np.sin(v * 8))
    band = (np.abs(X) < .9) & (Y < lip) & (Y > lip - drop)
    tone = np.where((np.sin(v * 8) > 0)
                    [..., None], TEAL * 1.5, GOLD * .8)
    over(img, tone, band)
    n = np.arange(48)
    a = n * 2 * np.pi / 48 - turn
    front = np.cos(a) > 0
    x = .9 * np.sin(a)
    y = .43 - .07 * np.cos(a)
    on = (n + int(b * 2)) % 3 == 0  # they chase, two a beat
    tone = np.where(on[:, None], rgb(3, 2.4, 1.4), GOLD * .55)
    dots(img, x[front], y[front], tone[front], 3)
    y = -.37 - .22 * np.cos(a)
    dots(img, .8 / .9 * x[front], y[front] - .10, tone[front], 2)
    flag = [(0, .74), (0, .84),
             (.12, .81 + .015 * np.sin(6 * b)), (0, .78)]
    over(img, GOLD, poly(flag))
