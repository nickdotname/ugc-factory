#!/usr/bin/env python3
"""One pen, one line, no lifting: what is it drawing? Say it before the line closes (@fourier.reveal, style `mystery`).

    python studio/mystery_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/mystery_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

fourier.reveal's country outlines hold people (54-66% stay past three seconds) and are still not shown (2 of 26 such posts): the
picture at the end is a border few can name. Here the end is a thing everybody knows, and there is one line to wait for.
The drawing is our own silhouette of it, built from simple shapes in code; its outline is turned into a Fourier series and
the 160 biggest circles, tip to tail, draw it in one turn. The view starts close on the pen and backs away, so the line
gives itself up slowly, and it begins where the outline says least. The line meets its start on a bar line and the shape
fills. The thing is never named on screen (puzzles do not print the answer).
Knobs: thing (the subject), palette."""
from onewait import *

PALS = {'night': ((7, 8, 22), (90, 220, 255), (255, 210, 90)), 'plum': ((26, 8, 32), (255, 120, 190), (255, 224, 130)), 'pine': ((5, 24, 24), (120, 255, 190), (255, 170, 90)), 'paper': ((240, 234, 220), (28, 60, 150), (230, 84, 50))}
N = 160


def E(m, x, y, a, b, r=0, v=255): cv2.ellipse(m, (int(x), int(y)), (int(a), int(b)), r, 0, 360, v, -1)
def G(m, p, v=255): cv2.fillPoly(m, [np.array(p, np.int32)], v)
def L(m, p, w, v=255):
    """A rounded stroke through p, its corners cut smooth (Chaikin, three rounds)."""
    p = [np.array(q, float) for q in p]
    for _ in range(3): p = [p[0]] + [c for a, b in zip(p, p[1:]) for c in (a * .75 + b * .25, a * .25 + b * .75)] + [p[-1]]
    cv2.polylines(m, [np.array(p, np.int32)], False, v, w, cv2.LINE_8); [cv2.circle(m, tuple(int(c) for c in q), w // 2, v, -1) for q in p]


def _cat(m):
    E(m, 520, 660, 190, 230); E(m, 520, 380, 150, 130); G(m, [(378, 370), (384, 160), (500, 262)]); G(m, [(662, 370), (656, 160), (540, 262)]); L(m, [(650, 850), (850, 880), (910, 720), (800, 600), (860, 470), (930, 490)], 50); E(m, 420, 870, 80, 34); E(m, 610, 870, 80, 34)
def _snowman(m):
    E(m, 500, 740, 210, 200); E(m, 500, 450, 150, 145); E(m, 500, 260, 104, 100); G(m, [(380, 190), (620, 190), (620, 160), (570, 160), (570, 50), (430, 50), (430, 160), (380, 160)]); L(m, [(370, 420), (210, 330), (150, 350)], 22); L(m, [(210, 330), (180, 260)], 20); L(m, [(630, 420), (790, 330), (850, 350)], 22); L(m, [(790, 330), (820, 260)], 20); G(m, [(590, 250), (700, 285), (590, 292)])
def _guitar(m):
    E(m, 500, 760, 190, 165); E(m, 500, 560, 138, 128); G(m, [(466, 480), (534, 480), (526, 180), (474, 180)]); G(m, [(456, 190), (544, 190), (560, 60), (440, 60)]); [E(m, x, y, 24, 14) for y in (84, 122, 160) for x in (432, 568)]
def _teapot(m):
    E(m, 500, 600, 240, 185); E(m, 500, 420, 120, 36); E(m, 500, 372, 32, 30); L(m, [(720, 640), (830, 560), (870, 430), (930, 400)], 58); L(m, [(310, 500), (130, 420), (80, 600), (130, 730), (205, 690)], 40); G(m, [(370, 760), (630, 760), (660, 800), (340, 800)])
def _octopus(m):
    E(m, 500, 330, 185, 215); E(m, 500, 500, 210, 80)
    for x0, x1, x2, y, w in ((-190, -400, -452, 560, 46), (-150, -285, -350, 760, 50), (-55, -95, -160, 850, 50)):
        for s in (-1, 1): L(m, [(500 + s * x0, 520), (500 + s * (x0 + x1) / 2, y - 90), (500 + s * x1, y + 40), (500 + s * x2, y + 30), (500 + s * (x2 - 6), y - 50)], w)
def _rocket(m):
    E(m, 500, 420, 120, 330); m[660:] = 0; G(m, [(400, 440), (270, 610), (270, 770), (420, 660)]); G(m, [(600, 440), (730, 610), (730, 770), (580, 660)]); G(m, [(430, 640), (570, 640), (600, 720), (400, 720)]); G(m, [(425, 715), (440, 840), (470, 790), (500, 930), (530, 790), (560, 840), (575, 715)])
def _reindeer(m):
    E(m, 470, 560, 220, 120); G(m, [(600, 560), (690, 330), (770, 350), (690, 620)]); E(m, 770, 320, 100, 58, 14); E(m, 660, 300, 50, 20, 20)
    for x, d in ((330, -20), (400, 14), (560, -8), (630, 22)): G(m, [(x - 26, 600), (x + 26, 600), (x + d + 15, 900), (x + d - 17, 900)])
    L(m, [(715, 290), (690, 170), (610, 110)], 20); L(m, [(696, 200), (760, 130)], 18); L(m, [(745, 285), (800, 180), (880, 150)], 20); L(m, [(790, 200), (770, 110)], 18); E(m, 262, 500, 42, 24, -40)
def _whale(m):
    E(m, 440, 560, 330, 190); G(m, [(640, 470), (860, 400), (870, 470), (700, 660)]); G(m, [(850, 440), (790, 300), (900, 340), (985, 270), (975, 420), (900, 480)]); L(m, [(330, 390), (330, 260), (240, 200)], 28); L(m, [(330, 260), (420, 200)], 28); G(m, [(400, 690), (520, 700), (470, 830)])
def _mushroom(m):
    E(m, 500, 420, 300, 240); m[430:] = 0; E(m, 500, 430, 300, 50); G(m, [(410, 430), (590, 430), (620, 800), (380, 800)]); E(m, 500, 800, 122, 40)
def _trex(m):
    E(m, 470, 560, 190, 140, -28); E(m, 640, 280, 150, 84, 6); G(m, [(540, 480), (520, 300), (660, 330), (620, 560)]); G(m, [(340, 560), (60, 760), (90, 800), (430, 690)]); G(m, [(600, 330), (790, 330), (760, 372), (610, 380)]); L(m, [(610, 480), (700, 500), (706, 545)], 26); G(m, [(400, 620), (560, 620), (520, 760), (540, 880), (610, 900), (440, 906), (440, 760)]); G(m, [(330, 620), (440, 640), (380, 770), (380, 880), (440, 906), (290, 906), (310, 760)])
THINGS = {'cat': _cat, 'snowman': _snowman, 'guitar': _guitar, 'teapot': _teapot, 'octopus': _octopus, 'rocket': _rocket, 'reindeer': _reindeer, 'whale': _whale, 'mushroom': _mushroom, 'trex': _trex}


def outline(thing, n=2048):
    """The silhouette's outer edge, softened a touch, as n points evenly along it, centred and scaled to 760 px."""
    m = np.zeros((1000, 1000), np.uint8); THINGS[thing](m); m = (cv2.GaussianBlur(m, (0, 0), 7) > 127).astype(np.uint8)
    c = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[:, 0].astype(float)
    z = c[:, 0] + 1j * c[:, 1]; z = np.r_[z, z[:1]]; s = np.r_[0, np.cumsum(np.abs(np.diff(z)))]; u = np.linspace(0, s[-1], n, endpoint=False)
    z = np.interp(u, s, z.real) + 1j * np.interp(u, s, z.imag); w, h = np.ptp(z.real), np.ptp(z.imag); z -= complex((z.real.max() + z.real.min()) / 2, (z.imag.max() + z.imag.min()) / 2)
    return z * min(800 / w, 860 / h)


class Video(Base):
    STYLE, SECS = 'mystery', (11, 16)

    def plan(self, r):
        self.thing = K.pick('thing', sorted(THINGS), r); self.bg, self.ink, self.pen = PALS[K.pick('palette', sorted(PALS), r)]; z = outline(self.thing)
        # start where the outline is flattest over the next fifth of the way: the least to go on
        F = np.fft.fft(z) / len(z); f = np.fft.fftfreq(len(z), 1 / len(z)); keep = np.argsort(-np.abs(F))[:N + 1]; keep = keep[f[keep] != 0][:N]; self.c0 = F[0]
        d = np.unwrap(np.angle(np.roll(z, -24) - z)); turn = np.abs(np.diff(np.r_[d, d[:1] + 2 * np.pi * round((d[-1] - d[0]) / 2 / np.pi)])); k = len(z) // 5
        roll = np.convolve(np.r_[turn, turn[:k]], np.ones(k), 'valid')[:len(z)]; s0 = int(np.argmin(roll)); z = np.roll(z, -s0); F = np.fft.fft(z) / len(z)
        self.f = f[keep]; self.F = F[keep]; self.c0 = F[0]; self.M = 3000; t = np.arange(self.M + 1) / self.M
        self.z = self.c0 + (self.F[None] * np.exp(2j * np.pi * t[:, None] * self.f[None])).sum(1); self.err = float(np.abs(self.z[:-1] - np.interp(t[:-1], np.arange(len(z) + 1) / len(z), np.r_[z, z[:1]].real) - 1j * np.interp(t[:-1], np.arange(len(z) + 1) / len(z), np.r_[z, z[:1]].imag)).max())
        self.t_a = -.02 * self.land; self.facts = dict(circles=N, max_error_px=round(self.err, 1)); self.light = sum(self.bg) > 380
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); self.vig = (1 - (.12 if self.light else .4) * np.clip(np.hypot((xx - 540) / 800, (yy - 860) / 1300), 0, 1) ** 2)[..., None]

        y = np.arange(H, dtype=np.float32); self.dim = (.86 * np.exp(-((y - 290) / 62) ** 4) + .86 * np.exp(-((y - 1440) / 74) ** 4))[:, None, None]

    def u(self, i): return min(1.0, max(0, (i - self.t_a) / (self.land - self.t_a)))

    def picture(self, i):
        u = self.u(i); o = np.empty((H, W, 3), np.float32); o[:] = self.bg; k = int(u * self.M); p = self.z[k]; e = ease((u - .12) / .8)
        zoom = 2.5 + (1 - 2.5) * e; look = p * (1 - e) ; T = lambda q: ((np.asarray(q) - look) * zoom) + complex(540, 870)
        P = lambda q: np.round(np.c_[np.real(q), np.imag(q)] * 16).astype(np.int32); ink = np.array(self.ink, float)
        tips = self.c0 + np.r_[0, np.cumsum(self.F * np.exp(2j * np.pi * u * self.f))]; Z = T(tips); fade = 1 - ease((i - self.land) / 10)
        if fade > 0:
            for j in range(min(26, N)):                                                                    # the biggest circles, and the arm through them
                R = abs(self.F[j]) * zoom
                if R > 3: cv2.circle(o, (int(Z[j].real * 16), int(Z[j].imag * 16)), int(R * 16), mix(self.bg, self.ink, .26 * fade), 2, cv2.LINE_AA, 4)
            cv2.polylines(o, [P(Z)], False, mix(self.bg, self.ink, .55 * fade), 2, cv2.LINE_AA, 4)
        Q = P(T(self.z[:k + 1])); done = i >= self.land
        if done: a = ease((i - self.land) / 12); lay = o.copy(); cv2.fillPoly(lay, [Q], self.ink, cv2.LINE_AA, 4); o = o * (1 - a) + lay * a
        glow = np.zeros((H // 4, W // 4, 3), np.float32); cv2.polylines(glow, [(Q / 4).astype(np.int32)], False, tuple(ink), 3, cv2.LINE_AA, 4)
        if not self.light: o += cv2.resize(cv2.GaussianBlur(glow, (0, 0), 5), (W, H)) * .75
        cv2.polylines(o, [Q], False, self.ink, 9, cv2.LINE_AA, 4); q = T(p); kk = float(self.kick[i])
        if not done:
            cv2.circle(o, (int(q.real * 16), int(q.imag * 16)), int((13 + 8 * kk) * 16), self.pen, -1, cv2.LINE_AA, 4); s = T(self.z[0])
            if abs(q - s) > 60: cv2.circle(o, (int(s.real * 16), int(s.imag * 16)), 15 * 16, self.pen, 4, cv2.LINE_AA, 4)        # where the line has to get back to
        else:
            g = (i - self.land) / 14
            if g < 1: cv2.circle(o, (int(q.real), int(q.imag)), int(40 + 520 * g), mix(self.pen, self.bg, g), 6, cv2.LINE_AA)
        o = o * (1 - self.dim) + np.array(self.bg, np.float32) * self.dim                                 # the line goes quiet behind the words
        o = np.clip(o * self.vig, 0, 255).astype(np.uint8); tx = (28, 30, 40) if self.light else (255, 255, 255)
        t = 'one line. what is it?' if not done else 'one line. %d circles.' % N
        return self.type(o, [(t, HEAD, 66, tx, W / 2, 290, 0 if self.light else 3), ('%d%%' % int(u * 100), HEAD, 62, self.pen if self.light else (255, 255, 255), W / 2, 1420)], credit=(110, 106, 100) if self.light else (190, 194, 206), cy=1486)


if __name__ == '__main__': main(Video)
