"""The CS-explainer kit (algorithm.races, style `cs`): vector drawing at full size with cairo, text from the repo's
fonts through Pillow masks (no system fonts needed), a bloom pass, eased motion and a beat clock.

A scene subclasses Scene: `self.beats` long, `draw(c, b)` paints one frame at beat position b (float, from 0) on a
cairo context already holding the background. Helpers: ease curves, text(), formula-looking text in Latin Modern,
iso() for low-poly 3D boxes lit from one side, glow strokes. Everything on screen is computed, never typed in."""
import math, os
import numpy as np
import cairocffi as cairo
import cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
FONT = {k: os.path.join(REPO, 'fonts', v) for k, v in dict(
    sans='Inter-Medium.otf', semi='Inter-SemiBold.otf', bold='Inter-Bold.otf', xbold='Inter-ExtraBold.otf',
    tex='lmroman10-regular.otf', texi='lmroman10-italic.otf', texb='lmroman10-bold.otf', mono='lmmono10-regular.otf', sym='DejaVuSansMono-Bold.ttf', cond='BarlowCondensed-Medium.ttf', heavy='Anton-Regular.ttf').items()}

# 3Blue1Brown-like: a near-black blue ground and saturated, slightly soft accents
BG = (11, 14, 22)
C = dict(white=(236, 238, 242), grey=(128, 136, 150), dim=(58, 64, 78), blue=(88, 196, 221), teal=(92, 208, 179),
         green=(131, 193, 103), yellow=(244, 211, 69), gold=(240, 172, 95), orange=(255, 134, 47), red=(252, 98, 85),
         pink=(255, 128, 191), purple=(154, 114, 172))


def rgb(col, a=1.0): return (col[0] / 255.0, col[1] / 255.0, col[2] / 255.0, a)


# ---- easing -------------------------------------------------------------------------------------------------------
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def ramp(b, b0, b1): return clamp((b - b0) / float(b1 - b0)) if b1 != b0 else float(b >= b0)
def smooth(t): t = clamp(t); return t * t * (3 - 2 * t)
def smoother(t): t = clamp(t); return t * t * t * (t * (t * 6 - 15) + 10)
def out_cubic(t): t = clamp(t); return 1 - (1 - t) ** 3
def out_back(t, s=1.7): t = clamp(t) - 1; return 1 + t * t * ((s + 1) * t + s)
def out_elastic(t):
    t = clamp(t)
    return 1.0 if t >= 1 else (0.0 if t <= 0 else 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * 2 * math.pi / 3) + 1)
def lerp(a, b, t): return a + (b - a) * t
def mixc(c1, c2, t): return tuple(int(round(lerp(x, y, clamp(t)))) for x, y in zip(c1, c2))


# ---- text ---------------------------------------------------------------------------------------------------------
_F, _T = {}, {}
def font(kind, size):
    k = (kind, int(size))
    if k not in _F: _F[k] = ImageFont.truetype(FONT[kind], int(size))
    return _F[k]


def _mask(s, kind, size, track=0):
    k = (s, kind, int(size), track)
    if k in _T: return _T[k]
    f = font(kind, size); asc, desc = f.getmetrics()
    if track:
        ws = [f.getlength(ch) for ch in s]; w = int(sum(ws) + track * max(0, len(s) - 1)) + 8
    else:
        w = int(f.getlength(s)) + 8
    h = asc + desc + 8; w4 = (w + 3) // 4 * 4
    im = Image.new('L', (w4, h), 0); d = ImageDraw.Draw(im)
    if track:
        x = 4
        for ch, cw in zip(s, ws): d.text((x, 4), ch, font=f, fill=255); x += cw + track
    else:
        d.text((4, 4), s, font=f, fill=255)
    a = np.array(im, np.uint8)
    surf = cairo.ImageSurface.create_for_data(memoryview(a.reshape(-1)), cairo.FORMAT_A8, w4, h, w4)
    _T[k] = (surf, a, w - 8, asc, desc)                     # keep `a` alive with the surface
    if len(_T) > 4000: _T.clear()
    return _T[k]


def text_w(s, kind='sans', size=40, track=0): return _mask(s, kind, size, track)[2]


def text(c, s, x, y, kind='sans', size=40, col=C['white'], a=1.0, anchor='c', track=0, scale=1.0):
    """Draw s with its baseline-middle at (x, y). anchor: 'l' left, 'c' centre, 'r' right. scale grows it about the
    anchor (it is drawn at size*scale, so it stays sharp)."""
    if a <= 0.003 or not s: return 0
    sz = max(4, int(round(size * scale)))
    surf, _, w, asc, desc = _mask(s, kind, sz, track)
    ox = {'l': 0, 'c': -w / 2.0, 'r': -w}[anchor]
    c.save(); c.set_source_rgba(*rgb(col, a))
    c.mask_surface(surf, x + ox - 4, y - (asc + desc) / 2.0 - 4 + desc * 0.15)
    c.restore()
    return w


def stack(c, parts, x, y, size=40, a=1.0, anchor='c', gap=0):
    """Several runs side by side on one line: parts = [(string, kind, colour), ...] (a formula: O( italic n ^2 ))."""
    ws = [text_w(s, k, sz if sz else size) for s, k, col, *rest in parts for sz in [rest[0] if rest else None]]
    total = sum(ws) + gap * (len(parts) - 1); x0 = {'l': x, 'c': x - total / 2.0, 'r': x - total}[anchor]
    for (s, k, col, *rest), w in zip(parts, ws):
        sz = rest[0] if rest else size; dy = rest[1] if len(rest) > 1 else 0
        text(c, s, x0, y + dy, k, sz, col, a, 'l'); x0 += w + gap
    return total


