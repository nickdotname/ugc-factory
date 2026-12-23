#!/usr/bin/env python3
"""A wind turbine in silhouette at dusk: is it facing you, or facing away? Both are right (@rotation.illusions, style `turbine`).

    python studio/turbine_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/turbine_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

The oldest turning illusion on record is a windmill against the evening sky, whose sails seemed to change direction
(Sinsteden, 1860). A rotor turned away from you is an ellipse; as a black shape it gives no clue which side is near, so
"facing you, turning clockwise" and "facing away, turning anticlockwise" are the very same picture. The page's winners are
all of that kind (cloud, shadow, ames, walker) but they are objects on black; this one is a place.

Nothing is faked: one rigid rotor, one constant speed, orthographic (tests/test_onewait.py checks that the two readings give the
same blades). The words suggest one reading, then on a bar line the other, which is when most people see it swap.
Knobs: scene (the subject: dusk, field, sea, snow, night), rotor (three blades, or a four-sailed mill), yaw."""
from onewait import *

SCENES = {   # sky from the top down, the sun or moon (colour, x, y, r), ground tones far to near
    'dusk': ([(34, 24, 74), (136, 52, 112), (246, 120, 84), (255, 206, 120)], ((255, 236, 180), 700, 1290, 74), [(128, 62, 92), (74, 34, 66), (22, 12, 30)]),
    'field': ([(40, 92, 150), (116, 176, 200), (250, 214, 150), (255, 236, 180)], ((255, 250, 220), 330, 1240, 66), [(150, 150, 110), (92, 98, 60), (22, 30, 18)]),
    'sea': ([(12, 40, 72), (24, 96, 128), (96, 184, 180), (240, 230, 180)], ((255, 244, 206), 640, 1330, 84), [(50, 110, 124), (24, 66, 88), (6, 22, 36)]),
    'snow': ([(96, 104, 160), (170, 150, 196), (246, 190, 190), (255, 226, 206)], ((255, 246, 236), 760, 1230, 60), [(196, 190, 220), (150, 146, 190), (62, 60, 98)]),
    'night': ([(6, 8, 26), (14, 24, 60), (36, 56, 108), (92, 104, 150)], ((240, 240, 226), 300, 600, 62), [(30, 40, 76), (18, 24, 52), (6, 8, 20)])}
HUB = (540, 800); R = 372


def blades(kind, th, yaw):
    """The rotor's outline as polygons, on the screen, seen from far away: the turn, then the yaw squeezes x."""
    c = math.cos(yaw); out = []; n = 3 if kind == 'three' else 4
    for k in range(n):
        a = th + 2 * math.pi * k / n; u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        if kind == 'three': shp = [[(.02, .026), (.10, .034), (.24, .040), (.5, .026), (.8, .014), (1, .004), (1, -.004), (.8, -.012), (.5, -.018), (.24, -.020), (.10, -.020), (.02, -.024)]]     # a little fuller on one edge, as they are
        else: shp = [[(0, .014), (1, .010), (1, -.010), (0, -.014)]] + [[(.2 + .1 * j, .010), (.292 + .1 * j, .010), (.292 + .1 * j, .15), (.2 + .1 * j, .15)] for j in range(8)] + [[(.2, .15), (1, .15), (1, .168), (.2, .168)]]
        out += [np.array([((r * u[0] + w * v[0]) * c, r * u[1] + w * v[1]) for r, w in s]) for s in shp]
    return out


