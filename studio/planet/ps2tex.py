"""Textures for the PS2 New York of `nycfeel` (studio/planet/nycgta.py): small, muddy, photo-like pictures drawn with
numpy and PIL, the way a 2002 PS2 city was skinned: brick with grime streaks, facades whose every window is different
(blinds, curtains, lit rooms, AC units), storefronts with signs and gates, cracked asphalt, sidewalk slabs with gum,
car bodies with seams and lights. No Blender here: every function returns an H x W x 4 float array in sRGB, row 0 at
the top. The alpha channel is a self-lit mask (lit windows, signs, lamps) unless the material using it is a cut-out,
where alpha is coverage.

    python studio/planet/ps2tex.py OUT.png        (a sheet of the textures, to look at)"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'fonts')
_F = {}


def font(px, name='Anton-Regular.ttf'):
    if (px, name) not in _F: _F[(px, name)] = ImageFont.truetype(os.path.join(FONTS, name), px)
    return _F[(px, name)]


# ---------------------------------------------------------------------------------------------------- noise
def tnoise(rs, h, w, cell):
    """Tileable smooth value noise in [0, 1] (a random grid, wrapped 3x3, bicubic, the middle cropped)."""
    gh, gw = max(1, h // cell), max(1, w // cell)
    g = rs.rand(gh, gw)
    big = np.tile(g, (3, 3))
    im = Image.fromarray((big * 255).astype(np.uint8)).resize((gw * 3 * cell, gh * 3 * cell), Image.BICUBIC)
    a = np.asarray(im, np.float32)[gh * cell:gh * cell + h, gw * cell:gw * cell + w] / 255.0
    if a.shape != (h, w): a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((w, h), Image.BILINEAR), np.float32) / 255
    return a


def fbm(rs, h, w, cells=(64, 32, 16, 8, 4), amps=(1, .5, .3, .2, .12)):
    a = sum(am * tnoise(rs, h, w, c) for c, am in zip(cells, amps)) / sum(amps[:len(cells)])
    return (a - a.min()) / max(1e-6, a.max() - a.min())


def rgba(a, alpha=None):
    h, w = a.shape[:2]
    if a.shape[-1] == 4: return a
    al = np.zeros((h, w, 1), np.float32) if alpha is None else alpha[..., None].astype(np.float32)
    return np.concatenate([a.astype(np.float32), al], -1)


def col(c): return np.array(c, np.float32) / (255.0 if max(c) > 1.5 else 1.0)


def grime(rs, a, amt=0.35, cell=32):
    h, w = a.shape[:2]
    n = fbm(rs, h, w, (cell, max(2, cell // 2), max(2, cell // 4), 4))
    a[..., :3] *= (1 - amt * 0.6) + amt * 0.6 * n[..., None] * 1.3
    return a


def streaks(rs, a, x0, x1, y0, length, amt=0.25):
    """Rain streaks of dirt running down from a sill."""
    h, w = a.shape[:2]
    for x in range(max(0, x0), min(w, x1)):
        if rs.rand() < 0.55:
            L = max(1, int(length * rs.uniform(0.3, 1.0))); k = amt * rs.uniform(0.4, 1.0)
            ys = np.arange(y0, min(h, y0 + L))
            if len(ys): a[ys, x, :3] *= (1 - k * (1 - (ys - y0) / L))[:, None]


def bricks(rs, h, w, bw, bh, base, var=0.12, mortar=(0.55, 0.52, 0.48), mw=1):
    a = np.zeros((h, w, 3), np.float32); base = col(base)
    for row in range(0, h // bh + 1):
        off = (bw // 2) * (row % 2)
        for b in range(-1, w // bw + 2):
            x0 = b * bw + off; y0 = row * bh
            c = base * rs.uniform(1 - var, 1 + var) + rs.uniform(-0.03, 0.03, 3)
            if rs.rand() < 0.06: c = c * 0.7
            a[max(0, y0):max(0, min(h, y0 + bh)), max(0, x0):max(0, min(w, x0 + bw))] = c
        a[min(h - 1, row * bh + bh - mw):min(h, row * bh + bh)] = mortar
        for b in range(-1, w // bw + 2):
            x0 = b * bw + off
            if 0 <= x0 < w: a[row * bh:row * bh + bh, x0:x0 + mw] = mortar
    a *= rs.uniform(0.92, 1.06, (h, w, 1))
    return a


# ---------------------------------------------------------------------------------------------------- walls
WALLS = {
    'redbrick': ((150, 62, 44), (9, 3), (150, 140, 128)),
    'brownbrick': ((112, 70, 50), (9, 3), (130, 120, 108)),
    'yellowbrick': ((190, 160, 110), (9, 3), (170, 160, 140)),
    'darkbrick': ((90, 50, 42), (9, 3), (110, 100, 92)),
    'brownstone': ((120, 78, 58), None, None),
    'limestone': ((196, 184, 160), None, None),
    'stucco': ((178, 166, 140), None, None),
    'greenpaint': ((96, 120, 96), None, None),
    'concrete': ((150, 148, 142), None, None),
}


def wall(rs, h, w, kind, scale=1.0):
    base, bsz, mortar = WALLS[kind]
    if bsz:
        a = bricks(rs, h, w, max(3, int(bsz[0] * scale)), max(2, int(bsz[1] * scale)), base, mortar=col(mortar))
    else:
        a = np.ones((h, w, 3), np.float32) * col(base)
        a *= (0.88 + 0.2 * fbm(rs, h, w, (32, 16, 8, 4, 2)))[..., None]
        if kind in ('limestone', 'brownstone'):
            bh = max(4, int(10 * scale)); bw = max(8, int(26 * scale))
            for row in range(0, h, bh):
                a[row] *= 0.78
                off = (bw // 2) * ((row // bh) % 2)
                for x in range(off, w, bw): a[row:row + bh, x] *= 0.82
    return grime(rs, a, 0.4)


ROOMS = [(255, 196, 120), (255, 176, 96), (250, 214, 150), (255, 160, 110), (170, 196, 255), (230, 240, 210), (255, 140, 90)]


def window(rs, w, h, lit, frame=(220, 214, 200), kind='sash', ac=False):
    """One window, w x h px, RGBA (alpha = self-lit): a frame, then glass, or a lit room behind blinds, curtains, a shape."""
    a = np.zeros((h, w, 4), np.float32)
    fr = col(frame) * rs.uniform(0.85, 1.0)
    a[..., :3] = fr
    gx0, gy0, gx1, gy1 = 2, 2, w - 2, h - 2
    gw, gh = gx1 - gx0, gy1 - gy0
    if gw < 2 or gh < 2: return a
    if lit:
        base = col(ROOMS[rs.randint(len(ROOMS))])
        g = np.ones((gh, gw, 3), np.float32) * base
        g *= (0.62 + 0.38 * np.linspace(0, 1, gh))[:, None, None]
        kind_ = ['blinds', 'curtain', 'plain', 'person', 'blinds', 'tv', 'shelf'][rs.randint(7)]
        al = np.ones((gh, gw), np.float32)
        if kind_ == 'blinds':
            down = int(gh * rs.uniform(0.3, 1.0))
            for y in range(0, down, 2): g[y] *= 0.55; al[y] = 0.7
        elif kind_ == 'curtain':
            cc = col([(150, 40, 40), (60, 80, 140), (210, 190, 150), (90, 120, 70), (200, 120, 60)][rs.randint(5)])
            cw = max(2, gw // 3)
            g[:, :cw] = cc * 0.9; g[:, -cw:] = cc * 0.9
            al[:, :cw] = 0.75; al[:, -cw:] = 0.75
        elif kind_ == 'person':
            cx = rs.randint(gw // 4, 3 * gw // 4 + 1); top = int(gh * rs.uniform(0.35, 0.55))
            yy, xx = np.mgrid[0:gh, 0:gw]
            body = ((xx - cx) / max(2, gw * 0.22)) ** 2 + ((yy - gh) / max(3, gh - top)) ** 2 < 1
            head = ((xx - cx) ** 2 + (yy - top + 2) ** 2) < max(2, gw * 0.12) ** 2
            g[body | head] *= 0.25
        elif kind_ == 'tv':
            g = g * 0.35 + col((120, 150, 255)) * 0.5
        elif kind_ == 'shelf':
            for y in range(gh // 3, gh, max(3, gh // 4)): g[y] *= 0.5
        a[gy0:gy1, gx0:gx1, :3] = g; a[gy0:gy1, gx0:gx1, 3] = al * rs.uniform(0.7, 1.0)
    else:
        sky = np.linspace(0.32, 0.12, gh)[:, None, None] * col((120, 140, 170)) + 0.04
        g = np.ones((gh, gw, 3), np.float32) * sky
        if rs.rand() < 0.5:
            for k in range(gh):
                x = int(k * 0.7) - gw // 3
                if 0 <= x < gw: g[k, x:x + 2] += 0.1
        kind_ = ['glass', 'blinds', 'curtain', 'glass'][rs.randint(4)]
        if kind_ == 'blinds':
            down = int(gh * rs.uniform(0.3, 1.0)); bc = col((200, 190, 160)) * 0.6
            for y in range(0, down): g[y] = bc * (0.8 if y % 2 else 1.0)
        elif kind_ == 'curtain':
            cc = col([(150, 40, 40), (60, 80, 140), (200, 180, 140)][rs.randint(3)]) * 0.5
            g[:, :max(1, gw // 3)] = cc; g[:, -max(1, gw // 3):] = cc
        a[gy0:gy1, gx0:gx1, :3] = g
    if kind == 'sash':
        my = gy0 + gh // 2; a[my - 1:my + 1, :, :3] = fr; a[my - 1:my + 1, :, 3] = 0
    if ac:
        ah = max(4, h // 4); aw = max(6, int(w * 0.8)); ax = (w - aw) // 2; ay = h - ah - 1
        u = np.ones((ah, aw, 3), np.float32) * col((176, 172, 160)) * rs.uniform(0.75, 1.0)
        for x in range(1, aw - 1, 2): u[1:ah - 1, x] *= 0.6
        u[0] *= 1.15; u[-1] *= 0.6
        a[ay:ay + ah, ax:ax + aw, :3] = u; a[ay:ay + ah, ax:ax + aw, 3] = 0
    return a


FACADES = {   # wall, window w x h (fraction of the cell), frame colour, sill/lintel colour, style
    'tenement': ('redbrick', (0.42, 0.56), (225, 220, 205), (190, 180, 160), 'sash'),
    'tenement2': ('brownbrick', (0.42, 0.56), (40, 60, 44), (196, 188, 170), 'sash'),
    'tenement3': ('stucco', (0.42, 0.56), (230, 230, 230), (150, 140, 120), 'sash'),
    'prewar': ('yellowbrick', (0.40, 0.58), (60, 50, 40), (210, 200, 180), 'sash'),
    'prewar2': ('limestone', (0.40, 0.58), (50, 50, 52), (170, 160, 140), 'sash'),
    'brownstone': ('brownstone', (0.44, 0.62), (230, 222, 200), (100, 66, 50), 'sash'),
    'office': ('concrete', (0.80, 0.62), (40, 44, 50), (130, 128, 124), 'band'),
    'darkbrick': ('darkbrick', (0.42, 0.56), (200, 196, 186), (170, 160, 150), 'sash'),
}


def facade(kind, seed, lit=0.35, bays=4, floors=4, cw=64, ch=64, ac=0.12):
    """A tile of upper-floor facade: `bays` x `floors` cells, one window each, every window its own. RGBA (alpha = lit)."""
    rs = np.random.RandomState(seed)
    wk, (fw, fh), frame, sill, style = FACADES[kind]
    H, W = floors * ch, bays * cw
    a = np.zeros((H, W, 4), np.float32); a[..., :3] = wall(rs, H, W, wk)
    sc = col(sill)
    for fl in range(floors):
        for b in range(bays):
            x0 = b * cw; y0 = fl * ch
            ww = int(cw * fw); wh = int(ch * fh); wx = x0 + (cw - ww) // 2; wy = y0 + int(ch * 0.18)
            if style == 'band': a[y0 + int(ch * 0.8):y0 + ch, x0:x0 + cw, :3] *= 0.8
            win = window(rs, ww, wh, rs.rand() < lit, frame=frame, ac=rs.rand() < ac and style != 'band')
            a[wy:wy + wh, wx:wx + ww] = win
            if style != 'band':
                a[wy + wh:wy + wh + 3, wx - 2:wx + ww + 2, :3] = sc * rs.uniform(0.85, 1.0)
                a[wy + wh + 2, wx - 2:wx + ww + 2, :3] *= 0.6
                a[wy - 5:wy, wx - 3:wx + ww + 3, :3] = sc * rs.uniform(0.8, 0.95)
                a[wy - 1, wx - 3:wx + ww + 3, :3] *= 0.7
                streaks(rs, a, wx - 2, wx + ww + 2, wy + wh + 3, int(ch * 0.5), 0.3)
                a[wy:wy + wh, wx - 1, :3] *= 0.55
                a[wy, wx:wx + ww, :3] *= 0.6
    a[..., :3] *= (0.9 + 0.1 * np.linspace(1, 0, H))[:, None, None]
    return a


def sidewall(seed, kind='redbrick', w=256, h=256):
    rs = np.random.RandomState(seed)
    a = wall(rs, h, w, kind, scale=0.6)
    for _ in range(8):
        x = rs.randint(0, w - 4); streaks(rs, a, x, x + rs.randint(3, 12), rs.randint(0, h), 70, 0.25)
    return rgba(a)


# ---------------------------------------------------------------------------------------------------- storefronts
SHOPS = ['DELI GROCERY', 'PIZZA', 'LAUNDROMAT', 'CHECK CASHING', 'NAIL SALON', 'LIQUORS', 'CHINESE FOOD', 'BARBER SHOP',
         '99c & UP', 'PHARMACY', 'BAGELS', 'HARDWARE', 'CELL PHONE REPAIR', 'TAQUERIA', 'FRIED CHICKEN', 'DRY CLEANERS',
         'OPTICAL', 'TRAVEL AGENCY', 'JEWELRY', 'DINER', 'MEAT MARKET', 'BAKERY', 'DISCOUNT', 'FRUIT & VEG', 'RECORDS',
         'SHOE REPAIR', 'HAIR & BEAUTY', 'DONUTS', 'DUMPLINGS', 'VIDEO RENTAL']
SIGNC = [((255, 255, 255), (186, 30, 30)), ((255, 236, 60), (20, 54, 140)), ((20, 20, 20), (250, 206, 40)),
         ((255, 255, 255), (20, 116, 66)), ((255, 255, 255), (28, 28, 30)), ((230, 40, 40), (245, 240, 225)),
         ((255, 255, 255), (120, 40, 140)), ((255, 220, 120), (90, 30, 20))]
POSTERS = ['COLD BEER', 'HOT FOOD', 'ATM', 'LOTTO', 'WE DELIVER', 'OPEN 24 HRS', 'SALE', 'EBT', 'SANDWICHES', 'COFFEE 99c']


def text_fit(d, box, text, fill, fname='Anton-Regular.ttf', maxpx=40, shadow=None):
    x0, y0, x1, y1 = box; px = maxpx
    sw = 0
    if fname in ('Anton-Regular.ttf', 'BarlowCondensed-Medium.ttf') and any(ord(c) > 0x24F for c in text):
        fname = 'LiberationSans-Regular.ttf'; sw = 1        # Cyrillic and Greek signs (Brighton Beach, Astoria): Anton has none; set bold by a stroke
    while px > 6:
        f = font(px, fname); bb = d.textbbox((0, 0), text, font=f)
        if bb[2] - bb[0] <= (x1 - x0) * 0.92 and bb[3] - bb[1] <= (y1 - y0) * 0.8: break
        px -= 1
    f = font(px, fname); bb = d.textbbox((0, 0), text, font=f)
    x = x0 + ((x1 - x0) - (bb[2] - bb[0])) // 2 - bb[0]; y = y0 + ((y1 - y0) - (bb[3] - bb[1])) // 2 - bb[1]
    if shadow: d.text((x + 1, y + 1), text, font=f, fill=shadow, stroke_width=sw, stroke_fill=shadow)
    d.text((x, y), text, font=f, fill=fill, stroke_width=sw, stroke_fill=fill)


def storefront(name, seed, night=True, gate=None, w=256, h=128):
    """One shop front, ~7.5 x 3.8 m: the sign band (lit at night), the window with its lit shelves and posters, the door;
    or the roll-down gate with tags when shut."""
    rs = np.random.RandomState(seed); r = random.Random(seed)
    fg, bg = SIGNC[seed % len(SIGNC)]
    im = Image.new('RGB', (w, h), (40, 40, 40)); d = ImageDraw.Draw(im)
    sb = 30
    d.rectangle((0, 0, w, sb), fill=bg)
    if r.random() < 0.5: d.rectangle((0, sb - 4, w, sb), fill=tuple(int(c * 0.6) for c in bg))
    text_fit(d, (4, 1, w - 4, sb - 3), name, fg, shadow=(0, 0, 0))
    shut = gate if gate is not None else r.random() < 0.18
    door_l = r.random() < 0.5; dw = 44
    dx = 6 if door_l else w - dw - 6
    wy0, wy1 = sb + 4, h - 10
    if shut:
        d.rectangle((0, sb, w, h), fill=(120, 120, 118))
        for y in range(sb, h, 3): d.line((0, y, w, y), fill=(92, 92, 92))
        for _ in range(r.randint(2, 5)):
            c = r.choice([(240, 60, 60), (60, 200, 240), (250, 250, 250), (30, 30, 30), (250, 200, 40), (180, 60, 220)])
            x, y = r.randint(0, w - 60), r.randint(sb + 10, h - 30)
            pts = [(x + k * 6 + r.randint(-3, 3), y + r.randint(-12, 12)) for k in range(r.randint(5, 10))]
            d.line(pts, fill=c, width=3)
    else:
        lit = (255, 248, 222) if r.random() < 0.6 else (236, 250, 255)
        d.rectangle((0, wy0, w, wy1), fill=lit)
        for y in range(wy0 + 18, wy1, 18):
            d.line((0, y, w, y), fill=(120, 110, 100), width=2)
            x = 0
            while x < w:
                cw_ = r.randint(3, 7); c = r.choice([(220, 40, 40), (40, 120, 220), (250, 210, 40), (40, 170, 80), (240, 240, 240), (230, 120, 40), (120, 40, 120)])
                d.rectangle((x, y - r.randint(6, 14), x + cw_, y - 1), fill=c); x += cw_ + 1
        d.line((0, wy0 + 2, w, wy0 + 2), fill=(255, 255, 255), width=2)
        for x in range(0, w, 64): d.rectangle((x, wy0, x + 3, wy1), fill=(60, 60, 64))
        d.rectangle((dx, wy0, dx + dw, h), fill=(60, 60, 64)); d.rectangle((dx + 4, wy0 + 4, dx + dw - 4, h - 4), fill=tuple(int(c * 0.85) for c in lit))
        d.rectangle((dx + dw - 10, wy0 + 40, dx + dw - 7, wy0 + 52), fill=(200, 200, 200))
        for _ in range(r.randint(1, 3)):
            px_ = r.randint(0, w - 50)
            if dx - 50 < px_ < dx + dw: continue
            py = r.randint(wy0 + 6, wy1 - 34); pc = r.choice([(250, 240, 80), (250, 250, 250), (255, 120, 60), (80, 220, 120)])
            d.rectangle((px_, py, px_ + 44, py + 26), fill=pc); text_fit(d, (px_, py, px_ + 44, py + 26), r.choice(POSTERS), (20, 20, 20), maxpx=14)
        if r.random() < 0.7:
            ox = r.randint(10, w - 60)
            if not (dx - 50 < ox < dx + dw):
                d.rounded_rectangle((ox, wy0 + 8, ox + 44, wy0 + 24), 4, outline=(255, 40, 60), width=2)
                text_fit(d, (ox, wy0 + 8, ox + 44, wy0 + 24), 'OPEN', (80, 160, 255), fname='LiberationSans-Regular.ttf', maxpx=14)
    d.rectangle((0, h - 10, w, h), fill=(54, 50, 48))
    a = np.asarray(im, np.float32) / 255.0
    a = grime(rs, a.copy(), 0.25, 16)
    al = np.zeros((h, w), np.float32)
    if night:
        al[1:sb - 1] = 0.9 if r.random() < 0.85 else 0.0
        if not shut: al[wy0:wy1] = 0.95; al[wy0:h - 4, dx + 4:dx + dw - 4] = 0.9
    return rgba(a, al)


def awning(seed, w=128, h=64, text=None):
    rs = np.random.RandomState(seed); r = random.Random(seed)
    c1 = col(r.choice([(180, 30, 30), (20, 90, 60), (30, 50, 120), (200, 150, 30), (90, 30, 60), (40, 40, 44)]))
    c2 = col((236, 232, 220))
    a = np.ones((h, w, 3), np.float32) * c1
    if r.random() < 0.55:
        sw = w // 12
        for x in range(0, w, 2 * sw): a[:, x:x + sw] = c2
    a *= (0.75 + 0.25 * np.linspace(1, 0.6, h))[:, None, None]
    a = grime(rs, a, 0.3, 16)
    if text:
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        d.rectangle((0, h - 16, w, h), fill=tuple(int(c * 200) for c in c1))
        text_fit(d, (2, h - 16, w - 2, h), text, (250, 250, 240), fname='LiberationSans-Regular.ttf', maxpx=13)
        a = np.asarray(im, np.float32) / 255
    return rgba(a)


# ---------------------------------------------------------------------------------------------------- ground
def asphalt(seed, w=256, h=256, wet=True):
    """~8 m of avenue: grain, aggregate, patches, cracks and tar seams, oil stains."""
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col((58, 58, 62))
    a *= (0.8 + 0.35 * fbm(rs, h, w, (64, 32, 16, 8)))[..., None]
    a += rs.uniform(-0.05, 0.05, (h, w, 1))
    sp = rs.rand(h, w) < 0.04; a[sp] *= 1.5
    for _ in range(2):
        x, y = rs.randint(0, w - 90), rs.randint(0, h - 70); pw, ph = rs.randint(40, 90), rs.randint(30, 70)
        a[y:y + ph, x:x + pw] *= 0.72; a[y, x:x + pw] *= 0.5; a[y + ph - 1, x:x + pw] *= 0.5; a[y:y + ph, x] *= 0.5; a[y:y + ph, x + pw - 1] *= 0.5
    for _ in range(5):
        x, y = rs.randint(0, w), rs.randint(0, h); dx = rs.choice([-1, 1])
        for k in range(rs.randint(40, 140)):
            x = (x + rs.choice([0, dx, dx, 1, -1])) % w; y = (y + rs.choice([0, 1, 1])) % h
            a[y, x] *= 0.35; a[y, (x + 1) % w] *= 0.7
    yy, xx = np.mgrid[0:h, 0:w]
    for _ in range(2):
        cx, cy = rs.randint(0, w), rs.randint(0, h); r = rs.randint(12, 30)
        m = np.exp(-(((xx - cx) / r) ** 2 + ((yy - cy) / (r * 1.6)) ** 2)); a *= 1 - 0.45 * m[..., None]
    if wet: a *= col((0.85, 0.88, 1.0))
    return rgba(np.clip(a, 0, 1))


def sidewalk(seed, w=256, h=256):
    """~3 m of sidewalk: four slabs, seams, gum, stains, a crack."""
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col((150, 148, 140))
    a *= (0.82 + 0.25 * fbm(rs, h, w, (64, 32, 16, 8, 4)))[..., None]
    for k in range(4):
        x0, y0 = (k % 2) * w // 2, (k // 2) * h // 2; a[y0:y0 + h // 2, x0:x0 + w // 2] *= rs.uniform(0.9, 1.06)
    for v in (0, w // 2): a[:, v:v + 2] *= 0.45; a[v:v + 2, :] *= 0.45
    for _ in range(70):
        y, x = rs.randint(1, h - 2), rs.randint(1, w - 2); a[y:y + 2, x:x + 2] *= rs.uniform(0.35, 0.6)
    yy, xx = np.mgrid[0:h, 0:w]
    for _ in range(4):
        cx, cy = rs.randint(0, w), rs.randint(0, h); r = rs.randint(8, 26)
        m = np.exp(-(((xx - cx) / r) ** 2 + ((yy - cy) / r) ** 2)); a *= 1 - 0.3 * m[..., None]
    x, y = rs.randint(0, w), rs.randint(0, h)
    for k in range(80): x = (x + rs.choice([-1, 0, 1, 1])) % w; y = (y + rs.choice([0, 1])) % h; a[y, x] *= 0.5
    return rgba(np.clip(a, 0, 1))


def kerb(seed, w=64, h=32):
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col((140, 138, 134)); a *= (0.8 + 0.3 * rs.rand(h, w))[..., None]
    a[:3] *= 1.2; a[-6:] *= 0.55
    return rgba(np.clip(grime(rs, a, 0.4, 8), 0, 1))


def roof(seed, w=128, h=128):
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col((70, 66, 64)); a *= (0.75 + 0.4 * fbm(rs, h, w, (32, 16, 8, 4)))[..., None]
    a += rs.uniform(-0.04, 0.04, (h, w, 1))
    for y in range(0, h, 32): a[y] *= 0.6
    return rgba(np.clip(a, 0, 1))


def paint(kind, w=64, h=16, seed=3):
    """Worn road paint, cut-out: 'white' a lane dash, 'yellow' the double centre line, 'zebra' a crosswalk bar."""
    rs = np.random.RandomState(seed)
    c = {'white': (230, 230, 220), 'yellow': (240, 190, 40), 'zebra': (235, 235, 228)}[kind]
    a = np.ones((h, w, 3), np.float32) * col(c)
    al = (rs.rand(h, w) > 0.18).astype(np.float32) * (0.6 + 0.4 * fbm(rs, h, w, (8, 4, 2)))
    if kind == 'yellow': al[h // 2 - 2:h // 2 + 2] = 0
    return rgba(a, (al > 0.45).astype(np.float32))


def manhole(seed=1, s=64):
    rs = np.random.RandomState(seed)
    yy, xx = (np.mgrid[0:s, 0:s] - s / 2 + 0.5) / (s / 2)
    rr = np.hypot(xx, yy)
    a = np.ones((s, s, 3), np.float32) * col((54, 50, 46))
    grid = ((np.floor((xx + 1) * 8) + np.floor((yy + 1) * 8)) % 2 == 0)
    a[grid] *= 1.35; a[(rr > 0.86) & (rr < 0.95)] *= 1.6
    a *= (0.8 + 0.3 * rs.rand(s, s))[..., None]
    return rgba(np.clip(a, 0, 1), (rr < 0.97).astype(np.float32))


# ---------------------------------------------------------------------------------------------------- metal, wood, leaves
def metal(seed, c=(40, 40, 38), rust=0.35, w=32, h=32):
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col(c); n = fbm(rs, h, w, (16, 8, 4))
    a = a * (1 - rust * n[..., None]) + rust * n[..., None] * col((120, 60, 30)) * 0.6
    return rgba(np.clip(a * (0.85 + 0.3 * rs.rand(h, w, 1)), 0, 1))


def grate(s=32, c=(36, 34, 32)):
    a = np.ones((s, s, 3), np.float32) * col(c)
    al = np.zeros((s, s), np.float32); al[::4] = 1; al[:, ::4] = 1
    return rgba(a, al)


def railing(w=64, h=32, c=(30, 30, 28), bars=8):
    """Bars between a top rail and a bottom rail (cut-out)."""
    a = np.ones((h, w, 3), np.float32) * col(c)
    al = np.zeros((h, w), np.float32); al[:3] = 1; al[-3:] = 1
    for x in range(0, w, max(2, w // bars)): al[:, x:x + 2] = 1
    return rgba(a, al)


def steps_cut(w=32, h=64, c=(36, 34, 32)):
    a = np.ones((h, w, 3), np.float32) * col(c); al = np.zeros((h, w), np.float32)
    for y in range(0, h, 8): al[y:y + 3] = 1
    al[:, :2] = 1; al[:, -2:] = 1
    return rgba(a, al)


def wood(seed, w=128, h=64):
    """Water-tower staves: vertical boards, three steel hoops, weathering."""
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col((118, 86, 58))
    for x in range(0, w, 4): a[:, x:x + 4] *= rs.uniform(0.75, 1.1); a[:, x] *= 0.6
    a *= (0.7 + 0.4 * fbm(rs, h, w, (16, 8, 4)))[..., None]
    for y in (h // 6, h // 2, 5 * h // 6): a[y:y + 2] = col((40, 38, 36))
    a[:h // 5] *= 0.75
    return rgba(np.clip(a, 0, 1))


def leaves(seed, s=128, c=(46, 70, 34)):
    """A clump of leaves (cut-out) for the crossed-card trees."""
    rs = np.random.RandomState(seed)
    yy, xx = (np.mgrid[0:s, 0:s] - s / 2) / (s / 2)
    n = fbm(rs, s, s, (16, 8, 4, 2))
    shape = (np.hypot(xx * 1.05, (yy + 0.05) * 1.15) + 0.45 * (n - 0.5)) < 0.86
    hole = rs.rand(s, s) < 0.08
    a = np.ones((s, s, 3), np.float32) * col(c) * (0.55 + 0.8 * n[..., None])
    a *= (1.1 - 0.5 * (yy[..., None] + 1) / 2)
    return rgba(np.clip(a, 0, 1), (shape & ~hole).astype(np.float32))


def plain(c, seed=1, w=16, h=16, noise=0.12):
    rs = np.random.RandomState(seed)
    return rgba(np.clip(np.ones((h, w, 3), np.float32) * col(c) * (1 - noise / 2 + noise * rs.rand(h, w, 1)), 0, 1))


def glow(c, w=8, h=8):
    return rgba(np.ones((h, w, 3), np.float32) * col(c), np.ones((h, w), np.float32))


def soft(s=64, c=(255, 255, 255), p=1.6):
    yy, xx = (np.mgrid[0:s, 0:s] - s / 2 + 0.5) / (s / 2)
    m = np.clip(1 - np.hypot(xx, yy), 0, 1) ** p
    return rgba(np.ones((s, s, 3), np.float32) * col(c), m)


def steam(seed=4, s=64):
    rs = np.random.RandomState(seed)
    yy, xx = (np.mgrid[0:s, 0:s] - s / 2 + 0.5) / (s / 2)
    n = fbm(rs, s, s, (16, 8, 4))
    m = np.clip(1 - np.hypot(xx, yy) - 0.3 * (n - 0.5), 0, 1) ** 1.2
    return rgba(np.ones((s, s, 3), np.float32) * col((200, 200, 205)), m * (0.5 + 0.5 * n))


def sign(text, fg, bg, w=128, h=32, fname='Anton-Regular.ttf', border=None, glow_=0.0, bullet=None):
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im)
    if border: d.rectangle((1, 1, w - 2, h - 2), outline=border, width=2)
    x1 = w - 4
    if bullet:
        bc, bt = bullet; r_ = h // 2 - 3; cx = w - r_ - 5
        d.ellipse((cx - r_, h // 2 - r_, cx + r_, h // 2 + r_), fill=bc); text_fit(d, (cx - r_, h // 2 - r_, cx + r_, h // 2 + r_), bt, (255, 255, 255), fname='LiberationSans-Regular.ttf', maxpx=h)
        x1 = cx - r_ - 4
    text_fit(d, (4, 1, x1, h - 1), text, fg, fname=fname, maxpx=h)
    a = np.asarray(im, np.float32) / 255
    return rgba(a, np.full((h, w), glow_, np.float32))


def billboard(seed, w=256, h=128):
    """A rooftop ad, our own words, no brands."""
    r = random.Random(seed); rs = np.random.RandomState(seed)
    ads = [('FLY TO SAN JUAN', '$99 ONE WAY'), ('NIGHT CLASSES', 'ENROLL NOW'), ('INJURED?', 'CALL 1-800-555-0199'),
           ('THE MOTHS', 'LIVE SATURDAY'), ('NEW YORK', 'NEVER SLEEPS'), ('COLD', 'SODA 2 FOR $1'), ('LOFTS', 'FOR LEASE')]
    t1, t2 = ads[seed % len(ads)]
    bg = r.choice([(20, 40, 120), (200, 30, 40), (250, 200, 30), (20, 20, 24), (30, 140, 90)])
    fg = (255, 255, 255) if sum(bg) < 400 else (20, 20, 20)
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im)
    d.ellipse((w - 100, -40, w + 60, h + 40), fill=tuple(min(255, c + 60) for c in bg))
    text_fit(d, (8, 6, w - 8, int(h * 0.62)), t1, fg, maxpx=60); text_fit(d, (8, int(h * 0.6), w - 8, h - 6), t2, fg, fname='LiberationSans-Regular.ttf', maxpx=30)
    a = grime(rs, np.asarray(im, np.float32) / 255, 0.2, 16)
    return rgba(a, np.full((h, w), 0.8, np.float32))


def poster_wall(seed, w=256, h=128):
    """Sidewalk-shed plywood: green paint and pasted bills."""
    r = random.Random(seed); rs = np.random.RandomState(seed)
    im = Image.new('RGB', (w, h), (36, 70, 46)); d = ImageDraw.Draw(im)
    words = ['THE MOTHS', 'BLOCK PARTY', 'POST NO BILLS', 'LIVE TONIGHT', 'ROOMS', 'DJ NITE', 'RALLY SAT', 'LOST CAT']
    x = 4
    while x < w - 20:
        pw, ph = r.randint(30, 46), r.randint(40, 60); y = r.randint(10, h - ph - 6)
        c = r.choice([(240, 236, 220), (250, 220, 60), (240, 90, 60), (90, 180, 240), (250, 250, 250), (230, 80, 160)])
        d.rectangle((x, y, x + pw, y + ph), fill=c)
        text_fit(d, (x + 2, y + 2, x + pw - 2, y + ph // 2), r.choice(words), (20, 20, 20), maxpx=14)
        d.rectangle((x + 4, y + ph // 2 + 2, x + pw - 4, y + ph - 4), fill=tuple(int(v * 0.7) for v in c))
        x += pw + r.randint(-4, 6)
    a = np.asarray(im, np.float32) / 255
    return rgba(grime(rs, a.copy(), 0.35, 16))


# ---------------------------------------------------------------------------------------------------- vehicles
CAR_COLS = [(30, 34, 40), (150, 20, 24), (200, 200, 196), (40, 60, 110), (90, 94, 98), (36, 70, 50), (120, 90, 60), (230, 230, 226), (70, 20, 30)]


def car_atlas(seed, body=(240, 190, 20), kind='sedan', w=256, h=256):
    """One car's skin (see nycgta.car for the mapping): side rows 0-64, glass 64-112, front 112-176 (left half), rear
    (right half), top 176-240, tyre 240-256. Alpha = lights."""
    rs = np.random.RandomState(seed); r = random.Random(seed)
    im = Image.new('RGB', (w, h), body); d = ImageDraw.Draw(im)
    bc = tuple(body); dk = tuple(int(c * 0.55) for c in bc); lt = tuple(min(255, int(c * 1.25 + 20)) for c in bc)
    d.rectangle((0, 0, w, 64), fill=bc)
    d.rectangle((0, 0, w, 6), fill=lt)
    d.line((0, 24, w, 24), fill=lt, width=2); d.line((0, 26, w, 26), fill=dk, width=1)
    d.rectangle((0, 54, w, 64), fill=(30, 30, 32))
    for x in (int(w * 0.36), int(w * 0.6)): d.line((x, 2, x, 54), fill=dk, width=2)
    for x in (int(w * 0.40), int(w * 0.64)): d.rectangle((x, 12, x + 10, 15), fill=(200, 200, 200))
    d.rectangle((0, 40, w, 44), fill=(60, 60, 62))                          # rubbing strip
    if kind == 'cab':
        for k in range(0, w, 8): d.rectangle((k, 30, k + 3, 34), fill=(20, 20, 20)); d.rectangle((k + 4, 34, k + 7, 38), fill=(20, 20, 20))
        text_fit(d, (int(w * 0.40), 4, int(w * 0.58), 22), '%d%s%02d' % (r.randint(1, 9), r.choice('ABCDEFGHJK'), r.randint(10, 99)), (20, 20, 20), maxpx=14)
        text_fit(d, (int(w * 0.64), 44, int(w * 0.84), 54), 'NYC TAXI', (20, 20, 20), fname='LiberationSans-Regular.ttf', maxpx=10)
    d.rectangle((0, 64, w, 112), fill=(22, 26, 34))
    for y in range(64, 112): d.line((0, y, w, y), fill=(int(30 + (y - 64) * 1.2), int(36 + (y - 64) * 1.2), int(48 + (y - 64) * 1.4)))
    for x in range(-40, w, 70): d.line((x, 110, x + 30, 66), fill=(90, 100, 118), width=3)
    d.rectangle((int(w * 0.47), 64, int(w * 0.52), 112), fill=(16, 16, 18))
    d.rectangle((0, 64, w, 66), fill=bc)
    d.rectangle((0, 112, 128, 176), fill=bc); d.rectangle((0, 112, 128, 118), fill=lt)
    d.rectangle((30, 132, 98, 150), fill=(26, 26, 28))
    for x in range(32, 98, 5): d.line((x, 133, x, 149), fill=(120, 120, 120))
    d.rectangle((4, 132, 26, 148), fill=(250, 250, 236)); d.rectangle((102, 132, 124, 148), fill=(250, 250, 236))
    d.rectangle((0, 154, 128, 168), fill=(46, 46, 48)); d.rectangle((50, 156, 78, 166), fill=(230, 220, 160))
    d.rectangle((128, 112, 256, 176), fill=bc); d.rectangle((128, 112, 256, 118), fill=lt)
    d.rectangle((130, 130, 156, 148), fill=(220, 30, 30)); d.rectangle((228, 130, 254, 148), fill=(220, 30, 30))
    d.line((160, 126, 224, 126), fill=dk, width=2)
    d.rectangle((128, 154, 256, 168), fill=(46, 46, 48)); d.rectangle((178, 140, 206, 150), fill=(230, 220, 160))
    d.rectangle((0, 176, w, 240), fill=bc)
    for y in range(184, 196): d.line((0, y, w, y), fill=lt)
    d.rectangle((0, 240, w, 256), fill=(22, 22, 22)); d.rectangle((96, 242, 160, 254), fill=(150, 150, 150))
    a = np.asarray(im, np.float32) / 255
    a = grime(rs, a.copy(), 0.22, 16)
    al = np.zeros((h, w), np.float32)
    al[132:148, 4:26] = 1; al[132:148, 102:124] = 1; al[130:148, 130:156] = 0.8; al[130:148, 228:254] = 0.8
    return rgba(a, al)


def cab_sign(w=64, h=16):
    im = Image.new('RGB', (w, h), (250, 240, 200)); d = ImageDraw.Draw(im)
    text_fit(d, (2, 1, w - 2, h - 1), 'TAXI', (30, 30, 30), maxpx=h)
    return rgba(np.asarray(im, np.float32) / 255, np.full((h, w), 1.0, np.float32))


def truck_box(seed, w=256, h=128, text='MOVING & STORAGE'):
    rs = np.random.RandomState(seed)
    im = Image.new('RGB', (w, h), (226, 224, 216)); d = ImageDraw.Draw(im)
    for x in range(0, w, 16): d.line((x, 0, x, h), fill=(196, 194, 186))
    d.rectangle((0, h - 14, w, h), fill=(60, 60, 60))
    text_fit(d, (10, 30, w - 10, 76), text, (180, 30, 30), maxpx=40)
    text_fit(d, (30, 78, w - 30, 100), 'LOCAL & LONG DISTANCE', (40, 40, 40), fname='LiberationSans-Regular.ttf', maxpx=16)
    return rgba(grime(rs, np.asarray(im, np.float32) / 255, 0.35, 16))


def bus_side(seed, w=256, h=128):
    rs = np.random.RandomState(seed)
    im = Image.new('RGB', (w, h), (226, 228, 230)); d = ImageDraw.Draw(im)
    d.rectangle((0, 26, w, 70), fill=(30, 36, 44))
    for x in range(0, w, 42): d.rectangle((x, 26, x + 4, 70), fill=(200, 200, 200))
    d.rectangle((0, 76, w, 86), fill=(30, 80, 170))
    d.rectangle((0, h - 12, w, h), fill=(50, 50, 52))
    a = grime(rs, np.asarray(im, np.float32) / 255, 0.3, 16)
    al = np.zeros((h, w), np.float32); al[28:68] = 0.75
    a[28:68] = a[28:68] * 0.3 + col((255, 240, 200)) * 0.55
    return rgba(a, al)


# ---------------------------------------------------------------------------------------------------- the el, trains, stations, the bridge
def rivets(seed, c=(58, 78, 66), w=128, h=64):
    """Riveted steel plate, painted and rusting: rows of rivet heads, stiffener lines, rust runs."""
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col(c)
    n = fbm(rs, h, w, (32, 16, 8, 4)); a *= (0.75 + 0.35 * n)[..., None]
    rust = fbm(rs, h, w, (16, 8, 4)) > 0.62; a[rust] = a[rust] * 0.5 + col((120, 64, 34)) * 0.4
    for y in (4, h - 5):
        for x in range(2, w, 6): a[y:y + 2, x:x + 2] *= 1.45; a[y + 2, x:x + 2] *= 0.6
    for x in range(0, w, 32): a[:, x:x + 2] *= 0.6; a[:, x + 2] *= 1.2
    for _ in range(5): x = rs.randint(0, w - 3); streaks(rs, a, x, x + 3, rs.randint(0, h // 2), 30, 0.3)
    return rgba(np.clip(a, 0, 1))


def ties(w=64, h=64):
    """The el's deck from below: ties with gaps of sky (cut-out)."""
    a = np.ones((h, w, 3), np.float32) * col((40, 36, 32)); al = np.ones((h, w), np.float32)
    for y in range(0, h, 16): al[y + 10:y + 16] = 0
    return rgba(a, al)


