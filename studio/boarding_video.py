#!/usr/bin/env python3
"""BOARDING (@algorithm.races, style `boarding`): four copies of one small plane seen from above, the same 48 people and bags, four ways to let them on.

    python studio/boarding_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/boarding_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

Every plane is a run of boarding.py: one aisle nobody can pass in, a bag goes up before you sit, whoever sits between you and your seat gets
up first. The jams are what comes out of that. The clock is the same for all four; the winner's last person sits on the biggest lift of the song.
Drawn in 3D with moderngl (gl.py): balls and rounded boxes, instanced, one sun with a shadow map.
Knobs: winner (window | any | mixed | back), palette, seats."""
import boarding as B
import gl
from realrace import *
from phonebook_video import look_at, ortho

NAMES = {'back': 'BACK TO\nFRONT', 'window': 'WINDOWS\nFIRST', 'mixed': 'NO\nORDER', 'any': 'SIT\nANYWHERE'}
SAY = {'back': 'Back to front', 'window': 'Windows first', 'mixed': 'No order', 'any': 'Sit anywhere'}
CLOTH = {'navy': (44, 62, 104), 'teal': (28, 92, 100), 'wine': (104, 42, 62)}
SHIRTS = [(232, 74, 66), (250, 176, 52), (72, 160, 236), (90, 190, 120), (240, 240, 236), (168, 110, 220), (246, 128, 168), (52, 60, 78), (120, 206, 208), (214, 146, 90)]
SKIN = [(246, 208, 178), (224, 172, 132), (178, 122, 84), (120, 78, 54), (90, 58, 42)]
HAIR = [(38, 28, 26), (84, 54, 34), (150, 98, 48), (214, 170, 96), (120, 120, 126), (176, 74, 36), (24, 22, 26)]
BAGS = [(44, 48, 58), (196, 60, 56), (60, 110, 170), (226, 172, 60), (80, 132, 96), (150, 96, 150), (120, 90, 66)]
TW, TH, SS = 248, 952, 1.5
SX = [-1.17, -.57, .57, 1.17]                              # the middle of each seat; the aisle is at 0
Y0, Y1 = -2.95, 12.75                                       # what of the plane is on screen, in rows
TILT = math.radians(27)
START = .9                                                 # seconds of boarding already done on the first frame, for all four

VS = """#version 330
in vec3 p; in vec3 n; in vec4 a, b, c; in vec4 k; uniform mat4 VP; uniform mat4 SM; out vec3 wn, wp, sp, col; out float glow;
void main(){ vec4 q = vec4(p, 1.); vec3 w = vec3(dot(a, q), dot(b, q), dot(c, q)); mat3 R = transpose(mat3(a.xyz, b.xyz, c.xyz));
  wn = R * (n / vec3(a.x * a.x + b.x * b.x + c.x * c.x, a.y * a.y + b.y * b.y + c.y * c.y, a.z * a.z + b.z * b.z + c.z * c.z)); wp = w; vec4 s = SM * vec4(w, 1.); sp = s.xyz * .5 + .5; col = k.rgb; glow = k.a; gl_Position = VP * vec4(w, 1.); }"""
FS = """#version 330
in vec3 wn, wp, sp, col; in float glow; out vec4 o; uniform sampler2DShadow sh; uniform vec3 sun, view;
void main(){ vec3 N = normalize(wn); float v = 0.; for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) v += texture(sh, vec3(sp.xy + vec2(float(i) * 2.4, j) * .7 / 1536., sp.z - .0016)); v /= 9.;
  float d = max(dot(N, sun), 0.); vec3 sky = mix(vec3(.36,.34,.36), vec3(.62,.67,.78), .5 + .5 * N.z); float low = mix(.62, 1., smoothstep(-.05, .75, wp.z)); vec3 H = normalize(sun + view);
  vec3 L = col * (sky * .66 * low + vec3(1.0,.93,.80) * d * v) + .10 * pow(max(dot(N, H), 0.), 30.) * v; o = vec4(mix(L, col, glow), 1.); }"""
