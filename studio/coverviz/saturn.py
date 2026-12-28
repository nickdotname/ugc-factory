"""Hero scene: a ringed planet turning in its own light and shadow, a moon going round it once every two bars. Our own
picture, drawn in 3D by the code below (studio/coverviz/space.py). The panel shows the code under the rule.

Built 2026-12-09 for what the 12-08 scenes were still short of (docs/brain/research/ascii.md): shading that goes
smoothly from day to night across a solid (a ramp of ten letters, with the band lines drawn over it as strokes), and a
thing that moves through the picture (the moon passes in front of the planet, behind it, and through its shadow).
"""
FILE = 'saturn.py'
TITLE, ARTIST, YEAR = 'Ringed planet', '', ''
PALETTE = dict(accent=(255, 180, 90), hud=(226, 214, 200))
CELL = (9, 16); GRID = (60, 120)
# ---
# a ringed planet: its moon goes round once every two bars
import numpy as np
from ink import blank, mix, paint, lit, ramp, noise
from space import camera, lines, ball, unit

SAND, RUST, ICE = (255, 200, 124), (222, 98, 58), (176, 208, 255)
WHITE, DUSK = (255, 250, 240), (52, 60, 130)
SUN = unit((-.72, .42, -.55))
LEAN = .24                        # how far the ring leans, radians
BIG, IN, OUT, AWAY = 2.0, 2.5, 3.95, 3.3
UP = np.array([np.sin(LEAN), np.cos(LEAN), 0], np.float32)
E1 = np.array([np.cos(LEAN), -np.sin(LEAN), 0], np.float32)
E2 = np.array([0, 0, 1], np.float32)
# the moon's own path, steeper than the ring
E3 = np.array([.92, .38, 0], np.float32)
E4 = np.array([-.1, .25, -.96], np.float32)


def setup(s):
    global S, eye, rays, stars
    S = s
    eye, rays = camera(s.R, s.C, (0, 4.6, -15), (-.35, .25, 0), 28)
    stars = np.random.default_rng(s.seed).random((s.R, s.C))


def shadow(p):
    # is the planet between this point and the sun?
    along = p @ SUN
    return (along < 0) & ((p * p).sum(-1) - along ** 2 < BIG ** 2)


def draw(i):
    t = i / S.fps
    kick = S.pulse[i]
    ch, col = blank(S.R, S.C)
    twinkle = stars > .986 - .004 * np.sin(5 * t + 80 * stars)
    star = np.where(stars > .996, '+', '.')
    paint(ch, col, twinkle, star, lit(ICE, stars ** 10))
    # the planet: day to night in ten letters, bands as strokes
    far, n = ball(eye, rays, (0, 0, 0), BIG)
    globe = np.isfinite(far)
    lat = np.arcsin(np.clip(n @ UP, -1, 1))
    lon = np.arctan2(n @ E2, n @ E1) + .30 * t
    wind = .5 * noise(lon / 6.3, lat, .2 * t, S.seed, 3)
    band, letter, _ = lines((lat + .22 * wind) * 6.5)
    day = np.clip(n @ SUN, 0, 1) ** .8
    rim = (1 - np.clip(-(n * rays).sum(-1), 0, 1)) ** 3
    coat = mix(SAND, RUST, .5 + .5 * np.sin(13 * lat + 4 * wind))
    storm = np.hypot(np.sin((lon - 1) / 2) * 2.4, (lat + .35) * 3)
    coat = mix(coat, WHITE, np.clip(1 - storm, 0, 1) * .8)
    tone = mix(DUSK, coat, np.clip(day * 3, 0, 1))
    tone = lit(tone, .35 + .65 * day)
    tone = mix(tone, ICE, rim * (.25 + .5 * kick))
    solid = ramp(.12 + .88 * day, '.:-=+*#%@@')
    stroke = (band > .8) & (day > .12)
    paint(ch, col, globe, np.where(stroke, letter, solid), tone)
    # the ring: circles on a leaning plane, dark where the
    # planet stands in the sun's way
    reach = -(eye @ UP) / (rays @ UP)
    p = eye + rays * reach[..., None]
    out = np.linalg.norm(p, axis=-1)
    ring = (reach > 0) & (out > IN) & (out < OUT) & (reach < far)
    grooves, letter, crowd = lines(out * 3.1)
    gap = np.abs(out - 3.34) < .11
    glint = 1 + .5 * np.sin(out * 7 - 5 * t) * kick
    light = (.6 + .4 * grooves) * glint * np.where(gap, .12, 1)
    light = np.where(shadow(p), .13, light)
    tone = lit(mix(ICE, WHITE, grooves * .7), np.clip(light, 0, 1))
    paint(ch, col, ring, np.where(crowd > .8, ':', letter), tone)
    # the moon, in front, behind, or eclipsed
    a = 2 * np.pi * (S.beat[i] - S.beat[0] + .4) / 8
    at = AWAY * (np.cos(a) * E3 + np.sin(a) * E4)
    hit, n = ball(eye, rays, at, .40)
    moon = (hit < far) & ~(ring & (reach < hit))
    day = np.clip(n @ SUN, 0, 1) * (0 if shadow(at) else 1)
    tone = lit(WHITE, .10 + .90 * day)
    paint(ch, col, moon, ramp(.2 + .8 * day, '.:=+*#@@'), tone)
    return ch, col
