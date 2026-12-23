"""The crowd: a few hundred people with bodies of their own, dance moves as poses on the beat, and the capsules they are drawn with.

A pose is 19 numbers (P below): where the pelvis, the lean, the head, both hands and both feet are; elbows and knees are solved.
Hands are metres from their own shoulder (out, up, forward), feet from under their own hip. L is screen left.
Everything is an array over people, so four hundred of them cost a few milliseconds."""
import math
import numpy as np

REST = (.07, -.50, .06)


def P(px=0, drop=0, tw=0, lx=0, lf=0, hx=0, hn=0, L=REST, R=REST, l=(0, 0, 0), r=(0, 0, 0)):
    return np.array([px, drop, tw, lx, lf, hx, hn, *L, *R, *l, *r], np.float64)


def flip(p):
    q = p.copy(); q[[0, 2, 3, 5]] *= -1; q[7:10], q[10:13] = p[10:13], p[7:10]; q[13:16], q[16:19] = p[16:19], p[13:16]; return q


def two(*a): return list(a) + [flip(x) for x in a]


HIP = (.17, -.30, .02); X = (-.24, -.20, .24)
MOVES = {      # each: the pose it lands in on beat 0, 1, 2, ... of its cycle
    'pump': [P(0, .0, hn=.02, L=(.10, .50, .06), R=(.10, .50, .06)), P(0, .13, hn=-.03, L=(.22, .12, .24), R=(.22, .12, .24))] * 2,
    'fist': [P(-.05, .02, .25, .05, R=(.03, .51, .10), L=HIP), P(.03, .11, -.1, -.03, R=(.16, .10, .28), L=HIP)] * 2 + [flip(P(-.05, .02, .25, .05, R=(.03, .51, .10), L=HIP)), flip(P(.03, .11, -.1, -.03, R=(.16, .10, .28), L=HIP))] * 2,
    'clap': two(P(-.17, .04, -.2, -.08, L=(.34, -.06, .16), R=(.34, -.06, .16), r=(-.10, .10, 0)), P(-.10, .10, 0, -.02, hx=.03, L=(-.16, .10, .32), R=(-.16, .10, .32), l=(.05, 0, 0))),
    'twist': two(P(.06, .13, .75, .05, hx=-.03, L=(.10, -.16, .34), R=(.30, -.22, -.10), l=(.02, 0, .06), r=(.06, .02, -.06))),
    'disco': two(P(-.12, .03, -.3, -.14, hx=.06, R=(.36, .38, .08), L=HIP, r=(.12, 0, 0)), P(.05, .12, .35, .08, lf=.12, R=(-.34, -.36, .20), L=HIP)),
    'sway': [P(-.12, .03, 0, -.16, hx=-.05, L=(.16, .49, .02), R=(-.02, .52, .02)), flip(P(-.12, .03, 0, -.16, hx=-.05, L=(.16, .49, .02), R=(-.02, .52, .02)))],
    'swim': two(P(-.05, .05, .5, -.05, L=(-.05, .18, .46), R=(.20, -.30, -.16)), P(-.05, .12, .3, -.05, L=(.10, -.12, .46), R=(.24, .10, -.10))),
    'knees': two(P(-.04, .02, .2, .04, L=(.12, .10, .32), R=(.14, -.24, .10), l=(-.04, .40, .20)), P(0, .10, 0, 0, L=(.16, -.16, .22), R=(.16, -.16, .22))),
    'roof': [P(0, .01, hn=.03, L=(.12, .46, .10), R=(.12, .46, .10)), P(-.06, .12, 0, -.05, L=(.17, .16, .20), R=(.17, .16, .20)), P(0, .01, hn=.03, L=(.12, .46, .10), R=(.12, .46, .10)), P(.06, .12, 0, .05, L=(.17, .16, .20), R=(.17, .16, .20))],
    'cool': [P(-.03, .05, hn=-.05, hx=-.02, L=X, R=(-.22, -.24, .20)), P(.0, .0, hn=.03, L=X, R=(-.22, -.24, .20)), P(.03, .05, hn=-.05, hx=.02, L=X, R=(-.22, -.24, .20)), P(.0, .0, hn=.03, L=X, R=(-.22, -.24, .20))],
    'robot': two(P(0, .02, .3, 0, L=(.30, .22, .06), R=(.30, -.26, .06)), P(0, .06, .3, .10, hx=.05, L=(.30, -.26, .06), R=(.30, -.26, .06))),
    'lasso': [P(-.05, .04, .1, -.04, R=(.20, .46, .12), L=HIP), P(.02, .09, -.1, .03, R=(.02, .48, .22), L=HIP), P(.05, .04, -.1, .04, R=(-.14, .48, .05), L=HIP), P(-.02, .09, .1, -.02, R=(.04, .50, -.10), L=HIP)],
    'shimmy': two(P(-.07, .10, .45, -.10, lf=.10, L=(.26, -.14, .20), R=(.26, -.14, .20)), P(.07, .04, -.45, .10, lf=-.05, L=(.30, .02, .16), R=(.30, .02, .16))),
    'jack': [P(0, .0, L=(.30, .44, .04), R=(.30, .44, .04), l=(.26, 0, 0), r=(.26, 0, 0)), P(0, .12, L=(.05, -.46, .10), R=(.05, -.46, .10))] * 2,
    'kick': two(P(-.10, .02, .2, -.16, lf=-.16, L=(.34, .18, .10), R=(.30, -.10, .30), r=(-.04, .62, .52)), P(0, .15, L=(.18, .06, .24), R=(.18, .06, .24))),
    'bang': [P(0, .16, lf=.62, hn=-.10, L=(.10, -.34, .34), R=(.10, -.34, .34), l=(.12, 0, .1), r=(.12, 0, -.1)), P(0, .02, lf=-.12, hn=.05, L=(.20, .20, .20), R=(.20, .20, .20), l=(.12, 0, .1), r=(.12, 0, -.1))] * 2,
    'slide': two(P(-.34, .10, .3, -.20, L=(.38, .20, .05), R=(.10, .40, .15), r=(.34, 0, 0)), P(-.10, .02, 0, 0, L=(.12, -.10, .34), R=(.12, -.10, .34))),
    'spin': [P(0, .06, .3, L=(.42, .05, .05), R=(.42, .05, .05)), P(0, .02, -.2, L=(.05, .50, .05), R=(.05, .50, .05))] * 2,
}
AIR = [P(0, .02, L=(.34, .40, .05), R=(.34, .40, .05), l=(.42, .22, 0), r=(.42, .22, 0)), P(0, .10, lf=.1, L=(.28, .34, .1), R=(.28, .34, .1), l=(.04, .46, .22), r=(.04, .46, .22)), P(0, .02, .3, .12, L=(.05, .52, .05), R=(.36, -.16, .10), l=(.10, .50, .40), r=(.16, .06, -.34)),
       P(0, .04, lf=.45, L=(.10, .30, .42), R=(.10, .30, .42), l=(.02, .30, -.52), r=(.06, .34, -.50)), P(0, .0, -.5, -.18, L=(.40, .22, .0), R=(.05, .52, .10), l=(.62, .30, .10), r=(.10, .10, -.10)), P(0, .08, .4, L=(-.10, -.12, .34), R=(.34, -.02, .16), l=(.30, .12, .30), r=(.22, .40, -.30))]      # hanging in the air: star, tuck, hurdle, dive, kick, guitar
