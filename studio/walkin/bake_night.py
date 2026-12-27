"""Paints what The Starry Night needs, once:   python studio/walkin/bake_night.py SCAN.jpg OUTDIR [--px 2]        (--fetch SCAN.jpg first gets the scan)
Each layer keeps the scan where the picture shows it; behind other things, over the top edge and down to the ground new strokes are laid,
each one the colour of a stroke he put there, running the way his run. The star is taken out of the sky and becomes its own thing."""
import json, math, os, sys, time, urllib.parse, urllib.request
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import village as R

UA = {'User-Agent': 'CloseQuartersCoverArt/1.0 (https://closequarters.vip) python-urllib/3'}


def fetch(out, width=3840):
    q = urllib.parse.urlencode(dict(action='query', titles=R.FILE, prop='imageinfo', iiprop='url|extmetadata', iiurlwidth=width, format='json')); op = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
    ii = next(iter(json.loads(op('https://commons.wikimedia.org/w/api.php?' + q))['query']['pages'].values()))['imageinfo'][0]; lic = ii['extmetadata']['LicenseShortName']['value']
    if 'public domain' not in lic.lower(): sys.exit('not public domain: ' + lic)
    with open(out, 'wb') as f: f.write(op(ii.get('thumburl') or ii['url']))
    im = cv2.imread(out); print('scan', im.shape, lic); assert im.shape[1] >= 1900 and abs(im.shape[1] / im.shape[0] - R.W / R.H) < .02


MORE = [(330, -470, 270, 1), (1180, -760, 340, 1), (-230, -1050, 260, 1)]                 # swirls of the sky over the top edge: ours, his strokes


def field(x, y):
    """The way the paint runs at picture point(s) x, y (unit vectors): round every star, the moon and the two swirls, and along the wind elsewhere."""
    u = np.ones_like(x) * 1.0; v = .28 * np.sin(x / 190 + .6) + .10 * np.sin(y / 90)
    more = MORE
    for a, b, r, k in [(*s, 1) for s in R.STARS] + [(*R.MOON, 1)] + R.SWIRLS + more:
        dx, dy = x - a, y - b; d = np.hypot(dx, dy) + 1e-3; w = np.exp(-(d / (r * 1.05)) ** 4) * 6; inw = .35 if (a, b, r, k) in R.SWIRLS + more else 0; u = u + w * k * (dy / d - inw * dx / d); v = v + w * k * (-dx / d - inw * dy / d)
    n = np.hypot(u, v) + 1e-6; return u / n, v / n


_grid = {}
def flow(x, y):
    """field(), looked up (a stroke asks for it seven times)."""
    if not _grid: X, Y = np.meshgrid(np.arange(R.CANVAS[0] - 100, R.CANVAS[2] + 100, 4.), np.arange(R.CANVAS[1] - 100, R.CANVAS[3] + 100, 4.)); _grid['f'] = field(X, Y)
    u, v = _grid['f']; i, j = min(u.shape[0] - 1, max(0, int((y[0] - R.CANVAS[1] + 100) / 4))), min(u.shape[1] - 1, max(0, int((x[0] - R.CANVAS[0] + 100) / 4))); return u[i, j:j + 1], v[i, j:j + 1]


