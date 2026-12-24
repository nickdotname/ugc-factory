#!/usr/bin/env python3
"""zoom.into.art, style `madeof`: what a famous picture is made of, poured into jars.

    python studio/madeof_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/madeof_video.py SONG_DIR SEED SHEET.png --frames 0,90,200     (a sheet; CQ_KNOBS='{"work":"pearl"}')

The picture stands on an easel in a sunlit room with five empty jars in front of it. One colour a bar comes off the cloth
as grains and pours into its jar; a full jar would be the whole picture, so the heights are the shares. The famous part is
left alone on bare linen, then goes too: its jar is the surprise. On the drop everything flies back and the picture is whole.

True by construction: the scan is cut into ~360,000 equal squares (studio/madeof/colours.py), each square is one grain,
each grain goes to its own colour's jar, and the numbers on the labels are the counts of those same grains, rounded to
tenths that add up to 100.0. It is the share of this scan's pixels, and the last card says so.

studio/madeof/: works.json (pictures, colour groups, words, sources), scans/ (public-domain files from Wikimedia Commons),
plates/ (the rooms, rendered once in Blender by plate.py; no Blender needed here), geo.py (where things stand),
grains.c (flight, powder, light). Knob: work (SUBJECT)."""
import ctypes, json, math, os, random, subprocess, sys, tempfile
import numpy as np, cv2
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, 'madeof')
for p_ in (HERE, os.path.join(HERE, 'spheres'), D):
    if p_ not in sys.path: sys.path.insert(0, p_)
from onewait import FPS, H, K, W, ease, font, fit, main
from drop import Drop
import colours as C, geo as G

HAND, HEAD = 'PermanentMarker-Regular.ttf', 'Fraunces.ttf'
LINEN = np.array([.50, .405, .29], np.float32)
F32 = np.float32


def lin(bgr8):
    """8 or 16 bit sRGB (BGR) to linear RGB."""
    x = bgr8[..., ::-1].astype(F32) / (65535 if bgr8.dtype == np.uint16 else 255)
    return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4).astype(F32)


def works():
    with open(os.path.join(D, 'works.json'), encoding='utf-8') as f: return [w for w in json.load(f)['works'] if w.get('colours')]


def lib():
    src = os.path.join(D, 'grains.c'); so = os.path.join(tempfile.gettempdir(), 'cq-madeof-%d.so' % int(os.path.getmtime(src) * 10))
    if not os.path.exists(so):
        part = so + '.%d' % os.getpid(); subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', part, src, '-lm'], check=True); os.replace(part, so)
    return ctypes.CDLL(so)


def P(a): return a.ctypes.data_as(ctypes.c_void_p)
def f(*v): return [ctypes.c_float(x) for x in v]


