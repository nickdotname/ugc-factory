"""One crossing, 32 cars, four rules, really driven (crossing.c). Behind `crossing` (crossing_video.py).

  ring    a roundabout: give way to whoever is already on it
  lights  green for two arms at a time; left turns wait for the cars coming the other way
  stop4   everybody stops, whoever stopped first goes first; two that do not cross go together
  none    no signs: whoever gets there while the way is free goes, without stopping

The same 32 cars stand in the same places and want to go the same ways. They speed up, brake and keep their distance the same everywhere."""
import ctypes, hashlib, math, os, random, subprocess, tempfile
import numpy as np

RULES = ['ring', 'lights', 'stop4', 'none']; N, DT, DS = 32, .05, .25
LANE, BOX, UP, OFF = 2.0, 7.0, 110.0, 60.0                 # middle of a lane, half the crossing, how much road before and after it
OUT = 14.5                                                 # a car is through when it is this far from the middle
RR = 9.0                                                   # the ring's middle line


def lib():
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crossing.c'); so = os.path.join(tempfile.gettempdir(), 'crossing-%s.so' % hashlib.sha1(open(src, 'rb').read()).hexdigest()[:10])
    if not os.path.exists(so): t = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
    return ctypes.CDLL(so)


def bez(a, b, c, d, n=60): t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d


def way(turn, ring):
    """The way from the south arm, as points every DS: left, straight on or right. Also s of the line, of being clear, and of the ring."""
    P = lambda *q: np.float64(q)
    if not ring:
        k = .55; a = P(LANE, -BOX)
        mid = {1: np.linspace(a, P(LANE, BOX), 40), 2: bez(a, P(LANE, -BOX + 3.2), P(BOX - 3.2, -LANE), P(BOX, -LANE)), 0: bez(a, P(LANE, -BOX + 9 * k + 2), P(-BOX + 9 * k + 2, LANE), P(-BOX, LANE))}[turn]; o = {1: P(0, 1), 2: P(1, 0), 0: P(-1, 0)}[turn]
    else:
        a = P(LANE, -16.0); th0 = math.radians(-62); e = {2: 0.0, 1: math.pi / 2, 0: math.pi}[turn]; th1 = e - math.radians(28); o = P(math.cos(e), math.sin(e)); right = P(o[1], -o[0]); on = P(RR * math.cos(th0), RR * math.sin(th0)); off = P(RR * math.cos(th1), RR * math.sin(th1)); tn = lambda th: P(-math.sin(th), math.cos(th))
        end = o * 16.0 + right * LANE; mid = np.concatenate([bez(a, a + P(0, 3.6), on - tn(th0) * 2.6, on)[:-1], np.stack([RR * np.cos(np.linspace(th0, th1, 80)), RR * np.sin(np.linspace(th0, th1, 80))], 1)[:-1], bez(off, off + tn(th1) * 2.6, end - o * 3.6, end)])
    pts = np.concatenate([[a - P(0, UP)], mid, [mid[-1] + o * OFF]]); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]); s = np.arange(0, d[-1], DS); out = np.stack([np.interp(s, d, pts[:, 0]), np.interp(s, d, pts[:, 1])], 1)
    rs = [d[1 + int(np.argmin(np.hypot(*(mid - q).T)))] for q in (on, off)] if ring else [0, 0]; return out, UP - (.6 if not ring else .3), d[len(pts) - 2] + (1.5 if not ring else 0), rs


