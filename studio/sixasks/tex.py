"""Every surface of the street, drawn here (numpy, PIL): no photographs, no downloads. Tiles are 2 m wide, 1024 px."""
import os
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fonts'); S = 1024


def noise(n, cells, seed, octaves=5, fall=.5, w=None):
    """Tiling smooth noise, 0..1."""
    r = np.random.default_rng(seed); w = w or n; out = np.zeros((n, w), np.float32); a = 1.
    for o in range(octaves):
        c = cells * 2 ** o; cw = max(1, round(c * w / n))
        if c * 2 > n: break
        g = np.pad(r.random((c, cw)).astype(np.float32), 3, mode='wrap'); k = n / c
        yy, xx = np.meshgrid((np.arange(n) + .5) / n * c + 2.5, (np.arange(w) + .5) / w * cw + 2.5, indexing='ij'); out += a * cv2.remap(g, xx.astype(np.float32), yy.astype(np.float32), cv2.INTER_CUBIC); a *= fall
    return (out - out.min()) / (np.ptp(out) + 1e-9)


def cracks(n, cells, seed):
    """Tiling cell borders: distance between the nearest and second nearest point."""
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed); p = r.random((cells * cells, 2)); q = np.concatenate([p + [i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)]); w = noise(n, 6, seed + 1) * .09; g = (np.arange(n) + .5) / n
    X, Y = np.meshgrid(g, g); d, _ = cKDTree(q).query(np.stack([X + w, Y + w.T], -1).reshape(-1, 2), k=2, workers=-1); return (d[:, 1] - d[:, 0]).reshape(n, n).astype(np.float32) * cells


def sm(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def brick(seed=1):
    r = np.random.default_rng(seed); rows, cols = 26, 9; u = np.arange(S) / S; X, Y = np.meshgrid(u * cols, u * rows); row = Y.astype(int); X = (X + .5 * (row % 2)) % cols; col = X.astype(int); fx, fy = X - col, Y - row; wob = (noise(S, 40, 3, 3) - .5) * .09
    ex = np.minimum(fx, 1 - fx) * 3.0 + wob; ey = np.minimum(fy, 1 - fy) * 1.05 + wob; e = np.minimum(ex, ey); b = sm(e, .07, .16); tone = r.normal(1, .16, (rows, cols))[row, col] * (.82 + .36 * noise(S, 60, 4, 4)); hue = r.normal(0, .03, (rows, cols))[row, col]
    burnt = (r.random((rows, cols)) < .07)[row, col] * .45; c = np.stack([tone * (1 + hue), tone, tone * (1 - hue)], -1) * (1 - burnt)[..., None]; m = (.62 + .3 * noise(S, 30, 5))[..., None] * np.array([1.05, 1.02, .97]); return dict(col=c * b[..., None] * .8 + m * (1 - b[..., None]), h=b * (.75 + .25 * noise(S, 50, 6, 4)), rough=.85 - .1 * b)


def plaster(seed=11):
    n, f = noise(S, 3, seed), noise(S, 50, seed + 1, 4); st = noise(S, 14, seed + 2, 4, .55); st = cv2.blur(st, (1, 151), borderType=cv2.BORDER_REFLECT_101); st = (st - st.min()) / np.ptp(st); k = cracks(S, 4, seed + 3); c = (1 - sm(k, .0, .035)) * sm(noise(S, 4, seed + 4), .5, .65)
    v = (.72 + .28 * n) * (.92 + .16 * f) * (1 - .38 * sm(st, .5, .85)) * (1 - .55 * c); chip = sm(noise(S, 7, seed + 5, 5), .66, .69); v = v * (1 - chip) + chip * (.42 + .2 * f); return dict(col=np.stack([v, v * (.99 - .02 * chip), v * (.97 - .05 * chip)], -1), h=.5 * f + .5 * (1 - chip) - .6 * c, rough=.8 + .1 * f)


def asphalt(seed=21):
    g = noise(S, 200, seed, 2, .7); g2 = noise(S, 90, seed + 1, 3); k = cracks(S, 5, seed + 2); c = (1 - sm(k, .0, .05)) * sm(noise(S, 3, seed + 3), .42, .6); p = sm(noise(S, 2, seed + 4, 3), .60, .615); v = (.55 + .5 * g) * (.8 + .4 * g2) * (1 - .32 * p) * (1 - .7 * c); return dict(col=np.stack([v, v, v * 1.03], -1), h=.6 * g + .4 * g2 - 1.1 * c + .35 * p, rough=.9 - .15 * p)


def slabs(seed=31):
    u = np.arange(S) / S * 2; X, Y = np.meshgrid(u, u); r = np.random.default_rng(seed); i, j = X.astype(int), Y.astype(int); fx, fy = X % 1, Y % 1; e = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fy, 1 - fy)) + (noise(S, 30, 7, 3) - .5) * .008; b = sm(e, .006, .016); t = r.normal(1, .09, (2, 2))[j, i]; f = noise(S, 80, seed + 1, 4); gum = sm(noise(S, 34, seed + 2, 2), .83, .86); k = (1 - sm(cracks(S, 3, seed + 4), 0, .03)) * sm(noise(S, 2, seed + 5), .55, .65)
    v = t * (.78 + .3 * f) * (.35 + .65 * b) * (1 - .35 * gum) * (1 - .5 * k); return dict(col=np.stack([v, v * .99, v * .96], -1), h=b + .15 * f - .5 * k, rough=.82 - .1 * f)


