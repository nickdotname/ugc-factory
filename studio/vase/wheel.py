"""The potter's wheel: a glazed vase, a second one and a column, ray-marched on the CPU with numba, wearing whatever brush.py painted this frame.

The paint is a ribbon: x runs round the pot (500 a radian, turn after turn, never repeating), y runs down from the shoulder. The camera stands at
ribbon angle U and the pot turns under it, so only the strip in view is ever drawn. World: y up, belly radius 1, the pot's axis at x = z = 0.
Glaze comes from the paint's colour: dark paint is glossy, clay is burnished, GOLD paint is metal, and the edge of every stroke is a raised lip."""
import math, os
import numpy as np, cv2
from numba import njit

W, H, F = 1080, 1920, 2150.
PX = 500.                 # ribbon units a radian, and a unit of height
YT = 2.90                 # height of ribbon y = 0
TAU = 2 * math.pi
SDW, SDH, SDS = 200, 720, 140.                                       # distance tables: cells, and cells a unit
HOLD = [(.78, 3.05), (.93, 3.22), (.97, 3.42), (.91, 3.62), (.76, 3.77), (.58, 3.83), (.38, 3.80)]


def _smooth(pts, n=500):
    """A Catmull-Rom line through (radius, height) points."""
    p = np.array([pts[0]] + list(pts) + [pts[-1]], float); out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        if np.allclose(a, b) and i > 1: out.append(b)
        for u in np.linspace(0, 1, max(2, n // len(pts)), endpoint=False): out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out + [p[-1]])


HANDLE = _smooth(HOLD, 22).astype(np.float32)
POT = [(0, 0), (.50, 0), (.52, .05), (.50, .12), (.40, .17), (.41, .22), (.52, .42), (.72, .72), (.88, 1.10), (.97, 1.55), (1.0, 2.0), (.985, 2.45), (.93, 2.80), (.80, 3.05), (.58, 3.24), (.43, 3.38), (.375, 3.52), (.37, 3.72), (.40, 3.90), (.50, 4.0), (.55, 4.04), (.56, 4.12), (.53, 4.16), (.47, 4.15), (0, 4.10)]
JUG = [(0, 0), (.42, 0), (.44, .05), (.34, .12), (.30, .20), (.42, .40), (.66, .75), (.80, 1.2), (.82, 1.65), (.72, 2.05), (.50, 2.35), (.33, 2.55), (.29, 2.75), (.33, 2.95), (.45, 3.06), (.46, 3.10), (.40, 3.12), (0, 3.06)]
COL = [(0, -6), (.62, -6), (.60, -.62), (.63, -.58), (.67, -.55), (.67, -.50), (.63, -.46), (.70, -.40), (.90, -.27), (.93, -.24), (1.02, -.22), (1.02, -.02), (1.0, 0), (0, 0)]


@njit(cache=True, fastmath=True)
def _table(poly, y0, w, h, s):
    out = np.empty((h, w), np.float32); n = len(poly)
    for j in range(h):
        py = y0 + j / s
        for i in range(w):
            px = i / s; best = 1e9; ins = False
            for k in range(n):
                ax, ay = poly[k]; bx, by = poly[(k + 1) % n]; dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
                u = 0. if L < 1e-12 else min(1., max(0., ((px - ax) * dx + (py - ay) * dy) / L)); ex, ey = px - ax - dx * u, py - ay - dy * u; d = ex * ex + ey * ey
                if (ax > 1e-6 or bx > 1e-6) and d < best: best = d
                if (ay > py) != (by > py) and px < (bx - ax) * (py - ay) / (by - ay) + ax: ins = not ins
            out[j, i] = -math.sqrt(best) if ins else math.sqrt(best)
    return out


_T = {}
def tables():
    if not _T:
        _T['pot'] = _table(_smooth(POT), -.4, SDW, SDH, SDS); _T['jug'] = _table(_smooth(JUG), -.4, SDW, SDH, SDS)
        _T['col'] = _table(np.array(COL, float), -4.4, SDW, SDH, SDS); _T['crack'] = cracks()
    return _T


# ---- the damage
CS = 1.25                                                            # crack map: cells a ribbon unit
CW, CH = int(round(TAU * PX * CS)), int(2100 * CS)
CY0 = -650.                                                          # ribbon y of its top row
HIT = [3940., 700.]                                              # where the mug lands (ribbon x, y)


def cracks(seed=5):
    """Cracks from the blow, all round the pot: how much crack is in a cell, and how far (in ribbon units, along the crack) it is from the blow."""
    r = np.random.default_rng(seed); cov = np.zeros((CH, CW), np.uint8); far = np.full((CH // 4 + 1, CW // 4 + 1), 9999., np.float32)
    hx, hy = HIT; todo = [(hx, hy, a + r.uniform(-.2, .2), 0., 4.6, 0) for a in np.linspace(0, TAU, 9, endpoint=False)]; n = 0
    while todo and n < 260:
        x, y, a, d, w, gen = todo.pop(0); n += 1; L = r.uniform(500, 1500) if gen == 0 else r.uniform(160, 620) / (1 + .3 * gen); run = 0.; base = a
        while run < L and w > .7:
            st = r.uniform(16, 46); a = base + r.normal(0, .42); nx, ny = x + math.cos(a) * st, y + math.sin(a) * st * .8
            if ny < CY0 + 30 or ny > 1440: break
            for sh in (-CW, 0, CW):
                p, q = [((v[0] * CS) % CW + sh, (v[1] - CY0) * CS) for v in ((x, y), (nx, ny))]; q = (p[0] + (nx - x) * CS, q[1])
                if max(p[0], q[0]) < -9 or min(p[0], q[0]) > CW + 9: continue
                cv2.line(cov, (int(p[0] * 16), int(p[1] * 16)), (int(q[0] * 16), int(q[1] * 16)), 255, max(1, int(round(w * CS * .8))), cv2.LINE_AA, 4)
                a4, b4 = (int(p[0] / 4), int(p[1] / 4)), (int(q[0] / 4), int(q[1] / 4)); tmp = np.zeros_like(far, np.uint8); cv2.line(tmp, a4, b4, 1, 4); m = (tmp > 0) & (far > d); far[m] = d
            x, y = nx, ny; d += st; run += st; w *= .985
            if r.random() < .10 and gen < 4: todo.append((x, y, base + r.choice([-1, 1]) * r.uniform(.5, 1.2), d, w * .8, gen + 1))
    return cov, far


# ---- the picture
@njit(cache=True, fastmath=True)
def _tab(T, r, y, y0):
    fx = r * SDS; fy = (y - y0) * SDS
    if fx > SDW - 1.01: ex = (fx - SDW + 1.01) / SDS; fx = SDW - 1.01
    else: ex = 0.
    ey = 0.
    if fy < 0: ey = -fy / SDS; fy = 0.
    if fy > SDH - 1.01: ey = (fy - SDH + 1.01) / SDS; fy = SDH - 1.01
    i = int(fx); j = int(fy); a = fx - i; b = fy - j
    d = (T[j, i] * (1 - a) + T[j, i + 1] * a) * (1 - b) + (T[j + 1, i] * (1 - a) + T[j + 1, i + 1] * a) * b
    return d + .8 * max(ex, ey)


@njit(cache=True, fastmath=True)
def _hand(x, y, z, hc, hs, HP):
    a = abs(x * hc + z * hs); b = -x * hs + z * hc; best = 1e9
    for k in range(len(HP) - 1):
        ax, ay = HP[k]; dx = HP[k + 1, 0] - ax; dy = HP[k + 1, 1] - ay; u = min(1., max(0., ((a - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        ex = a - ax - dx * u; ey = y - ay - dy * u; best = min(best, ex * ex + ey * ey)
    q = max(0., abs(b) - .035); return math.sqrt(best + q * q) - .052


@njit(cache=True, fastmath=True)
def _ss(a, b, x):
    u = (x - a) / (b - a); u = 0. if u < 0 else 1. if u > 1 else u
    return u * u * (3 - 2 * u)


@njit(cache=True, fastmath=True)
def _env(dx, dy, dz, U, soft):
    """The room the glaze sees: a tall window on the left with a bar across it, a thin strip light on the right, blue walls, a pale floor."""
    az = math.atan2(dx, dz); k = .03 + soft
    v = .10 + .16 * _ss(-.3, .9, dy) + .20 * _ss(-.1, -.8, dy)
    win = _ss(-2.12 - k, -2.12 + k, az) * _ss(-1.42 + k, -1.42 - k, az) * _ss(-.42 - k, -.42 + k, dy) * _ss(.80 + k, .80 - k, dy)
    if soft < .1: win *= 1 - .8 * _ss(.030, .012, abs(dy - .22)) ; win *= 1 - .8 * _ss(.035, .015, abs(az + 1.76))
    strip = _ss(1.72 - k, 1.72 + k, az) * _ss(1.90 + k, 1.90 - k, az) * _ss(-.6 - k, -.6 + k, dy) * _ss(.85 + k, .85 - k, dy)
    top = _ss(.70 - k, .84 + k, dy)
    cols = .5 + .5 * math.cos((az + U) * 7.)
    v += .06 * cols * _ss(.6, .2, abs(dy)); s = 2.6 * win + 1.9 * strip + 1.1 * top
    return v * .72 + s, v * .92 + s * .97, v * 1.12 + s * .92          # r, g, b


@njit(cache=True, fastmath=True)
def _noise(x, y):
    i = math.floor(x); j = math.floor(y); a = x - i; b = y - j; a = a * a * (3 - 2 * a); b = b * b * (3 - 2 * b)
    def h(p, q): s = math.sin(p * 127.1 + q * 311.7) * 43758.547; return s - math.floor(s)
    return (h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b


@njit(cache=True, fastmath=True)
def _tex(C, u, v, o):
    h, w = C.shape[:2]; u = min(w - 1.01, max(0., u)); v = min(h - 1.01, max(0., v)); i = int(u); j = int(v); a = u - i; b = v - j
    for k in range(3): o[k] = (C[j, i, k] * (1 - a) + C[j, i + 1, k] * a) * (1 - b) + (C[j + 1, i, k] * (1 - a) + C[j + 1, i + 1, k] * a) * b


@njit(cache=True, fastmath=True)
def G_(gold, rx): return gold[0] > abs(rx - gold[1]) + 100 or gold[3] > .5


@njit(cache=True, fastmath=True)
def _shade(kind, bx, by, bz, nx, ny, nz, dx, dy, dz, U, C, cam, cov, far, gold, crk, J, jcam, out, tmp, tm2):
    """Object-space point and normal to colour. kind 0 the pot, 1 its handles, 2 the jug, 3 the column."""
    metal = 0.; gloss = .0; r = g = b = 0.; tint_r, tint_g, tint_b = 1., 1., 1.
    if kind == 0 or kind == 1:
        th = math.atan2(bx, bz); rx = (U + th) * PX; ry = (YT - by) * PX
        if kind == 0 and ry > -640 and ny < .97:
            u = (rx - cam[0]) * cam[2]; v = (ry - cam[1]) * cam[2]; _tex(C, u, v, tmp); b, g, r = tmp[0] / 255, tmp[1] / 255, tmp[2] / 255
            _tex(C, u + 2.2, v, tm2); lx = (tm2[1] - tmp[1]) / 255; _tex(C, u, v + 2.2, tm2); ly = (tm2[1] - tmp[1]) / 255
        else: r = g = b = .075; lx = ly = 0.
        cx, cz = math.cos(th), -math.sin(th); q = .30
        if G_(gold, rx): q = .75
        nx += cx * lx * q; nz += cz * lx * q; ny -= ly * q
        n1 = _noise(rx * .02, ry * .02) - .5; nx += .02 * n1; ny += .016 * (_noise(rx * .009 + 40, ry * .05) - .5)       # thrown by hand: the light wobbles on it
        metal = _ss(.30, .62, g - .9 * b - .12); lum = .3 * r + .59 * g + .11 * b
        gr = .94 + .12 * _noise(rx * .35, ry * .35) + .05 * (_noise(rx * .012, ry * .012) - .5)
        if kind == 0: r *= gr; g *= gr; b *= gr
        gloss = _ss(.34, .10, lum)
        G = 0.
        if gold[0] > 0:
            ddx = rx - gold[1]; ddy = ry - gold[2]; m = math.sqrt(ddx * ddx + ddy * ddy) + 150 * _noise(rx * .011, ry * .011) + 40 * _noise(rx * .05, ry * .05)
            G = _ss(-6., 6., gold[0] - m); edge = math.exp(-((gold[0] - m) / 16) ** 2)
        else: edge = 0.
        if gold[3] > 0:                                                # what is left of the gold as it flakes away
            m = .55 * _noise(rx * .016, ry * .016) + .30 * _noise(rx * .06, ry * .06) + .15 * _noise(rx * .2, ry * .2); G = max(G, _ss(-.012, .012, gold[3] * 1.02 - m))
        c = 0.
        if crk[0] > 0:
            cu = (rx * CS) % CW; cv = (ry - CY0) * CS
            if 1 < cv < CH - 2:
                i = int(cu); j = int(cv); c = cov[j, i] / 255. * (cu * 0 + 1); a = cu - i; i2 = (i + 1) % CW; c = c * (1 - a) + cov[j, i2] / 255. * a
                c *= _ss(0., 30., crk[0] - far[j // 4, i // 4]); d2 = cov[j, (i + 3) % CW] / 255. * _ss(0., 30., crk[0] - far[j // 4, i // 4]); nx += (d2 - c) * .25 * cx; nz += (d2 - c) * .25 * cz
        if c > 0:
            if crk[1] > 0: G = max(G, c * crk[1])
            else: r = r * (1 - c) + .05 * c; g = g * (1 - c) + .02 * c; b = b * (1 - c) + .015 * c; gloss *= 1 - c
        if G > 0:
            rel = .36 + 1.02 * lum + .5 * edge; metal = max(metal, G); k = G
            r = r * (1 - k) + 1.02 * rel * k; g = g * (1 - k) + .70 * rel * k; b = b * (1 - k) + .20 * rel * k
        if metal > 0 and G <= 0: r, g, b = r * (1 - metal) + 1.02 * metal * r, g * (1 - metal) + .92 * metal * g, b * (1 - metal) + .28 * metal
    elif kind == 2:
        th = math.atan2(bx, bz); u = (th * .80 * PX - jcam[0]) * jcam[2]; v = ((2.35 - by) * PX - jcam[1]) * jcam[2]; k = 0.
        r, g, b = .80, .83, .88
        if 0 < u < J.shape[1] - 2 and 0 < v < J.shape[0] - 2 and abs(th) < 1.6: _tex(J, u, v, tmp); k = 1 - tmp[1] / 255
        r *= 1 - .82 * k; g *= 1 - .80 * k; b *= 1 - .72 * k; metal = 1.; nx += .02 * (_noise(th * 9, by * 9) - .5)
    else:
        th = math.atan2(bx, bz) + U * .0; fl = 0.
        if by < -.64: fl = math.cos(th * 22); nx += .55 * math.sin(th * 22) * math.cos(th); nz -= .55 * math.sin(th * 22) * math.sin(th)
        ve = _noise(bx * 3 + by * 2 + 3 * _noise(bx * 2, by * 2 + 9), by * 3 + bz * 2); m = .80 + .10 * _ss(.45, .55, ve) - .14 * _ss(.03, .0, abs(ve - .5)); m *= .90 + .10 * fl
        r, g, b = m, m * .97, m * .90; gloss = .15
        ao = _ss(.42, 1.05, math.sqrt(bx * bx + bz * bz)) if by > -.03 else 1.
        r *= .35 + .65 * ao; g *= .35 + .65 * ao; b *= .35 + .65 * ao
    L = 1 / math.sqrt(nx * nx + ny * ny + nz * nz); nx *= L; ny *= L; nz *= L
    dn = dx * nx + dy * ny + dz * nz
    if dn > -.02: dn = -.02
    rx_, ry_, rz_ = dx - 2 * dn * nx, dy - 2 * dn * ny, dz - 2 * dn * nz
    fr = (1 + dn) ** 5
    key = max(0., nx * -.52 + ny * .42 + nz * .745); fill = max(0., nx * .75 + ny * .1 + nz * .65); amb = .5 + .5 * ny
    lr = .20 + 1.02 * key + .20 * fill + .10 * amb; lg = .20 + .98 * key + .21 * fill + .11 * amb; lb = .22 + .90 * key + .25 * fill + .13 * amb
    er, eg, eb = _env(rx_, ry_, rz_, U, .0 if metal < .5 else .05)
    dr, dg, db = r * lr, g * lg, b * lb
    ks = (.045 + .55 * fr) * gloss
    dr += er * ks; dg += eg * ks; db += eb * ks
    if metal <= .99 and gloss < .99:                                  # burnished clay: the same window, out of focus
        sr, sg, sb = _env(rx_, ry_, rz_, U, .38); ks = (.030 + .22 * fr) * (1 - gloss); dr += sr * ks; dg += sg * ks; db += sb * ks
    if metal > 0:
        m = metal; wr = .34 + .55 * lr + .55 * er; wg = .30 + .55 * lg + .55 * eg; wb = .28 + .55 * lb + .55 * eb
        if kind != 2: wr, wg, wb = .20 + .52 * lr + .62 * er, .16 + .50 * lg + .62 * eg, .12 + .50 * lb + .62 * eb
        else: wr, wg, wb = .06 + .42 * lr + .75 * er, .07 + .42 * lg + .75 * eg, .09 + .42 * lb + .75 * eb
        dr = dr * (1 - m) + r * wr * m; dg = dg * (1 - m) + g * wg * m; db = db * (1 - m) + b * wb * m
    out[0], out[1], out[2] = db, dg, dr


@njit(cache=True, fastmath=True, nogil=True)
def _draw(im, TP, TJ, TC, HP, C, cam, view, obj, cov, far, gold, crk, J, jcam):
    """view: eye x y z, pitch, roll, U. obj rows: on, x, y, z, tilt. Rows 0 pot, 1 jug, 2 its column, 3 the jug's."""
    h, w = im.shape[:2]; ex, ey, ez, pit, rol, U = view; cp, sp = math.cos(pit), math.sin(pit); cr, sr = math.cos(rol), math.sin(rol)
    h0 = 1.15; hc = math.sin(h0 - U); hs = math.cos(h0 - U); tmp = np.zeros(3); tm2 = np.zeros(3); col = np.zeros(3); f = F * w / 1080.
    for j in range(h):
        for i in range(w):
            sx = (i + .5 - w / 2) / f; sy = -(j + .5 - h / 2) / f; sx, sy = sx * cr - sy * sr, sx * sr + sy * cr
            dx, dy, dz = sx, sy, -1.; dy, dz = dy * cp - dz * sp, dy * sp + dz * cp; L = 1 / math.sqrt(dx * dx + dy * dy + dz * dz); dx *= L; dy *= L; dz *= L
            # the hall behind: blurred white columns going by as the camera goes round
            az = math.atan2(dx, -dz); q = U * .954930 + az; vg = 1 - 1.4 * (sx * sx + .35 * sy * sy); up = _ss(-.55, .55, dy)
            br = (.080 + .11 * up) * vg; bg = (.27 + .20 * up) * vg; bb = (.38 + .23 * up) * vg
            z1 = abs(q * 5.5 - math.floor(q * 5.5) - .5); z2 = abs(q * 2.6 + .3 - math.floor(q * 2.6 + .3) - .5)
            e = _ss(.17, .13, z1) * .30 * _ss(.33, .29, dy); br += (.50 - br) * e; bg += (.62 - bg) * e; bb += (.70 - bb) * e                     # far row
            e = _ss(.150, .125, z2) * _ss(.40, .385, dy); e = max(e, _ss(.215, .19, z2) * _ss(.385, .395, dy) * _ss(.44, .43, dy)); z = (q * 2.6 + .3 - math.floor(q * 2.6 + .3) - .5) / .15; li = (.66 - .30 * z + .05 * math.cos(z * 16)) * vg
            br += (li * .92 - br) * e; bg += (li * .93 - bg) * e; bb += (li * .90 - bb) * e
            if dy > .44: k = _ss(.44, .45, dy); br += (.62 * vg - br) * k; bg += (.60 * vg - bg) * k; bb += (.56 * vg - bb) * k                    # the beam they carry
            best = 1e9; hit = -1; ea = 0.; et = 0.; eo = -1; px1 = 1. / f
            for k in range(4):
                if obj[k, 0] <= 0: continue
                ta = obj[k, 4]; ct, st = math.cos(ta), math.sin(ta); ox, oy, oz = ex - obj[k, 1], ey - obj[k, 2], ez - obj[k, 3]
                qx, qy = ox * ct + oy * st, -ox * st + oy * ct; vx, vy = dx * ct + dy * st, -dx * st + dy * ct
                a = vx * vx + dz * dz; bq = qx * vx + oz * dz; R = 1.09; c = qx * qx + oz * oz - R * R; D = bq * bq - a * c
                if D <= 0: continue
                D = math.sqrt(D); t = (-bq - D) / a; t1 = (-bq + D) / a
                if t < .05: t = .05
                y0 = -.4 if k < 2 else -4.4; T = TP if k == 0 else TJ if k == 1 else TC; mn = 1e9; mt = 0.
                for it in range(70):
                    x = qx + vx * t; y = qy + vy * t; z = oz + dz * t; s = _tab(T, math.sqrt(x * x + z * z), y, y0)
                    if k == 0 and 2.85 < y < 4.1: s = min(s, _hand(x, y, z, hc, hs, HP))
                    if s / t < mn: mn = s / t; mt = t
                    if s < .0006: break
                    t += s * .96
                    if t > t1: break
                if s < .0012 and t <= t1:
                    if t < best: best = t; hit = k
                elif mn < px1 and (eo < 0 or mt < et): ea = 1 - mn / px1; et = mt; eo = k
            r_, g_, b_ = br, bg, bb
            for ps in range(2):
                if ps == 0: k = hit; t = best; al = 1.
                else: k = eo; t = et; al = ea
                if k < 0 or (ps == 1 and hit >= 0 and et > best): continue
                ta = obj[k, 4]; ct, st = math.cos(ta), math.sin(ta); ox, oy, oz = ex - obj[k, 1], ey - obj[k, 2], ez - obj[k, 3]
                qx, qy = ox * ct + oy * st, -ox * st + oy * ct; vx, vy = dx * ct + dy * st, -dx * st + dy * ct; x = qx + vx * t; y = qy + vy * t; z = oz + dz * t
                y0 = -.4 if k < 2 else -4.4; T = TP if k == 0 else TJ if k == 1 else TC; rr = math.sqrt(x * x + z * z) + 1e-9; e1 = .012; kind = (0, 2, 3, 3)[k]
                if k == 0 and 2.85 < y < 4.1 and _hand(x, y, z, hc, hs, HP) < _tab(T, rr, y, y0):
                    kind = 1; e1 = .006; d0 = _hand(x, y, z, hc, hs, HP); nx = _hand(x + e1, y, z, hc, hs, HP) - d0; ny = _hand(x, y + e1, z, hc, hs, HP) - d0; nz = _hand(x, y, z + e1, hc, hs, HP) - d0
                else: nr = _tab(T, rr + e1, y, y0) - _tab(T, rr - e1, y, y0); ny = _tab(T, rr, y + e1, y0) - _tab(T, rr, y - e1, y0); nx = nr * x / rr; nz = nr * z / rr
                L = 1 / (math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-9); nx *= L; ny *= L; nz *= L
                _shade(kind, x, y, z, nx, ny, nz, vx, vy, dz, U, C, cam, cov, far, gold, crk, J, jcam, col, tmp, tm2)
                r_ += (col[2] - r_) * al; g_ += (col[1] - g_) * al; b_ += (col[0] - b_) * al
            gn = ((i * 12.9898 + j * 78.233) % 1.0) * .0
            for c, v in ((0, b_), (1, g_), (2, r_)):
                v = max(0., v); v = v if v < .8 else .8 + (1 - math.exp(-(v - .8) * 2.2)) * .2                                  # highlights roll off
                im[j, i, c] = int(min(255., v * 255 + gn))


def view_of(cam):
    """cam: U, y looked at, pixels a unit at the front of the pot, pitch (degrees), roll (degrees), x shift (pixels, + moves the pot right)."""
    U, y, ppu, pit, rol, sx = cam; D = 1 + F / ppu; p = math.radians(pit)
    return np.array([-sx / F * D, y + math.sin(p) * D, math.cos(p) * D, -p, math.radians(rol), U])


def window(cam, blur=0.):
    """The part of the ribbon this camera can see, and the canvas it needs: x0, y0, scale, w, h."""
    U, y, ppu = cam[:3]; s = min(1.5, max(.45, ppu / PX)); hx = 1.42 * PX; hh = H / ppu * .5 * 1.24 + .12; y1 = min(4.2, y + hh); y0 = max(0., y - hh)
    return np.array([U * PX - hx, (YT - y1) * PX, s]), int(2 * hx * s), int((y1 - y0) * PX * s) + 2


def shoot(canvas, win, cam, gold=(0, 0, 0, 0), crack=(0, 0), jug=None, tilt=0., pos=(0, 0, 0), jugtex=None, jugwin=(0, 0, 1), scale=1., plinth=None):
    T = tables(); im = np.empty((int(H * scale), int(W * scale), 3), np.uint8)
    obj = np.array([[1, pos[0], pos[1], pos[2], tilt], [0, 0, 0, 0, 0], [1 if view_of(cam)[1] - 1.24 * H / cam[2] / 2 < .1 else 0, 0, 0, 0, 0], [0, 0, 0, 0, 0]], float)
    if jug: obj[1] = [1] + list(jug)
    if plinth: obj[3] = [1] + list(plinth)
    if jugtex is None: jugtex = np.full((4, 4, 3), 255, np.uint8)
    _draw(im, T['pot'], T['jug'], T['col'], HANDLE, canvas, win, view_of(cam), obj, T['crack'][0], T['crack'][1], np.array(gold, float), np.array(crack, float), jugtex, np.array(jugwin, float)); return im
