"""Paints what The Starry Night needs, once:   python studio/walkin/bake_night.py SCAN.jpg OUTDIR [--px 2]        (--fetch SCAN.jpg first gets the scan)
Each layer keeps the scan where the picture shows it; behind other things, over the top edge and down to the ground new strokes are laid,
each one the colour of a stroke he put there, running the way his run. The star is taken out of the sky and becomes its own thing."""
import json, math, os, sys, time, urllib.parse, urllib.request
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import village as R
from lift import Lift
from bake_sky import paint_sky, field, stars
from bake_land import layer, plant, ground, spread, GX, GZ

UA = {'User-Agent': 'CloseQuartersCoverArt/1.0 (https://closequarters.vip) python-urllib/3'}


def fetch(out, width=3840):
    q = urllib.parse.urlencode(dict(action='query', titles=R.FILE, prop='imageinfo', iiprop='url|extmetadata', iiurlwidth=width, format='json')); op = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
    ii = next(iter(json.loads(op('https://commons.wikimedia.org/w/api.php?' + q))['query']['pages'].values()))['imageinfo'][0]; lic = ii['extmetadata']['LicenseShortName']['value']
    if 'public domain' not in lic.lower(): sys.exit('not public domain: ' + lic)
    with open(out, 'wb') as f: f.write(op(ii.get('thumburl') or ii['url']))
    im = cv2.imread(out); print('scan', im.shape, lic); assert im.shape[1] >= 1900 and abs(im.shape[1] / im.shape[0] - R.W / R.H) < .02


