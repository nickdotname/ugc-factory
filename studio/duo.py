"""The duo: two drawn characters who appear across the network's videos (Dylan, 2026-12-18: "use these two in most of the
content across the accounts just in different styles... two guys wearing Santa/elf hats, red and blue", after the
EDUCATION cover art).

Names (Dylan, 2026-12-20): when a script calls them by name, Red (Santa hat) is Dylan and Blue (elf hat) is Nick.

They are characters, never people: a red one in a floppy Santa hat and a blue one in a pointed elf hat, each in a shirt
of his colour open over a white one. No faces from photos, no likeness: a renderer draws them in its own style (neon
line, chibi, low poly, sims). This module holds the palette, a cairo hat any 2D style can put on a head, and the same
hat for renderers that draw in numpy/OpenCV or PIL (2026-12-19), so nobody redraws it:

    duo.hat(c, x, y, r, tilt_deg, 'santa' | 'elf', line=None, alpha=1.0)    # cairo; (x, y) the head's centre, r its radius
    duo.head(c, x, y, r, tilt_deg, kind, alpha=1.0)                         # cairo; a pale head with two dot eyes wearing it
    duo.hat_cv(img, x, y, r, tilt_deg, kind, alpha=1.0, gain=1.0)           # the same hat on an RGB array (uint8 or float)
    duo.ball_cv(img, x, y, r, kind, tilt_deg)                               # a ball of his colour wearing it (physics, races)
    duo.head_cv(img, x, y, r, kind, tilt_deg)                               # a pale head with two dot eyes wearing it (markers)
    duo.avatar(kind, size) / duo.sticker(size)                              # PIL RGBA: a round contact avatar / the two side by side
    duo.box_person(kind)                                                    # [(lo, hi, rgb)] boxes, y up, feet at 0: low-poly scenes
    duo.other(kind), duo.kinds(pick)                                        # 'santa' <-> 'elf'; a `duo` knob's value -> who is drawn

A `duo` knob (studio/knobs.py) is how a style turns them on: 'santa' / 'elf' (who leads; the other one is second where
there are two things) or 'none'; about four videos in five have them (PICK, ODDS).
"""
import math
from functools import lru_cache

RED, RED_DARK = (222, 52, 44), (150, 26, 24)
BLUE, BLUE_DARK = (44, 150, 238), (22, 84, 160)
BLUE_BAND = (150, 214, 255)
FUR = (246, 244, 240)
WHO = {'santa': dict(main=RED, dark=RED_DARK), 'elf': dict(main=BLUE, dark=BLUE_DARK)}


def _rgb(col, a): return (col[0] / 255.0, col[1] / 255.0, col[2] / 255.0, a)


def hat(c, x, y, r, tilt=0.0, kind='santa', line=None, alpha=1.0, lw=None):
    """A hat sitting on a head of radius r centred at (x, y), tilted by `tilt` degrees (+ = toward screen right).
    santa: a soft red cone flopping to one side, white fur brim, white pompom. elf: a tall blue cone, a light-blue band,
    a white pompom on the tip. `line` outlines it (a neon style passes its line colour)."""
    lw = lw or max(1.5, r * 0.12)
    c.save(); c.translate(x, y); c.rotate(math.radians(tilt))
    brim_y = -r * 0.62; bw = r * 1.08
    if kind == 'santa':
        c.move_to(-bw * 0.95, brim_y)
        c.curve_to(-bw * 0.7, brim_y - r * 1.25, bw * 0.4, brim_y - r * 1.55, bw * 1.35, brim_y - r * 0.55)   # flops right
        c.curve_to(bw * 1.1, brim_y - r * 0.75, bw * 0.75, brim_y - r * 0.55, bw * 0.95, brim_y)
        c.close_path(); c.set_source_rgba(*_rgb(RED, alpha)); c.fill_preserve()
        if line: c.set_source_rgba(*_rgb(line, alpha)); c.set_line_width(lw); c.stroke()
        else: c.new_path()
        tip = (bw * 1.38, brim_y - r * 0.5)
    else:
        c.move_to(-bw * 0.9, brim_y); c.curve_to(-bw * 0.6, brim_y - r * 1.2, -bw * 0.1, brim_y - r * 1.9, bw * 0.15, brim_y - r * 2.25)
        c.curve_to(bw * 0.35, brim_y - r * 1.6, bw * 0.75, brim_y - r * 0.9, bw * 0.9, brim_y); c.close_path()
        c.set_source_rgba(*_rgb(BLUE, alpha)); c.fill_preserve()
        if line: c.set_source_rgba(*_rgb(line, alpha)); c.set_line_width(lw); c.stroke()
        else: c.new_path()
        c.move_to(-bw * 0.55, brim_y - r * 0.62); c.line_to(bw * 0.55, brim_y - r * 0.62)                    # the light band
        c.set_source_rgba(*_rgb(BLUE_BAND, alpha)); c.set_line_width(r * 0.28); c.stroke()
        tip = (bw * 0.15, brim_y - r * 2.25)
    # fur brim and pompom
    c.save(); c.translate(0, brim_y); c.scale(1, 0.32); c.arc(0, 0, bw, 0, 2 * math.pi); c.restore()
    c.set_source_rgba(*_rgb(FUR, alpha)); c.fill()
    c.arc(tip[0], tip[1], r * 0.26, 0, 2 * math.pi); c.fill()
    c.restore()


