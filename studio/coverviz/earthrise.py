"""Hero scene: Earthrise (1968, William Anders, Apollo 8; NASA, public domain), redrawn by hand-written code, not
converted from the photograph: the Earth, half in sunlight, coming up over the Moon's horizon while the craters below
slide past with the orbit. The panel shows everything below the `# ---` line.

Rebuilt 2026-12-16 (the old one was a flat disc over a flat grey band): now a real 3D Moon (craters as distance
functions, a low Sun raking across them so every rim throws a long shadow) and a lit globe with turning continents,
clouds and a thin blue rim of air, set in type by studio/coverviz/shade.py.
"""
FILE = 'earthrise.py'
TITLE, ARTIST, YEAR = 'Earthrise', 'William Anders, Apollo 8', '1968'
PALETTE = dict(accent=(60, 120, 210), hud=(180, 190, 205))
CELL = (9, 16); GRID = (60, 120)
# ---
# Earthrise (1968), Apollo 8: the Earth comes up over the Moon
import numpy as np
from sdf import camera, march, normal, shadow, scatter, unit
from shade import letters

SUN = unit((-1, .3, -.25))                # low, from the left
OCEAN, LAND = np.float32([.05, .2, .75]), np.float32([.5, .42, .25])
CLOUD, AIR = np.float32([1, 1, 1]), np.float32([.3, .55, 1])
DUST = np.float32([.34, .33, .32])        # the Moon's grey
EARTH, BIG = np.float32([-3, 0, 70]), 11.0


def setup(s):
    global S
    S = s


def craters(x, z):
    # one crater a 4 x 4 cell, its place and size from a hash
    cx, cz = np.floor(x / 4), np.floor(z / 4)
    h = np.sin(cx * 127.1 + cz * 311.7) * 43758.5
    h = h - np.floor(h)
    ox, oz = 4 * cx + 1 + 2 * h, 4 * cz + 3 - 2 * h
    r = .7 + 1.1 * h
    d = np.hypot(x - ox, z - oz) / r
    bowl = np.where(d < 1, (d * d - 1) * .55 * r, 0)
    rim = .22 * r * np.exp(-((d - 1) / .25) ** 2)
    return bowl + rim


def moon(p):
    x, z = p[:, 0], p[:, 2] + S.ride
    h = craters(x, z) + .5 * craters(x * 2.3 + 7, z * 2.3)
    h += .35 * np.sin(.21 * x) * np.sin(.17 * z)
    h -= .0016 * (p[:, 0] ** 2 + p[:, 2] ** 2)  # it curves away
    return (p[:, 1] - h) * .45


def draw(i):
    t = i / S.fps
    kick = S.pulse[i]
    u = i / max(1, S.n - 1)
    S.ride = 2.2 * t                          # the orbit carries us
    rise = EARTH + (0, 2 + 9 * u, 0)          # the Earth comes up
    eye, rays = camera(S.R, S.C, (0, 2.2, 0), (0, 1.6, 30), 54)
    far, p, on = march(moon, eye, rays, 90, 110)
    n = normal(moon, p)
    # the Sun rakes across: every rim throws a long shadow
    sun = np.clip(n @ SUN, 0, 1) * shadow(moon, p, n, SUN, 16, 30)
    fade = np.exp(-far[on] / 45)[:, None]
    fill = .06 + .06 * n[:, 1]               # earthshine
    rgb = DUST * (1.7 * sun + fill)[:, None] * fade
    img = scatter(on, rgb, far.shape)
    # the Earth: a lit globe behind the horizon
    oc = eye - rise
    b = rays @ oc
    q = b * b - oc @ oc + BIG * BIG
    hit = (q > 0) & ~on
    pt = eye + rays * (-b - np.sqrt(np.maximum(q, 0)))[..., None]
    g = unit(pt - rise)[hit]
    spin = .25 * t                            # it turns
    lon = np.arctan2(g[:, 0], g[:, 2]) + spin
    lat = g[:, 1]
    land = np.sin(3 * lon) * np.sin(4 * lat + 1)
    land += .5 * np.sin(7 * lon + 5 * lat)
    swirl = 2 * np.sin(4 * lon - .2 * t)
    cloud = np.sin(9 * lat + swirl) * np.sin(5 * lon)
    paint = np.where((land > .55)[:, None], LAND, OCEAN)
    paint = np.where((cloud > .45)[:, None], CLOUD, paint)
    day = np.clip(g @ SUN, 0, 1)
    rim = 1 - np.abs((g * rays[hit]).sum(-1))
    rgb = paint * (1.6 * day ** .8)[:, None]
    rgb += AIR * (rim ** 3 * 1.6 * day * (1 + kick))[:, None]
    img[hit] = rgb
    # a thin halo of air around the lit limb
    miss = np.sqrt(np.maximum(oc @ oc - b * b, 0)) - BIG
    halo = np.exp(-np.maximum(miss, 0) / .25) * ~hit * ~on
    side = np.clip(unit(eye + rays * -b[..., None] - rise) @ SUN, 0, 1)
    img += AIR * (halo * side * .9)[..., None]
    # stars, faint: the Sun is up
    sx, sy = rays[..., 0] * 917, rays[..., 1] * 733
    star = np.sin(sx) * np.sin(sy) > .9993
    img[star & ~on & ~hit] += .35
    return letters(img, far, scatter(on, n, far.shape))
