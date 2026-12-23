"""A small ray tracer for true-scale scenes (dominoes.py): from 5 mm to a kilometre in one picture, one sun with real shadows, haze.

A scene is arrays: BOX rows (centre 3, its three axes 9, half sizes 3), their colours and what is on them (KIND), BALL rows (centre, radius),
CAN rows (upright cylinders: x, y, foot, radius, height), and a city: one block of flats per square of a grid. shoot() draws it from an
eye with a principal point of its own, once a pixel, then four times wherever an edge, a shadow or a print runs through. z is up."""
import math
import numpy as np, numba as nb

PLAIN, DOMINO, TOWER, COINS, CASH, WOOD, WALL, CUBES = 0, 1, 2, 3, 4, 5, 6, 7      # (CUBES 7: made of twos, 8: of threes; a domino's kind is 100 + its number)
COIN, COIN_H = .01905, .00152                    # a cent: 19.05 mm across, 1.52 mm thick (US Mint, coin specifications)


def bundle(A, col, m=8):
    """BALL or CAN rows and their colours, every m of them behind a row that is a ball round them all (last column: how many), so a ray
    that misses that ball skips them. The rows keep their order: neighbours should come one after the other."""
    out, cc = [], []; can = A.shape[1] == 5
    for k in range(0, len(A), m):
        g = A[k:k + m]; c = g[:, :3].copy(); r = g[:, 3].copy()
        if can: c[:, 2] += g[:, 4] / 2; r = np.hypot(r, g[:, 4] / 2)
        o = (c.min(0) + c.max(0)) / 2; R = float((np.linalg.norm(c - o, axis=1) + r).max()) * 1.0001; out.append(np.r_[o, R, [0.0] * can, len(g)]); cc.append(np.zeros(3)); out += [np.r_[v, 0.0] for v in g]; cc += list(col[k:k + m])
    return (np.array(out), np.array(cc, float)) if out else (np.zeros((0, A.shape[1] + 1)), np.zeros((0, 3)))


@nb.njit(cache=False, fastmath=True, inline='always')
def _box(B, i, ox, oy, oz, dx, dy, dz):
    px, py, pz = ox - B[i, 0], oy - B[i, 1], oz - B[i, 2]; lo, hi, f = -1e18, 1e18, 0
    for c in range(3):
        a, b, e = B[i, 3 + 3 * c], B[i, 4 + 3 * c], B[i, 5 + 3 * c]; o = px * a + py * b + pz * e; d = dx * a + dy * b + dz * e; h = B[i, 12 + c]
        if abs(d) < 1e-12: d = 1e-12
        u, v = (-h - o) / d, (h - o) / d
        if u > v: u, v = v, u
        if u > lo: lo = u; f = c
        if v < hi: hi = v
        if lo > hi: return 1e18, 0
    return (lo, f) if hi > 0 and lo > 0 else (1e18, 0)


@nb.njit(cache=False, fastmath=True)
def _coins(B, i, ox, oy, oz, dx, dy, dz, t, f):
    """Inside a block of coins in straight columns, entered at t through face f: (how far, 2 a coin's face or 3 its edge)."""
    x0, y0, z0, z1 = B[i, 0] - B[i, 12], B[i, 1] - B[i, 13], B[i, 2] - B[i, 14], B[i, 2] + B[i, 14]; n, m = int(round(2 * B[i, 12] / COIN)), int(round(2 * B[i, 13] / COIN)); r = COIN * .4985; t += COIN * 1e-4
    top = f == 2 and dz < 0; a = dx * dx + dy * dy + 1e-18
    for _ in range(14):
        x, y, z = ox + t * dx, oy + t * dy, oz + t * dz
        p, q = int(math.floor((x - x0) / COIN)), int(math.floor((y - y0) / COIN))
        if p < 0 or q < 0 or p >= n or q >= m or z < z0 or z > z1 + COIN_H: return 1e18, 0
        px, py = x - x0 - (p + .5) * COIN, y - y0 - (q + .5) * COIN
        if top and px * px + py * py < r * r: return t, 2
        top = False; b = px * dx + py * dy; g = b * b - a * (px * px + py * py - r * r)
        if g > 0:
            u = (-b - math.sqrt(g)) / a
            if u >= 0 and z0 <= z + u * dz <= z1: return t + u, 3
        u = ((COIN / 2 if dx > 0 else -COIN / 2) - px) / (dx if abs(dx) > 1e-12 else 1e-12); v = ((COIN / 2 if dy > 0 else -COIN / 2) - py) / (dy if abs(dy) > 1e-12 else 1e-12); t += min(u, v) + COIN * 1e-4
    return t, 3