def head(c, x, y, r, tilt=0.0, kind='santa', alpha=1.0):
    """cairo: one of them as a marker: a pale head ringed in his colour, two dot eyes, his hat (head_cv's twin)."""
    who = WHO[kind]
    c.arc(x, y, r, 0, 2 * math.pi); c.set_source_rgba(*_rgb(who['main'], alpha)); c.fill()
    c.arc(x, y, r * 0.84, 0, 2 * math.pi); c.set_source_rgba(*_rgb(HEAD, alpha)); c.fill()
    c.set_source_rgba(*_rgb((26, 26, 36), alpha))
    for sx in (-1, 1): c.arc(x + sx * r * 0.34, y + r * 0.02, max(0.6, r * 0.12), 0, 2 * math.pi); c.fill()
    hat(c, x, y, r, tilt, kind, alpha=alpha)


# ---------------------------------------------------------------- the same hat without cairo (numpy / OpenCV / PIL)
HEAD = (246, 238, 236)                      # the characters' heads: pale paper, never a skin tone or a face from a photo
PICK, ODDS = ['santa', 'elf', 'none'], [2, 2, 1]     # the usual `duo` knob: K.pick('duo', duo.PICK, rng, weights=duo.ODDS): on four in five, either one leading


def other(kind): return 'elf' if kind == 'santa' else 'santa'


def kinds(pick, n=2):
    """Who a `duo` knob's value puts on n things: 'santa' -> ['santa', 'elf', 'santa', ...]; 'none' -> []."""
    if pick not in WHO: return []
    return [pick if k % 2 == 0 else other(pick) for k in range(n)]


def _bez(p0, p1, p2, p3, n=12):
    out = []
    for k in range(1, n + 1):
        t = k / n; u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def _oval(cx, cy, rx, ry, n=28): return [(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n)) for k in range(n)]


def hat_polys(r, kind='santa'):
    """The hat of hat() as filled polygons [(points, rgb)], back to front, around a head of radius r centred on (0, 0)
    (y down). The same outline as the cairo one, so every style's hat is one drawing."""
    brim_y = -r * 0.62; bw = r * 1.08
    if kind == 'santa':
        cone = [(-bw * 0.95, brim_y)] + _bez((-bw * 0.95, brim_y), (-bw * 0.7, brim_y - r * 1.25), (bw * 0.4, brim_y - r * 1.55), (bw * 1.35, brim_y - r * 0.55)) \
            + _bez((bw * 1.35, brim_y - r * 0.55), (bw * 1.1, brim_y - r * 0.75), (bw * 0.75, brim_y - r * 0.55), (bw * 0.95, brim_y))
        out = [(cone, RED)]; tip = (bw * 1.38, brim_y - r * 0.5)
    else:
        cone = [(-bw * 0.9, brim_y)] + _bez((-bw * 0.9, brim_y), (-bw * 0.6, brim_y - r * 1.2), (-bw * 0.1, brim_y - r * 1.9), (bw * 0.15, brim_y - r * 2.25)) \
            + _bez((bw * 0.15, brim_y - r * 2.25), (bw * 0.35, brim_y - r * 1.6), (bw * 0.75, brim_y - r * 0.9), (bw * 0.9, brim_y))
        y = brim_y - r * 0.62; h = r * 0.14
        out = [(cone, BLUE), ([(-bw * 0.55, y - h), (bw * 0.55, y - h), (bw * 0.55, y + h), (-bw * 0.55, y + h)], BLUE_BAND)]
        tip = (bw * 0.15, brim_y - r * 2.25)
    out.append((_oval(0, brim_y, bw, bw * 0.32), FUR)); out.append((_oval(tip[0], tip[1], r * 0.26, r * 0.26, 16), FUR))
    return out


