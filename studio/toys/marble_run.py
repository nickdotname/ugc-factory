"""ONE MARBLE LEFT: the board, and what runs on it. Units: 100 px of the 1080 x 1920 picture, x right, y down.

A carved board: a zigzag from the top, a bin with a hundred marbles behind a sluice, and a bucket on a string that lifts the sluice when it is
heavy enough. Nine marbles are in the bucket. The tenth is still up there. All of it is simulated as discs in the carved shape (marble_run.c); the tenth
marble's start is chosen among many so that it falls into the bucket as the song drops."""
import ctypes, math, os, subprocess, tempfile
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); P = lambda a, t=ctypes.c_float: a.ctypes.data_as(ctypes.POINTER(t)); F = ctypes.c_float
W, H, Q = 10.8, 19.2, 50                                                       # the distance map has 50 px a unit
R = .24
G, LOSS = 6.0, .12                                                             # the board leans; how much rolling costs
# the way down: middle lines. HILLS: how high each of the three hills is, set by hand of the machine (tune()) so that it only just gets over
HILLS = (.80, .79, .74)
def track(h=None):
    a, b, c = h or HILLS
    return [[(1.25, 2.95), (2.2, 3.14), (5.6, 3.62), (8.6, 4.02), (9.35, 4.25), (9.62, 4.75), (9.35, 5.25), (8.6, 5.42)],
            [(8.6, 5.42), (7.9, 5.70), (7.2, 5.80), (6.3, 5.62 - a), (5.4, 5.80), (3.9, 6.02), (2.0, 6.24), (1.35, 6.42), (1.08, 6.90), (1.32, 7.36), (2.0, 7.52)],
            [(2.0, 7.52), (2.9, 7.82), (3.6, 7.92), (4.5, 7.74 - b), (5.4, 7.92), (6.4, 8.06), (7.1, 8.08), (7.95, 7.92 - c), (8.6, 8.12), (9.0, 8.5)]]
HALF = .34
BIN = (.75, 9.45, 6.95, 12.55); BUCKET = (9.22, 9.50, 1.42, 1.70); FALL = 1.20; PIT = (.55, 12.55, 10.25, 16.75); STEP = (7.15, 13.35)       # bin: x y x y, its floor is six slats; bucket: middle x, top, width, height, how far its spring gives; the pit under them
PEGS = [(x + (.8 if k % 2 else 0), 14.35 + 1.0 * k) for k in range(2) for x in (1.75, 3.35, 4.95, 6.55, 8.15)]; PEG = .12


def curve(p, n=24):
    p = np.array(p, float); q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); o = []
    for i in range(1, len(q) - 2): u = np.linspace(0, 1, n, endpoint=False)[:, None]; a, b, c, d = q[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3))
    return np.concatenate(o + [p[-1:]])


def carve(scale=Q, h=None, pegs=True):
    """Where the wood is cut away: a mask at `scale` px a unit."""
    w, hh = int(W * scale), int(H * scale); m = np.zeros((hh, w), np.uint8); X = lambda p: np.int32(np.round(np.array(p) * scale * 16)); t = np.concatenate([curve(p) for p in track(h)]); cv2.polylines(m, [X(t)], False, 255, int(2 * HALF * scale), cv2.LINE_AA, 4)
    r = lambda x0, y0, x1, y1: cv2.rectangle(m, tuple(int(v) for v in X((x0, y0))), tuple(int(v) for v in X((x1, y1))), 255, -1, cv2.LINE_AA, 4); r(*BIN); r(8.36, 8.2, 10.1, 12.95); r(PIT[0], PIT[1], STEP[0], PIT[3]); r(PIT[0], STEP[1], PIT[2], PIT[3])
    for x, y in PEGS if pegs else (): cv2.circle(m, tuple(int(v) for v in X((x, y))), int(PEG * scale * 16), 0, -1, cv2.LINE_AA, 4)
    return m


def field(h=None):
    """How far every place is from the wood (negative inside it), and which way is out."""
    m = carve(h=h); m = m > 127; k = np.ones((3, 3), np.uint8); a = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5); return np.ascontiguousarray(cv2.GaussianBlur(a, (0, 0), 1.2) / Q, np.float32)


def lib():
    src = os.path.join(HERE, 'marble_run.c'); so = os.path.join(tempfile.gettempdir(), 'cq_run_%d_%d.so' % (os.getuid(), int(os.path.getmtime(src) * 10)))
    if not os.path.exists(so): t = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
    return ctypes.CDLL(so)


def par(g=G, loss=LOSS): return np.array([g, .35, .5, loss, R], np.float32)
def box(fall=0.0, speed=0.0, door=0.0, dspeed=0.0): return np.array([*BUCKET, fall, speed, BIN[0], BIN[2], BIN[3], door, dspeed, 0], np.float32)


def roll(L, S, D, frames, b=None, g=G, loss=LOSS, sub=14):
    o = []
    for f in range(frames): L.step(len(S), P(S), P(D), D.shape[1], D.shape[0], F(Q), P(par(g, loss)), P(box(*(b(f) if b else ()))), sub, F(1 / 30)); o.append(S[:, [0, 1, 5]].copy())
    return np.array(o)
START = [2.7, 3.21, 1.0, .13, 4.2, 0]


