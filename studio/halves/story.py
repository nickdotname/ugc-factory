"""What's really inside ice cream? One piece, one fixed camera, one unbroken shot: every cut halves the piece in ONE direction (left, right, flat), so three cuts make it a cube again, half the size.
The piece stays in the middle and swells back; its texture sits in its own coordinates, so it grows with it. at(t) -> all that draw.py needs. Lengths on screen: a cube is E wide."""
import numpy as np
E, START, FPS = 1.62, .06, 30                                 # a scoop is 6 cm
sm = lambda a, b, t: (lambda k: k * k * (3 - 2 * k))(np.clip((t - a) / (b - a), 0., 1.)); mix = lambda a, b, k: a + (b - a) * k
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
SLOW, FAST, CHANGE = .5, .25, 4.7                            # the first at once, then a cut a beat, then two (Fixation, 120 a minute)
def cuts(dur): t = [.2]; [t.append(t[-1] + (SLOW if t[-1] < CHANGE - 1e-6 else FAST)) for _ in range(400) if t[-1] < dur + 1]; return [x for x in t if x < dur + .6]
# which way each cut goes: (axis, side that leaves). Seen from the camera: -y right front, -x left front, +y left back, +x right back, +z up
TURN = [(1, -1), (0, -1), (2, 1), (1, 1), (0, 1), (2, 1), (1, -1), (0, -1), (2, 1), (1, -1), (0, 1), (2, 1), (1, 1), (0, -1), (2, 1), (1, 1), (0, 1), (2, 1)]          # the first two sides, then the far two: so the piece stays inside the scoop
way = lambda n: TURN[n % len(TURN)]
BUBBLES = 15                                                 # the cut from which it is a foam


class Film:
    def __init__(s, dur=8.):
        s.dur, s.N, s.cut = dur, round(dur * FPS), np.array(cuts(dur)); s.box = [(np.array([-1.32, -1.32, -.955]), np.array([1.32, 1.32, 1.12]))]          # the scoop's own box; 1 = 3 cm... its radius is about 1
        for n in range(len(s.cut)):
            lo, hi = [q.copy() for q in s.box[-1]]; a, side = way(n); m = (lo[a] + hi[a]) / 2 + (.0 if n > 2 else (.02, -.03, -.05)[n]); (hi if side > 0 else lo)[a] = m; s.box.append((lo, hi))
        s.goal = sum(s.box[-1]) / 2                          # where the last piece is: every world's textures are counted from here, so the numbers stay small
    def level(s, t): return int(np.searchsorted(s.cut, t + 1e-9, 'right'))
    def grow(s, n): lo, hi = s.box[n]; return E / (np.prod(hi - lo) ** (1 / 3)) if n else .74          # how much piece n is enlarged when it has settled
    def frame(s, t):
        """the enlargement and the middle of the kept piece: both glide, each cut's share over 0.45 s, still under way when the next one lands"""
        k = np.log(s.grow(0)); lo, hi = s.box[0]; c = (lo + hi) / 2; c[2] = lo[2]
        for n, tc in enumerate(s.cut, 1):
            if t < tc: break
            u = np.clip((t - tc) / .46, 0, 1); w = 1 - (1 - u) ** 2.4; lo, hi = s.box[n]; m = (lo + hi) / 2; m[2] = lo[2]; p0, q0 = s.box[n - 1]; m0 = (p0 + q0) / 2; m0[2] = p0[2]; k += w * (np.log(s.grow(n)) - np.log(s.grow(n - 1))); c = c + w * (m - m0)
        return float(np.exp(k)), c
    def pieces(s, t, tm):
        """[(corner, corner) on screen, corner in the piece's own coordinates, own units per screen unit]: the kept one first (at t, never smeared), then what is leaving (at tm)"""
        n = s.level(t); k, c = s.frame(t); lo, hi = s.box[n]; out = [((lo - c) * k, (hi - c) * k, lo, 1 / k)]
        for j in range(n, max(0, n - 3), -1):
            u = tm - s.cut[j - 1]
            if not 0 <= u < .62: continue
            a, side = way(j - 1); lo, hi = [q.copy() for q in s.box[j - 1]]; kl, kh = s.box[j]; (lo if side > 0 else hi)[a] = (kh if side > 0 else kl)[a]; k0, c0 = s.frame(s.cut[j - 1]); d = np.zeros(3); d[a] = side * (.10 + 1.6 * u + 9.5 * u * u) * sm(0, .03, u); out.append(((lo - c0) * k0 + d, (hi - c0) * k0 + d, lo, 1 / k0))
        return out
    # ---- the knife -------------------------------------------------------------------------------------------------
    def pose(s, j, d):
        """over cut j, d along the stroke (0: the edge is in the middle of the piece) -> place of the blade's middle, its axes (length towards the handle, edge, thickness)"""
        a, _ = way(j); th = .52
        if a == 2: L, Ed = unit([1, -1, .05]), unit([1, 1, 0]); mid = np.array([.0, .0, .80])
        else: h = np.array([1., 0, 0]) if a == 1 else np.array([0, 1., 0]); L = unit(h * np.cos(th) + [0, 0, np.sin(th)]); Ed = unit(h * np.sin(th) - [0, 0, np.cos(th)]); mid = np.array([0, 0, .85])
        return mid + Ed * (d - .42) + L * .35, np.stack([L, Ed, np.cross(L, Ed)], 1)
    def knife(s, t):
        up = lambda j: 1.50 if way(j)[0] == 2 else 1.36; down = .95; j = min(s.level(t), len(s.cut) - 1); i = max(j - 1, 0); a, b = s.cut[i], s.cut[j]
        if t < s.cut[0]: a = -9.
        st = .05                                             # 1.5 frames in, 2 frames out
        if b - t < st: return s.pose(j, mix(down, -up(j), (b - t) / st))
        if t - a < .066: return s.pose(i, mix(down, -up(i), sm(0, .066, t - a)))
        if a < 0: return s.pose(j, -up(j) - .12 * sm(.28, .08, b - t))
        g = b - a; k = sm(a + .066 + .10 * g, a + .066 + .10 * g + min(.17, .46 * g), t); (p, A), (q, B) = s.pose(i, -up(i)), s.pose(j, -up(j)); u, _, v = np.linalg.svd(mix(A, B, k)); R = u @ v; m = mix(p, q, k) + np.array([-.5, -.5, .55]) * np.sin(np.pi * k) * (0 if way(i)[0] == way(j)[0] else 1); return m, R
    def world(s, t):
        """how far the foam has come in (on the piece), and the colour of the room"""
        tc = s.cut[BUBBLES - 1] if len(s.cut) >= BUBBLES else 99.; return float(np.clip((t - tc - .10) / .30, 0, 1)), float(sm(tc + .12, tc + .92, t))
    def crumbs(s, t):
        """small bits that jump off the last two cuts: [(place, radius)]"""
        n = s.level(t); out = []
        for j in range(n, max(0, n - 2), -1):
            u = t - s.cut[j - 1]
            if u > .42: continue
            g = np.random.default_rng(j); a, side = way(j - 1)
            for _ in range(9):
                p = np.array([*g.uniform(-.75, .75, 2), g.uniform(.5, 1.6)]); p[a] = 0 if a < 2 else .8; v = g.normal(0, 1., 3) * [1.1, 1.1, .8] + [0, 0, 1.9]; v[a] += side * 1.2; q = p + v * u + np.array([0, 0, -5.5 * u * u])
                if q[2] > .02: out.append((q, g.uniform(.010, .026) * (1 - u / .5)))
        return out[:16]
    def size(s, t): return START / 2 ** (s.level(t) // 3)