@lru_cache(maxsize=512)
def _patch(kind, r2, tilt, under, hat):
    """A premultiplied RGBA float patch of the hat (and what is under it) for a head of radius r2 / 2 px, drawn three
    times too big and shrunk so its edges are smooth. -> (patch, the head centre's x, y inside it)."""
    import numpy as np, cv2
    r = r2 / 2.0; SS = 3; pad = int(math.ceil(r * 3.4)) + 3; n = (2 * pad + 1) * SS
    rgb = np.zeros((n, n, 3), np.uint8); al = np.zeros((n, n), np.uint8); c = n / 2.0
    ca, sa = math.cos(math.radians(tilt)), math.sin(math.radians(tilt)); who = WHO[kind]
    def P(x, y): return (int(round((c + x * SS) * 16)), int(round((c + y * SS) * 16)))
    def disc(x, y, rad, col):
        cv2.circle(rgb, P(x, y), int(rad * SS * 16), col, -1, cv2.LINE_AA, 4); cv2.circle(al, P(x, y), int(rad * SS * 16), 255, -1, cv2.LINE_AA, 4)
    if under == 'ball':                                  # a ball of his colour: a darker rim, a soft highlight
        disc(0, 0, r, who['dark']); disc(-r * 0.04, -r * 0.05, r * 0.88, who['main'])
        disc(-r * 0.34, -r * 0.2, r * 0.2, tuple(int(v + (255 - v) * 0.55) for v in who['main']))
    elif under == 'head':                                # the pale head, ringed in his colour, two dot eyes
        disc(0, 0, r, who['main']); disc(0, 0, r * 0.84, HEAD)
        for sx in (-1, 1): disc(sx * r * 0.34 * ca + r * 0.02 * sa, sx * r * 0.34 * sa + r * 0.02, max(0.6, r * 0.12), (26, 26, 36))
    for pts, col in (hat_polys(r, kind) if hat else ()):
        q = np.array([P(x * ca - y * sa, x * sa + y * ca) for x, y in pts], np.int32)
        cv2.fillPoly(rgb, [q], col, cv2.LINE_AA, 4); cv2.fillPoly(al, [q], 255, cv2.LINE_AA, 4)
    m = 2 * pad + 1
    a = cv2.resize(al, (m, m), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    pm = cv2.resize(rgb.astype(np.float32) * (al[..., None] / 255.0), (m, m), interpolation=cv2.INTER_AREA)   # premultiplied
    pm.setflags(write=False); a.setflags(write=False)
    return pm, a, pad


def _stamp(img, x, y, r, tilt, kind, under, alpha, gain, bgr, hat=True):
    if kind not in WHO or r < 1.5: return
    pm, a, pad = _patch(kind, max(3, int(round(r * 2))), int(round(tilt / 2.0)) * 2, under, bool(hat))
    H, W = img.shape[:2]; x0, y0 = int(round(x)) - pad, int(round(y)) - pad; m = 2 * pad + 1
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + m), min(H, y0 + m)
    if X1 <= X0 or Y1 <= Y0: return
    p = pm[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; k = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None] * alpha
    if bgr: p = p[..., ::-1]
    reg = img[Y0:Y1, X0:X1]; c3 = reg[..., :3]
    res = c3 * (1 - k) + p * (alpha * gain)
    reg[..., :3] = res if img.dtype.kind == 'f' else res.clip(0, 255).astype(img.dtype)
    if reg.shape[-1] == 4:                                 # an RGBA canvas keeps its own coverage
        a4 = reg[..., 3:4].astype('float32'); top = 255.0 if img.dtype.kind != 'f' else 1.0
        reg[..., 3:4] = (a4 + (top - a4) * k).astype(img.dtype)