@nb.njit(cache=False, fastmath=True)
def _hit(ox, oy, oz, dx, dy, dz, B, Bk, S, C, city, cell, cx0, cy0, eps, near, px=0.0):
    """(how far, what: 0 nothing, 1 box, 2 ball, 3 can, 4 flats; which; face). near: any hit will do (a shadow)."""
    best, what, who, face = 1e18, 0, 0, 0
    for i in range(B.shape[0]):
        px_, py, pz = ox - B[i, 0], oy - B[i, 1], oz - B[i, 2]; b = px_ * dx + py * dy + pz * dz
        if (px_ - b * dx) ** 2 + (py - b * dy) ** 2 + (pz - b * dz) ** 2 > 1.001 * (B[i, 12] ** 2 + B[i, 13] ** 2 + B[i, 14] ** 2): continue      # it misses the ball round the box
        t, f = _box(B, i, ox, oy, oz, dx, dy, dz)
        if Bk[i] == COINS and eps < t < best and (0 < px * t < COIN / 2.2 * abs(dx * B[i, 3 + 3 * f] + dy * B[i, 4 + 3 * f] + dz * B[i, 5 + 3 * f]) or px == 0 and B[i, 12] < .16): t, f = _coins(B, i, ox, oy, oz, dx, dy, dz, t, f)      # near enough to see between the columns
        if eps < t < best:
            best, what, who, face = t, 1, i, f
            if near: return best, what, who, face
    i = -1
    while i + 1 < S.shape[0]:
        i += 1; px, py, pz = ox - S[i, 0], oy - S[i, 1], oz - S[i, 2]; b = px * dx + py * dy + pz * dz; q = b * b - (px * px + py * py + pz * pz) + S[i, 3] ** 2
        if S[i, 4] > 0:                                                       # a bundle(): missed, so are all in it
            if q <= 0: i += int(S[i, 4])
            continue
        if q > 0:
            t = -b - math.sqrt(q)
            if eps < t < best:
                best, what, who, face = t, 2, i, 0
                if near: return best, what, who, face
    i = -1
    while i + 1 < C.shape[0]:
        i += 1
        if C[i, 5] > 0:
            px, py, pz = ox - C[i, 0], oy - C[i, 1], oz - C[i, 2]; b = px * dx + py * dy + pz * dz
            if b * b - (px * px + py * py + pz * pz) + C[i, 3] ** 2 <= 0: i += int(C[i, 5])
            continue
        px, py = ox - C[i, 0], oy - C[i, 1]; a = dx * dx + dy * dy + 1e-18; b = px * dx + py * dy; q = b * b - a * (px * px + py * py - C[i, 3] ** 2)
        if q <= 0: continue
        t = (-b - math.sqrt(q)) / a; z = oz + t * dz; f = 0
        if z > C[i, 2] + C[i, 4] and dz < 0:
            t = (C[i, 2] + C[i, 4] - oz) / dz; x, y = px + t * dx, py + t * dy; f = 1
            if x * x + y * y > C[i, 3] ** 2: continue
        elif z < C[i, 2] or z > C[i, 2] + C[i, 4]: continue
        if eps < t < best:
            best, what, who, face = t, 3, i, f
            if near: return best, what, who, face
    n, m = city.shape; top = 62.0                                             # the flats, square by square along the ray
    t = 0.0
    if oz > top:
        if dz >= 0: return best, what, who, face
        t = (top - oz) / dz
    gx, gy = (ox + t * dx - cx0) / cell, (oy + t * dy - cy0) / cell; vx, vy = dx / cell, dy / cell
    if abs(vx) < 1e-15: vx = 1e-15
    if abs(vy) < 1e-15: vy = 1e-15
    u0, u1 = -gx / vx, (n - gx) / vx; w0, w1 = -gy / vy, (m - gy) / vy
    s = max(0.0, min(u0, u1), min(w0, w1)); e = min(max(u0, u1), max(w0, w1))
    if s >= e: return best, what, who, face
    gx += vx * (s + 1e-9); gy += vy * (s + 1e-9); t += s; i, j = int(math.floor(gx)), int(math.floor(gy)); si, sj = (1 if vx > 0 else -1), (1 if vy > 0 else -1)
    for _ in range(90):
        if i < 0 or j < 0 or i >= n or j >= m or t > best: break
        z = oz + t * dz
        if (z > top and dz > 0) or z < 0: break
        h = city[i, j]
        if h > 0:
            k = .30 + .08 * math.sin(i * 7.7 + j * 3.1); x0, x1 = cx0 + (i + .5 - k) * cell, cx0 + (i + .5 + k) * cell; y0, y1 = cy0 + (j + .5 - .34) * cell, cy0 + (j + .5 + .34) * cell
            a, b = (x0 - ox) / dx if dx else -1e18, (x1 - ox) / dx if dx else 1e18
            if a > b: a, b = b, a
            c, d = (y0 - oy) / dy if dy else -1e18, (y1 - oy) / dy if dy else 1e18
            if c > d: c, d = d, c
            g, q = (0 - oz) / dz if dz else -1e18, (h - oz) / dz if dz else 1e18
            if g > q: g, q = q, g
            lo = max(a, c, g); hi = min(b, d, q)
            if lo < hi and eps < lo < best:
                best, what, who = lo, 4, i * m + j; face = 0 if lo == a else 1 if lo == c else 2; break
        tx = ((i + (si > 0)) - gx) / vx; ty = ((j + (sj > 0)) - gy) / vy
        if tx < ty: gx = float(i + (si > 0)); gy += vy * tx; t += tx; i += si
        else: gy = float(j + (sj > 0)); gx += vx * ty; t += ty; j += sj
    return best, what, who, face


