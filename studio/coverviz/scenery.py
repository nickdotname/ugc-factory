"""A painter's tools for the letter scenes of places and events (2026-12-23): the picture as one sheet of light, six
samples a letter (180 x 240 for 60 x 120 letters), painted back to front, then set in type by shade.letters().

X runs -1 .. 1 across, Y up from about -.89 to .89; colours are linear light (1 = bright, more burns to white).
Soft noise is a table looked up with cv2 (about a millisecond an octave), shapes are cv2 polygons with soft edges.
"""
import numpy as np, cv2

TALL = 960 / 1080.0
_TAB = np.random.default_rng(11).random((256, 256)).astype(np.float32)
_TAB = np.pad(_TAB, ((0, 1), (0, 1)), 'wrap')


def sheet(s):
    """The sample grid: X (-1..1), Y (up)."""
    global H, W
    H, W = s.R * 3, s.C * 2
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    return (x + .5) / W * 2 - 1, (1 - (y + .5) / H * 2) * TALL


def rgb(*c):
    return np.float32(c)


def fog(x, y, octaves=4, shift=0.0):
    """Smooth 0..1 noise at points (x, y); `shift` slides the octaves apart, so it boils."""
    x, y = np.broadcast_arrays(np.asarray(x, np.float32), np.asarray(y, np.float32))
    out, amp, tot = 0, 1.0, 0.0
    for o in range(octaves):
        u = (x * 2 ** o + 37.7 * o + shift * (o + 1) * .7) % 256
        v = (y * 2 ** o + 91.3 * o) % 256
        out = out + amp * cv2.remap(_TAB, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR)
        tot += amp; amp *= .5
    return np.clip((out / tot - .5) * 1.5 + .5, 0, 1)


def ease(u):
    u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)


def blend(a, b, t):
    """Colour a -> b by t, a number a sample."""
    return a + (b - a) * np.clip(np.asarray(t, np.float32), 0, 1)[..., None]


def over(img, colour, a):
    """Paint `colour` (one, or a sheet) over img where a (0..1 a sample) is."""
    a = np.clip(np.asarray(a, np.float32), 0, 1); c = np.asarray(colour, np.float32)
    r = np.flatnonzero(a.max(1) > 0)
    if not len(r): return
    q = np.flatnonzero(a[r[0]:r[-1] + 1].max(0) > 0); at = slice(r[0], r[-1] + 1), slice(q[0], q[-1] + 1)   # only where there is any
    if c.ndim == 3 and c.shape[0] > 1: c = c[at]
    img[at] += (c - img[at]) * a[at][..., None]


def light(img, colour, a):
    """Add light."""
    img += np.asarray(colour, np.float32) * np.asarray(a, np.float32)[..., None]


def _px(pts):
    p = np.asarray(pts, np.float32).reshape(-1, 2)
    p = np.stack([(p[:, 0] + 1) / 2 * W - .5, (1 - p[:, 1] / TALL) / 2 * H - .5], -1)
    return np.round(np.clip(p, -4000, 4000) * 16).astype(np.int32)


def poly(pts):
    """A filled shape from its corners: 0..1 a sample, soft at the edge."""
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [_px(pts)], 255, cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255


def line(pts, wide=1.0):
    """A line through points, `wide` samples thick."""
    m = np.zeros((H, W), np.uint8)
    cv2.polylines(m, [_px(pts)], False, 255, max(1, int(round(wide))), cv2.LINE_AA, 4)
    return m.astype(np.float32) / 255


def dots(img, x, y, colour, size=1):
    """Sparks, snow, rain: bright samples at points (added)."""
    c = np.round((np.asarray(x) + 1) / 2 * W - .5).astype(int); r = np.round((1 - np.asarray(y) / TALL) / 2 * H - .5).astype(int)
    colour = np.broadcast_to(np.asarray(colour, np.float32), (len(c), 3))
    for a in range(size):
        for b in range(size):
            ok = (r + a >= 0) & (r + a < H) & (c + b >= 0) & (c + b < W)
            np.maximum.at(img, (r[ok] + a, c[ok] + b), colour[ok])


def person(x, foot, tall, step=0.0):
    """Somebody standing or walking: the shape, 0..1 (nobody in particular)."""
    q = tall / 1.8; s = .16 * np.sin(step)
    m = poly([(x - .21 * q, foot + 1.42 * q), (x + .21 * q, foot + 1.42 * q), (x + .17 * q, foot + .75 * q), (x - .17 * q, foot + .75 * q)])
    for k in (-1, 1): m = np.maximum(m, poly([(x + (k * .09 - .09) * q, foot + .8 * q), (x + (k * .09 + .09) * q, foot + .8 * q), (x + (k * (.06 + s) + .07) * q, foot), (x + (k * (.06 + s) - .07) * q, foot)]))
    a = np.linspace(0, 2 * np.pi, 13)
    return np.maximum(m, poly(np.stack([x + .13 * q * np.cos(a), foot + (1.62 + .16 * np.sin(a)) * q], -1)))


def near(img, x, y, r, reach=1.15):
    """The part of the picture round a small round thing: (that part, across, up) in its own radii, or None off screen."""
    r = max(float(r), 1e-4); q = r * reach
    c0, c1 = int((x - q + 1) / 2 * W), int((x + q + 1) / 2 * W) + 2; r0, r1 = int((1 - (y + q) / TALL) / 2 * H), int((1 - (y - q) / TALL) / 2 * H) + 2
    c0, r0, c1, r1 = max(c0, 0), max(r0, 0), min(c1, W), min(r1, H)
    if c1 <= c0 or r1 <= r0: return None
    u = ((np.arange(c0, c1, dtype=np.float32) + .5) / W * 2 - 1 - x) / r; v = ((1 - (np.arange(r0, r1, dtype=np.float32) + .5) / H * 2) * TALL - y) / r
    return img[r0:r1, c0:c1], *np.meshgrid(u, v)