def hat_cv(img, x, y, r, tilt=0.0, kind='santa', alpha=1.0, gain=1.0, bgr=False):
    """hat() for an image array (H x W x 3 or 4, uint8 or float in 0..255): the hat on a head of radius r centred at
    (x, y), tilted `tilt` degrees. gain scales its brightness (a renderer that adds bloom to a float layer passes < 1
    or > 1); bgr for OpenCV-ordered images."""
    _stamp(img, x, y, r, tilt, kind, None, alpha, gain, bgr)


def ball_cv(img, x, y, r, kind='santa', tilt=0.0, alpha=1.0, gain=1.0, bgr=False, hat=True):
    """A ball of his colour (red / blue) wearing his hat: the duo where the thing on screen is a ball."""
    _stamp(img, x, y, r, tilt, kind, 'ball', alpha, gain, bgr, hat)


def head_cv(img, x, y, r, kind='santa', tilt=0.0, alpha=1.0, gain=1.0, bgr=False):
    """A pale head ringed in his colour, two dot eyes, his hat: a marker, a cursor, a racer."""
    _stamp(img, x, y, r, tilt, kind, 'head', alpha, gain, bgr)


def _bust(a, cx, cy, r, kind, tilt=0.0, clip_y=None):
    """Head, hat and shoulders (his shirt open over a white one) on an RGBA uint8 array; r is the head's radius."""
    import numpy as np, cv2
    who = WHO[kind]; S = 16
    def P(x, y): return (int(round(x * S)), int(round(y * S)))
    sh = np.array([P(cx - r * 1.75, cy + r * 3.2), P(cx - r * 1.6, cy + r * 1.45), P(cx - r * 0.7, cy + r * 0.95), P(cx + r * 0.7, cy + r * 0.95),
                   P(cx + r * 1.6, cy + r * 1.45), P(cx + r * 1.75, cy + r * 3.2)], np.int32)
    cv2.fillPoly(a, [sh], who['main'] + (255,), cv2.LINE_AA, 4)
    v = np.array([P(cx - r * 0.42, cy + r * 0.95), P(cx + r * 0.42, cy + r * 0.95), P(cx + r * 0.3, cy + r * 3.2), P(cx - r * 0.3, cy + r * 3.2)], np.int32)
    cv2.fillPoly(a, [v], FUR + (255,), cv2.LINE_AA, 4)
    for sx in (-1, 1):                                                                    # the open shirt's edges
        cv2.line(a, P(cx + sx * r * 0.42, cy + r * 0.95), P(cx + sx * r * 0.3, cy + r * 3.2), who['dark'] + (255,), max(1, int(r * 0.09)), cv2.LINE_AA, 4)
    if clip_y is not None: a[int(clip_y):] = 0
    _stamp(a, cx, cy, r, tilt, kind, 'head', 1.0, 1.0, False)


