"""The front seat of a roller coaster at dusk: a click a beat up the hill, then the drop on the bar line. Our own picture,
painted by the code below (studio/coverviz/scenery.py). The panel shows the code under the rule. (2026-12-23)"""
FILE = 'coaster.py'
TITLE, ARTIST, YEAR = 'Front Seat', '', ''
PALETTE = dict(accent=(255, 80, 110), hud=(255, 226, 214))
CELL = (9, 16); GRID = (60, 120)
# ---
# the front seat: up slowly, over the top on the bar line, down
import numpy as np
from scenery import sheet, fog, blend, ease, over, light, poly, line
from scenery import dots, rgb
from shade import letters

RAIL, TIE = rgb(1.5, .10, .16), rgb(.62, .55, .72)
LOW, HIGH = rgb(1.5, .50, .12), rgb(.07, .05, .30)


def setup(s):
    global S, X, Y, go, where, town, track
    S = s
    X, Y = sheet(s)
    r = np.random.default_rng(s.seed)
    town = r.random((700, 5))
    # the drop: on the bar line nearest a fifth of the way in
    go = np.round((s.beat[0] + .21 * (s.beat[-1] - s.beat[0])) / 4) * 4
    # the track, metre by metre: a hill, the drop, then humps
    z = np.arange(0, 900.)
    crest = 60.
    y = np.where(z < crest, 34 - 34 * np.cos(np.clip(z / crest, 0, 1)
                                             * np.pi / 2) ** 1.4, 0)
    u = np.clip((z - crest) / 46, 0, 1)
    y = np.where(z >= crest, 34 - 31 * ease(u), y)
    v = np.maximum(z - crest - 46, 0)
    y = y + 15 * np.sin(v / 19) ** 2 * (v > 0) * np.exp(-v / 260)
    x = 13 * np.sin(v / 31) * (1 - np.exp(-v / 30))
    track = np.stack([x, y, z], -1)
    # how far along at each frame: chained up, then let go
    s.spb = s.n / s.fps / (s.beat[-1] - s.beat[0])
    b = s.beat
    slow = crest - 1 - (go - b) * 2.0
    fall = np.maximum(b - go, 0) * S.spb
    fast = crest - 1 + 4 * fall + 9.5 * np.minimum(fall, 2.2) ** 1.7
    fast = fast + 34 * np.maximum(fall - 2.2, 0)
    where = np.clip(np.where(b < go, slow, fast), 2, 780)


def on(z):
    k = np.interp(z, np.arange(900), np.arange(900))
    return np.stack([np.interp(k, np.arange(900), track[:, j])
                     for j in range(3)], -1)


def eye(i):
    # sit 1.5 m over the rails, look where the track goes, lean in
    z = where[i]
    at, ahead, more = on(z), on(z + 7), on(z + 16)
    f = ahead - at
    f = f / np.linalg.norm(f)
    bank = np.clip((more[0] - 2 * ahead[0] + at[0]) * .10, -.5, .5)
    r = np.cross((np.sin(bank), np.cos(bank), 0), f)
    r = r / np.linalg.norm(r)
    up = np.cross(f, r)
    return at + 1.7 * up, r, up, f


def see(p, cam):
    e, r, up, f = cam
    q = np.atleast_2d(p) - e
    d = np.maximum(q @ f, .05)
    return np.stack([q @ r / d, q @ up / d - .12], -1) * 1.05, q @ f


