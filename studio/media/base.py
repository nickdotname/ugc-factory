"""What every world of studio/medium_video.py is: a line, a turn, a shader and, where the thing is a fluid or a cloth, a simulation."""
import math, os, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); STUDIO = os.path.dirname(HERE)
if STUDIO not in sys.path: sys.path.insert(0, STUDIO)
import gl
W, H, FPS = 1080, 1920, 30


def ease(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)
def lin(h): h = h.lstrip('#'); return tuple((int(h[k:k + 2], 16) / 255) ** 2.2 for k in (0, 2, 4))
def lerp(a, b, u): return tuple(x + (y - x) * u for x, y in zip(a, b))


class World:
    """v is the video: v.n frames, v.land the drop, v.B the beats' frames, v.kick, v.rng. Subclasses fill in plan, step and look."""
    SHADER, SCALE, SUB = None, 1.0, 2        # drawn at SCALE of 1080 x 1920, SUB samples a frame (half pixels and half the shutter)
    SAY = ('', ''); INK = ('#ffffff', '#101010')     # the line before the drop and the one after; letters and their halo
    def __init__(self, v):
        self.v = v; self.done = -1; self.q = float(os.environ.get('CQ_DRAFT', 1)) * self.SCALE; self.size = (int(W * self.q) // 2 * 2, int(H * self.q) // 2 * 2); self.sh = None; self.plan(v.rng)
    def plan(self, r): pass
    def step(self, i): pass                                     # the simulation, one frame at a time, in order
    def look(self, t): return {}                                # uniforms at time t (seconds)
    def beat(self, t):
        """Beats since the start, as a real number."""
        f = t * FPS; B = self.v.B; k = int(np.searchsorted(B, f, 'right')) - 1; k = min(max(k, 0), len(B) - 2); return k + (f - B[k]) / (B[k + 1] - B[k])
    def pulse(self, t, k=5.0): b = self.beat(t); return math.exp(-(b - math.floor(b)) * k)
    def subs(self, i): return self.SUB                         # more of them where the picture moves fast
    def shader(self):
        if self.sh is None:
            src = '#version 330\n' + ''.join(open(os.path.join(HERE, f)).read() for f in ('common.glsl', self.SHADER)); self.sh = gl.Shader(src, self.size)
        return self.sh
    def picture(self, i):
        while self.done < i: self.done += 1; self.step(self.done)
        s = self.shader(); acc = 0; n = self.subs(i); J = [(.25, .25), (-.25, -.25), (-.25, .25), (.25, -.25), (0, 0), (0, .3)][:n] if n > 1 else [(0, 0)]
        for k, j in enumerate(J):
            t = max(0, i + (k + .5) / len(J) * .5 - .25) / FPS; a = s.render(**dict(dict(uT=t, uB=self.beat(t), uK=float(self.v.kick[min(i, len(self.v.kick) - 1)]), uD=t - self.v.land / FPS, uJit=j, uSeed=float(self.v.seed % 97), uRoll=0.), **self.look(t))); acc = acc + a
        a = acc / len(J)
        if a.shape[1] != W: a = cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC if a.shape[1] < W else cv2.INTER_AREA)
        return self.after(np.clip(a, 0, 1) * 255, i)
    def after(self, img, i): return img
