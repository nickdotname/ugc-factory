"""The sung words, made of the same stuff as the world they hang in: stitched on a felt patch, leaded, bent out of neon on a tin plate,
cut from card, rolled out of plasticine, laid on with a full brush, printed from a block, painted on the wall of the real room.

They hang between the place and the people, so the two always dance in front of them. `Sheet` lays a handful out as large as it fits;
`put` gives each word at a moment: it arrives the way its stuff is worked, and it is there on the frame it is sung."""
import math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from .hand import blur, noise, ss
from .people import art
from . import stuff as S, sets as Q
from lyrics import WEAK
FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts')
FACE = dict(oil='BagelFatOne-Regular.ttf', glass='GermaniaOne-Regular.ttf', thread='BagelFatOne-Regular.ttf', clay='BagelFatOne-Regular.ttf', paper='Anton-Regular.ttf', neon='TitanOne-Regular.ttf', wood='TitanOne-Regular.ttf', real='PermanentMarker-Regular.ttf')
# letters, second colour (the word that matters), backing: per material, per palette of its place
INK = dict(oil=[('fff3cf', 'ffd23d', '1b2a5a'), ('fff0dc', 'ffe14f', '3b1450'), ('fff8dc', 'ffd94a', '0b2348')], glass=[('fff2c4', 'ffcf3a', '0d0d14'), ('fff4d2', 'ffd257', '0d0d14'), ('ffeebc', 'ffc23a', '0d0d14')], thread=[('fff4dc', 'ff7a55', '3a2a5e'), ('fff0dc', '7fe0d2', '7a2444'), ('fff6e2', 'ffcf4a', '0f5a52')],
           clay=[('fffaf0', 'ffe14a', 'd8402f'), ('fffaf0', 'ffd84a', '6a3aa0'), ('fffaf0', 'fff07a', '1f6fb5')], paper=[('fffdf4', 'ffd23d', '2f2260'), ('fffdf4', 'ffd86a', '18244a'), ('fffdf4', 'ffd23d', '3a2060')], neon=[((1, .30, .62), (.30, .92, 1), '141019'), ((1, .52, .25), (.35, .75, 1), '141019'), ((.35, 1, .78), (1, .42, .60), '141019')],
           wood=[('1d2338', 'cf3322', 'fbf3df'), ('1f3a3f', 'd9502a', 'fff6e2'), ('27325f', 'c2452e', 'fdf5ea')], real=[('22242c', 'c8321f', None), ('d6301c', 'd6301c', None), ('22242c', 'c8321f', None)])       # house paint: dark on a light wall, red where the wall is half dark
clean = lambda w: w.strip('.,!?"').strip()


PAD = 90                                                       # room round a word for its patch, its glow and its shadow
def mask(txt, face, size):
    """The word as a mask with a letter number a pixel, and where its foot is."""
    f = ImageFont.truetype(os.path.join(FONTS, face), int(size)); w = int(f.getlength(txt)) + 2 * PAD; h = int(size * 1.5) + 2 * PAD - 30; m = np.zeros((h, w), np.float32); reg = np.zeros((h, w), np.uint8); base = int(size * 1.08) + PAD - 15
    for i, c in enumerate(txt):
        im = Image.new('L', (w, h)); ImageDraw.Draw(im).text((PAD + f.getlength(txt[:i + 1]) - f.getlength(c), base), c, font=f, fill=255, anchor='ls'); a = np.asarray(im, np.float32) / 255; reg[a > .5] = 2 + i; m = np.maximum(m, a)
    return m, reg, base


def cap(face): f = ImageFont.truetype(os.path.join(FONTS, face), 200); b = f.getbbox('H', anchor='ls'); return -b[1] / 200.