def tune(want=.42):
    """Each hill as high as it can be and still be got over at `want` a second."""
    L = lib(); h = [.0, .0, .0]; cx = (6.3, 4.5, 7.95); rows = ((4.9, 6.35), (7.0, 8.6), (7.0, 8.6))
    for k in range(3):
        lo, hi = -.1, .9
        for _ in range(11):
            h[k] = (lo + hi) / 2; o = roll(L, np.array([START], np.float32), field(tuple(h)), 620)[:, 0, :2]; v = np.linalg.norm(np.diff(o, axis=0), axis=1) * 30; w = np.nonzero((np.abs(o[1:, 0] - cx[k]) < .35) & (o[1:, 1] > rows[k][0]) & (o[1:, 1] < rows[k][1]))[0]; past = (o[:, 1] > rows[k][1]).any() if k != 1 else ((o[:, 1] > 7) & (o[:, 0] > 5.2)).any()
            if past and len(w) and v[w].min() > want: lo = h[k]
            else: hi = h[k]
        h[k] = round(lo, 3)
    return tuple(h)


def fill(L, D, seed):
    """The bin full and nine in the bucket, come to rest."""
    r = np.random.default_rng(seed); s = [[x + r.uniform(-.04, .04), y, 0, 0, 0, 0] for y in np.arange(BIN[1] + .3, BIN[3] - .2, .50) for x in np.arange(BIN[0] + .28, BIN[2] - .2, .50)]; n = len(s); s += [[BUCKET[0] + dx, BUCKET[1] + 1.05 - .5 * k, 0, 0, 0, 0] for k in range(3) for dx in (-.42, 0, .42)]; S = np.array(s, np.float32); roll(L, S, D, 260, None, 9.0, .6); S[:, 2:5] = 0; return S, n


def doors(t):
    """After the bucket is down: how far the slats hang and how quickly they go."""
    if t <= 0: return 0.0, 0.0
    a = 9.0 * t * t
    if a < 1.42: return a, 18.0 * t
    u = t - (1.42 / 9.0) ** .5; return 1.42 - .22 * abs(math.sin(9 * u)) * math.exp(-3.5 * u), 0.0


def start(L, D, seed, tries=26):
    """Where the last marble is let go, and how fast: of all that get there, the one that comes nearest to stopping on the way."""
    r = np.random.default_rng(seed + 50); best = None
    for _ in range(tries):
        x, v = r.uniform(2.5, 3.2), r.uniform(.45, 1.1); s = [x, 2.95 + (x - 1.25) * .165, v, v * .13, v / R, 0]; o = roll(L, np.array([s], np.float32), D, 430)[:, 0, :2]; k = np.nonzero(o[:, 1] > BUCKET[1] - .15)[0]
        if not len(k) or not 12.3 < k[0] / 30 < 13.9: continue
        w = np.linalg.norm(np.diff(o, axis=0), axis=1) * 30; m = float(w[70:k[0] - 4].min())
        if best is None or m < best[0]: best = (m, s, round(k[0] / 30, 2))
    if best is None: raise SystemExit(3)
    return best


def film(seed, after):
    """(where every marble is, frame by frame; the bucket's fall; the doors; which frame the tenth is in; how many were in the bin). The last marble in the list is the tenth."""
    L = lib(); D = field(); S, nb = fill(L, D, seed); slow, st, _ = start(L, D, seed); S = np.concatenate([S, np.array([st], np.float32)]); o = []; fall = [0.0]; dr = [0.0]; hit = None; down = None; f = 0; v = 0.0; y = 0.0
    while hit is None or f < hit + after:
        if hit is None and S[-1, 1] > BUCKET[1] - .15 and f > 200: hit = f
        if hit is not None:
            t = (f - hit) / 30
            if t > .10 and y < FALL: v += 16 / 30 * min(1, .45 + t); y = min(FALL, y + v / 30)
            if y >= FALL and v: v = 0.0; down = f
        a, da = doors((f - down) / 30) if down is not None else (0.0, 0.0); L.step(len(S), P(S), P(D), D.shape[1], D.shape[0], F(Q), P(par(G if hit is None else 9.5, LOSS if hit is None else .05)), P(box(y - v / 30, v, a, da)), 16, F(1 / 30)); o.append(S[:, [0, 1, 5]].copy()); fall.append(y); dr.append(a); f += 1
        if f > 900: raise SystemExit(3)
    return np.array(o), np.array(fall[1:]), np.array(dr[1:]), hit, dict(marbles=len(S), bin=nb, slowest=round(slow, 2))


DEEP = .36; BUTTON = (9.22, 12.62, .30)
def height(path, q=110):
    """How deep the wood is cut, for board.py: round-bottomed ways, flat floors with round corners, a soft edge."""
    k = 5; Q_ = q * k; m = carve(Q_, pegs=False); h, w = m.shape; m = cv2.GaussianBlur(cv2.copyMakeBorder(m, int(1.4 * q) * k, int(1.4 * q) * k, int(.8 * q) * k, int(.8 * q) * k, cv2.BORDER_REPLICATE), (0, 0), 3) > 127          # worked out five times as fine, or the edge comes out in steps
    d = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) / Q_; o = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5) / Q_; u = np.clip(d / DEEP, 0, 1); z = -DEEP * np.sqrt(np.clip(1 - (1 - u) ** 2, 0, 1)); z[~m] = -.045 * np.clip(1 - o[~m] / .06, 0, 1) ** 2; z = cv2.resize(z.astype(np.float32), (m.shape[1] // k, m.shape[0] // k), interpolation=cv2.INTER_AREA); np.save(path, cv2.GaussianBlur(z, (0, 0), .8))
    np.save(path.replace('.npy', '_pegs.npy'), np.array([(x, y, PEG, -DEEP - .02, .20, 0) for x, y in PEGS] + [(BUTTON[0], BUTTON[1] + .12, .0001 + BUTTON[2] * .0 + .22, -DEEP, .02, 1)] + [(BIN[0] + .02, BIN[3] + .05, .10, -.3, .16, 0), (BIN[2] - .02, BIN[3] + .05, .10, -.3, .16, 0)]))