class Video(Base):
    STYLE, SECS = 'turbine', (10, 15)

    def plan(self, r):
        self.scene = K.pick('scene', sorted(SCENES), r); self.rotor = K.pick('rotor', ['three', 'three', 'mill'], r); self.yaw = math.radians(float(K.pick('yaw', ['56', '62'], r)))
        self.way = r.choice([-1, 1]); sky, sun, gr = SCENES[self.scene]; s = self.seed
        y = np.linspace(0, 1, 1420) * (len(sky) - 1); i0 = np.minimum(y.astype(int), len(sky) - 2); f = (y - i0)[:, None]; S = np.array(sky, np.float32)
        img = np.zeros((H, W, 3), np.float32); img[:1420] = (S[i0] * (1 - f) + S[i0 + 1] * f)[:, None]; img[1420:] = S[-1]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); c, sx, sy, sr = sun; d = np.hypot(xx - sx, yy - sy)
        img += np.array(c, np.float32) * (np.exp(-d / 210) * .34)[..., None]
        # long flat clouds
        cl = cv2.resize(noise(H, W // 7, 20, s + 1), (W, H)); cl2 = cv2.resize(noise(H, W // 4, 9, s + 2), (W, H)); m = np.clip(cl * .8 + cl2 * .4 - .55, 0, 1.2) * np.exp(-((yy - 900) / 420) ** 2)
        img += (np.array(c, np.float32) * .8 - img * .35) * (m * .3)[..., None]
        if self.scene == 'night':
            g = np.random.default_rng(s)
            for _ in range(240): cv2.circle(img, (int(g.uniform(0, W)), int(g.uniform(0, 1150) ** 1)), int(g.choice([1, 1, 2])), tuple(float(v) for v in (g.uniform(120, 250),) * 3), -1, cv2.LINE_AA)
        a = np.clip(sr + .5 - d, 0, 1)[..., None]; img = img * (1 - a) + np.array(c, np.float32) * a
        self.back = np.clip(img, 0, 255).astype(np.uint8); self.ground = []
        for k, col in enumerate(gr):
            y0 = 1310 + 62 * k; ln = y0 + (np.zeros(W) if self.scene == 'sea' else noise(3, W, 170 - 40 * k, s + 5 + k)[1] * (26 + 5 * k)) + (0 if self.scene != 'field' or k < 2 else -np.abs(noise(3, W, 2, s)[1]) * 7)
            self.ground.append((np.array(list(zip(range(W), ln)) + [(W, H), (0, H)], np.float32), col, ln))
        self.small = [(170, 1130, 92), (884, 1090, 112), (330, 1218, 56), (770, 1226, 50)] if self.rotor == 'three' else [(884, 1200, 62), (180, 1236, 46)]
        # one constant speed, a whole number of blade steps in the video, so the last frame meets the first; about one turn in 3.2 s
        nb = 3 if self.rotor == 'three' else 4; steps = max(1, round(self.n / FPS / 3.2 * nb)); self.w = self.way * 2 * math.pi * steps / nb / self.n
        self.swap = min(self.bars, key=lambda f: abs(f - .46 * self.land)); self.last = min([b for b in self.bars if b > self.swap] or [self.land], key=lambda f: abs(f - .8 * self.n))
        self.facts = dict(steps=steps, swap=round(self.swap / FPS, 2)); self.near = tuple(max(0, int(v * .55)) for v in gr[-1])

    def angle(self, i): return .5 + self.w * i

    def turbine(self, o, x, y, R_, i, col, yaw):
        P = lambda q: np.round(np.asarray(q) * 16).astype(np.int32); foot = 1500 if R_ > 200 else 1400; w0, w1 = R_ * .022, R_ * .05
        if self.rotor == 'mill': w0, w1 = R_ * .19, R_ * .32; foot = min(foot, y + R_ * 1.55)
        cv2.fillPoly(o, [P([(x - w0, y), (x + w0, y), (x + w1, foot), (x - w1, foot)])], col, cv2.LINE_AA, 4)
        if self.rotor == 'mill': cv2.ellipse(o, (int(x * 16), int(y * 16)), (int(R_ * .22 * 16), int(R_ * .2 * 16)), 0, 180, 360, col, -1, cv2.LINE_AA, 4)
        cv2.fillPoly(o, [P(b * R_ + (x, y)) for b in blades(self.rotor, self.angle(i) if R_ > 200 else self.angle(i) * 1 + x, yaw)], col, cv2.LINE_AA, 4) if R_ <= 200 else [cv2.fillPoly(o, [P(b * R_ + (x, y))], col, cv2.LINE_AA, 4) for b in blades(self.rotor, self.angle(i), yaw)]
        cv2.circle(o, (int(x * 16), int(y * 16)), int(max(3, R_ * .042) * 16), col, -1, cv2.LINE_AA, 4)

    def picture(self, i):
        o = self.back.copy()
        for k, (P, col, ln) in enumerate(self.ground):
            if k == 1:
                for x, y, q in self.small: self.turbine(o, x, y, q, i, mix(self.ground[1][1], self.ground[0][1], .35), self.yaw)
            if k == 2: self.turbine(o, HUB[0], HUB[1], R, i, self.near, self.yaw)
            cv2.fillPoly(o, [np.round(P * 16).astype(np.int32)], col, cv2.LINE_AA, 4)
            if self.scene == 'sea' and k < 2:
                q = random.Random(self.seed)
                for _ in range(46): x = (q.uniform(0, W) + i * (.3 + .4 * k)) % W; y = 1318 + 62 * k + q.uniform(0, 54); cv2.line(o, (int(x), int(y)), (int(x + q.uniform(14, 60)), int(y)), mix(col, (255, 240, 200), .3), 2, cv2.LINE_AA)
        if i < self.swap: t = 'is it facing you,\nor facing away?'
        elif i < self.last: t = 'now picture it\nfrom behind.'
        else: t = 'it never changed.\nyou did.'
        since = i - (0 if i < self.swap else self.swap if i < self.last else self.last); s = 72 if i < 12 else 72 + int(8 * math.exp(-since / 4))
        return self.type(o, [(t, HEAD, s, (255, 255, 255), W / 2, 310, 3)], cy=1530)


if __name__ == '__main__': main(Video)