def make(mat, txt, size, strong, pal, seed=0):
    """(RGB, cover[, glow]), the foot of the letters: one word in its stuff."""
    m, reg, base = mask(txt, FACE[mat], size); h, w = m.shape; c1, c2, bk = INK[mat][pal]; col = c2 if strong else c1; grow = lambda r: np.clip((blur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r) + 1,) * 2)), 1.2) - .5) * 3 + .5, 0, 1); u = size / 200.
    if mat == 'real':                                                            # house paint on the wall: the wall's grain shows, the brush ran a little dry
        dry = noise(h, w, 3, 40 + seed, 9); a = m * np.clip(1.25 - .9 * np.clip(dry - .62, 0, 1) * 2.4, 0, 1); im = np.ones((h, w, 3), np.float32) * Q.rgb(col) * (.92 + .16 * noise(h, w, 40, 7))[..., None]; return (im, (a * .93).astype(np.float32)), base
    b = grow({'thread': 21, 'oil': 17, 'glass': 9, 'clay': 17, 'paper': 13, 'neon': 24, 'wood': 13}[mat] * u ** .5); ink = np.zeros((h, w, 3), np.float32)
    if mat != 'neon': ink[:] = Q.rgb(bk); ink = ink * (1 - m[..., None]) + Q.rgb(col) * m[..., None]
    if mat == 'neon':
        plate = np.ones((h, w, 3), np.float32) * Q.rgb(bk) * (.8 + .5 * noise(h, w, 60, 3))[..., None]; rim = np.clip(b - blur(b, 3), 0, 1)[..., None] * 1.6; plate = plate + rim * np.array([.30, .28, .40]); f = art(ink, m, np.where(m > .5, 1, 0).astype(np.uint8)); t = S.neon(f, wide=max(4.6, 7.4 * u ** .5), body=0., cols=[(0, 0, 0), col]); out = plate + t[0] + .30 * blur(m, 2)[..., None] * np.array(col, np.float32); halo = t[2] * 1.15
        return (np.clip(out, 0, 1), np.maximum(b, np.clip(t[0].max(-1) - .3, 0, 1)), halo), base
    if mat == 'glass':
        f = art(blur(ink, 2) * (1 + (noise(h, w, 60, seed + 5, .6)[..., None] - .6) * np.array([.25, .6, 1.3], np.float32)), m, reg, 5 + seed); g = S.glass(f, 1.0, gap=int(44 * u ** .5), lead=2.6, glow=1.12); a = np.maximum(b, g[1]); lead = np.array([.06, .06, .08]) + .22 * np.clip(b - cv2.warpAffine(b, np.float32([[1, 0, 2], [0, 1, 3]]), (w, h)), 0, 1)[..., None]; k = blur(m, .8)[..., None]; return (lead * (1 - k) + g[0] * k, a), base
    # the backing first, then the letters on it
    if mat == 'paper':
        lay = lambda c, a: S.paper(art(np.ones((h, w, 3), np.float32) * c, a, (a > .5).astype(np.uint8)), 1., steps=1); p, q = lay(Q.rgb(bk), b), lay(Q.rgb(col), m); sh = cv2.warpAffine(blur(m, 5), np.float32([[1, 0, 5], [0, 1, 9]]), (w, h)); im = p[0] * (1 - .6 * sh)[..., None]; k = q[1][..., None]; return Q.shadowed((im * (1 - k) + q[0] * k, p[1]), 13), base
    fa = art(np.ones((h, w, 3), np.float32) * Q.rgb(bk), b, (b > .5).astype(np.uint8), 11 + seed); fb = art(np.ones((h, w, 3), np.float32) * Q.rgb(col), m, reg, 21 + seed); ang = lambda a: np.full((h, w), a, np.float32)
    if mat == 'thread':
        felt = np.ones((h, w, 3), np.float32) * Q.rgb(bk) * (.72 + .3 * noise(h, w, 2.2, 8) + .2 * noise(h, w, 9, 9))[..., None]; edge = np.abs(blur(b, 1) - .5); d = cv2.distanceTransform((b > .5).astype(np.uint8), cv2.DIST_L2, 5); dash = ss(2.2, 1.2, np.abs(d - 7)) * (np.sin((np.mgrid[0:h, 0:w].sum(0)) * .33) > -.1); felt = felt * (1 - dash[..., None]) + Q.rgb(col) * dash[..., None]
        q = S.thread(fb, 1., k=0., gap=(7.5, None), field=ang(.32), long=.95); k = q[1][..., None]; sh = blur(cv2.warpAffine(q[1], np.float32([[1, 0, 2], [0, 1, 4]]), (w, h)), 3); im = felt * (1 - .5 * sh)[..., None]; return Q.shadowed((im * (1 - k) + q[0] * k, np.maximum(b, q[1])), 9), base
    if mat == 'clay': p, q = S.clay(fa, 1.05, puff=15 * u ** .5, lift=1.), S.clay(fb, 1.05, puff=24 * u ** .5, lift=1.25)
    elif mat == 'oil': p, q = S.oil(fa, 1.05, field=ang(.15), big=1.), S.oil(fb, 1.05, field=ang(-.35), big=.72, tight=True)
    else: kw = dict(line=0.1, reg=(0, 0)); p, q = S.wood(fa, **kw), S.wood(fb, **kw); g = noise(h, w, 3.2, 31, 26); q = (q[0] + .16 * np.clip(g - .6, 0, 1)[..., None], q[1])
    if mat == 'oil': q = (q[0], blur(m, 1.))
    k = q[1][..., None]; sh = blur(cv2.warpAffine(q[1], np.float32([[1, 0, 3], [0, 1, 6]]), (w, h)), 4) if mat != 'wood' else 0 * m; im = p[0] * (1 - .45 * sh)[..., None] * (1 - k) + q[0] * k; o = (im, np.maximum(p[1], q[1]) if mat != 'oil' else p[1])
    return (Q.shadowed(o, 14) if mat != 'wood' else o), base


