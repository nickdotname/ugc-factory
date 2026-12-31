"""Play along with your hands: four songs, four levels, and the hook says where you will fail.
   tap.py table OUT.mp4 | fingers OUT.mp4 [--frames 20,140 SHEET.png]"""
import json, os, subprocess, sys
import cv2, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import resample_poly
ROOT = os.environ.get('CQ_ROOT', '/tmp/lock-c1/'); S = ROOT + 'studio/songs/'; FP = ROOT + 'fonts/'; FPS, SR = 30, 48000; clip = lambda x: float(np.clip(x, 0, 1)); sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(clip((x - a) / (b - a)))
# (song, title, first beat, beats, level word, pattern: one string per lane over `cyc` beats, a hit where there is an x)
TABLE = dict(lanes=2, title=('YOUR LEFT HAND WILL', 'QUIT AT LEVEL 3'), sub='tap the table. left. right.', levels=[
    ('subway-maintenance', 'Subway Maintenance', 57.45, 8, 'EASY', 2, ['.x', 'x.']),
    ('fixation', 'Fixation', 96.63, 16, 'MEDIUM', 2, ['..x.', 'xx.x']),
    ('talk', 'Talk', 102.17, 16, 'HARD', 2, ['x..x..', 'x.x.x.']),
    ('hair-of-the-dog', 'Hair of the Dog', 11.76, 20, 'GOOD LUCK', 4, ['.x..x.xx', 'x.xx.x..'])])
FING = dict(lanes=4, title=('YOUR RING FINGER', 'GIVES UP AT LEVEL 3'), sub='tap each finger to your thumb', levels=[
    ('silver-and-gold', 'SILVER AND GOLD', 79.69, 14, 'LV 1', 4, ['x...', '.x..', '..x.', '...x']),
    ('notta-problem', 'NOTTA PROBLEM', 64.83, 14, 'LV 2', 4, ['x......x', '..x..x..', '...xx...', '.x......']),
    ('wont-be-the-same-again', "WON'T BE THE SAME", 86.78, 18, 'LV 3', 4, ['x....x..', '..x.....', '.x.x..x.', '....x..x']),
    ('myth-of-sisyphus', 'MYTH OF SISYPHUS', 42.05, 18, 'LV 4', 4, ['x...x.......x...', '..x...x...x...x.', 'x.....x.x....x.x'.replace('x.....x.x', '.......xx'), '...x.x...x.x....'])])
def plan(G):
    t = 2.05; L = []
    for k, (slug, name, a, n, word, cyc, pat) in enumerate(G['levels']):
        b = np.array(json.load(open(S + slug + '/song.json'))['beat_times']); i = int(np.argmin(np.abs(b - a))); at = lambda q: float(np.interp(i + q, np.arange(len(b)), b) - b[i]); lead = 2.05 if k == 0 else 0.; N = []; m = len(pat[0])
        for c in range(0, n, cyc):
            for ln, p in enumerate(pat):
                for j, ch in enumerate(p):
                    q = c + j * cyc / m
                    if ch == 'x' and q < n and not (k and q < 2): N.append((t + at(q), ln))
        L.append(dict(slug=slug, name=name, word=word, t0=t, t1=t + at(n), src=float(b[i]), notes=sorted(N), beats=[t + at(q) for q in range(n + 1)])); t += at(n)
    return L, t + 2.3
