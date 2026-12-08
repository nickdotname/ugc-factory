"""The portal field for psy_video.py (psychedelic.station), 2026-12-08 (docs/brain/reviews/2026-12-08.md).

Why: the page's visualisers were drawn at 432 x 768 and scaled up, soft and low in contrast, with a slogan banner, a
line star and a waveform ring on top and nothing to look at in the middle (median 41 views). The posts that lead
"psychedelic visuals" on Instagram are the opposite: drawn sharp at full size, a few flat saturated colours with black
and white between them, the whole frame in motion toward one centre, one dark figure in front, and no words.

portal: a tunnel of hard-edged scalloped rings streaming out of a centre above the middle of the frame (so the rings
pass the viewer: we are going in), in six flat colours taken from the video's palette with black and white between
them; each ring is shaded from its inner edge so the steps look cut. The colours step round on the drum hits and the
scallops breathe with the bass. A walker in silhouette (knob `subject`, or none) strides toward the centre, a step a
beat. The ring flow covers a whole number of rings over the video, so the last frame runs into the first.

Portal(sym, colour(t) -> rgb 0..1, beat frames, n frames, seed, subject).frame(i, kick, hue, bass) -> float32 (1920, 1080, 3).
"""
import math
import numpy as np, cv2

W, H = 1080, 1920
CX, CY = W / 2, 720.0                        # the centre sits above the middle: the figure stands under it
FOOT = 1400                                  # the walker's feet: above the song credit


