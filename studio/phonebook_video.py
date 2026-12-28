#!/usr/bin/env python3
"""THE PHONE BOOK (@algorithm.races, style `phonebook`): four copies of one thick paper phone book, the same three names, four ways to look them up.

    python studio/phonebook_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/phonebook_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

Every look is one opening of the book and takes everybody the same time (`Search` in phonebook.py really runs each method on the same
46,080 lines). One look is one move on screen: a leaf turned, a wad of leaves turned, or half the book torn off and thrown down. All
names are invented, all numbers are 555-01xx. The winner's last look ends on the biggest lift of the song in the window.
How often each method would win is not shown: on average guessing needs 5 looks, tearing 7 (phonebook.averages()); this is a close race
picked from the ones they really run, and the caption can say so.

The books are real 3D (moderngl, Mesa in software: gl.py): a leaf is a curve as long as the page (its angle to the table along its length), a stack
is leaves fanned from the spine, the printed page is set from the book itself. Sun with a shadow map, sky, dark in the gutter.
Knobs: winner (half | guess), palette, desk."""
import collections
import phonebook as P
import gl
from realrace import *

NAMES = {'page': 'PAGE BY PAGE', 'half': 'TEAR IT IN HALF', 'guess': 'GUESS BY LETTER', 'random': 'RANDOM PAGE'}
DESKS = {'felt': .62, 'deep': .46}                          # the table under each book is in its method's colour, this strong
TABS = 13                                                  # A-B, C-D, ...: the tabs that stick out of the pages
TAB = [(236, 64, 60), (250, 140, 40), (252, 204, 44), (120, 196, 66), (30, 170, 130), (40, 170, 220), (54, 104, 226), (128, 84, 220), (214, 74, 180)]
PW, PH, THICK = 6.3, 12.4, 3.9                             # a page and the whole book, in inches
N = P.SPREADS; SEG, LAY = 20, 6
TW, TH, SS = 476, 462, 1.35                                # a tile, and how much bigger it is drawn
S_ = np.linspace(0, 1, SEG + 1) ** 1.35                    # along the page: closer together by the spine
CARD = (250, 204, 40)

VS = """#version 330
in vec3 p; in vec3 n; in vec4 q; uniform mat4 VP; uniform mat4 M; uniform mat4 SM; out vec3 wp, wn; out vec4 uq; out vec3 sp;
void main(){ vec4 w = M * vec4(p,1.); wp = w.xyz; wn = mat3(M) * n; uq = q; vec4 s = SM * w; sp = s.xyz * .5 + .5; gl_Position = VP * w; }"""
FS = """#version 330
in vec3 wp, wn; in vec4 uq; in vec3 sp; out vec4 o; uniform sampler2D tex; uniform sampler2DShadow sh; uniform sampler2D noi; uniform sampler2D tabs;
uniform vec3 eye, sun; uniform int mat; uniform float torn, dim, gut, shadow; uniform vec3 tint;
float nz(vec2 u){ return texture(noi, u).r; }
void main(){
  float s = uq.x, y = uq.y, leaf = uq.z;                    // along the page 0..1, up the page 0..1, which leaf of the book
  if (torn > .5 && mat < 4) {                             // the spine edge, ripped: every layer its own line
    float e = .012 + .055 * pow(nz(vec2(y * 1.7 + leaf * .37, leaf * .113)), 1.5) + .02 * nz(vec2(y * 9., leaf * .7));
    if (s < e) discard;
  }
  vec3 N = normalize(wn); vec3 V = normalize(eye - wp); if (dot(N, V) < 0.) N = -N;
  vec3 c; float spec = 0.;
  if (mat == 0) { c = texture(tex, vec2(uq.w > .5 ? 1. - s : s, 1. - y)).rgb; float fib = nz(vec2(s * 2.3, y * 3.1)) - .5; c *= 1. + .05 * fib;
     if (torn > .5) { float e = .03 + .07 * nz(vec2(y * 1.7 + leaf * .37, leaf * .113)); c = mix(vec3(.97,.96,.93), c, smoothstep(e, e + .03, s)); } }
  else if (mat == 1) { float a = nz(vec2(leaf * .173, .3)), b = nz(vec2(leaf * .041, .7 + s * .02)); c = vec3(.90,.875,.80) * (.60 + .34 * a + .22 * b); }
  else if (mat == 2) { float a = nz(vec2(leaf * .173, .3)); c = vec3(.92,.89,.82) * (.68 + .34 * a); float t = texture(tabs, vec2((leaf + .5) / 256., 1. - y)).r; c = mix(c, vec3(.07,.07,.09), t); }
  else if (mat == 5) { c = texture(tex, vec2(s, 1. - y)).rgb; spec = .3; }
  else if (mat == 3) { c = tint; if (gut > 1.5) c = texture(tex, vec2(s, 1. - y)).rgb; spec = .25; }
  else { c = tint * (.35 + 1.3 * texture(tex, wp.xy / 26. + .5).r); spec = .10; }
  float vis = 0.; for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) vis += texture(sh, vec3(sp.xy + vec2(i, j) * 1.3 / 1024., sp.z - .0022)); vis /= 9.;
  float ndl = max(dot(N, sun), 0.); float up = .5 + .5 * N.z;
  vec3 sky = mix(vec3(.46,.42,.40), vec3(.68,.72,.80), up);
  float ao = 1.; if (mat < 3 && gut > .5) ao = mix(.42, 1., smoothstep(0., .16, s));
  if (mat == 4) ao = 1.;
  vec3 H = normalize(sun + V); float sp2 = spec * pow(max(dot(N, H), 0.), 40.) * vis;
  vec3 L = c * (sky * .56 * ao + vec3(1.12,1.04,.90) * ndl * vis * mix(ao, 1., .5)) + sp2;
  if (mat == 0) L += c * .06 * (1. - ndl) * vis;           // a little light through the paper
  L = L * L * (3. - 2. * min(L, 1.)) * .22 + L * .80;
  o = vec4(clamp(L, 0., 1.) * dim, 1.);
}"""
VS0 = "#version 330\nin vec3 p; in vec3 n; in vec4 q; uniform mat4 M; uniform mat4 SM; out vec4 uq; void main(){ uq = q; gl_Position = SM * M * vec4(p,1.); }"
FS0 = "#version 330\nin vec4 uq; uniform float torn; void main(){ if (torn > .5 && uq.x < .03) discard; }"


