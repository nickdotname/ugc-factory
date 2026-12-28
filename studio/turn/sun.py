"""The film of the script `sun`: one move, always after the same piece of light: out of the core of the Sun, past two planets, down through a
cloud into a street, against a curtain; the room behind it; the curtain opens at seven; out of the window and into the Sun again (the loop)."""
import numpy as np
from turn import body as B

V = B.V
RAMP = 'amber'


def orbs(seed=11):
    """The table of particles sun_core.glsl reads: 16 x 16 x 16 cells, each its offset in the cell and its size."""
    r = np.random.RandomState(seed); s = r.uniform(.19, .37, (16, 16, 16)); o = np.empty((16, 16, 16, 4), 'f4')
    for k in range(3): o[..., k] = s + r.uniform(0, 1, s.shape) * (1 - 2 * s)
    o[..., 3] = s; return o                                       # index [y][z][x]


def at(o, c): m = np.asarray(c, int) & 15; q = o[m[1], m[2], m[0]]; return np.asarray(c, 'f8') + q[:3], float(q[3])


def bounce(o, n, seed=5):
    """The way of the light: straight from one particle's skin to another's that it can see, n times. -> points (n+1, 3)"""
    r = np.random.RandomState(seed); c = V(8, 8, 8).astype(int); p0, s0 = at(o, c); d = V(.2, .3, -1); p = p0 + d / np.linalg.norm(d) * s0; out = [p]
    drift = V(.30, .12, -1.0); drift /= np.linalg.norm(drift)
    for _ in range(n):
        best = None
        for _t in range(60):
            q = c + r.randint(-2, 3, 3)
            if (q == c).all(): continue
            m, s = at(o, q); a = m + (p - m) / np.linalg.norm(p - m) * s; a = m + (a - m + r.normal(0, .12, 3)); a = m + (a - m) / np.linalg.norm(a - m) * s; v = a - p; L = np.linalg.norm(v)
            if L < .45 or L > 2.1 or np.dot(v, p - at(o, c)[0]) <= 0: continue
            ok = True
            for dx in range(-3, 4):
                for dy in range(-3, 4):
                    for dz in range(-3, 4):
                        k = c + V(dx, dy, dz).astype(int)
                        if (k == q).all(): continue
                        mm, ss = at(o, k); u = min(max(np.dot(mm - p, v) / (L * L), 0), 1)
                        if u > 1e-3 and np.linalg.norm(p + v * u - mm) < ss - 1e-6: ok = False; break
                    if not ok: break
                if not ok: break
            if ok:
                sc = np.dot(v / L, drift) + r.uniform(-.55, .55)
                if best is None or sc > best[0]: best = (sc, a, q)
        if best is None: break
        p, c = best[1], best[2]; out.append(p)
    return np.array(out)


def smooth(a, b, x): u = np.clip((x - a) / (b - a + 1e-9), 0, 1); return u * u * (3 - 2 * u)


def keys(t, ks):
    """A smooth path through [(time, value or vector)], no overshoot (pchip)."""
    from scipy.interpolate import PchipInterpolator
    ts = np.array([k[0] for k in ks], 'f8'); return PchipInterpolator(ts, np.array([np.atleast_1d(k[1]) for k in ks], 'f8'))(min(max(t, ts[0]), ts[-1]))