def big_o(expr, col, size=46):
    """O(...) in Latin Modern, the n in italic, powers raised: 'n^2' -> O(n²) drawn as runs."""
    out = [('O', 'tex', col, size), ('(', 'tex', col, size)]
    i = 0
    while i < len(expr):
        ch = expr[i]
        if ch == '^':
            out.append((expr[i + 1], 'tex', col, int(size * 0.62), -size * 0.36)); i += 2; continue
        if ch.isalpha() and ch in 'nk' and (i + 1 >= len(expr) or not expr[i + 1].isalpha()) and (i == 0 or not expr[i - 1].isalpha()):
            out.append((ch, 'texi', col, size))
        else:
            j = i
            while j < len(expr) and expr[j] not in '^' and not (expr[j] in 'nk' and (j + 1 >= len(expr) or not expr[j + 1].isalpha()) and (j == 0 or not expr[j - 1].isalpha())): j += 1
            out.append((expr[i:j], 'tex', col, size)); i = j; continue
        i += 1
    out.append((')', 'tex', col, size))
    return out


def dots(c, b, kick=0.0, step=64, col=(40, 46, 60)):
    """A faint dot grid drifting upward with the beat: the page is never quite still."""
    off = (b * 9.0) % step
    c.set_source_rgba(*rgb(col, 0.55 + 0.25 * kick))
    for y in np.arange(-step + step - off, H + step, step):
        for x in np.arange(step / 2, W, step):
            c.rectangle(x - 1.5, y - 1.5, 3, 3)
    c.fill()


# ---- shapes -------------------------------------------------------------------------------------------------------
def rrect(c, x, y, w, h, r):
    r = min(r, w / 2.0, h / 2.0)
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()


def fill(c, col, a=1.0): c.set_source_rgba(*rgb(col, a)); c.fill()
def stroke(c, col, wdt=3.0, a=1.0, keep=False):
    c.set_source_rgba(*rgb(col, a)); c.set_line_width(wdt); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    (c.stroke_preserve if keep else c.stroke)()


def poly(c, pts, close=True):
    c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    if close: c.close_path()


def partial(c, pts, t):
    """The first share t of a polyline, by length (for drawing curves on)."""
    pts = np.asarray(pts, float)
    if len(pts) < 2 or t <= 0: return None
    seg = np.hypot(*np.diff(pts, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)]); L = cum[-1] * clamp(t)
    k = int(np.searchsorted(cum, L)); k = max(1, min(k, len(pts) - 1))
    f = (L - cum[k - 1]) / (seg[k - 1] + 1e-9); end = pts[k - 1] + (pts[k] - pts[k - 1]) * f
    out = np.vstack([pts[:k], end]); c.move_to(*out[0])
    for p in out[1:]: c.line_to(*p)
    return end


def iso(c, x, y, z, w, d, h, col, a=1.0, edge=None, S=1.0, ang=(0.866, 0.5)):
    """A box in isometric projection: base corner (x, y, z) in scene units, size w (along +x, to the right-down),
    d (along +y, left-down), h (up). The screen origin is set by the caller's transform. Three faces, lit from the
    upper left: top bright, left mid, right dark, with a thin light edge on top."""
    cx, sy = ang
    P = lambda X, Y, Z: ((X - Y) * cx * S, ((X + Y) * sy - Z) * S)
    top = [P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)]
    left = [P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)]
    right = [P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)]
    poly(c, left); fill(c, mixc(col, (0, 0, 0), 0.42), a)
    poly(c, right); fill(c, mixc(col, (0, 0, 0), 0.62), a)
    poly(c, top); fill(c, mixc(col, (255, 255, 255), 0.08), a)
    if edge:
        poly(c, top); stroke(c, edge, 2.0, a * 0.9)
    return top


# ---- the frame ----------------------------------------------------------------------------------------------------
class Frame:
    """One cairo surface reused every frame, the background, and the bloom."""
    def __init__(self, seed=0):
        self.a = np.zeros((H, W, 4), np.uint8)
        self.surf = cairo.ImageSurface.create_for_data(memoryview(self.a.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.hypot((xx - W * 0.5) / W, (yy - H * 0.42) / H)
        lift = np.clip(1 - r * 1.6, 0, 1) ** 2
        bg = np.stack([BG[2] + 14 * lift, BG[1] + 10 * lift, BG[0] + 8 * lift], -1)      # BGR
        self.bg = np.dstack([bg, np.full((H, W), 255.0)]).astype(np.uint8)
        vig = np.clip(1.0 - 0.55 * np.clip(r * 1.25 - 0.35, 0, 1) ** 1.6, 0, 1)
        self.vig = vig[..., None].astype(np.float32)
        self.grain = np.random.default_rng(seed).integers(-5, 6, (4, H // 2, W // 2, 1)).astype(np.int16)

    def begin(self):
        self.a[:] = self.bg; c = cairo.Context(self.surf); c.set_antialias(cairo.ANTIALIAS_GOOD); return c

    def finish(self, i, bloom=0.85):
        self.surf.flush()
        img = self.a[..., :3]                                    # BGR
        small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        bright = cv2.subtract(small, (70, 70, 70, 0))
        g1 = cv2.GaussianBlur(bright, (0, 0), 6); g2 = cv2.GaussianBlur(bright, (0, 0), 18)
        glow = cv2.addWeighted(g1, 0.9 * bloom, g2, 0.8 * bloom, 0)
        out = cv2.add(img, cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR))
        out = (out.astype(np.float32) * self.vig).astype(np.int16)
        gr = cv2.resize(self.grain[i % 4], (W, H), interpolation=cv2.INTER_NEAREST)
        out = np.clip(out + gr[..., None], 0, 255).astype(np.uint8)
        return cv2.cvtColor(out, cv2.COLOR_BGR2RGB)
