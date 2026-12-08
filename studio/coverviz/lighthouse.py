"""Hero scene: a lighthouse turning its lamp over a night sea, one turn every two bars. Our own picture, drawn in 3D by
the code below (studio/coverviz/space.py casts a ray through every letter). The panel shows the code under the rule."""
FILE = 'lighthouse.py'
TITLE, ARTIST, YEAR = 'Lighthouse', '', ''
PALETTE = dict(accent=(255, 176, 84), hud=(196, 214, 232))
CELL = (9, 16); GRID = (60, 120)
# ---
# a lighthouse, one turn of the lamp every two bars
import numpy as np
from ink import blank, mix, paint, ramp, lit
from space import camera, ground, post, ball, lines, beam

DEEP, SEA, FOAM = (36, 74, 190), (60, 190, 255), (215, 248, 255)
GOLD, LAMP = (255, 176, 78), (255, 250, 232)
RED, WHITE, ROCK = (232, 62, 50), (238, 234, 224), (86, 100, 132)
AT = (2.3, 7.0)                           # the tower (x, z)
TOP = np.array([2.3, 5.0, 7.0])           # the lamp


def setup(s):
    global S, eye, rays, stars
    S = s
    eye, rays = camera(s.R, s.C, (0, 3.1, -2.5), (1.0, 1.5, 7), 64)
    stars = np.random.default_rng(s.seed).random((s.R, s.C))


def swell(x, z, t, big):
    a = .17 * np.sin(.8 * z + .45 * x - 1.3 * t)
    b = .09 * np.sin(1.6 * z - 1.2 * x + 1.9 * t)
    c = .04 * np.sin(3.3 * x + 2.1 * z - 2.7 * t)
    return (1 + big) * (a + b + c)


def draw(i):
    t = i / S.fps
    kick = S.pulse[i]
    turn = 2 * np.pi * (S.beat[i] / 8)       # one turn = two bars
    aim = np.array([np.sin(turn), -.1, -np.cos(turn)])
    ch, col = blank(S.R, S.C)
    sea = lambda x, z: swell(x, z, t, .7 * kick)
    far = ground(eye, rays, sea)
    water = np.isfinite(far)
    p = eye + rays * np.where(water, far, 0)[..., None]
    x, z = p[..., 0], p[..., 2]
    # the sky: stars, and the lamp's two arms through the air
    twinkle = stars > .982 - .004 * np.sin(6 * t + 90 * stars)
    star = np.where(stars > .995, '+', '.')
    paint(ch, col, twinkle & ~water, star, mix(DEEP, FOAM, stars ** 6))
    a1, _ = beam(eye, rays, TOP, aim, .09)
    a2, _ = beam(eye, rays, TOP, -aim, .09)
    air = np.maximum(a1, a2) * (.8 + .2 * kick)
    glow = mix(DEEP, GOLD, air ** .45)
    paint(ch, col, air > .05, ramp(air, ' .:;=+*#'), glow)
    # the water: lines that ride the swell, gold where the lamp lands
    # lines that run to the tower, pushed about by the swell
    lane = 3.1 * (x * .97 - z * .24) + 4.2 * sea(x, z)
    ink, letter, crowd = lines(lane)
    lift = np.clip(.5 + 2.6 * sea(x, z), 0, 1)
    tone = lit(mix(DEEP, SEA, .3 + .7 * lift), .2 + .8 * ink)
    tone = lit(tone, .45 + .55 * np.exp(-far / 30))
    dx, dz = x - TOP[0], z - TOP[2]
    dist = np.hypot(dx, dz) + 1e-6
    side = np.abs(dx * aim[0] + dz * aim[2]) / dist
    lamp = np.clip((side - .93) / .07, 0, 1) ** 1.5
    lamp *= np.clip(1.5 - dist / 16, 0, 1) * (.8 + .2 * kick)
    tone = mix(tone, lit(GOLD, .45 + .55 * ink), lamp)
    tone = mix(tone, FOAM, np.clip(lamp - .6, 0, 1) * 2 * ink)
    paint(ch, col, water, np.where(crowd > .7, ':', letter), tone)
    crest = water & (ink > .8) & (lift > .9)
    paint(ch, col, crest, '~', mix(tone, FOAM, .6))
    # the rock, the tower in red and white bands, the lamp room
    hit, n = ball(eye, rays, (AT[0], -.9, AT[1]), 1.9)
    rock = hit < far
    paint(ch, col, rock, ramp(.2 + .6 * n[..., 1], '.:=+#%'), ROCK)
    slim = lambda y: .62 - .055 * y
    hit, n = post(eye, rays, *AT, slim, .7, 4.6)
    tower = hit < np.inf
    y = eye[1] + rays[..., 1] * np.where(tower, hit, 0)
    sun = np.clip(.3 + .7 * (-.75 * n[..., 0] - .65 * n[..., 2]), .1, 1)
    band = np.floor(y / .78) % 2 == 0
    coat = lit(mix(RED, WHITE, band), .35 + .65 * sun)
    paint(ch, col, tower, ramp(sun, ':=+*#%@'), coat)
    hit, n = post(eye, rays, *AT, .5, 4.5, 4.62)
    paint(ch, col, hit < np.inf, '=', ROCK)
    hit, n = post(eye, rays, *AT, .34, 4.62, 5.3)
    glow = min(1, .65 + .35 * abs(np.cos(turn)) + .3 * kick)
    paint(ch, col, hit < np.inf, '@', np.array(LAMP) * glow)
    hit, n = ball(eye, rays, (AT[0], 5.38, AT[1]), .42)
    paint(ch, col, (hit < np.inf) & (n[..., 1] > 0), '^', RED)
    return ch, col