def look_at(eye, at, up=(0, 0, 1)):
    f = np.float64(at) - eye; f /= np.linalg.norm(f); r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f); m = np.eye(4); m[0, :3], m[1, :3], m[2, :3] = r, u, -f; m[:3, 3] = -m[:3, :3] @ np.float64(eye); return m


def persp(fov, asp, n, f): t = 1 / math.tan(math.radians(fov) / 2); m = np.zeros((4, 4)); m[0, 0], m[1, 1], m[2, 2], m[2, 3], m[3, 2] = t / asp, t, (f + n) / (n - f), 2 * f * n / (n - f), -1; return m
def ortho(l, r, b, t, n, f): m = np.eye(4); m[0, 0], m[1, 1], m[2, 2] = 2 / (r - l), 2 / (t - b), -2 / (f - n); m[:3, 3] = -(r + l) / (r - l), -(t + b) / (t - b), -(f + n) / (f - n); return m
def move(x, y, z): m = np.eye(4); m[:3, 3] = x, y, z; return m
def turnz(a): c, s = math.cos(a), math.sin(a); m = np.eye(4); m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c; return m
def turny(a): c, s = math.cos(a), math.sin(a); m = np.eye(4); m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c; return m
def turnx(a): c, s = math.cos(a), math.sin(a); m = np.eye(4); m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c; return m
def smooth(u): u = np.clip(u, 0, 1); return u * u * u * (u * (6 * u - 15) + 10)


SUN = np.float64((-.50, -.36, .80)); SUN /= np.linalg.norm(SUN)
LAM = .115                                                 # how far from the spine a leaf has come up to its place in the stack
_g = np.exp(-(S_ / LAM) ** 2)


def _amp():
    """The angle a leaf leaves the spine at, for the height it has to reach."""
    A = np.linspace(0, 1.45, 60); mid = lambda v: (v[1:] + v[:-1]) / 2; h = [float((np.sin(mid(a * _g)) * np.diff(S_)).sum() * PW) for a in A]; return A, np.array(h)
_A, _Ht = _amp()


def rest(h, left):
    """Angle along a leaf that lies h above the table, to the right of the spine or to the left."""
    a = np.interp(h, _Ht, _A) * _g; return math.pi - a if left else a


def curve(phi, x0=0.0, z0=0.0):
    m = (phi[..., 1:] + phi[..., :-1]) / 2; d = np.diff(S_) * PW; x = np.concatenate([np.zeros(phi.shape[:-1] + (1,)), np.cumsum(np.cos(m) * d, -1)], -1) + x0; z = np.concatenate([np.zeros(phi.shape[:-1] + (1,)), np.cumsum(np.sin(m) * d, -1)], -1) + z0; return x, z


def th(leaves): return THICK * leaves / N


class Block:
    """Some leaves of the book as triangles: leaves f0..f1 (counted from the front), and the curve each takes."""
    def __init__(self, phi, z0, f0, f1, torn=False):
        """phi: (LAY, SEG + 1), the lowest layer first; z0: where each layer starts."""
        self.f = np.linspace(f0, f1, LAY); x, z = curve(phi, 0, np.asarray(z0)[:, None]); self.x, self.z, self.phi, self.torn = x, z, phi, torn

    def sheet(self, k, back):
        """Layer k as a surface: the page on top of the stack (or, back=1, the one it shows when it is turned over)."""
        x, z, a = self.x[k], self.z[k], self.phi[k]; n = SEG + 1; o = np.zeros((2 * n, 10), np.float32)
        for r, y in enumerate((0.0, 1.0)): o[r * n:(r + 1) * n] = np.stack([x, np.full(n, y * PH), z, -np.sin(a), np.zeros(n), np.cos(a), S_, np.full(n, y), np.full(n, self.f[k]), np.full(n, float(back))], 1)
        i = np.arange(SEG); return o, np.stack([i, i + 1, i + n, i + 1, i + n + 1, i + n], 1)

    def front(self, y=0.0):
        """The edges of the leaves, as seen from the reader's side."""
        n = SEG + 1; o = np.zeros((LAY, n, 10), np.float32); o[..., 0], o[..., 1], o[..., 2], o[..., 4], o[..., 6], o[..., 7], o[..., 8] = self.x, y * PH, self.z, 1 if y else -1, S_, y, self.f[:, None]
        i = (np.arange(SEG)[None] + np.arange(LAY - 1)[:, None] * n).ravel(); return o.reshape(-1, 10), np.stack([i, i + 1, i + n, i + 1, i + n + 1, i + n], 1)

    def fore(self, end=-1):
        o = np.zeros((LAY, 2, 10), np.float32); dx, dz = np.gradient(self.x[:, end]), np.gradient(self.z[:, end]); L = np.hypot(dx, dz) + 1e-9; s = 1 if end else -1
        o[..., 0], o[..., 1], o[..., 2], o[..., 3], o[..., 5], o[..., 6], o[..., 7], o[..., 8] = self.x[:, end, None], np.array([0, PH]), self.z[:, end, None], (dz / L)[:, None] * s, (-dx / L)[:, None] * s, S_[end], np.array([0, 1.0]), self.f[:, None]
        i = np.arange(LAY - 1) * 2; return o.reshape(-1, 10), np.stack([i, i + 1, i + 2, i + 1, i + 3, i + 2], 1)


def stack(a, b, left, base=0.0, torn=False, flat=0.0):
    """Leaves at rest on one side: heights a..b above the table, in leaves; the lowest layer first. flat=1: a slab, no fan."""
    h = np.linspace(th(a), th(b), LAY) + base; return np.stack([rest(v * (1 - flat), left) for v in h]), h * flat