def painted(seed=41):
    """Painted metal: scratches, and rust that starts at the edges of chips and runs down."""
    f = noise(S, 40, seed, 4); chip = sm(noise(S, 9, seed + 1, 5), .60, .64); run = np.zeros((S, S), np.float32); a = np.tile(chip, (2, 1))
    acc = np.zeros(S, np.float32)
    for y in range(2 * S): acc = np.maximum(acc * .988, a[y]); run[y % S] = acc
    run = np.clip(cv2.GaussianBlur(run, (0, 0), 2) - chip, 0, 1) * (.4 + .6 * noise(S, 60, seed + 2, 2, w=S)); v = .86 + .2 * f; rust = np.stack([.42 + .25 * f, .2 + .12 * f, .1 + .05 * f], -1)
    c = np.stack([v, v, v], -1); m = np.clip(chip + .55 * run, 0, 1)[..., None]; return dict(col=c, rust=rust, mask=m[..., 0], h=.3 * f + .7 * (1 - chip), rough=.42 + .4 * m[..., 0])


def cloth(seed=71):
    """Rubbery raincoat: crumpled creases in the height, next to nothing in the colour."""
    a, b, c = noise(S, 5, seed, 3), noise(S, 9, seed + 1, 3), noise(S, 70, seed + 2, 2); h = np.minimum(np.abs(a - .5) * 7, 1) * .65 + np.minimum(np.abs(b - .5) * 6, 1) * .35; v = .80 + .18 * h + .04 * c; return dict(col=np.stack([v] * 3, -1), h=h + .03 * c, rough=.45 - .1 * h)


