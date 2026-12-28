"""Things on a wall in the sun, drawn by studio/remade/light.c (our own small ray tracer; no Blender, no GPU).

    R = real.Real(look); img = R.draw(cells, movers, cam, t, w, h, aa, gi)      -> float32 h x w x 3, 0..255

1 unit = 100 px of the 1080 x 1920 picture, x right, y down, z towards us, (0, 0) the middle: seen straight on through a long lens
every block is where the flat picture has it. `cells`: (rows, columns, 8) on the grid (height, r, g, b, material, soft edge, number, how much of its place it fills: 0 = .955);
`movers`: rows of 24 (ball(), block()). Colours are linear; lin('#rrggbb') makes one."""
import ctypes, math, os, subprocess, tempfile
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); P = lambda a, t=ctypes.c_float: a.ctypes.data_as(ctypes.POINTER(t)); TAU = 2 * math.pi
WALL, BLOCK, WOOD, METAL, LACQUER, GLOW, FUR = range(7)
#                rough metal coat grain size  sx   sy  bump
MATS = np.array([[.9, 0, 0, 0, 1, 1, 1, .22], [.34, 0, .75, .10, 5, 1, 1, .05], [.5, 0, .35, .55, 2.2, .7, 5.5, .10], [.14, 1, 0, 0, 1, 1, 1, 0], [.26, 0, 1.2, .05, 6, 1, 1, 0], [1, 0, 0, 0, 1, 1, 1, 0], [.95, 0, 0, .35, 16, 1, 1, .5]], np.float32)


def lin(c): return np.array([(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))], np.float32)


def lib():
    src = os.path.join(HERE, 'light.c'); so = os.path.join(tempfile.gettempdir(), 'cq_light_%d_%d.so' % (os.getuid(), int(os.path.getmtime(src) * 10)))
    if not os.path.exists(so): t = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
    return ctypes.CDLL(so)


def ball(p, v, r, col, mat=METAL, num=0.0): return [1, *p, *v, r, 1, 0, 0, 0, 1, 0, 0, 0, 1, *col, 0, r, mat, num]
def block(p, v, half, hz, M, col, mat=BLOCK, num=0.0, bev=.03): return [2, *p, *v, half, *np.asarray(M, float).reshape(-1), *col, bev, hz, mat, num]


def egg(p, v, a, b, c, M, col, mat=FUR, num=0.0): return [3, *p, *v, a, *np.asarray(M, float).reshape(-1), *col, b, c, mat, num]
def flap(a, b, c, v, col, mat=FUR, num=0.0):
    a, b, c = map(np.asarray, (a, b, c)); u, w = b - a, c - a; n = np.cross(u, w); n = n / (np.linalg.norm(n) + 1e-9); n = n if n[2] > 0 else -n; return [4, *a, *v, float(max(np.linalg.norm(u), np.linalg.norm(w))), *u, *w, *n, *col, 0, 0, mat, num]
def light(p, col, reach=0.0, size=.05): return [*p, *col, reach, size]


def spin(ax, a):
    """Turn a about a unit axis; rows are the thing's own x y z."""
    x, y, z = ax; c, s, k = math.cos(a), math.sin(a), 1 - math.cos(a); return np.array([[c + x * x * k, x * y * k + z * s, x * z * k - y * s], [y * x * k - z * s, c + y * y * k, y * z * k + x * s], [z * x * k + y * s, z * y * k - x * s, c + z * z * k]])