class Video(Drop):
    AFTER = 3.9

    def lead(self, spb):
        self.u = u = 2 if spb > .56 else 4                                     # beats a colour: a bar, or half a slow one
        return 4 + 4 * u + (12 if spb < .36 else 8)

    # ---------------------------------------------------------------- the plan
    def plan(self, r):
        all_ = works(); key = K.pick('work', [w['key'] for w in all_], r); self.w = w = next(x for x in all_ if x['key'] == key)
        self.room = w['room']
        self.L = lib(); img = C.scan(key); self.g, lab = C.labels(w); n5 = len(w['colours']); self.names = [c['name'] for c in w['colours']]
        self.pct, self.count = C.shares(lab, n5)
        rs = np.random.default_rng(self.seed); gh, gw = lab.shape; asp = img.shape[1] / img.shape[0]; self.cw, self.ch = cw, ch = G.canvas(asp)
        B = [self.beatf(k) / FPS for k in range(self.leadn + 1)]; u = self.u
        self.start = [B[4 + u * k] for k in range(4)] + [B[4 + 4 * u]]; self.drop = self.land / FPS
        last = self.drop - self.start[4]; self.last = last
        span = [B[4 + u * (k + 1)] - B[4 + u * k] for k in range(4)] + [last * .40]     # how long each colour pours
        self.start[4] += last * .27; self.span = span
        # one grain a square
        grp = lab.ravel().astype(np.int32); yy, xx = np.mgrid[0:gh, 0:gw]; fx = (xx.ravel() + .5) / gw - .5; fz = 1 - (yy.ravel() + .5) / gh; N = len(grp); self.N = N
        self.grp = grp; up = fz * ch; self.P0 = np.stack([fx * cw, G.CANVAS_Y + up * math.sin(G.LEAN) - .001, G.CANVAS_Z + up * math.cos(G.LEAN)], 1).astype(F32)
        glin = lin(self.g).reshape(-1, 3); self.alb = glin.astype(F32)
        # the order they leave in: a front that crosses the picture, ragged like a tide line
        q = cv2.resize(rs.standard_normal((9, 11)).astype(F32), (gw, gh), interpolation=cv2.INTER_CUBIC) + .5 * cv2.resize(rs.standard_normal((40, 50)).astype(F32), (gw, gh), interpolation=cv2.INTER_CUBIC)
        rank = np.zeros(N, F32); jar = grp; lo, hi, d = np.zeros(N, F32), np.zeros(N, F32), np.zeros(N, F32); self.cols = []; self.off = []
        for k in range(n5):
            i = np.nonzero(grp == k)[0]; a = rs.uniform(0, 6.283); s = fx[i] * math.cos(a) + fz[i] * math.sin(a) + .16 * q.ravel()[i] + .05 * rs.standard_normal(len(i))
            o = i[np.argsort(s)]; rank[o] = (np.arange(len(o)) + .5) / len(o); self.cols.append(np.ascontiguousarray(self.alb[o]))
            fl = min(.85, .48 * span[k]); d[i] = fl * rs.uniform(.82, 1.0, len(i)); lo[i] = self.start[k] + rank[i] * (span[k] - fl) * .98
        self.t0g = lo; self.d0g = d.astype(F32); self.t1g = (self.drop + (1 - rank) * .34 + rs.uniform(0, .10, N)).astype(F32); self.d1g = rs.uniform(.70, 1.02, N).astype(F32)
        self.Rin = G.JAR_R - G.WALL - .0004; th = rs.uniform(0, 6.283, N); rr = self.Rin * .93 * np.sqrt(rs.uniform(0, 1, N)); self.mx = np.array([G.jar_x(k) for k in range(5)], F32)[grp]
        share = self.count / N; self.share = share
        self.Q = np.stack([self.mx + rr * np.cos(th), G.JAR_Y + rr * np.sin(th), G.BASE + rank * share[grp] * G.FULL], 1).astype(F32)
        self.gs = cw / gw; self.on = np.ones(N, np.uint8); self.geo = np.array([G.CAM_Y, G.CAM_Z, G.F, G.VC, G.JAR_Y, G.TOP, G.NECK_R, G.SHOULDER], F32)
        self.stage(img, asp); self.facts = dict(getattr(self, 'facts', {}), work=key, grains=int(N), shares=dict(zip(self.names, self.pct)))
        self.air, self.ins = np.zeros((H, W, 4), F32), np.zeros((H, W, 4), F32); self.dens = np.zeros((H // 4, W // 4), F32)
        self.motes = np.random.default_rng(5).uniform(0, 1, (46, 5))

    # ---------------------------------------------------------------- the room, the cloth and the picture
    def stage(self, img, asp):
        rd = lambda n: lin(cv2.imread(os.path.join(D, 'plates', n + '.jpg'), cv2.IMREAD_COLOR)) * 2
        self.A = rd(self.w['key']); black, white = rd(self.room + '_black'), rd(self.room + '_white')
        self.ps = self.A.shape[1] / W; self.y0 = 1000                             # the jars' strip starts at this row of the frame
        self.G = black; self.Lt = np.maximum(white - black, 0) / .8
        # light on the cloth, read off the white canvas of the plate, smoothed past its noise
        hi = 1500; iw, ih = (hi, int(hi / asp)) if asp > 1 else (int(hi * asp), hi); self.iw, self.ih = iw, ih
        src = np.float32([[0, 0], [iw, 0], [iw, ih], [0, ih]])
        quad = lambda w, h: np.float32([G.project(sx * w / 2, G.CANVAS_Y + z * h * math.sin(G.LEAN), G.CANVAS_Z + z * h * math.cos(G.LEAN)) for sx, z in ((-1, 1), (1, 1), (1, 0), (-1, 0))])
        inset = np.float32([[4, 4], [-4, 4], [-4, -4], [4, -4]])
        lit = cv2.warpPerspective(self.A, cv2.getPerspectiveTransform(src, (quad(self.cw, self.ch) + inset) * self.ps), (iw, ih), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        lit = cv2.GaussianBlur(lit, (0, 0), 1.5) / .8; self.irr = cv2.resize(lit, self.g.shape[1::-1], interpolation=cv2.INTER_AREA).reshape(-1, 3).astype(F32)
        self.expo = .92 / float(np.percentile(lit.mean(-1), 62))                    # set for the picture, as a photographer would
        pic = lin(cv2.resize(img, (iw, ih), interpolation=cv2.INTER_AREA if img.shape[1] > iw else cv2.INTER_CUBIC))
        lum = cv2.GaussianBlur(pic.mean(-1) ** .45, (0, 0), 1.2); rel = cv2.Sobel(lum, cv2.CV_32F, 1, 0, ksize=3) + .6 * cv2.Sobel(lum, cv2.CV_32F, 0, 1, ksize=3)
        self.pic = pic * lit * np.clip(1 - .22 * rel, .8, 1.25)[..., None]                    # a little relief, lit from the window's side
        rs = np.random.default_rng(3); x, y = np.meshgrid(np.arange(iw, dtype=F32), np.arange(ih, dtype=F32)); pit = 5.2
        def slub(axis): n = rs.standard_normal((ih // 40 + 2, iw // 5 + 2) if axis else (ih // 5 + 2, iw // 40 + 2)).astype(F32); return cv2.resize(n, (iw, ih), interpolation=cv2.INTER_LINEAR)
        s0, s1 = slub(1), slub(0); warp_, weft = np.abs(np.sin(math.pi * (x + s1) / pit)), np.abs(np.sin(math.pi * (y + s0) / pit)); ck = ((x // pit + y // pit) % 2)
        weave = .62 + .30 * np.where(ck > 0, warp_ * (.8 + .2 * weft), weft * (.8 + .2 * warp_)) + .055 * s0 + .055 * s1
        self.linen = LINEN * np.clip(weave, .3, 1.25)[..., None] * 1.14 * lit
        self.src, self.dst = src, quad(self.cw, self.ch); self.roomlight = np.percentile(self.irr, 70, axis=0).astype(F32) * 1.02
        # the powder is lit as the picture is, or yellow would stand in its jar as green: same colour of light, a little less of it
        self.Lt *= (self.roomlight * .90 / np.maximum([np.percentile(self.Lt[..., c][self.Lt[..., c] > .02], 72) for c in range(3)], 1e-3)).astype(F32)
        i = np.nonzero(self.grp == 4)[0]; q = np.percentile(np.stack([(i % self.g.shape[1]) / self.g.shape[1], (i // self.g.shape[1]) / self.g.shape[0]]), (4, 96), axis=1)
        a, b = self.dst[0], self.dst[2]; self.near = (a + (b - a) * q[0], a + (b - a) * q[1])          # where on the wall the last colour is
        # handwriting: the names wait on the jars; each number is written when its colour has poured
        self.clean = {}; self.wrote = [-1] * 5
        for j in range(5):
            u0, v1 = G.project(G.jar_x(j) - G.JAR_R, G.JAR_Y - G.JAR_R, G.LABEL[0]); u1, v0 = G.project(G.jar_x(j) + G.JAR_R, G.JAR_Y - G.JAR_R, G.LABEL[1])
            box = [int(q * self.ps) for q in (u0 - 4, v0 - 8, u1 + 4, v1 + 8)]; px, py = np.meshgrid(np.arange(box[0], box[2]) + .5, np.arange(box[1], box[3]) + .5)
            dx, dz = (px / self.ps - W / 2) / G.F, -(py / self.ps - G.VC) / G.F; jx = G.jar_x(j); oy = G.CAM_Y - G.JAR_Y; R = G.JAR_R + .0006
            a, b, c = 1 + dx * dx, -dx * jx + oy, jx * jx + oy * oy - R * R; q = b * b - a * c; l = (-b - np.sqrt(np.maximum(q, 0))) / a
            th = np.where(q > 0, np.arctan2(dx * l - jx, -(oy + l)), 9); z = G.CAM_Z + dz * l; tw, thh = 520, int(520 * (G.LABEL[1] - G.LABEL[0]) / (2 * G.LABEL[2] * R))
            self.clean[j] = (box, ((th / G.LABEL[2] + 1) / 2 * tw).astype(F32), ((G.LABEL[1] - z) / (G.LABEL[1] - G.LABEL[0]) * thh).astype(F32), tw, thh,
                             self.A[box[1]:box[3], box[0]:box[2]].copy(), self.G[box[1] - int(self.y0 * self.ps):box[3] - int(self.y0 * self.ps), box[0]:box[2]].copy())

    def write(self, j, pct):
        """Jar j's label: its colour, and its share once that is known."""
        if self.wrote[j] == pct: return
        self.wrote[j] = pct; box, mx, my, tw, th, a, g = self.clean[j]; im = Image.new('L', (tw, th), 0); d = ImageDraw.Draw(im); nm = self.names[j].replace('-', '- ').split(' ')
        nm = [self.names[j]] if len(self.names[j]) < 9 else [' '.join(nm[:-1]), nm[-1]] if len(nm) > 1 else nm
        s = min(fit(q, HAND, 112 if len(nm) == 1 else 88, tw - 64).size for q in nm); y = 74 if len(nm) == 1 else 56
        if len(nm) == 1: y = 84
        for q in nm: d.text((tw / 2, y), q, font=font(HAND, s), fill=235, anchor='mm'); y += int(s * .80)
        if pct is not None: t = '%.1f%%' % pct; d.text((tw / 2, th - 88), t, font=fit(t, HAND, 156, tw - 84), fill=250, anchor='mm')
        ink = cv2.GaussianBlur(np.asarray(im).astype(F32) / 255, (0, 0), 1.4); ink = cv2.remap(ink, mx, my, cv2.INTER_LINEAR, borderValue=0)[..., None]
        k = 1 - ink * (1 - np.array([.10, .085, .11], F32)); o = int(self.y0 * self.ps)
        self.A[box[1]:box[3], box[0]:box[2]] = a * k; self.G[box[1] - o:box[3] - o, box[0]:box[2]] = g * k

    # ---------------------------------------------------------------- camera
    def camera(self, t):
        """(centre x, centre y, zoom) over the 1080 x 1920 room."""
        jx = G.project(G.jar_x(4), G.JAR_Y - .06, .09); top = G.project(0, G.CANVAS_Y, G.CANVAS_Z + self.ch)[1]; foot = G.project(0, G.JAR_Y - G.JAR_R, 0)[1]
        s, L = self.start[4] - self.last * .27, self.last; za = min(1.30, 1010 / (self.dst[1][0] - self.dst[0][0])); home = (540, top + 625 / za, za)
        (x0, y0), (x1, y1) = self.near; zn = max(1.12, min(1.9, 820 / (x1 - x0), 560 / (y1 - y0))); near = lambda z: ((x0 + x1) / 2, max((y0 + y1) / 2 + 190 / z, top + 600 / z if zn < 1.35 else 0), z)
        keys = [(0, home), (.25 * self.start[0], (home[0], home[1], za * 1.01)), (self.start[0] + .25 * self.span[0], (540, 900, 1.0)), (s - .25 * self.span[3], (540, 900, 1.03)), (s + .13 * L, near(zn)), (s + .33 * L, near(zn * 1.03)), (s + .66 * L, (jx[0] - 70, foot - 520 / 1.78, 1.78)),
                (self.drop - .02, (jx[0] - 70, foot - 530 / 1.86, 1.86)), (self.drop + .75, (540, 890, 1.03)), (self.drop + 1.6, (540, 890, 1.0)), (self.n / FPS - .3, home), (self.n / FPS + 1, home)]
        for (a, p), (b, q) in zip(keys, keys[1:]):
            if t <= b: u = ease((t - a) / (b - a)); x, y, z = (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u, math.exp(math.log(p[2]) * (1 - u) + math.log(q[2]) * u)); break
        else: x, y, z = home
        hx, hy = W / 2 / z, H / 2 / z; return min(max(x, hx), W - hx), min(max(y, hy), H - hy), z

    def heap(self, k, t, landed):
        """(height of powder in jar k, how heaped it is)."""
        h = landed / self.N * G.FULL; e = self.start[k] + self.span[k]
        run = ease((t - self.start[k] - .3) / .3) * (1 - ease((t - e) / .35)) if t < self.drop else 0.0
        return h, min(h * .45, .0085) * run

    def picture(self, i):
        t = i / FPS; cx, cy, z = self.camera(t); k_ = float(self.kick[min(i, len(self.kick) - 1)])
        if self.drop - .02 < t < self.drop + .5: a = math.exp(-7 * (t - self.drop)) * 7; cx += a * math.sin(t * 71); cy += a * math.cos(t * 83); cx = min(max(cx, W / 2 / z), W - W / 2 / z); cy = min(max(cy, H / 2 / z), H - H / 2 / z)
        ox, oy = W / 2 - cx * z, H / 2 - cy * z; view = np.array([ox + z * W / 2, oy + z * G.VC, z], F32)             # where the camera's axis falls, and its scale
        done = lambda j: t >= self.start[j] + self.span[j] * .93
        for j in range(5): self.write(j, self.pct[j] if done(j) and t < self.n / FPS - .55 else None)
        M = lambda y0: np.float32([[z / self.ps, 0, ox], [0, z / self.ps, oy + z * y0]])
        base = cv2.warpAffine(self.A, M(0), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        glass = cv2.warpAffine(self.G, M(self.y0), (W, H), flags=cv2.INTER_LINEAR); lit = cv2.warpAffine(self.Lt, M(self.y0), (W, H), flags=cv2.INTER_LINEAR)
        landed = np.zeros(5, np.int32)
        self.L.fly(self.N, P(self.P0), P(self.Q), P(self.grp), P(self.mx), P(self.alb), P(self.irr), P(self.roomlight), P(self.t0g), P(self.d0g), P(self.t1g), P(self.d1g),
                   *f(t, .55 / FPS, self.gs), P(view), P(self.geo), P(self.air), P(self.ins), P(self.dens), P(self.on), P(landed)); self.landed = landed
        # the cloth: paint where the grains still are, linen where they are not
        m = cv2.getPerspectiveTransform(self.src, self.dst * z + np.float32([ox, oy])); on = self.on.reshape(self.g.shape[:2]).astype(F32)
        on = cv2.resize(cv2.GaussianBlur(on, (0, 0), .55), (self.iw, self.ih), interpolation=cv2.INTER_CUBIC); on = np.clip((on - .5) * 2.2 + .5, 0, 1)[..., None]
        edge = np.clip(cv2.GaussianBlur(on[..., 0], (0, 0), 3) - on[..., 0], 0, 1)[..., None] * .5                                  # the paint has a thickness: it shades the bare cloth beside it
        cloth = self.pic * on + self.linen * (1 - on) * (1 - edge)
        cov = cv2.warpPerspective(np.ones((self.ih, self.iw), F32), m, (W, H), flags=cv2.INTER_LINEAR)[..., None]
        base = base * (1 - cov) + cv2.warpPerspective(cloth, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        pl = np.zeros((H, W, 4), F32)
        for j in range(5):
            h, cone = self.heap(j, t, landed[j])
            if t > self.drop: cone = 0
            c = self.cols[j]; full = max(self.share[j] * G.FULL, 1e-5)
            self.L.pile(P(pl), P(view), P(self.geo), *f(G.jar_x(j), self.Rin, G.BASE, h, full, cone, .5 if self.share[j] < .034 else 0), P(c), len(c), *f(self.gs * 1.05), 17 * j + 3)
        den = self.dens; b1 = cv2.GaussianBlur(den, (0, 0), 5); b2 = cv2.GaussianBlur(den, (0, 0), 3)
        sh = np.exp(-1.35 * cv2.warpAffine(b1, np.float32([[1, 0, 9 * z], [0, 1, 11 * z]]), (W // 4, H // 4))); th = .62 + .62 * np.exp(-.85 * cv2.warpAffine(b2, np.float32([[1, 0, 5], [0, 1, 6]]), (W // 4, H // 4)))
        up = lambda a: np.ascontiguousarray(cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR))
        out = np.zeros((H, W, 3), np.uint8); sh, th = up(sh.astype(F32)), up(th.astype(F32)); self.dust(base, t, z, ox, oy)
        self.L.mix(P(base), P(glass), P(lit), P(pl), P(self.ins), P(self.air), P(sh), P(th), *f(self.expo, .42), i % 97, P(out))
        return self.words(out, t)

    def dust(self, base, t, z, ox, oy):
        """Motes in the window light."""
        for a, b, c, d, e in self.motes:
            x = (a * 1.2 - .1 + .03 * math.sin(t * .5 + 9 * b) + .012 * t * (c - .3)) % 1.15; y = (b + .02 * math.cos(t * .4 + 7 * c) - .008 * t) % 1.0
            px, py = int(ox + z * x * W), int(oy + z * y * 1500); r = 2 + int(5 * d ** 3 * z)
            if 12 < px < W - 12 and 12 < py < H - 12:
                p = base[py - 10:py + 11, px - 10:px + 11]; yy, xx = np.mgrid[-10:11, -10:11]; g = np.clip(r + .5 - np.hypot(xx, yy), 0, 1)[..., None] * (.05 + .10 * e) / (1 + .25 * r) * (.6 + .4 * math.sin(t * 1.3 + 20 * e)); p += (g * self.roomlight).astype(F32)

    # ---------------------------------------------------------------- words
    def words(self, img, t):
        w = self.w; items = []; s4 = self.start[4] - self.last * .27; T = self.n / FPS
        back = self.drop + 1.15
        if t < self.start[0] + .10 * self.span[0] or t >= T - 9 / FPS: big, small = w['title'], 'what is it made of?'; u = 1.0
        elif t >= back: big, small, u = w['title'], '%s, %s' % (w['artist'], w['date']), ease((t - back) / .2)
        elif t >= self.drop: return self.foot(img, t)
        elif t >= s4:
            hold = self.start[4]
            if t < hold + .25 * self.span[4]: big, small, u = w['left'], '', ease((t - s4) / .2)
            else: big, small, u = '%.1f%%' % (self.pct[4] * min(1, self.landed[4] / self.count[4])), w['say'], ease((t - hold - .25 * self.span[4]) / .15)
        else:
            k = max(j for j in range(4) if t >= self.start[j]); big = '%.1f%%' % (self.pct[k] * self.landed[k] / self.count[k]); small = self.names[k]; u = 1.0
            if self.landed[k] < 1: big, small = self.names[k], ''
        if big == '0.0%': big, small = small, ''
        im = Image.fromarray(img); lay = Image.new('L', (W, 460), 0); d = ImageDraw.Draw(lay); num = big.endswith('%')
        fb = fit(big, HEAD, 128 if num else 84, 920); fs = fit(small or ' ', HEAD, 54, 900)
        for ff in (fb, fs):
            try: ff.set_variation_by_axes([72, 650, 0, 0][:len(ff.get_variation_axes())])
            except Exception: pass
        y = 205 if small else 250
        if num: d.text((W / 2, 192), small, font=fs, fill=255, anchor='mm'); d.text((W / 2, 280), big, font=fb, fill=255, anchor='mm')
        else:
            d.text((W / 2, y - (0 if small else 0)), big, font=fb, fill=255, anchor='mm')
            if small: d.text((W / 2, 282), small, font=fs, fill=255, anchor='mm')
        a = np.asarray(lay).astype(F32) / 255 * u; o = np.asarray(im).astype(F32); sh = np.clip(cv2.GaussianBlur(a, (0, 0), 14) * 1.5 + .9 * cv2.GaussianBlur(a, (0, 0), 3), 0, 1)[..., None]
        o[:460] = o[:460] * (1 - .62 * sh); o[:460] = o[:460] * (1 - a[..., None]) + np.array([255, 250, 238], F32) * a[..., None]
        return self.foot(np.clip(o, 0, 255).astype(np.uint8), t)

    def foot(self, img, t):
        im = Image.fromarray(img); d = ImageDraw.Draw(im); y = 1622
        if self.start[0] <= t < self.n / FPS - 9 / FPS: d.text((W / 2, y + 36), "share of this scan's pixels", font=font('Figtree.ttf', 27), fill=(232, 224, 210), anchor='mm', stroke_width=2, stroke_fill=(20, 14, 10))
        d.text((W / 2, y), self.credit, font=fit(self.credit, 'DejaVuSansMono-Bold.ttf', 25, 780), fill=(232, 224, 210), anchor='mm', stroke_width=2, stroke_fill=(20, 14, 10)); return np.asarray(im)


if __name__ == '__main__': main(Video, (30.0, 56.0))
