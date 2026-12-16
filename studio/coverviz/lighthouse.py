"""Hero scene: a lighthouse on a rock in a night sea, its lamp turning once every two bars, the moon low behind it.
Our own picture: a real 3D world (studio/coverviz/sdf.py: distance functions, sphere tracing, soft shadows, occlusion)
lit by the code below and set in type by studio/coverviz/shade.py. The panel shows the code under the rule.

Rebuilt 2026-12-16 (Dylan: the hand-painted scenes are "not nearly as high quality enough"): the old version painted
flat regions (a ':' sea, a '#' rock); this one is lit geometry, so the tower is round, the rock has creases, the sea
catches the moon and the beam, and the letters follow the light.
"""
FILE = 'lighthouse.py'
TITLE, ARTIST, YEAR = 'Lighthouse', '', ''
PALETTE = dict(accent=(255, 176, 84), hud=(196, 214, 232))
CELL = (9, 16); GRID = (60, 120)
# ---
# a lighthouse, one turn of the lamp every two bars
import numpy as np
from sdf import camera, march, normal, shadow, occlusion, scatter
from sdf import column, sphere, smin, which, unit
from space import beam
from shade import letters

MOON = unit((-.7, .55, -.45))             # high, over the left shoulder
DISC = unit((-.5, .32, 1))                # where it shows in the sky
COOL, WARM = np.float32([.5, .68, 1]), np.float32([1, .62, .26])
NIGHT = np.float32([.006, .014, .05])
RED, WHITE = np.float32([.85, .14, .1]), np.float32([.95, .92, .86])
STONE = np.float32([.36, .37, .44])
AT, TOP = (1.8, 9.0), np.float32([1.8, 6.1, 9.0])


def setup(s):
    global S, eye, rays, stars
    S = s
    eye, rays = camera(s.R, s.C, (-1.2, 2.2, 2.4), (1.6, 3.7, 9), 64)
    stars = np.random.default_rng(s.seed).random(rays.shape[:2])


def sea(p):
    x, z, t = p[:, 0], p[:, 2], S.t
    h = .12 * np.sin(.7 * z + .4 * x - 1.2 * t)
    h += .06 * np.sin(1.7 * z - 1.1 * x + 1.9 * t)
    h += .025 * np.sin(3.9 * x + 2.6 * z - 3.1 * t)
    return (p[:, 1] - h * S.swell) * .7


def rock(p):
    r = sphere(p, (AT[0], -1.6, AT[1]), 2.6)
    r = smin(r, sphere(p, (AT[0] - 2.1, -.9, AT[1] - .6), 1.4), .6)
    r = smin(r, sphere(p, (AT[0] + 1.8, -1, AT[1] + .5), 1.5), .6)
    x, y, z = p[:, 0], p[:, 1], p[:, 2]
    return r + .09 * np.sin(5 * x) * np.sin(4 * y + 3 * z)


def tower(p):
    y = p[:, 1]
    body = column(p, AT, .66 - .05 * y, .5, 5.6) * .9
    deck = column(p, AT, .9, 5.55, 5.68)
    room = column(p, AT, .42, 5.68, 6.5)
    cap = np.maximum(sphere(p, (AT[0], 6.5, AT[1]), .5), 6.5 - y)
    return np.minimum(np.minimum(body, deck), np.minimum(room, cap))


def world(p):
    return np.minimum(sea(p), np.minimum(rock(p), tower(p)))


def draw(i):
    S.t = t = i / S.fps
    kick = S.pulse[i]
    S.swell = 1 + .8 * kick
    turn = 2 * np.pi * S.beat[i] / 8          # one turn = two bars
    aim = unit((np.sin(turn), -.06, -np.cos(turn)))
    far, p, on = march(world, eye, rays, 80)
    n = normal(world, p)
    part = which(sea(p), rock(p), tower(p))
    # what each thing is made of: water, stone, red and white bands
    band = (np.floor(p[:, 1] / .8) % 2 == 0)[:, None]
    coat = np.where(band, RED, WHITE)
    stuff = np.select([part[:, None] == 0, part[:, None] == 1],
                      [NIGHT, STONE], coat)
    # moonlight with soft shadows; the lamp as a warm point light
    moon = np.clip(n @ MOON, 0, 1) * shadow(world, p, n, MOON)
    ao = occlusion(world, p, n)
    to = TOP - p
    dist = np.linalg.norm(to, axis=-1)
    near = np.clip((n * to).sum(-1) / dist, 0, 1) / (1 + dist ** 2 / 6)
    sky = (.5 + .5 * n[:, 1]) * ao
    rgb = stuff * COOL * (1.4 * moon + .35 * sky)[:, None]
    rgb += stuff * WARM * (3 * near * ao)[:, None]
    # the sea is a mirror: the moon and the lamp shine off it
    look = rays[on]
    off = look - 2 * (look * n).sum(-1)[:, None] * n
    glint = np.clip(off @ DISC, 0, 1) ** 30 * 3
    hot = np.clip(off @ unit(TOP - eye), 0, 1) ** 150 * 4
    shine = (1 + (look * n).sum(-1)) ** 4    # grazing: mirrors the sky
    wet = (part == 0)[:, None]
    rgb += wet * (COOL * (glint + .12 * shine)[:, None]
                  + WARM * hot[:, None])
    room = (part == 2) & (p[:, 1] > 5.68) & (p[:, 1] < 6.5)
    rgb[room] = WARM * (1.6 + kick) + .4
    fog = np.exp(-far[on] / 40)[:, None]
    img = scatter(on, rgb * fog + NIGHT * (1 - fog), far.shape)
    # the sky: the moon and its halo, stars, the beam in the air
    sky = ~on
    halo = np.clip(rays @ DISC, 0, 1)
    glow = halo ** 2000 * 4 + halo ** 40 * .35
    up = np.clip(rays[..., 1], 0, 1)
    img[sky] = NIGHT * (2 - 1.5 * up[sky])[:, None]
    img[sky] += COOL * glow[sky][:, None]
    twinkle = stars > .9975 - .001 * np.sin(3 * t + 40 * stars)
    img[sky & twinkle] += .8 * COOL
    a1, s1 = beam(eye, rays, TOP, aim, .06, 40)
    a2, s2 = beam(eye, rays, TOP, -aim, .06, 40)
    air = a1 * (s1 < far) + a2 * (s2 < far)
    img += WARM * (air * (.8 + .4 * kick))[..., None]
    flat = np.where(wet, np.float32([0, 1, 0]), n)  # waves: no outline
    return letters(img, far, scatter(on, flat, far.shape))
