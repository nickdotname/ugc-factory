"""The run itself, before anything is drawn: where one marble is at every moment, so that it is where a hit of the song is when the hit comes.

Centimetres and seconds. Nothing is steered: on the bars and the cups the marble flies free from hit to hit (so where the next bar has to stand
follows from the song), and on a track the track's HEIGHT follows from how fast the marble goes (a rolling ball: 7/10 v^2 + g z, less what rubbing takes).

The song: Won't Be the Same Again from 12.209 s, counted in eighths of .21428 s from there. Its loud ones are the odd ones. A hush at 64-68, then
69 (the marble leaves the ramp) and 71 (the biggest hit so far: it lands on the button and the gate opens)."""
import numpy as np
T0, E8, G = 12.209, .214281, 500.0
LAND, END = 71, 103
T = lambda n: n * E8
R = 1.0
SR = 960                                     # steps a second of everything below


def smooth(k): k = np.clip(k, 0, 1); return k * k * (3 - 2 * k)


def keys(t, K):
    """A monotone smooth curve through [(t, v), ...]."""
    from scipy.interpolate import PchipInterpolator
    a = np.array(K, float); return PchipInterpolator(a[:, 0], a[:, 1])(np.clip(t, a[0, 0], a[-1, 0]))


class Run:
    def __init__(s):
        s.hits = []                            # dict(n, kind, p, d, ...): things that are struck
        s.tracks = []                          # dict(P, side, up, kind)
        s.t, s.p, s.roll = [], [], []
        # the last jump first, because everything stands on where it lands
        s.button = np.array([22., 62., 15.0]); vx, vz = 55., 50.; tf = T(LAND) - T(69)
        lip = s.button + [0, -vx * tf, -(vz * tf - G * tf * tf / 2)]; s.lip = lip
        # backwards from the lip up the ramp to the crest
        th0, thm, ds = np.arctan2(vz, vx), -np.radians(37), .02; v = np.hypot(vx, vz); a = 0.; ys, zs, vs = [lip[1]], [lip[2]], [v]; mu = .012; hold = None; y, z = lip[1], lip[2]; time = [0.]; bend, flat = 15., 9.
        need = lambda th, w: w * w + 2 * ds * G * (np.sin(th) + mu) / 1.4
        while True:                            # v^2 going backwards: uphill behind us means it was faster there
            if a < bend: th = th0 + (thm - th0) * smooth(a / bend)
            else:
                if hold is None and v * v < 6.0 ** 2 + 2 * G * flat * .5 * abs(np.sin(thm)) / 1.4: hold = a
                th = thm if hold is None else thm * (1 - smooth((a - hold) / flat))
            y -= np.cos(th) * ds; z -= np.sin(th) * ds; w2 = need(th, v); v = np.sqrt(max(w2, 25.)); a += ds; ys.append(y); zs.append(z); vs.append(v); time.append(time[-1] + ds / v)
            if hold is not None and a >= hold + flat: break
        tc = T(69) - time[-1]; s.tc = tc; back_t = T(69) - np.array(time)[::-1]; crest = np.array([lip[0], y, z]); vc = v; s.crest = crest
        jump = dict(t=back_t, P=np.stack([np.full(len(ys), lip[0]), ys[::-1], zs[::-1]], 1))
        # the roll from the last cup to the crest: 1.5 turns down and a climb. How fast it goes is chosen, how high it is follows
        tt = np.arange(T(48), tc, 1 / SR); V = keys(tt, [(T(48), 29), (T(50), 36), (T(54), 41), (T(58), 42), (T(61), 32), (T(64), 14), (tc, vc)]); S_ = np.r_[0, np.cumsum((V[1:] + V[:-1]) / 2 / SR)]; r = 11.; arc = 3 * np.pi * r
        L = S_[-1]; rest = L - arc; front = 4.0; tail = rest - front; mu4 = np.where(S_ < arc + front, .085, .012); los = np.r_[0, np.cumsum(np.diff(S_) * mu4[1:])]; Z = -(.7 * (V ** 2 - V[-1] ** 2) / G) + (los[-1] - los) + crest[2]
        y0 = crest[1] - tail; P = np.empty((len(tt), 3)); P[:, 2] = Z; a = S_ - front; cx = 22 + r
        m = a < 0; P[m, 0] = cx + r; P[m, 1] = y0 - a[m]
        m = (a >= 0) & (a < arc); th = a[m] / r; P[m, 0] = cx + r * np.cos(th); P[m, 1] = y0 - r * np.sin(th)
        m = a >= arc; P[m, 0] = 22; P[m, 1] = y0 + a[m] - arc
        s.track4 = dict(t=tt, P=P, cut=arc + front, S=S_)
        # the cups: free flight from hit to hit, heading -y
        v3, h3 = 29., 1.45; c3 = [P[0] + [0, v3 * E8 * (48 - n), h3 * (48 - n)] for n in range(33, 49)]; s.c3 = c3
        fall = 4.2; tf3 = np.sqrt(2 * fall / G); end2 = c3[0] + [0, v3 * tf3, fall]
        # the first track, half a turn, from the last bar to the end over the cups
        tt = np.arange(T(17), T(33) - tf3, 1 / SR); v1 = 23.; V = keys(tt, [(T(17), v1), (T(21), 30), (T(27), 33), (T(33) - tf3, v3)]); S_ = np.r_[0, np.cumsum((V[1:] + V[:-1]) / 2 / SR)]; r = 22.; arc = np.pi * r; mu2 = .035; Z = -(.7 * (V ** 2 - V[-1] ** 2) / G) + mu2 * (S_[-1] - S_) + end2[2]
        a2 = S_[-1] - arc; lead = 10.; tail = a2 - lead; yc = end2[1] + tail; P2 = np.empty((len(tt), 3)); P2[:, 2] = Z; a = S_ - lead; cx = end2[0] - r
        m = a < 0; P2[m, 0] = cx - r; P2[m, 1] = yc + a[m]
        m = (a >= 0) & (a < arc); th = a[m] / r; P2[m, 0] = cx - r * np.cos(th); P2[m, 1] = yc + r * np.sin(th)
        m = a >= arc; P2[m, 0] = cx + r; P2[m, 1] = yc - (a[m] - arc)
        # the bars: heading +y
        h1 = 1.6; c1 = [P2[0] - [0, v1 * E8 * (17 - n), -h1 * (17 - n)] for n in range(-6, 18)]; s.c1 = c1
        # all of it on one clock
        F = []
        for i, n in enumerate(range(-6, 17)): F.append((T(n), T(n + 1), 'fly', c1[i], [0, v1, G * E8 / 2 - h1 / E8]))
        F.append((T(17), T(33) - tf3, 'roll', tt, P2)); F.append((T(33) - tf3, T(33), 'fly', end2, [0, -v3, 0]))
        for i, n in enumerate(range(33, 48)): F.append((T(n), T(n + 1), 'fly', c3[i], [0, -v3, G * E8 / 2 - h3 / E8]))
        F.append((T(48), tc, 'roll', s.track4['t'], s.track4['P'])); F.append((tc, T(69), 'roll', jump['t'], jump['P'])); F.append((T(69), T(LAND), 'fly', lip, [0, vx, vz]))
        s.F = F; s.track2 = dict(t=tt, P=P2); s.jump = jump
        # after it lands: up off the button once and down into its dish, still, then the dish tips and it goes down the pipe
        b = s.button; u = 62.; t1 = T(LAND); d1 = 2 * u / G; F.append((t1, t1 + d1, 'fly', b, [0, 0, u])); u2 = 24.; F.append((t1 + d1, t1 + d1 + 2 * u2 / G, 'fly', b, [0, 0, u2])); s.rest = t1 + d1 + 2 * u2 / G
        s.tip = T(99)
        s.clock = np.arange(T(-6), T(END) + .6, 1 / SR); s.pos = np.array([s.at(t) for t in s.clock])

    def at(s, t):
        for a, b, k, *q in s.F:
            if a <= t < b:
                if k == 'fly': u = t - a; return np.array(q[0], float) + np.array(q[1], float) * u + [0, 0, -G * u * u / 2]
                return np.array([np.interp(t, q[0], q[1][:, j]) for j in range(3)])
        b = s.button
        if t < s.tip: return b + [0, 0, -.55 * smooth((t - T(LAND)) / .05)]
        # out of the dish, to the camera's side, and into the pipe's mouth (EXIT), sliding down it
        u = t - s.tip; a0 = 60.; L = s.exit_path(); d = .5 * a0 * u * u + 3 * u; return np.array([np.interp(d, L[0], L[1][:, j]) for j in range(3)])

    def exit_path(s):
        if not hasattr(s, '_ex'):
            b = s.button + [0, 0, -.55]; q = np.array([b, b + [0, -2.5, -.1], b + [0, -5, -.9], b + [0, -9, -2.6], b + [0, -14, -4.7], b + [0, -30, -10.5], b + [0, -60, -21]]); from scipy.interpolate import PchipInterpolator, CubicSpline
            k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; g = np.linspace(0, k[-1], 800); p = np.stack([PchipInterpolator(k, q[:, j])(g) for j in range(3)], 1); s._ex = (np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))], p)
        return s._ex

    def P(s, t): return np.stack([np.interp(t, s.clock, s.pos[:, j]) for j in range(3)], -1)


if __name__ == '__main__':
    r = Run(); print('crest %.2f s = eighth %.2f, z %.1f, %s' % (r.tc, r.tc / E8, r.crest[2], r.crest)); print('lip', r.lip)
    for n in (-1, 0, 16, 17, 33, 47, 48, 60, 64, 66, 69, 71, 100): print(n, r.P(np.array(T(n))).round(1))
    v = np.linalg.norm(np.diff(r.pos, axis=0), axis=1) * SR; print('fastest', v.max(), 'jumps', np.abs(np.diff(r.pos, axis=0)).max())
