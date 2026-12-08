"""Hero scene: a record turning on a deck, the light sliding over its grooves, the needle riding the bass. Our own
picture, drawn in 3D by the code below (studio/coverviz/space.py). The panel shows the code under the rule."""
FILE = 'side_a.py'
TITLE, ARTIST, YEAR = 'Side A', '', ''
PALETTE = dict(accent=(255, 122, 60), hud=(214, 204, 226))
CELL = (9, 16); GRID = (60, 120)
# ---
# side A: a record, 33 turns a minute, the light on its grooves
import numpy as np
from ink import blank, mix, paint, lit
from space import camera, lines, stroke

WAX, SHEEN, HOT = (124, 84, 255), (196, 164, 255), (255, 250, 240)
LABEL, CREAM, STEEL = (255, 112, 52), (250, 232, 196), (120, 130, 160)
PIVOT = np.array([3.5, .9, 2.6])          # the arm's hinge


def setup(s):
    global S, eye, rays, dust
    S = s
    eye, rays = camera(s.R, s.C, (0, 4.6, -4.4), (0, 0, .1), 62)
    dust = np.random.default_rng(s.seed).random((s.R, s.C))


def draw(i):
    t = i / S.fps
    kick, bass = S.pulse[i], S.bass[i]
    spin = 2 * np.pi * t * 33.3 / 60
    ch, col = blank(S.R, S.C)
    far = -eye[1] / np.minimum(rays[..., 1], -1e-6)   # to the deck
    p = eye + rays * far[..., None]
    x, z = p[..., 0], p[..., 2]
    r = np.hypot(x, z)
    a = np.arctan2(z, x)
    on_wax = a + spin                       # as the record sees it
    # the platter's rim, with the strobe dots every deck has
    rim = (r > 3.04) & (r < 3.32)
    dots = np.floor(on_wax * 90 / np.pi) % 2 == 0
    steel = lit(STEEL, np.where(dots, 1, .45))
    paint(ch, col, rim, np.where(dots, '#', ':'), steel)
    # the grooves: one long spiral, wobbling where the bass was cut
    wobble = .05 * bass * np.sin(9 * on_wax) + .04 * np.sin(2 * on_wax)
    groove = 2.7 * r + on_wax / (2 * np.pi) + wobble
    ink, letter, crowd = lines(groove)
    ink = ink ** .5                         # fat strokes
    wax = (r > 1.02) & (r <= 3.04)
    # the light lies across the grooves, in two wedges that stay put
    lean = np.abs(np.sin(a - .9 + .25 * np.sin(.7 * t)))
    sheen = np.clip(1 - lean / .62, 0, 1) ** 1.3 * (.8 + .2 * kick)
    gap = np.abs(r - 1.9) > .06              # the gap between two songs
    tone = lit(mix(WAX, SHEEN, sheen), .3 + .7 * ink)
    white = np.clip(sheen - .45, 0, 1) * 1.8 * (.4 + .6 * ink)
    tone = mix(tone, HOT, white)
    tone = lit(tone, np.where(gap, 1, .35))
    paint(ch, col, wax, np.where(crowd > .75, ':', letter), tone)
    # the label, two colours so you can see it turn, and the spindle
    label = r <= 1.02
    half = np.sin(on_wax) > 0
    ring = np.abs(r - .8) < .05
    shade = .75 + .25 * np.sin(a - 2.2)
    paper = lit(mix(CREAM, LABEL, half), shade)
    paint(ch, col, label, np.where(half, '@', '%'), paper)
    paint(ch, col, label & ring, '=', WAX)
    paint(ch, col, r < .11, 'O', HOT)
    # the arm, and the needle bouncing a little on the kick
    tip = np.array([1.55, .03 + .05 * kick, 1.1])
    stroke(ch, col, PIVOT, tip + (0, .32, 0), STEEL, 2)
    stroke(ch, col, tip + (0, .32, 0), tip, HOT, 2)
    stroke(ch, col, PIVOT - (0, .9, 0), PIVOT + (0, .25, 0), STEEL, 3)
    # dust in the lamp light
    mote = (dust > .992) & ~wax & ~label & ~rim
    blink = .5 + .5 * np.sin(3 * t + 40 * dust)
    paint(ch, col, mote, '.', lit(SHEEN, blink))
    return ch, col
