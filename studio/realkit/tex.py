"""Surfaces as pictures, drawn once in numpy: colour (sRGB, 0..1) and height (0..1). Looking one up costs Blender a tenth of a
procedural material, and wood can have real growth rings. Every function returns (H x W x 3, H x W); all of them tile."""
import math
import numpy as np, cv2


def rgb(h): h = h.lstrip('#'); return np.array([int(h[k:k + 2], 16) / 255 for k in (0, 2, 4)], np.float32)


def noise(h, w, sy, sx, rng, octaves=1, gain=.5):
    """Tiling smooth noise, 0 mean, unit spread; sy, sx: the grain's size in pixels."""
    o = np.zeros((h, w), np.float32); a = 1.0
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]
    F = np.fft.rfft2(rng.standard_normal((h, w)).astype(np.float32))
    for k in range(octaves):
        g = np.fft.irfft2(F * np.exp(-2 * (math.pi ** 2) * ((fy * sy / 2 ** k) ** 2 + (fx * sx / 2 ** k) ** 2)), (h, w)).astype(np.float32); o += a * g / (g.std() + 1e-9); a *= gain; F = np.roll(F, 7 * (k + 1), 0)
    return (o - o.mean()) / (o.std() + 1e-9)


def ramp(t, *stops):
    x = [s[0] for s in stops]; c = np.stack([rgb(s[1]) for s in stops]); t = np.clip(t, 0, 1); return np.stack([np.interp(t, x, c[:, k]) for k in range(3)], -1).astype(np.float32)


WOODS = {'oak': ('#6d4a2b', '#a87f54', '#c9a274', .55), 'walnut': ('#2a1a11', '#54382a', '#7b5842', .5), 'beech': ('#b58d66', '#d3ae86', '#e2c4a0', .22), 'pine': ('#a86f38', '#d9ae78', '#ecd0a2', .15),
         'white': ('#a99f91', '#cdc6ba', '#e3ddd2', .3), 'cherry': ('#5b2c1a', '#8c4c2e', '#ab6a45', .25)}


def wood(tone, rng, h=768, w=2048):
    """A flat-sawn board, the grain along the width: rings cut at a slant (the cathedral arches), fibres, pores."""
    d, c, l, pores = WOODS[tone]; y = np.linspace(-1, 1, h, dtype=np.float32)[:, None]; x = np.linspace(0, 2 * math.pi, w, endpoint=False, dtype=np.float32)[None]
    mid = .25 * np.sin(x + 1) + .12 * np.sin(2 * x + 2.2); deep = .55 + .35 * np.sin(x + rng.uniform(0, 6)) + .1 * np.sin(3 * x)
    r = np.sqrt((y - mid) ** 2 + deep ** 2) + .020 * noise(h, w, 30, 260, rng, 2) + .004 * noise(h, w, 4, 90, rng)
    p = np.mod(r * 13 + .35 * noise(h, w, 90, 500, rng), 1.0); late = np.clip((p - .35) / .55, 0, 1) ** 2.2 * np.clip((1 - p) / .07, 0, 1)
    fib = noise(h, w, .8, 55, rng); streak = noise(h, w, 7, 300, rng); blot = noise(h, w, 70, 200, rng)
    por = np.clip(noise(h, w, .75, 13, rng) - (2.35 - pores), 0, 1.2) * (.45 + .55 * late + .3 * (p < .2)); por = np.clip(por, 0, 1)
    late = late * np.clip(.62 + .3 * noise(h, w, 60, 420, rng), .15, 1); t = .62 - .36 * late + .06 * fib + .06 * streak + .05 * blot; o = ramp(t, (.0, d), (.5, c), (1, l)); o = o * (1 - .55 * por[..., None]) + rgb(d) * .6 * .55 * por[..., None]
    return np.clip(o, 0, 1), np.clip(.6 + .06 * fib - .10 * late - .5 * por, 0, 1)


