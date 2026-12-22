#!/usr/bin/env python3
"""earth.data.live, style `people` (2026-12-22): where half of a country lives. A country in relief with a tower for every square of
people; they all go down, then come back fullest first, and the number says how few squares it takes to hold half of everybody.

    python studio/people_video.py SONG_DIR SEED OUT.mp4 [--steps 0,2,4,6 | --frames a,b]    (CQ_WINDOW="t0,t1")

GHS-POP R2023A, epoch 2025 (European Commission JRC, CC BY 4.0) summed into equal squares; NOAA ETOPO 2022. The count of squares and the
share of the land are counted from it (facts.json). Knobs: land (SUBJECT)."""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earth3d as E
EXAG = 9
LANDS = {'australia': 'Australia', 'canada': 'Canada', 'usa': 'the lower 48', 'brazil': 'Brazil', 'japan': 'Japan', 'uk': 'the UK', 'italy': 'Italy', 'mexico': 'Mexico', 'france': 'France'}
RELIEF = [(-200, '#1b2438'), (0, '#26304a'), (500, '#303a55'), (1500, '#414a63'), (3000, '#5b6277'), (5500, '#a6abbb')]


def plan(song_dir, seed, t0, work):
    import cv2, numpy as np, knobs as K, random
    r = random.Random(seed * 7919 + 83); name = K.pick('land', list(LANDS), r); f = E.load('facts')[name]; z = E.heights(name); D = E.load(name + '_people'); half = f['half']; km = E.SIDE / half; up = km / 1000 * EXAG; clock = E.Clock(song_dir, t0, 8, least=1.95); N = z.shape[0]
    px = lambda p: np.round((np.array(p, float) * [1, -1] + half) / (2 * half) * N * 16).astype(np.int32); m = np.zeros((N, N), np.uint8); [cv2.fillPoly(m, [px(b)], 255, cv2.LINE_AA, 4) for b in D['border']]; mp = os.path.join(work, 'mask.png'); cv2.imwrite(mp, cv2.merge([m, m, m]))
    sun, amb = E.bake(z, 2 * half / N, EXAG * 1.4, alt=32); g = os.path.join(work, 'ground.jpg'); E.write_rgb(g, E.shade(E.ramp(z, RELIEF), sun, amb, key=1.15, fill=.6)); b = os.path.join(work, 'grid.bin'); h = E.grid(b, np.maximum(z, 0)); n = h.shape[0]
    hz = lambda x, y: float(h[int(np.clip((half - y) / (2 * half) * (n - 1), 0, n - 1)), int(np.clip((x + half) / (2 * half) * (n - 1), 0, n - 1))]) * up; rings = [[[round(x * km, 3), round(-y * km, 3), round(hz(x, y), 4)] for x, y in ring] for ring in D['border']]
    C = np.array(D['cells'], float); C = C[np.argsort(-C[:, 2])]; cum = np.cumsum(C[:, 2]) / C[:, 2].sum(); X = (C[:, 0] + .5) * D['cell_km'] - half; Y = half - (C[:, 1] + .5) * D['cell_km']; tall = 5.2; H = tall * (C[:, 2] / C[0, 2]) ** .72; keep = H > .012; half_n = int(np.searchsorted(cum, .5)) + 1
    p = os.path.join(work, 'cells.bin'); np.stack([X * km, -Y * km, [hz(a, c) for a, c in zip(X, Y)], H, cum], 1)[keep].astype('<f4').tofile(p)
    G = np.zeros((512, 512, 3), np.float32); u = np.clip(((X + half) / (2 * half) * 512).astype(int), 0, 511); v = np.clip(((half - Y) / (2 * half) * 512).astype(int), 0, 511); w = (C[:, 2] / C[0, 2]) ** .5; hot = cum <= .5; np.add.at(G[..., 2], (v[hot], u[hot]), w[hot]); np.add.at(G[..., 1], (v[~hot], u[~hot]), w[~hot]); G = cv2.GaussianBlur(G, (0, 0), 5) * 26 + cv2.GaussianBlur(G, (0, 0), 14) * 60; gl = os.path.join(work, 'glow.jpg'); cv2.imwrite(gl, np.clip(G * 90, 0, 255).astype(np.uint8))
    yy, xx = np.mgrid[-1:1:512j, -1:1:512j]; k = np.exp(-(xx ** 2 + yy ** 2) * 7)[..., None]; fl = os.path.join(work, 'floor.jpg'); E.write_rgb(fl, np.float32([.012, .017, .035]) + k * np.float32([.035, .05, .10]))
    st = np.array(clock.st); fr = lambda s: int(np.searchsorted(st, s)); d0, d1 = fr(.8), fr(1.5); cnt = np.zeros(clock.n); a, c, e, o = fr(1.7), fr(4.2), fr(5.6), clock.n - 16
    for i in range(clock.n):                                    # the first half slowly, square by square; a rest; then everybody else at once
        if a <= i < c: cnt[i] = .5 * ((i - a) / (c - a)) ** .8
        elif c <= i < e: cnt[i] = .5
        elif i >= e: q = min(1, (i - e) / max(1, o - e)); cnt[i] = .5 + .5 * q * q * (3 - 2 * q)
    cnt[c:e] = float(cum[half_n - 1]); label = LANDS[name]; share = f['half_share']; pct = ('%.2f' % share if share < 1 else '%.1f' % share).rstrip('0').rstrip('.'); ys = [abs(y) for ring in rings for _x, y, _h in ring]; xs = [abs(x) for ring in rings for x, _y, _h in ring]; wide = max(max(xs), max(ys) * .62); dist = wide * 6.7 + 3
    spec = dict(clock.spec(seed), mode='people', globe=False, bg='#04070f', side=E.SIDE, grid=E.GRID, up=up, low=-.55, rings=rings, wall=['#3a4666', '#10141f'], light=False, bloom=.5, glowk=.55, cell=D['cell_km'] * km, tall=tall, hot='#ff9a3c', cool='#3c8cff', hotc='#ffc45a', coolc='#7fc4ff',
                ramp=[[0, '#2b4a8a'], [.35, '#4f8fe0'], [.7, '#b8e2ff'], [1, '#ffffff']], ramphot=[[0, '#ff6a2a'], [.5, '#ffab3c'], [1, '#fff0b0']], rampcool=[[0, '#1f4a9a'], [.5, '#3f8cff'], [1, '#a8dcff']], count=[round(float(x), 5) for x in cnt], drop=[d0, d1], title='where does half of<br>%s live?' % label,
                cam=[[0, -24, 40, dist, 0, -2.5, .4, 30], [.8, -14, 44, dist * .97, 0, -2.5, .4, 30], [1.7, -4, 50, dist * .98, 0, -2.6, .3, 30], [4.2, 14, 42, dist * .93, 0, -2.5, .3, 30], [5.6, 20, 40, dist * .93, 0, -2.5, .3, 30], [8, 34, 40, dist, 0, -2.5, .4, 30]],
                says=[[0, .8, '%s people, in %d km squares' % (format(round(f['people'], -5), ',').replace(',000,000', ' million') if f['people'] % 10 ** 6 < 0 else '%d million' % round(f['people'] / 1e6), D['cell_km'])], [.8, 1.7, 'take everybody away'], [1.7, 4.2, 'put them back, fullest square first'], [4.2, 5.6, 'half of them live in %s squares' % format(half_n, ',')], [5.6, 8.01, 'the other half needs all the rest']],
                bigs=[[4.2, 5.6, '%s%% of land' % pct, '#ffc45a']], names=[], src='people: GHS-POP 2025, European Commission JRC. Relief: NOAA ETOPO 2022, x%d' % EXAG)
    return spec, {'ground.jpg': g, 'grid.bin': b, 'cells.bin': p, 'mask.png': mp, 'glow.jpg': gl, 'floor.jpg': fl}, clock, dict(land=name, squares=half_n, share=share)


if __name__ == '__main__': E.cli(plan)