class Real:
    GS = 40.0; GX, GY = 9.0, 13.0

    def __init__(self, look):
        self.L = lib(); self.k = look; r = np.random.default_rng(4); self.noise = r.random((256, 256)).astype(np.float32); self.sun = np.array(look.get('from', (-1.0, -.92, 1.15)), np.float32); self.sunc = lin(look.get('sunlight', '#ffd7a0')) * look.get('sun', 3.7)
        self.sky, self.room = lin(look.get('sky', '#b9cfff')) * look.get('skyk', .62), lin(look.get('room', '#8a6a55')) * look.get('roomk', .55); self.leaves = [(r.uniform(0, TAU), r.uniform(.3, 3.3), r.uniform(.6, 1.4), r.uniform(0, 6), r.uniform(.9, 1.5)) for _ in range(44)]

    def window(self, t):
        """The light the window lets on to the wall: panes, bars, and the plant that stirs in it."""
        s = self.GS; w, h = int(2 * self.GX * s), int(2 * self.GY * s); m = np.zeros((h, w), np.uint8); X = lambda x, y: (int((x + self.GX) * s * 16), int((y + self.GY) * s * 16)); K = self.k
        x0, x1, y0, y1, bx, by, bw = K.get('panes', (-6.9, 6.9, -11.5, 12.5, [.95], [-6.2, 4.75], .14)); cv2.rectangle(m, X(x0, y0), X(x1, y1), 255, -1, 8, 4)
        for b in bx: cv2.rectangle(m, X(b - bw, -20), X(b + bw, 20), 0, -1, 8, 4)
        for b in by: cv2.rectangle(m, X(-20, b - bw), X(20, b + bw), 0, -1, 8, 4)
        m = cv2.GaussianBlur(m, (0, 0), s * .055); lf = np.zeros((h, w), np.uint8); cx, cy = K.get('plant', (4.3, -8.0)); sway = .10 * math.sin(t * 1.1)
        for a, d, q, ph, ln in self.leaves:
            px, py = cx + d * math.cos(a) + sway * d * .5, cy + .8 * d * math.sin(a); g = a + .12 * q * math.sin(t * 1.5 * q + ph); u = np.linspace(0, 1, 9); wd = .19 * np.sin(math.pi * u) ** .8; pts = np.concatenate([np.stack([u * ln, wd], 1), np.stack([u[::-1] * ln, -wd[::-1]], 1)]); c_, s_ = math.cos(g), math.sin(g); q2 = np.stack([px + pts[:, 0] * c_ - pts[:, 1] * s_, py + pts[:, 0] * s_ + pts[:, 1] * c_], 1); cv2.fillPoly(lf, [np.int32([X(*p) for p in q2])], 255, cv2.LINE_AA, 4)
        lf = cv2.GaussianBlur(lf, (0, 0), s * .075).astype(np.float32) / 255; return np.ascontiguousarray((m.astype(np.float32) / 255 * (1 - .93 * lf)).astype(np.float32))

    def draw(self, cells, grid, movers, cam, t, w, h, aa=2, gi=10, shut=.5, lights=()):
        """grid = (cell size, x of its left edge, y of its top edge); cam = (aim x, aim y, distance, height of the picture there in units, turn right, turn up)."""
        ax, ay, dist, hh, yaw, pit = cam; cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pit), math.sin(pit); back = np.array([sy * cp, sp, cy * cp]); right = np.array([cy, 0, -sy]); down = np.cross(back, right); down = down if down[1] > 0 else -down; eye = np.array([ax, ay, .1]) + back * dist; k = hh / 2 / dist; g = self.window(t)
        par = np.concatenate([eye, right * k * w / h, down * k, -back, self.sun, self.sunc, lin(self.k['wall']), lin(self.k['wall2']), self.sky, self.room, [grid[0], grid[1], grid[2], -self.GX, -self.GY, self.GS, shut, 3.0]]).astype(np.float32); mv = np.array(movers, np.float32).reshape(-1, 24); cells = np.ascontiguousarray(cells, np.float32); I = np.array([w, h, aa, gi, cells.shape[1], cells.shape[0], len(mv), g.shape[1], g.shape[0], 256, len(lights)], np.int32); lt = np.array(lights, np.float32).reshape(-1, 8); out = np.empty((h, w, 3), np.float32)
        self.L.draw(P(par), P(I, ctypes.c_int), P(cells), P(mv), P(np.ascontiguousarray(MATS)), P(g), P(self.noise), P(out), P(np.ascontiguousarray(lt))); return self.film(out)

    def film(self, x):
        """Bright things glow a little; then a film curve."""
        s = cv2.resize(x, (x.shape[1] // 4, x.shape[0] // 4), interpolation=cv2.INTER_AREA); b = np.maximum(0, s - 1.1); b = cv2.GaussianBlur(b, (0, 0), 3) * .16 + cv2.GaussianBlur(b, (0, 0), 14) * .10; x = x + cv2.resize(b, (x.shape[1], x.shape[0])); x = x * self.k.get('exposure', .56); x = x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14); return np.clip(x, 0, 1) ** (1 / 2.2) * 255