def train_side(seed, interior=False, w=256, h=96):
    """Half a subway car's side, ~7.7 m: fluted stainless steel, a door pair, windows lit from inside (or cut out to
    look through, for the train window), the line's band."""
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col((168, 170, 172))
    for x in range(0, w, 3): a[:, x] *= 0.86
    a *= (0.85 + 0.25 * fbm(rs, h, w, (32, 16, 8)))[..., None]
    al = np.zeros((h, w), np.float32); cut = np.ones((h, w), np.float32)
    def win(x0, x1, y0, y1):
        a[y0 - 1:y1 + 1, x0 - 1:x1 + 1] = col((50, 50, 54))
        if interior: cut[y0:y1, x0:x1] = 0
        else:
            g = np.ones((y1 - y0, x1 - x0, 3), np.float32) * col((236, 238, 220)); g[(y1 - y0) // 2:] *= 0.8
            for k in range(0, x1 - x0, 7): g[(y1 - y0) // 3:, k:k + 3] *= 0.45            # people standing inside
            a[y0:y1, x0:x1] = g; al[y0:y1, x0:x1] = 1
    for x0 in (10, 150): win(x0 + 4, x0 + 18, 26, 64); win(x0 + 22, x0 + 36, 26, 64)            # door windows
    for x0 in (10, 150): a[18:h - 6, x0:x0 + 2] *= 0.4; a[18:h - 6, x0 + 38:x0 + 40] *= 0.4; a[18:h - 6, x0 + 19:x0 + 21] *= 0.5
    for x0 in (62, 98, 200, 232): win(x0, min(w - 2, x0 + 30), 26, 56)
    a[70:76] = col((140, 40, 160)) if seed % 2 else col((236, 120, 30))
    a[:4] *= 0.6; a[-6:] *= 0.45
    if interior: return rgba(a, cut)
    return rgba(a, al)


def train_front(seed=1, bullet=('7', (170, 40, 170)), w=128, h=128):
    im = Image.new('RGB', (w, h), (160, 162, 164)); d = ImageDraw.Draw(im)
    d.rectangle((14, 20, 114, 66), fill=(30, 32, 36)); d.rectangle((44, 22, 84, 64), fill=(236, 236, 220))
    d.rectangle((20, 4, 108, 16), fill=(10, 10, 10)); text_fit(d, (22, 4, 106, 16), 'EXPRESS', (255, 160, 40), fname='LiberationSans-Regular.ttf', maxpx=12)
    d.ellipse((90, 26, 110, 46), fill=bullet[1]); text_fit(d, (90, 26, 110, 46), bullet[0], (255, 255, 255), fname='LiberationSans-Regular.ttf', maxpx=16)
    for x in (12, 100): d.rectangle((x, 90, x + 16, 102), fill=(255, 250, 220))
    d.rectangle((0, 112, w, h), fill=(40, 40, 40))
    a = np.asarray(im, np.float32) / 255; al = np.zeros((h, w), np.float32); al[22:64, 44:84] = 0.9; al[90:102, 12:28] = 1; al[90:102, 100:116] = 1; al[4:16, 20:108] = 1
    return rgba(a, al)


def car_interior(seed, w=256, h=128):
    """The inside wall of a subway car: ad cards over cut-out windows, a grab rail, the lit panel."""
    rs = np.random.RandomState(seed); r = random.Random(seed)
    im = Image.new('RGB', (w, h), (206, 204, 196)); d = ImageDraw.Draw(im)
    ads = [('NIGHT CLASSES', (30, 60, 150)), ('INJURED? CALL', (200, 30, 40)), ('DERMATOLOGIST', (240, 240, 236)), ('LEARN ENGLISH', (240, 200, 40)), ('POETRY IN MOTION', (40, 120, 90)), ('LOFTS FOR LEASE', (30, 30, 34))]
    for x in range(0, w, 64):
        t, c = ads[r.randrange(len(ads))]
        d.rectangle((x + 2, 4, x + 62, 26), fill=c); text_fit(d, (x + 4, 5, x + 60, 25), t, (255, 255, 255) if sum(c) < 400 else (20, 20, 20), fname='LiberationSans-Regular.ttf', maxpx=12)
    d.rectangle((0, 28, w, 32), fill=(150, 150, 150))
    a = np.asarray(im, np.float32) / 255; cut = np.ones((h, w), np.float32)
    for x in range(8, w, 64): cut[40:96, x:x + 48] = 0; a[38:40, x - 2:x + 50] = 0.3; a[96:98, x - 2:x + 50] = 0.3
    a[100:] *= 0.8
    return rgba(grime(rs, a.copy(), 0.15, 16), cut)


def subway_tile(seed, name='DEKALB AV', band=(150, 60, 40), w=256, h=256):
    """A station wall: white tile, a coloured frieze, the station's name in a mosaic panel, grime at the bottom."""
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col((222, 220, 206))
    for y in range(0, h, 8): a[y] *= 0.72
    for y in range(0, h, 8):
        off = 8 if (y // 8) % 2 else 0
        for x in range(off, w, 16): a[y:y + 8, x] *= 0.75
    a *= (0.9 + 0.12 * rs.rand(h, w, 1))
    a[40:56] = col(band) * (0.8 + 0.2 * rs.rand(16, w, 1)); a[44:52, ::8] *= 1.3
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle((40, 70, 216, 120), fill=tuple(int(c * 0.6) for c in band)); d.rectangle((46, 76, 210, 114), fill=(236, 232, 218))
    text_fit(d, (48, 78, 208, 112), name, (24, 24, 24), fname='LiberationSans-Regular.ttf', maxpx=30)
    a = np.asarray(im, np.float32) / 255
    a[h - 70:] *= np.linspace(1, 0.55, 70)[:, None, None]
    return rgba(grime(rs, a.copy(), 0.25, 32))


def planks(seed, w=64, h=128):
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col((120, 92, 64))
    for x in range(0, w, 8): a[:, x:x + 8] *= rs.uniform(0.75, 1.15); a[:, x] *= 0.45
    a *= (0.8 + 0.3 * fbm(rs, h, w, (16, 8, 4)))[..., None]
    for _ in range(6): y, x = rs.randint(0, h - 2), rs.randint(0, w // 8) * 8; a[y:y + 1, x:x + 8] *= 0.5
    return rgba(np.clip(a, 0, 1))


def granite(seed, w=128, h=128):
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col((150, 140, 124))
    a *= (0.8 + 0.3 * fbm(rs, h, w, (32, 16, 8, 4)))[..., None]; a += rs.uniform(-0.04, 0.04, (h, w, 1))
    for y in range(0, h, 16):
        a[y] *= 0.6
        off = 16 if (y // 16) % 2 else 0
        for x in range(off, w, 32): a[y:y + 16, x] *= 0.65
    for _ in range(6): x = rs.randint(0, w - 4); streaks(rs, a, x, x + 4, rs.randint(0, h), 40, 0.25)
    return rgba(np.clip(a, 0, 1))


def arch_face(seed, w=128, h=256):
    """A bridge tower's face with its two pointed arches (cut-out: the arches are open)."""
    g = granite(seed, w, h); al = np.ones((h, w), np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for cx in (w * 0.27, w * 0.73):
        hw = w * 0.15; top = h * 0.25; spring = h * 0.42
        body = (np.abs(xx - cx) < hw) & (yy > spring) & (yy < h * 0.92)
        r_ = hw * 1.7
        pt = (yy <= spring) & (yy > top) & (((xx - (cx - hw + r_)) ** 2 + (yy - spring) ** 2) < r_ ** 2) & (((xx - (cx + hw - r_)) ** 2 + (yy - spring) ** 2) < r_ ** 2)
        al[body | pt] = 0
    g[..., 3] = al
    return g


def lattice(w=64, h=32, c=(40, 40, 38)):
    """The bridge's iron railing: diagonal lattice between rails (cut-out)."""
    a = np.ones((h, w, 3), np.float32) * col(c); al = np.zeros((h, w), np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    al[((xx + yy) % 12 < 2) | ((xx - yy) % 12 < 2)] = 1; al[:3] = 1; al[-3:] = 1
    return rgba(a, al)


def speaker(w=64, h=96):
    im = Image.new('RGB', (w, h), (24, 24, 26)); d = ImageDraw.Draw(im)
    for cy, r_ in ((26, 18), (70, 22)):
        d.ellipse((32 - r_, cy - r_, 32 + r_, cy + r_), fill=(60, 60, 64)); d.ellipse((32 - r_ // 2, cy - r_ // 2, 32 + r_ // 2, cy + r_ // 2), fill=(14, 14, 14))
    return rgba(np.asarray(im, np.float32) / 255)


# ---------------------------------------------------------------------------------------------------- snow, plazas, courts, parks, shops inside
def snowify(a, seed, amount=0.8, tracks=False):
    """Cover a ground texture with old snow: white where the noise is high, grey slush in the low parts, and two
    dark tyre tracks when it is a street."""
    rs = np.random.RandomState(seed + 77); h, w = a.shape[:2]
    n = fbm(rs, h, w, (32, 16, 8, 4))
    cover = np.clip((n - (1 - amount)) * 4, 0, 1)
    snow = col((226, 230, 238)) * (0.88 + 0.12 * rs.rand(h, w, 1))
    out = a.copy(); out[..., :3] = a[..., :3] * (1 - cover[..., None]) + snow * cover[..., None]
    if tracks:
        for x0 in (w // 5, w // 5 + w // 7, 3 * w // 5, 3 * w // 5 + w // 7):
            out[:, x0:x0 + w // 20, :3] = out[:, x0:x0 + w // 20, :3] * 0.35 + a[:, x0:x0 + w // 20, :3] * 0.6
    return out


def big_screen(seed, w=256, h=192):
    """A plaza's giant screen or wrap: bold colour, a big word, a figure-ish shape (our own ads, no brands)."""
    r = random.Random(seed); rs = np.random.RandomState(seed)
    words = [('LIVE', 'TONIGHT'), ('NEW', 'MUSICAL'), ('FLY', 'NONSTOP'), ('SALE', '50% OFF'), ('NEWS', 'AT 11'), ('COLD', 'COLA'), ('BIG', 'SHOW'), ('JEANS', 'FOR ALL')]
    t1, t2 = words[seed % len(words)]
    bg = r.choice([(220, 30, 60), (30, 80, 220), (250, 180, 20), (20, 20, 24), (140, 30, 200), (20, 170, 140), (250, 90, 20)])
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im)
    for k in range(r.randint(2, 4)):
        c = tuple(min(255, max(0, v + r.randint(-80, 80))) for v in bg); x = r.randint(-60, w); y = r.randint(-60, h)
        d.ellipse((x, y, x + r.randint(60, 200), y + r.randint(60, 200)), fill=c)
    fg = (255, 255, 255) if sum(bg) < 450 else (20, 20, 20)
    text_fit(d, (8, 10, w - 8, int(h * 0.55)), t1, fg, maxpx=110); text_fit(d, (8, int(h * 0.55), w - 8, h - 10), t2, fg, fname='LiberationSans-Regular.ttf', maxpx=50)
    a = np.asarray(im, np.float32) / 255
    a = a * (0.9 + 0.1 * (np.arange(h)[:, None, None] % 3 == 0))                       # the screen's rows
    return rgba(a, np.full((h, w), 1.0, np.float32))


def ticker(w=256, h=24):
    im = Image.new('RGB', (w, h), (10, 10, 12)); d = ImageDraw.Draw(im)
    text_fit(d, (2, 1, w - 2, h - 1), 'NEWS * SPORTS * WEATHER * TRAFFIC', (255, 210, 60), fname='LiberationSans-Regular.ttf', maxpx=h)
    return rgba(np.asarray(im, np.float32) / 255, np.full((h, w), 1.0, np.float32))


def court(seed, w=256, h=256):
    """A park court: painted asphalt, worn, the lines."""
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col((54, 92, 70)); a *= (0.8 + 0.3 * fbm(rs, h, w, (32, 16, 8)))[..., None]
    a[h // 4:3 * h // 4, w // 6:5 * w // 6] = a[h // 4:3 * h // 4, w // 6:5 * w // 6] * 0.6 + col((150, 60, 50)) * 0.4
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im); c = (230, 230, 220)
    d.rectangle((4, 4, w - 5, h - 5), outline=c, width=3); d.line((4, h // 2, w - 5, h // 2), fill=c, width=3)
    d.ellipse((w // 2 - 28, h // 2 - 28, w // 2 + 28, h // 2 + 28), outline=c, width=3)
    for y0, sg in ((4, 1), (h - 5, -1)):
        d.rectangle((w // 2 - 30, min(y0, y0 + sg * 70), w // 2 + 30, max(y0, y0 + sg * 70)), outline=c, width=3)
        d.arc((w // 2 - 100, y0 - 100, w // 2 + 100, y0 + 100), 0 if sg < 0 else 180, 180 if sg < 0 else 360, fill=c, width=3)
    a = np.asarray(im, np.float32) / 255
    return rgba(grime(rs, a.copy(), 0.3, 16))


def chainlink(w=32, h=32, c=(150, 152, 150)):
    a = np.ones((h, w, 3), np.float32) * col(c); al = np.zeros((h, w), np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    al[((xx + yy) % 8 == 0) | ((xx - yy) % 8 == 0)] = 1
    return rgba(a, al)


def grass(seed, w=128, h=128):
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col((62, 92, 44)); a *= (0.7 + 0.45 * fbm(rs, h, w, (32, 16, 8, 4, 2)))[..., None]
    a += rs.uniform(-0.05, 0.05, (h, w, 1)) * col((1, 1.3, 0.6))
    dirt = fbm(rs, h, w, (32, 16)) > 0.75; a[dirt] = a[dirt] * 0.4 + col((110, 90, 60)) * 0.5
    return rgba(np.clip(a, 0, 1))


def shelves(seed, w=192, h=128, fridge=False):
    """A shop's shelves full of goods, or a fridge door of drinks (lit): cans with a band and a rim, bottles with
    necks and caps, chip bags with crimped tops and a round logo, cereal boxes with a panel, small boxes; a price strip
    under each shelf. Painted at PS2 size, so they read as things, not bricks."""
    r = random.Random(seed); rs = np.random.RandomState(seed)
    im = Image.new('RGB', (w, h), (210, 210, 206) if not fridge else (200, 220, 230)); d = ImageDraw.Draw(im)
    cols = [(220, 40, 40), (40, 120, 220), (250, 210, 40), (40, 170, 80), (240, 240, 240), (230, 120, 40), (120, 40, 120), (30, 30, 30), (200, 60, 140), (90, 200, 220)]
    rh = 32
    for y in range(0, h, rh):
        base = y + rh - 5
        d.rectangle((0, base, w, base + 2), fill=(120, 120, 124)); d.rectangle((0, base + 2, w, base + 4), fill=(236, 236, 230))   # shelf lip and price strip
        for px_ in range(4, w, 11): d.rectangle((px_, base + 2, px_ + 4, base + 3), fill=(40, 40, 40))
        x = 1; kind = r.choice(['can', 'bottle', 'bag', 'box', 'cereal'] if not fridge else ['can', 'bottle', 'bottle', 'can'])
        run = 0
        while x < w - 4:
            if run <= 0: kind = r.choice(['can', 'bottle', 'bag', 'box', 'cereal'] if not fridge else ['can', 'bottle', 'bottle', 'can']); c = r.choice(cols); c2 = r.choice(cols); run = r.randint(2, 5)
            run -= 1
            if kind == 'can':
                cw_, ch_ = 6, 11; top = base - ch_
                d.rectangle((x, top, x + cw_ - 1, base - 1), fill=c); d.rectangle((x, top + 4, x + cw_ - 1, top + 6), fill=c2)
                d.rectangle((x + 1, top - 1, x + cw_ - 2, top), fill=(200, 200, 204))
            elif kind == 'bottle':
                cw_, ch_ = 5, 18; top = base - ch_
                d.rectangle((x, top + 6, x + cw_ - 1, base - 1), fill=c); d.rectangle((x + 1, top + 2, x + cw_ - 2, top + 6), fill=c)
                d.rectangle((x + 1, top, x + cw_ - 2, top + 1), fill=c2); d.rectangle((x, top + 10, x + cw_ - 1, top + 13), fill=(240, 240, 236))
            elif kind == 'bag':
                cw_, ch_ = 11, 17; top = base - ch_
                d.polygon([(x, top + 3), (x + cw_ - 1, top + 3), (x + cw_ - 2, base - 1), (x + 1, base - 1)], fill=c)
                for k in range(0, cw_, 2): d.point((x + k, top + 2), fill=c)
                d.ellipse((x + 2, top + 6, x + cw_ - 3, top + 11), fill=c2); d.line((x + 3, top + 13, x + cw_ - 4, top + 13), fill=(255, 255, 255))
            elif kind == 'cereal':
                cw_, ch_ = 9, 24; top = base - ch_
                d.rectangle((x, top, x + cw_ - 1, base - 1), fill=c); d.rectangle((x + 1, top + 3, x + cw_ - 2, top + 6), fill=(250, 250, 246))
                d.ellipse((x + 2, top + 10, x + cw_ - 3, top + 17), fill=c2)
            else:
                cw_, ch_ = 8, 9; top = base - ch_
                d.rectangle((x, top, x + cw_ - 1, base - 1), fill=c); d.rectangle((x, top + 3, x + cw_ - 1, top + 4), fill=c2)
            d.line((x + cw_ - 1, top, x + cw_ - 1, base - 1), fill=tuple(int(v * 0.6) for v in c))   # the shaded side
            x += cw_ + (1 if not fridge else 2)
    if fridge:
        for x in (0, w // 2 - 2, w - 4): d.rectangle((x, 0, x + 4, h), fill=(150, 150, 154))
    a = np.asarray(im, np.float32) / 255
    return rgba(grime(rs, a.copy(), 0.12, 16), np.full((h, w), 0.85 if fridge else 0.0, np.float32))


def fruit(seed, w=128, h=64):
    r = random.Random(seed)
    im = Image.new('RGB', (w, h), (120, 90, 60)); d = ImageDraw.Draw(im)
    for bx in range(0, w, 32):
        c = r.choice([(230, 60, 40), (250, 170, 30), (240, 220, 60), (120, 180, 50), (150, 40, 90), (250, 120, 60)])
        for k in range(28):
            x, y = bx + r.randint(2, 28), r.randint(2, h - 4); rr = r.randint(3, 5)
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=tuple(min(255, max(0, v + r.randint(-30, 30))) for v in c))
        d.line((bx, 0, bx, h), fill=(80, 60, 40), width=2)
    return rgba(np.asarray(im, np.float32) / 255)


def lantern(w=32, h=32):
    yy, xx = (np.mgrid[0:h, 0:w] - 15.5) / 16
    a = np.ones((h, w, 3), np.float32) * col((230, 40, 30)); a[(np.abs(yy) > 0.8)] = col((240, 200, 60))
    for y in range(4, h - 4, 5): a[y] *= 0.75
    return rgba(a, np.ones((h, w), np.float32) * 0.9)


def stars(seed, w=256, h=128):
    rs = np.random.RandomState(seed); a = np.zeros((h, w, 3), np.float32)
    for _ in range(80): y, x = rs.randint(0, h), rs.randint(0, w); a[y, x] = rs.uniform(0.4, 1.0)
    return rgba(a, np.ones((h, w), np.float32))


def newspaper(seed, w=64, h=64):
    """A folded paper on the rack: a masthead of a made-up name, a headline, a photo block, columns of grey lines."""
    r = random.Random(seed)
    im = Image.new('RGB', (w, h), (226, 222, 208)); d = ImageDraw.Draw(im)
    text_fit(d, (2, 1, w - 2, 12), r.choice(['THE CITY', 'THE DAILY', 'METRO', 'THE POST-STAR', 'EVENING NEWS']), (20, 20, 20), fname='LiberationSans-Regular.ttf', maxpx=11)
    d.line((2, 13, w - 2, 13), fill=(30, 30, 30))
    text_fit(d, (2, 15, w - 2, 30), r.choice(['HEAT WAVE!', 'FARE HIKE', 'BLACKOUT', 'SNOW DAY', 'RENT WAR', 'BIG WIN']), (20, 20, 20), maxpx=16)
    d.rectangle((3, 32, w // 2, 52), fill=r.choice([(120, 110, 100), (90, 100, 120), (140, 120, 90)]))
    for y in range(33, h - 3, 3): d.line((w // 2 + 3, y, w - 3, y), fill=(140, 138, 130))
    for y in range(54, h - 2, 3): d.line((3, y, w // 2, y), fill=(140, 138, 130))
    return rgba(np.asarray(im, np.float32) / 255)


def lotto(k, w=64, h=32):
    """The lottery screen over the counter: big numbers on blue, a different draw each picture (k)."""
    r = random.Random(k)
    im = Image.new('RGB', (w, h), (16, 40, 120)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 8), fill=(240, 200, 30)); text_fit(d, (2, 0, w - 2, 8), 'TONIGHT', (20, 20, 60), fname='LiberationSans-Regular.ttf', maxpx=8)
    for j in range(5):
        cx = 7 + j * 12; d.ellipse((cx - 5, 12, cx + 5, 22), fill=(250, 250, 250)); text_fit(d, (cx - 5, 12, cx + 5, 22), str(r.randint(1, 69)), (200, 20, 30), fname='LiberationSans-Regular.ttf', maxpx=9)
    text_fit(d, (2, 23, w - 2, 31), '$%d MILLION' % r.choice([40, 85, 120, 310, 640]), (255, 255, 255), fname='LiberationSans-Regular.ttf', maxpx=8)
    return rgba(np.asarray(im, np.float32) / 255, np.full((h, w), 1.0, np.float32))


def ceiling(seed, w=64, h=64):
    """A drop ceiling: off-white tiles in a grey grid, a water stain or two."""
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col((214, 212, 204)) * (0.9 + 0.1 * rs.rand(h, w, 1))
    a[::32] = col((140, 140, 140)); a[:, ::32] = col((140, 140, 140))
    st = fbm(rs, h, w, (8, 4)) > 0.86; a[st] *= col((0.9, 0.85, 0.74))
    return rgba(a)


def washer(seed, w=64, h=64, dryer=False):
    """A front-loader: white enamel, a dial panel on top, the round door's chrome ring and dark glass (the drum's
    clothes are a separate turning disc behind it)."""
    rs = np.random.RandomState(seed)
    a = np.ones((h, w, 3), np.float32) * col((222, 222, 214) if not dryer else (200, 200, 196)) * (0.93 + 0.07 * rs.rand(h, w, 1))
    a[:12] = col((70, 74, 80)); a[3:9, 6:20] = col((240, 60, 40)); a[3:9, 40:58] = col((180, 230, 255))
    yy, xx = np.mgrid[0:h, 0:w]; rr = np.hypot(xx - 32, yy - 38)
    a[(rr < 22) & (rr > 18)] = col((180, 182, 186)); a[(rr <= 18)] = col((20, 24, 30))
    a[(rr < 22) & (rr > 21)] *= 0.6
    al = np.ones((h, w), np.float32); al[rr <= 18] = 0.0                   # drawn 'cut': the glass shows the drum behind it
    return rgba(grime(rs, a.copy(), 0.12, 16), al)


def clothes(seed, s=32):
    """The drum's load seen through the door: a tumble of coloured cloth."""
    r = random.Random(seed); im = Image.new('RGB', (s, s), (40, 40, 50)); d = ImageDraw.Draw(im)
    for _ in range(14):
        c = r.choice([(200, 40, 40), (40, 90, 200), (240, 240, 230), (40, 40, 40), (240, 200, 60), (60, 160, 90), (230, 120, 170)])
        x, y = r.randint(0, s), r.randint(0, s); d.ellipse((x - 6, y - 4, x + 6, y + 4), fill=c)
    yy, xx = np.mgrid[0:s, 0:s]; m = np.hypot(xx - s / 2 + 0.5, yy - s / 2 + 0.5) < s / 2
    return rgba(np.asarray(im, np.float32) / 255 * 0.8, m.astype(np.float32) * 0.0 + 0.25)


def pizza_case(seed, w=128, h=64):
    """Pies under the glass: whole and cut, cheese, pepperoni, white, a square Sicilian."""
    r = random.Random(seed); im = Image.new('RGB', (w, h), (190, 190, 184)); d = ImageDraw.Draw(im)
    for k in range(4):
        cx = 16 + k * 32; cy = 32
        if k == 3: d.rectangle((cx - 14, cy - 22, cx + 14, cy + 22), fill=(200, 120, 50)); d.rectangle((cx - 12, cy - 20, cx + 12, cy + 20), fill=(220, 80, 40)); continue
        d.ellipse((cx - 15, cy - 15, cx + 15, cy + 15), fill=(200, 140, 70)); top = [(240, 200, 90), (236, 230, 200), (230, 170, 70)][k % 3]
        d.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), fill=top)
        if k != 1:
            for _ in range(8): x, y = cx + r.randint(-9, 9), cy + r.randint(-9, 9); d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(170, 40, 30))
        for a_ in range(0, 360, 60 if k else 90): d.line((cx, cy, cx + 15 * math.cos(math.radians(a_)), cy + 15 * math.sin(math.radians(a_))), fill=(160, 110, 60))
    return rgba(np.asarray(im, np.float32) / 255, np.full((h, w), 0.35, np.float32))


def menu_board(items, w=128, h=64, bg=(20, 20, 24), fg=(255, 240, 200), accent=(240, 60, 40)):
    """A lit menu board: a heading in the accent colour, then items with their prices."""
    im = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(im)
    text_fit(d, (4, 1, w - 4, 14), items[0], accent, maxpx=14)
    rows = items[1:]; rh = (h - 16) / max(1, len(rows))
    for k, (it, pr) in enumerate(rows):
        y = 16 + k * rh
        text_fit(d, (4, y, w * 0.7, y + rh - 1), it, fg, fname='LiberationSans-Regular.ttf', maxpx=int(rh))
        text_fit(d, (w * 0.72, y, w - 4, y + rh - 1), pr, fg, fname='LiberationSans-Regular.ttf', maxpx=int(rh))
    return rgba(np.asarray(im, np.float32) / 255, np.full((h, w), 1.0, np.float32))


def vinyl(c, seed=1, w=32, h=32):
    """Diner booth vinyl: tufted rows with a sheen."""
    rs = np.random.RandomState(seed); a = np.ones((h, w, 3), np.float32) * col(c)
    for y in range(0, h, 8): a[y] *= 0.6; a[y + 1:y + 3] *= 1.15
    a *= 0.92 + 0.08 * rs.rand(h, w, 1)
    return rgba(np.clip(a, 0, 1))


def ocean(seed, w=128, h=128):
    """Night water: dark blue-black swells with pale crests."""
    rs = np.random.RandomState(seed); n = fbm(rs, h, w, (64, 32, 16, 8))
    a = np.ones((h, w, 3), np.float32) * col((14, 20, 34)) * (0.7 + 0.6 * n[..., None])
    crest = np.sin(np.mgrid[0:h, 0:w][0] * 0.35 + n * 6) > 0.92; a[crest] = col((90, 100, 120))
    return rgba(a)


def sand(seed, w=128, h=128):
    rs = np.random.RandomState(seed); n = fbm(rs, h, w, (32, 16, 8, 4))
    a = np.ones((h, w, 3), np.float32) * col((176, 160, 128)) * (0.8 + 0.3 * n[..., None]); a *= 0.94 + 0.06 * rs.rand(h, w, 1)
    return rgba(np.clip(a, 0, 1))


def tv(k, w=32, h=24):
    """A small TV's picture (k: a different picture each time): blocks of colour, a lower third."""
    r = random.Random(k); im = Image.new('RGB', (w, h), r.choice([(40, 80, 140), (60, 120, 60), (140, 60, 40), (30, 30, 60)])); d = ImageDraw.Draw(im)
    for _ in range(3):
        x, y = r.randint(0, w - 8), r.randint(0, h - 10); d.rectangle((x, y, x + r.randint(6, 14), y + r.randint(6, 12)), fill=tuple(r.randint(60, 250) for _ in range(3)))
    d.rectangle((0, h - 6, w, h), fill=(200, 30, 30)); d.rectangle((0, h - 4, w, h), fill=(240, 240, 240))
    return rgba(np.asarray(im, np.float32) / 255, np.full((h, w), 1.0, np.float32))


def sheet(out):
    items = [facade('tenement', 1), facade('prewar', 2), facade('brownstone', 3), facade('office', 4), facade('tenement2', 5), facade('prewar2', 6),
             storefront('DELI GROCERY', 1), storefront('LAUNDROMAT', 2), storefront('PIZZA', 3, gate=True), asphalt(1), sidewalk(2),
             car_atlas(1, (230, 180, 20), 'cab'), car_atlas(2, (40, 60, 110)), billboard(2), poster_wall(1),
             leaves(1), wood(1), awning(1, text='DELI'), truck_box(1), bus_side(1), sign('W 4 ST', (255, 255, 255), (20, 110, 60)), sidewall(3)]
    S = 256; cols = 6; rows = (len(items) + cols - 1) // cols
    out_im = Image.new('RGB', (S * cols, S * rows), (255, 0, 255))
    for k, a in enumerate(items):
        im = Image.fromarray((np.clip(a[..., :3], 0, 1) * 255).astype(np.uint8)).resize((S, int(S * a.shape[0] / a.shape[1])), Image.NEAREST)
        out_im.paste(im, ((k % cols) * S, (k // cols) * S))
    out_im.save(out)


if __name__ == '__main__':
    import sys
    sheet(sys.argv[1])