def sound(G, L, end, out):
    y = np.zeros((int(end * SR), 2)); 
    for k, l in enumerate(L):
        a = l['src'] - (l['t0'] if k == 0 else 0); t0 = 0. if k == 0 else l['t0']; t1 = end if k == len(L) - 1 else l['t1']; x, sr = sf.read(S + l['slug'] + '/master.ogg', dtype='float32', always_2d=True); x = x[int(a * sr):int((a + t1 - t0) * sr)]; x = np.repeat(x, 2, 1) if x.shape[1] == 1 else x; x = resample_poly(x, SR, sr, axis=0); i = int(t0 * SR); x = x[:len(y) - i]; f = int(.006 * SR); x[:f] *= np.linspace(0, 1, f)[:, None]; g = f if k < len(L) - 1 else int(.5 * SR); x[-g:] *= np.linspace(1, 0, g)[:, None]; y[i:i + len(x)] += x
    r = np.random.default_rng(1); u = np.arange(int(.09 * SR)) / SR; F = [(330, 520), (392, 494, 587, 740)][G['lanes'] == 4]
    for l in L:
        for t, ln in l['notes']: f = F[ln]; c = (np.sin(2 * np.pi * f * u) * np.exp(-u / .022) + .5 * np.sin(2 * np.pi * f * 2.7 * u) * np.exp(-u / .008) + .5 * r.normal(size=len(u)) * np.exp(-u / .002)) * (1 if G['lanes'] == 2 else .8); i = int(t * SR); c = c[:len(y) - i]; y[i:i + len(c)] += (c * .13)[:, None]
    pk = np.abs(y); y = np.where(pk > .85, np.sign(y) * (.85 + .13 * np.tanh((pk - .85) / .13)), y); sf.write(out, y, SR)