def dab(img, pts, width, col, r, alpha=None):
    """One loaded touch of a flat brush: bristles side by side, light on one flank, a dark furrow on the other."""
    p = np.asarray(pts, 'f4'); t = np.gradient(p, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-6; k = max(3, int(round(width / 1.6))); L = len(p); prof = np.sin(np.pi * np.linspace(.12, .96, L)) ** .45; base = r.normal(0, 5, 3)
    for i in range(k):
        f = i / (k - 1) - .5; q = p + n * (f * width * prof)[:, None]; a, b = sorted((r.randint(0, max(1, L // 4)), L - r.randint(0, max(1, L // 4)))); q = q[a:max(b, a + 2)]
        c = np.asarray(col) + base + (13 if f > .3 else -20 if f < -.38 else 0) + r.normal(0, 7); pts_ = [np.int32(np.round(q * 16))]; cv2.polylines(img, pts_, False, [float(z) for z in np.clip(c, 0, 255)], 2, cv2.LINE_AA, 4)
        if alpha is not None: cv2.polylines(alpha, pts_, False, 255, 2, cv2.LINE_AA, 4)


def trail(x, y, length, way, r, px, n=7):
    """A short curve through (x, y) that follows the paint."""
    p = [(x, y)]; h = length / n
    for _ in range(n): u, v = way(np.float32([p[-1][0]]), np.float32([p[-1][1]])); p.append((p[-1][0] + float(u[0]) * h, p[-1][1] + float(v[0]) * h))
    p = np.float32(p); return p - (p[-1] - p[0]) / 2


def spread(c, k, s):
    """The known colours carried on into the unknown."""
    q = 6; a = cv2.resize(np.where(k[..., None], c, 0).astype('f4'), None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA); b = cv2.resize(k.astype('f4'), None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_AREA); o, d = np.zeros_like(a), np.zeros_like(b)
    for j, m in enumerate((s, s * 3, s * 9, s * 30)): e = 1e-3 ** j; o += e * cv2.GaussianBlur(a, (0, 0), m / q); d += e * cv2.GaussianBlur(b, (0, 0), m / q)
    return cv2.resize(o / (d[..., None] + 1e-20), (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR)


def cover(img, need, org, px, way, r, size=(26, 5.5), pal=None, dens=1.0, tint=None):
    """Lays strokes over every spot of `need`. org: the picture point of img[0, 0]; pal(x, y): the colour of a stroke there."""
    ys, xs = np.nonzero(cv2.resize(need.astype('u1'), None, fx=1 / 8, fy=1 / 8, interpolation=cv2.INTER_NEAREST)); m = int(len(xs) * 64 / (px * px) / (size[0] * size[1]) * 4.2 * dens); pick = r.randint(0, max(1, len(xs)), m)
    for i in pick:
        if not len(xs): break
        x, y = (xs[i] * 8 + r.uniform(0, 8)) / px + org[0], (ys[i] * 8 + r.uniform(0, 8)) / px + org[1]; l, w = size[0] * r.uniform(.65, 1.4), size[1] * r.uniform(.7, 1.35); dab(img, (trail(x, y, l, way, r, px) - org) * px, w * px, pal(x, y), r)


def poly_mask(h, w, poly, org, px): m = np.zeros((h, w), 'u1'); cv2.fillPoly(m, [np.int32(np.round((np.float32(poly) - org) * px))], 1); return m > 0


def bake(scan, out, px):
    os.makedirs(out, exist_ok=True); r = np.random.RandomState(9); t0 = time.time(); say = lambda n: print('%-10s %4d s' % (n, time.time() - t0), flush=True); img = cv2.imread(scan); img = cv2.resize(img, (round(R.W * px), round(R.H * px)), interpolation=cv2.INTER_AREA if img.shape[1] > R.W * px else cv2.INTER_CUBIC).astype('f4')
    # the frayed rim of the canvas is not part of the night
    A = lambda n, x: cv2.imwrite(os.path.join(out, n + '.png'), np.clip(x, 0, 255).astype('u1')); h, w = img.shape[:2]; inn = np.zeros((h, w), bool); inn[round(15 * px):h - round(10 * px), round(24 * px):w - round(20 * px)] = True
    masks = {n: poly_mask(h, w, p, (0, 0), px) for n, *_, p in R.LAYERS}; order = [l[0] for l in sorted(R.LAYERS, key=lambda l: -l[1])]; sample = lambda x, y: img[min(h - 1, max(0, int(y * px))), min(w - 1, max(0, int(x * px)))]
    ways = {'h': lambda x, y: (np.ones_like(x), .22 * np.sin(x / 60 + y / 25)), 'v': lambda x, y: (.28 * np.sin(y / 34 + x / 50), -np.ones_like(x)), 'c': lambda x, y: (np.cos(np.floor(x / 34) * 2.1 + (x % 34) / 14), np.sin(np.floor(x / 34) * 2.1 + (x % 34) / 14 + y / 20))}
    # ---- the layers
    index = {}
    for n, z, th, puff, way, poly in R.LAYERS:
        p = np.float32(poly); x0, y0 = np.floor(p.min(0)) - 6; x1, y1 = np.ceil(p.max(0)) + 6; o = np.float32([x0, y0]); H, W = round((y1 - y0) * px), round((x1 - x0) * px); m = poly_mask(H, W, poly, o, px); front = np.zeros((h, w), bool)
        for q in order[order.index(n) + 1:]: front |= masks[q]
        front = cv2.dilate(front.astype('u1'), np.ones((5, 5), 'u1')) > 0; M = np.float32([[1, 0, -x0 * px], [0, 1, -y0 * px]]); see = cv2.warpAffine((masks[n] & ~front & inn).astype('u1'), M, (W, H)) > 0; im = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
        ys, xs = np.nonzero(see); far = spread(im, see, 14 * px); need = cv2.dilate(m.astype('u1'), np.ones((9, 9), 'u1')).astype(bool) & ~see; c = np.where(need[..., None], far, im); tree = np.c_[xs, ys]
        def pal(x, y):
            """A colour he used in this thing, near this height, moved a little towards what is next to the gap."""
            i = min((r.randint(len(tree)) for _ in range(6)), key=lambda i: abs(tree[i][1] / px + y0 - y) + .25 * abs(tree[i][0] / px + x0 - x)); a = im[tree[i][1], tree[i][0]]; b = far[min(H - 1, max(0, int((y - y0) * px))), min(W - 1, max(0, int((x - x0) * px)))]; return .7 * a + .3 * b
        cover(c, need, o, px, ways[way], r, {'h': (30, 5), 'v': (30, 5), 'c': (18, 5)}[way], pal); e = cv2.GaussianBlur(cv2.erode(see.astype('u1'), np.ones((5, 5), 'u1')).astype('f4'), (0, 0), 1.2)[..., None]; c = im * e + c * (1 - e); A('l_' + n, c); index[n] = [float(x0), float(y0), float(x1), float(y1)]
    say('layers')
    # ---- the sky, with the star gone
    x0, y0, x1, y1 = R.CANVAS; o = np.float32([x0, y0]); H, W = round((y1 - y0) * px), round((x1 - x0) * px); near = np.zeros((h, w), 'u1')
    for q in masks.values(): near |= q.astype('u1')
    sx, sy, sr = R.STAR; cv2.circle(near, (round(sx * px), round(sy * px)), round((sr + 2) * px), 1, -1); see0 = (cv2.dilate(near, np.ones((round(7 * px) | 1,) * 2, 'u1')) == 0) & inn; M = np.float32([[1, 0, -x0 * px], [0, 1, -y0 * px]]); see = cv2.warpAffine(see0.astype('u1'), M, (W, H)) > 0; im = cv2.warpAffine(img, M, (W, H)); far = spread(im, see, 20 * px); c = np.where(see[..., None], im, far)
    dark = [(620, 105, 850, 165), (680, 18, 800, 60), (420, 105, 600, 150), (720, 60, 840, 110)]; light = [(620, 220, 930, 300), (600, 430, 900, 500), (960, 470, 1090, 640), (40, 330, 200, 420)]; vort = [m[:3] for m in MORE]; mean = lambda bs: np.mean([img[int(b[1] * px):int(b[3] * px), int(b[0] * px):int(b[2] * px)].reshape(-1, 3).mean(0) for b in bs], 0); md, ml = mean(dark), mean(light)
    def pal(x, y):
        inside = 0 <= x <= R.W and 0 <= y <= 900
        if inside:
            for a, b, q in R.STARS:                                        # a ring that goes on behind the cypress: the same ring, from its other side
                d = math.hypot(x - a, y - b)
                if d < q * 1.15 and (a, b) != (sx, sy):
                    for _ in range(20):
                        f = r.uniform(0, 6.283); i, j = int((b + d * math.sin(f) - y0) * px), int((a + d * math.cos(f) - x0) * px)
                        if see[i, j]: return im[i, j]
            for _ in range(8):
                a, b = x + r.normal(0, 55), y + r.normal(0, 40); i, j = int((b - y0) * px), int((a - x0) * px)
                if 0 <= i < H and 0 <= j < W and see[i, j] and math.hypot(a - sx, b - sy) > sr: return im[i, j]
            return far[int((y - y0) * px), int((x - x0) * px)]
        g = max([0] + [math.exp(-((math.hypot(x - a, y - b) / q) ** 4)) * (.5 + .5 * math.cos(math.hypot(x - a, y - b) / q * 7 - math.atan2(y - b, x - a))) for a, b, q in vort] + [.28 * max(0, math.sin(y / 150 + 1.1 * math.sin(x / 260))) ** 3]); b = (light if r.uniform() < g else dark)[r.randint(4)]
        return .42 * sample(r.uniform(b[0], b[2]), r.uniform(b[1], b[3])) + .55 * (md + (ml - md) * g)
    cover(c, ~cv2.erode(see.astype('u1'), np.ones((5, 5), 'u1')).astype(bool), o, px, flow, r, (50, 8.5), pal, 1.0); e = cv2.GaussianBlur(cv2.erode(see.astype('u1'), np.ones((round(6 * px) | 1,) * 2, 'u1')).astype('f4'), (0, 0), 1.5 * px)[..., None]; c = im * e + c * (1 - e)
    rim = np.zeros((H, W), 'u1'); a, b = lambda v: round((v - x0) * px), lambda v: round((v - y0) * px); rim[b(-6):b(34), a(-10):a(1510)] = 1; rim[b(-10):b(700), a(4):a(44)] = 1; rim[b(-10):b(600), a(1462):a(1500)] = 1; loc = c.copy()       # a few strokes across the old edge
    cover(c, rim > 0, o, px, flow, r, (34, 7), lambda x, y: loc[min(H - 1, int((y + r.uniform(0, 26) * (y < 40) - y0) * px)), int((min(1470, max(34, x)) - x0) * px)], .55); A('sky', c); say('sky')
    # which way it flows: his strokes where we can read them, told apart from their opposite by the wind
    q = 4; s = cv2.imread(os.path.join(out, 'sky.png'), 0); s = cv2.resize(s, (int((x1 - x0) / q * 2), int((y1 - y0) / q * 2)), interpolation=cv2.INTER_AREA).astype('f4'); gx, gy = cv2.Sobel(s, cv2.CV_32F, 1, 0), cv2.Sobel(s, cv2.CV_32F, 0, 1); g = lambda a: cv2.GaussianBlur(a, (0, 0), 7); xx, yy, xy = g(gx * gx), g(gy * gy), g(gx * gy)
    an = .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2; coh = np.hypot(xx - yy, 2 * xy) / (xx + yy + 1e-3); u, v = np.cos(an), np.sin(an); X, Y = np.meshgrid(x0 + (np.arange(s.shape[1]) + .5) * q / 2, y0 + (np.arange(s.shape[0]) + .5) * q / 2); fu, fv = field(X, Y); sg = np.sign(u * fu + v * fv); sg[sg == 0] = 1; k = np.clip(coh * 1.6, 0, 1) * np.clip(np.abs(u * fu + v * fv) * 1.5 - .3, 0, 1); hal = np.zeros_like(k)
    for a, b, rr in R.STARS + [R.MOON]: hal = np.maximum(hal, np.exp(-(np.hypot(X - a, Y - b) / (rr * 1.05)) ** 6))
    k = k * (1 - hal); u, v = u * sg * k + fu * (1 - k), v * sg * k + fv * (1 - k); u, v = cv2.GaussianBlur(u, (0, 0), 3), cv2.GaussianBlur(v, (0, 0), 3); sp = np.ones_like(u)
    for a, b, rr in R.STARS + [R.MOON]: d = np.hypot(X - a, Y - b) / rr; sp *= 1 - np.exp(-(d / .30) ** 2)
    np.save(os.path.join(out, 'flow.npy'), np.stack([u * sp, v * sp], -1).astype('f4'))
    # ---- the star itself: his strokes, laid again one by one in five rings that can turn apart
    S = 1400; k = S / (2 * 1.12 * sr); lim = [(0, .20), (.15, .40), (.36, .62), (.58, .82), (.78, 1.04)]
    for i, (a, b) in enumerate(lim):
        rgb, al = np.zeros((S, S, 3), 'f4'), np.zeros((S, S), 'u1'); n = int(150 + 1500 * (b * b - a * a)) if i else 260
        for j in range(n):
            d = math.sqrt(r.uniform(a * a, b * b)); f = r.uniform(0, 6.283); arc = min(2.4, r.uniform(16, 34) / max(6, d * sr)); g = np.linspace(f - arc / 2, f + arc / 2, 9); dd = d * (1 + r.normal(0, .012)); col = sample(sx + d * sr * math.cos(f), sy + d * sr * math.sin(f)).copy()
            if d > .8 and col.mean() < 105: continue                    # the dark night between the last strokes is not the star's
            dab(rgb, np.stack([S / 2 + dd * sr * k * np.cos(g), S / 2 + dd * sr * k * np.sin(g)], -1), r.uniform(4.2, 7.5) * k, col * 1.04 + 4, r, al)
        far = spread(rgb, al > 128, 10); cv2.imwrite(os.path.join(out, 'star%d.png' % i), np.dstack([np.clip(np.where((al > 100)[..., None], rgb, far), 0, 255), al]).astype('u1'))
    say('star')
    # ---- the ground, 1 px = 1/GP m
    GP = 18 if px < 1.5 else 30; x0, x1, z0, z1 = -80, 80, 1.6, 164; H, W = int((z1 - z0) * GP), int((x1 - x0) * GP); src = [(705, 1095, 845, 1180), (560, 895, 640, 960), (20, 960, 170, 1040), (700, 1130, 860, 1185)]; path = [(1385, 860, 1480, 900), (850, 885, 930, 900), (1100, 700, 1180, 725)]; g = np.zeros((H, W, 3), 'f4'); g[:] = (62, 50, 34); lane = R.lane
    big = sorted(int(v) for v in r.randint(0, H, int(H * W / 75)))       # from the far end to us, so the near strokes lie on top
    for y in big:
        x = r.uniform(0, W); X, Z = x0 + x / GP, z1 - y / GP; on = abs(X - lane(Z)) + r.normal(0, .35) < 1.5 and 4 < Z < 92; furrow = math.sin(Z * 2.1 + .35 * math.sin(X * .22)); b = (path if on else src)[r.randint(3) if on else r.choice(4, p=[.4, .2, .2, .2])]; l = r.uniform(.7, 1.7) * GP
        a = (-1.45 + .3 * math.sin(Z * .1) if on else .22 * math.sin(X * .22 + Z * .1)) + r.normal(0, .12); q = np.linspace(-.5, .5, 6) * l; dab(g, np.stack([x + q * math.cos(a), y + q * math.sin(a) + .05 * l * np.sin(q / l * 6)], -1), r.uniform(.13, .24) * GP, sample(r.uniform(b[0], b[2]), r.uniform(b[1], b[3])) * (.62 if on else .84 + .30 * furrow), r)
    A('ground', g); say('ground')
    # his windows' yellow, for the church's doors
    g = np.zeros((500, 500, 3), 'f4'); g[:] = (40, 190, 235)
    for i in range(700): x, y = r.uniform(0, 500, 2); f = math.atan2(y - 250, x - 250) + 1.571; q = np.linspace(-1, 1, 6) * r.uniform(12, 26); dab(g, np.stack([x + q * math.cos(f), y + q * math.sin(f)], -1), r.uniform(7, 14), sample(sx + (x - 250) / 6, sy + (y - 250) / 6) * [.8, 1.08, 1.12], r)
    A('glow', g); A('dark', cv2.resize(img[round(900 * px):round(1100 * px), round(300 * px):round(500 * px)], (600, 600))); A('scan', cv2.resize(img, (3000, 2376))); json.dump(index, open(os.path.join(out, 'index.json'), 'w')); say('all')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == '--fetch': fetch(a[1])
    else: bake(a[0], a[1], float(a[a.index('--px') + 1]) if '--px' in a else 2.0)