VS0 = "#version 330\nin vec3 p; in vec4 a, b, c; uniform mat4 SM; void main(){ vec4 q = vec4(p, 1.); gl_Position = SM * vec4(dot(a, q), dot(b, q), dot(c, q), 1.); }"
SUN = np.float64((-.50, -.34, .86)); SUN /= np.linalg.norm(SUN)


def ball(e, nu, nv):
    """A ball (e=1) or a box with round edges (e small), half size 1."""
    if e < 1:                                                                    # few triangles, and where the edges are
        q = np.radians([4, 33, 57, 86]); u = np.concatenate([q + k * math.pi / 2 for k in range(4)] + [q[:1] + 2 * math.pi]); v = np.radians([-90, -60, -33, 33, 60, 90]); nu, nv = len(u) - 1, len(v) - 1
    else: u = np.linspace(-math.pi, math.pi, nu + 1); v = np.linspace(-math.pi / 2, math.pi / 2, nv + 1)
    U, V = np.meshgrid(u, v); f = lambda x, p: np.sign(x) * np.abs(x) ** p
    P = np.stack([f(np.cos(V), e) * f(np.cos(U), e), f(np.cos(V), e) * f(np.sin(U), e), f(np.sin(V), e)], -1); q = 2 - e; Q = np.stack([f(np.cos(V), q) * f(np.cos(U), q), f(np.cos(V), q) * f(np.sin(U), q), f(np.sin(V), q)], -1); Q /= np.linalg.norm(Q, axis=-1, keepdims=True) + 1e-9
    i = (np.arange(nu)[None] + (np.arange(nv) * (nu + 1))[:, None]).ravel(); return np.concatenate([P, Q], -1).reshape(-1, 6).astype(np.float32), np.stack([i, i + 1, i + nu + 1, i + 1, i + nu + 2, i + nu + 1], 1).astype(np.int32)


class GL:
    def __init__(self):
        import moderngl as m
        self.m = m; c = self.c = gl.context(); self.w, self.h = int(TW * SS), int(TH * SS); self.pr = c.program(vertex_shader=VS, fragment_shader=FS); self.p0 = c.program(vertex_shader=VS0, fragment_shader='#version 330\nvoid main(){}')
        self.ms = c.framebuffer([c.renderbuffer((self.w, self.h), 4, samples=4)], c.depth_renderbuffer((self.w, self.h), samples=4)); self.out = c.framebuffer([c.renderbuffer((self.w, self.h), 4)])
        self.dt = c.depth_texture((768, 3072)); self.dt.compare_func = '<='; self.dt.filter = (m.LINEAR, m.LINEAR); self.sf = c.framebuffer(depth_attachment=self.dt); self.inst = c.buffer(reserve=1 << 20, dynamic=True); self.kind = {}
        for name, e, nu, nv in (('ball', 1.0, 14, 9), ('box', .22, 0, 0)):
            v, t = ball(e, nu, nv); vb, ib = c.buffer(v.tobytes()), c.buffer(t.tobytes()); fm = [(vb, '3f 3f', 'p', 'n'), (self.inst, '4f 4f 4f 4f/i', 'a', 'b', 'c', 'k')]
            self.kind[name] = [c.vertex_array(pr, fm, ib, skip_errors=True) for pr in (self.pr, self.p0)]
        cy = (Y0 + Y1) / 2; d = np.float64((0, -math.sin(TILT), math.cos(TILT))); hh = (Y1 - Y0) / 2 * math.cos(TILT); hw = hh * TW / TH; f4 = lambda M: np.float32(M).T.tobytes()
        self.pr['VP'].write(f4(ortho(-hw, hw, -hh, hh, 1, 60) @ look_at(np.float64((0, cy, 0)) + d * 30, (0, cy, 0)))); SM = f4(ortho(-3.2, 3.2, -9.5, 9.5, 1, 40) @ look_at(np.float64((0, cy, 0)) + SUN * 20, (0, cy, 0), (0, 1, 0))); self.pr['SM'].write(SM); self.p0['SM'].write(SM); self.pr['sun'].value = tuple(SUN); self.pr['view'].value = tuple(d); self.pr['sh'].value = 0; self.hw = hw

    def draw(self, S):
        m = self.m; c = self.c; c.enable(m.DEPTH_TEST); c.enable(m.CULL_FACE); c.front_face = 'ccw'; G = {k: np.float32(v) for k, v in S.items() if len(v)}
        for ps, fb in ((1, self.sf), (0, self.ms)):
            fb.use(); fb.clear(.12, .13, .17, 1, depth=1.0) if ps == 0 else fb.clear(depth=1.0)
            if ps == 0: self.dt.use(0)
            for k, v in G.items(): self.inst.orphan(); self.inst.write(v.tobytes()); self.kind[k][ps].render(m.TRIANGLES, instances=len(v))
        c.copy_framebuffer(self.out, self.ms); a = np.frombuffer(self.out.read(components=3, alignment=1), np.uint8).reshape(self.h, self.w, 3)[::-1]; return cv2.resize(a, (TW, TH), interpolation=cv2.INTER_AREA)


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    c, s = math.cos(yaw), math.sin(yaw); Z = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); c, s = math.cos(pitch), math.sin(pitch); X = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]); c, s = math.cos(roll), math.sin(roll); return Z @ X @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


