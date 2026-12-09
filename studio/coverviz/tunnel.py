"""Hero scene: riding the front of a subway train through a tunnel, a lamp going by on every beat. Our own picture,
drawn in 3D by the code below (studio/coverviz/space.py). The panel shows the code under the rule."""
FILE = 'tunnel.py'
TITLE, ARTIST, YEAR = 'Tunnel', '', ''
PALETTE = dict(accent=(255, 170, 70), hud=(200, 210, 230))
CELL = (9, 16); GRID = (60, 120)
# ---
# the tunnel from the front of the train: one lamp a beat
import numpy as np
from ink import blank, mix, paint, lit
from space import camera, lines, tube

DARK, STEEL, RAIL = (44, 70, 170), (110, 165, 255), (200, 222, 255)
LAMP, HOT, GREEN = (255, 168, 66), (255, 248, 230), (90, 255, 160)
WIDE, GAP = 2.3, 7.0                      # radius, metres between lamps


def setup(s):
    global S
    S = s


def bend(z):
    return 1.7 * np.sin(.07 * z) + .6 * np.sin(.19 * z + 1)


def draw(i):
    kick = S.pulse[i]
    here = GAP * S.beat[i]                  # how far the train has gone
    sway = bend(here + 6) - bend(here)
    at = (bend(here), 1.5, here)
    look = (bend(here) + sway, 1.45, here + 6)
    eye, rays = camera(S.R, S.C, at, look, 74)
    ch, col = blank(S.R, S.C)
    far = tube(eye, rays, bend, WIDE)
    p = eye + rays * far[..., None]
    x, y, z = p[..., 0] - bend(p[..., 2]), p[..., 1], p[..., 2]
    floor = y < .02
    around = np.arctan2(y - WIDE * .62, x)
    # ribs round the wall every 1.4 m, cables along it, sleepers below
    ribs, leta, crowd = lines(z / 1.4)
    cable, letb, _ = lines(around * 9 / np.pi)
    ties, letc, _ = lines(z / .7)
    wall = np.where(ribs > cable * .7, ribs, cable * .7)
    ink = np.where(floor, ties, wall) ** .6
    letter = np.where(ribs > cable * .7, leta, letb)
    letter = np.where(floor, letc, letter)
    # each lamp lights the wall around it; the dark takes the rest
    near = (np.floor(z / GAP) + .5) * GAP
    side, up = x + WIDE * .75, y - 2.6
    reach = np.sqrt((z - near) ** 2 + side ** 2 + up ** 2)
    glow = 1 / (1 + (reach / 2.1) ** 2)
    fog = np.exp(-far / 16)
    seen = (.45 + .55 * fog) * (.5 + .5 * ink)
    tone = lit(mix(DARK, STEEL, ink), seen)
    warm = np.clip(2.2 * glow, 0, 1) * (.3 + .7 * fog)
    tone = mix(tone, lit(LAMP, .35 + .65 * ink), warm)
    paint(ch, col, far < 59, np.where(crowd > .8, ':', letter), tone)
    paint(ch, col, glow > .955, '@', HOT)
    rail = floor & (np.abs(np.abs(x) - .72) < .06 + .004 * far)
    shine = .45 + .55 * fog + .5 * glow
    paint(ch, col, rail, '#', lit(RAIL, np.clip(shine, 0, 1)))
    # the signal far ahead, and the train's own headlight on the kick
    paint(ch, col, far >= 59, '*', mix(GREEN, HOT, kick))
    beam = np.clip(1.15 - far / (9 + 8 * kick), 0, 1) * floor
    lit_tie = (beam > .3) & (ties > .5)
    paint(ch, col, lit_tie, '=', mix(tone, HOT, beam * .7))
    return ch, col