class Sheet:
    """One handful of words laid out in a box (x0, y0, x1, y1): rows as wide as the box, the word that matters larger."""
    def __init__(s, card, mat, pal, box, seed=0):
        s.t0, s.t1, W_ = card; s.mat, s.pal, s.seed = mat, pal, seed; tx = [clean(w) for w, _ in W_]; tx = [t if mat not in ('paper', 'real', 'glass') else t.upper() if mat != 'glass' else t for t in tx]; ts = [t for _, t in W_]; n = len(tx); face = FACE[mat]; f = ImageFont.truetype(os.path.join(FONTS, face), 200); ln = lambda t: f.getlength(t) / 200.; H_ = cap(face); s.key = (tuple(tx), mat, pal, box)
        big = max(range(n), key=lambda i: (tx[i].lower().strip("'") not in WEAK, len(tx[i]) if len(tx[i]) > 3 else 0, i)); bw, bh = box[2] - box[0], box[3] - box[1]; best = None; gap = .30
        for cut in range(2 ** (n - 1)):                                          # every way to break it into rows; the one that fills the box best
            rows, r = [], [0]
            for i in range(1, n):
                if cut >> (i - 1) & 1: rows.append(r); r = [i]
                else: r.append(i)
            rows.append(r)
            if len(rows) > 3: continue
            sz = [min(bw / (sum(ln(tx[i]) for i in r) + gap * .8 * (len(r) - 1) + .12), 330) for r in rows]; tot = sum(z * H_ for z in sz) + (len(rows) - 1) * 46; k = min(1., (bh - (len(rows) - 1) * 46 * (1 - 1)) / tot); sz = [z * k for z in sz]; ev = min(sz) / max(sz); area = sum(z * H_ * z * sum(ln(tx[i]) for i in r) for z, r in zip(sz, rows)); q = area * (.55 + .45 * ev)
            if best is None or q > best[0]: best = (q, rows, sz)
        _, rows, sz = best; hgt = sum(z * H_ for z in sz) + (len(rows) - 1) * 46; y = box[1] + max(0, (bh - hgt) * .5); s.w = []; cx = (box[0] + box[2]) / 2
        for r, z in zip(rows, sz):
            wd = sum(ln(tx[i]) for i in r) * z + gap * .8 * z * (len(r) - 1); x = cx - wd / 2; y += z * H_
            for i in r: s.w.append(dict(txt=tx[i], t=ts[i], size=z, x=x + ln(tx[i]) * z / 2, y=y, strong=i == big and n > 1, lean=(-1) ** i * (.022 if mat not in ('glass', 'wood', 'real') else 0.), i=i)); x += (ln(tx[i]) + gap * .8) * z
            y += 46
        s.w.sort(key=lambda w: w['i'])

    def put(s, t, beat, store):
        """[(picture, matrix on the 1080 x 1920 plane, glow)] at song time t."""
        out = []
        if not s.t0 - .07 <= t < s.t1: return out
        for w in s.w:
            a = t - w['t'] + .05                                                  # there by the time it is heard
            if a < 0: continue
            key = (s.mat, s.pal, w['txt'], int(w['size']), w['strong'])
            if key not in store:
                if len(store) > 40: store.pop(next(iter(store)))
                o, base = make(s.mat, w['txt'], w['size'], w['strong'], s.pal, len(w['txt'])); store[key] = Q.Piece(o, (0, 0), 1.), base, reach(s.mat, o[1].shape, len(w['txt']))
            p, base, R = store[key]; left = s.t1 - w['t']; q = min(1., a / min(.17, max(.05, .35 * left))); e = 1 - q; k, r, dy, sy = 1., w['lean'], 0., 1.; pic, add = p.pic, p.add; leave = np.clip((s.t1 - t) / .07, 0, 1)
            if s.mat in ('thread', 'oil', 'real') and q < 1: pic = pic.copy(); pic[..., 3] = (pic[..., 3] * np.clip((q * 1.25 - R) * 14, 0, 1)).astype(np.uint8)          # sewn, brushed, painted from left to right
            elif s.mat == 'glass' and q < 1: pic = pic.copy(); g = np.clip((q * 1.3 - R) * 30, 0, 1); pic[..., 3] = (pic[..., 3] * g).astype(np.uint8); pic[..., :3] = np.clip(pic[..., :3] * (1 + .9 * np.clip(1 - (q * 1.3 - R) * 4, 0, 1))[..., None], 0, 255).astype(np.uint8)
            elif s.mat == 'paper': k, r, dy = 1 + .55 * e * e, r + .25 * e * (-1) ** w['i'], -70 * e * e
            elif s.mat == 'clay': z = math.exp(-a * 11) * math.cos(a * 24); sy, k = 1 - .38 * z, 1 + .16 * z
            elif s.mat == 'wood': k = 1 + .16 * e * e
            elif s.mat == 'neon' and a < .10 and left > .4: pic = (pic * np.array([.40, .40, .40, 1.])).astype(np.uint8); add = None if a < .05 else add      # one blink, then lit
            pump = math.exp(-(beat % 1) * 5); k *= 1 + .022 * pump * (1.6 if w['strong'] else 1); r += .008 * math.sin(beat * math.pi / 2 + w['i']); k *= .9 + .1 * leave
            if leave < 1: pic = pic.copy(); pic[..., 3] = (pic[..., 3] * leave).astype(np.uint8); add = None if leave < .6 else add
            h, wd = pic.shape[:2]; c, z = math.cos(r) * k, math.sin(r) * k; M = np.array([[c, -z * sy, 0], [z, c * sy, 0]]); M[:, 2] = np.array([w['x'], w['y'] + dy - w['size'] * .36]) - M[:, :2] @ np.array([wd / 2, base - w['size'] * .36]); out.append((pic, M, add))
        return out


def reach(mat, shape, n):
    """When each pixel of a word is made, 0-1."""
    h, w = shape; X = np.linspace(0, 1, w, dtype=np.float32)[None].repeat(h, 0)
    if mat == 'glass': return (np.floor(X * n * 1.6) / (n * 1.6) * .8 + .2 * noise(h, w, 50, 61)).astype(np.float32)
    return (X * .9 + .1 * noise(h, w, 7, 62, 5 if mat != 'thread' else 1)).astype(np.float32)