def avatar(kind, size=96, ring=True):
    """A round contact avatar (PIL RGBA, size x size): the character's head, hat and shoulders on a disc of his dark
    colour. For a chat header, a note's author dot, a typing bubble."""
    import numpy as np, cv2
    from PIL import Image
    SS = 3; n = size * SS; a = np.zeros((n, n, 4), np.uint8); who = WHO[kind]; c = n / 2.0
    bg = tuple(int(v * 0.55 + 20) for v in who['dark'])
    cv2.circle(a, (int(c * 16), int(c * 16)), int((c - 1) * 16), bg + (255,), -1, cv2.LINE_AA, 4)
    _bust(a, c, c * 1.16, n * 0.17, kind, -6 if kind == 'santa' else 5)
    m = np.zeros((n, n), np.uint8); cv2.circle(m, (int(c * 16), int(c * 16)), int((c - 1) * 16), 255, -1, cv2.LINE_AA, 4)
    a[..., 3] = np.minimum(a[..., 3], m); a[..., :3][m == 0] = 0
    if ring: cv2.circle(a, (int(c * 16), int(c * 16)), int((c - SS) * 16), who['main'] + (255,), SS * max(1, size // 40), cv2.LINE_AA, 4)
    return Image.fromarray(a, 'RGBA').resize((size, size), Image.LANCZOS)


def sticker(size=160, who=('santa', 'elf'), outline=(255, 255, 255)):
    """The two of them side by side, cut out like a sticker (a white edge, no background): PIL RGBA, `size` px wide.
    who=('santa',) draws one."""
    import numpy as np, cv2
    from PIL import Image
    SS = 3; w = size * SS; n = len(who); r = w * (0.105 if n == 2 else 0.17); h = int(r * 7.0)
    a = np.zeros((h, w, 4), np.uint8)
    xs = [w * 0.3, w * 0.7] if n == 2 else [w * 0.5]
    for k, (kind, x) in enumerate(zip(who, xs)): _bust(a, x, r * 3.9, r, kind, (-7, 6)[k % 2], clip_y=r * 6.6)
    if outline:                                                                           # the sticker's white edge
        e = max(3, int(r * 0.2)) | 1; m = cv2.dilate(a[..., 3], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * e + 1, 2 * e + 1)))
        m = cv2.GaussianBlur(m, (0, 0), SS * 0.5); base = np.zeros_like(a); base[..., :3] = outline; base[..., 3] = m
        k = a[..., 3:4].astype(np.float32) / 255.0
        base[..., :3] = (a[..., :3] * k + base[..., :3] * (1 - k)).astype(np.uint8); a = base
    return Image.fromarray(a, 'RGBA').resize((size, max(1, int(round(h / SS)))), Image.LANCZOS)


def box_person(kind='santa', height=1.8):
    """A low-poly person made of axis boxes, for renderers that build scenes from boxes (stopit's street): a list of
    (lo, hi, rgb) with x across, y up, z depth, feet on y = 0, facing -z. Shirt of his colour open over a white one,
    the hat stacked from boxes (the Santa hat flops to +x, the elf hat stands tall), a white pompom."""
    who = WHO[kind]; s = height / 1.8; pants = (46, 56, 96); B = []
    def box(lo, hi, col): B.append((tuple(v * s for v in lo), tuple(v * s for v in hi), col))
    for sx in (-1, 1): box((sx * 0.20 - 0.09, 0.0, -0.09), (sx * 0.20 + 0.09, 0.80, 0.09), pants)            # legs
    box((-0.30, 0.80, -0.14), (0.30, 1.38, 0.14), who['main'])                                               # the shirt
    box((-0.07, 0.80, -0.155), (0.07, 1.38, -0.14), FUR)                                                     # the white one under it
    for sx in (-1, 1): box((sx * 0.39 - 0.08, 0.84, -0.08), (sx * 0.39 + 0.08, 1.36, 0.08), who['dark'])     # arms
    box((-0.17, 1.38, -0.16), (0.17, 1.70, 0.16), HEAD)                                                      # head
    box((-0.21, 1.68, -0.20), (0.21, 1.76, 0.20), FUR)                                                       # the fur brim
    if kind == 'santa':
        box((-0.16, 1.76, -0.15), (0.16, 1.90, 0.15), RED); box((-0.06, 1.90, -0.11), (0.20, 2.00, 0.11), RED)
        box((0.14, 1.84, -0.07), (0.30, 1.94, 0.07), RED); box((0.25, 1.72, -0.07), (0.39, 1.86, 0.07), FUR)
    else:
        box((-0.16, 1.76, -0.15), (0.16, 1.86, 0.15), BLUE_BAND); box((-0.14, 1.86, -0.13), (0.14, 2.02, 0.13), BLUE)
        box((-0.10, 2.02, -0.09), (0.10, 2.18, 0.09), BLUE); box((-0.06, 2.18, -0.05), (0.06, 2.32, 0.05), BLUE)
        box((-0.07, 2.32, -0.07), (0.07, 2.44, 0.07), FUR)
    return B