def draw(i):
    t, b, kick = i / S.fps, S.beat[i], S.pulse[i]
    cam = eye(i)
    e, r, up, f = cam
    # the sky and the ground by where each ray points
    ray = f + (X / 1.05)[..., None] * r + \
               (Y / 1.05 + .12)[..., None] * up
    ray = ray / np.linalg.norm(ray, axis=-1, keepdims=True)
    h = ray[..., 1]
    img = blend(LOW, rgb(.62, .10, .30), h * 3.2)
    img = blend(img, HIGH, h * 1.9 - .22)
    turn = np.arctan2(ray[..., 0], ray[..., 2])
    c = fog(turn * 4 + .02 * t, h * 13, 5)
    over(img, rgb(1.5, .42, .25), (c - .53) * 3 * (h > 0))
    sun = np.hypot(turn - .18, h - .055)
    light(img, rgb(1.6, 1.1, .5), (sun < .10)
          * 1. + .012 / (sun**2 + .02))
    far = np.maximum(e[1] + 1, 1) / np.maximum(-h, .004)
    gx, gz = e[0] + ray[..., 0] * far, e[2] + ray[..., 2] * far
    park = fog(gx * .06, gz * .06, 3)
    soil = blend(rgb(.02, .012, .05), rgb(.03, .09, .07), park)
    path = np.minimum(np.abs(gx % 26 - 13), np.abs(gz % 34 - 17)) < 1.3
    soil[path & (far < 160)] = rgb(.30, .16, .10)
    soil = blend(soil, LOW * .55, far / 420)
    over(img, soil, -h * 300)
    # the lights of the fair, a wheel, all under and beside us
    p = town[:, :3] * (170, 5, 860) - (85, 0, 0)
    q, d = see(p, cam)
    k = (d > 4) & (d < 260)
    hue = np.float32([(2, 1, .3), (2, .2, .4), (.3, 1.3, 1.6),
                      (1.8, 1.6, 1.2)])[(town[:, 3] * 4).astype(int)]
    near = np.clip(1.25 - d / 260, .2, 1)[:, None]
    for size, m in ((1, k & (d > 60)), (2, k & (d <= 60))):
        dots(img, q[m, 0], q[m, 1], (hue * near)[m], size)
    wheel(img, cam, t)
    rails(img, cam, where[i], kick)
    # the wind once it drops, and the nose of the car
    since = (b - go) * S.spb
    if since > 0:
        a, r = town[:90, 3] * 6.3, (town[:90, 4] + 1.9 * t) % 1
        r, q = .25 + 1.1 * r * r, np.float32((1, .9)) * min(1, since)
        for k in np.where(r > .5)[0][::2]:
            p = np.float32((np.cos(a[k]), np.sin(a[k])))
            over(img, rgb(1.3, .9, .8), .35 * q[0] * line(
                [p * r[k], p * (r[k] + .10)], 1))
    nose = [(-.60, -.95), (-.46, -.74), (-.2, -.68),
             (.2, -.68), (.46, -.74), (.60, -.95)]
    over(img, blend(rgb(.02, .16, .26), rgb(.08, .55, .70),
                    (Y + .92) * 3.6), poly(nose))
    over(img, rgb(1.5, 1.2, .4), line(nose[1:5], 3))
    return letters(img)


def wheel(img, cam, t):
    hub = np.float32((-46, 24, where[-1] * .55 + 60))
    a = np.arange(16) * np.pi / 8 + .25 * t
    rim = hub + np.stack([20 * np.cos(a), 20 * np.sin(a), 0 * a], -1)
    q, d = see(np.vstack([rim, hub[None]]), cam)
    if d.min() < 6:
        return
    for j in range(16):
        over(img, rgb(.5, .16, .36), line([q[16], q[j]], 1))
        over(img, rgb(1.4, .4, .7), line([q[j], q[(j + 1) % 16]], 2))
    dots(img, q[:, 0], q[:, 1], rgb(2, 1.6, .8), 3)


def rails(img, cam, z0, kick):
    # far to near: a tie every metre and a half, posts, two rails
    z = np.arange(np.ceil(z0 / 1.5) * 1.5 + 75, z0 + .4, -1.5)
    mid = on(z)
    left, right = mid - (.75, 0, 0), mid + (.75, 0, 0)
    (l, d), (r, _), (c, _) = (see(p, cam) for p in (left, right, mid))
    low = see(mid - (0, 1.0, 0), cam)[0]
    for k in range(1, len(z)):
        if d[k] < .3:
            continue
        w = np.clip(16 / d[k], 1, 15)
        fade = np.clip(1.2 - d[k] / 80, .25, 1)
        if int(round(z[k] / 1.5)) % 8 == 0:
            foot = see(mid[k] * (1, 0, 1), cam)[0][0]
            over(img, TIE * .28 * fade, line([low[k], foot], w * .8))
        over(img, TIE * fade * .8, line([l[k], r[k]], w * .55))
        for side in (l, r):
            over(img, RAIL * fade * (1 + .5 * kick),
                 line([side[k - 1], side[k]], w))
        over(img, RAIL * .35 * fade,
             line([low[k - 1], low[k]], w * 1.2))
