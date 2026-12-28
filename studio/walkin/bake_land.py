"""The valley past what the picture shows, in Van Gogh's own paint (lift.py): the hidden parts of every layer, the fields, and the bushes, trees,
hedges and small cypresses we planted (village.props)."""
import math
import numpy as np, cv2
import village as R
from lift import Lift, noise, look
from paint import stroke

NIGHT = (34, 26, 16)                                       # his darkest outline, blue-black (BGR)


def spread(c, k, s):
    """The known colours carried on into the unknown."""
    q = 6; a = cv2.resize(np.where(k[..., None], c, 0).astype('f4'), None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA); b = cv2.resize(k.astype('f4'), None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA); o, d = np.zeros_like(a), np.zeros_like(b)
    for j, m in enumerate((s, s * 3, s * 9, s * 30)): e = 1e-3 ** j; o += e * cv2.GaussianBlur(a, (0, 0), m / q); d += e * cv2.GaussianBlur(b, (0, 0), m / q)
    return cv2.resize(o / (d[..., None] + 1e-20), (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR)


def box(shape, px, *bs):
    m = np.zeros(shape, bool)
    for a, b, c, d in bs: m[int(b * px):int(d * px), int(a * px):int(c * px)] = True
    return m


def leaves(c, need, L, p, tone, r, px, size=(17, 34), scale=1.0, dens=1.0):
    """Foliage the way he does it: round clumps one over the other, each a fan of bowed strokes, light on top, a dark bow under it. tone(x, y): its colour."""
    ys, xs = np.nonzero(need)
    if not len(xs): return
    mean = np.pi * (np.mean(size) * px) ** 2; n = int(len(xs) / mean * 3.4 * dens) + 3; i = r.randint(0, len(xs), n); i = i[np.argsort(ys[i])]; H, W = c.shape[:2]
    for x, y in zip(xs[i], ys[i]):
        R0 = r.uniform(*size) * px; tilt = r.uniform(-.5, .5); base = tone(np.float32([x]), np.float32([y]))[0]; k = r.uniform(.8, 1.2); arc = np.linspace(math.pi * 1.02, math.pi * 1.98, 22) + tilt * .5; stroke(c, np.stack([x + np.cos(arc) * R0 * 1.08, y + np.sin(arc) * R0 * 1.04], -1), 2.6 * px * scale, NIGHT, r.randint(1 << 30), .6)
        ang, rad, col = [], [], []
        for f in (.28, .48, .68, .88):
            m = max(2, int(f * R0 * 3.1 / (p['l'] * px * scale * .62)))
            for a in np.linspace(math.pi * 1.0, math.pi * 2.0, m) + r.normal(0, .12, m) + tilt: lit = (.50 + .62 * f) * (1.0 + .30 * math.cos(a - math.pi * 1.62)) * k * r.uniform(.82, 1.2); ang.append(a); rad.append(f * R0); col.append(base * lit)
        ang, rad = np.array(ang), np.array(rad); X, Y = x + np.cos(ang) * rad, y + np.sin(ang) * rad; ok = (X > 0) & (Y > 0) & (X < W) & (Y < H)
        if ok.any(): L.lay(c, p, X[ok], Y[ok], ang[ok] + math.pi / 2, np.minimum(1 / rad[ok], 1 / (9 * px)), np.float32(col)[ok], r, .22, scale * .8, grain=1.0)


def under(c, need, L, p, tone, r, px):
    """The dark between the clumps, in strokes too."""
    L.fill(c, need, p, lambda x, y: (r.uniform(-.6, .6, len(x)), np.zeros(len(x))), lambda x, y: tone(x, y) * .62, r, 2.4, .2, 1.2)


def outline(c, poly, o, px, need, r, w=4.0):
    """His dark contour along the parts of the outline that are ours."""
    p = (np.float32(poly) - o) * px; H, W = c.shape[:2]; run = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        k = max(1, int(np.hypot(*(b - a)) / 6))
        for i in range(k): q = a + (b - a) * i / k; run.append((q[0], q[1], need[int(np.clip(q[1], 0, H - 1)), int(np.clip(q[0], 0, W - 1))]))
    seg = []
    for x, y, ok in run + [(0, 0, False)]:
        if ok: seg.append((x, y)); continue
        if len(seg) > 6:
            i = 0
            while i < len(seg) - 6: n = r.randint(14, 34); s = np.float32(seg[i:i + n]); stroke(c, s + r.normal(0, .8 * px, 2), w * px * r.uniform(.7, 1.25), np.array(NIGHT) * r.uniform(.7, 1.5), r.randint(1 << 30), .9); i += max(8, n - 5)
        seg = []


def layer(L, name, im, seen, see, need, o, way, poly, r, px):
    """One layer's canvas: the scan where it shows (see), his strokes for this very thing everywhere else. seen: the same places on the scan."""
    H, W = see.shape; far = spread(im, see, 14 * px); c = np.where(see[..., None], im, far).astype('f4'); size = {'h': (38, 9), 'v': (44, 10), 'c': (20, 7)}[way]; p = L.pool(seen, *size)
    if p is None: p = L.pool(seen, size[0] * .55, size[1] * .6)
    if p is None: src = {'h': [(20, 960, 170, 1040), (560, 895, 640, 960), (705, 1095, 845, 1175)], 'v': [(700, 1095, 850, 1175), (1015, 1125, 1140, 1175), (920, 1095, 1040, 1145)], 'c': [(1100, 920, 1300, 980)]}[way]; p = L.pool(box(seen.shape, px, *src), 20, 5.5, sure=.3)
    q = 8; Y, X = np.mgrid[0:H:q, 0:W:q].astype('f4'); wild = noise(*X.shape, 14, r)
    def tone(x, y): own = p['col'][r.randint(0, len(p['col']), (len(x), 7))]; t = look(far, x, y); j = np.argmin(((own - t[:, None]) ** 2).sum(-1), 1); own = own[np.arange(len(x)), j]; return (.62 * t + .38 * own) * (1 + .16 * look(wild, x / q, y / q))[:, None]
    def run(x, y):
        u, v = x / px + o[0], y / px + o[1]
        if way == 'h': a = .20 * np.sin(u / 75 + v / 25) + (-.16 if name in ('slope', 'ridge') else 0)
        else: a = math.pi / 2 + (.34 * np.sin(v / 46 + u / 60 + 1.2 * np.sin(u / 90)) if name == 'cypress' else .10 * np.sin(v / 30))
        return a + r.normal(0, .07, len(x)), np.zeros(len(x))
    if way == 'c': under(c, need, L, p, tone, r, px); leaves(c, need, L, p, tone, r, px)
    else:
        L.fill(c, need, p, run, tone, r, 3.2, .35)
        if name in ('hills', 'ridge', 'slope', 'field'):         # and over the join
            d = cv2.distanceTransform(see.astype('u1'), cv2.DIST_L2, 5) / px; ys, xs = np.nonzero(see & (d < 14) & (cv2.dilate(need.astype('u1'), np.ones((3, 3), 'u1'), iterations=int(14 * px)) > 0)); im = im.copy()
            if len(xs): i = r.randint(0, len(xs), int(len(xs) / (38 * 9 * px * px * .62) * .9) + 1); x, y = xs[i], ys[i]; near = cv2.GaussianBlur(im, (0, 0), 4 * px); im = np.where(see[..., None], im, c); L.lay(im, p, x, y, *run(x, y), near[y, x] * .5 + far[y, x] * .5, r, .15); c = im.copy()
        if name == 'cypress':                                # its brown stems and its near-black flames go on down
            for k in range(40):
                ys, xs = np.nonzero(need); i = r.randint(len(xs)); x, y = float(xs[i]), float(ys[i]); pts = []
                for _ in range(r.randint(16, 38)): pts.append((x, y)); a = run(np.float32([x]), np.float32([y]))[0][0]; x, y = x + math.cos(a) * 9 * px, y + math.sin(a) * 9 * px
                stroke(c, pts, r.uniform(2.4, 5) * px, [(24, 34, 52), (25, 36, 58), (30, 24, 14), (22, 26, 12), (34, 44, 24)][k % 5], r.randint(1 << 30), .95)
    outline(c, poly, o, px, need, r, 5 if name == 'cypress' else 3.2); e = cv2.GaussianBlur(cv2.erode(see.astype('u1'), np.ones((3, 3), 'u1')).astype('f4'), (0, 0), .9)[..., None]; e = np.where(cv2.dilate(need.astype('u1'), np.ones((9, 9), 'u1'))[..., None] > 0, e, see[..., None]); return im * e + c * (1 - e)


# ---- what we planted --------------------------------------------------------------------------------------------------
def plant(L, name, r, px):
    """A thing's canvas and its outline (picture points, the foot at y = 0, the middle at x = 0)."""
    kind = name[:-1]; w, h = [v * R.GRAIN[kind] for v in R.KIT[name]]; sh = L.img.shape[:2]; m = 10
    if kind in ('shrub', 'tree', 'hedge'):
        n = {'shrub': 5, 'tree': 7, 'hedge': 13}[kind]; pts = []
        for i in range(n + 1):
            u = i / n * 2 - 1; top = (1 - abs(u) ** (2.6 if kind != 'hedge' else 9)) ** .5 * (1 + .12 * r.normal()) if abs(u) < 1 else 0; pts.append((u * w / 2 * (1 if abs(u) < 1 else 1.0), -h * (.20 + .74 * max(0, top))))
        out = []
        for a, b in zip(pts[:-1], pts[1:]):                  # scallops
            a, b = np.array(a), np.array(b); d = b - a; nr = np.array([d[1], -d[0]]) / np.hypot(*d); k = r.uniform(.16, .28) * np.hypot(*d); out += [tuple(a + d * u + nr * k * math.sin(math.pi * u)) for u in (0, .2, .4, .6, .8)]
        poly = [(-w * .40, 0), (-w * .47, -h * .09)] + out + [pts[-1], (w * .47, -h * .09), (w * .40, 0)]; k = 14; poly += [(w * .40 - w * .80 * i / k, -h * r.uniform(.03, .09) if i % 2 else 0) for i in range(1, k)]
    elif kind == 'cyp':
        a = np.linspace(0, 1, 15); prof = np.sin(np.pi * np.clip(a * .80 + .2, 0, 1)) ** .8 * (1 - a ** 5); side = lambda s: [(s * w / 2 * prof[i] * r.uniform(.78, 1.16) + w * .10 * math.sin(a[i] * 5), -h * a[i] * .97) for i in range(15)]; poly = side(-1) + [(w * .06, -h)] + side(1)[::-1]
    poly = np.float32(poly); x0, y0 = poly.min(0) - m; x1, y1 = poly.max(0) + m; o = np.float32([x0, y0]); H, W = round((y1 - y0) * px), round((x1 - x0) * px); mask = np.zeros((H, W), 'u1'); cv2.fillPoly(mask, [np.int32((poly - o) * px)], 1); need = cv2.dilate(mask, np.ones((9, 9), 'u1')) > 0; j = int(name[-1])
    olive, teal, dark = [(12, 1068, 255, 1165)], [(700, 880, 830, 930), (1060, 850, 1480, 895), (1000, 905, 1330, 1010)], [(1150, 1085, 1240, 1170), (1360, 1070, 1470, 1165)]; src = {'shrub': (olive, dark, olive)[j % 3], 'tree': (teal, dark, teal)[j % 3], 'hedge': (dark, olive)[j % 2], 'cyp': [(240, 620, 350, 1165), (430, 860, 560, 1165)]}[kind]
    p = L.pool(box(sh, px, *src), *{'cyp': (44, 10)}.get(kind, (20, 7)), n=2500, seed=5, sure=.30); hue = p['col'][np.argsort(p['col'].sum(1))]; lift = {'cyp': 1.15}.get(kind, 1.12); c = np.zeros((H, W, 3), 'f4'); c[:] = hue[len(hue) // 5] * .8
    def tone(x, y): u = np.clip(1 - y / H, 0, 1); i = np.clip((.18 + .62 * u + r.normal(0, .14, len(x))) * len(hue), 0, len(hue) - 1).astype(int); return hue[i] * (lift * (.80 + .50 * u))[:, None]
    if kind == 'cyp':
        way = lambda x, y: (math.pi / 2 + .30 * np.sin(y / 34 / px + 2 * x / W) + r.normal(0, .08, len(x)), np.zeros(len(x))); L.fill(c, need, p, way, tone, r, 3.0, .35, .8)
        for i in range(9): x = W * r.uniform(.25, .75); a = r.uniform(.15, .75) * H; b = min(H, a + r.uniform(.15, .4) * H); t = np.linspace(a, b, 14); stroke(c, np.stack([x + 6 * px * np.sin(t / 30 / px + i), t], -1), r.uniform(1.6, 2.8) * px, [(26, 38, 58), (28, 22, 12), (46, 62, 34)][i % 3], r.randint(1 << 30))
    else: under(c, need, L, p, tone, r, px); leaves(c, need, L, p, tone, r, px, {'shrub': (8, 17), 'tree': (12, 25), 'hedge': (7, 13)}[kind], .72, 1.25)
    foot = np.clip((np.arange(H) / px + y0 + h * .22) / (h * .22), 0, 1)[:, None, None]; c *= 1 - .45 * foot; outline(c, poly, o, px, mask > 0, r, 2.4); return c, [tuple(map(float, q)) for q in poly], [float(x0), float(y0), float(x1), float(y1)]


# ---- the ground -------------------------------------------------------------------------------------------------------
GX, GZ = R.GROUND
LANES = [([(-100, 66), (-60, 69), (-30, 66), (-10, 60), (R.lane(58), 58)], 1.1), ([(R.lane(84), 84), (-14, 87), (-34, 82), (-60, 90), (-100, 86)], 1.2), ([(R.lane(76), 76), (18, 74), (34, 72), (60, 80), (100, 78)], 1.1), ([(-22, 86), (-24, 104), (-40, 124), (-46, 134)], 1.0)]


def ground(L, r, px, gp):
    """Seen from above, gp pixels a metre: fields in furrows, each its own way and colour, hedges dark between them, the lanes."""
    x0, x1, (z0, z1) = -GX, GX, GZ; H, W = int((z1 - z0) * gp), int((x1 - x0) * gp); q = 6; h, w = H // q + 1, W // q + 1; X, Z = np.meshgrid(x0 + (np.arange(w) + .5) * q / gp, z1 - (np.arange(h) + .5) * q / gp); wx = X + .30 * Z + 1.3 * noise(h, w, 26 * gp / q, r); wz = Z - .10 * X + 1.1 * noise(h, w, 26 * gp / q, r)
    seeds = []; rs = np.random.RandomState(31)                # the plan of the fields is the same at every size
    for j, z in enumerate(np.arange(-10, 184, 13)):
        for x in np.arange(-108, 164, 23): seeds.append((x + (j % 2) * 7 + rs.uniform(-6, 6), z + rs.uniform(-1.6, 1.6)))
    seeds = np.float32(seeds); best = np.full((h, w), 1e9, 'f4'); two = best.copy(); who = np.zeros((h, w), 'i4')
    for i, (a, b) in enumerate(seeds): d = np.hypot((wx - a) * .72, wz - b); n = d < best; two = np.where(n, best, np.minimum(two, d)); who[n] = i; best = np.where(n, d, best)
    #            olive           wheat          green          teal           blue           violet blue    grass
    cols = np.float32([(44, 104, 92), (72, 134, 142), (60, 96, 64), (108, 108, 64), (134, 92, 58), (126, 80, 62), (62, 122, 104), (96, 128, 116)]); cols = cols * .72 + cols.mean(0) * .28; k = np.array([rs.randint(len(cols)) for _ in seeds])
    for i in range(1, len(k)):
        while k[i] == k[i - 1] or (i > 10 and k[i] == k[i - 10]): k[i] = rs.randint(len(cols))
    turn = np.array([rs.choice([.12, -.2, 1.45, 1.7, .75, -.8, 1.2, -1.15]) + rs.normal(0, .1) for _ in seeds]); edge = (two - best) / 2; ang = turn[who] + .16 * np.sin(X / 9 + Z / 13); per = np.array([rs.uniform(1.0, 1.7) for _ in seeds])[who]; ph = (-np.sin(ang) * X - np.cos(ang) * Z) / per * 2 * math.pi             # image y runs towards us: z down
    T = cols[k[who]] * (1 + .20 * np.sin(ph) + .22 * noise(h, w, 3.5 * gp / q, r))[..., None]; bump = 1 + .16 * noise(h, w, 14 * gp / q, r); T *= bump[..., None]; close = np.clip((34 - Z) / 14, 0, 1)[..., None]; T = T * (1 - .5 * close) + np.float32((112, 88, 56)) * .5 * close                 # nearest to us it is night blue
    hedge = (np.clip(1.1 - edge / .6, 0, 1) * (.45 + .55 * np.clip((Z - 30) / 25, 0, 1)))[..., None]; T = T * (1 - hedge) + np.float32((44, 46, 26)) * hedge; verge = np.exp(-((edge - 1.1) / .5) ** 2)[..., None] * .5; T = T * (1 - verge) + np.float32((66, 128, 112)) * verge; gy, gx = np.gradient(cv2.GaussianBlur(edge, (0, 0), 1.5)); along = np.arctan2(gx, -gy); ang = np.where(edge < 1.1, along, ang)
    def road(d, a, wide, col):
        nonlocal T, ang
        n = .25 * noise(h, w, 2 * gp / q, r); e = np.clip((wide + n - d) / .35, 0, 1)[..., None]; rut = 1 + .20 * np.cos(d / wide * 5.2); T = T * (1 - e) + np.float32(col) * rut[..., None] * e; s = np.clip(1 - np.abs(d - wide - .45 - n) / .5, 0, 1)[..., None]; T = T * (1 - .75 * s) + np.float32((38, 44, 26)) * .75 * s; ang = np.where(d < wide + .9, a, ang)
    for pts, wide in LANES:
        d = np.full((h, w), 1e9, 'f4'); a = np.zeros((h, w), 'f4'); p = np.float32(pts); s = np.linspace(0, len(p) - 1, 60); p = np.stack([np.interp(s, range(len(p)), cv2.GaussianBlur(p[:, i:i + 1], (1, 1), 0)[:, 0]) for i in (0, 1)], 1); p[1:-1] = (p[:-2] + p[1:-1] * 2 + p[2:]) / 4
        for (a0, b0), (a1, b1) in zip(p[:-1], p[1:]): dx, dz = a1 - a0, b1 - b0; t = np.clip(((X - a0) * dx + (Z - b0) * dz) / (dx * dx + dz * dz), 0, 1); e = np.hypot(X - a0 - t * dx, Z - b0 - t * dz); n = e < d; d = np.where(n, e, d); a = np.where(n, math.atan2(-dz, dx), a)
        road(d, a, wide, (128, 132, 118))
    ln = R.lane(Z); slope = np.gradient(R.lane(np.linspace(0, 100, 101))); sl = np.interp(Z, np.linspace(0, 100, 101), slope); d = np.abs(X - ln) / np.sqrt(1 + sl * sl); d = np.where(Z > 92.5, 99, d); road(d, np.arctan2(-np.ones_like(sl), sl), 1.7, (146, 146, 126)); yard = np.clip(1 - np.hypot((X - 4.2) / 9.5, (Z - 93.5) / 5.0), 0, 1) ** .5; yard = np.clip(yard * 1.6, 0, 1)[..., None]; T = T * (1 - yard) + np.float32((126, 138, 124)) * yard
    # the earth is darker under everything that stands on it
    sh = np.zeros((h, w), 'f4'); spot = [(x, z, ww * 1.05, .8 + ww * .16) for _, x, z, s, f, ww in R.props() if ww > .8] + [(-6.0, 26.0, 6.6, 2.6)]
    for n, z, th, puff, way, p in R.LAYERS[4:-1]: xs = [v[0] for v in p]; a, b = (min(xs) - R.CX) / R.F * z, (max(xs) - R.CX) / R.F * z; spot.append(((a + b) / 2, z + th / 2, (b - a) / 2 + .4, 1.0 + th / 2))
    for a, b, rx, rz in spot: sh = np.maximum(sh, np.clip(1.5 - np.maximum(np.abs(X - a) / rx, 0) ** 2 - ((Z - b) / rz) ** 2, 0, 1))
    T *= 1 - .52 * sh[..., None]; mist = np.clip((Z - 92) / 62, 0, 1)[..., None] * .55; T = T * (1 - mist) + np.float32((128, 78, 46)) * mist; T = np.float32(T)
    c = cv2.resize(T, (W, H), interpolation=cv2.INTER_LINEAR); c2, s2 = np.float32(np.cos(ang)), np.float32(np.sin(ang)); src = box(L.img.shape[:2], px, (12, 890, 175, 1050), (580, 885, 700, 965), (700, 1095, 850, 1175), (900, 760, 1090, 880), (1130, 750, 1480, 830)); p = L.pool(src, 34, 9, 7000, sure=.45)
    g = lambda a, x, y: look(a, x / q - .5, y / q - .5); way = lambda x, y: (np.arctan2(g(s2, x, y), g(c2, x, y)) + r.normal(0, .09, len(x)), np.zeros(len(x))); tone = lambda x, y: g(T, x, y) * (1 + r.normal(0, .13, len(x)))[:, None]; full = np.ones((H, W), bool); k = gp / 30 / (px / 2)
    L.fill(c, full, p, way, tone, r, 1.9, .16, k * .74, 1.15, order=lambda x, y: y + r.uniform(-60, 60, len(y)))
    a, b, e, f = R.NEAR; i, j = int((z1 - f) * gp), int((a - x0) * gp); fine = cv2.resize(c[i:i + int((f - e) * gp), j:j + int((b - a) * gp)], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC); h2, w2 = fine.shape[:2]; low = cv2.GaussianBlur(fine, (0, 0), 3 * gp / 15); m = 1.2 * gp; need = np.zeros((h2, w2), bool); need[int(m):int(h2 - m), int(m):int(w2 - m)] = True
    way2 = lambda x, y: way(x / 2 + j, y / 2 + i); tone2 = lambda x, y: low[y, x] * (1 + r.normal(0, .10, len(x)))[:, None]; L.fill(fine, need, p, way2, tone2, r, 2.2, .16, k * .74, 1.15, order=lambda x, y: y + r.uniform(-60, 60, len(y))); return c, fine
