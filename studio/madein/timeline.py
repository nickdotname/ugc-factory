"""When everything happens in a `made` film, and where the camera is: numbers only, no Blender, so that the type can be set again without drawing again.
Times are seconds of the film; the song starts at song.start and every landing sits on a real drum hit (item.hit, seconds of the song)."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, '..', 'data', 'made'); FPS = 30; ER = 6371.0088


def ease(t, a, b): x = np.clip((t - a) / max(b - a, 1e-6), 0, 1); return x * x * x * (x * (6 * x - 15) + 10)


def forward(la, lo, lat0, lon0):
    a, b, p, q = math.radians(lat0), math.radians(lon0), np.radians(la), np.radians(lo); k = np.sqrt(2 / (1 + math.sin(a) * np.sin(p) + math.cos(a) * np.cos(p) * np.cos(q - b)))
    return ER * k * np.cos(p) * np.sin(q - b), ER * k * (math.cos(a) * np.sin(p) - math.sin(a) * np.cos(p) * np.cos(q - b))


class Film:
    def __init__(self, place):
        with open(os.path.join(DATA, place + '.json')) as f: self.S = S = json.load(f)
        g = S['song']; self.T0 = g['start']; self.items = S['items']; self.H = [i['hit'] - self.T0 for i in self.items]; self.name_hit = g['name_hit'] - self.T0; self.tip = g['roll_hit'] - self.T0; self.cover = g['cover'] - self.T0; self.dur = round((g['end'] - self.T0) * FPS) / FPS; self.n = round(self.dur * FPS); self.wide = self.H[-1] + 1.42
        self.towns = [np.array(forward(*i['at'], *S['centre'])) / 10 for i in self.items]; self.stand = [np.array(i.get('stand', t), float) for i, t in zip(self.items, self.towns)]; self.path()

    def stay(self, gap): return min(.66, gap * .54)                         # how long the camera stays with a thing

    # ---- the camera: where it looks, how far off, from which side, how steeply (degrees from straight down)
    def path(self):
        from scipy.interpolate import PchipInterpolator; from scipy.ndimage import gaussian_filter1d
        W = self.S['cams']; o = np.array(W['open'], float); w = np.array(W['wide'], float); K = [(-.7, *o), (.30, *(o + [0, 0, 0, .10, 2, 0]))]                  # x, y, z, log2 of the distance, side, tilt
        K += [(1.22, *(w + [0, 0, 0, .07, -9, 0])), (2.42, *(w + [0, 0, 0, -.07, 1, -1]))]
        for k, (i, h, s) in enumerate(zip(self.items, self.H, self.stand)):
            c = i['cam']; gap = (self.H[k + 1] if k + 1 < len(self.H) else h + 1.5) - h; d = math.log2(c.get('far', 31)); a = c.get('side', 0); z = c.get('z', 3.2); q = (s[0] + c.get('dx', 0), s[1] + c.get('dy', -1.6), z); t = c.get('tilt', 50); turn = c.get('turn', 7)
            K += [(h - .16, *q, d + .06, a - turn, t + 1), (h + self.stay(gap), *q, d - .06, a + turn, t - 1)]
        K += [(self.wide, *(w + [0, 0, 0, .05, -6, 1])), (self.cover + .4, *(w + [0, 0, 0, -.07, 7, -1]))]; K = np.array(K); f = PchipInterpolator(K[:, 0], K[:, 1:]); sub = 240; self.ts = np.arange(-.6, self.dur + .6, 1 / sub); P = f(np.clip(self.ts, K[0, 0], K[-1, 0])); self.P = gaussian_filter1d(P, .060 * sub, axis=0)

    def cam(self, t):
        """Eye, target and the three axes (right, up, back). After the paper has covered everything it is the opening again, a little earlier."""
        if t >= self.cover: t = t - self.dur
        x, y, z, d, a, tilt = (np.interp(t, self.ts, self.P[:, k]) for k in range(6)); d, a, tilt = 2 ** d, math.radians(a), math.radians(tilt); T = np.array([x, y, z]); b = np.array([math.sin(a) * math.sin(tilt), -math.cos(a) * math.sin(tilt), math.cos(tilt)]); r = np.array([math.cos(a), math.sin(a), 0.]); return T + b * d, T, np.stack([r, np.cross(b, r), b])

    def project(self, t, p, W=1080, H=1920, lens=50 / 36):
        e, _t, A = self.cam(t); q = A @ (np.asarray(p, float) - e); return W / 2 + q[0] / -q[2] * lens * W, H / 2 - q[1] / -q[2] * lens * W, -q[2]

    # ---- the landings
    def fall(self, k, t, long=.40):
        """Thing k at time t: None before it is in sight, else (offset from its place, lean, (sideways, up) stretch)."""
        i, x = self.items[k], t - self.H[k]
        if x < -long: return None
        if x < 0: u = 1 + x / long; q = 1 - u ** 1.9; a = math.radians(i['from']); return np.array([math.cos(a) * 17 * q, math.sin(a) * 17 * q, 25 * q]), .55 * q, (1 - .07 * u, 1 + .16 * u)
        hop = 1.15 * max(0., math.sin(math.pi * min(1, (x - .10) / .26))) if .10 < x < .36 else 0.; s = .30 * math.exp(-x * 9.) * math.cos(x * 24) - .10 * (math.exp(-(x - .36) * 13) * math.cos((x - .36) * 28) * -1 if x > .36 else 0) * -1
        s = float(np.clip(s, -.12, .30)) * min(1, x / .034 + .15); return np.array([0, 0, hop * .55]), 0., (1 + .45 * s, 1 - s)

    def lit(self, t): return ease(t, .92, 1.50) if t < self.cover else 0.
    def line(self, t): return ease(t, .78, 1.55) if t < self.cover else 0.
    def back(self, t): return ease(t, self.H[-1] + .70, self.wide)           # 1: everything seen together
