"""circle: one bar of the song is one turn of a small brass-rimmed table with sixteen pegs. The kick drums pull a triangle across it, the snares a
straight line, the hats ring the little bells on the rim. Then the band comes in and every bar's own triangle stacks up into a turning tower.
Every light and every corner is a hit measured in the song (circle_hits.json)."""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
import timing as T
G0, G = T.grid('circle'); BAR = G[::16]; DUR = G[-1]; N = T.FRAMES['circle']; BARS = len(BAR) - 1; DROP = 5; R = .92; TAU = 2 * math.pi
ease = lambda x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1.0, max(0.0, x)))
at = lambda step, r=R, z=0.0: np.array([r * math.sin(TAU * step / 16), r * math.cos(TAU * step / 16), z])


def pattern(H=None):
    """Each bar's three kicks and two snares, as (step in the bar, film time); and the hats."""
    H = H or T.hits(); K, S = [], []
    for h in H['kick']:
        if h['off'] > 15: h['t'] = float(G[h['step']]) + .003             # two kicks of 36 whose soft start is found 30 ms late: the project has them on the grid like the rest
    for b in range(BARS):
        k = [(h['step'] - 16 * b, h['t'], h['s']) for h in H['kick'] if 0 <= h['step'] - 16 * b < 16]; s = [(h['step'] - 16 * b, h['t']) for h in H['snare'] if h['step'] - 16 * b in (4, 12)]
        third = [x for x in k if x[0] > 8]; K.append([next(x[:2] for x in k if x[0] == 0), next(x[:2] for x in k if x[0] == 6), max(third, key=lambda x: x[2])[:2]]); S.append(s)
    return K, S, [(h['step'], h['t'], h['s']) for h in H['hh'] if h['step'] < 16 * BARS]


def ring(t, times, fall):
    """0..1: how bright something still is after its last hit; it is lit on the frame nearest the hit."""
    v = 0.0
    for h in times:
        d = t - h
        if d > -1 / 60: v = max(v, math.exp(-max(0, d) / fall))
    return v


KEYS = [(0, 5.7, 58, 0, .0, 49), (BAR[2], 5.6, 57, 2, .0, 49), (BAR[4], 5.55, 54, 6, .02, 49), (BAR[5] - .15, 5.55, 50, 9, .08, 49), (BAR[6] + .2, 5.6, 20, 24, .74, 49), (BAR[8], 5.6, 13, 46, .95, 50), (BAR[10], 5.8, 17, 44, 1.08, 50), (BAR[11] - .1, 5.75, 38, 18, .60, 49), (DUR, 5.7, 58, 0, .0, 49)]       # time, distance, height angle, way round, looked-at height, field of view


def camera():
    K = np.array(KEYS, float); t = np.arange(-30, N + 30) / 30; q = PchipInterpolator(K[:, 0], K[:, 1:], axis=0)(np.clip(t, 0, DUR)); return gaussian_filter1d(q, 6, axis=0, mode='nearest')[30:30 + N]


