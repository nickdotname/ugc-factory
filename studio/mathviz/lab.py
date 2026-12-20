"""Math In Time, the six-bar explainers (2026-12-19): what every 24-beat-only scene shares, on top of kit.py.

A scene made with this has ONE choreography: 24 beats (8-14 s on the album's tempos), its question on frame 0 at
full alpha over a dim picture of what is coming, one step on each beat, the payoff from beat 18, and the last 9
frames fading into frame 0 (kit.render) so it loops. Words stay inside x 90-990, y 250-1500 (say() shrinks a line).

    from lab import *
    SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
    def frame(i):
        k, kick, c = begin(CL, BG, i)
        ...draw on c (float32 RGB)...
        hook(c, ST, k, kick, [('why do odd numbers', 74, ST.fg, 470), ('a square?', 132, ST.a, 1250)])
        return end(c, ST, CL, CREDIT, k, kick, HITS)
"""
import sys, os, math, random
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import knobs as K

BEATS = 24
TITLE, END = 2.4, 18.0          # the hook fades from here; the payoff starts here


def setup(slug, b0):
    """The song, the look and the clock of a six-bar scene."""
    slug, b0, seed = conf(slug, b0)
    st = Style(seed)
    cl = Clock(slug, b0, BEATS, loop=True)
    return slug, seed, st, cl, credit(slug), background(st), FONTS[st.font]


def knob(name, options, seed, salt, weights=None):
    """A scene's own seeded choice (which number, which curve), through knobs so it is recorded and can be set."""
    return K.pick(name, options, random.Random(seed * 7919 + salt), weights=weights)


def mix(c1, c2, t): return tuple(int(a * (1 - t) + b * t) for a, b in zip(c1, c2))


def begin(cl, bg, i):
    return cl.beat(i), float(cl.kick[i]), bg.copy()


def shown(k, at=TITLE - 0.2, d=0.6):
    """0 while the hook is up, 1 once the picture has come in."""
    return float(ease_out((k - at) / d))


def pop(k, at, d=0.45): return float(ease_back((k - at) / d))
def rise(k, at, d=0.5): return float(ease_out((k - at) / d))


_CMAP = {}
def covers(path, s):
    """Whether this font has a glyph for every character of s (Poppins has no arrow, Montserrat no phi)."""
    if path not in _CMAP:
        try:
            from fontTools.ttLib import TTFont
            with TTFont(path, lazy=True) as f: _CMAP[path] = set(f.getBestCmap())
        except Exception: _CMAP[path] = None
    return _CMAP[path] is None or all(ord(ch) in _CMAP[path] or ch == ' ' for ch in s)


def face(path, s):
    """path, or the first of the kit's other faces that can write s: never a missing-glyph box on screen."""
    for p in (path, FONTS['inter'], FONTS['montserrat'], INTER, MONO):
        if covers(p, s): return p
    return MONO


def put(c, s, path, size, color, y, alpha=1.0, scale=1.0, x=W / 2, maxw=SAFE_W):
    """One centred line of words, shrunk to the safe width."""
    if alpha > 0.004 and scale > 0.01: paste(c, say(s, face(path, s), size, color, maxw), x, y, scale, min(1.0, alpha))


def label(c, s, path, size, color, x, y, alpha=1.0, anchor='m'):
    """A small label at (x, y): anchor 'l' (x is its left edge), 'm' (centre) or 'r' (right edge)."""
    if alpha <= 0.004: return
    sp = text(s, F(face(path, s), size), color); w = sp.shape[1] / SS - 24
    paste(c, sp, x + (w / 2 if anchor == 'l' else -w / 2 if anchor == 'r' else 0), y, 1, min(1.0, alpha))


def hook(c, st, k, kick, lines, until=TITLE):
    """The question, whole and at full alpha on frame 0 (the cover), gone half a beat after `until`.
    lines: (words, size, colour, y); the last line breathes with the kick."""
    if k >= until + 0.8: return
    a = 1 - float(ease_out((k - until) / 0.5))
    for j, (s, size, color, y) in enumerate(lines):
        put(c, s, FONTS[st.font], size, color, y, a, 1 + (0.05 * kick if j == len(lines) - 1 else 0))


def payoff(c, st, k, kick, big, colour, small=(), at=END, y=1215, size=96):
    """The resolve: one or two big lines popping a beat apart, then quiet lines under them. big: [(words, colour)]."""
    yy = y
    for j, (s, col) in enumerate(big):
        e = pop(k, at + j); put(c, s, FONTS[st.font], size if j == len(big) - 1 else int(size * 0.72), col, yy, e, e * (1 + (0.05 * kick if j == len(big) - 1 else 0)))
        yy += int(size * 1.08) if j < len(big) - 1 else int(size * 0.98)
    for j, s in enumerate(small):
        put(c, s, INTER, 40, st.muted if j else st.fg, yy + 6 + 54 * j, rise(k, at + len(big) + 0.6 + 1.3 * j, 0.6))


def dots(c, pts, r, color, alpha=1.0):
    """Many filled discs as one layer (one mask, one blend): thousands a frame."""
    P = np.asarray(pts, np.float64).reshape(-1, 2)
    if not len(P) or alpha <= 0.004: return
    rr = np.broadcast_to(np.asarray(r, np.float64), (len(P),))
    pad = float(rr.max()) + 3
    x0 = max(0, int(P[:, 0].min() - pad)); y0 = max(0, int(P[:, 1].min() - pad)); x1 = min(W, int(P[:, 0].max() + pad) + 1); y1 = min(H, int(P[:, 1].max() + pad) + 1)
    if x1 <= x0 or y1 <= y0: return
    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    q = np.round((P - (x0, y0)) * 16).astype(np.int32); ri = np.maximum(1, np.round(rr * 16)).astype(np.int32)
    for (x, y), rad in zip(q.tolist(), ri.tolist()): cv2.circle(m, (x, y), rad, 255, -1, cv2.LINE_AA, shift=4)
    a = (m.astype(np.float32) * (alpha / 255.0))[..., None]; reg = c[y0:y1, x0:x1]
    reg *= (1 - a); reg += a * np.array(color, np.float32)


def blit(c, img, x0, y0, alpha=1.0, mask=None):
    """A ready picture (float32 RGB, or uint8), or one colour through a mask, with its top-left corner at (x0, y0);
    mask: its own 0..1 alpha."""
    if alpha <= 0.004: return
    img = np.asarray(img, np.float32)                            # a flat colour (3,) with a mask is a stencil
    h, w = (mask if img.ndim == 1 else img).shape[:2]; reg = c[y0:y0 + h, x0:x0 + w]
    if mask is None:
        if alpha >= 0.996: reg[:] = img
        else: reg *= (1 - alpha); reg += img.astype(np.float32) * alpha
    else:
        a = (mask * alpha)[..., None]; reg *= (1 - a); reg += a * img


def seg(c, a, b, color, width=3, alpha=1.0):
    """A straight line; alpha < 1 is done by mixing the colour (callers pass a colour already mixed toward bg)."""
    poly(c, [a, b], color, width)


def end(c, st, cl, credit_, k, kick, hits, zoom=1.0, cx=W / 2, cy=H / 2):
    """Shake on the hits, the bloom and camera, then the progress bar and credit: the frame as uint8."""
    amp, ph = shake_at(k, hits, st)
    return overlay_fixed(finish(c, k, amp, ph, zoom + 0.010 * kick, cx, cy, st), st, k, cl.beats, credit_)


def commas(n): return '{:,}'.format(int(n))