class GL:
    """The scene in software OpenGL: one shadow map, one multisampled picture."""
    def __init__(self):
        import moderngl as m
        self.m = m; c = self.c = gl.context(); self.pr = c.program(vertex_shader=VS, fragment_shader=FS); self.p0 = c.program(vertex_shader=VS0, fragment_shader=FS0); self.w, self.h = int(TW * SS), int(TH * SS)
        self.ms = c.framebuffer([c.renderbuffer((self.w, self.h), 4, samples=4)], c.depth_renderbuffer((self.w, self.h), samples=4)); self.out = c.framebuffer([c.renderbuffer((self.w, self.h), 4)])
        self.dt = c.depth_texture((1024, 1024)); self.dt.compare_func = '<='; self.dt.filter = (m.LINEAR, m.LINEAR); self.sf = c.framebuffer(depth_attachment=self.dt)
        self.vb, self.ib = c.buffer(reserve=1 << 20, dynamic=True), c.buffer(reserve=1 << 19, dynamic=True); fmt = [(self.vb, '3f 3f 4f', 'p', 'n', 'q')]
        self.va = c.vertex_array(self.pr, fmt, self.ib, skip_errors=True); self.v0 = c.vertex_array(self.p0, fmt, self.ib, skip_errors=True)
        rng = np.random.default_rng(5); g = np.clip(.5 + .24 * cv2.GaussianBlur(rng.standard_normal((256, 256)).astype(np.float32), (0, 0), .7) * 1.9, 0, 1); self.noi = self.tex((g * 255).astype(np.uint8)[..., None])

    def tex(self, im, repeat=True):
        t = self.c.texture((im.shape[1], im.shape[0]), im.shape[2], np.ascontiguousarray(im).tobytes(), alignment=1); t.build_mipmaps(); t.filter = (self.m.LINEAR_MIPMAP_LINEAR, self.m.LINEAR); t.anisotropy = 8.0; t.repeat_x = t.repeat_y = repeat; return t

    def set(self, pr, **kw):
        for k, v in kw.items():
            if k in pr: pr[k].value = v

    def draw(self, items, eye, at, fov, dim=1.0):
        """items: (vertices, triangles, material, texture, M, torn, gut, tint)."""
        m = self.m; c = self.c; V = []; I = []; off = 0; rec = []; ni = 0
        for v, t, *r in items: V.append(v); I.append((t + off).astype(np.int32).ravel()); rec.append((ni, t.size, r)); off += len(v); ni += t.size
        self.vb.orphan(); self.vb.write(np.concatenate(V).astype(np.float32).tobytes()); self.ib.orphan(); self.ib.write(np.concatenate(I).tobytes())
        SM = ortho(-15, 15, -15, 15, 5, 70) @ look_at(np.float64((0, 2, 0)) + SUN * 38, (0, 2, 0), (0, 1, 0)); f4 = lambda M: tuple(np.float32(M).T.ravel().tolist())
        c.enable(m.DEPTH_TEST); c.disable(m.CULL_FACE); self.sf.use(); self.sf.clear(depth=1.0); self.set(self.p0, SM=f4(SM))
        for a, n, (mat, tx, M, torn, gut, tint) in rec:
            if mat != 4: self.set(self.p0, M=f4(M), torn=float(torn)); self.v0.render(m.TRIANGLES, vertices=n, first=a)
        self.ms.use(); self.ms.clear(0, 0, 0, 1, depth=1.0); self.dt.use(1); self.noi.use(2); self.tabs.use(3)
        self.set(self.pr, tex=0, sh=1, noi=2, tabs=3, VP=f4(persp(fov, self.w / self.h, 5, 120) @ look_at(eye, at)), SM=f4(SM), eye=tuple(map(float, eye)), sun=tuple(SUN), dim=float(dim))
        for a, n, (mat, tx, M, torn, gut, tint) in rec:
            (tx or self.noi).use(0); self.set(self.pr, M=f4(M), mat=mat, torn=float(torn), gut=float(gut), tint=tuple(v / 255 for v in tint)); self.va.render(m.TRIANGLES, vertices=n, first=a)
        c.copy_framebuffer(self.out, self.ms); a = np.frombuffer(self.out.read(components=3, alignment=1), np.uint8).reshape(self.h, self.w, 3)[::-1]
        return cv2.resize(a, (TW, TH), interpolation=cv2.INTER_AREA)


Half = collections.namedtuple('Half', 'left f0 f1 page tick at rot')

EYE, AT, FOV = np.float64((0, -18.0, 24.5)), np.float64((0, 4.8, 0)), 25.2


