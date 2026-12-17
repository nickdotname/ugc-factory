"""Small crunchy textures for the PS2 sets (style `listen`), made with numpy: 16-256 px, few colours, tiled.

Every function returns an HxWx4 uint8 RGBA array (row 0 at the top). Nothing here needs Blender, so the textures can
be looked at on their own:  python studio/listen/textures.py /tmp/tex.png  (a sheet of all of them).
They are deliberately low resolution and posterised: PS2 games tiled 64-128 px textures across whole walls."""
import math
import numpy as np


def _rng(seed):
    return np.random.default_rng(seed)


def _rgba(rgb, a=None):
    rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    if a is None: a = np.full(rgb.shape[:2], 255, np.uint8)
    return np.dstack([rgb, np.clip(a, 0, 255).astype(np.uint8)])


def _post(rgb, levels=24):
    """Kept for the alpha-cut sprites only; the surfaces are no longer posterised (they are photo-like now)."""
    return np.asarray(rgb, float)


def _noise(h, w, seed, scale=8):
    """Smooth value noise in 0..1 that tiles."""
    r = _rng(seed); g = r.random((max(2, h // scale), max(2, w // scale)))
    ys = np.arange(h) * g.shape[0] / h; xs = np.arange(w) * g.shape[1] / w
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int); fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    y1 = (y0 + 1) % g.shape[0]; x1 = (x0 + 1) % g.shape[1]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]; b = g[y0][:, x1]; c = g[y1][:, x0]; d = g[y1][:, x1]
    return a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy


def mix(c1, c2, t):
    t = np.asarray(t, float)[..., None]
    return np.asarray(c1, float) * (1 - t) + np.asarray(c2, float) * t


def fbm(h, w, seed, base=32, octaves=5):
    """Fractal noise 0..1 (tiles): the muddiness of a shrunk photo."""
    out = np.zeros((h, w)); amp = 1.0; tot = 0.0; sc = base
    for o in range(octaves):
        out += amp * _noise(h, w, seed + o * 17, max(1, int(sc))); tot += amp; amp *= 0.55; sc /= 2
    return out / tot


def soften(rgb, k=1):
    """A slight blur: textures were photos shrunk down, never crisp."""
    a = np.asarray(rgb, float)
    for _ in range(k):
        a = (a * 4 + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 8
    return a


def grime(rgb, seed, amt=1.0, stains=4, specks=0.02):
    """Dirt: broad uneven darkening, a few stains (rings and blotches), dust specks."""
    a = np.asarray(rgb, float); h, w = a.shape[:2]; r = _rng(seed + 999)
    a = a * (1 - 0.32 * amt + 0.45 * amt * fbm(h, w, seed + 5, max(8, w // 3)))[..., None]
    y, x = np.mgrid[0:h, 0:w]
    for _ in range(stains):
        cx, cy, rr = r.uniform(0, w), r.uniform(0, h), r.uniform(w * 0.06, w * 0.2)
        dx = np.minimum(np.abs(x - cx), w - np.abs(x - cx)); dy = np.minimum(np.abs(y - cy), h - np.abs(y - cy))
        d = np.hypot(dx, dy) / rr; n = fbm(h, w, int(cx * 7 + cy), 8, 3)
        blot = np.clip(1 - d + 0.35 * (n - 0.5), 0, 1) ** 1.5
        ring = np.exp(-((d - 0.9 + 0.2 * (n - 0.5)) / 0.07) ** 2) * 0.6
        a = a * (1 - (0.22 * blot + 0.18 * ring) * amt)[..., None] + np.array([40, 30, 10])[None, None] * (0.12 * blot * amt)[..., None]
    m = r.random((h, w)) < specks
    a[m] = a[m] * r.uniform(0.45, 1.3, (m.sum(), 1))
    return np.clip(a, 0, 255)


def env_streaks(h, w, seed, base, sky=(210, 220, 235), floor=(60, 50, 45)):
    """Chrome the PS2 way: a fake environment map, bright sky band, dark floor band, diagonal streaks."""
    y, x = np.mgrid[0:h, 0:w]; t = (y + x * 0.35) / h % 1.0
    band = np.clip(np.sin(t * np.pi * 2) * 1.6, -1, 1)
    c = np.where(band[..., None] > 0, mix(base, sky, band.clip(0, 1)), mix(base, floor, (-band).clip(0, 1)))
    c = c * (0.85 + 0.3 * fbm(h, w, seed, w // 4, 3))[..., None]
    streak = (np.sin((x * 0.9 + y * 0.3) * 0.7 + fbm(h, w, seed + 3, 16, 2) * 6) > 0.92)
    c[streak] = np.minimum(255, c[streak] * 1.35 + 30)
    return soften(c)


# ---------------------------------------------------------------- surfaces
def wood(seed=1, light=(176, 112, 62), dark=(110, 62, 30), size=128, planks=4):
    h = w = size; y, x = np.mgrid[0:h, 0:w]; r = _rng(seed)
    pl = y // (h // planks); off = r.uniform(0, 100, planks + 1)[pl]
    warp = fbm(h, w, seed, 32, 4) * 14 + np.sin(y * 0.05 + off) * 3
    grain = 0.5 + 0.5 * np.sin((x + off * 7) * 0.18 + warp + (y % (h // planks)) * 0.04)
    fine = fbm(h, w, seed + 11, 4, 2)
    rgb = mix(dark, light, np.clip(0.25 + 0.55 * grain ** 1.5 + 0.35 * (fine - 0.5), 0, 1))
    for _ in range(planks):                                     # knots
        kx, ky = r.uniform(0, w), r.uniform(0, h); d = np.hypot((x - kx), (y - ky) * 1.8)
        rgb *= (1 - 0.45 * np.exp(-(d / 4.0) ** 2) - 0.15 * np.exp(-((d - 7) / 2.0) ** 2))[..., None]
    seam = (y % (h // planks)) < 1
    rgb[seam] *= 0.45
    butt = ((x + (pl * 47) % w) % w) < 1; rgb[butt] *= 0.6
    rgb = rgb * (0.95 + 0.12 * np.exp(-((y % (h // planks)) / 3.0)))[..., None]       # varnish catching the light
    return _rgba(grime(soften(rgb), seed, 0.7, stains=2))


def carpet(seed=2, base=(120, 40, 50), fleck=(170, 80, 70), size=128):
    r = _rng(seed); n = r.random((size, size))
    rgb = mix(base, fleck, np.clip((n > 0.72) * 0.7 + 0.4 * fbm(size, size, seed, 16, 4) - 0.1, 0, 1))
    rgb *= (0.78 + 0.35 * r.random((size, size)))[..., None]
    rgb = soften(rgb)
    rgb *= (0.8 + 0.3 * fbm(size, size, seed + 2, 48, 3))[..., None]                 # trodden paths
    return _rgba(grime(rgb, seed, 0.8, stains=3, specks=0.03))


def wallpaper(seed=3, a=(196, 170, 120), b=(168, 140, 96), motif=(130, 90, 70), size=128, kind='stripe'):
    y, x = np.mgrid[0:size, 0:size]
    if kind == 'stripe':
        rgb = mix(a, b, ((x // 16) % 2).astype(float) * 0.9 + 0.1 * ((x % 16) == 0))
        flower = np.hypot((x % 32) - 8, (y % 32) - 8) < 3.5; flower |= np.hypot((x % 32) - 24, ((y + 16) % 32) - 8) < 3.5
        leaf = (np.abs((x % 32) - 8) < 1) & ((y % 32) > 10) & ((y % 32) < 18)
        rgb[flower] = motif; rgb[leaf] = np.asarray(motif) * 0.7 + np.array([0, 30, 0])
    else:                                        # diamonds
        d = np.abs((x % 32) - 16) + np.abs((y % 32) - 16)
        rgb = mix(a, b, (d < 12).astype(float)); rgb[(d >= 12) & (d < 14)] = motif; rgb[d < 3] = motif
    rgb = soften(rgb)
    rgb = rgb * (1 - 0.18 * (y / size))[..., None] + np.array([30, 20, -10])[None, None] * (fbm(size, size, seed, 64, 3) > 0.6)[..., None] * 0.4  # yellowing
    return _rgba(grime(rgb, seed, 0.75, stains=3))


def brick(seed=4, brick=(150, 66, 46), mortar=(110, 100, 92), size=128):
    y, x = np.mgrid[0:size, 0:size]; bh, bw = 10, 26
    row = y // bh; xo = (x + (row % 2) * bw // 2) % bw
    m = ((y % bh) < 2) | (xo < 2)
    r = _rng(seed); tint = r.uniform(0.7, 1.2, (size // bh + 2, size // bw + 3))
    t = tint[row, ((x + (row % 2) * bw // 2) // bw) % tint.shape[1]]
    rgb = np.asarray(brick, float)[None, None] * t[..., None] * (0.75 + 0.45 * fbm(size, size, seed, 6, 3))[..., None]
    rgb[m] = np.asarray(mortar, float) * (0.8 + 0.3 * r.random((m.sum(), 1)))
    rgb = soften(rgb)
    streak = fbm(size, size, seed + 7, 128, 2)[None, :, None].repeat(1, 0) if False else (fbm(1, size, seed + 7, 16, 3)[0][None, :] * (y / size))[..., None]
    rgb *= (1 - 0.35 * streak)                                                         # soot running down
    return _rgba(grime(rgb, seed, 0.6, stains=2))


def tiles(seed=5, a=(235, 230, 220), b=(30, 30, 36), size=128, n=4):
    y, x = np.mgrid[0:size, 0:size]; c = size // n
    chk = ((x // c + y // c) % 2).astype(float)
    rgb = mix(a, b, chk) * (0.86 + 0.2 * fbm(size, size, seed, 32, 4))[..., None]
    g = (x % c < 2) | (y % c < 2); rgb[g] = rgb[g] * 0.55 + 20
    hi = np.exp(-((x + y - size * 0.6) / 18.0) ** 2) * 0.15                            # the shine of a waxed floor
    rgb = rgb * (1 + hi)[..., None]
    return _rgba(grime(soften(rgb), seed, 0.6, stains=3, specks=0.01))


def concrete(seed=6, base=(150, 146, 138), size=128, seams=True):
    r = _rng(seed); y, x = np.mgrid[0:size, 0:size]
    rgb = np.asarray(base, float)[None, None] * (0.72 + 0.4 * fbm(size, size, seed, 32, 5) + 0.12 * r.random((size, size)))[..., None]
    if seams: rgb[(x % 64 < 2) | (y % 64 < 2)] *= 0.55
    for _ in range(3):                                                                 # cracks
        px, py = r.uniform(0, size), r.uniform(0, size); ang = r.uniform(0, 6.28)
        for k in range(int(r.integers(20, 50))):
            ang += r.normal(0, 0.4); px = (px + np.cos(ang)) % size; py = (py + np.sin(ang)) % size; rgb[int(py), int(px)] *= 0.5
    gum = r.random((size, size)) < 0.002; rgb[gum] = (70, 66, 62)
    return _rgba(grime(soften(rgb), seed, 0.7, stains=4))


def asphalt(seed=7, size=128, line=None):
    r = _rng(seed); y, x = np.mgrid[0:size, 0:size]
    rgb = np.full((size, size, 3), 58.0) * (0.65 + 0.6 * r.random((size, size)))[..., None]
    rgb *= (0.78 + 0.4 * fbm(size, size, seed, 48, 4))[..., None]
    rgb[r.random((size, size)) < 0.04] *= 1.6
    if line is not None:
        L = np.asarray(line, float) * (0.7 + 0.4 * fbm(size, size, seed + 1, 8, 3))[..., None]
        sel = (x > size * 0.46) & (x < size * 0.54) & ((y % size) < size * 0.6); rgb[sel] = L[sel]
    return _rgba(grime(soften(rgb), seed, 0.8, stains=5, specks=0.0))


def grille(seed=8, base=(26, 26, 30), hole=(8, 8, 10), size=64, step=4):
    y, x = np.mgrid[0:size, 0:size]
    hx = (x + (y // step) % 2 * step // 2) % step; hy = y % step
    d = np.hypot(hx - step / 2 + 0.5, hy - step / 2 + 0.5) / (step / 2)
    rgb = mix(hole, base, np.clip(d * 1.2 - 0.3, 0, 1))
    rgb *= (0.8 + 0.4 * fbm(size, size, seed, 16, 3))[..., None]
    return _rgba(grime(rgb, seed, 0.4, stains=1, specks=0.03))


def fabric(seed=9, a=(40, 50, 120), b=(200, 120, 30), c=(150, 40, 80), size=128):
    """Bus-seat moquette (or a blanket, curtains): a busy woven pattern, worn and dirty."""
    y, x = np.mgrid[0:size, 0:size]
    rgb = np.zeros((size, size, 3)) + np.asarray(a, float)
    m1 = ((x + y) % 32 < 5); m2 = ((x - y) % 32 < 3); m3 = ((x // 16 + y // 16) % 4 == 0) & (x % 16 > 4) & (y % 16 > 4) & (x % 16 < 12) & (y % 16 < 12)
    rgb[m1] = b; rgb[m2] = c; rgb[m3] = (230, 220, 200)
    weave = 0.85 + 0.15 * ((x + y) % 2) + 0.1 * ((x // 2) % 2)
    rgb *= weave[..., None] * (0.75 + 0.4 * _rng(seed).random((size, size)))[..., None]
    rgb = soften(rgb)
    rgb *= (0.75 + 0.35 * fbm(size, size, seed, 48, 3))[..., None]                     # worn where people sat
    return _rgba(grime(rgb, seed, 0.6, stains=2))


def vinyl_seat(seed=10, base=(176, 28, 34), size=64):
    y, x = np.mgrid[0:size, 0:size]
    tuft = np.sin(y / size * np.pi * 4) ** 2
    rgb = np.asarray(base, float)[None, None] * (0.6 + 0.55 * tuft)[..., None]
    rgb = rgb + 70 * np.clip(tuft - 0.85, 0, 1)[..., None] * 4                         # the shine on each roll
    rgb[(y % 32) < 2] *= 0.45
    stitch = ((y % 32) == 3) & (x % 4 < 2); rgb[stitch] = rgb[stitch] * 0.6 + 60
    rgb[(x % 32 == 16) & (y % 32 == 16)] = (240, 220, 210)
    return _rgba(grime(soften(rgb), seed, 0.5, stains=2))


def metal(seed=11, base=(180, 184, 192), size=64, brushed=True):
    return _rgba(grime(env_streaks(size, size, seed, base), seed, 0.35, stains=1, specks=0.01))


def plastic(seed=12, base=(40, 40, 44), size=64, grain=0.12):
    r = _rng(seed)
    rgb = np.asarray(base, float)[None, None] * (1 - grain / 2 + grain * r.random((size, size)))[..., None]
    rgb *= (0.85 + 0.25 * fbm(size, size, seed, 32, 3))[..., None]
    y = np.arange(size)[:, None]; rgb = rgb * (1.12 - 0.24 * y / size)[..., None]       # a painted-in top light
    return _rgba(grime(soften(rgb), seed, 0.35, stains=1, specks=0.03))


def foam(seed=13, base=(240, 110, 20), size=64):
    r = _rng(seed)
    rgb = np.asarray(base, float)[None, None] * (0.6 + 0.5 * (r.random((size, size)) ** 0.6))[..., None]
    rgb *= (0.8 + 0.3 * fbm(size, size, seed, 16, 3))[..., None]
    return _rgba(soften(rgb))


def leaves(seed=14, size=64, col=(60, 140, 50)):
    """Alpha-cut leaves for a plant or a tree card."""
    r = _rng(seed); a = np.zeros((size, size)); rgb = np.zeros((size, size, 3))
    y, x = np.mgrid[0:size, 0:size]
    for _ in range(26):
        cx, cy = r.uniform(6, size - 6), r.uniform(6, size - 6); ang = r.uniform(0, math.pi); L = r.uniform(6, 13); Wd = L * 0.38
        u = (x - cx) * math.cos(ang) + (y - cy) * math.sin(ang); v = -(x - cx) * math.sin(ang) + (y - cy) * math.cos(ang)
        m = (u / L) ** 2 + (v / Wd) ** 2 < 1
        sh = r.uniform(0.6, 1.25); a[m] = 255; rgb[m] = np.asarray(col) * sh * (0.85 + 0.3 * (v[m] > 0))[:, None]
    return _rgba(_post(rgb, 12), a)


def radial(size=64, col=(255, 230, 180), soft=1.6):
    """A corona, old-GTA style: a soft core and a long four-point star (plus two faint diagonals); used additively,
    so the alpha is its brightness."""
    y, x = np.mgrid[0:size, 0:size]; dx = (x - size / 2 + .5) / (size / 2); dy = (y - size / 2 + .5) / (size / 2)
    d = np.hypot(dx, dy)
    core = np.clip(1 - d * 1.6, 0, 1) ** 2 + 0.35 * np.clip(1 - d, 0, 1) ** soft
    ray = lambda u, v: np.exp(-(v / 0.035) ** 2) * np.clip(1 - np.abs(u), 0, 1) ** 1.4
    star = ray(dx, dy) + ray(dy, dx) + 0.35 * (ray((dx + dy) / 1.41, (dx - dy) / 1.41) + ray((dx - dy) / 1.41, (dx + dy) / 1.41))
    v = np.clip(core + star * 0.9, 0, 1)
    c = np.asarray(col, float)[None, None] * v[..., None] + 255 * np.clip(core - 0.6, 0, 1)[..., None]
    return _rgba(np.clip(c, 0, 255), v * 255)


def puff(seed=15, size=32):
    """A steam / smoke puff, alpha-cut."""
    r = _rng(seed); y, x = np.mgrid[0:size, 0:size]; a = np.zeros((size, size))
    for _ in range(7):
        cx, cy, rr = r.uniform(10, 22), r.uniform(10, 22), r.uniform(4, 9)
        a = np.maximum(a, (np.hypot(x - cx, y - cy) < rr) * 255)
    rgb = np.full((size, size, 3), 230.0) * (0.85 + 0.15 * _noise(size, size, seed, 4))[..., None]
    return _rgba(rgb, a)


def rain(seed=16, size=64):
    """Streaks for a window (alpha-cut, tiled vertically; scroll it to make it fall)."""
    r = _rng(seed); a = np.zeros((size, size)); rgb = np.full((size, size, 3), 200.0)
    for _ in range(18):
        x0 = r.integers(0, size); y0 = r.integers(0, size); L = r.integers(3, 12)
        for k in range(L): a[(y0 + k) % size, x0] = 200
    for _ in range(14):
        x0, y0 = r.integers(1, size - 1), r.integers(1, size - 1); a[y0, x0] = 255; a[y0 + 1, x0] = 255
    return _rgba(rgb, a)


def city_night(seed=17, w=128, h=64, sky=(20, 24, 60), glow=(255, 210, 120)):
    """A skyline: dark blocks with lit windows (emissive), sky gradient behind."""
    r = _rng(seed); y = np.arange(h)[:, None] * np.ones((1, w))
    rgb = mix(sky, np.asarray(sky) * 2.2 + 20, y / h); a = np.full((h, w), 255.0)
    x = 0
    while x < w:
        bw = int(r.integers(8, 22)); top = int(r.integers(int(h * 0.15), int(h * 0.65)))
        rgb[top:, x:x + bw] = np.asarray(sky) * 0.35
        for yy in range(top + 2, h - 1, 3):
            for xx in range(x + 1, min(w, x + bw) - 1, 3):
                if r.random() < 0.38: rgb[yy, xx] = np.asarray(glow) * r.uniform(0.6, 1.0)
        x += bw
    return _rgba(_post(rgb, 20), a)


def sky(top=(30, 30, 80), bottom=(250, 140, 70), h=64, w=8):
    t = (np.arange(h) / (h - 1))[:, None] * np.ones((1, w))
    return _rgba(_post(mix(top, bottom, t ** 1.3), 32))


PAL = [(220, 60, 50), (245, 200, 50), (40, 110, 200), (28, 28, 34), (236, 230, 214), (60, 170, 110), (230, 110, 170), (245, 135, 30), (110, 60, 150), (30, 150, 170)]


def _art(r, w, h):
    """Printed art: a gradient sky, a big shape (sun, mountains, palms, rings, a star), halftone shading."""
    y, x = np.mgrid[0:h, 0:w]; i = r.permutation(len(PAL)); c0, c1, c2, c3 = (np.asarray(PAL[k], float) for k in i[:4])
    rgb = mix(c0, c1, (y / h) ** 1.2)
    kind = int(r.integers(0, 5))
    if kind == 0:                                                            # sunset over a horizon, stripes through the sun
        cy = h * 0.55; sun = (np.hypot(x - w / 2, (y - cy) * 1.0) < w * 0.3) & ~(((y // 3) % 2 == 0) & (y > cy))
        rgb[sun] = c2; rgb[y > h * 0.62] = c3 * 0.8
        for k in range(4):                                                   # palm silhouettes
            px = r.uniform(0, w); rgb[(np.abs(x - px - (y - h * 0.62) * 0.1) < 1.5) & (y > h * 0.3) & (y < h * 0.65)] = 20
            for a in np.linspace(0, 6.28, 7): rgb[(np.hypot(x - px - np.cos(a) * w * 0.08, y - h * 0.3 - np.sin(a) * w * 0.04) < 2)] = 20
    elif kind == 1:                                                          # mountains
        for k, cc in enumerate((c2, c3)):
            ridge = h * (0.45 + 0.15 * k) + fbm(1, w, int(r.integers(1e6)), 12, 3)[0][None, :] * h * 0.2
            rgb[y > ridge] = cc * (0.8 + 0.2 * k)
    elif kind == 2:                                                          # rings
        d = np.hypot(x - w / 2, y - h * 0.45); rgb[(d.astype(int) // 4) % 2 == 0] = c2; rgb[d < w * 0.1] = c3
    elif kind == 3:                                                          # a big star
        ang = np.arctan2(y - h * 0.45, x - w / 2); d = np.hypot(x - w / 2, y - h * 0.45)
        rgb[d < w * 0.35 * (0.55 + 0.45 * np.cos(ang * 5) ** 8)] = c2
    else:                                                                    # bold bars and a circle
        rgb[(x // 6) % 3 == 0] = c2; rgb[np.hypot(x - w * 0.6, y - h * 0.4) < w * 0.25] = c3
    dots = ((x % 3 == 0) & (y % 3 == 0)) & (fbm(h, w, int(r.integers(1e6)), 16, 2) > 0.55)
    rgb[dots] *= 0.7                                                         # halftone
    return rgb


def _type(rgb, r, x0, y0, w, rows, col, big=False):
    """Fake print: rows of letter blocks (never real words)."""
    for k in range(rows):
        yy = y0 + k * (5 if big else 4); xx = x0
        while xx < x0 + w - 3 and yy + 3 < rgb.shape[0]:
            L = int(r.integers(1, 4)) * (2 if big else 1)
            rgb[yy:yy + (3 if big else 2), xx:xx + L] = col; xx += L + 1
            if r.random() < 0.15: xx += 2


def poster(seed=18, w=64, h=96):
    """A gig or film poster: printed art, a title, small print, creases and tape, faded."""
    r = _rng(seed); rgb = _art(r, w, h)
    hdr = int(h * 0.68); rgb[hdr:] = np.asarray(PAL[int(r.integers(0, len(PAL)))], float) * 0.9
    _type(rgb, r, 4, hdr + 3, w - 8, 2, (250, 250, 240), big=True); _type(rgb, r, 6, hdr + 15, w - 12, 3, (20, 20, 20))
    y, x = np.mgrid[0:h, 0:w]
    rgb[(np.abs(y - h // 2) < 1)] *= 0.8; rgb[(np.abs(x - w // 2) < 1)] *= 0.85         # folded in four
    rgb = soften(rgb)
    rgb = rgb * 0.82 + np.array([30, 26, 14]) * 0.9                                   # faded by the sun
    for cx, cy in ((3, 3), (w - 4, 3)): rgb[cy - 2:cy + 3, cx - 3:cx + 4] = (230, 225, 190)   # tape
    return _rgba(grime(rgb, seed, 0.5, stains=2))


def sleeve(seed=19, s=64):
    """A record sleeve: printed art, a title band, ring wear."""
    r = _rng(seed); rgb = _art(r, s, s)
    if r.random() < 0.6: _type(rgb, r, 4, 4, s - 8, 1, (250, 250, 245), big=True)
    y, x = np.mgrid[0:s, 0:s]; d = np.hypot(x - s / 2, y - s / 2)
    rgb *= (1 - 0.12 * ((d > s * 0.42) & (d < s * 0.47)))[..., None]                 # the ring the record wore in
    rgb = soften(rgb); rgb[:1] *= 0.7; rgb[:, :1] *= 0.7
    return _rgba(grime(rgb, seed, 0.45, stains=1))


def spines(seed=20, w=128, h=32, tapes=False):
    """A shelf's worth of record (or tape) spines, each its own colour with a bit of print."""
    r = _rng(seed); rgb = np.zeros((h, w, 3)); x = 0
    while x < w:
        bw = int(r.integers(2, 5)) if not tapes else 6
        c = np.asarray(PAL[r.integers(0, len(PAL))], float) * r.uniform(0.55, 1.05)
        rgb[:, x:x + bw] = c
        if bw > 2: rgb[int(h * r.uniform(0.2, 0.6)):, x + 1:x + bw - 1][: int(h * 0.25)] = 235 if r.random() < 0.5 else c * 0.5
        if tapes: rgb[h // 4:h // 4 + 4, x + 1:x + bw - 1] = (240, 236, 220); rgb[h // 4 + 1, x + 1:x + bw - 1] = (180, 40, 40)
        rgb[:, x] *= 0.35; x += bw
    rgb *= (0.75 + 0.3 * np.linspace(1, 0.6, h))[:, None, None]
    return _rgba(grime(soften(rgb), seed, 0.4, stains=1))


def record(seed=21, s=64, label=(220, 60, 50)):
    y, x = np.mgrid[0:s, 0:s]; d = np.hypot(x - s / 2 + .5, y - s / 2 + .5) / (s / 2)
    rgb = np.full((s, s, 3), 18.0); rgb[(np.floor(d * 40) % 3 == 0) & (d < 1)] = 34
    a = (d < 1.0) * 255
    rgb[d < 0.36] = label; rgb[(d < 0.36) & (x > s / 2) & (y < s / 2)] = np.asarray(label) * 0.7     # a mark so the spin is seen
    rgb[(d > 0.6) & (d < 0.75) & (np.abs(x - y) < 2)] = 70                                             # the light catching the grooves
    rgb[d < 0.05] = 200
    return _rgba(_post(rgb, 20), a)


def reel(s=32):
    """A tape reel with spokes (alpha-cut), so its turning is seen."""
    y, x = np.mgrid[0:s, 0:s]; dx, dy = x - s / 2 + .5, y - s / 2 + .5; d = np.hypot(dx, dy) / (s / 2); ang = np.arctan2(dy, dx)
    a = ((d < 1) & ((d > 0.8) | (d < 0.3) | (np.cos(ang * 3) > 0.55))) * 255
    rgb = np.full((s, s, 3), 235.0); rgb[d < 0.3] = 255
    rgb[(d > 0.3) & (d < 0.8)] = (60, 40, 30)
    a = np.where((d > 0.3) & (d < 0.8), 255, a)            # brown tape wound on the hub
    rgb[(d >= 0.3) & (d < 0.8) & (np.cos(ang * 3) > 0.55)] = (90, 60, 40)
    rgb[(d < 0.3) & (np.cos(ang * 6) > 0.7)] = 120
    return _rgba(rgb, a)


def label(text_rows=3, w=32, h=16, col=(240, 236, 220), ink=(30, 30, 40), seed=22):
    r = _rng(seed); rgb = np.zeros((h, w, 3)) + col
    for k in range(text_rows):
        yy = 3 + k * 4; xx = 2
        while xx < w - 3 and yy < h - 1:
            L = int(r.integers(2, 5)); rgb[yy:yy + 2, xx:xx + L] = ink; xx += L + 1
    return _rgba(grime(soften(rgb), seed, 0.35, stains=1))


def checker_small(a, b, size=8, n=2):
    y, x = np.mgrid[0:size, 0:size]; c = size // n
    return _rgba(mix(a, b, ((x // c + y // c) % 2).astype(float)))


def flat(col, size=4):
    return _rgba(np.zeros((size, size, 3)) + col)


def chainlink(size=32, col=(150, 155, 160)):
    """A chain-link fence, alpha-cut."""
    y, x = np.mgrid[0:size, 0:size]
    a = ((np.abs(((x + y) % 16) - 8) < 1) | (np.abs(((x - y) % 16) - 8) < 1)) * 255
    rgb = np.asarray(col, float)[None, None] * (0.8 + 0.3 * fbm(size, size, 5, 8, 2))[..., None] * np.ones((size, size, 1))
    return _rgba(rgb, a)


def court(seed=33, size=128):
    """Outdoor court asphalt, green-painted, worn, with a painted line."""
    a = np.asarray(asphalt(seed, size)[..., :3], float)
    rgb = a * 0.5 + np.array([40, 90, 70]) * (0.6 + 0.4 * fbm(size, size, seed, 32, 3))[..., None] * 0.8
    y, x = np.mgrid[0:size, 0:size]; rgb[(x % size) < 3] = (230, 225, 210)
    return _rgba(grime(rgb, seed, 0.6, stains=3))


def grass(seed=34, size=128, col=(70, 120, 50)):
    r = _rng(seed)
    rgb = np.asarray(col, float)[None, None] * (0.6 + 0.84 * r.random((size, size)) * fbm(size, size, seed, 16, 3))[..., None]
    rgb = rgb * (0.75 + 0.4 * fbm(size, size, seed + 1, 64, 3))[..., None]
    return _rgba(soften(np.clip(rgb, 0, 255)))


ALL = dict(wood=wood, carpet=carpet, wallpaper=wallpaper, brick=brick, tiles=tiles, concrete=concrete, asphalt=asphalt, grille=grille,
           fabric=fabric, vinyl_seat=vinyl_seat, metal=metal, plastic=plastic, foam=foam, leaves=leaves, radial=radial, puff=puff, rain=rain,
           city_night=city_night, sky=sky, poster=poster, sleeve=sleeve, spines=spines, record=record, reel=reel, label=label)

if __name__ == '__main__':
    import sys
    from PIL import Image
    ims = [Image.fromarray(f()).resize((128, 128), Image.NEAREST) for f in ALL.values()]
    sheet = Image.new('RGBA', (128 * 7, 128 * ((len(ims) + 6) // 7)), (255, 0, 255, 255))
    for k, im in enumerate(ims): sheet.paste(im, (128 * (k % 7), 128 * (k // 7)))
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else '/tmp/tex.png')