def interiors():
    """16 rooms seen through a window, 4 x 4 (warm white; the wall's colour is given in the scene)."""
    n = 256; A = np.zeros((4 * n, 4 * n, 3), np.float32); r = np.random.default_rng(5); y, x = np.mgrid[0:n, 0:n] / n
    for k in range(16):
        g = (.45 + .55 * np.exp(-((x - r.uniform(.3, .7)) ** 2 * 5 + (y - r.uniform(.1, .3)) ** 2 * 4)))[..., None] * np.array([1, .95, .86]); im = Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im); q = k % 8
        if q in (0, 5): [d.rectangle([0, i * 13, n, i * 13 + 8], fill=(int(205 - i * 2),) * 3) for i in range(int(r.integers(7, 19)))]                             # blinds
        if q in (1, 4, 6):                                                                                                                                  # curtains
            for s in (0, 1):
                w = int(r.integers(40, 95)); [d.rectangle([(i if s == 0 else n - i - 9), 0, (i + 8 if s == 0 else n - i), n], fill=tuple(int(c * (.55 + .3 * np.sin(i * .5) ** 2)) for c in (235, 190, 150))) for i in range(0, w, 9)]
        if q in (2, 6): d.ellipse([90, 150, 170, 200], fill=(40, 52, 34)); [d.line([130, 190, 130 + int(dx), 105 + int(dy)], fill=(38, 58, 32), width=9) for dx, dy in zip(r.integers(-60, 60, 9), r.integers(-30, 40, 9))]; d.rectangle([105, 190, 155, 240], fill=(90, 52, 38))
        if q in (3, 7): d.rectangle([20, 120, 110, 256], fill=(92, 66, 48)); [d.rectangle([28, 128 + 32 * i, 102, 152 + 32 * i], fill=(150, 112, 80)) for i in range(4)]; d.line([190, 0, 190, 60], fill=(30, 30, 30), width=3); d.polygon([(165, 92), (215, 92), (202, 58), (178, 58)], fill=(255, 250, 230))
        if q == 4: d.rectangle([120, 140, 225, 205], fill=(30, 40, 60)); d.rectangle([126, 146, 219, 199], fill=(150, 200, 255))
        A[(k // 4) * n:(k // 4 + 1) * n, (k % 4) * n:(k % 4 + 1) * n] = np.asarray(im, np.float32) / 255
    return A ** 2.2


def shops():
    """8 shop fronts from outside, 4 x 2, each 512 x 384: shelves, jars, a counter, stools, hanging lamps."""
    w, h = 512, 384; A = np.zeros((2 * h, 4 * w, 3), np.float32); r = np.random.default_rng(9); pal = [(230, 90, 60), (240, 190, 70), (90, 170, 130), (80, 130, 200), (220, 120, 170), (240, 235, 220), (120, 80, 60)]
    for k in range(8):
        y, x = np.mgrid[0:h, 0:w]; g = (.62 + .38 * np.exp(-((x / w - .5) ** 2 * 3 + (y / h - .1) ** 2 * 3)))[..., None] * np.array([[1, .93, .8], [.93, 1, .98], [1, .9, .9]][k % 3]) * 245; im = Image.fromarray(g.astype(np.uint8)); d = ImageDraw.Draw(im)
        if k % 2 == 0:
            for sh in range(4):
                yy = 90 + sh * 66; d.rectangle([20, yy, w - 20, yy + 7], fill=(110, 78, 54)); X = 28
                while X < w - 50: ww, hh = int(r.integers(12, 34)), int(r.integers(22, 52)); d.rounded_rectangle([X, yy - hh, X + ww, yy - 1], 4, fill=pal[r.integers(7)]); X += ww + int(r.integers(3, 14))
        else:
            d.rectangle([0, 250, w, h], fill=(96, 60, 44)); d.rectangle([0, 240, w, 256], fill=(190, 150, 110)); d.rectangle([60, 70, w - 60, 170], fill=(60, 48, 46)); [d.rectangle([75 + i * 62, 82, 125 + i * 62, 158], fill=pal[(i + k) % 7]) for i in range(6)]
            [(d.ellipse([60 + i * 100, 285, 120 + i * 100, 305], fill=(200, 60, 50)), d.rectangle([86 + i * 100, 300, 94 + i * 100, h], fill=(170, 170, 175))) for i in range(4)]
        for i in range(3): cx = 100 + i * 156; d.line([cx, 0, cx, 30], fill=(40, 36, 34), width=3); d.pieslice([cx - 30, 16, cx + 30, 68], 180, 360, fill=(50, 46, 44)); d.ellipse([cx - 11, 38, cx + 11, 58], fill=(255, 255, 245))
        A[(k // 4) * h:(k // 4 + 1) * h, (k % 4) * w:(k % 4 + 1) * w] = np.asarray(im, np.float32) / 255
    return A ** 2.2


def sign(text, ink, back, w, h, font='BarlowCondensed-Bold.ttf', vertical=False, tube=False, frame=True):
    """A lit sign face, linear light. `tube`: neon lines on a dark board, else letters on a lit box."""
    k = 512 / min(w, h) if max(w, h) / min(w, h) < 3 else 256 / min(w, h); W, H = int(w * k), int(h * k); lines = list(text) if vertical else text.split('|'); path = os.path.join(F, font); m = int(.09 * min(W, H)); size = 600
    while size > 8:
        f = ImageFont.truetype(path, size); bb = [f.getbbox(l) for l in lines]; tw, lh = max(b[2] - b[0] for b in bb), max(b[3] - b[1] for b in bb); gap = .16 * lh if vertical else .22 * lh
        if tw < W - 2.4 * m and lh * len(lines) + gap * (len(lines) - 1) < H - 2.4 * m: break
        size = int(size * .95)
    L = Image.new('L', (W, H), 0); d = ImageDraw.Draw(L); y = (H - lh * len(lines) - gap * (len(lines) - 1)) / 2
    for l, b in zip(lines, bb): d.text(((W - (b[2] - b[0])) / 2 - b[0], y - b[1] + (lh - b[3] + b[1]) / 2), l, font=f, fill=255); y += lh + gap
    a = np.asarray(L, np.float32) / 255; ink, back = np.array(ink, np.float32), np.array(back, np.float32)
    if tube:
        s = max(2., size * .028); e = np.abs(cv2.GaussianBlur(a, (0, 0), s * .9) - .5); core = np.exp(-(e / .16) ** 2); e2 = np.zeros_like(a)
        if frame: cv2.rectangle(e2, (m, m), (W - m, H - m), 1., max(2, int(s * 1.1)), cv2.LINE_AA)
        core = np.maximum(core, e2); halo = cv2.GaussianBlur(core, (0, 0), s * 4); out = back * (.25 + .6 * halo[..., None]) + ink * (core[..., None] * 1.0 + halo[..., None] * .35) + core[..., None] ** 3 * .5
    else:
        g = 1 - .25 * np.abs(np.linspace(-1, 1, H))[:, None, None] ** 2; out = back * g * (1 - a[..., None]) + ink * a[..., None]
        if frame: q = np.zeros_like(a); cv2.rectangle(q, (0, 0), (W, H), 1., int(m * .6)); out = out * (1 - q[..., None]) + ink * .55 * q[..., None]
    return out.astype(np.float32)


def puddles(x0, x1, y0, y1, px, seed=3):
    """1 where water stands. Low spots, the gutters, and never one big sheet."""
    w, h = int((x1 - x0) * px), int((y1 - y0) * px); n = cv2.resize(noise(1024, 26, seed, 5, .5, w=256), (w, h), interpolation=cv2.INTER_CUBIC); X = np.linspace(x0, x1, w)[None]; gut = np.exp(-((np.abs(X) - 3.0) / .22) ** 2) * .20; low = .06 * np.exp(-(X / 1.2) ** 2); m = n + gut + low; m = np.where(np.abs(X) > 3.2, n - .10, m); return sm(m, .535, .565).astype(np.float32)
