"""ONE RING LEFT: what happens in the tank, worked out before a frame is drawn. Every ring is on a peg but one. Presses are tried on the real
simulation (rings.c): each one before the last must bring the ring on to the tip of a peg and off it again; the last must put it on as the song
drops; then one more press takes them all off. Nothing is steered, only the presses are chosen, as a hand would."""
import ctypes, os, subprocess, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); P = lambda a, t=ctypes.c_float: a.ctypes.data_as(ctypes.POINTER(t))
W, D, HT, RM, RP = 4.05, 1.36, 10.2, .20, .17                                # half width, half depth, height of the water; the ring's and the peg's thickness (a ring's radius is 1)
PAR = np.array([W, D, HT, RM, RP, 5.6, 4.6, 1.55, 900, 9, .40], np.float32); PEGS = np.array([[-1.85, 0, 2.9], [1.85, 0, 3.7]], np.float32); ON = (3, 4)
HERO = sum(ON); SUB = 16


def lib():
    src = os.path.join(HERE, 'rings.c'); so = os.path.join(tempfile.gettempdir(), 'cq_rings_%d_%d.so' % (os.getuid(), int(os.path.getmtime(src) * 10)))
    if not os.path.exists(so): t = so + '.%d' % os.getpid(); subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', t, src, '-lm'], check=True); os.replace(t, so)
    return ctypes.CDLL(so)


def start(r):
    S = []
    for (x, z, h), k in zip(PEGS, ON): S += [[x + r.uniform(-.3, .3), RM + .02 + i * (2 * RM + .02), r.uniform(-.1, .1), r.uniform(-.05, .05), 1, r.uniform(-.05, .05)] + [0] * 6 for i in range(k)]
    return np.array(S + [[r.uniform(-.8, .8), 2.0, 0, .5, .8, .3, 0, 3, 0, 1, 0, 2]], np.float32)


class Tank:
    def __init__(self, seed): self.L = lib(); self.seed = seed; self.r = np.random.default_rng(seed)

    def go(self, st, jets, f0, f1):
        st = st.copy(); n = len(st); out = np.zeros((f1 - f0, n, 6), np.float32); j = np.array(jets[-12:], np.float32).reshape(-1, 5); self.L.run(P(PAR), len(PEGS), P(PEGS), len(j), P(j), n, P(st), f1 - f0, SUB, f0, P(out), ctypes.c_uint(self.seed)); return out, st

    def jet(self, f, lo=20, hi=34): r = self.r; return [f / 30, r.uniform(-.7, .7), r.uniform(-.07, .07), r.uniform(lo, hi), r.uniform(.22, .5)]


def on(o, h=None):
    """Per frame, which peg a ring is on (-1 none): its middle inside the hole's room and below the tip."""
    q = np.full(o.shape[0], -1)
    for k, (x, z, h) in enumerate(PEGS): q[(np.hypot(o[:, 0] - x, o[:, 2] - z) < 1 - RM + .05) & (o[:, 1] < h + .02) & (np.abs(o[:, 4]) > .35)] = k
    return q


def tip(o):
    """How near the ring itself comes to the tip of a peg, per frame."""
    a = np.linspace(0, 2 * np.pi, 24, endpoint=False); m = o[:, 3:6]; e = np.where(np.abs(m[:, 1:2]) < .9, [[0, 1, 0]], [[1, 0, 0]]); u = np.cross(m, e); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(m, u); p = o[:, None, :3] + np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None]; return np.min([np.linalg.norm(p - np.array([x, h, z]), axis=2).min(1) for x, z, h in PEGS], 0) - RM - RP


def story(seed, presses, land, last, n, tries=260, log=None):
    """presses: the frames the button is pressed on (the first may be before 0). land: the frame the ring goes on. last: the press that takes them all off."""
    T = Tank(seed); st = start(T.r); jets = []; film = []; f = presses[0]; facts = {'touch': []}; rings = range(HERO)
    keep = lambda o: all((on(o[:, k]) >= 0).all() for k in rings)
    for q, p in enumerate(presses):
        end = presses[q + 1] if q + 1 < len(presses) else last; best = None
        for _ in range(tries * (12 if end == last else 1)):
            j = T.jet(p); o, s = T.go(st, jets + [j], p, end); h = o[:, HERO]; w = on(h) >= 0
            if not keep(o): continue
            top = h[:, 1].max()
            if end != last:
                if w[8:].any() or top > HT - .8: continue
                d = tip(h); c = int((d < .06).sum()); near = np.abs(h[:, None, 0] - PEGS[None, :, 0]).min(1); s_ = 2.5 * min(c, 14) / 14 + min(top, 7.5) * .18 - .4 * abs(j[1]) - (h[-1, 1] < 1.2) * .1 - 1.2 * (top < 4.6)
            else:
                if not w[-1] or top < 5.4: continue
                k = np.nonzero(~w)[0][-1] + 1 + p
                if abs(k - land) > 26: continue                              # the film's clock is moved by what is left over
                s_ = -abs(k - land) * .06 + min(top, 7.5) * .1 + min(int((tip(h) < .06).sum()), 10) * .04
            if best is None or s_ > best[0]: best = (s_, j, o, s, end == last and k, c if end != last else 0, top)
            if end == last and abs(k - land) < 8: break
        if best is None: return None
        jets.append(best[1]); film.append(best[2]); st = best[3]; facts['touch'].append((int(best[5]), round(float(best[6]), 1)))
        if log: print('press', p, 'score %.2f' % best[0], facts['touch'][-1], 'land', best[4], flush=True)
        if end == last: facts['land'] = int(best[4])
    best = None
    for _ in range(60):                                                          # one more press: both sides of the jet, everything comes off
        r = T.r; js = [[last / 30 + d, x + r.uniform(-.2, .2), r.uniform(-.05, .05), r.uniform(40, 62), r.uniform(.35, .6)] for d, x in ((0, -1.7), (.05, 1.7), (r.uniform(.4, .7), r.uniform(-1, 1)))]; o, s = T.go(st, jets + js, last, n); off = sum(int((on(o[:, k]) < 0)[-12:].all()) for k in range(HERO + 1)); q = off + .1 * o[-1, :, 1].mean() + .1 * o[-1, :, 1].std()
        if best is None or q > best[0]: best = (q, js, o, off)
    jets += best[1]; film.append(best[2]); facts['off'] = best[3]; o = np.concatenate(film)[-presses[0]:] if presses[0] < 0 else np.concatenate(film); return o, jets, facts