def ways(ring):
    W = [way(t, ring) for t in range(3)]; n = min(len(w[0]) for w in W); P = np.zeros((12, n, 2))
    for a in range(4):
        c, s = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)
        for t in range(3): P[a * 3 + t] = W[t][0][:n] @ np.array([[c, s], [-s, c]])
    f = lambda k: np.array([W[w % 3][k] for w in range(12)], float); line, clear, r0, r1 = f(1), f(2), np.array([W[w % 3][3][0] for w in range(12)], float), np.array([W[w % 3][3][1] for w in range(12)], float)
    V = np.full((12, n), 11.5)
    for w in range(12):
        lo, hi = int(line[w] / DS), int(clear[w] / DS); V[w, lo:hi] = 6.4 if ring else {0: 6.6, 1: 11.5, 2: 5.2}[w % 3]
        for k in range(n - 2, -1, -1): V[w, k] = min(V[w, k], math.sqrt(V[w, k + 1] ** 2 + 2 * 3.0 * DS))
    C = np.zeros((12, 12), np.int32)
    for i in range(12):
        for j in range(12):
            if i // 3 != j // 3: a, b = P[i, int(line[i] / DS):int(clear[i] / DS) + 4], P[j, int(line[j] / DS):int(clear[j] / DS) + 4]; C[i, j] = np.hypot(a[:, None, 0] - b[None, :, 0], a[:, None, 1] - b[None, :, 1]).min() < 2.3
    return P, V, line, clear, C, r0, r1
_W = {}


def cars(seed):
    r = random.Random(seed); way_, start, lag = [], [], []
    for a in range(4):
        d = 9.0 + r.uniform(0, 5)
        for k in range(N // 4): way_.append(a * 3 + r.choices((0, 1, 2), (15, 60, 25))[0]); start.append(UP - d); lag.append(0.0); d += r.uniform(6.6, 8.6)
    return np.array(way_, np.int32), np.array(start), np.array(lag)


def drive(rule, seed, secs=110, green=14.0):
    ring = rule == 'ring'
    if ring not in _W: _W[ring] = ways(ring)
    P, V, line, clear, C, r0, r1 = _W[ring]; w, st, lag = cars(seed); K = int(secs / DT); out = np.zeros((K, N), np.float32); done = np.zeros(N, np.float32); sig = np.zeros(K, np.float32)
    if ring: st = st.copy()
    p = lambda a: a.ctypes.data_as(ctypes.c_void_p); PX, PY = np.ascontiguousarray(P[..., 0]), np.ascontiguousarray(P[..., 1])
    lib().run(RULES.index(rule), P.shape[1], p(PX), p(PY), p(V), p(line), p(clear), p(C), p(r0), p(r1), N, p(w), p(st), p(lag), K, p(out), p(done), p(sig), ctypes.c_double(green))
    far = np.hypot(P[..., 0], P[..., 1]) > OUT; gone = [int(line[q] / DS) + int(far[q, int(line[q] / DS) + 24:].argmax()) + 24 for q in range(12)]      # through: the same distance from the middle for every rule
    through = np.array([(out[:, i] > gone[w[i]] * DS).argmax() * DT if (out[:, i] > gone[w[i]] * DS).any() else np.inf for i in range(N)])
    return dict(s=out, way=w, P=P, through=through, last=float(through.max()), sig=sig)


def touch(R):
    """The closest two cars' middles lines ever come (m), as a check that nobody drives through anybody."""
    P, w, s = R['P'], R['way'], R['s']; best = 99
    for k in range(0, len(s), 4):
        q = [[P[w[i], int(max(0, s[k, i] + o) / DS)] for o in (-1.4, 0, 1.4)] for i in range(N) if s[k, i] < P.shape[1] * DS - 26]
        if len(q) < 2: continue
        q = np.array(q); d = np.hypot(q[:, None, :, None, 0] - q[None, :, None, :, 0], q[:, None, :, None, 1] - q[None, :, None, :, 1]).min((2, 3)); np.fill_diagonal(d, 99); best = min(best, d.min())
    return best


if __name__ == '__main__':
    import collections
    T = {r: [] for r in RULES}
    for sd in range(20):
        for r in RULES: R = drive(r, sd); T[r].append((round(R['last'], 1), int(np.isinf(R['through']).sum()), round(touch(R), 1) if sd < 4 else None))
    for r in RULES: print(r, T[r])
    print(collections.Counter(min(RULES, key=lambda r: T[r][k][0]) for k in range(20)))
