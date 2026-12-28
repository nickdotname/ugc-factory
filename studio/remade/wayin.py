"""THE WAY IN: the board, the ball's own path to the middle, and what comes off when it is in. Everything is worked out here, before a frame is drawn.

A field of blocks behind three walls, one gap in each, one ball. Launches are tried until one gets through the first gap early, is lost in the
corridors for as long as the song needs, and breaks its first block on the drop (its speed is then trimmed by a few per cent, so it lands on the frame)."""
import ctypes, os, subprocess, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda a, t=ctypes.c_float: a.ctypes.data_as(ctypes.POINTER(t)); F = ctypes.c_float
GW, GH, C, BR = 42, 40, 24.0, 11.0                                              # cells across and down, a cell in px, the ball's radius
OX, OY = 36, 330                                                               # where the board sits on the 1080 x 1920 picture
PADY, PADW, LOW = 1056.0, 184.0, 1150.0                                        # the paddle's top and width, in the board's own px
Q = 12                                                                         # steps a frame
# which way in: for each wall (outside in) the side its gap is on and how far along (0..1). One entry an episode.
LEVELS = {'one': [('bottom', .30), ('top', .72), ('bottom', .55)],
          'long': [('bottom', .70), ('top', .20), ('left', .60)],
          'far': [('bottom', .85), ('left', .45), ('top', .40)]}


def lib():
    src = os.path.join(HERE, 'walls.c'); so = os.path.join(tempfile.gettempdir(), 'cq_walls_%d_%d.so' % (os.getuid(), int(os.path.getmtime(src))))
    if not os.path.exists(so): t = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
    return ctypes.CDLL(so)


def board(level):
    """(cells, rooms, gaps): cells 0 floor 1 wall 2 block; rooms 0 outside, 1 and 2 the corridors, 9 inside, 8 a gap."""
    g = np.zeros((GH, GW), np.uint8); room = np.zeros((GH, GW), np.uint8); gaps = []; d = 0
    for k, (side, at) in enumerate(LEVELS[level]):
        w, h = GW - 2 * d, GH - 2 * d; g[d:GH - d, d:GW - d] = 1; room[d:GH - d, d:GW - d] = 0; g[d + 1:GH - d - 1, d + 1:GW - d - 1] = 0; room[d + 1:GH - d - 1, d + 1:GW - d - 1] = (1, 2, 9)[k]
        if side in ('top', 'bottom'): i = d + 2 + int(at * (w - 6)); j = d if side == 'top' else GH - d - 1; c = [(j, i), (j, i + 1)]
        else: j = d + 2 + int(at * (h - 6)); i = d if side == 'left' else GW - d - 1; c = [(j, i), (j + 1, i)]
        gaps.append(c); d += 3
    d -= 2; g[d:GH - d, d:GW - d] = 2
    for c in gaps:
        for j, i in c: g[j, i] = 0; room[j, i] = 8
    return g, room, gaps


def find(level, drop, seed, first=(1.3, 2.6), second=(.40, .62), tries=60000, log=None):
    """The launch: drop = the frame of the first block. first = seconds it may take to the first gap; second = where in the wait the next one is."""
    L = lib(); g, room, gaps = board(level); best = None; r = np.random.default_rng(seed); steps = int(drop * Q * 1.12); out = np.zeros((steps + 8, 2), np.float32)
    for k in range(tries):
        a = -np.pi / 2 + r.uniform(-.9, .9); b = np.array([GW * C * r.uniform(.42, .58), PADY - BR - 1, np.cos(a), np.sin(a)], np.float32); b0 = b.copy(); fi = np.full(10, -1, np.int32); back = ctypes.c_int(0); s = 1.9; sd = int(r.integers(1, 2 ** 31)); gg = g.copy()
        e = L.lone(P(b), P(gg, ctypes.c_ubyte), P(room, ctypes.c_ubyte), GW, GH, F(C), F(BR), F(s), steps, F(PADY), F(PADW), F(LOW), ctypes.c_uint(sd), P(out), P(fi, ctypes.c_int), ctypes.byref(back))
        if e < 0: continue
        k_ = e / (drop * Q); t1, t2 = fi[1] / k_ / Q / 30, fi[2] / e
        if abs(k_ - 1) > .10: continue
        miss = (first[0] - t1 if t1 < first[0] else max(0, t1 - first[1])) + 6 * (max(0, second[0] - t2) + max(0, t2 - second[1])) + abs(k_ - 1)
        if best is None or miss < best[0]: best = (miss, k_, out[:e + 1].copy(), dict(first=round(float(t1), 2), second=round(float(t2 * drop / 30), 2), speed=round(float(k_), 3), tries=k), b.copy())
        if best[0] < .12: break
    if best is None: raise SystemExit(3)
    _, k_, path, facts, b = best
    # the path at whole twelfths of a frame, the last one on the drop
    t = np.linspace(0, len(path) - 1, drop * Q + 1); lo = np.floor(t).astype(int); u = (t - lo)[:, None]; path = path[lo] * (1 - u) + path[np.minimum(lo + 1, len(path) - 1)] * u
    return path.astype(np.float32), b, facts


def crowd(level, last, drop, n, seed, cap=360, speed=2.2, clear=3.4):
    """From the drop on: per frame the balls (x y vx vy), and for each block the frame it went and which way it was hit. The rate at which a block gives a ball is tuned until the field is empty `clear` seconds after."""
    L = lib(); best = None
    for give in (.15, .3, .5, .75, 1.0):
        g, room, _ = board(level); g0 = g.copy(); B = np.zeros((cap, 4), np.float32); m = 5; a = np.arctan2(*(np.array([GH * C / 2, GW * C / 2]) - last[[1, 0]])) + np.linspace(-1.1, 1.1, m); B[:m, 0], B[:m, 1], B[:m, 2], B[:m, 3] = last[0], last[1], np.cos(a), np.sin(a);  when = np.full(GW * GH, -1, np.int32); way = np.zeros((GW * GH, 2), np.float32); fr = []; left = []
        for f in range(drop, n):
            u = min(1.0, (f - drop) / 20.0); m = L.crowd(P(B), m, cap, P(g, ctypes.c_ubyte), GW, GH, F(C), F(BR), F(speed), Q, f, F(give), ctypes.c_uint(seed), P(when, ctypes.c_int), P(way), F(0)); fr.append(B[:m].copy()); left.append(int((g == 2).sum())); lost = (g0 == 2) & (g != 2) & (when.reshape(g.shape) < 0); when[lost.ravel()] = f; way[lost.ravel()] = (0, -1)          # two at once: a ball in a corner
        z = next((k for k, v in enumerate(left) if v == 0), None); miss = abs((z if z is not None else len(left) + left[-1]) - clear * 30)
        if best is None or miss < best[0]: best = (miss, fr, when, way, left, dict(give=give, empty=z and round(z / 30, 2), left=left[-1], balls=m))
    return best[1:]