class Video(Race):
    STYLE, SECS, AFTER = 'phonebook', (15.4, 19.5), 3.2
    SOURCES = ('phonebook', 'phonebook_video')

    def plan(self, r):
        self.pal = PALS[K.pick('palette', sorted(PALS), r)]; self.desk = K.pick('table', sorted(DESKS), r); win = K.pick('winner', ['half', 'guess'], r); self.finish()
        self.B, self.want = None, None; self.B, self.want = P.race(self.seed, win); plans = ['page', 'half', 'guess', 'random']; r.shuffle(plans)
        if plans.index('half') > 1: k = plans.index('half'); j = r.randrange(2); plans[k], plans[j] = plans[j], plans[k]          # the one that tears is in the top row
        self.plans = plans; self.S = [P.Search(p, self.B, self.want, self.seed) for p in plans]; self.win = plans.index(win); self.total = len(self.S[self.win].looks); self.D = self.land / self.total
        o = 'guess' if win == 'half' else 'half'; self.second = plans.index(o); self.gap = len(self.S[self.second].looks) - self.total
        self.facts = dict(winner=win, looks={p: len(s.looks) for p, s in zip(plans, self.S)}, names=[t[0] for t in self.want], found_after={p: [s.done(j) for j in range(3) if any(q[0] == j and q[3] for q in s.looks)] for p, s in zip(plans, self.S)}, seconds_a_look=round(self.D / FPS, 2))
        self.g = GL(); self.pages = {}; rng = random.Random(self.seed + 3); self.halves(rng); self.surfaces(); self.at = [(48, 372), (556, 372), (48, 922), (556, 922)]; self.scr = [(rng.uniform(-1, 1), rng.uniform(0, 1), rng.uniform(2, 9), rng.uniform(0, 6.3), rng.uniform(.12, .5), rng.uniform(-1, 1)) for _ in range(80)]

    # ---- what is printed
    def spread_heads(self, s): b = s * 2 * P.PER; return self.B[b:b + P.PER], self.B[b + P.PER:b + 2 * P.PER]

    def page(self, s, right):
        """One printed page as a texture: the guide word large, three columns of names, the letter on its thumb tab."""
        k = (s, right)
        if k in self.pages: self.pages[k] = self.pages.pop(k); return self.pages[k]
        for old in [q for q in self.pages if q != 'blank'][:-60]: self.pages.pop(old).release()      # the oldest pages go, so a long race does not fill the memory
        w, h = 616, 1000; im = Image.new('RGB', (w, h), (252, 243, 212)); d = ImageDraw.Draw(im); L = self.spread_heads(s)[right]; f = font('BarlowCondensed-Medium.ttf', 27); ink = (40, 38, 46)
        g = L[-1][0] if right else L[0][0]; d.text((w - 26 if right else 26, 52), g.upper(), font=fit(g.upper(), 'BarlowCondensed-Bold.ttf', 92, 470), fill=(20, 20, 26), anchor='rm' if right else 'lm'); no = s * 2 + 1 + right; d.text((24 if right else w - 24, 52), str(no), font=font('BarlowCondensed-Bold.ttf', 46), fill=(96, 90, 86), anchor='lm' if right else 'rm')
        d.line((22, 98, w - 22, 98), fill=ink, width=5); cw = 184
        for q, (a, b, num) in enumerate(L):
            c, r_ = divmod(q, P.ROWS); x, y = 24 + c * (cw + 10), 108 + r_ * 29; d.text((x, y), '%s %s' % (a, b[0]), font=f, fill=ink); d.text((x + cw, y), num[-4:], font=f, fill=ink, anchor='ra')
        for c in (1, 2): d.line((24 + c * (cw + 10) - 6, 106, 24 + c * (cw + 10) - 6, h - 20), fill=(176, 166, 146), width=2)
        T = self.pages[k] = self.g.tex(np.asarray(im)); return T

    def where(self, j):
        """The line name j is on: (spread, right page, column, row)."""
        i = self.B.index(self.want[j]); s, q = divmod(i, 2 * P.PER); return s, q // P.PER, (q % P.PER) // P.ROWS, (q % P.PER) % P.ROWS

    def marked(self, j, col):
        """The page with the name on it, the line under a highlighter and ringed."""
        k = ('m', j, col); self.pages.update({k: self.pages.pop(k)} if k in self.pages else {})
        if k not in self.pages:
            s, right, c, r_ = self.where(j); self.page(s, right); im = Image.fromarray(np.frombuffer(self.pages[s, right].read(alignment=1), np.uint8).reshape(1000, 616, 3).copy()); d = ImageDraw.Draw(im); y = min(max(108 + r_ * 29 + 14, 250), 800); t = self.want[j]
            d.rectangle((16, y - 66, 600, y + 66), fill=(255, 236, 40)); d.text((308, y), t[0].upper(), font=fit(t[0].upper(), 'BarlowCondensed-Bold.ttf', 124, 450), fill=(16, 16, 22), anchor='mm'); d.ellipse((14, y - 104, 602, y + 104), outline=(232, 24, 40), width=17); self.pages[k] = self.g.tex(np.asarray(im))
        return self.pages[k]

    def surfaces(self):
        self.g.tabs = self.g.tex(np.zeros((8, 8, 1), np.uint8)); h = 1024; yy, xx = np.mgrid[0:h, 0:h].astype(np.float32); rs = np.random.default_rng(8)
        st = cv2.resize(cv2.GaussianBlur(rs.standard_normal((h, 40)).astype(np.float32), (0, 0), 1.1), (h, h), interpolation=cv2.INTER_CUBIC); st /= st.std(); g_ = .5 * (1 + .07 * st + .03 * noise(h, h, 1.5, 4)); self.wood = self.g.tex(np.clip(g_ * 255, 0, 255).astype(np.uint8)[..., None])
        first = [ord(self.B[l * 2 * P.PER][0][0].lower()) - 97 for l in range(N)]; self.tabat = [next((l for l in range(N) if first[l] // 2 >= g), N - 1) for g in range(TABS)]          # the leaf each tab is glued to
        im = Image.new('RGB', (128, 128 * TABS)); d = ImageDraw.Draw(im)
        for g in range(TABS): d.rectangle((0, g * 128, 128, g * 128 + 128), fill=TAB[g % len(TAB)]); d.text((64, g * 128 + 62), chr(65 + 2 * g) + chr(66 + 2 * g), font=font('BarlowCondensed-Bold.ttf', 92), fill=(255, 255, 255) if g % 9 != 2 else (30, 26, 20), anchor='mm')
        self.atlas = self.g.tex(np.asarray(im), False)
        im = Image.new('RGB', (616, 800), CARD); d = ImageDraw.Draw(im); d.rectangle((0, 0, 616, 800), fill=CARD); d.rectangle((40, 40, 576, 760), outline=(24, 22, 20), width=8)
        d.text((308, 190), 'PHONE', font=font('Anton-Regular.ttf', 178), fill=(24, 22, 20), anchor='mm'); d.text((308, 390), 'BOOK', font=font('Anton-Regular.ttf', 206), fill=(24, 22, 20), anchor='mm'); d.rectangle((40, 520, 576, 640), fill=(24, 22, 20)); d.text((308, 580), 'A – Z', font=font('Anton-Regular.ttf', 92), fill=CARD, anchor='mm'); d.text((308, 700), '512 PAGES', font=font('Anton-Regular.ttf', 54), fill=(24, 22, 20), anchor='mm'); self.cover = self.g.tex(np.asarray(im))

    # ---- what the books do
    def halves(self, rng):
        """Every half that is torn off: which leaves, when, and where it lands."""
        self.torn = []; self.state = []
        for j, S in enumerate(self.S):
            lo, hi = 0, N; out = []; st = []                                       # leaves lo..hi are still in the book; it is open before leaf s + .5: left lo..m, right m..hi
            for i, (k, m, left, hit, goal) in enumerate(S.looks[:self.total + 1]):
                new = i == 0 or S.looks[i - 1][3]
                if self.plans[j] == 'half':
                    if new: lo, hi = 0, N
                    else:
                        pm = S.looks[i - 1][1]; R = goal < pm                      # the right half goes
                        f0, f1 = (pm + .5, hi) if R else (lo, pm + .5)
                        if f1 - f0 > .4: out.append(Half(not R, f0, f1, pm, i, (rng.uniform(-6.5, 2.5), rng.uniform(-8.5, -6.0)), rng.uniform(-.75, .75)))
                        if R: hi = pm + .5
                        else: lo = pm + .5
                st.append((lo, hi, new))
            self.torn.append(out); self.state.append(st)

    def book(self, it, a, m, b, M, left_tx, right_tx, torn, cover=True):
        """The open book: leaves a..m on the left, m..b on the right."""
        for lft, f0, f1, tx in ((True, a, m, left_tx), (False, m, b, right_tx)):
            if f1 - f0 < .05: continue
            n = f1 - f0; self.solid(it, Block(*stack(0, n, lft), *((f1, f0)[::-1] if lft else (f1, f0)), torn), M, tx, 1 if lft else 0, torn, min(1.0, n / 20) > .1, cover and not torn, lft)

    def solid(self, it, B, M, top, back, torn, gut, card=False, lft=False, under=None, title=False):
        if card:                                                                 # the cover under the stack, a little bigger than the pages
            v, t = B.sheet(0, 0); v = v.copy(); v[:, 0] *= 1.035; v[:, 1] = (v[:, 1] - PH / 2) * 1.03 + PH / 2; v[:, 2] += .015; it.append((v, t, 3, None, M, 0, 0, CARD))
        self.tabs(it, B, M, lft)
        for y in (0.0, 1.0): it.append((*B.front(y), 1, None, M, torn, gut, CARD))
        it.append((*B.fore(), 2, None, M, 0, 0, CARD))
        if torn: it.append((*B.fore(3), 1, None, M, 0, 0, CARD)); [it.append((*B.sheet(k, back), 0, self.blank(), M, 1, gut, CARD)) for k in range(1, LAY - 1, 2)]
        up = -.02 if lft else .02; f, t = B.sheet(0, 1 - back); f = f.copy(); f[:, :3] -= up * f[:, 3:6]; it.append((f, t, 0, under or self.blank(), M, torn, gut, CARD))
        if title: v, t = B.sheet(LAY - 1, 0); v = v.copy(); v[:, 0] *= 1.03; v[:, 1] = (v[:, 1] - PH / 2) * 1.03 + PH / 2; v[:, 2] += .03; it.append((v, t, 3, self.cover, M, 0, 2, CARD))
        f, t = B.sheet(LAY - 1, back); f = f.copy(); f[:, :3] += up * f[:, 3:6]; it.append((f, t, 0, top, M, torn, gut, CARD))

    def blank(self):
        if 'blank' not in self.pages: self.pages['blank'] = self.g.tex(np.full((8, 8, 3), (238, 232, 214), np.uint8))
        return self.pages['blank']

    def tabs(self, it, B, M, lft):
        """The coloured tabs on the leaves of this block, sticking out where the leaf ends, wherever the leaf is right now."""
        lo, hi = min(B.f[0], B.f[-1]), max(B.f[0], B.f[-1]); v = []; t = []
        for g, l in enumerate(self.tabat):
            if not lo - .3 <= l < hi + .2: continue
            k = float(np.interp(l, *((B.f, np.arange(LAY)) if B.f[-1] >= B.f[0] else (B.f[::-1], np.arange(LAY)[::-1])))); i = int(min(k, LAY - 2)); f = k - i; x, z, a = [float(q[i, -1] * (1 - f) + q[i + 1, -1] * f) for q in (B.x, B.z, B.phi)]; h = PH / TABS; y1 = PH - g * h - .05; y0 = y1 - h + .10
            nx, nz = -math.sin(a), math.cos(a); up = .03 if nz > 0 else -.03; b = len(v)
            for u, y in ((0, y0), (1, y0), (1, y1), (0, y1)): r = (-.12 + .92 * u); v.append((x + r * math.cos(a) + nx * up, y + (.10 if u and y == y0 else -.10 if u else 0), z + r * math.sin(a) + nz * up, nx, 0, nz, (1 - u) if nz < 0 else u, 1 - (g + (1 - (y == y1))) / TABS, 0, 0))
            t += [[b, b + 1, b + 2], [b, b + 2, b + 3]]
        if v: it.append((np.float32(v), np.int32(t), 5, self.atlas, M, 0, 0, CARD))

    def swing(self, it, k, rest_from, rest_to, from_left, u, f0, f1, M, top0, top1, torn, title=False, card=False, parts=1, spread=.5, lag=None):
        """k leaves going over from one side to the other, in `parts` wads one after another (a riffle). top0: the page you see on them before, top1: after.
        rest_*: leaves already lying there. f0..f1: which leaves, the lowest first."""
        parts = max(1, min(parts, int(k / 3))); lag = lag if lag is not None else .34 if k > 1.5 else .42
        for q in range(parts):                                                     # the wad on top goes first
            a, b = q / parts, (q + 1) / parts; uq = float(np.clip(u * (1 + spread * (parts > 1)) - spread * (q / max(1, parts - 1)) * (parts > 1), 0, 1)); g1, g0 = f1 + (f0 - f1) * a, f1 + (f0 - f1) * b
            up0, _ = stack(rest_from + k * (1 - b), rest_from + k * (1 - a), from_left); up1, _ = stack(rest_to + k * a, rest_to + k * b, not from_left); up1 = up1[::-1]; lift = np.linspace(0, .10, LAY)[:, None] * min(1, k / 12)
            e = smooth(uq * (1 + lag) - lag * S_[None] ** 1.3 + lift * 4 * uq * (1 - uq)); B = Block(up0 + (up1 - up0) * e, np.zeros(LAY), g0, g1, torn)
            pg = lambda leaf, r_: self.page(int(min(N - 1, max(0, leaf))), r_); self.solid(it, B, M, top0 if q == 0 else pg(g1, 0 if from_left else 1), 1 if from_left else 0, torn, True, card and q == 0, from_left, top1 if q == parts - 1 else pg(g0, 1 if from_left else 0), title and q == 0)

    def orb(self, it, at, size, col, M=np.eye(4)):
        """A smooth ball, for the thumb."""
        if not hasattr(self, '_orb'):
            u, v = np.meshgrid(np.linspace(0, 2 * math.pi, 17), np.linspace(-math.pi / 2, math.pi / 2, 10)); n = np.stack([np.cos(v) * np.cos(u), np.cos(v) * np.sin(u), np.sin(v)], -1).reshape(-1, 3); i = (np.arange(16)[None] + 17 * np.arange(9)[:, None]).ravel(); self._orb = n, np.stack([i, i + 1, i + 17, i + 1, i + 18, i + 17], 1)
        n, t = self._orb; o = np.zeros((len(n), 10), np.float32); o[:, :3] = n * size + np.float64(at); m = n / np.float64(size); o[:, 3:6] = m / np.linalg.norm(m, axis=1, keepdims=True); it.append((o, t, 3, None, M, 0, 0, col))

    def thumb(self, it, s, y, z, out):
        """A thumb at the tabs, from the side s; out: how far away it is."""
        x = s * (PW - .35 + out * 6); c = (244, 186, 146); self.orb(it, (x + s * .9, y, z + .75), (1.35, .68, .55), c); self.orb(it, (x + s * 2.7, y - .2, z + 1.1), (1.8, .78, .70), c); self.orb(it, (x + s * 4.8, y - .7, z + 1.4), (1.8, 1.1, 1.0), c); self.orb(it, (x + s * .35, y, z + 1.14), (.52, .40, .20), (255, 226, 212))

    def still(self, it, j, k, found):
        """The book as look k leaves it."""
        jn, m, left, hit, goal = self.S[j].looks[k]; lo, hi, new = self.state[j][k]; c = m + .5; T_ = lambda r_: self.marked(jn, self.pal[j]) if found and hit and self.where(jn)[:2] == (m, r_) else self.page(m, r_); half = self.plans[j] == 'half'; torn = half and hi - lo < N - .1; self.book(it, lo if half else 0, c, hi if half else N, np.eye(4), T_(0), T_(1), torn)

    HOLD = .26

    def tile(self, j, i):
        """Frame i of method j's table. Every look takes the same time; how the pages get there is each method's own."""
        S = self.S[j]; pl = self.plans[j]; T = min(i, self.land) / self.D; k = min(int(T + 1e-6), self.total - 1); u = T - k; end = i >= self.land; u = 1.0 if end else u; jn, m, left, hit, goal = S.looks[k]; lo, hi, new = self.state[j][k]; pm = S.looks[k - 1][1] if k else None; it = []; I = np.eye(4); d = 20.0; col = self.pal[j]; shake = (0.0, 0.0)
        it.append((np.float32([[-d, -d, 0, 0, 0, 1, 0, 0, 0, 0], [d, -d, 0, 0, 0, 1, 1, 0, 0, 0], [d, d + 8, 0, 0, 0, 1, 1, 1, 0, 0], [-d, d + 8, 0, 0, 0, 1, 0, 1, 0, 0]]), np.int32([[0, 1, 2], [0, 2, 3]]), 4, self.wood, I, 0, 0, tuple(v * DESKS[self.desk] for v in col)))
        after = k > 0 and S.looks[k - 1][3]; info = dict(k=k, u=u, name=jn, left=left); found = hit and u > (.80 if k < self.total - 1 or j != self.win else .995)
        if pl == 'half': self.litter(it, j, k, u)
        if after and u < self.HOLD: self.still(it, j, k - 1, True); return self.shot(it, shake), dict(info, left=S.looks[k - 1][2])      # a moment to read the name that was found
        if after: u = (u - self.HOLD) / (1 - self.HOLD)
        c = m + .5; T_ = lambda r_: self.marked(jn, col) if found and self.where(jn)[:2] == (m, r_) else self.page(m, r_); go = {'page': u / .92, 'random': u / .70, 'guess': (u - .30) / .46, 'half': u / .8}[pl]
        if k == 0: go = .10 + .90 * (u / .8)                                       # the first frame is already opening
        go = float(np.clip(go, 0, 1)); parts, lag = {'page': (1, .55), 'random': (9, .5), 'guess': (4, .3), 'half': (3, .34)}[pl]
        if k == 0 or (pl == 'half' and new):                                       # a closed book is opened
            M = I; f = go
            if k:                                                                  # another copy comes down, and what is left of the last one is swept off
                dn = float(smooth((u - .10) / .32)); f = float(np.clip((u - .36) / .46, 0, 1)); M = move(0, 0, (1 - dn) * 15 + .7 * abs(math.sin(math.pi * np.clip((u - .40) / .14, 0, 1)))) @ turnx((1 - dn) * .35)
                if u < .3: a_, b_, _ = self.state[j][k - 1]; pc = pm + .5; self.book(it, a_, pc, b_, move(-24 * float(smooth(u / .3)), 0, 1.2 * math.sin(math.pi * u / .3)), self.page(pm, 0), self.page(pm, 1), True)
            if f < 1: self.solid(it, Block(*stack(0, N - c, False), N, c), M, T_(1), 0, False, True, True, False); self.swing(it, c, N - c, 0, False, f, c, 0, M, self.page(0, 0), T_(0), False, True, True, 1 if pl == 'page' else 4, .3)
            else: self.book(it, 0, c, N, M, T_(0), T_(1), False)
        elif pl == 'half':
            R = goal < pm; f = float(np.clip((u - .34) / .44, 0, 1)); pc = pm + .5; torn = True
            if R:                                                                   # lo..pc stays, on the left; its upper part c..pc goes over to the right
                if c - lo > .05: self.solid(it, Block(*stack(0, c - lo, True), lo, c, torn), I, T_(0), 1, torn, True, False, True)
                self.swing(it, pc - c, c - lo, 0, True, f, c, pc, I, self.page(pm, 0), T_(1), torn, parts=3, spread=.35)
            else:
                if hi - c > .05: self.solid(it, Block(*stack(0, hi - c, False), hi, c, torn), I, T_(1), 0, torn, True)
                self.swing(it, c - pc, hi - c, 0, False, f, c, pc, I, self.page(pm, 1), T_(0), torn, parts=3, spread=.35)
            self.thrown(it, j, k, u); shake = (0.0, 3.0 * math.sin(u * 70) * max(0, 1 - u / .22))
        else:
            pc = pm + .5; f = go; z = 0.0
            if pl == 'random': w = (u - .66) / .2; z = .55 * math.sin(math.pi * w) if 0 < w < 1 else 0.0; shake = (0.0, 7 * math.exp(-(u - .64) * 16) * math.cos((u - .64) * 60) if u > .64 else 0.0)      # the thump
            M = move(0, 0, z); more = dict(parts=parts, spread=.8 if pl == 'random' else .45, lag=lag)
            if c == pc or f >= 1: self.book(it, 0, c, N, M, T_(0), T_(1), False)
            elif c > pc:                                                            # forward: pc..c goes from the right to the left
                self.solid(it, Block(*stack(0, pc, True), 0, pc), M, self.page(pm, 0), 1, False, True, True, True); self.solid(it, Block(*stack(0, N - c, False), N, c), M, T_(1), 0, False, True, True)
                self.swing(it, c - pc, N - c, pc, False, f, c, pc, M, self.page(pm, 1), T_(0), False, **more)
            else:
                self.solid(it, Block(*stack(0, c, True), 0, c), M, T_(0), 1, False, True, True, True); self.solid(it, Block(*stack(0, N - pc, False), N, pc), M, self.page(pm, 1), 0, False, True, True)
                self.swing(it, pc - c, c, N - pc, True, f, c, pc, M, self.page(pm, 0), T_(1), False, **more)
            if pl == 'guess':                                                      # the thumb runs along the tabs to the letter, lets the pages go, and is away
                s = 1 if c > pc else -1; tab = lambda q: PH - (min(TABS - 1, (ord(self.B[q * 2 * P.PER + P.PER][0][0].lower()) - 97) // 2) + .5) * PH / TABS; y0, y1 = tab(pm), tab(m)
                if abs(y0 - y1) < .5: y0 = y1 + 1.6 * s
                e = float(smooth(u / .30)); away = float(smooth((u - .42) / .28)); near = float(smooth(u / .08)) if after or k == 1 or (S.looks[k - 2][1] < pm) != (s > 0) else 1.0
                if away < 1: self.thumb(it, s, y0 + (y1 - y0) * e, th((N - pc) if s > 0 else pc) * .8, max(away, 1 - near))
        return self.shot(it, shake), info

    def shot(self, it, shake=(0, 0)):
        o = self.g.draw(it, EYE, AT, FOV); return o if abs(shake[1]) < .3 else cv2.warpAffine(o, np.float32([[1, 0, shake[0]], [0, 1, shake[1]]]), (TW, TH), borderMode=cv2.BORDER_REFLECT)

    def thrown(self, it, j, k, u):
        """The half that goes: it is wrenched loose from the front to the back, then thrown out of the picture."""
        for h in self.torn[j]:
            if h.tick != k or u > .72: continue
            s = -1 if h.left else 1; rip = float(smooth(u / .26)); fl = max(0.0, (u - .20) / .50); fl = fl * fl * (1.6 - .6 * fl); B = Block(*stack(0, h.f1 - h.f0, h.left), *((h.f0, h.f1) if h.left else (h.f1, h.f0)), True); cx = s * PW / 2
            M = move(cx + s * (1.0 * rip + 17 * fl), PH / 2 - 9 * fl, 1.3 * rip + 9.5 * fl * (1.35 - fl)) @ turnz(-s * (.20 * rip + 1.1 * fl) + .03 * math.sin(u * 90) * (1 - rip)) @ turny(s * (.45 * rip + 1.5 * fl)) @ turnx(.5 * fl) @ move(-cx, -PH / 2, 0)
            self.solid(it, B, M, self.page(h.page, 0 if h.left else 1), 1 if h.left else 0, True, True, False, h.left)

    def litter(self, it, j, k, u):
        """Bits of paper off every rip: they fly, and stay on the table."""
        v, tr = [], []
        for h in self.torn[j]:
            if h.tick > k: continue
            rg = random.Random(h.tick * 31 + j); t = ((k - h.tick) + u) * self.D / FPS * 1.4 - .10
            for q in range(18):
                x0, y0, vx, vy, vz = rg.uniform(-.3, .3), rg.uniform(0, PH), rg.uniform(-13, 13), rg.uniform(-15, 4), rg.uniform(9, 22); z0 = 2.0; land = (vz + math.sqrt(vz * vz + 4 * 17 * (z0 - .06))) / 34; w = min(t, land); a = rg.uniform(0, 6.3) + w * rg.uniform(-9, 9); e = rg.uniform(.15, .48); tl = a * 1.7 if t < land else 0.0
                if t < 0: continue
                x, y, z = x0 + vx * w, y0 + vy * w, max(.05, z0 + vz * w - 17 * w * w)
                if t >= land and abs(x) < PW + .3 and 0 < y < PH + .3: continue        # what lands on the book goes with the next page
                c, s = math.cos(a) * e, math.sin(a) * e; nn = (math.sin(tl) * .6, 0, .8); wz = math.sin(tl) * .5; b0 = len(v)
                for g, h_ in ((-1, -1), (1, -.7), (.8, 1), (-1, .8)): v.append((x + g * c - h_ * s, y + g * s + h_ * c, z + h_ * wz * e, *nn, .5, .5, 0, 0))
                tr += [[b0, b0 + 1, b0 + 2], [b0, b0 + 2, b0 + 3]]
        if v: it.append((np.float32(v), np.int32(tr), 0, self.blank(), np.eye(4), 0, 0, CARD))

    # ---- the picture
    def count(self, j, i):
        T = min(i, self.land) / self.D; return sum(1 for q in range(3) if any(l[0] == q and l[3] for l in self.S[j].looks[:self.total]) and T >= self.S[j].done(q) - .2 - 1e-6 and not (j == self.win and q == 2)) if i < self.land else sum(1 for q in range(3) if any(l[0] == q and l[3] for l in self.S[j].looks[:self.total]))

    def picture(self, i):
        o = np.empty((H, W, 3), np.uint8); o[:] = self.BG; end = i >= self.land; q = ease((i - self.land) / 9) if end else 0; info = []
        for j in range(4):
            R, f = self.tile(j, i); won = end and j == self.win; col = self.pal[j]; ax, ay = self.at[j]; b = 7 if won else 3
            if end and not won: R = (R * (1 - (.34 if j == self.second else .5) * q)).astype(np.uint8)
            cv2.rectangle(o, (ax - b, ay + 62 - b), (ax + TW + b - 1, ay + 62 + TH + b - 1), tuple(col) if (won or not end) else mix(col, self.BG, .6), -1); o[ay + 62:ay + 62 + TH, ax:ax + TW] = R; info.append(f)
        im = Image.fromarray(o); d = ImageDraw.Draw(im)
        for j, f in enumerate(info): self.words(d, j, f, i, end)
        if end: self.paper(d, i - self.land)
        return self.type(np.asarray(im), [(self.headline(end), HEAD, 52, (255, 255, 255), W / 2, 286)], credit=(255, 255, 255), cy=1500, face='DejaVuSans-Bold.ttf', size=36)

    def headline(self, end):
        if not end: return 'same phone book. same 3 names.\nwho finds them first?'
        g = 'one look' if self.gap == 1 else '%d looks' % self.gap; return ('Tearing it in half wins\nby %s.' if self.plans[self.win] == 'half' else 'Guessing by letter wins\nby %s.') % g

    def words(self, d, j, f, i, end):
        x, y = self.at[j]; col = self.pal[j]; won = end and j == self.win; near = end and j == self.second; c = tuple(col) if won or near or not end else mix(col, (120, 120, 130), .5); n = self.count(j, i)
        d.text((x, y + 28), NAMES[self.plans[j]], font=fit(NAMES[self.plans[j]], HEAD, 35, 350), fill=c, anchor='lm'); d.text((x + TW, y + 27), '%d/3' % n, font=font(HEAD, 46), fill=(255, 255, 255) if won or near or not end else (170, 172, 182), anchor='rm')
        # the note with the names, stuck to the corner of the table
        nx, ny, nw, nh = x + TW - 122, y + 62 + TH - 94, 116, 88; d.rectangle((nx + 3, ny + 4, nx + nw + 3, ny + nh + 4), fill=(20, 18, 20)); d.rectangle((nx, ny, nx + nw, ny + nh), fill=(255, 238, 128) if not end or won or near else (150, 140, 84))
        for q, t in enumerate(self.want):
            yy = ny + 16 + q * 28; ok = q < n; ft = fit(t[0], 'BarlowCondensed-Bold.ttf', 25, nw - 32); d.text((nx + 27, yy), t[0], font=ft, fill=(128, 114, 62) if ok else (28, 26, 30) if q == n else (110, 100, 66), anchor='lm')
            if ok: d.line([(nx + 6, yy), (nx + 12, yy + 7), (nx + 22, yy - 8)], fill=(20, 150, 70), width=5, joint='curve')
            elif q == n and not end: d.polygon([(nx + 8, yy - 7), (nx + 20, yy), (nx + 8, yy + 7)], fill=(214, 40, 50))
        # found: the name off the page, large, for the length of a look
        F = [self.land if j == self.win and q == 2 else (self.S[j].done(q) - .2) * self.D for q in range(3) if q < n]; age = i - F[-1] if F else 99
        if 0 <= age < 24 and (won or not end):
            b = 1 + .25 * math.exp(-age / 2.5) * math.cos(age * .8); t = self.want[len(F) - 1]; a_ = '%s  %s' % (t[0], t[2]); ft = font(HEAD, int(31 * b)); w = ft.getlength(a_) + 60; cy = y + 62 + TH - 128
            d.rounded_rectangle((x + TW / 2 - w / 2 + 4, cy - 30 * b + 5, x + TW / 2 + w / 2 + 4, cy + 30 * b + 5), 16, fill=(20, 14, 12)); d.rounded_rectangle((x + TW / 2 - w / 2, cy - 30 * b, x + TW / 2 + w / 2, cy + 30 * b), 16, fill=tuple(col)); d.text((x + TW / 2, cy), a_, font=ft, fill=(14, 16, 22), anchor='mm')
        # how much is left to look through
        L = f['left'] * 2; t = 'found all 3' if won else '%d pages left' % L; ft = font(HEAD, 27); w = ft.getlength(t) + 24; d.rounded_rectangle((x + 8, y + 70, x + 8 + w, y + 110), 10, fill=(16, 18, 26)); d.text((x + 20, y + 90), t, font=ft, fill=(255, 255, 255), anchor='lm')
        if won: d.rounded_rectangle((x + 14, y + TH - 34, x + 214, y + TH + 50), 20, fill=tuple(col)); d.text((x + 114, y + TH + 7), '1st', font=font(HEAD, 64), fill=(14, 16, 22), anchor='mm')

    def paper(self, d, k):
        """Scraps of the torn books over the winner's table, on the drop."""
        x0, y0 = self.at[self.win]; cx, cy = x0 + TW / 2, y0 + 62 + TH * .45; t = k / FPS
        for a, b, v, r_, s, w in self.scr:
            X = cx + a * 250 * (1 - math.exp(-t * 4)) * (.4 + b); Y = cy - (60 + 210 * b) * (1 - math.exp(-t * 4)) + 210 * t * t * (.4 + b * .6); al = r_ + w * t * 5; q = 26 * s + 5; fl = abs(math.cos(r_ + t * v)) * .85 + .15
            if not (x0 + 12 < X < x0 + TW - 12 and y0 + 78 < Y < y0 + 62 + TH - 10): continue
            c, s_ = math.cos(al), math.sin(al); g = int(200 + 50 * fl); d.polygon([(X + u * q * c - v_ * q * .7 * fl * s_, Y + u * q * s_ + v_ * q * .7 * fl * c) for u, v_ in ((-1, -1), (1, -.8), (.8, 1), (-1, .9))], fill=(g, g - 4, g - 20))


if __name__ == '__main__': main(Video)