def dab(img, pts, width, col, r, alpha=None):
    """One loaded touch of a flat brush: bristles side by side, light on one flank, a dark furrow on the other."""
    p = np.asarray(pts, 'f4'); t = np.gradient(p, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-6; k = max(3, int(round(width / 1.6))); L = len(p); prof = np.sin(np.pi * np.linspace(.12, .96, L)) ** .45; base = r.normal(0, 5, 3)
    for i in range(k):
        f = i / (k - 1) - .5; q = p + n * (f * width * prof)[:, None]; a, b = sorted((r.randint(0, max(1, L // 4)), L - r.randint(0, max(1, L // 4)))); q = q[a:max(b, a + 2)]
        c = np.asarray(col) + base + (13 if f > .3 else -20 if f < -.38 else 0) + r.normal(0, 7); pts_ = [np.int32(np.round(q * 16))]; cv2.polylines(img, pts_, False, [float(z) for z in np.clip(c, 0, 255)], 2, cv2.LINE_AA, 4)
        if alpha is not None: cv2.polylines(alpha, pts_, False, 255, 2, cv2.LINE_AA, 4)


def poly_mask(h, w, poly, org, px): m = np.zeros((h, w), 'u1'); cv2.fillPoly(m, [np.int32(np.round((np.float32(poly) - org) * px))], 1); return m > 0


def bake(scan, out, px):
    os.makedirs(out, exist_ok=True); r = np.random.RandomState(9); t0 = time.time(); say = lambda n: print('%-10s %4d s' % (n, time.time() - t0), flush=True); img = cv2.imread(scan); img = cv2.resize(img, (round(R.W * px), round(R.H * px)), interpolation=cv2.INTER_AREA if img.shape[1] > R.W * px else cv2.INTER_CUBIC).astype('f4')
    # the frayed rim of the canvas is not part of the night
    A = lambda n, x: cv2.imwrite(os.path.join(out, n + '.png'), np.clip(x, 0, 255).astype('u1')); h, w = img.shape[:2]; inn = np.zeros((h, w), bool); inn[round(15 * px):h - round(20 * px), round(24 * px):w - round(20 * px)] = True
    masks = {n: poly_mask(h, w, p, (0, 0), px) for n, *_, p in R.LAYERS}; order = [l[0] for l in sorted(R.LAYERS, key=lambda l: -l[1])]; sample = lambda x, y: img[min(h - 1, max(0, int(y * px))), min(w - 1, max(0, int(x * px)))]; L = Lift(img, px)
    # ---- the layers
    index = {}
    for n, z, th, puff, way, poly in R.LAYERS:
        p = np.float32(poly); x0, y0 = np.floor(p.min(0)) - 6; x1, y1 = np.ceil(p.max(0)) + 6; o = np.float32([x0, y0]); H, W = round((y1 - y0) * px), round((x1 - x0) * px); m = poly_mask(H, W, poly, o, px); front = np.zeros((h, w), bool)
        for q in order[order.index(n) + 1:]: front |= masks[q] if q != 'church' else cv2.dilate(masks[q].astype('u1'), np.ones((round(13 * px) | 1,) * 2, 'u1')) > 0
        front = cv2.dilate(front.astype('u1'), np.ones((5, 5), 'u1')) > 0; M = np.float32([[1, 0, -x0 * px], [0, 1, -y0 * px]]); see = cv2.warpAffine((masks[n] & ~front & inn).astype('u1'), M, (W, H)) > 0; im = cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
        need = cv2.dilate(m.astype('u1'), np.ones((9, 9), 'u1')).astype(bool) & ~see; A('l_' + n, layer(L, n, im, masks[n] & ~front & inn, see, need, o, way, poly, r, px)); index[n] = [float(x0), float(y0), float(x1), float(y1)]
    kit = {}
    for n in R.KIT: c, poly, b = plant(L, n, r, px); A('l_' + n, c); kit[n] = [poly, b]
    json.dump(kit, open(os.path.join(out, 'kit.json'), 'w'))
    say('layers')
    # ---- the sky, with the star gone
    x0, y0, x1, y1 = R.CANVAS; near = np.zeros((h, w), 'u1')
    for q in masks.values(): near |= q.astype('u1')
    sx, sy, sr = R.STAR; cv2.circle(near, (round(sx * px), round(sy * px)), round((sr + 2) * px), 1, -1); see0 = (cv2.dilate(near, np.ones((round(7 * px) | 1,) * 2, 'u1')) == 0) & inn; A('sky', paint_sky(img, px, see0, r)); say('sky')
    # which way it flows: his strokes where we can read them, told apart from their opposite by the wind
    q = 4; s = cv2.imread(os.path.join(out, 'sky.png'), 0); s = cv2.resize(s, (int((x1 - x0) / q * 2), int((y1 - y0) / q * 2)), interpolation=cv2.INTER_AREA).astype('f4'); gx, gy = cv2.Sobel(s, cv2.CV_32F, 1, 0), cv2.Sobel(s, cv2.CV_32F, 0, 1); g = lambda a: cv2.GaussianBlur(a, (0, 0), 7); xx, yy, xy = g(gx * gx), g(gy * gy), g(gx * gy)
    an = .5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2; coh = np.hypot(xx - yy, 2 * xy) / (xx + yy + 1e-3); u, v = np.cos(an), np.sin(an); X, Y = np.meshgrid(x0 + (np.arange(s.shape[1]) + .5) * q / 2, y0 + (np.arange(s.shape[0]) + .5) * q / 2); fu, fv = field(X, Y); sg = np.sign(u * fu + v * fv); sg[sg == 0] = 1; k = np.clip(coh * 1.6, 0, 1) * np.clip(np.abs(u * fu + v * fv) * 1.5 - .3, 0, 1); hal = np.zeros_like(k)
    for a, b, rr in stars() + [R.MOON]: hal = np.maximum(hal, np.exp(-(np.hypot(X - a, Y - b) / (rr * 1.05)) ** 6))
    k = k * (1 - hal); u, v = u * sg * k + fu * (1 - k), v * sg * k + fv * (1 - k); u, v = cv2.GaussianBlur(u, (0, 0), 3), cv2.GaussianBlur(v, (0, 0), 3); sp = np.ones_like(u)
    for a, b, rr in stars() + [R.MOON]: d = np.hypot(X - a, Y - b) / rr; sp *= 1 - np.exp(-(d / .30) ** 2)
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
    # ---- the ground, and the picture with that ground round it: what the ground shows while we stand before the picture
    gp = 15 * px; g, fine = ground(L, np.random.RandomState(12), px, gp); A('ground', g); A('near', fine); say('ground'); H, W = h + round(R.PAD[1] * px), w + 2 * round(R.PAD[0] * px); X, Y = np.meshgrid((np.arange(W) + .5) / px - R.PAD[0], (np.arange(H) + .5) / px); Z = R.F * R.EYE / np.maximum(Y - R.CY, 1); u, v = ((X - R.CX) / R.F * Z + GX) * gp, (GZ[1] - Z) * gp; big = cv2.remap(g, np.float32(u), np.float32(v), cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE); M = np.float32([[1, 0, R.PAD[0] * px], [0, 1, 0]])
    from lift import noise
    d = cv2.distanceTransform(inn.astype('u1'), cv2.DIST_L2, 5) / px; e = np.clip((d - 9 - 9 * noise(h, w, 16 * px, r)) / 4, 0, 1).astype('f4'); e[:round(R.CY * px)] = 1; e = cv2.warpAffine(e, M, (W, H))[..., None]; A('scan', cv2.warpAffine(img, M, (W, H), borderMode=cv2.BORDER_REPLICATE) * e + big * (1 - e))
    # his windows' yellow, for the church's doors
    g = np.zeros((500, 500, 3), 'f4'); g[:] = (40, 190, 235)
    for i in range(700): x, y = r.uniform(0, 500, 2); f = math.atan2(y - 250, x - 250) + 1.571; q = np.linspace(-1, 1, 6) * r.uniform(12, 26); dab(g, np.stack([x + q * math.cos(f), y + q * math.sin(f)], -1), r.uniform(7, 14), sample(sx + (x - 250) / 6, sy + (y - 250) / 6) * [.8, 1.08, 1.12], r)
    A('glow', g); A('dark', cv2.resize(img[round(900 * px):round(1100 * px), round(300 * px):round(500 * px)], (600, 600))); json.dump(index, open(os.path.join(out, 'index.json'), 'w')); say('all')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == '--fetch': fetch(a[1])
    else: bake(a[0], a[1], float(a[a.index('--px') + 1]) if '--px' in a else 2.0)