class Scene(dict):
    def __init__(self): super().__init__(ball=[], box=[])
    def add(self, kind, at, size, col, R=None, glow=0.0):
        M = (np.eye(3) if R is None else R) * np.float64(size); self[kind].append([*M[0], at[0], *M[1], at[1], *M[2], at[2], col[0] / 255, col[1] / 255, col[2] / 255, glow])


class Video(Race):
    STYLE, SECS, AFTER = 'boarding', (15.0, 19.5), 3.2
    SOURCES = ('boarding', 'boarding_video')

    def plan(self, r):
        self.pal = PALS[K.pick('palette', sorted(PALS), r)]; self.cloth = CLOTH[K.pick('seats', sorted(CLOTH), r)]; want = K.pick('winner', ['any', 'window'], r)
        self.finish()
        for s in range(self.seed * 1000, self.seed * 1000 + 400):                    # a race with a close second (which is a choice, and most are not)
            R = {p: B.board(p, s) for p in ('back', 'window', 'mixed', 'any')}; o = sorted(R, key=lambda p: R[p][0]); g = R[o[1]][0] - R[o[0]][0]
            if o[0] == want and .35 < g < .95 and self.left(R[o[1]][1], R[o[0]][0]) in (1, 2, 3): break
        else: print('not rendered: no close race'); sys.exit(3)
        plans = list(o); r.shuffle(plans); self.plans = plans; self.R = [R[p] for p in plans]; self.win = plans.index(o[0]); self.second = plans.index(o[1]); self.T = R[o[0]][0]; self.rate = (self.T - START) / self.land
        self.facts = dict(winner=o[0], people=s, seconds={p: round(R[p][0], 2) for p in o}, standing={p: self.left(R[p][1], self.T) for p in o}, sped=round(self.rate * FPS, 2)); self.g = GL(); rr = random.Random(s)
        self.look = [dict(shirt=rr.choice(SHIRTS), skin=rr.choice(SKIN), hair=rr.choice(HAIR), bag=rr.choice(BAGS), size=rr.uniform(.94, 1.08), bald=rr.random() < .1, ph=rr.uniform(0, 6.3), long=rr.random() < .4) for _ in range(B.ROWS * B.SEATS)]; self.cabin = [self.plane(j) for j in range(4)]; self.at = [(26 + 260 * j, 506) for j in range(4)]

    def left(self, log, t): return sum(1 for l in log.values() if l['sit'] is None or l['sit'] > t + 1e-6)

    def plane(self, j):
        """Everything that does not move."""
        S = Scene(); col = self.pal[j]; hull = (226, 230, 238); mid = (B.ROWS - 1) / 2; L = B.ROWS / 2 + .55
        S.add('box', (0, mid - .6, -.12), (1.62, L + 1.4, .10), (112, 118, 134)); S.add('box', (0, mid - 1.0, -.10), (.27, L + 1.9, .10), (158, 164, 178))
        for s in (-1, 1):
            S.add('box', (s * 1.66, mid - .15, .32), (.10, L + .25, .50), hull); S.add('box', (s * 1.66, mid - .15, .84), (.13, L + .25, .05), (250, 250, 252))
            for a in range(B.ROWS): S.add('box', (s * 1.545, a - .05, .50), (.02, .17, .15), (150, 206, 250), glow=.6); S.add('ball', (s * .285, a + .42, .0), (.025, .06, .02), (255, 236, 170), glow=.9)
            S.add('box', (s * .98, -1.12, .42), (.62, .10, .52), hull); S.add('box', (s * .98, -1.30, .30), (.60, .16, .34), (190, 196, 208))
        S.add('box', (0, B.ROWS - .10, .40), (1.62, .12, .55), hull); S.add('box', (0, B.ROWS - .23, .44), (.26, .03, .46), (180, 188, 204)); S.add('box', (0, -2.6, -.10), (.55, 1.3, .08), (84, 90, 106))
        for s in (-1, 1): S.add('box', (s * .56, -2.5, .10), (.05, 1.15, .22), (120, 128, 148))
        for a in range(B.ROWS):
            for x in SX:                                                          # people look towards the door, so the back of a seat is behind them, up the screen
                S.add('box', (x, a - .02, .17), (.255, .25, .09), self.cloth); S.add('box', (x, a + .27, .40), (.25, .075, .34), tuple(v * 1.18 for v in self.cloth), rot(0, -.14)); S.add('box', (x, a + .305, .70), (.17, .055, .09), tuple(col), rot(0, -.14))
                for s in (-1, 1): S.add('box', (x + s * .275, a + .02, .31), (.03, .2, .035), (60, 66, 82))
        return {k: list(v) for k, v in S.items()}

    def person(self, S, who, x, y, z, yaw, sit=0.0, step=0.0, up=0.0, cheer=0.0, bag=None, t=0.0):
        """sit 0..1; up: arms over the head with the bag; yaw 0 looks up the aisle."""
        q = self.look[who]; k = q['size']; R = rot(yaw); W = lambda a, b, c: (x + R[0, 0] * a + R[0, 1] * b, y + R[1, 0] * a + R[1, 1] * b, z + c); hip = .46 * k * (1 - sit) + .30 * sit; leg = (54, 60, 84) if who % 3 else (120, 104, 84)
        for s in (-1, 1):
            g = math.sin(step + (s > 0) * math.pi) * .10 * (1 - sit); S.add('ball', W(s * .09, g + .17 * sit, hip * .55 * (1 - sit) + .29 * sit), (.075, .085 + .13 * sit, .24 * (1 - sit) + .08 * sit), leg, R)
        S.add('ball', W(0, 0, hip + .20 * k), (.205 * k, .135 * k, .27 * k), q['shirt'], R); S.add('ball', W(0, 0, hip + .36 * k), (.225 * k, .125 * k, .11 * k), q['shirt'], R)
        for s in (-1, 1):
            h = max(up, cheer); S.add('ball', W(s * (.215 - .04 * h) * k, .05 + .09 * sit * (1 - h) + .05 * h, hip + (.22 + .36 * h) * k), (.055, .065 + .07 * sit * (1 - h), .17), tuple(.92 * v for v in q['shirt']), R); S.add('ball', W(s * (.20 - .03 * h) * k, .07 + .17 * sit * (1 - h) + .06 * h, hip + (.09 + .66 * h) * k), (.05, .05, .05), q['skin'], R)
        S.add('ball', W(0, .015, hip + .60 * k), (.125 * k, .135 * k, .145 * k), q['skin'], R)
        if not q['bald']: S.add('ball', W(0, -.03, hip + .635 * k), (.137 * k, .14 * k, .135 * k), q['hair'], R)
        if q['long'] and not q['bald']: S.add('ball', W(0, -.09, hip + .50 * k), (.12 * k, .06, .16 * k), q['hair'], R)
        if bag == 'back': S.add('box', W(0, -.185, hip + .24 * k), (.15, .085, .19), q['bag'], R)
        elif bag == 'roll': S.add('box', W(.20, -.27, .20), (.13, .085, .19), q['bag'], R); S.add('box', W(.20, -.24, .46), (.05, .012, .12), (180, 184, 194), R)

    def seated(self, S, who, seat, t, cheer=0.0, out=0.0):
        a, b = seat; x = SX[b]; s = 1 if x < 0 else -1; e = ease(out); self.person(S, who, x + s * .55 * e, a - .05 - .42 * e, 0, math.pi + .12 * math.sin(self.look[who]['ph'] + t * 1.3) * (1 - e), sit=1 - e, cheer=cheer, t=t)

    def tile(self, j, i):
        t = START + min(i, self.land) * self.rate; end = i >= self.land; won = end and j == self.win; S = Scene(); T, log = self.R[j]
        for k, v in self.cabin[j].items(): S[k].extend(v)
        out = {}; bagon = lambda L: 'none' if L['bag'] < .2 else 'back' if L['who'] % 2 else 'roll'
        for L in log.values():                                                      # who has to stand up for whom
            if L['stow'] is not None and L.get('up') and L['stow'] + L['bag'] * .6 <= t < L['sit']: u = (t - L['stow'] - L['bag'] * .6) / max(.01, L['sit'] - L['stow'] - L['bag'] * .6); [out.__setitem__(w, max(out.get(w, 0), math.sin(math.pi * u) ** .6)) for w in L['up']]
        nq = 0; stuck = 0
        for L in log.values():
            w = L['who']; q = self.look[w]; kind = bagon(L); sx = -1 if L['seat'][1] < B.HALF else 1
            if L['sit'] is not None and t >= L['sit'] - 1e-6:
                c = 0.0
                if won: v = (i - self.land) / FPS - .012 * L['seat'][0] * 3; c = float(np.clip(v * 6, 0, 1)) * (.82 + .18 * math.sin(v * 9 + q['ph'])) if v > 0 else 0.0
                self.seated(S, w, L['seat'], t, c, out.get(w, 0.0))
            elif L['enter'] is not None and t >= L['enter']:
                k = min(int((t - L['enter']) / B.DT), len(L['path']) - 1); y = L['path'][k]; y0 = L['path'][max(0, k - 6)]; go = y - y0
                if L['stow'] is not None and t >= L['stow']:
                    v = t - L['stow']; b = L['bag']; m = ease((v - b) / max(.01, L['sit'] - L['stow'] - b)); up = math.sin(math.pi * min(1, v / b)) if b > .2 else 0.0; a, c = L['seat']; tx = SX[c]
                    yaw = -sx * math.pi / 2 * min(1, v / .12); yaw = yaw + ((-sx) * math.pi - yaw) * m; self.person(S, w, tx * m, y - .05 * m, .10 * math.sin(math.pi * m), yaw, sit=ease((m - .5) * 2), up=up, t=t)
                    if b > .2 and v < b: f = ease(v / b); S.add('box', (sx * (.24 + 1.20 * f), y + .1 * f, .45 + 1.25 * math.sin(math.pi * min(1, f * .75)) ** .8), (.13, .085, .19), q['bag'], rot(math.pi / 2, 0, 1.4 * f))
                else:
                    held = L['path'][max(0, k - 15)]; jam = k > 15 and y - held < .02; stuck += jam; self.person(S, w, .03 * math.sin(q['ph']), y, 0, .10 * math.sin(q['ph'] + t * 2) * jam, step=y * 7 + q['ph'], bag=kind)
                    if jam: S.add('ball', (0, y, .015), (.25, .33, .02), (255, 70, 60), glow=.75)
            if L['stow'] is not None and t >= L['stow'] + L['bag'] and L['bag'] > .2: a, c = L['seat']; S.add('box', (sx * 1.66, a + (.20 if c in (0, B.SEATS - 1) else -.20), .94), (.09, .17, .085), q['bag'])      # up in the bin
        wait = sorted((L for L in log.values() if L['enter'] is None or L['enter'] > t), key=lambda L: L['enter'] or 99); first = min([L['path'][min(int((t - L['enter']) / B.DT), len(L['path']) - 1)] for L in log.values() if L['enter'] is not None and L['enter'] <= t and (L['sit'] is None or t < L['sit'])] or [9])
        for n, L in enumerate(wait[:3]): y = min(B.DOOR, first - B.GAP) - B.GAP * n; self.person(S, L['who'], .03, y, 0, 0, step=t * 5 * (first > B.DOOR + B.GAP) + n, bag=bagon(L))
        return self.g.draw(S), dict(down=48 - self.left(log, t), stuck=stuck)

    def headline(self, end):
        if not end: return 'same plane. same 48 people.\nwho sits down first?'
        n = self.left(self.R[self.second][1], self.T); lo = self.plans.index('back'); m = self.left(self.R[lo][1], self.T); return '%s wins.\n%s: %d still standing.' % ((SAY[self.plans[self.win]], SAY['back'], m) if lo != self.win else (SAY['back'], SAY[self.plans[self.second]], n))

    def picture(self, i):
        o = np.empty((H, W, 3), np.uint8); o[:] = self.BG; end = i >= self.land; q = ease((i - self.land) / 9) if end else 0; info = []
        for j in range(4):
            R, f = self.tile(j, i); won = end and j == self.win; col = self.pal[j]; ax, ay = self.at[j]; b = 7 if won else 3
            if end and not won: R = (R * (1 - (.30 if j == self.second else .42) * q)).astype(np.uint8)
            cv2.rectangle(o, (ax - b, ay - b), (ax + TW + b - 1, ay + TH + b - 1), tuple(col) if (won or not end) else mix(col, self.BG, .6), -1); o[ay:ay + TH, ax:ax + TW] = R; info.append(f)
        im = Image.fromarray(o); d = ImageDraw.Draw(im)
        for j, f in enumerate(info):
            x, y = self.at[j]; col = self.pal[j]; won = end and j == self.win; c = tuple(col) if won or not end or j == self.second else mix(col, (120, 120, 130), .5); d.multiline_text((x, y - 97), NAMES[self.plans[j]], font=font(HEAD, 29), fill=c, anchor='lm', spacing=2)
            d.text((x + TW, y - 34), 'seated', font=font(HEAD, 22), fill=(170, 172, 182), anchor='rm'); d.text((x, y - 36), '%d' % f['down'], font=font(HEAD, 54), fill=(255, 255, 255) if won or not end or j == self.second else (176, 178, 188), anchor='lm'); w = font(HEAD, 54).getlength('%d' % f['down']); d.text((x + w + 4, y - 30), '/48', font=font(HEAD, 30), fill=(170, 172, 182), anchor='lm')
            if won: d.rounded_rectangle((x + TW / 2 - 100, y + TH - 112, x + TW / 2 + 100, y + TH - 24), 20, fill=tuple(col)); d.text((x + TW / 2, y + TH - 69), '1st', font=font(HEAD, 66), fill=(14, 16, 22), anchor='mm')
        return self.type(np.asarray(im), [(self.headline(end), HEAD, 52, (255, 255, 255), W / 2, 270)], credit=(255, 255, 255), cy=1506, face='DejaVuSans-Bold.ttf', size=36)


if __name__ == '__main__': main(Video)