LIE = P(0, .70, lx=5.0, hx=.05, L=(.10, .20, .30), R=(.45, .05, .05), l=(.62, .02, .05), r=(-.80, .03, .12)); RIDE = P(0, .0, L=(.12, .46, .08), R=(.12, .46, .08), l=(.0, .34, .28), r=(.0, .34, .28))
NAMES = list(MOVES); KEYS = np.stack([np.stack([MOVES[n][k % len(MOVES[n])] for k in range(8)]) for n in NAMES])
JUMP = [P(0, .0, hn=.03, L=(.09, .51, .05), R=(.09, .51, .05)), P(0, .0, lx=.05, L=(.14, .46, .10), R=(.03, .53, .05)), P(0, .0, hn=.03, L=(.09, .51, .05), R=(.09, .51, .05)), P(0, .0, lx=-.05, L=(.03, .53, .05), R=(.14, .46, .10))]
STAND = P(0, .02)


def ease(u, d=.42):
    v = np.clip(u / d, 0, 1); return 1 - (1 - v) ** 3 * (1 - .9 * v * (1 - v) * 2)


class Crowd:
    def __init__(self, rng, aisle=.62, z0=3.55, z1=30.0, keep=(), cut=None):
        """keep: [(x, z, radius)] places left free for somebody with a part to play."""
        xs, zs, row = [], [], []; z = z0; k = 0
        while z < z1:
            half = min(.58 * z + 2.6, 15.); gap = .74 + .004 * z; x = aisle + .26 + (.36 if k % 2 else 0) * (aisle < .3) + rng.uniform(0, .12); side = []
            while x < half: side.append(x); x += gap * rng.uniform(.88, 1.16)
            other = aisle + .26 + rng.uniform(0, .12) if aisle > .3 else side[0] - gap
            while other < half: side.append(-other); other += gap * rng.uniform(.88, 1.16)
            for x in side: xs.append(x); zs.append(z + rng.uniform(-.13, .13)); row.append(k)
            z += .80 + .024 * z; k += 1
        x, z, row = map(np.array, (xs, zs, row)); ok = np.ones(len(x), bool)
        for a, b, r in keep: ok &= (x - a) ** 2 + ((z - b) * .8) ** 2 > r * r
        if cut: ok &= (z < cut[0]) | (z > cut[1])      # a corridor for the conga line
        self.x, self.z, self.row = x[ok], z[ok], row[ok]; self.rows = k; n = self.n = len(self.x); R = rng
        self.h = R.normal(1, .055, n).clip(.86, 1.12); self.w = R.normal(1, .10, n).clip(.80, 1.30); self.yaw = R.normal(0, .30, n) - np.arctan2(self.x, self.z + 6) * .5
        skin = np.array([(.86, .56, .40), (.74, .45, .30), (.55, .31, .19), (.36, .19, .11), (.22, .11, .07), (.92, .66, .52)]); self.skin = skin[R.integers(0, 6, n)]
        top = np.array([(.92, .90, .86), (.80, .78, .74), (.55, .55, .56), (.20, .20, .24), (.88, .74, .52), (.62, .50, .66), (.50, .66, .66), (.10, .10, .13)]); self.top = top[R.integers(0, 8, n)] * R.uniform(.85, 1.05, (n, 1))
        self.pants = np.array([(.10, .11, .17), (.07, .07, .09), (.24, .24, .30), (.34, .29, .24)])[R.integers(0, 4, n)]
        self.haircol = np.array([(.035, .025, .02), (.06, .035, .025), (.16, .08, .04), (.50, .33, .15), (.30, .10, .05), (.45, .45, .47)])[R.choice(6, n, p=[.34, .24, .18, .12, .08, .04])]
        self.hair = R.choice(8, n, p=[.24, .15, .17, .11, .09, .10, .08, .06])      # short, afro, long, bun, ponytail, cap, beanie, bald
        self.wear = R.choice(4, n, p=[.46, .20, .18, .16])                            # tee, long sleeves, dress, open jacket
        self.shade = R.random(n) < .10; self.hat = np.zeros(n, int)                    # sunglasses; 1 Santa, 2 elf
        sec = (np.floor(self.x / 3.6).astype(int) * 7 + np.floor(self.z / 5).astype(int) * 3) % 16; self.sec = sec; A_ = R.integers(0, len(NAMES), 16); B_ = R.integers(0, len(NAMES), 16); solo = R.random(n) < .4; self.m1 = np.where(solo, R.integers(0, len(NAMES), n), A_[sec]); self.m2 = np.where(solo, R.integers(0, len(NAMES), n), B_[sec])      # sections with a routine of their own, and people who never learned it
        self.high = R.random(n) < .3; self.air = R.integers(0, len(AIR), n); self.amp = R.uniform(.82, 1.14, n); self.off = R.uniform(-.05, .03, n); self.start = R.integers(0, 4, n) * 2; self.d = R.uniform(.34, .50, n); self.hop = R.uniform(.7, 1.25, n); self.breath = R.uniform(0, 6.28, n)

    def nearest(self, x, z): return int(np.argmin((self.x - x) ** 2 + (self.z - z) ** 2))

    def dance(self, phi, who=None):
        """Poses at each one's own clock phi (beats)."""
        i = np.arange(self.n) if who is None else np.asarray(who); f = np.asarray(phi, float) + self.off[i]; k = np.floor(f).astype(int); u = f - k; k = k + self.start[i]
        mv = lambda q: np.where((q // 8) % 2 == 0, self.m1[i], self.m2[i])
        a, b = KEYS[mv(k - 1), (k - 1) % 8], KEYS[mv(k), k % 8]; e = ease(u, self.d[i])[:, None]; p = a + (b - a) * e; p = STAND + (p - STAND) * self.amp[i, None]; p[:, 1] += .035 * np.exp(-u * 6); return p

    def jumping(self, phi, who=None):
        i = np.arange(self.n) if who is None else np.asarray(who); f = np.asarray(phi, float) + self.off[i]; k = np.floor(f).astype(int); u = f - k; J = np.stack(JUMP); k = k + self.start[i] // 2
        e = ease(u, .5)[:, None]; p = J[(k - 1) % 4] * (1 - e) + J[k % 4] * e; p[:, 1] += .16 * np.exp(-u * 9) + .10 * np.exp(-(1 - u) * 9)
        a = 4 * u * (1 - u); q = self.high[i] * a; air = np.stack(AIR)[self.air[i]]; p = p * (1 - q[:, None]) + air * q[:, None]; p[:, 14] += .12 * a; p[:, 17] += .12 * a; p[:, 15] -= .12 * a; p[:, 18] -= .12 * a; return p, (.38 + .30 * self.high[i]) * self.hop[i] * np.maximum(0, a - .10) / .90


def limbs(c, pose, jump, x=None, z=None, yaw=None, ground=None):
    """Joints in the world (x right, y up, z away) for poses (n, 19)."""
    x = c.x if x is None else x; z = c.z if z is None else z; yaw = c.yaw if yaw is None else yaw; n = len(x); s = c.h; cs, sn = np.cos(yaw), np.sin(yaw); g = 0 if ground is None else ground; O = np.zeros(n)
    W = lambda a, u, f: np.stack([x + s * (a * cs + f * sn), g + jump + s * u, z + s * (a * sn - f * cs)], 1)
    px, drop, tw, lx, lf, hx, hn = pose[:, :7].T; hip = .84 - drop; up = np.stack([lx, np.ones(n), lf], 1); up /= np.linalg.norm(up, axis=1, keepdims=True); pel = np.stack([px, hip, O - lf * .3], 1); che = pel + up * .47; hd = che + up * .245 + np.stack([hx, hn * .3, hn + .02], 1); J = {}
    def ik(a, b, l1, l2, pole):
        d = b - a; L = np.linalg.norm(d, axis=1, keepdims=True) + 1e-6; m = (l1 + l2) * .995; b = np.where(L > m, a + d / L * m, b); L = np.minimum(L, m); u = (b - a) / L; q = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = np.sqrt(np.maximum(l1 * l1 - q * q, 0)); p = pole - (pole * u).sum(1, keepdims=True) * u; p /= np.linalg.norm(p, axis=1, keepdims=True) + 1e-6; return a + u * q + p * h, b
    for q, t in ((-1, 'L'), (1, 'R')):
        o = 7 if q < 0 else 10; sh = che + np.stack([q * .186 * c.w * np.cos(tw), .0 * O - .015, q * .185 * np.sin(tw)], 1); ha = sh + np.stack([q * pose[:, o], pose[:, o + 1], pose[:, o + 2]], 1); el, ha = ik(sh, ha, .27, .25, np.stack([q * (.62 + O), -1. + O, -.35 + O], 1))
        o = 13 if q < 0 else 16; hp = pel + np.stack([q * .092 * c.w, O - .03, O], 1); fo = np.stack([q * (.115 + pose[:, o]), .075 + pose[:, o + 1], pose[:, o + 2]], 1); kn, fo = ik(hp, fo, .40, .39, np.stack([q * .28 + O, O, 1 + O], 1))
        toe = fo + np.stack([q * .045 + O, O - .025, .13 + O], 1)
        for nm, v in zip(('sh', 'el', 'ha', 'hp', 'kn', 'fo', 'toe'), (sh, el, ha, hp, kn, fo, toe)): J[nm + t] = v
    J.update(pel=pel, che=che, hd=hd, up=up); return {k: (W(v[:, 0], v[:, 1], v[:, 2]) if k != 'up' else v) for k, v in J.items()}, W, dict(pel=pel, che=che, hd=hd)
