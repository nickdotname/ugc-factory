"""Cozy scene: a window seat on a night train. Through the glass a snowy town slides past under the moon, its windows
lit; inside, one warm lamp lights the sill, a cat asleep on it and a cup of tea steaming. Our own scene (after
@terrydjo.arts and @shanef3d): a real 3D world (studio/coverviz/sdf.py) lit by the code below and set in type by
studio/coverviz/shade.py.

Rebuilt 2026-12-16. Dylan on the old one (flat blocks of ':' sky, '#' town, 'o' windows, a dark silhouette): "this
isn't nearly as high quality enough at all". Now the car, the sill, the cat and the cup are solids lit by the lamp with
soft shadows, and the town outside is houses with roofs, lit windows and moonlit snow, moving past at train speed.
"""
FILE = 'night_train.py'
TITLE, ARTIST, YEAR = 'Night Train', 'Close Quarters', ''
PALETTE = dict(accent=(255, 170, 74), hud=(220, 194, 166))
CELL = (9, 16); GRID = (60, 120)
# ---
# night train: a cold town slides past the glass; the warm car
import numpy as np
from sdf import camera, march, normal, shadow, occlusion, scatter
from sdf import box, column, sphere, capsule, torus, smin, which, unit
from sdf import lazy
from shade import letters

LAMP = np.float32([-1.2, 2.2, 1.2])       # the reading lamp
WARM, MOON = np.float32([1, .62, .3]), np.float32([.45, .6, 1])
UP = unit((.5, .7, .6))                   # the moon, out ahead
WOOD, CLOTH = np.float32([.22, .13, .08]), np.float32([.3, .08, .06])
SNOW, ROOF = np.float32([.8, .86, 1]), np.float32([.25, .27, .34])
CUP, CAT = np.float32([.4, .75, .7]), np.float32([1, .93, .85])
SPEED = 9.0                               # metres a second


def setup(s):
    global S, eye, rays
    S = s
    eye, rays = camera(s.R, s.C, (0, 1.5, -.35), (0, 1.55, 2), 62)


def car(p):
    wall = box(p, (0, 1.5, 2.1), (4, 2.5, .12))
    glass = box(p, (0, 1.75, 2.1), (1.25, .62, .5), .12)
    wall = np.maximum(wall, -glass)
    sill = box(p, (0, .98, 1.4), (2.4, .06, .78), .03)  # a table
    seat = box(p, (0, .2, .6), (2.4, .7, .5), .15)
    return np.minimum(np.minimum(wall, sill), seat)


def cup(p):
    c = (.72, 1.04, 1.7)
    body = column(p, (c[0], c[2]), .14, c[1], c[1] + .26)
    tea = column(p, (c[0], c[2]), .11, c[1] + .04, 2)
    body = np.maximum(body, -tea)
    side = p[:, [0, 2, 1]]                  # a ring stood on end
    ear = torus(side, (c[0] + .17, c[2], c[1] + .13), .08, .022)
    return np.minimum(body, ear)


def cat(p):
    return lazy(p, sphere(p, (-.45, 1.2, 1.7), .7), puss)


def puss(p):
    at = np.float32([-.5, 1.2, 1.75])
    body = sphere((p - at) * (1, 1.7, 1.2), (0, 0, 0), .32) / 1.7
    head = sphere(p, at + (.36, .06, -.08), .15)
    ears = np.minimum(sphere(p, at + (.32, .2, -.13), .05),
                      sphere(p, at + (.42, .2, -.05), .05))
    tail = capsule(p, at + (-.3, -.08, -.1), at + (.1, -.1, -.3), .045)
    return smin(smin(body, head, .08), np.minimum(ears, tail), .04)