class Film:
    tail = 7.0                                                   # seconds after the song comes in

    def __init__(self, R):
        w = R.word; self.R = R; self.out = w(3, 'out'); self.merc = w(4, 'Mercury') + .22; self.ven = w(4, 'Venus') + .22; self.down = w(4, 'Down'); self.hit = w(5, 'curtain') + .12
        self.D = R.D; self.dur = self.D + self.tail; self.gone = self.D + 2.7
        self.o = orbs(); hops = max(10, int((self.out + 2) * 2.3)); self.path = bounce(self.o, hops)
        # slow at first (you see one hop), then faster and faster
        k = len(self.path) - 1; u = np.linspace(0, 1, k + 1); self.when = (self.out + .25) * (1 - (1 - u) ** 1.8); L = 0
        ts = np.arange(0, self.out + .5, 1 / 60); pos = np.array([[np.interp(t, self.when, self.path[:, j]) for j in range(3)] for t in ts]); s = pos.copy()
        for a in (.03, .03):                                    # the camera's own lag, both ways so it does not trail behind for good
            for i in range(1, len(s)): s[i] = s[i - 1] + (s[i] - s[i - 1]) * a
            for i in range(len(s) - 2, -1, -1): s[i] = s[i + 1] + (s[i] - s[i + 1]) * a
        self.ts, self.soft = ts, s
        self.hits = [('tick', float(t), .5 + .5 * i / k) for i, t in enumerate(self.when[1:-1])]
        self.sfx = self.hits + [('burst', self.out, 1), ('pass', self.merc, .7), ('pass', self.ven, .9), ('rush', self.down, 1), ('thud', self.hit, 1), ('hum', self.hit, self.D), ('rings', self.D, 1)]
        self.fast = [(self.out - .5, self.hit), (self.gone - .4, self.dur)]; self.shots = [(0, self.out), (self.out, self.down), (self.down, self.hit), (self.hit, self.gone), (self.gone, self.dur)]
        self.textures = dict(sun_core=dict(uOrbs=self.o.reshape(256, 16, 4)))

    def frame(self, t):
        """-> (shader, uniforms, look) for the time t."""
        if t < self.out: return self.core(t)
        if t < self.down: return self.space(t)
        if t < self.hit: return self.street(t)
        if t < self.gone: return self.room(t)
        return self.away(t)

    def core(self, t):
        p = V(*[np.interp(t, self.when, self.path[:, j]) for j in range(3)]); c = V(*[np.interp(t, self.ts, self.soft[:, j]) for j in range(3)])
        a = .5 + t * .16; back = keys(t, [(0, .62), (1.6, 1.0), (self.out - .6, 1.75), (self.out, .9)])[0]
        cam = c + V(np.sin(a) * .8, .32 + .15 * np.sin(t * .5), np.cos(a)) * back; tr = [p]
        for i in range(len(self.when) - 1, -1, -1):
            if self.when[i] < t: tr.append(self.path[i])
            if len(tr) > 7: break
        near = min(abs(t - x) for x in self.when); fl = 1 + 1.3 * np.exp(-near * 16)
        return 'sun_core', dict(uCam=cam, uTgt=c * .55 + p * .45, uFov=1.25, uRoll=.10 * np.sin(t * .4), uT=t, uA=smooth(self.out - .55, self.out, t) if t > .5 else .12 * (1 - smooth(0, .12, t)), uBead=(*p, .85 * fl), trail=tr), dict(focus=np.linalg.norm(cam - p), dof=1.0, gain=1.0)

    def space(self, t):
        z = keys(t, [(self.out, -6), (self.merc, 31.5), (self.ven, 72.5), (self.down, 121.4)])[0]; u = (t - self.out) / (self.down - self.out)
        cam = V(.25 * np.sin(t * .9), .1 + .12 * np.sin(t * .7), z); bd = V(.30 * np.sin(t * 2.3), -.15 + .16 * np.cos(t * 1.9), z + 5.0); bd = bd + (V(0, -.4, z + 5) - bd) * smooth(.7, 1, u)
        tr = [bd] + [V(.30 * np.sin((t - k * .035) * 2.3), -.15 + .16 * np.cos((t - k * .035) * 1.9), z + 5.0 - k * .75) for k in range(1, 7)]
        return 'sun_space', dict(uCam=cam, uTgt=V(0, -.25 * smooth(.6, 1, u), z + 9), uFov=1.35 - .25 * np.sin(np.pi * u), uRoll=.35 * u - .1, uT=t, uA=1., uB=max(1 - (t - self.out) / .35, 0) + smooth(self.down - .22, self.down, t), uBead=(*bd, .9), trail=tr), dict(focus=5, dof=0, gain=1.)

    def street(self, t):
        T0, T1 = self.down, self.hit; f = lambda s: T0 + (T1 - T0) * s
        P = [(f(0), (-13, 74, -92)), (f(.30), (-10, 47, -66)), (f(.50), (-6.5, 21, -42)), (f(.66), (-3.4, 16.0, -27)), (f(.79), (-1.6, 14.0, -14.5)), (f(.91), (-.25, 6.4, -5)), (f(1.0), (.02, 4.42, -.75))]
        Q = [(f(0), (2, 20, 10)), (f(.45), (3, 1, 6)), (f(.75), (.6, 4.2, 2)), (f(1), (0, 4.38, 2))]
        cam = keys(t, P); bt = min(t + .17, T1); bd = keys(bt, P[:-1] + [(T1, (.05, 4.38, .02))]); lead = V(0, -.5, 3) * (1 - smooth(.8, 1, (t - T0) / (T1 - T0))); bd = bd + lead
        tr = [bd] + [keys(max(bt - k * .03, T0), P[:-1] + [(T1, (.05, 4.38, .02))]) + lead for k in range(1, 6)]
        return 'sun_street', dict(uCam=cam, uTgt=keys(t, Q), uFov=1.15, uRoll=.22 * (1 - smooth(0, .8, (t - T0) / (T1 - T0))), uT=t, uA=.30, uB=1. - smooth(.45, .6, (t - T0) / (T1 - T0)), uC=max(0, 1 - (t - T0) / .3), uD=0., uBead=(*bd, .9), trail=tr), dict(focus=20, dof=0, gain=.85)

    def room(self, t):
        h, D, R = self.hit, self.D, self.R; get_up = R.line(9)[0] + .1; stood = get_up + 1.25; there = D - .62
        cam = keys(t, [(h, (.05, 1.42, .78)), (h + 1.1, (.12, 1.42, 1.3)), (R.line(6)[0] + .5, (.55, 1.20, 3.3)), (R.line(7)[1], (1.12, .98, 3.75)), (R.line(8)[1] + .1, (.48, .52, 3.72)), (R.line(9)[1], (.50, 1.16, 3.6)), (D, (.24, 1.36, 3.0)), (D + 1.5, (.34, 1.56, 2.2)), (D + 2.2, (.30, 1.66, 1.0)), (self.gone, (.05, 1.62, -.10))])
        tgt = keys(t, [(h, (.05, 1.42, 0)), (h + 1.2, (.03, 1.36, 0)), (R.line(6)[1] + 1, (-.14, .86, 1.4)), (R.line(7)[1], (-.16, .74, 1.4)), (R.line(8)[1] + .1, (-.36, .84, 1.5)), (D - .4, (.02, 1.30, .3)), (D + 1.4, (.0, 1.55, -1)), (self.gone, (-.4, 1.9, -3))])
        # the day goes by: Tuesday's sun across the floor, a night, and tomorrow's
        d0, d1, m0 = h + .9, R.line(8)[1] + .1, self.R.line(10)[0]
        day = np.clip((t - d0) / (d1 - d0), 0, 1); mins = 422 + day * 11 * 60; mins = mins if t < d1 else keys(t, [(d1, 1082), (m0 - .25, 419 + 720)])[0]
        if t >= m0 - .25: mins = 419
        if t >= D: mins = 420
        night = smooth(d1 - .5, d1 + .5, t); dawn = smooth(m0 - .8, D, t); uB = 1.0 * (1 - night) + .10 * night + dawn * .30 + 1.0 * smooth(D - .02, D + .5, t)
        az = -.95 + 1.75 * day; sun = V(np.sin(az), .52 + .22 * np.sin(np.pi * day), -np.cos(az)) if t < d1 + .5 else V(-.30, .34, -1.); sun = sun / np.linalg.norm(sun)
        # the person: on the floor against the bed, up, over to the curtain, both hands
        sit = B.pose((-.52, .15, 2.35), np.pi * .42, -.22, [(-.02, .08, 2.30), (.10, .08, 2.52)], [(-.12, .62, 2.20), (-.10, .62, 2.36)], .55 + .08 * np.sin(t * .8))
        up = B.pose((-.30, .92, 2.15), np.pi * .30, .05, [(-.36, .08, 2.08), (-.24, .08, 2.26)], None, .1); mid = B.pose((-.34, .55, 2.25), np.pi * .38, .75, [(-.16, .08, 2.20), (-.06, .08, 2.42)], [(-.30, .42, 1.95), (-.42, .44, 2.58)], .1)
        A, Z = V(-.30, 0, 2.15), V(0, 0, .72); yaw = np.pi * .30 * (1 - smooth(stood, stood + .5, t))
        if t < get_up: ps = sit
        elif t < stood: u = (t - get_up) / (stood - get_up); ps = B.mix(sit, mid, u / .5) if u < .5 else B.mix(mid, up, (u - .5) / .5)
        else:
            u = np.clip((t - stood) / (there - stood), 0, 1); reach = smooth(there - .15, there + .4, t); op = smooth(D - .03, D + .42, t); g = .10 + op * .58
            ps = B.walk(A, Z, u, yaw)
            if reach > 0: ps = B.mix(ps, B.pose((0, .92, .72), 0, .05 - .10 * op, [(-.10, .08, .74), (.10, .08, .70)], [(-g, 1.52 + .1 * op, .24 + .05 * op), (g, 1.52 + .1 * op, .24 + .05 * op)], -.05 - .1 * op), reach)
        ph = (1 - smooth(get_up - .3, get_up + .2, t)); phone = (-.09, .66, 2.27, .010 * ph * (1 + .25 * np.sin(t * 2.1) * np.sin(t * 5.3)))
        if D - .1 < t: cam = cam + V(.012 * np.sin(t * 23), .010 * np.sin(t * 29 + 1), 0) * np.exp(-(t - D + .1) * 4)
        return 'sun_room', dict(uCam=cam, uTgt=tgt, uFov=1.12, uRoll=0., uT=t, uA=smooth(D - .02, D + .45, t), uB=uB, uC=ps[1][0], uD=ps[1][2], uP=mins, uSun=sun, uSpot=np.exp(-(t - h) * 1.5), uBead=phone, J=ps[0]), \
            dict(focus=keys(t, [(h, .65), (R.line(6)[0], 2.2), (R.line(7)[1], 2.6), (R.line(8)[1] + .1, 2.0), (R.line(9)[1], 2.6), (D, 2.4), (self.gone, 6)])[0], dof=.45, gain=(1.25 + .9 * night * (1 - smooth(D - .6, D, t))) * (1 - .22 * smooth(D, D + .3, t)), flash=max(0, 1 - (t - h) / .12) * .8, out=smooth(self.gone - .3, self.gone, t))

    def away(self, t):
        g, e = self.gone, self.dur; u = (t - g) / (e - g); cam = keys(t, [(g, (.05, 4.5, -.4)), (g + .25 * (e - g), (-.8, 7.5, -8)), (g + .55 * (e - g), (-4.5, 16.5, -24)), (e, (-16, 27, -62))]); el = .20 + .05 * u; S = V(-.32, el, -1); S /= np.linalg.norm(S)
        tg = keys(t, [(g, cam + V(-.25, .05, -1) * 10)])if False else cam + (V(-.25, -.02, -1) * (1 - smooth(0, .45, u)) + S * smooth(0, .45, u)) * 10
        return 'sun_street', dict(uCam=cam, uTgt=tg, uFov=1.05 + 3.2 * smooth(.55, 1, u) ** 2, uRoll=-.12 * np.sin(u * 3), uT=t, uA=el, uB=0., uC=max(0, 1 - (t - g) / .35, smooth(.90, 1, u) * .9), uD=.35 + .75 * smooth(0, .6, u), uBead=(0, 0, 0, 0), trail=[]), dict(focus=30, dof=0, gain=.9)
