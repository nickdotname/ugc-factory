"""3D for the letter grid (the fine cover-art scenes): a ray through every letter cell, a few things for it to hit,
and lines that lie on a surface and lean the way they run on screen.

Why (2026-12-08): the reference pages (@ascii.in.motion: 965K and 270K views on a page of five posts) are not flat
pictures in big letters. They are lit 3D scenes on a fine grid (about 120 letters across), drawn in strokes that follow
the surface, in two colours and white on black, with one bright thing to look at. Ours were 77 x 32 flat pictures.
A scene sets CELL = (9, 16) and GRID = (60, 120) and builds its picture from these helpers; y is up, x to the right,
z away from the eye.
"""
import numpy as np
import ink


def unit(v):
    v = np.asarray(v, np.float32)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def camera(R, C, eye, look, fov=60.0):
    """One ray a letter cell: (eye, directions R x C x 3)."""
    eye = np.asarray(eye, np.float32); f = unit(np.asarray(look, np.float32) - eye)
    r = unit(np.cross((0, 1, 0), f)); u = np.cross(f, r)
    k = np.tan(np.radians(fov) / 2); tall = R * ink.CH / (C * ink.CW)
    global _CAM; _CAM = (eye, f, r, u, k, tall, R, C)
    x = np.linspace(-k, k, C, dtype=np.float32)[None, :, None]; y = np.linspace(k * tall, -k * tall, R, dtype=np.float32)[:, None, None]
    return eye, unit(f + x * r + y * u)


def ground(eye, d, height, far=70.0, steps=64):
    """How far along each ray the ground y = height(x, z) is (inf where the ray never lands)."""
    t = np.full(d.shape[:2], 0.05, np.float32); lo = t.copy(); hit = np.zeros(t.shape, bool)
    for _ in range(steps):
        p = eye + d * t[..., None]
        above = p[..., 1] - height(p[..., 0], p[..., 2])
        hit |= above < 0
        lo = np.where(hit, lo, t)
        t = np.where(hit | (t > far), t, t + np.maximum(0.02, 0.55 * above) + 0.01 * t)
    for _ in range(6):                                                           # close in on the landing point
        m = 0.5 * (lo + t); p = eye + d * m[..., None]
        under = p[..., 1] - height(p[..., 0], p[..., 2]) < 0
        t = np.where(hit & under, m, t); lo = np.where(hit & ~under, m, lo)
    return np.where(hit & (t < far), t, np.inf)


def ball(eye, d, c, r):
    """A sphere: (distance, outward normal); distance is inf where the ray misses."""
    c = np.asarray(c, np.float32); oc = eye - c; b = (d * oc).sum(-1); q = b * b - (oc * oc).sum(-1) + r * r
    t = np.where(q > 0, -b - np.sqrt(np.maximum(q, 0)), np.inf); t = np.where(t > 0, t, np.inf)
    return t, unit(eye + d * np.where(np.isfinite(t), t, 0)[..., None] - c)


def post(eye, d, x, z, r, y0, y1):
    """An upright round post from y0 to y1 at (x, z), radius r (a number or a function of height): (distance, normal)."""
    ox, oz = eye[0] - x, eye[2] - z; a = d[..., 0] ** 2 + d[..., 2] ** 2 + 1e-9
    t = np.full(d.shape[:2], np.inf, np.float32); n = np.zeros(d.shape, np.float32)
    rr = r if callable(r) else (lambda y: r)
    for _ in range(3):                                                           # the radius depends on the height hit
        y = eye[1] + d[..., 1] * np.where(np.isfinite(t), t, 0); rad = rr(np.clip(y, y0, y1))
        b = d[..., 0] * ox + d[..., 2] * oz; q = b * b - a * (ox * ox + oz * oz - rad * rad)
        t = np.where(q > 0, (-b - np.sqrt(np.maximum(q, 0))) / a, np.inf)
    y = eye[1] + d[..., 1] * np.where(np.isfinite(t), t, 0)
    t = np.where((t > 0) & (y >= y0) & (y <= y1), t, np.inf)
    p = eye + d * np.where(np.isfinite(t), t, 0)[..., None]
    n[..., 0] = p[..., 0] - x; n[..., 2] = p[..., 2] - z
    return t, unit(n)