def marble(rng, col='#ebe5dc', vein='#9c938b', h=2048, w=2048):
    a = noise(h, w, 260, 260, rng, 5, .36); b = noise(h, w, 130, 130, rng, 5, .4); v = np.exp(-np.abs(a / .07)) * .8 * np.clip(.5 + .5 * b, 0, 1) + .35 * np.exp(-np.abs((b - .4) / .05)) * np.clip(a, 0, 1)
    s = .10 * noise(h, w, 200, 200, rng, 5) + .03 * noise(h, w, 2, 2, rng); t = np.clip(.62 * v + .10 + s, 0, 1)[..., None]; return np.clip(rgb(col) * (1 - t) + rgb(vein) * t, 0, 1), np.full((h, w), .5, np.float32)


def linen(rng, col='#e6dccb', n=150, h=2048, w=2048):
    """A plain weave, threads of uneven thickness, a slub here and there."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); u = xx / w * n + .16 * noise(h, w, 160, 5, rng) + .07 * noise(h, w, 40, 60, rng); v = yy / h * n + .16 * noise(h, w, 5, 160, rng) + .07 * noise(h, w, 60, 40, rng)
    up = np.abs(np.sin(math.pi * u)) ** .6; ac = np.abs(np.sin(math.pi * v)) ** .6; over = (np.floor(u) + np.floor(v)) % 2; hgt = np.where(over > 0, up * (.72 + .28 * ac), ac * (.72 + .28 * up))
    th = np.where(over > 0, noise(h, w, 260, 4, rng), noise(h, w, 4, 260, rng)); t = np.clip(.45 + .55 * hgt + .05 * th + .02 * noise(h, w, 120, 120, rng), 0, 1.05)
    return np.clip(rgb(col) * t[..., None] ** np.array([.8, .95, 1.15], np.float32), 0, 1), np.clip(hgt * (.9 + .06 * th), 0, 1)


def plaster(rng, col='#e9e2d6', h=2048, w=2048, rough=1.0):
    a = noise(h, w, 170, 170, rng, 6, .5); t = noise(h, w, 9, 60, rng, 3) * .5 + noise(h, w, 50, 12, rng, 2) * .3; c = rgb(col) * (1 + .035 * a + .018 * t)[..., None]
    return np.clip(c, 0, 1), np.clip(.5 + rough * (.09 * a + .07 * t + .02 * noise(h, w, 1.2, 1.2, rng)), 0, 1)


def tile(rng, col='#b9633f', h=1024, w=1024):
    a = noise(h, w, 110, 110, rng, 6, .58); s = noise(h, w, 3, 3, rng, 3); pit = np.clip(noise(h, w, 3.0, 3.0, rng) - 2.1, 0, 1)
    c = rgb(col) * (1 + .10 * a + .04 * s)[..., None]; k = np.clip(.5 * noise(h, w, 60, 60, rng, 5) - .35, 0, .5)[..., None]; c = c * (1 - k) + rgb('#dba98a') * k; return np.clip(c * (1 - .5 * pit[..., None]), 0, 1), np.clip(.6 + .05 * a + .05 * s - .5 * pit, 0, 1)


def paper(rng, col='#f3ead6', h=2048, w=2048):
    """Handmade paper: clouds of pulp and long loose fibres. Colour is what it lets through."""
    cl = noise(h, w, 90, 90, rng, 5, .5); f = np.zeros((h, w), np.float32)
    for _ in range(900):
        x, y, a, L = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, 6.28), rng.uniform(30, 190); b = a + rng.uniform(-.9, .9); q = []
        for k in range(9): u = k / 8; an = a + (b - a) * u; q.append((x, y)); x += math.cos(an) * L / 8; y += math.sin(an) * L / 8
        cv2.polylines(f, [np.round(np.array(q) * 16).astype(np.int32)], False, float(rng.uniform(.3, 1)), 1, cv2.LINE_AA, 4)
    f = cv2.GaussianBlur(f, (0, 0), .8); t = 1 + .022 * cl - .13 * f + .012 * noise(h, w, 1, 1, rng); return np.clip(rgb(col) * t[..., None], 0, 1), np.clip(.5 + .08 * cl + .35 * f, 0, 1)