@nb.njit(cache=False, fastmath=True)
def _sky(dx, dy, dz, sun, SKY, t):
    z = max(0.0, dz); a = min(1.0, z * 2.2) ** .6; g = max(0.0, dx * sun[0] + dy * sun[1] + dz * sun[2]); r = [0.0, 0.0, 0.0]
    # long flat clouds, sliding
    c = 0.0
    if z > .015:
        u, v = dx / (z + .12) * 1.3 + t * .05, dy / (z + .12) * 3.1; c = math.sin(u * 1.7 + 1.3 * math.sin(v * .7)) + .6 * math.sin(u * 3.9 + v * 1.1 + 2) + .35 * math.sin(u * 8.3 - v * 2.7); c = min(1.0, max(0.0, c - .55) * .75) * min(1.0, z * 6) * (1 - .4 * a)
    for k in range(3): v = SKY[0, k] * (1 - a) + SKY[1, k] * a + SKY[2, k] * (.55 * g ** 14 + 6.0 * (g > .99945)); r[k] = v + (SKY[3, k] - v) * c * .8 * (g < .99945)
    return r[0], r[1], r[2]


@nb.njit(cache=False, fastmath=True)
def _seen(ox, oy, oz, dx, dy, dz, px, B, Bc, Bk, S, Sc, C, Cc, city, cell, cx0, cy0, sun, SKY, G, time, unit):
    """One ray: colour, distance, and a number that changes across an edge."""
    t, what, who, face = _hit(ox, oy, oz, dx, dy, dz, B, Bk, S, C, city, cell, cx0, cy0, unit * 1e-6, False, px); r, g, b = _sky(dx, dy, dz, sun, SKY, time); fr, fg, fb = _sky(dx, dy, max(.0, dz * .2), sun, SKY, time); tag = 0; nx = ny = 0.0; nz = 1.0; c0 = c1 = c2 = 0.0; shine = 0.0; glow = 0.0
    tg = -oz / dz if dz < -1e-9 else 1e18
    if tg < t:                                                                      # the ground: a sheet of graph paper of every size at once
        t = tg; tag = 1; x, y = ox + t * dx, oy + t * dy; foot = t * px / max(.03, -dz); s = 0.0; garden = G.shape[0] > 8
        for j in range(-3, 0 if garden else 3):
            if garden: break
            c = 10.0 ** j; w = min(1.0, max(0.0, (c / foot - 7) / 25)) * (1 - min(.7, max(0.0, (c / foot - 700) / 900)))
            if w <= 0: continue
            u, v = abs(x / c - math.floor(x / c + .5)) * c, abs(y / c - math.floor(y / c + .5)) * c; hw = max(.010 * c, .6 * foot); s = max(s, w * max(0.0, 1 - max(0.0, min(u, v) - hw) / foot) * min(1.0, .010 * c / (.6 * foot) + .25))
        n = .5 + .5 * math.sin(math.floor(x / 10.0) * 12.99 + math.floor(y / 10.0) * 78.2); m = min(1.0, foot * 40)
        q = math.sin(math.floor(x / 50.0) * 7.13 + math.floor(y / 50.0) * 31.7) * 4375.85; q -= math.floor(q); lawn = min(1.0, foot * 12) * (.75 if q < .30 and abs(y) > 50 else 0.0)      # from high up: lawns between the paving
        g = 1 - .10 * n * m; c0 = (G[0, 0] * (1 - lawn) + G[7, 0] * lawn) * g * (1 - s) + G[1, 0] * s; c1 = (G[0, 1] * (1 - lawn) + G[7, 1] * lawn) * g * (1 - s) + G[1, 1] * s; c2 = (G[0, 2] * (1 - lawn) + G[7, 2] * lawn) * g * (1 - s) + G[1, 2] * s
        if garden:                                                                   # a lawn, mown in stripes, with daisies in it
            w = .5 + .5 * math.tanh(6 * math.sin(x * 2.1 + .15 * math.sin(y * .7))); g = .86 + .20 * w * min(1.0, 1.2 / (foot * 8 + 1))
            for k, z in ((0, .012), (1, .05), (2, .31), (3, 1.7)):
                if foot > z * 1.5: continue
                u, v = x / z + 7.3 * k, y / z * (.45 if k < 2 else 1.0); i0, j0 = math.floor(u), math.floor(v); fu, fv = u - i0, v - j0; fu = fu * fu * (3 - 2 * fu); fv = fv * fv * (3 - 2 * fv); q = 0.0
                for p_, q_, m_ in ((0, 0, (1 - fu) * (1 - fv)), (1, 0, fu * (1 - fv)), (0, 1, (1 - fu) * fv), (1, 1, fu * fv)): h_ = math.sin((i0 + p_) * 12.9898 + (j0 + q_) * 78.233 + k * 3.7) * 43758.5453; q += (h_ - math.floor(h_)) * m_
                g += (.34 if k < 2 else .16) * (q - .5) * min(1.0, 1.5 - foot / z)
            c0, c1, c2 = G[0, 0] * g, G[0, 1] * g, G[0, 2] * g
            if foot < .02:
                i0, j0 = math.floor(x / .34), math.floor(y / .34); h_ = math.sin(i0 * 41.3 + j0 * 17.9) * 43758.5; h_ -= math.floor(h_)
                if h_ > .55: u, v = x - (i0 + .25 + .5 * h_) * .34, y - (j0 + .3 + .4 * (h_ * 7 - math.floor(h_ * 7))) * .34; q = math.hypot(u, v); w = .019 + .006 * math.cos(9 * math.atan2(v, u)); m_ = 1.0 if q < w else 0.0; c0 += (1.0 - c0) * m_; c1 += ((1.0 if q > .008 else .74) - c1) * m_; c2 += ((1.0 if q > .008 else .08) - c2) * m_
    elif what == 0: return r, g, b, 1e18, 0
    x, y, z = ox + t * dx, oy + t * dy, oz + t * dz
    if tag == 0:
        tag = what * 100000 + who * 8 + face
        if what == 1:
            a0, a1, a2 = B[who, 3 + 3 * face], B[who, 4 + 3 * face], B[who, 5 + 3 * face]; s = -1.0 if a0 * dx + a1 * dy + a2 * dz > 0 else 1.0; nx, ny, nz = a0 * s, a1 * s, a2 * s; c0, c1, c2 = Bc[who, 0], Bc[who, 1], Bc[who, 2]; shine = .35
            qx, qy, qz = x - B[who, 0], y - B[who, 1], z - B[who, 2]; L0 = (qx * B[who, 3] + qy * B[who, 4] + qz * B[who, 5]) / B[who, 12]; L1 = (qx * B[who, 6] + qy * B[who, 7] + qz * B[who, 8]) / B[who, 13]; L2 = (qx * B[who, 9] + qy * B[who, 10] + qz * B[who, 11]) / B[who, 14]
            if Bk[who] >= 100:                                                      # a domino: two halves, their pips, a groove, soft edges
                k = Bk[who] - 100; hy, hz = B[who, 13], B[who, 14]
                if face == 0:
                    e = min((1 - abs(L1)) * hy, (1 - abs(L2)) * hz) / hz
                    if abs(L2) < .012 and abs(L1) < .8: c0 *= .45; c1 *= .45; c2 *= .45
                    pips = (k % 6 + 1) if L2 > 0 else ((k * 2 + 1) % 6 + 1); u, v = L1 * hy / hz * 2, (L2 - (.5 if L2 > 0 else -.5)) * 2
                    for q in range(9):
                        a, d = q % 3 - 1, q // 3 - 1; on = (q == 4 and pips % 2 == 1) or ((q == 0 or q == 8) and pips >= 2) or ((q == 2 or q == 6) and pips >= 4) or ((q == 3 or q == 5) and pips == 6)
                        if on:
                            w = math.hypot(u - a * .52, v - d * .54)
                            if w < .155: m = .82 + .5 * max(-.3, (v - d * .54) / -.155 * .5); c0, c1, c2 = m, m, m * .97
                    if e < .018: c0 = c0 * .6 + .35; c1 = c1 * .6 + .35; c2 = c2 * .6 + .35
                else:
                    e = min(1 - abs(L0 if face else L1), 1 - abs(L2 if face == 1 else L1 if face == 2 else L2)); c0 *= .92; c1 *= .92; c2 *= .92
            elif Bk[who] == COINS:                                                  # copper: every coin its own tone, its rim, the gap under it
                x0, y0, z0 = B[who, 0] - B[who, 12], B[who, 1] - B[who, 13], B[who, 2] - B[who, 14]; f_ = t * px; g0 = f_ / max(.05, abs(dx * nx + dy * ny + dz * nz)) if face != 3 else f_; near = min(1.0, max(0.0, COIN / 3.2 / g0 - 1)) if face != 3 else 1.0; p_, q_, k_ = math.floor((x - x0) / COIN), math.floor((y - y0) / COIN), math.floor((z - z0) / COIN_H)
                if face == 2: k_ = 99.0
                h_ = math.sin(p_ * 12.9898 + q_ * 78.233 + k_ * 37.719) * 43758.5453; h_ -= math.floor(h_); w_ = min(1.0, COIN_H * 1.4 / f_) * min(1.0, COIN / g0 / 2) if face != 2 else min(1.0, COIN / g0 / 2); g_ = 1 + .55 * w_ * (h_ - .62); old = w_ * (1.0 if h_ > .82 else 0.0)
                e_ = math.sin(math.floor((x + 1.1 * y) / .152) * 7.1 + math.floor(z / .152) * 23.7) * 9341.7; e_ -= math.floor(e_); g_ *= 1 + .16 * (e_ - .5)
                if face == 3:
                    gx, gy = x - x0 - (p_ + .5) * COIN, y - y0 - (q_ + .5) * COIN; nx, ny, nz = gx / (COIN / 2), gy / (COIN / 2), 0.0; q = 1 / math.sqrt(nx * nx + ny * ny + 1e-12); nx *= q; ny *= q
                    e_ = min(min(x - x0, x0 + 2 * B[who, 12] - x), min(y - y0, y0 + 2 * B[who, 13] - y)) / COIN; g_ *= max(.16, 1 - 1.15 * max(0.0, e_))      # deep between the columns it is dark
                elif face < 2: u = (y - y0 if face == 0 else x - x0) / COIN; u = abs(u - math.floor(u) - .5) * 2; g_ *= 1 - .55 * near * u ** 4 - .10
                for v, w, z_ in ((x - x0 if face != 0 and nx * nx < .5 or face == 2 else y - y0, 2 * (B[who, 13] if face == 0 else B[who, 12]), 1), (y - y0 if face == 2 else z - z0, 2 * (B[who, 13] if face == 2 else B[who, 14]), 2)):
                    w = w / 8                                                       # the seams of the copies it was made from
                    if face == 3 or w < 6 * f_ or w < .1: continue
                    u = abs(v / w - math.floor(v / w + .5)) * w; g_ *= 1 - .34 * max(0.0, 1 - u / (1.3 * f_ + .004))
                if face != 2: u = (z - z0) / COIN_H; u -= math.floor(u); g_ *= 1 - .42 * min(1.0, max(0.0, COIN_H / f_ / 4 - .35)) * (.5 + .5 * math.cos(6.2832 * u)) ** 4 * 1.5
                else:
                    gx, gy = x - x0 - (p_ + .5) * COIN, y - y0 - (q_ + .5) * COIN; w = math.hypot(gx, gy) / (COIN / 2); m_ = min(1.0, COIN / f_ / 6)
                    if w > .995: g_ *= 1 - .7 * m_
                    elif w > .88: g_ *= 1 + .30 * m_
                    elif w > .82: g_ *= 1 - .35 * m_
                    elif abs(gx) < .06 * COIN and abs(gy) < .20 * COIN: g_ *= 1 + .32 * m_          # a plain 1, no portrait
                c0 *= g_ * (1 - .30 * old); c1 *= g_ * (1 - .18 * old); c2 *= g_; shine = .75
            elif Bk[who] == CASH:                                                   # straps of a hundred notes: 2 across, 2 deep, 25 high. Plain green paper, no print
                u, v = (L1 if face == 0 else L0) * .5 + .5, L2 * .5 + .5; nh = 1.0 if B[who, 14] < .006 else 25.0
                if face == 2: u, v = L0 * .5 + .5, L1 * .5 + .5
                a_ = u * 2 - math.floor(u * 2) if nh > 1 else u; f_ = t * px
                if face != 2:
                    b_ = v * nh - math.floor(v * nh); h_ = math.sin(math.floor(v * nh) * 9.7 + math.floor(u * 2) * 5.1 + face) * 4375.5; h_ -= math.floor(h_); g_ = .82 + .30 * h_; q = b_ * 100; g_ *= 1 + .16 * math.sin(q * 2.1) * min(1.0, .0004 / f_)
                    if b_ < .10 or a_ < .012 or a_ > .988: g_ *= .55
                    if face == 1 and abs(a_ - .5) < .13: c0, c1, c2 = .86, .62, .22
                    elif face == 0: g_ *= .92
                else:
                    e_ = v * 2 - math.floor(v * 2) if nh > 1 else v; g_ = 1.05 if .06 < a_ < .94 and .12 < e_ < .88 else .84
                    if math.hypot((a_ - .5) * 2.35, e_ - .5) < .26: g_ = .80
                    if abs(a_ - .5) < .13 and nh > 1: c0, c1, c2 = .86, .62, .22; g_ = 1.0
                c0 *= g_; c1 *= g_; c2 *= g_; shine = .08
            elif Bk[who] == WOOD:
                u, v = (x * 1.0, y) if face == 2 else (x + y, z); k_ = math.floor(v / .14); w = math.sin(u * 9 + 5 * math.sin(v * 31 + k_ * 5) + k_ * 17) * .5 + .5; c0 *= .86 + .20 * w; c1 *= .86 + .20 * w; c2 *= .86 + .20 * w; u = v / .14 - k_
                if u < .035 and t * px < .004: c0 *= .5; c1 *= .5; c2 *= .5
            elif Bk[who] == WALL and face != 2:                                     # clapboard and windows
                u, v = (y if face == 0 else x) - B[who, face ^ 1] + 40.0, z; w = v / .22 - math.floor(v / .22); g_ = 1 - .16 * (w < .16) * min(1.0, .06 / (t * px)); a_, b_ = u / 2.2 - math.floor(u / 2.2), v / 2.8 - math.floor(v / 2.8); c0 *= g_; c1 *= g_; c2 *= g_
                if .22 < a_ < .78 and .28 < b_ < .80:
                    if .27 < a_ < .73 and .33 < b_ < .75 and abs(a_ - .5) > .02: c0, c1, c2 = .10, .17, .24; shine = 1.0
                    else: c0 = c1 = c2 = .95
            elif Bk[who] == CUBES or Bk[who] == CUBES + 1:                           # blocks 1 long: each its own tone and joints, and the seams of the copies it was made from
                f_ = t * px / max(.08, abs(dx * nx + dy * ny + dz * nz)); m_ = 2 if Bk[who] == CUBES else 3; g_ = 1.0; hs = 0.0; near = min(1.0, max(0.0, .30 / f_ - .55))
                for k in range(3):
                    if k == face: continue
                    q = (L0 + 1) * B[who, 12] if k == 0 else (L1 + 1) * B[who, 13] if k == 1 else (L2 + 1) * B[who, 14]; w = 2 * B[who, 12 + k]; e = abs(q - math.floor(q + .5)); g_ *= 1 - .50 * near * min(1.0, max(0.0, 1.25 - (e - .018) / (.8 * f_)))
                    hs = hs * 7.13 + (math.floor(q) % (10 if m_ == 2 else 9)) * 12.9898 + 3.1; b = w
                    for _ in range(3):
                        b /= m_
                        if b < 2.5 or b < 9 * f_: break
                        e = abs(q / b - math.floor(q / b + .5)) * b; g_ *= 1 - .26 * max(0.0, 1 - e / (1.1 * f_ + .03))
                    if near > 0 and k == 2: e = q - math.floor(q); g_ *= 1 + near * (.10 if e > .90 else -.05 if e < .10 else 0.0)
                h_ = math.sin(hs + face * 5.3) * 43758.5453; h_ -= math.floor(h_); g_ *= 1 + .26 * (h_ - .5) * min(1.0, max(0.0, .5 / f_)); c0 *= g_; c1 *= g_; c2 *= g_; shine = .22
            elif Bk[who] == TOWER and face != 2:                                    # five floors of glass
                u = (L1 if face == 0 else L0) * 7; v = (L2 * .5 + .5) * 5; fu, fv = u - math.floor(u), v - math.floor(v); far = min(1.0, max(0.0, (3.0 / (t * px) - 1.2) / 4))
                pane = (.12 < fu < .88 and .22 < fv < .86); rn = math.sin(math.floor(u) * 91.7 + math.floor(v) * 47.3 + who * 13.1) * 43758.5; rn -= math.floor(rn)
                if pane: m = far * (.34 if rn < .72 else 0.0); c0 *= 1 - m; c1 *= 1 - m * .7; c2 *= 1 - m * .4; glow = far * (.35 if rn > .90 else 0.0); shine = 1.0
                if L2 > .93: c0, c1, c2 = c0 * .5 + .45, c1 * .5 + .45, c2 * .5 + .45
        elif what == 2: nx, ny, nz = (x - S[who, 0]) / S[who, 3], (y - S[who, 1]) / S[who, 3], (z - S[who, 2]) / S[who, 3]; c0, c1, c2 = Sc[who, 0], Sc[who, 1], Sc[who, 2]; shine = .15
        elif what == 3:
            c0, c1, c2 = Cc[who, 0], Cc[who, 1], Cc[who, 2]; shine = .5
            if face == 0: nx, ny, nz = (x - C[who, 0]) / C[who, 3], (y - C[who, 1]) / C[who, 3], 0.0
            else:
                w = math.hypot(x - C[who, 0], y - C[who, 1]) / C[who, 3]
                if .84 < w < .90: c0 *= .7; c1 *= .7; c2 *= .7
        else:
            nx, ny, nz = (-1.0 if dx > 0 else 1.0) if face == 0 else 0.0, (-1.0 if dy > 0 else 1.0) if face == 1 else 0.0, 1.0 if face == 2 else 0.0; rn = math.sin(who * 12.9898) * 43758.5; rn -= math.floor(rn); k = int(rn * 5) % 5; c0, c1, c2 = G[2 + k, 0], G[2 + k, 1], G[2 + k, 2]
            if face < 2 and t * px < 1.2:
                u, v = ((y if face == 0 else x) / 4.0), z / 3.4; fu, fv = u - math.floor(u), v - math.floor(v)
                if .25 < fu < .75 and .3 < fv < .8:
                    q = math.sin(math.floor(u) * 17.1 + math.floor(v) * 5.7 + who) * 9999.1; q -= math.floor(q); m = .45 * min(1.0, (1.2 - t * px) * 2); c0 *= 1 - m; c1 *= 1 - m; c2 *= 1 - m; glow = .8 * m * (q > .8)
    dif = max(0.0, nx * sun[0] + ny * sun[1] + nz * sun[2]); lit = 0.0
    if dif > 0:
        e = max(t * 1e-5, unit * 1e-6); s, w, _, _ = _hit(x + nx * e, y + ny * e, z + nz * e, sun[0], sun[1], sun[2], B, Bk, S, C, city, cell, cx0, cy0, e, True); lit = 1.0 if w == 0 else 0.0
    ao = 1.0
    if tag == 1:                                                                     # the dark where something stands on the ground
        for i in range(B.shape[0]):
            h = B[i, 14]
            if B[i, 11] < .999 or B[i, 2] - h > .5 * h: continue
            qx, qy = x - B[i, 0], y - B[i, 1]; u = max(0.0, abs(qx * B[i, 3] + qy * B[i, 4]) - B[i, 12]); v = max(0.0, abs(qx * B[i, 6] + qy * B[i, 7]) - B[i, 13]); d = math.sqrt(u * u + v * v) / h
            if d < 1.2: ao *= 1 - .45 * math.exp(-d * 5)
        tag += 2 * int(lit)
    else: ao = (1.35 if what == 1 and Bk[who] == TOWER else .72 + .28 * min(1.0, z / (unit * .25))) if what == 1 else 1.0; tag = tag * 2 + int(lit)
    k0 = SKY[4, 0] * 1.35 * dif * lit; k1 = SKY[4, 1] * 1.35 * dif * lit; k2 = SKY[4, 2] * 1.35 * dif * lit; up = (.31 + .20 * (.5 + .5 * nz)) * ao; bounce = .10 * (1 - nz) * ao
    r_, g_, b_ = c0 * (k0 + SKY[1, 0] * up + G[0, 0] * bounce), c1 * (k1 + SKY[1, 1] * up + G[0, 1] * bounce), c2 * (k2 + SKY[1, 2] * up + G[0, 2] * bounce)
    if shine > 0:                                                                    # sky in the polish, more at a glance; the sun's own spark
        q = -(dx * nx + dy * ny + dz * nz); f = shine * (.03 + .55 * (1 - max(0.0, q)) ** 4); ex, ey, ez = dx + 2 * q * nx, dy + 2 * q * ny, dz + 2 * q * nz; sr, sg, sb = _sky(ex, ey, abs(ez), sun, SKY, time); p = max(0.0, ex * sun[0] + ey * sun[1] + ez * sun[2]) ** 60 * lit * shine
        r_ += (min(sr, 1.2) - r_) * f + p; g_ += (min(sg, 1.2) - g_) * f + p * .9; b_ += (min(sb, 1.2) - b_) * f + p * .75
    r_ += glow * 1.0; g_ += glow * .72; b_ += glow * .30
    h = 1 - math.exp(-t / 7000.0); return r_ + (fr - r_) * h, g_ + (fg - g_) * h, b_ + (fb - b_) * h, t, tag


