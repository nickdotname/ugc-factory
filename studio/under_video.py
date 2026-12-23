#!/usr/bin/env python3
"""earth.data.live, style `under` (2026-12-22): look at a place from above, then go underneath. Every earthquake since 2000 hangs where
it happened, at its true depth, and a scan goes down through them on the beat until the sinking plate shows as one long sheet.

    python studio/under_video.py SONG_DIR SEED OUT.mp4 [--steps 0,2,4,6 | --frames a,b]    (CQ_WINDOW="t0,t1")

USGS ComCat, magnitude 4.5 and up, 2000-2025; NOAA ETOPO 2022 for the ground. Depth and width are to the same scale, the relief on top
is drawn 8 times as tall and said so. Knobs: place (SUBJECT)."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earth3d as E
EXAG = 8; DEEP = 720.0
# name on screen, the line that says what the sheet is, camera bearings over the piece (the sheet is seen edge-on at the last ones)
PLACES = {'tonga': ('Tonga', 'that is the Pacific floor, sinking', (150, 205, 190, 172)), 'japan_deep': ('Japan', 'that is the Pacific floor, sinking', (150, 200, 196, 178)),
          'andes': ('the Andes', 'the Pacific floor, sinking under it', (150, 205, 192, 176)), 'banda': ('Indonesia', 'the Indian Ocean floor, sinking', (240, 285, 276, 262))}
LAND = [(-9000, '#0a1230'), (-4000, '#12305e'), (-1500, '#1b5a86'), (-150, '#3aa0b0'), (-1, '#7fd0c8'), (0, '#56713f'), (600, '#8a8a52'), (1800, '#a8835a'), (3500, '#8d7468'), (5500, '#f0eeec')]
RAMP = [[0, '#ffe27a'], [.12, '#ff9a3c'], [.3, '#ff4d6a'], [.55, '#b14dff'], [.8, '#4d7dff'], [1, '#4de8ff']]


def plan(song_dir, seed, t0, work):
    import numpy as np, knobs as K, random
    r = random.Random(seed * 7919 + 71); name = K.pick('place', list(PLACES), r); say, why, az = PLACES[name]; f = E.load('facts')[name]; z = E.heights(name); q = np.array(E.load(name + '_quakes')['q'], float); km = E.SIDE / f['half']; up = km / 1000 * EXAG; clock = E.Clock(song_dir, t0, 8, least=1.95)
    sun, amb = E.bake(z, 2 * f['half'] / z.shape[0], EXAG * 1.6, alt=30); g = os.path.join(work, 'ground.jpg'); E.write_rgb(g, E.shade(E.ramp(z, LAND), sun, amb, key=1.05, fill=.5)); b = os.path.join(work, 'grid.bin'); h = E.grid(b, z); n = h.shape[0]
    e = [(i, 0) for i in range(n - 1)] + [(n - 1, i) for i in range(n - 1)] + [(n - 1 - i, n - 1) for i in range(n - 1)] + [(0, n - 1 - i) for i in range(n - 1)]; at = lambda i: round((i / (n - 1) * 2 - 1) * E.SIDE, 3); ring = [[at(i), at(j), round(float(h[j, i]) * up, 4)] for i, j in e[::3]]
    q = q[(np.abs(q[:, 0]) < f['half']) & (np.abs(q[:, 1]) < f['half'])]; d = q[:, 2] / DEEP; size = .055 + .075 * np.clip(q[:, 3] - 4.5, 0, 4) ** 1.25; p = os.path.join(work, 'quakes.bin'); np.stack([q[:, 0] * km, -q[:, 2] * km - .25, -q[:, 1] * km, size, d, q[:, 3]], 1).astype('<f4').tofile(p)
    box = DEEP * km; mid = -box * .60; a0, a1, a2, a3 = az; deepest = int(q[:, 2].max()); below = int((q[:, 2] > 300).sum())
    spec = dict(clock.spec(seed), mode='under', globe=False, bg='#04060e', side=E.SIDE, grid=E.GRID, up=up, low=-.22, rings=[ring], ramp=RAMP, deep=box + .25, deepkm=DEEP, levels=[-(v * km + .25) for v in (100, 300, 500, 700)], scan=[[2.1, 0], [5.6, .985]], title='what is under ' + say, under='#1a1420',
                cam=[[0, a0, 46, 40, 0, 0, 0, 30], [1.15, a0 + 10, 40, 38, 0, -.5, 0, 30], [2.1, a0 + 24, 3, 40, 0, mid * .7, 0, 30], [4, a1, -4, 41, 0, mid, 0, 30], [5.7, a2, 1, 41, 0, mid, 0, 30], [8, a3, 6, 38, 0, mid, 0, 30]],
                says=[[0, 1.15, 'this is it from above'], [1.15, 2.1, 'now go underneath'], [2.1, 5.6, 'every dot is an earthquake'], [5.6, 6.9, why], [6.9, 8.01, '%s of them were more than 300 km down' % format(below, ',')]], names=[dict(t='%d km' % v, p=[E.SIDE if math.sin(math.radians(a1)) < 0 else -E.SIDE, -(v * km + .25), E.SIDE * -1], a=2.3 + .5 * i, b=8.2, size=30, c='#9fb4e8') for i, v in enumerate((100, 300, 500, 700))],
                src='USGS, magnitude 4.5+, 2000 to 2025, true depth. Relief: NOAA ETOPO 2022, x%d' % EXAG, bigs=[[5.6, 8.01, '%s quakes' % format(len(q), ','), '#ffe27a']])
    return spec, {'ground.jpg': g, 'grid.bin': b, 'quakes.bin': p}, clock, dict(place=name, quakes=len(q), deepest=deepest)


if __name__ == '__main__': E.cli(plan)
