#!/usr/bin/env python3
"""earth.data.live, style `rise` (2026-12-24, Dylan: "sea level rising instead of going lower"): `drain` the other way round. The sea climbs from today's
level to the most it could if every glacier and ice sheet on land melted, over New York, the Netherlands, Miami and Florida, Bangladesh, and New York again.

    python studio/rise_video.py SONG_DIR SEED OUT.mp4 [--steps 0,2,5 | --frames a,b]

It is a ceiling, not a forecast, and it never gives a date. The end point: USGS says approximately 70 m, NASA "more than 60 m", National Geographic 216 ft
(65.8 m) and "some scientists say it would take more than 5,000 years"; the counter stops at 65 m (213 ft) and says "about". The ground is the Copernicus
DEM (30 m near, 90 m far): roofs and trees count as ground, heights can be off by several metres, no sea wall or pump is counted. Water stands only where
it can reach from the open sea (scripts/build_journeys2.py, a flood fill). Heights are drawn EX times as tall. Knobs: film (SUBJECT)."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earth3d as E, journeys_video as J

DATA = os.path.join(E.HERE, 'data', 'rise'); STEPS = 8; HIT = 7; TOP = 65; HALF = (32, 300)
#        place, from step, to step, square looked at (0 near, 1 far), camera keys: step, look-at east and north (km), distance, bearing of the camera, height angle
PLACES = [('newyork', 0, .92, [(0, -1, 3, 25, 196, 27), (.95, -1, 5, 20, 204, 25)]),
          ('holland', .92, 2.25, [(.85, -12, 4, 36, 246, 30), (2.3, -2, 6, 26, 232, 26)]),
          ('miami', 2.25, 3.5, [(2.2, 11, -2, 30, 128, 27), (3.6, 7, 3, 24, 112, 26)]),
          ('bangladesh', 3.5, 4.7, [(3.4, 10, -30, 430, 186, 50), (4.8, 10, 10, 340, 172, 46)]),
          ('miami', 4.7, 5.85, [(4.6, -90, 95, 470, 176, 66), (5.95, -100, 122, 500, 182, 72)]),
          ('newyork', 5.85, 8.2, [(5.8, 2, 10, 60, 176, 34), (6.7, -1, 4, 30, 188, 26), (8, -1, 3, 25, 196, 27)])]
LEVEL = [(0, 0), (.9, .3), (2.25, 2.4), (3.5, 6.3), (4.7, 18), (5.85, 34), (7, TOP), (8, TOP)]
SAYS = [[1.0, 2.2, 'the Netherlands'], [2.35, 3.45, 'Miami'], [3.6, 4.65, 'Bangladesh'], [4.8, 5.8, 'Florida'], [5.95, 6.95, 'New York again'], [7.0, 9, 'as high as it can go.<br>that takes thousands of years']]


def ground(name, work, files):
    """Two squares of a place: the picture in a low sun, and height with the level at which the sea gets there."""
    import cv2, numpy as np
    out = []
    for j, half in enumerate(HALF):
        p = lambda s: os.path.join(DATA, '%s_%d%s' % (name, j, s)); z = cv2.imread(p('.jp2'), cv2.IMREAD_UNCHANGED)
        if z is None: print('not rendered: no ground for', name); raise SystemExit(3)
        z = z.astype(np.float32) / 10 - 100; r = cv2.medianBlur(cv2.imread(p('_reach.jp2'), cv2.IMREAD_UNCHANGED), 3).astype(np.float32) / 100; r = np.where(r < (.9 if name == 'newyork' else .06), 0, r); z = np.where(r <= 0, -8, z); im = cv2.imread(p('.webp'))[..., ::-1].astype(np.float32) / 255; n = im.shape[0]
        sun, amb = E.bake(np.maximum(z, 0), 2 * half / z.shape[0], 5 if j == 0 else 9, az=300, alt=32, sky=8); sun, amb = (cv2.resize(q.astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC) for q in (sun, amb)); a = im ** 2.2; g = (a @ np.float32([.3, .59, .11]))[..., None]; a = np.clip(g + (a - g) * 1.25, 0, 1); a = .72 * (1 - np.exp(-a * 3.4)) + .008
        if name == 'bangladesh': a = np.clip((a - .035) * 1.35, .004, 1) * np.float32([.92, 1.04, .84])      # its mosaic is hazy
        c = a * (np.clip(sun, 0, 1.5)[..., None] * np.float32([1.22, 1.0, .76]) + np.clip(amb, 0, 1)[..., None] * np.float32([.24, .34, .52])); f = '%s_%d' % (name, j); files[f + '.jpg'] = os.path.join(work, f + '.jpg'); E.write_rgb(files[f + '.jpg'], np.clip(c, 0, 1) ** (1 / 2.2), 92)
        if j: z = cv2.resize(z, (800, 800), interpolation=cv2.INTER_AREA); r = cv2.resize(r, (800, 800), interpolation=cv2.INTER_AREA)
        np.stack([z, r], -1).astype('<f2').tofile(os.path.join(work, f + '.bin')); files[f + '.bin'] = os.path.join(work, f + '.bin'); out.append(z.shape[0])
    return out


def plan(song_dir, seed, t0, work):
    import knobs as K, random
    K.pick('film', ['rise'], random.Random(seed))                          # one film a style: the record says so, and the page leaves it alone for a week
    clock = E.Clock(song_dir, J.lift(song_dir, J.beats(song_dir, 1.9), STEPS, HIT), STEPS, least=1.9); files = {}; J.js(files, 'journey_rise.js'); size = {n: ground(n, work, files) for n in sorted({p[0] for p in PLACES})}
    spec = dict(clock.spec(seed), film='journey_rise.js', places=PLACES, size=size, half=HALF, level=LEVEL, says=SAYS, ex=[2.2, 9], title='if every bit of ice<br>on land melted',
                src='The most it could rise (USGS: about 70 m; NASA: over 60 m), not a forecast. No sea walls counted; heights include roofs and trees and can be metres off, drawn taller. Copernicus DEM, Sentinel-2 cloudless by EOX<br>' + clock.credit)
    T = lambda x: J.when(clock.st, x) / E.FPS; return spec, files, clock, dict(topic='rise', top=TOP, fx=[('deep', T(x), .8) for x in (.8, 2.2, 3.6, 4.4, 5.8)])


if __name__ == '__main__': J.main(plan)