def level(L, t): return next((k for k, l in enumerate(L) if t < l['t1']), len(L))
_F = {}
def font(n, s): return _F.setdefault((n, s), ImageFont.truetype(FP + n, s))
def center(d, x, y, s, f, fill, sw=0, sf_=None): d.text((x, y), s, font=f, fill=fill, anchor='mm', stroke_width=sw, stroke_fill=sf_)
# ==== the table: two hands with faces, one of them is not going to make it =====================================================
PALS = [((176, 156, 246), (160, 138, 234)), ((112, 206, 214), (92, 190, 200)), ((255, 176, 92), (246, 158, 70)), ((244, 98, 112), (230, 78, 94))]; INK, SKN, SKD = (34, 24, 54), (255, 214, 184), (240, 178, 146); LC = [(255, 84, 120), (40, 190, 170)]
class Table:
    W, H, SS = 1080, 1920, 2
    def __init__(s, G, L, end): s.G, s.L, s.end = G, L, end; s.X = (320, 760); s.HY = 1130; s.bg = [s.back(p) for p in PALS]
    def back(s, p):
        im = Image.new('RGB', (1080, 1920), p[0]); d = ImageDraw.Draw(im)
        for y in range(0, 1920, 54):
            for x in range(0, 1080, 54): o = 27 * ((y // 54) % 2); d.ellipse((x + o - 7, y - 7, x + o + 7, y + 7), fill=p[1])
        d.rounded_rectangle((-40, 1290, 1120, 2000), 60, fill=(150, 96, 62)); d.rounded_rectangle((-40, 1290, 1120, 1316), 13, fill=(186, 126, 84)); [d.line((0, y, 1080, y + 14), fill=(138, 86, 54), width=5) for y in (1420, 1560, 1690, 1830)]; return im
    def hand(s, d, side, hit, tired, t):
        k = 2; x0 = s.X[side]; y0 = 1520 + 26 * hit + (10 * np.sin(2.2 * t + side) if hit < .05 else 0) + 34 * tired; f = 1 if side == 0 else -1; sc = 1 - .05 * hit; P = lambda x, y: ((x0 + f * x * sc) * k, (y0 + y * sc) * k); w = 9
        def cap(a, b, r, col, out=True):
            for rr, c in (((r + w), INK), (r, col)) if out else ((r, col),): d.line((*P(*a), *P(*b)), fill=c, width=int(2 * rr * sc * k)); [d.ellipse((P(*q)[0] - rr * sc * k, P(*q)[1] - rr * sc * k, P(*q)[0] + rr * sc * k, P(*q)[1] + rr * sc * k), fill=c) for q in (a, b)]
        col = LC[side]; cu = 60 * tired; sp = 1 + .12 * hit
        cap((-6, 250), (0, 420), 92, col); cap((112, 60), (168 * sp, -30 + cu * .5), 36, SKN)      # sleeve, thumb
        F = [((-104, -60), (-128 * sp, -190 + cu)), ((-38, -84), (-46 * sp, -250 + cu)), ((30, -84), (32 * sp, -258 + cu)), ((94, -58), (108 * sp, -214 + cu))]
        for a, b in F: cap(a, b, 35, SKN)
        xs = sorted([P(-142, 0)[0], P(134, 0)[0]]); d.rounded_rectangle((xs[0] - w * k, P(0, -112)[1] - w * k, xs[1] + w * k, P(0, 214)[1] + w * k), 92 * k, fill=INK); d.rounded_rectangle((xs[0], P(0, -112)[1], xs[1], P(0, 214)[1]), 92 * k, fill=SKN)
        for a, b in F: cap(a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), 34, SKN, False); q = P(b[0], b[1] - 8); d.rounded_rectangle((q[0] - 18 * k, q[1] - 24 * k, q[0] + 18 * k, q[1] + 14 * k), 16 * k, fill=(255, 236, 222))
        cap((92, 74), (126, 30), 33, SKN, False)
        dead = tired > .85; [d.ellipse((P(q, 88)[0] - 26 * k, P(q, 88)[1] - 15 * k, P(q, 88)[0] + 26 * k, P(q, 88)[1] + 15 * k), fill=(255, 150, 140)) for q in (-92, 84)]
        for q in (-52, 44):
            c = P(q, 30); r = 30 * k
            if dead: [d.line((c[0] - 18 * k, c[1] - g * 18 * k, c[0] + 18 * k, c[1] + g * 18 * k), fill=INK, width=9 * k) for g in (-1, 1)]
            else:
                d.ellipse((c[0] - r, c[1] - 1.15 * r, c[0] + r, c[1] + 1.15 * r), fill=(255, 255, 255), outline=INK, width=6 * k); py = c[1] - .35 * r * (1 - tired); d.ellipse((c[0] - 14 * k, py - 16 * k, c[0] + 14 * k, py + 16 * k), fill=INK); d.ellipse((c[0] - 9 * k, py - 12 * k, c[0] - 1 * k, py - 3 * k), fill=(255, 255, 255))
                if tired > .1: d.chord((c[0] - r, c[1] - 1.15 * r, c[0] + r, c[1] + 1.15 * r), 180 - 0, 360, fill=SKD) if tired > .5 else d.chord((c[0] - r, c[1] - 1.15 * r, c[0] + r, c[1] + 1.15 * r), 205, 335, fill=SKD)
        c = P(-4, 112)
        if hit > .3 and not dead: d.ellipse((c[0] - 24 * k, c[1] - 14 * k, c[0] + 24 * k, c[1] + 30 * k), fill=(120, 24, 50), outline=INK, width=6 * k)
        elif tired > .4: d.arc((c[0] - 30 * k, c[1] + 0 * k, c[0] + 30 * k, c[1] + 40 * k), 195, 345, fill=INK, width=8 * k)
        else: d.arc((c[0] - 32 * k, c[1] - 30 * k, c[0] + 32 * k, c[1] + 20 * k), 15, 165, fill=INK, width=8 * k)
        if tired > .15:
            for i in range(int(1 + 4 * tired)): u = (t * 1.3 + i * .37) % 1; c = P((-1) ** i * (150 + 26 * u), -60 + 40 * (i % 3) + 190 * u); d.ellipse((c[0] - 12 * k, c[1] - 10 * k, c[0] + 12 * k, c[1] + 18 * k), fill=(120, 214, 255), outline=INK, width=4 * k); d.polygon([(c[0] - 11 * k, c[1] - 2 * k), (c[0], c[1] - 28 * k), (c[0] + 11 * k, c[1] - 2 * k)], fill=(120, 214, 255))
        if dead: g = .16 * np.sin(6 * t); a = P(-205, 160); b = (a[0] + 300 * k * np.sin(g - .1), a[1] - 330 * k); d.line((*a, *b), fill=INK, width=20 * k); d.line((*a, *b), fill=(190, 130, 80), width=9 * k); n = (b[0] + 150 * k, b[1] + 14 * k + 12 * k * np.sin(9 * t)); d.polygon([b, n, (n[0] - 6 * k, n[1] + 100 * k), (b[0] - 18 * k, b[1] + 104 * k)], fill=(255, 255, 255), outline=INK, width=8 * k)
    def frame(s, t):
        k = level(s.L, t); kk = min(k, 3); l = s.L[kk]; im = s.bg[kk if t > 2.05 else 0].copy(); d = ImageDraw.Draw(im); N = [n for q in s.L for n in q['notes']]; AP = 1.05
        for i, x in enumerate(s.X):
            near = min([abs(t - a) if t >= a else 9 for a, ln in N if ln == i] + [9]); h = np.exp(-near / .09); d.rounded_rectangle((x - 172, 470, x + 172, 1262), 60, fill=INK); d.rounded_rectangle((x - 158, 484, x + 158, 1248), 48, fill=(58, 44, 86)); y = s.HY; r = 108 + 12 * h
            if h > .05: d.ellipse((x - r - 34 * h, y - r - 34 * h, x + r + 34 * h, y + r + 34 * h), fill=tuple(int(58 + (c - 58) * .55 * h) for c in LC[i]))
            d.ellipse((x - r, y - r, x + r, y + r), fill=LC[i] if h > .25 else (40, 30, 62), outline=LC[i], width=14)
        for a, ln in N:
            u = (a - t) / (2.1 if a < s.L[0]['t1'] else AP)
            if -.0 < u < 1.02: y = s.HY - (s.HY - 575) * u; x = s.X[ln]; r = 78; d.ellipse((x - r - 8, y - r - 8, x + r + 8, y + r + 8), fill=INK); d.ellipse((x - r, y - r, x + r, y + r), fill=LC[ln]); d.ellipse((x - r + 16, y - r + 12, x - 10, y - 26), fill=tuple(min(255, c + 60) for c in LC[ln])); center(d, x, y + 4, 'LR'[ln], font('TitanOne-Regular.ttf', 84), (255, 255, 255))
        big = Image.new('RGBA', (2160, 1400)); bd = ImageDraw.Draw(big); tl = {0: 0, 1: .28}.get(k, 0) if t > 2.05 else 0; tl = tl if k < 2 else .45 + .30 * sm(l['t0'], l['t0'] + 2.5, t) + .25 * (t > l['t0'] + 3.4) if k == 2 else 1. if k > 2 else tl
        im2 = Image.new('RGBA', (2160, 3840)); 
        s._d = ImageDraw.Draw(im2)
        for i in (0, 1): near = min([(t - a) if t >= a else 9 for a, ln in N if ln == i] + [9]); nx = min([a - t for a, ln in N if ln == i and a > t] + [9]); h = max(np.exp(-near / .07), sm(.10, 0, nx)); s.hand(s._d, i, h, tl if i == 0 else min(.3, .3 * (k >= 3)), t)
        hd = im2.crop((0, 2200, 2160, 3840)).resize((1080, 820), Image.LANCZOS); im.paste(hd, (0, 1100), hd); d = ImageDraw.Draw(im); T1 = font('TitanOne-Regular.ttf', 84); T2 = font('TitanOne-Regular.ttf', 104)
        if t < 2.05: center(d, 540, 210, s.G['title'][0], T1, (255, 255, 255), 14, INK); center(d, 540, 326, s.G['title'][1], T2, (255, 226, 60), 16, INK); center(d, 540, 420, s.G['sub'], font('TitanOne-Regular.ttf', 44), (255, 255, 255), 9, INK)
        elif k >= 4: d.rounded_rectangle((90, 560, 990, 1020), 60, fill=INK); center(d, 540, 680, 'WHERE DID', T2, (255, 255, 255)); center(d, 540, 800, 'YOU QUIT?', T2, (255, 226, 60)); [d.ellipse((240 + 200 * i - 50, 870, 240 + 200 * i + 50, 970), fill=PALS[i][0]) for i in range(4)]; [center(d, 240 + 200 * i, 922, str(i + 1), font('TitanOne-Regular.ttf', 62), INK) for i in range(4)]
        if 2.05 <= t: 
            p = 1 + .35 * np.exp(-(t - l['t0']) / .12); s_ = 'LEVEL %d   %s' % (kk + 1, l['word']); f = font('TitanOne-Regular.ttf', int(50 * p)); w = d.textlength(s_, font=f) / 2 + 36; d.rounded_rectangle((540 - w, 170 - 42 * p, 540 + w, 170 + 42 * p), 40, fill=INK); center(d, 540, 172, s_, f, (255, 226, 60)); f = font('TitanOne-Regular.ttf', 96 if len(l['name']) < 13 else 78); center(d, 540, 284, l['name'], f, (255, 255, 255), 14, INK)
            for i, q in enumerate(s.L): x = 170 + i * 190; d.rounded_rectangle((x, 370, x + 172, 392), 11, fill=INK); e = clip((t - q['t0']) / (q['t1'] - q['t0'])); e > .06 and d.rounded_rectangle((x + 4, 374, x + 4 + 164 * e, 388), 7, fill=(255, 226, 60))
        return np.asarray(im)
# ==== the pixels ==================================================================================================================
def pix(s, size, col, sh=None):
    f = font('BarlowCondensed-Bold.ttf', size); w = int(f.getlength(s)) + 4; m = Image.new('L', (w, size + 6)); ImageDraw.Draw(m).text((2, 0), s, font=f, fill=255); return m.point(lambda v: 255 if v > 110 else 0)
GLY = {c: r for c, r in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!?'. ", "0E11111F111111 1E11111E11111E 0E11101010110E 1E11111111111E 1F10101E10101F 1F10101E101010 0E11101711110F 1111111F111111 0E04040404040E 0702020202120C 11121418141211 1010101010101F 111B1515111111 11191915131311 0E11111111110E 1E11111E101010 0E11111115120D 1E11111E141211 0F10100E01011E 1F040404040404 1111111111110E 11111111110A04 11111115151B11 11110A040A1111 11110A04040404 1F01020408101F 0E11131519110E 040C040404040E 0E11010204081F 1F02040201110E 02060A121F0202 1F101E0101110E 0608101E11110E 1F010204080808 0E11110E11110E 0E11110F01020C 04040404040004 0E110102040004 04040800000000 00000000000404 00000000000000".split())}
def ptext(a, s, x, y, col, z=1, sh=(12, 8, 30), mid=True):
    w = sum(4 * z if c == ' ' else 6 * z for c in s) - z; x = int(x - w / 2) if mid else x
    for c in s:
        if c == ' ': x += 4 * z; continue
        g = GLY[c]; m = np.array([[int(g[2 * r:2 * r + 2], 16) >> (4 - q) & 1 for q in range(5)] for r in range(7)], bool).repeat(z, 0).repeat(z, 1); h, ww = m.shape
        for dx, dy, cc in ((-1, 0, sh), (1, 0, sh), (0, -1, sh), (0, 1, sh), (1, 1, sh), (0, 2, sh), (0, 0, col)): v = a[y + dy:y + dy + h, x + dx:x + dx + ww]; v[m[:v.shape[0], :v.shape[1]]] = cc
        x += 6 * z
FC = [(255, 205, 60), (255, 90, 140), (70, 220, 255), (170, 120, 255)]; SKY = [((28, 34, 92), (54, 66, 150)), ((16, 74, 78), (30, 116, 108)), ((84, 32, 110), (128, 52, 140)), ((110, 22, 40), (160, 44, 44))]
class Pixels:
    W, H = 180, 320
    def __init__(s, G, L, end): s.G, s.L, s.end = G, L, end; s.X = (45, 75, 105, 135); s.HY = 170; r = np.random.default_rng(4); s.st = r.integers(0, [180, 320], (60, 2)); s.N = [n for q in L for n in q['notes']]
    def disc(s, a, x, y, r, c, o=None):
        Y, X = np.mgrid[0:s.H, 0:s.W]; q = (X - x) ** 2 + (Y - y) ** 2
        if o is not None: a[q <= (r + 1.2) ** 2] = o
        a[q <= r * r + .5] = c
    def cap(s, a, p, q, r, c):
        Y, X = np.mgrid[0:s.H, 0:s.W]; p, q = np.array(p, float), np.array(q, float); v = q - p; u = np.clip(((X - p[0]) * v[0] + (Y - p[1]) * v[1]) / max(v @ v, 1e-6), 0, 1); D = np.hypot(X - p[0] - u * v[0], Y - p[1] - u * v[1]); a[D <= r + 1.1] = (20, 12, 34); a[D <= r] = c; a[(D <= r) & (D > r - 1.6) & (X > p[0] + u * v[0] + r * .35)] = tuple(int(z * .84) for z in c); return D, u
    def frame(s, t):
        k = level(s.L, t); kk = min(k, 3); l = s.L[kk]; c0, c1 = SKY[kk if t > 2.05 else 0]; a = np.zeros((s.H, s.W, 3), 'u1'); Y = np.arange(s.H)[:, None]; dz = ((np.arange(s.W)[None] + Y) % 2) * 9; g = np.clip((Y + dz) // 40, 0, 8) / 8.; a[:] = (np.array(c0) + (np.array(c1) - c0) * g[..., None]).astype('u1'); T_ = int(t * FPS)
        for i, (x, y) in enumerate(s.st): yy = (y + (T_ // (2 + i % 3))) % s.H; a[yy, x] = (255, 255, 255) if (T_ // 8 + i) % 7 else (150, 160, 230)
        hit = []
        for i, x in enumerate(s.X):
            near = min([(t - q) if t >= q else 9 for q, ln in s.N if ln == i] + [9]); nx = min([q - t for q, ln in s.N if ln == i and q > t] + [9]); hit.append(max(1. if near < .06 else sm(.15, .06, near), sm(.07, .01, nx))); f = near < .12; a[62:182, x - 13:x + 14] = (14, 10, 34); a[63:181, x - 12:x + 13] = tuple(int(14 + z * (.30 if f else .12)) for z in FC[i]); a[62:182, [x - 13, x + 13]] = FC[i]; s.disc(a, x, s.HY, 10 if f else 9, FC[i] if f else (24, 18, 48), FC[i])
            if near < .3:
                for j in range(8): r = 10 + 40 * near; xx, yy = int(x + r * np.cos(j * np.pi / 4)), int(s.HY + r * np.sin(j * np.pi / 4)); a[yy:yy + 2, xx:xx + 2] = (255, 255, 255) if near < .12 else FC[i]
        for q, ln in s.N:
            u = (q - t) / (2.1 if q < s.L[0]['t1'] else 1.1)
            if 0 < u < 1: # a coin with a face
                x, y = s.X[ln], int(s.HY - (s.HY - 72) * u); s.disc(a, x, y, 8, FC[ln], (14, 10, 34)); a[y - 6:y - 4, x - 4:x] = (255, 255, 255); a[y - 1:y + 2, x - 3] = a[y - 1:y + 2, x + 3] = (30, 16, 44); a[y + 4, x - 1:x + 2] = (30, 16, 44)
        sk, sd = (255, 206, 170), (222, 160, 128); wk = k == 2 and t > l['t0'] + 3.; dead = (k == 2 and t > l['t0'] + 5.) or k > 2; tp = np.array([52., 252.]); Yg, Xg = np.mgrid[0:s.H, 0:s.W]
        s.cap(a, (90, 330), (90, 306), 27, (70, 200, 110)); s.cap(a, (70, 262), (110, 262), 23, sk); a[238:300, 62:118] = np.where(((np.hypot(np.maximum(abs(Xg[238:300, 62:118] - 90) - 22, 0), np.maximum(abs(Yg[238:300, 62:118] - 268) - 20, 0)) <= 9))[..., None], sk, a[238:300, 62:118]); s.cap(a, (66, 282), (48, 262), 8.5, sk); [a.__setitem__((slice(y, y + 1), slice(74, 100)), sd) for y in (270, 279)]
        base = [(66, 246), (82, 240), (98, 240), (114, 247)]; tip = [(60, 204), (80, 194), (101, 196), (121, 210)]
        for i in sorted(range(4), key=lambda i: hit[i]):
            h = hit[i]; dr = 11 if (dead and i == 2) else 5 if (wk and i == 2) else 0; b = np.array(base[i], float); e = np.array(tip[i], float) + [0, dr]; e = e * (1 - h) + (tp + [5 + 2 * i, -3]) * h; m = (b + e) / 2 + np.array([4, -13 - 3 * i]) * h; s.cap(a, b, m, 7.6, sk); s.cap(a, m, e, 7.4, sk); D = np.hypot(Xg - e[0], Yg - e[1]); a[D <= 6.6] = FC[i]; a[(D <= 6.6) & (Xg + Yg < e[0] + e[1] - 5)] = tuple(min(255, z + 50) for z in FC[i])
            ex, ey = int(e[0]), int(e[1] + (0 if h < .5 else 0))
            if i == 2 and dead: [a.__setitem__((ey + dy, ex + sx * 3 + dx), (30, 10, 50)) for sx in (-1, 1) for dx, dy in ((-1, -1), (0, 0), (1, 1), (-1, 1), (1, -1))]
            else: a[ey - 2:ey + 1, ex - 3] = a[ey - 2:ey + 1, ex + 2] = (30, 10, 50); a[ey + 3, ex - 1:ex + 1] = (30, 10, 50)
            if i == 2 and wk or (i == 2 and dead): q = (T_ * 2) % 26; a[ey - 6 + q:ey - 2 + q, ex + 10:ex + 12] = (120, 220, 255)
            if i == 2 and dead: fx = ex + 7 + (T_ // 6) % 2; a[max(0, ey - 30):ey - 2, ex + 8] = (240, 230, 210); a[max(0, ey - 30):ey - 18, ex + 9:ex + 24 + (T_ // 6) % 2] = (255, 255, 255)
        s.cap(a, (66, 282), (50, 262), 8., sk) if max(hit) > .3 else None; s.cap(a, (50, 262), tuple(tp), 7.6, sk); D = np.hypot(Xg - tp[0], Yg - tp[1]); a[D <= 6] = (255, 236, 220)
        if t < 2.05: ptext(a, 'YOUR RING', 90, 17, (255, 255, 255), 2); ptext(a, 'FINGER QUITS', 90, 34, (70, 220, 255), 2); ptext(a, 'AT LEVEL 3', 90, 51, (255, 220, 70), 2); ptext(a, 'TAP EACH FINGER', 90, 100, (255, 255, 255)); ptext(a, 'TO YOUR THUMB', 90, 111, (255, 255, 255))
        else:
            ptext(a, 'LEVEL %d' % (kk + 1), 90, 17, (255, 220, 70), 2 if t - l['t0'] < .5 else 1); ptext(a, l['name'], 90, 34, (255, 255, 255)) if t - l['t0'] > .5 else None
            for i, q in enumerate(s.L): x = 34 + i * 29; a[48:53, x:x + 26] = (14, 10, 34); e = clip((t - q['t0']) / (q['t1'] - q['t0'])); a[49:52, x + 1:x + 1 + int(24 * e)] = FC[i]
        if k >= 4: a[88:140, 24:157] = (14, 10, 34); a[90:138, 26:155] = (40, 28, 84); ptext(a, 'WHICH FINGER', 90, 98, (255, 255, 255)); ptext(a, 'QUIT FIRST?', 90, 113, (255, 220, 70))
        return a.repeat(6, 0).repeat(6, 1)
def main(a):
    G = TABLE if a[0] == 'table' else FING; L, end = plan(G); V = (Table if a[0] == 'table' else Pixels)(G, L, end)
    if '--frames' in a:
        ts = [float(x) for x in a[a.index('--frames') + 1].split(',')]; I = [cv2.resize(V.frame(t), (360, 640), interpolation=cv2.INTER_AREA) for t in ts]; I += [I[0] * 0] * (-len(I) % 5); cv2.imwrite(a[-1], np.vstack([np.hstack(I[i:i + 5]) for i in range(0, len(I), 5)])[..., ::-1]); print([(l['name'], round(l['t0'], 2), round(l['t1'], 2), len(l['notes'])) for l in L], round(end, 2)); return
    w = a[1] + '.wav'; sound(G, L, end, w); f = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-', '-i', w, '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', a[1]], stdin=subprocess.PIPE)
    for i in range(int(end * FPS)): f.stdin.write(V.frame(i / FPS).tobytes())
    f.stdin.close(); print(f.wait()); os.remove(w)
main(sys.argv[1:])