def lines(s):
    """Lines that lie on a surface, one wherever the number s passes a half (0.5, 1.5, ...): (ink, letter, crowd).
    ink 0..1 is how close a cell is to its line (1 on it, 0 midway to the next), so a scene can light the strokes and
    leave the gaps dim; each letter leans the way the line runs on screen ( - _ \u00af / | \\ ); crowd 0..1 is how far
    the lines have run together (far away), where a scene draws dots instead."""
    gy, gx = np.gradient(s.astype(np.float32)); gx /= ink.CW; gy /= ink.CH       # change of s a pixel
    span = np.abs(gx) * ink.CW + np.abs(gy) * ink.CH                             # what one cell covers
    f = s - np.floor(s) - 0.5
    letter = ink.slope(np.arctan2(gx, -gy))
    off = -f / np.where(np.abs(gy) > 1e-9, gy, 1e-9)                             # px from the cell's middle down to the line
    flat = (letter == '-') & (np.abs(off) < ink.CH)
    letter = np.where(flat & (off > ink.CH * 0.22), '_', np.where(flat & (off < -ink.CH * 0.22), '\u00af', letter))
    crowd = np.nan_to_num(np.clip((span - 0.45) / 0.45, 0, 1), nan=1.0)
    stroke = np.clip(1.25 - np.abs(f) / np.maximum(0.5 * span, 0.16), 0, 1)      # a stroke about one cell wide
    return stroke * (1 - crowd) + 0.5 * crowd, letter, crowd


def beam(eye, d, src, aim, spread=0.05, reach=30.0):
    """A cone of light from src along aim, seen through the air: brightness 0..1 for each ray."""
    src = np.asarray(src, np.float32); aim = unit(aim)
    w = eye - src; b = (d * aim).sum(-1); dd = (d * w).sum(-1); e = (aim * w).sum(-1)
    den = 1 - b * b + 1e-6
    sc = np.clip((b * e - dd) / den, 0, None)                                    # along the ray
    tc = np.clip((e - b * dd) / den, 0, reach)                                   # along the beam
    gap = np.linalg.norm(w + d * sc[..., None] - aim * tc[..., None], axis=-1)
    wide = 0.03 + spread * tc
    return np.exp(-(gap / wide) ** 2) * np.clip(1 - tc / reach, 0, 1) ** 1.5 * (tc > 0.05), sc


def spot(p):
    """The letter cell (row, column) a point in space falls on, through the last camera made."""
    eye, f, r, u, k, tall, R, C = _CAM
    v = np.asarray(p, np.float32) - eye; depth = max(float(v @ f), 1e-3)
    return int(round((1 - float(v @ u) / depth / (k * tall)) / 2 * (R - 1))), int(round((float(v @ r) / depth / k + 1) / 2 * (C - 1)))


def stroke(ch, col, a, b, colour, wide=1):
    """A straight bar from point a to point b in space, drawn in the line letter for its lean."""
    (r0, c0), (r1, c1) = spot(a), spot(b); n = max(abs(r1 - r0), abs(c1 - c0), 1)
    letter = str(ink.slope(np.arctan2((r1 - r0) * ink.CH, (c1 - c0) * ink.CW)))
    for j in range(n + 1):
        r_ = int(round(r0 + (r1 - r0) * j / n)); c_ = int(round(c0 + (c1 - c0) * j / n))
        for w in range(wide):
            if 0 <= r_ < ch.shape[0] and 0 <= c_ + w < ch.shape[1]: ch[r_, c_ + w] = letter; col[r_, c_ + w] = colour


def tube(eye, d, bend, radius, floor=0.0, far=60.0, steps=48):
    """Inside a round tunnel that runs along z and bends sideways by bend(z): distance to the wall or the flat floor."""
    t = np.full(d.shape[:2], 0.1, np.float32)
    for _ in range(steps):
        p = eye + d * t[..., None]
        gap = np.minimum(radius - np.hypot(p[..., 0] - bend(p[..., 2]), p[..., 1] - radius * 0.62), p[..., 1] - floor)
        t = np.where(t < far, t + np.maximum(gap, 0.0) * 0.9 + 0.004, t)
    return np.minimum(t, far)