def town(p):
    x = p[:, 0] + SPEED * S.t
    k = np.floor(x / 5)
    h = np.sin(k * 91.7) * 4375.5
    h = h - np.floor(h)                    # a hash per house
    cx = 5 * k + 2.5
    z = 9 + 4 * h
    tall = 1.6 + 1.4 * h
    q = np.stack([x - cx, p[:, 1] + 1, p[:, 2] - z], -1)
    house = box(q, (0, tall / 2, 0), (1.5, tall / 2, 1.3))
    roof = box(q, (0, tall, 0), (1.6, .9, 1.4))
    slope = (np.abs(q[:, 0]) * .8 + q[:, 1] - tall - .9) * .62
    roof = np.maximum(roof, slope)
    ground = p[:, 1] + 1 - .25 * np.sin(.13 * x) * np.sin(.2 * p[:, 2])
    return np.minimum(np.minimum(house, roof), ground)


def world(p):
    return np.minimum(np.minimum(car(p), town(p)),
                      np.minimum(cup(p), cat(p)))


def draw(i):
    S.t = t = i / S.fps
    kick = S.pulse[i]
    far, p, on = march(world, eye, rays, 70)
    n = normal(world, p)
    part = which(car(p), cup(p), cat(p), town(p))
    out = part == 3                        # outside the glass
    stuff = np.select([part[:, None] == 0, part[:, None] == 1,
                       part[:, None] == 2], [WOOD, CUP, CAT], SNOW)
    seat = (part == 0) & (p[:, 1] < .92)
    stuff[seat] = CLOTH
    roof = out & (n[:, 1] > .35) & (p[:, 1] > -.4)
    stuff[out & ~roof & (p[:, 1] > -.6)] = ROOF
    # inside: the lamp, with soft shadows, warm on everything
    to = LAMP - p
    dist = np.linalg.norm(to, axis=-1)
    lamp = np.clip((n * to).sum(-1) / dist, 0, 1) / (.2 + dist ** 2)
    lamp = lamp * shadow(world, p, n, to, 12, 3) * ~out
    ao = occlusion(world, p, n, .3)
    # outside: the moon on the snow, the houses' lit windows
    moon = np.clip(n @ UP, 0, 1) * out
    x = p[:, 0] + SPEED * t
    side = np.abs(np.abs(x - 5 * np.floor(x / 5) - 2.5) - .7) < .28
    floor_ = (p[:, 1] + 1) % 1.1
    lit = side & (floor_ > .45) & (floor_ < .9)
    pane = out & ~roof & (p[:, 1] > -.5) & lit
    rgb = stuff * (WARM * (1.6 * lamp + .05 * ao)[:, None]
                   + MOON * (1.6 * moon)[:, None])
    rgb[pane] = WARM * (1 + .6 * kick)
    fog = np.exp(-np.maximum(far[on] - 3, 0) / 30)[:, None]
    rgb = np.where(out[:, None], rgb * fog, rgb)
    img = scatter(on, rgb, far.shape)
    # the sky: the moon, low and big; snow streaking past
    sky = ~on
    halo = np.clip(rays @ unit((.5, .32, 1)), 0, 1)
    glow = halo ** 3000 * 3 + halo ** 300 * .3
    img[sky] += MOON * glow[sky][:, None]
    sx = rays[..., 0] / rays[..., 2] * 30 + 2.5 * SPEED * t
    sy = rays[..., 1] / rays[..., 2] * 30 + 3 * t
    flake = (np.sin(sx * .9) * np.sin(sy * 1.7 + sx * .1)) > .985
    snow = flake & (sky | (scatter(on, out, far.shape) > 0))
    img[snow] += .5 * SNOW
    # steam off the tea: a few soft puffs drifting up and back
    for k in range(7):
        u = (t * .35 + k / 7) % 1
        sway = .06 * np.sin(6 * u + k)
        at = np.float32([.72 + sway, 1.32 + .5 * u, 1.7])
        near = rays @ unit(at - eye)
        puff = np.clip(near - .9992, 0, 1) / 8e-4
        img += CUP * (.35 * (1 - u) * puff)[..., None]
    return letters(img, far, scatter(on, n, far.shape))
