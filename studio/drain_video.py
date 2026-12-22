#!/usr/bin/env python3
"""earth.data.live, style `drain` (2026-12-21, Dylan: "higher quality 3D earth data live ones"): pull the plug. The whole Earth
in relief, the sea going down thousands of metres on the beat, the floor coming up out of it.

    python studio/drain_video.py SONG_DIR SEED OUT.mp4 [--steps 0,1,2 | --frames a,b]    (CQ_WINDOW="t0,t1")

The ground is NOAA's ETOPO 2022 (land and sea floor measured together), drawn 22 times as tall as it is and said so on
screen; the per cent of the planet that is dry at each level is counted from it (facts.json). Knobs: route (which side of
the Earth it follows down; SUBJECT)."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earth3d as E

EXAG = 22
# az = longitude + 90. step, lon, lat, distance, fov;  level: step, metres
ROUTES = {
    'pacific': dict(cam=[[0, 168, 18, 4.3, 30], [1.4, 178, 38, 3.5, 30], [2.4, 190, 52, 2.75, 30], [4, 196, 6, 3.7, 30], [5.4, 160, 14, 3.1, 30], [7, 142.4, 11.5, 2.2, 30], [8, 142.4, 11.5, 2.02, 30]],
                    names=[('BERING LAND BRIDGE', 65.5, 191, 1.9, 2.9), ('HAWAII, FROM THE BOTTOM', 21, 204, 3.6, 4.8), ('MARIANA TRENCH', 12.4, 143, 6.0, 8)]),
    'atlantic': dict(cam=[[0, -28, 14, 4.3, 30], [1.4, -8, 40, 3.4, 30], [2.4, 2, 54, 2.6, 30], [4, -32, 18, 3.6, 30], [5.4, -45, 22, 3.1, 30], [7, -66.5, 19.6, 2.25, 30], [8, -66.5, 19.6, 2.05, 30]],
                     names=[('BRITAIN IS NOT AN ISLAND', 54.5, 0.5, 1.9, 2.9), ('MID-ATLANTIC RIDGE', 30, -42, 3.4, 5.0), ('PUERTO RICO TRENCH', 19.7, -66.8, 6.0, 8)])}
LAND = [(0, '#5f7a45'), (250, '#7d8a50'), (900, '#a8925f'), (2000, '#96714e'), (3500, '#7f6557'), (5000, '#e8e6e4'), (8800, '#ffffff')]
BED = [(-11000, '#1d1029'), (-8000, '#3a1f45'), (-6000, '#5b3350'), (-4500, '#7d4c4c'), (-3200, '#a87350'), (-2000, '#cf9f63'), (-600, '#e3c88e'), (-130, '#ead9ac'), (0, '#d9cfa0')]


def plan(song_dir, seed, t0, work):
    import cv2, numpy as np, knobs as K, random
    r = random.Random(seed * 7919 + 47); route = K.pick('route', list(ROUTES), r); R = ROUTES[route]; f = E.load('facts')['world']; z = E.heights('world')
    clock = E.Clock(song_dir, t0, 8, least=1.9)
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: song = json.load(fh).get('title', '')      # the title on screen is the song's (Dylan, 2026-12-22)
    # the map: colour by height, lit from the north-west, darker down in the valleys
    h, w = z.shape; la = np.radians(90 - (np.arange(h) + .5) * 180 / h)[:, None]; zz = np.pad(z, ((0, 0), (60, 60)), mode='wrap'); light = np.zeros_like(zz)
    for sg, k, a in ((0, 26, .5), (3, 60, .35), (12, 160, .25)):
        b = cv2.GaussianBlur(zz, (0, 0), sg) if sg else zz; gx = cv2.Sobel(b, cv2.CV_32F, 1, 0, scale=.125) / np.maximum(.25, np.cos(la)); gy = cv2.Sobel(b, cv2.CV_32F, 0, 1, scale=.125); m = k / 5600.; nx, ny, nz = -gx * m, -gy * m, 1.; q = np.sqrt(nx * nx + ny * ny + 1); light += a * np.clip((nx * -.55 + ny * -.55 + .63) / q, 0, 1.4)
    hol = np.clip(1 + (zz - cv2.GaussianBlur(zz, (0, 0), 9)) / 2600., .55, 1.25); light = (light * hol)[:, 60:-60]
    col = np.where((z > 0)[..., None], E.ramp(z, LAND), E.ramp(z, BED)); lat = np.degrees(la); lon = ((np.arange(w) + .5) * 360 / w - 180)[None]
    ice = ((lat < -62) & (z > 0)) | ((lat > 60) & (lat < 84) & (lon > -58) & (lon < -18) & (z > 700)); col = np.where(cv2.GaussianBlur(ice.astype(np.float32), (0, 0), 1.2)[..., None] > .5, np.float32([.82, .88, .95]), col)
    sand = ((lat > 13) & (lat < 33) & (lon > -17) & (lon < 58) & (z > 0)) | ((lat > -31) & (lat < -19) & (lon > 115) & (lon < 146) & (z > 0)); s = cv2.GaussianBlur(sand.astype(np.float32), (0, 0), 22)[..., None] * (z > 0)[..., None]; col = col * (1 - .75 * s) + np.float32([.62, .40, .20]) * .75 * s
    p = os.path.join(work, 'ground.jpg'); E.write_rgb(p, np.clip(col * (light[..., None] * 1.55 + .05), 0, 1) ** (1 / 2.2)); q = os.path.join(work, 'elev.bin'); small = cv2.resize(z, (3600, 1800), interpolation=cv2.INTER_AREA); np.clip(np.round(small + E.OFF), 0, 65535).astype('<u2').tofile(q)
    lv, dry = f['levels'], f['dry']; D = lambda L: float(np.interp(-L, [-x for x in lv], dry)); up = EXAG / 6371007.
    def at(la_, lo_, m=1.02): a, o = math.radians(la_), math.radians(lo_); return [m * math.cos(a) * math.cos(o), m * math.sin(a), -m * math.cos(a) * math.sin(o)]
    level = [[0, 0], [.55, 0], [1.9, -125], [2.7, -125], [4, -2800], [4.6, -3000], [5.6, -5500], [6.2, -6200], [7.3, -9000], [8, -10800]] if route == 'pacific' else [[0, 0], [.55, 0], [1.9, -125], [2.7, -125], [4, -2800], [4.6, -3000], [5.6, -5200], [6.2, -6000], [7.3, -7600], [8, -8300]]
    def lev(x):                                                          # the sea at a step, eased the way terra.html eases it
        for (a, A), (b, B) in zip(level, level[1:]):
            if x <= b: u = (x - a) / (b - a); return A + (B - A) * u * u * u * (u * (6 * u - 15) + 10)
        return level[-1][1]
    says = [[0, .55, '%.0f%% of the Earth is dry' % D(0)], [.55, 1.75, 'the sea starts going down'], [1.75, 2.9, 'this deep, it is the last ice age']] + [[round(2.9 + .15 * k, 2), round(3.05 + .15 * k, 2), '%d%% of the planet is dry' % min(99, D(lev(2.97 + .15 * k)))] for k in range(23)] + [[6.35, 8.01, 'only the trenches are left']]
    spec = dict(clock.spec(seed), mode='drain', globe=True, bg='#03050b', ew=3600, eh=1800, up=up, line=.55, level=level, round=5 if False else 25, title=song, zero='sea level',
                cam=[[c[0], c[1] + 90, c[2], c[3], 0, 0, 0, c[4]] for c in R['cam']], says=says, names=[dict(t=n[0], p=at(n[1], n[2]), a=n[3], b=n[4], size=40, c='#fff3c4') for n in R['names']], path=None, side=1, low=0, rings=[],
                src='ground: NOAA ETOPO 2022, height x%d' % EXAG)
    return spec, {'ground.jpg': p, 'elev.bin': q}, clock, dict(route=route, dry={str(k): round(D(k), 1) for k in (0, -125, -3000, -5500, -6000)})


if __name__ == '__main__': E.cli(plan)
