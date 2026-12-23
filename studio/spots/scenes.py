"""The places of sonic.dancer's `spots`: for each, the flight (keys over the video's length), the words, the light, and the
room as the ear meets it (walls, doors, floors and what they are made of, loudspeakers), in the same metres as the set in
studio/animkit/skills/spots/<place>.js. x right, y up, the camera looks along -z at yaw 0; yaw turns left, in degrees."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

# share of energy a surface swallows / lets through, octave bands 63 125 250 500 1k 2k 4k 8k Hz. Absorption: the usual textbook
# tables (hard tile, plaster, boards, plush over plaster, an audience standing); 63 Hz follows 125. Transmission from the
# sound reduction index in dB (mass law shaped): what is left is 10^(-R/10).
AB = dict(tile=[.01, .01, .01, .01, .01, .02, .02, .03], plaster=[.20, .14, .10, .06, .05, .04, .04, .05], boards=[.20, .15, .11, .10, .07, .06, .07, .08], plush=[.22, .22, .35, .55, .72, .70, .65, .65], crowd=[.28, .28, .34, .55, .80, .92, .90, .88],
          concrete=[.01, .01, .01, .02, .02, .02, .03, .04], wood=[.34, .30, .22, .17, .09, .10, .11, .12], carpet=[.02, .02, .06, .14, .37, .60, .65, .65], bed=[.18, .22, .40, .60, .70, .75, .75, .75], air=[1] * 8, glass=[.30, .30, .20, .12, .08, .05, .04, .04])
R_ = dict(door=[9, 13, 17, 23, 32, 36, 38, 40], slab=[26, 32, 37, 45, 52, 58, 62, 64], floor=[5, 7, 9, 11, 14, 17, 19, 21], thin=[14, 18, 25, 33, 40, 44, 42, 46], brick=[32, 36, 40, 45, 52, 58, 60, 60])
TL = lambda k: (10 ** (-np.array(R_[k]) / 10)).tolist() if k else [0.] * 8


def rect(o, u, v, ab, tl=None, sc=.3): return dict(o=o, u=u, v=v, ab=AB[ab] if isinstance(ab, str) else ab, tr=TL(tl), sc=sc)


def room(x0, y0, z0, x1, y1, z1, floor='boards', ceil='plaster', wall='plaster', skip='', tl=None, sc=.3):
    """A box seen from inside; skip: sides left out (x0 x1 y0 y1 z0 z1)."""
    X, Y, Z = x1 - x0, y1 - y0, z1 - z0; r = []; T = tl or {}
    for k, o, u, v, m in (('y0', (x0, y0, z0), (X, 0, 0), (0, 0, Z), floor), ('y1', (x0, y1, z0), (X, 0, 0), (0, 0, Z), ceil), ('x0', (x0, y0, z0), (0, Y, 0), (0, 0, Z), wall), ('x1', (x1, y0, z0), (0, Y, 0), (0, 0, Z), wall), ('z0', (x0, y0, z0), (X, 0, 0), (0, Y, 0), wall), ('z1', (x0, y0, z1), (X, 0, 0), (0, Y, 0), wall)):
        if k not in skip.split(): r.append(rect(o, u, v, m, T.get(k), sc))
    return r


def flight(keys, dur, fps=30, soft=.10):
    """Keys (u, x, y, z, yaw, pitch, fov, roll) to one row a frame: x y z, a point looked at, fov, roll. Smooth: no corner anywhere."""
    K = np.array(keys, float); n = int(round(dur * fps)); t = np.linspace(-.5, 1.5, 2 * n + 1); u = np.clip(t, 0, 1); q = PchipInterpolator(K[:, 0], K[:, 1:], axis=0)(u); q = gaussian_filter1d(q, soft * fps, axis=0, mode='nearest')
    q = q[n // 2:n // 2 + n + 1]; w = np.linspace(0, 1, len(q)); e = np.clip((w - .97) / .03, 0, 1)[:, None]; e = e * e * (3 - 2 * e); first = q[0].copy(); first[3] += 360 * round((q[-1, 3] - q[0, 3]) / 360); q = q * (1 - e) + first * e            # the last frame is the first
    ya, pi = np.radians(q[:, 3]), np.radians(q[:, 4]); d = np.stack([-np.sin(ya) * np.cos(pi), np.sin(pi), -np.cos(ya) * np.cos(pi)], 1)
    return np.concatenate([q[:, :3], q[:, :3] + d, q[:, 5:7] * [1, np.pi / 180]], 1)


# ------------------------------------------------------------------------------------------------ the line for the toilet
def queue_rooms(door):
    """door 0 shut .. 1 open. The lobby, the wall between, the hall, the stage house."""
    w = dict(z0=None); r = room(-2, 0, 24, 2, 3, 37, floor='tile', wall='tile', skip='z0', sc=.12)
    r += room(-11, 0, -2, 11, 13, 23.6, floor='crowd', ceil='plaster', wall='plush', skip='z0 z1', sc=.5) + room(-10.6, 1.4, -13.2, 10.6, 12, -2.7, floor='boards', ceil='plush', wall='plush', skip='z1', sc=.4)
    for s in (-1, 1): r += [rect((s * 11, 0, -2.4), (-s * 3.2, 0, 0), (0, 13, 0), 'wood'), rect((s * 1.15, 0, 23.8), (s * 9.85, 0, 0), (0, 13, 0), 'plush', 'brick'), rect((s * 11, 4.4, 1.2), (-s * 2.5, 0, 0), (0, 0, 22.4), 'crowd', None, .7), rect((s * 11, 8.3, 1.2), (-s * 1.9, 0, 0), (0, 0, 22.4), 'crowd', None, .7)]
    r += [rect((-7.8, 10.6, -2.4), (15.6, 0, 0), (0, 2.4, 0), 'wood'), rect((-1.15, 2.45, 23.8), (2.3, 0, 0), (0, 10.5, 0), 'plush', 'brick'), rect((-8.5, 4.5, 18.8), (17, 0, 0), (0, 0, 4.8), 'crowd', None, .7), rect((-9.5, 0, -1.2), (19, 0, 0), (0, 1.4, 0), 'wood')]
    a = 1.92 * door                                                    # the two leaves on their hinges
    for s in (-1, 1): r.append(rect((s * 1.151, 0, 23.80), (-s * 1.1505 * np.cos(a), 0, -1.1505 * np.sin(a)), (0, 2.452, 0), 'wood', 'door', .1))
    return r


QUEUE = dict(
    js='queue.js', groups=8, doorz=23.75, doorg=[2, 3, 4, 5, 6, 7], fogk=.030, fogz=23.6, lampgain=[6.5, 0, 2.6, 3.6, 3, 6, 0, 0], bloom=.085, people=760, near=5.5,
    palette=dict(stage='#ff2a3f', stage2='#ff5a1f', inner='#ffc46b', outer='#ff3a6a', beam='#7fd8ff'),
    shine=[dict(g=0, p=[0, 2.86, z], r=.28) for z in (26.6, 30.4, 34.2)] + [dict(g=1, p=[-1.6, 2.46, 33], r=.22), dict(g=2, p=[0, 5, -12.4], r=2.2), dict(g=3, p=[0, 8, 8], r=2.6)] + [dict(g=4, p=[s * 8.7, 5.0, z], r=.16) for s in (-1, 1) for z in (8.6, 16)],
    spots=[('1', 'The toilet queue', 'all bass, no words', 'the toilet queue'), ('2', 'Under the lights', 'there are the words', 'under the lights'), ('3', 'Behind the drums', 'now it hits your chest', 'behind the drums')],
    at=[0, .262, .60, .845], drop=.262,                               # when each spot's words come up, and the question
    keys=[(0, .92, 1.62, 35.0, 15, -4, 62, 0), (.10, .86, 1.60, 33.0, 15, -4, 61, 0), (.19, .60, 1.58, 29.4, 8, -2, 60, 0), (.245, .10, 1.60, 25.6, 0, 0, 62, 0), (.285, 0, 1.72, 22.2, 0, 5, 66, 0), (.34, 0, 2.35, 17.6, 0, 17, 68, 0),
          (.42, -.5, 2.55, 13.4, -4, 24, 70, 0), (.50, -2.2, 2.75, 8.2, -3, 14, 68, 2), (.565, -4.9, 2.35, 3.6, 0, 0, 66, 3), (.615, -5.3, 3.0, .6, -26, -5, 66, 0), (.665, -4.3, 3.7, -4.2, -44, -12, 66, -2), (.715, -3.6, 3.75, -8.4, -92, -17, 68, -2), (.765, -1.5, 3.62, -11.5, -152, -19, 72, 0), (.80, 0, 3.66, -11.95, -180, -24, 72, 0),
          (.845, .05, 3.74, -11.9, -181, -23, 72, 0), (.880, .3, 5.0, -5.0, -183, -8, 74, 0), (.910, .5, 5.0, 5.5, -208, -5, 76, -4), (.938, .2, 3.0, 16.0, -292, -2, 75, -3), (.960, .05, 1.72, 24.2, -350, 0, 66, 0), (.982, .55, 1.64, 31.5, -347, -3, 63, 0), (1, .92, 1.62, 35.0, -345, -4, 62, 0)],
    door=[(0, 0), (.232, 0), (.272, 1), (.952, 1), (.976, 0), (1, 0)], rooms=queue_rooms,
    expo=[(0, 1.0), (.23, 1.0), (.27, 1.25), (.50, 1.05), (.60, 1.55), (.75, 1.4), (.80, .84), (.90, 1.0), (.94, 1.3), (.965, 1.0), (1, 1.0)])


# ------------------------------------------------------------------------------------------------ what plays, and from where
# name, what it plays, where, aimed at, directivity by band (0 every way, 1 a cardioid, more = narrower), level against the main loudspeakers (dB at 1 m)
PA = [.4, .7, 1.4, 2.6, 4.5, 6.5, 8., 9.]; WIDE = [.3, .5, .8, 1, 1.3, 1.6, 2, 2]; ALL = [0.] * 8
QUEUE['sources'] = [('left', 'L', (-9, 7.4, -.6), (.12, -.28, 1), PA, 0), ('right', 'R', (9, 7.4, -.6), (-.12, -.28, 1), PA, 0), ('subs a', 'sub', (-6.8, .6, 0), (0, 0, 1), ALL, 0), ('subs b', 'sub', (6.8, .6, 0), (0, 0, 1), ALL, 0),
                    ('kit', 'drums', (0, 2.45, -8.7), (0, 0, 1), ALL, -5), ('wedges', 'mono', (0, 1.6, -2.4), (0, .2, -1), PA, -5), ('fill a', 'mono', (-4.2, 1.6, -1.1), (0, .1, 1), WIDE, -10), ('fill b', 'mono', (4.2, 1.6, -1.1), (0, .1, 1), WIDE, -10), ('crowd a', 'crowd0', (-4, 1.7, 6), (0, 0, -1), ALL, -25), ('crowd b', 'crowd1', (4, 1.7, 11), (0, 0, -1), ALL, -25)]

# ------------------------------------------------------------------------------------------------ the block of flats
FLOORS = [13.68, 10.26, 6.84, 3.42]


def flats_rooms(_):
    """Four flats and a brick basement on top of each other. The floors are thin (about half of what a real one stops, or a phone would play silence upstairs)."""
    r = []
    for k, y in enumerate(FLOORS): r += room(-2.9, y, 0, 2.9, y + 3, 4.4, floor=['bed', 'carpet', 'tile', 'tile'][k], wall=['plaster', 'plaster', 'tile', 'plaster'][k], skip='y0 y1', tl=dict(z1='brick'), sc=.4) + [rect((-2.9, y + .001, 0), (5.8, 0, 0), (0, 0, 4.4), ['bed', 'carpet', 'tile', 'tile'][k], 'floor', .4), rect((-2.9, y + 3, 0), (5.8, 0, 0), (0, 0, 4.4), 'plaster')] 
    for q in r:
        if q['o'][1] in [y + 3 for y in FLOORS]: q['tr'] = [1 - a for a in q['ab']]             # the ceiling and the floor above it count once, in the floor
    return r + room(-2.9, -1.2, -5, 2.9, 3.0, 4.4, floor='crowd', ceil='wood', wall='concrete', sc=.35, skip='y1') + [rect((-2.9, 3.0, -5), (5.8, 0, 0), (0, 0, 9.4), 'wood', 'floor', .5)]


FLATS = dict(
    js='flats.js', groups=7, fogk=.006, fogz=1e3, lampgain=[.8, 1.1, 1.0, 1.1, 2.4, 0, .8], bloom=.075, until=[.15, None, None], note='sound simulated from this building\u2019s walls and floors', people=90, near=30, sky=0x060a18, block=5, kick='broom',
    palette=dict(a='#ff3f7a', b='#ff9a3a'), shine=[dict(g=0, p=[1.78, 14.6, .34], r=.15), dict(g=1, p=[.02, 11.8, .62], r=.2), dict(g=2, p=[.22, 8.56, .2], r=.09), dict(g=2, p=[1.42, 8.56, .2], r=.09), dict(g=3, p=[-1.35, 5.3, 2], r=.1), dict(g=5, p=[-2.7, 2.2, -4.7], r=.2), dict(g=5, p=[2.7, 2.2, -4.7], r=.2)],
    spots=[('1', 'The top floor', 'you can only feel it', 'on the top floor'), ('2', 'The first floor', 'you know this one', 'on the first floor'), ('3', 'The basement', 'so this is the party', 'in the basement')],
    at=[0, .395, .575, .835],
    keys=[(0, -.15, 15.20, 7.9, 0, -5, 56, 0), (.07, -.55, 15.05, 6.3, -4, -6, 56, 1), (.125, -.15, 14.75, 5.9, -10, -8, 56, 0), (.172, .25, 11.85, 8.0, 2, -3, 57, 0), (.225, .10, 11.80, 6.9, -3, -3, 57, -1), (.262, -.15, 11.75, 6.7, -2, -2, 57, 0), (.305, -.25, 8.45, 8.0, 0, -4, 57, 0), (.345, -.80, 8.30, 6.9, 7, -5, 57, 1), (.375, -.35, 8.25, 6.7, 2, -4, 57, 0), (.418, .05, 4.95, 8.0, 0, -4, 57, 0), (.48, -.15, 4.90, 6.6, -5, -4, 57, -1), (.540, .10, 4.75, 6.2, -7, -4, 57, 0), (.588, .05, 1.15, 8.1, 0, -10, 58, 0), (.625, 0, 1.05, 5.2, 0, -4, 63, 0), (.69, -1.1, 1.35, 2.0, -18, -2, 68, 4), (.745, .9, 1.45, .3, 14, -10, 68, -4), (.80, .25, 1.10, -1.2, 3, -13, 64, -1), (.838, 0, 1.0, -1.6, 0, -13, 62, 0),
          (.878, 0, 1.15, 3.6, 0, -4, 66, 0), (.908, 0, 1.6, 8.6, 0, 2, 62, 0), (.945, 0, 7.0, 9.4, 0, 3, 58, 0), (.980, -.12, 14.4, 9.0, 0, -3, 56, 0), (1, -.15, 15.20, 7.9, 0, -5, 56, 0)],
    rooms=flats_rooms, expo=[(0, 1.15), (.27, 1.15), (.31, 1.4), (.38, 1.4), (.42, 1.3), (.54, 1.25), (.60, 1.5), (.84, 1.6), (.90, 1.4), (.95, 1.3), (1, 1.15)], ear=(-1.15, 3.4), gone=(4.6, 1.5),
    sources=[('left', 'L', (-2.12, 1.1, -3.55), (.15, 0, 1), WIDE, 0), ('right', 'R', (2.12, 1.1, -3.55), (-.15, 0, 1), WIDE, 0), ('subs a', 'sub', (-2.12, -.7, -3.55), (0, 0, 1), ALL, 0), ('subs b', 'sub', (2.12, -.7, -3.55), (0, 0, 1), ALL, 0), ('crowd a', 'crowd0', (-1.3, .3, .6), (0, 0, 1), ALL, -27), ('crowd b', 'crowd1', (1.3, .3, -1), (0, 0, 1), ALL, -27)])

PLACES = dict(queue=QUEUE, flats=FLATS)