class Film:
    def __init__(self, spp, scale):
        import kit as K
        self.K = K; self.k, self.s, self.h = pattern(); self.s_ = K.start(spp, scale, '#ffd98a', .5, 'AgX - Punchy', .15); self.cam = K.Camera(); self.path = camera(); m = K.mat
        self.floor = m('floor', '#ffab00', .6); K.lathe([(6, 0), (7.2, .06), (8.4, .42), (9.3, 1.3), (9.8, 2.8), (10, 5), (10, 14)], self.floor, n=96, caps=(True, False))
        navy = m('lacquer', '#16264f', .14, coat=1); brass = m('brass', '#e9b24a', .16, metal=1); cream = '#fff0d2'
        K.lathe([(1.30, .0), (1.36, .02), (1.37, .07), (1.36, .12), (1.32, .145), (1.28, .15), (.005, .15)], navy, n=128); K.Tube([(1.365 * math.cos(a), 1.365 * math.sin(a), .10) for a in np.linspace(0, TAU, 129)], .028, brass, 129, 12); [K.Tube([(r * math.cos(a), r * math.sin(a), .15) for a in np.linspace(0, TAU, 129)], .011, brass, 129, 8) for r in (1.045, 1.135)]
        for i in range(3): K.ball(.09, (1.1 * math.cos(i * TAU / 3), 1.1 * math.sin(i * TAU / 3), -.02), brass)
        self.peg, self.pm = [], []
        for i in range(16): c = m('peg%d' % i, cream, .22, coat=1); c.cycles.emission_sampling = 'NONE'; self.pm.append(c); q = K.empty(tuple(at(i, R, .15))); K.lathe([(.050, 0), (.048, .012), (.030, .02), (.030, .035)], brass, parent=q, n=20); K.ball(.052 if i % 4 else .066, (0, 0, .062), c, q, (1, 1, .82)); self.peg.append(q)
        self.bell, used = {}, sorted({h[0] % 16 for h in self.h})
        for i in used: q = K.empty(tuple(at(i, 1.235, .15))); K.lathe([(.066, .0), (.060, .014), (.046, .058), (.026, .088), (.004, .096)], brass, parent=q, n=24); K.ball(.016, (0, 0, .108), brass, q, n=10); g = m('bell%d' % i, '#ffd35a', .2, metal=.6, coat=1); g.cycles.emission_sampling = 'NONE'; K.lathe([(.070, .0), (.070, .014)], g, parent=q, n=24); self.bell[i] = (q, g)
        self.roll = K.empty((0, 0, 0)); pearl = m('pearl', '#ffffff', .08, coat=1, glow=.55); pearl.cycles.emission_sampling = 'NONE'; K.ball(.088, (0, 1.09, .240), pearl, self.roll, n=36)
        cols = ['#ff4a4f', '#ff6a3a', '#ff8f2b', '#ffb52a', '#ff7a5c', '#ff4f80', '#ec4fb0', '#b45cff', '#7d6bff', '#4f8bff', '#2fb4f0', '#28cfc0', '#28cfc0']; self.lm, self.lay = [], []
        self.live = m('live', '#ff4338', .2, coat=1); self.sn = m('snare', '#12c2b2', .2, coat=1); self.lt = [K.Tube([(0, 0, -1), (.01, 0, -1)], .036, self.live, 8, 14) for _ in range(3)]; self.lc = [K.ball(.060, (0, 0, -1), self.live, n=24) for _ in range(3)]; self.sb = K.Tube([(0, 0, -1), (.01, 0, -1)], .030, self.sn, 8, 14); self.se = [K.ball(.056, (0, 0, -1), self.sn, n=22) for _ in range(2)]; self.tower = K.empty()
        for b in range(BARS - 1):
            c = m('lay%d' % b, cols[b], .2, coat=1, glow=.15); c.cycles.emission_sampling = 'NONE'; e = K.empty((0, 0, -2), self.tower); p = [at(x[0]) for x in self.k[b]]; [K.Tube([p[i], p[(i + 1) % 3]], .041, c, 6, 14, e) for i in range(3)]; [K.ball(.062, tuple(q), c, e, n=20) for q in p]; K.Tube([at(4, R * .97), at(12, R * .97)], .017, self.sn, 6, 10, e); self.lay.append(e); self.lm.append(c)
        self.key = [K.area((-3.2, -2.6, 5.0), (0, 0, .2), 2.4, '#fff1da', 560), K.area((3.6, .6, 3.4), (0, 0, .3), 1.8, '#ffd0c0', 220), K.area((0, 4.2, 3.2), (0, 0, .6), 2.2, '#ffe6b0', 260)]; self.key[2].visible_glossy = False; self.day = [l.data.energy for l in self.key]; self.night = [K.area((-3.6, 1.6, 2.6), (0, 0, .9), 1.6, '#4a6bff', 0), K.area((3.6, 1.2, 2.4), (0, 0, .9), 1.6, '#ff3f9a', 0), K.area((.6, -4.4, 3.2), (0, 0, .9), 1.8, '#ffc9a0', 0)]; self.night += [K.area((-2.5, 5.0, 1.0), (-1.5, 9.5, 2.5), 2.5, '#ff4fa0', 0), K.area((5, 2.0, 1.0), (9, 4, 2.4), 2.5, '#5a5aff', 0), K.area((3, -3.5, 1.0), (6, 7, 2.2), 2.5, '#ff7a4a', 0)]; self.nv = [330, 330, 170, 260, 260, 160]

    def set(self, f):
        K = self.K; t = f / 30; dist, el, az, z, fov = self.path[f]; e, a = math.radians(el), math.radians(az); eye = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)]) * dist + [0, 0, z]; self.cam.set(eye, (0, 0, z), fov); b = min(BARS - 1, int(np.searchsorted(BAR, t + 1 / 60, 'right') - 1)); pos = float(np.interp(t, G, np.arange(len(G))))
        self.roll.rotation_euler[2] = -TAU * pos / 16; night = ease((t - BAR[DROP] + .22) / .5) * (1 - ease((t - BAR[BARS - 1] + .2) / 1.5)); [setattr(l.data, 'energy', d * (1 - .93 * night)) for l, d in zip(self.key, self.day)]; [setattr(l.data, 'energy', d * night) for l, d in zip(self.night, self.nv)]
        c0, c1 = np.array(K.lin('#ffab00')), np.array(K.lin('#3a1f9a')); K.tint(self.floor, base=c0 * (1 - night) + c1 * night); w = self.s_.world.node_tree.nodes['Background'].inputs; w[0].default_value = (*(np.array(K.lin('#ffd98a')) * (1 - night) + np.array(K.lin('#2a1b70')) * night), 1); w[1].default_value = .55 - .25 * night
        # the kick's triangle on the table
        k = self.k[b]; prev = self.k[b - 1] if b else None; zz = .205; third = k[2][0]
        if prev and prev[2][0] != third: u = ease((t - G[16 * b + 7]) / (k[2][1] - G[16 * b + 7])); third = prev[2][0] * (1 - u) + third * u
        P = [at(0, z=zz), at(6, z=zz), at(third, z=zz)]; heads = [k[0][1], k[1][1], k[2][1], BAR[1]]
        for i in range(3):
            u = 1.0 if b else min(1.0, max(0.0, (t - heads[i]) / (heads[i + 1] - heads[i]))); q = P[(i + 1) % 3]; self.lt[i].set([P[i], P[i] + (q - P[i]) * max(u, .004)] if u > 0 else [(0, 0, -1), (.01, 0, -1)], .036); self.lc[i].location = P[i] if b or t >= heads[i] - 1 / 60 else (0, 0, -1)
        hit = [ring(t, [x[i][1] for x in self.k], .16) for i in range(3)]; [setattr(c, 'scale', (1 + .55 * v,) * 3) for c, v in zip(self.lc, hit)]; K.tint(self.live, col=K.lin('#ff4338'), glow=.22 + .9 * max(hit) + .9 * night)
        cur = {0: hit[0], 6: hit[1], round(k[2][0]): hit[2] if t >= k[2][1] - 1 / 60 or not prev or prev[2][0] == k[2][0] else 0}
        if prev and t < k[2][1] - 1 / 60: cur[prev[2][0]] = max(cur.get(prev[2][0], 0), ring(t, [prev[2][1]], .16))
        sv = [ring(t, [y[1] for x in self.s[2:] for y in x if y[0] == s], .16) for s in (4, 12)]; cur.update({4: sv[0], 12: sv[1]}) if b >= 2 else None
        for i in range(16): v = cur.get(i, 0); red = i not in (4, 12); K.tint(self.pm[i], col=K.lin('#ff4338' if red else '#12c2b2'), glow=1.6 * v); self.peg[i].scale = (1 + .22 * v,) * 3
        # the snare's line: pulled across from the first snare to the second, the first time; then it stays
        A, B = at(4, z=.275), at(12, z=.275); t1, t2 = self.s[2][0][1], self.s[2][1][1]; u = max(0.0, min(1.0, (t - t1) / (t2 - t1))); self.sb.set([A, A + (B - A) * max(u, .004)] if t >= t1 - 1 / 60 else [(0, 0, -1), (.01, 0, -1)], .030); self.se[0].location = A if t >= t1 - 1 / 60 else (0, 0, -1); self.se[1].location = B if t >= t2 - 1 / 60 else (0, 0, -1); [setattr(c, 'scale', (1 + .55 * v,) * 3) for c, v in zip(self.se, sv)]; K.tint(self.sn, col=K.lin('#12c2b2'), glow=.18 + .8 * max(sv) * (b >= 2) + .8 * night)
        for i, (q, g) in self.bell.items(): v = ring(t, [h[1] for h in self.h if h[0] % 16 == i and h[0] >= 64], .13); q.location[2] = .15 + .055 * math.sin(math.pi * min(1, (1 - v) * 1.02)) * (v > .02) * (v ** .5); K.tint(g, col=K.lin('#ffd35a'), glow=2.2 * v)
        # the tower: every bar that has been, the newest at the bottom; it folds down again in the last bar
        fold = 1 - ease((t - BAR[BARS - 1] + .55) / 1.75); up = ease((t - BAR[DROP] + .05) / 1.25)
        for j, e in enumerate(self.lay):
            if t < BAR[max(j + 1, DROP)] - .06: e.location = (0, 0, -2); e.hide_render = True; [setattr(c, 'hide_render', True) for c in e.children]; continue
            [setattr(c, 'hide_render', False) for c in e.children]; n = sum(ease((t - BAR[x] + .05) / .9) for x in range(max(DROP, j + 1) + 1, BARS)) + (up * (DROP - j) if j < DROP else ease((t - BAR[j + 1] + .05) / .9)); e.location = (0, 0, (.215 + .172 * n * fold - .17 * ease((t - DUR + .55) / .5))); turn = -(t - BAR[DROP]) * .34; e.rotation_euler[2] = (n * .21 * (.8 + .5 * math.sin((t - BAR[DROP]) * .55)) + turn * min(1, n)) * fold; K.tint(self.lm[j], glow=.15 + 1.15 * night)