class Portal:
    def __init__(self, sym, colour, beats, n, seed, subject='walker', fps=30):
        self.sym, self.n, self.fps, self.subject = int(sym), n, fps, subject
        rng = np.random.default_rng(seed)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        self.r = np.hypot(xx - CX, yy - CY) + 1e-3; self.th = np.arctan2(yy - CY, xx - CX)
        self.depth = np.log(self.r / 26.0)                                   # equal steps of this are rings that double in size
        self.rings = 4.4                                                     # rings per unit of depth
        self.grad = self.rings / self.r                                      # how fast the ring number changes a pixel (for clean edges)
        hues = [float(rng.uniform(0, 1)) + k for k in (0.0, 0.33, 0.62)]
        sat = lambda c: np.clip(0.5 + (np.asarray(c, np.float32) - 0.5) * 1.9, 0, 1)      # flat poster colours, not pastel
        c = [sat(colour(h % 1.0)) for h in hues]
        black, white = np.zeros(3, np.float32), np.ones(3, np.float32)
        self.cols = np.stack([black, c[0], white, c[1], black, c[2]]).astype(np.float32)
        self.turns = 6 * max(1, int(round(n / fps * 1.6 / 6)))               # rings that pass over the video: a whole turn of the six colours, so it loops
        self.twist = float(rng.choice([-1, 1])) * float(rng.uniform(0.25, 0.6))
        self.petal = float(rng.uniform(0.16, 0.3)); self.rays = self.sym * int(rng.choice([2, 3]))
        self.beats = sorted(int(b) for b in beats) or list(range(0, n, 15))
        self.vig = np.clip(1.25 - self.r / 1500.0, 0.35, 1.0)[..., None].astype(np.float32)

    def frame(self, i, kick=0.0, hue=0.0, bass=0.0):
        u = i / self.n
        wob = (self.petal + 0.12 * bass) * np.sin(self.sym * self.th + self.twist * self.depth * 2.0 + 2 * math.pi * u * (1 if self.twist > 0 else -1))
        fine = 0.06 * np.sin(self.rays * self.th - 3.0 * self.depth)
        v = self.depth * self.rings + wob + fine - self.turns * u + 64.0
        k = np.floor(v); f = v - k
        idx = (k.astype(np.int32) + int(hue * 6)) % len(self.cols)
        nxt = (idx + 1) % len(self.cols)
        edge = np.clip((f - (1 - 1.6 * self.grad)) / np.maximum(1.6 * self.grad, 1e-4), 0, 1)[..., None]   # a clean edge about 1.5 px wide
        shade = (1.0 - 0.42 * f)[..., None]                                  # each ring darker toward its outer edge: cut steps
        img = (self.cols[idx] * shade) * (1 - edge) + self.cols[nxt] * edge
        img *= self.vig * (1 + 0.16 * kick)
        hole = np.clip((self.r - (34 + 10 * bass)) / 3.0, 0, 1)[..., None]    # the far end: a black disc with a hot rim
        rim = np.exp(-((self.r - (40 + 10 * bass)) / 5.0) ** 2)[..., None]
        img = img * hole + rim * (0.9 + 0.1 * kick)
        if self.subject == 'walker': img = self.walker(img, i)
        return np.clip(img, 0, 1)

    def walker(self, img, i):
        """A figure seen from behind, striding into the tunnel: a step on every beat, black, with a thin light edge."""
        b = self.beats; j = int(np.searchsorted(b, i, side='right')) - 1
        if 0 <= j < len(b) - 1: ph = j + (i - b[j]) / max(1, b[j + 1] - b[j])
        else: ph = i / (self.fps * 0.5)
        s = math.sin(math.pi * ph)                                           # -1..1: which leg is forward
        bob = -9 * abs(math.sin(math.pi * ph)); lean = 5 * s
        m = np.zeros((H, W), np.uint8)
        x0, foot = int(CX), FOOT
        hip, waist, sh = foot - 262 + bob, foot - 318 + bob, foot - 452 + bob
        def poly(pts): cv2.fillPoly(m, [np.array(pts, np.int32)], 255, cv2.LINE_AA)
        def limb(p, q, w0, w1):                                              # a tapered limb with round ends
            p, q = np.array(p, np.float32), np.array(q, np.float32); d = q - p; L = float(np.hypot(*d)) + 1e-6; nx, ny = -d[1] / L, d[0] / L
            poly([p + (nx * w0, ny * w0), q + (nx * w1, ny * w1), q - (nx * w1, ny * w1), p - (nx * w0, ny * w0)])
            cv2.circle(m, (int(p[0]), int(p[1])), int(w0), 255, -1, cv2.LINE_AA); cv2.circle(m, (int(q[0]), int(q[1])), int(w1), 255, -1, cv2.LINE_AA)
        for side in (-1, 1):                                                 # legs: the forward one is lifted, its foot turned up
            fwd = max(0.0, side * s); back = max(0.0, -side * s); hx = x0 + side * 26 + lean
            knee = (hx + side * (9 + 5 * fwd), hip + 132 - 30 * fwd)
            ankle = (hx + side * (15 - 5 * fwd + 4 * back), foot - 14 - 58 * fwd)
            limb((hx, hip + 6), knee, 27, 19); limb(knee, ankle, 19, 12)
            cv2.ellipse(m, (int(ankle[0] + side * 5), int(ankle[1] + 10 + 8 * fwd)), (20, int(11 + 12 * fwd)), 0, 0, 360, 255, -1, cv2.LINE_AA)
        poly([(x0 - 66 + lean, sh + 6), (x0 - 44 + lean, sh - 12), (x0 + 44 + lean, sh - 12), (x0 + 66 + lean, sh + 6),      # the back: shoulders, waist, hips
              (x0 + 40 + lean, waist), (x0 + 50 + lean, hip + 22), (x0 - 50 + lean, hip + 22), (x0 - 40 + lean, waist)])
        for side in (-1, 1):                                                 # arms swing against the legs
            sw = -side * s; sx = x0 + side * 62 + lean
            elbow = (sx + side * (13 + 7 * abs(sw)), sh + 108 - 16 * max(0, sw))
            hand = (sx + side * (17 + 12 * abs(sw)), sh + 204 - 46 * max(0, sw))
            limb((sx, sh + 10), elbow, 17, 13); limb(elbow, hand, 13, 9)
            cv2.circle(m, (int(hand[0]), int(hand[1] + 8)), 11, 255, -1, cv2.LINE_AA)
        limb((x0 + lean, sh - 8), (x0 + lean * 1.2, sh - 34), 15, 13)                                                       # neck
        cv2.ellipse(m, (int(x0 + lean * 1.3), int(sh - 66)), (31, 38), 0, 0, 360, 255, -1, cv2.LINE_AA)                       # head
        mask = m.astype(np.float32) / 255.0
        glow = cv2.GaussianBlur(mask, (0, 0), 7) * (1 - mask)                # light catching the outline
        img = img * (1 - mask[..., None]) + glow[..., None] * 0.85
        shadow = np.zeros((H, W), np.float32); cv2.ellipse(shadow, (x0, foot + 16), (120, 22), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
        return img * (1 - 0.8 * cv2.GaussianBlur(shadow, (0, 0), 8)[..., None])
