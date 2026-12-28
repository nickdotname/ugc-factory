"""The film of the script `slinky`: down a hanging slinky with the news that it has been let go; its last ring waits in the air in an airport, in a
car, in a supermarket, and there it gets there. Then the whole of it again with its average marked, and the way out by shopping cart."""
import numpy as np
from turn import body as B
from turn.sun import keys, smooth

V = B.V
RAMP = 'ice'
N, L0, CP, G = 40, 1.10, .0023, 9.81


def yn(n, L=L0): return L * (n / N) ** 2 + CP * n


def com(nf):
    """Height of the average of all of it over its bottom ring, when the turns above nf have closed up on each other."""
    n = np.linspace(0, N, 1601); y = np.where(n > nf, yn(nf) + CP * (n - nf), yn(n)); return float(y.mean())


_NF = np.linspace(0, N, 400); _COM = np.array([com(x) for x in _NF])
TC = float(np.sqrt(2 * (_COM[-1] - _COM[0]) / G))                 # seconds until the news is at the bottom: 0.26, measured ~0.3 on real ones


def front(s):
    """Turns the news has not reached s (real) seconds after the release: only gravity pulls on it, so the average falls g s^2 / 2."""
    return float(np.interp(_COM[-1] - .5 * G * s * s, _COM, _NF)) if s > 0 else float(N)