@nb.njit(cache=False, fastmath=True, parallel=True)
def shoot(img, Z, tags, eye, fwd, right, up, focal, cx, cy, B, Bc, Bk, S, Sc, C, Cc, city, cell, cx0, cy0, sun, SKY, G, time, unit, step=.10):
    """step: how big a jump in colour, inside one face, is looked at four times (an edge always is)."""
    H, W = Z.shape; px = 1.0 / focal
    for v in nb.prange(H):
        for u in range(W):
            a, b = (u + .5 - cx) * px, (cy - v - .5) * px; dx, dy, dz = fwd[0] + a * right[0] + b * up[0], fwd[1] + a * right[1] + b * up[1], fwd[2] + a * right[2] + b * up[2]; q = 1 / math.sqrt(dx * dx + dy * dy + dz * dz)
            r, g, b_, t, k = _seen(eye[0], eye[1], eye[2], dx * q, dy * q, dz * q, px, B, Bc, Bk, S, Sc, C, Cc, city, cell, cx0, cy0, sun, SKY, G, time, unit); img[v, u, 0] = r; img[v, u, 1] = g; img[v, u, 2] = b_; Z[v, u] = t * q if t < 1e17 else 1e18; tags[v, u] = k
    out = img.copy()
    for v in nb.prange(1, H - 1):
        for u in range(1, W - 1):
            e = False
            for p, q in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                if tags[v + p, u + q] != tags[v, u] or abs(img[v + p, u + q, 0] - img[v, u, 0]) + abs(img[v + p, u + q, 1] - img[v, u, 1]) + abs(img[v + p, u + q, 2] - img[v, u, 2]) > step: e = True; break
            if not e: continue
            r = g = b_ = 0.0
            for p, q in ((-.125, -.375), (.375, -.125), (.125, .375), (-.375, .125)):
                a, b = (u + .5 + p - cx) * px, (cy - v - .5 - q) * px; dx, dy, dz = fwd[0] + a * right[0] + b * up[0], fwd[1] + a * right[1] + b * up[1], fwd[2] + a * right[2] + b * up[2]; w = 1 / math.sqrt(dx * dx + dy * dy + dz * dz)
                x, y, z, _, _ = _seen(eye[0], eye[1], eye[2], dx * w, dy * w, dz * w, px, B, Bc, Bk, S, Sc, C, Cc, city, cell, cx0, cy0, sun, SKY, G, time, unit); r += min(x, 1.6); g += min(y, 1.6); b_ += min(z, 1.6)
            out[v, u, 0] = r / 4; out[v, u, 1] = g / 4; out[v, u, 2] = b_ / 4
    img[:] = out


@nb.njit(cache=False, fastmath=True)
def puffs(img, Z, P, tone, dark):
    """Dust: soft balls in front of whatever is behind them. P rows: x, y in px, depth, radius px, radius in the scene, thickness, seed."""
    H, W = Z.shape
    for i in range(P.shape[0]):
        X, Y, D, R, S, A, q = P[i]
        if R < .7 or X + R < 0 or Y + R < 0 or X - R > W or Y - R > H: continue
        for v in range(max(0, int(Y - R)), min(H, int(Y + R) + 1)):
            for u in range(max(0, int(X - R)), min(W, int(X + R) + 1)):
                nx, ny = (u - X) / R, (Y - v) / R; w = nx * nx + ny * ny
                if w >= 1: continue
                f = min(1.0, max(0.0, (Z[v, u] - D) / S + .5)); w = 1 - w; n = .75 + .25 * math.sin(nx * 5 + q) * math.sin(ny * 6 + 2 * q); a = A * w * math.sqrt(w) * f * n; l = .62 + .38 * (-.6 * nx + .7 * ny)
                for c in range(3): img[v, u, c] += ((dark[c] + (tone[c] - dark[c]) * l) - img[v, u, c]) * a