class Film:
    tail = 7.0

    def __init__(self, R):
        w = R.word; self.R = R; self.go = w(0, 'go') + .1; self.air = w(3, 'You') - .25; self.car = w(4, 'You') - .25; self.ais = w(5, 'Then') - .1; self.hit = w(6, 'there') + .05; self.D = R.D; self.dur = self.D + self.tail
        self.up0 = R.lines[7][0] - .15; self.up1 = R.lines[7][1] + .15; self.go2 = w(8, 'let') + .1; self.end2 = self.go2 + 1.5; self.slow = (self.hit - self.go) / TC
        self.land = self.hit + .34; self.fast = [(0, self.air), (self.D - .3, self.D + 5.5)]; self.cap_y = 1445; self.shots = [(0, self.dur)]; self.textures = {}; self.gap = .40
        self.note = (self.go, self.hit, 'slowed %d times' % int(round(self.slow, -1)))
        cross = [(self.go + s * self.slow) for s in np.interp(_COM[-1] - np.array([np.interp(k, _NF, _COM) for k in range(N - 1, -1, -1)]), [.5 * G * x * x for x in np.linspace(0, TC, 200)], np.linspace(0, TC, 200))]
        c2 = [self.go2 + (x - self.go) / self.slow * 1.5 / TC * .8 for x in cross]
        self.sfx = [('coil', float(x), .6 + .4 * i / N) for i, x in enumerate(cross)] + [('coil', float(x), .7) for x in c2[::2]] + [('tube', self.ais + .25 + .22 * i, 1 - .1 * i) for i in range(6)] + [('clang', self.land, .8), ('hum', self.ais, self.D), ('uncoil', self.up0, self.up1 - self.up0), ('clang', self.end2, .5), ('pass', self.car + .5, .6), ('pass', self.car + 1.2, .9), ('burst', self.D, .5), ('wheels', self.D - .4, (self.dur, 1.)), ('wheels', self.land + .4, (self.up0 + .5, .35))]

    def spring(self, t):
        """-> (turns not reached, height of the bottom ring)"""
        g = self.gap
        if t < self.go: return N, g
        if t < self.hit: return front((t - self.go) / self.slow), g
        if t < self.up0: u = (t - self.hit) / (self.land - self.hit); y = g * (1 - min(u, 1) ** 2); b = t - self.land; return 0., max(y, .03 * abs(np.sin(b * 9)) * np.exp(-b * 5) if b > 0 else 0)
        if t < self.go2: u = smooth(self.up0, self.up1, t); wob = .8 * np.sin((t - self.up1) * 9) * np.exp(-max(t - self.up1, 0) * 3) if t > self.up1 else 0; return N * np.sqrt(u) + min(wob, 0), g * smooth(self.up0, self.up0 + (self.up1 - self.up0) * .5, t)
        s = (t - self.go2) / 1.5 * TC / .8; nf = front(s)
        if s < TC: return nf, g
        q = (s - TC) * 1.0; v = G * TC; y = g - v * q - .5 * G * q * q; b = t - self.end2; return 0., max(y, 0)

    def frame(self, t):
        R, D = self.R, self.D; nf, yb = self.spring(t); S = V(0, yb, 0); L = L0; blk = yb + yn(nf); T = self
        lift = S + V(0, 0, 0)
        # one move: down the wire with the news, round the last ring, back out into the aisle, then after the cart
        P = [(0, (.050, 1.36, .105)), (T.go - .1, (.090, 1.46, .200)), (T.go + 1.2, (.140, 1.30, .270)), (R.line(1)[0] + .1, (.150, .66, .260)), (R.line(1)[0] + 1.1, (.02, .395, .190)), (R.line(2)[0], (-.09, .365, .190)), (R.line(2)[1] - .5, (-.110, .300, .165)), (T.air + .7, (-.170, .42, .260)), (T.car + .7, (-.05, .44, .285)), (T.ais + .1, (.10, .47, .34)),
             (T.ais + 1.6, (.34, .80, 1.15)), (T.hit, (.42, .98, 1.75)), (T.up0 - .5, (.30, 1.00, 2.10)), (T.up1 + .2, (.10, .95, 1.30)), (T.go2, (-.05, .92, 1.12)), (T.end2, (-.16, .84, 1.35)), (D - .1, (.02, 1.02, 2.0))]
        Q = [(0, (.0, 1.40, 0)), (T.go - .1, (0, 1.50, 0)), (T.go + 1.2, (0, 1.36, 0)), (R.line(1)[0] + .1, (0, .55, 0)), (R.line(1)[0] + 1.1, (0, .385, 0)), (R.line(2)[0], (0, .39, 0)), (R.line(2)[1] - .5, (0, .425, 0)), (T.air + .7, (0, .43, 0)), (T.car + .7, (0, .42, 0)), (T.ais + .1, (0, .44, 0)),
             (T.ais + 1.6, (-.10, .70, -.4)), (T.hit, (-.16, .82, -.8)), (T.up0 - .5, (-.12, .74, -.8)), (T.up1 + .2, (.02, .84, -.2)), (T.go2, (.0, .84, 0)), (T.end2, (-.04, .66, -.4)), (D - .1, (-.05, .95, -.8))]
        cam, tgt = keys(t, P), keys(t, Q); foc = np.linalg.norm(cam - V(0, np.clip(tgt[1], yb, blk + .1), 0))
        a, c, m = smooth(T.air - .2, T.air + .3, t), smooth(T.car - .15, T.car + .25, t), smooth(T.ais, T.ais + .4, t); M = V(1 - a, a * (1 - c), c * (1 - m), m)
        lit = 1.2 + 26 * smooth(T.ais + .1, T.ais + 1.9, t) ** 1.4; fl = .3 if .7 < t - T.hit < .79 or 1.5 < t - T.hit < 1.62 else 1.          # one tube stutters twice, no more
        # the cart rolls off by itself in the quiet; the person stands at the shelf with a box they came for
        ck = keys(t, [(T.hit, (.42, 0, -1.55)), (T.up0, (.36, 0, -1.02)), (T.go2, (.33, 0, -.98)), (D - 1.0, (.33, 0, -.98))]); pz = -1.75
        look = .25 * smooth(T.hit + .3, T.hit + 1.1, t); ps = B.pose((-.62, .92, pz), -np.pi * .5 + 1.0 * look, .04 + .10 * look, [(-.60, .08, pz + .1), (-.64, .08, pz - .1)], [(-.98, 1.22, pz + .12), None], .15 + .4 * look, twist=0)
        if t > R.lines[8][1] - .6:                                # over to the cart, hands on the bar
            u = np.clip((t - R.lines[8][1] + .6) / (D - .25 - R.lines[8][1] + .6), 0, 1); a0, a1 = V(-.62, 0, pz), V(ck[0], 0, ck[2] + .78); yaw = -np.pi * .5 + .25 + (np.pi * .5 + np.pi - .25 + .0) * 0; go = a1 - a0; ya = np.arctan2(go[0], -go[2]); yb_ = ya * (1 - smooth(.7, 1, u)); wk = B.walk(a0, a1, u, yb_, 5); ps = B.mix(ps, wk, u / .15); hb = [(ck[0] - .17, 1.02, ck[2] + .50), (ck[0] + .17, 1.02, ck[2] + .50)]; ps = B.mix(ps, B.pose((ck[0], .92, ck[2] + .78), 0, .12, None, hb, .05), smooth(.75, 1, u))
        sl, bend = S, (0., 0.)
        if t >= D - .1:                                           # and off: two pushes, then feet up on the rail
            s = t - D; z = -.98 - np.interp(s, [-.1, 0, .5, 1.0, 1.6, 2.2, 7.2], [0, .02, .35, 1.25, 3.0, 5.4, 26.0]); x = .33 * (1 - smooth(0, 2.0, s)) + .10 * np.sin(s * 1.3) * smooth(1, 2, s); ck = V(x, 0, z); bar = [(x - .17, 1.02, z + .50), (x + .17, 1.02, z + .50)]
            ph = s * 7.5; push = B.pose((x, .88, z + .86), 0, .38, [(x - .09, .08 + .12 * max(0, np.cos(ph)), z + .95 + .30 * np.sin(ph)), (x + .09, .08 + .12 * max(0, -np.cos(ph)), z + .95 - .30 * np.sin(ph))], bar, -.1)
            k = smooth(1.45, 1.95, s); sw = .10 * np.sin(s * 2.6); fly = B.pose((x + sw * .4, 1.01 + .02 * np.sin(s * 5), z + .74), 0, .26 - .34 * smooth(2.2, 3.4, s), [(x - .10, .27, z + .42), (x + .12 + .10 * smooth(3, 4, s), .27 + .25 * smooth(3, 4, s) * (.6 + .4 * np.sin(s * 3)), z + .44 + .55 * smooth(3, 4, s))], bar, -.30 * smooth(2.2, 3.4, s), side=sw)
            ps = B.mix(push, fly, k); c0 = keys(D - .1, P); e = self.tail
            off = keys(s, [(-.1, c0 - V(.33, 0, -.98)), (.8, (-.60, .90, 1.95)), (1.4, (-.88, .72, 1.05)), (2.0, (-.88, .58, .0)), (2.7, (-.55, .50, -1.30)), (4.2, (.45, .78, -1.60)), (5.3, (.30, .80, -1.00)), (6.1, (.16, .74, -.70)), (e, (.050, .70, .105 - .52))])
            tg = keys(s, [(-.1, keys(D - .1, Q) - V(.33, 0, -.98)), (.8, (0, .85, .3)), (1.4, (0, .85, .5)), (2.0, (0, .90, .5)), (2.7, (0, 1.0, .5)), (4.2, (0, 1.0, .5)), (5.3, (0, .80, -.3)), (6.1, (0, .74, -.52)), (e, (0, .74, -.52))])
            cam, tgt = ck + off, ck + tg; near = smooth(4.9, 5.9, s); foc = np.linalg.norm(cam - (ck + V(0, 1.0 - .26 * near, .6 * (1 - near) - .52 * near)))
            jig = .010 * (1 - near); cam = cam + V(jig * np.sin(t * 31), jig * np.sin(t * 37 + 1), 0)
            L = .42 + (L0 - .42) * smooth(4.6, 6.0, s); sl = ck + V(0, .93 - L - CP * N, -.52); nf = N; bend = (.10 * np.sin(s * 4.1) * (1 - near), .16 * np.sin(s * 3.3 + 1) * (1 - near)); M = V(near, 0, 0, 1 - near); lit = 60; fl = 1.
            if s < 1.4: sl = V(0, 0, 0); nf = 0; bend = (0, 0)
        dot = (0, 0, 0, 0); tr = []
        if self.up1 - .1 < t < D:
            y = lambda q: (lambda z: z[1] + com(z[0]))(self.spring(q)); k = smooth(self.up1 - .1, self.up1 + .4, t) * (1 - smooth(D - .5, D, t)); dot = (0, y(t), 0, 1.1 * k); tr = [V(0, y(max(t - .05 * j, self.up1)), 0) for j in range(8)]
        return 'slinky', dict(uCam=cam, uTgt=tgt, uFov=1.5 if t < D else 1.5 - .35 * smooth(0, 1.6, t - D) + .35 * smooth(4.9, 6, t - D), uRoll=.10 * np.sin(t * .35) * (1 - m) + (.05 * np.sin((t - D) * 2.6) if t > D + 1.5 else 0), uT=t, uS=sl, uL=L, uF=nf, uM=M, uLit=lit, uFlick=fl, uCart=ck, uBend=bend, uC=ps[1][0], uD=ps[1][2], J=ps[0], uBead=dot, trail=tr), \
            dict(focus=max(foc, .1), dof=(1.6 if t < T.ais else 1.6 - 1.2 * smooth(T.ais, T.ais + 1.5, t)) if t < D else .35 + 1.2 * smooth(4.9, 5.9, t - D), gain=1.0)
