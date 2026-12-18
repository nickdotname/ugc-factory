"""physics.bounce.lab, style `exam` (2026-12-18, after Dylan's references: an absurd "final exam" problem that moves):
an engineering-mechanics exam page, Problem 7, a ridiculous rig drawn as a textbook figure (springs, dampers, a cart,
pendulums on pendulums, gears, a pulley) that is really simulated (particles with rods and springs, Verlet), labels
m1.. k1.., and below it the "Solution": every coordinate traced against time, the plots filling in as it runs.
"Time allowed: 12 minutes. No calculators. Show all 486 terms." The joke is the page; nothing asks for comments."""
import math
import numpy as np
from core import *

PAPER, INK, RED_, BLUE_, GREEN_, ORANGE_ = (244, 240, 230), (30, 34, 48), (200, 60, 50), (50, 90, 170), (60, 140, 80), (220, 130, 40)
PROBLEMS = {
    'rig': ('Find the equations of motion q(t) for the 24-DOF mobile rig below.', 'Good news: we can ignore friction!', 'Show all 486 terms.'),
    'chain': ('Find x(t) for every mass. Assume the cart is a point.', 'Hint: it is not a point.', 'Show all 211 terms.'),
}
FIG = (90, 380, 990, 1080)          # the figure box


class Sim:
    """Particles: 0 cart (on the rail), 1-3 a triple pendulum on the cart, 4 a mass on a spring hanging from bob 2,
    5 a block on a spring to the wall on the cart's deck. Rods are distance constraints, springs are Hooke + damping."""
    MAST = 3.2

    def __init__(self, r):
        c0 = np.array([0.0, 0.0]); pv = c0 + [0, self.MAST]
        p1 = pv + [1.0, 0.05]; p2 = p1 + [0.95, 0.25]; p3 = p2 + [0.7, -0.4]; p4 = p2 + [0.0, -0.9]
        self.p = np.array([c0, p1, p2, p3, p4, [-0.9, 0.18]], float)
        self.p[1:5, 0] *= r.choice((1, -1)); self.p[1:5] += np.array([[r.uniform(-0.05, 0.05), 0]] * 4)
        self.q = self.p.copy()
        self.m = np.array([3.0, 1.0, 0.8, 0.6, 0.7, 0.9])
        self.rods = [(1, 2, 1.0), (2, 3, 0.8)]
        self.springs = [(2, 4, 0.9, 40.0), (0, 5, 0.9, 30.0)]
        self.wall = -3.2

    def step(self, dt):
        g = np.array([0, -9.8]); a = np.tile(g, (6, 1))
        a[0] = [0, 0]; a[5] = [0, 0]
        a[0, 0] += -6.0 * (self.p[0, 0] - 0.0) / self.m[0]
        a[0, 0] += -0.0 * 0                       # the cart's spring to the wall
        for i, j, L, k in self.springs:
            d = self.p[j] - self.p[i]; n = np.linalg.norm(d) + 1e-9; f = k * (n - L) * d / n
            v = (self.p[j] - self.q[j]) - (self.p[i] - self.q[i]); f += 0.3 * (v @ (d / n)) / dt * (d / n) * 0.02
            a[i] += f / self.m[i]; a[j] -= f / self.m[j]
        nxt = self.p + (self.p - self.q) * 0.99985 + a * dt * dt
        nxt[0, 1] = 0.0; nxt[5, 1] = 0.18; nxt[5, 0] = max(nxt[5, 0], self.wall + 0.2)
        for _ in range(8):
            pv = nxt[0] + [0, self.MAST]; d = nxt[1] - pv; n = np.linalg.norm(d) + 1e-9; c_ = (n - 1.0) / n
            nxt[1] -= d * c_ * 0.85; nxt[0, 0] += d[0] * c_ * 0.15                  # bob 1 hangs from the mast's top
            for i, j, L in self.rods:
                d = nxt[j] - nxt[i]; n = np.linalg.norm(d) + 1e-9; c = (n - L) / n
                wi, wj = 1 / self.m[i], 1 / self.m[j]
                if i == 0: wi *= 0.3
                nxt[i] += d * c * wi / (wi + wj); nxt[j] -= d * c * wj / (wi + wj)
            nxt[0, 1] = 0.0
        self.q, self.p = self.p, nxt


class Scene:
    beats = 32
    bloom = 0.0

    def __init__(self, r):
        import knobs as K
        self.prob = K.pick('problem', list(PROBLEMS), r, weights=[3, 1])
        self.sim = Sim(r); self.hist = []
        for _ in range(1200):                                       # precompute 1200 steps (40 s at 30 fps, 2 substeps)
            for _s in range(4): self.sim.step(1 / 120)
            self.hist.append(self.sim.p.copy())
        self.hist = np.array(self.hist)

    def state(self, b):
        k = int(clamp(b / self.beats) * (len(self.hist) - 1) * 0.55)
        return self.hist[k], k

    def to_px(self, P):
        x0, y0, x1, y1 = FIG; s = 150
        return np.stack([x0 + 520 + P[..., 0] * s, y0 + 540 - P[..., 1] * s], -1)

    def spring(self, c, a, b_, n=9, w=12, col=INK):
        a, b_ = np.array(a), np.array(b_); d = b_ - a; L = np.linalg.norm(d) + 1e-9; u = d / L; v = np.array([-u[1], u[0]])
        pts = [a, a + u * L * 0.12]
        for q in range(n):
            pts.append(a + u * L * (0.12 + 0.76 * (q + 0.5) / n) + v * w * (1 if q % 2 else -1))
        pts += [a + u * L * 0.88, b_]
        poly(c, [tuple(p) for p in pts], close=False); stroke(c, col, 2.2)

    def mass(self, c, p, label, col, r=22):
        c.arc(p[0], p[1], r, 0, 2 * math.pi); fill(c, col, 1); c.arc(p[0], p[1], r, 0, 2 * math.pi); stroke(c, INK, 2)
        stack(c, [('m', 'texi', INK, 30), (label, 'tex', INK, 20, 8)], p[0] + r + 22, p[1] - r - 4, anchor='l')

    def gear(self, c, cx, cy, R, n, ang, col):
        pts = []
        for q in range(n * 2):
            rr = R if q % 2 == 0 else R * 0.82
            for e in (-0.35, 0.35):
                a = ang + (q + e) * math.pi / n; pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        poly(c, pts); fill(c, col, 0.9); poly(c, pts); stroke(c, INK, 1.8)
        c.arc(cx, cy, R * 0.25, 0, 2 * math.pi); fill(c, PAPER, 1); c.arc(cx, cy, R * 0.25, 0, 2 * math.pi); stroke(c, INK, 1.6)
        for q in range(4):
            a = ang + q * math.pi / 2; c.move_to(cx + R * 0.25 * math.cos(a), cy + R * 0.25 * math.sin(a)); c.line_to(cx + R * 0.65 * math.cos(a), cy + R * 0.65 * math.sin(a))
        stroke(c, INK, 1.6)

    def draw(self, c, b, f):
        kick = f['kick']
        c.rectangle(0, 0, W, H); fill(c, PAPER, 1)
        for y in range(80, H, 46): c.move_to(0, y); c.line_to(W, y); stroke(c, (215, 222, 230), 1, 0.5)
        q, prob, terms = PROBLEMS[self.prob]
        text(c, 'Final Exam \u00b7 Engineering Mechanics II', 70, 120, 'tex', 28, (90, 90, 100), 1, 'l'); text(c, 'page 2 of 2', W - 70, 120, 'tex', 28, (90, 90, 100), 1, 'r')
        text(c, 'Problem 7.', 70, 190, 'texb', 44, INK, 1, 'l')
        text(c, q, 70, 250, 'texi', 31, INK, 1, 'l')
        text(c, prob, 70, 300, 'texi', 31, BLUE_, 1, 'l')
        text(c, 't = %.2f s' % (b * 0.49), W - 70, 300, 'mono', 30, INK, 0.9, 'r')
        P, k = self.state(b); S = self.to_px(P)
        x0, y0, x1, y1 = FIG
        # ground, rail, wall
        c.move_to(x0, y0 + 666); c.line_to(x1, y0 + 666); stroke(c, INK, 3)
        for xx in range(int(x0), int(x1), 22): c.move_to(xx, y0 + 666); c.line_to(xx - 14, y0 + 682); stroke(c, INK, 1.2)
        wx = self.to_px(np.array([self.sim.wall, 0]))[0]
        c.move_to(wx, y0 + 666); c.line_to(wx, y0 + 300); stroke(c, INK, 3)
        for yy in range(int(y0 + 300), int(y0 + 666), 20): c.move_to(wx, yy); c.line_to(wx - 14, yy + 12); stroke(c, INK, 1.2)
        # the cart, its wheels and its spring to the wall
        cx, cy = S[0]
        self.spring(c, (wx, cy + 20), (cx - 120, cy + 20), n=11, w=14, col=GREEN_)
        text(c, 'k', (wx + cx - 120) / 2, cy - 12, 'texi', 30, GREEN_); text(c, '1', (wx + cx - 120) / 2 + 12, cy - 4, 'tex', 18, GREEN_)
        rrect(c, cx - 130, cy - 10, 260, 90, 10); fill(c, (170, 190, 215), 1); rrect(c, cx - 130, cy - 10, 260, 90, 10); stroke(c, INK, 2.2)
        for dx in (-85, 0, 85):
            ang = -(cx - 540) / 28.0
            c.arc(cx + dx, cy + 100, 26, 0, 2 * math.pi); fill(c, (90, 96, 110), 1); c.arc(cx + dx, cy + 100, 26, 0, 2 * math.pi); stroke(c, INK, 2)
            c.move_to(cx + dx, cy + 100); c.line_to(cx + dx + 22 * math.cos(ang), cy + 100 + 22 * math.sin(ang)); stroke(c, PAPER, 2.5)
        # gears driven by the cart (they turn with x)
        ang = (cx - 540) / 60.0
        self.gear(c, x1 - 120, y0 + 160, 64, 12, ang, (230, 200, 120)); self.gear(c, x1 - 120 - 104, y0 + 160, 44, 8, -ang * 1.5, (200, 210, 230))
        self.gear(c, x1 - 120, y0 + 268, 40, 7, -ang * 1.7, (230, 170, 150))
        text(c, '\u03c9', x1 - 120, y0 + 74, 'sans', 30, INK); text(c, '0', x1 - 104, y0 + 82, 'tex', 18, INK)
        # a pulley on the wall: rope from the cart over it to a hanging weight (moves with x)
        px_, py_ = wx + 60, y0 + 330; c.arc(px_, py_, 34, 0, 2 * math.pi); fill(c, (210, 214, 224), 1); c.arc(px_, py_, 34, 0, 2 * math.pi); stroke(c, INK, 2)
        ra = (cx - 540) / 34.0
        c.move_to(px_, py_); c.line_to(px_ + 30 * math.cos(ra), py_ + 30 * math.sin(ra)); stroke(c, INK, 1.5)
        c.move_to(cx - 130, cy + 30); c.line_to(px_ + 34, py_); stroke(c, (120, 90, 60), 2)
        hy = py_ + 120 + (cx - 540) * 0.6; c.move_to(px_ - 34, py_); c.line_to(px_ - 34, hy); stroke(c, (120, 90, 60), 2)
        rrect(c, px_ - 60, hy, 52, 60, 4); fill(c, (150, 150, 160), 1); rrect(c, px_ - 60, hy, 52, 60, 4); stroke(c, INK, 2)
        stack(c, [('m', 'texi', INK, 26), ('6', 'tex', INK, 16, 7)], px_ - 34, hy + 30)
        # a ball rolling in a bowl on the right (its own little oscillator)
        bxc, byc, R_ = x1 - 140, y0 + 600, 120; th = 0.9 * math.cos(b * 0.49 * 2.3) * math.exp(-b * 0.01)
        c.arc(bxc, byc - R_, R_, math.radians(20), math.radians(160)); stroke(c, INK, 3)
        bx_, by_ = bxc + (R_ - 18) * math.sin(th), byc - R_ + (R_ - 18) * math.cos(th)
        c.arc(bx_, by_, 18, 0, 2 * math.pi); fill(c, (230, 120, 110), 1); c.arc(bx_, by_, 18, 0, 2 * math.pi); stroke(c, INK, 2)
        c.move_to(bx_, by_); c.line_to(bx_ + 16 * math.cos(-th * 7), by_ + 16 * math.sin(-th * 7)); stroke(c, INK, 1.5)
        stack(c, [('m', 'texi', INK, 26), ('7', 'tex', INK, 16, 7), (', R', 'texi', INK, 26)], bxc, byc - R_ * 2 + 60)
        # the deck block on its spring
        bx, by = S[5]; self.spring(c, (cx - 120, cy - 30), (bx - 40, cy - 30), n=7, w=10, col=ORANGE_)
        rrect(c, bx - 40, cy - 62, 80, 52, 6); fill(c, (240, 200, 140), 1); rrect(c, bx - 40, cy - 62, 80, 52, 6); stroke(c, INK, 2)
        # the triple pendulum, its trace, and the hanging mass
        tr = self.to_px(self.hist[max(0, k - 160):k + 1, 3])
        if len(tr) > 2: poly(c, [tuple(p) for p in tr], close=False); stroke(c, RED_, 1.6, 0.45)
        c.set_dash([5, 6]); poly(c, [tuple(p) for p in self.to_px(self.hist[max(0, k - 160):k + 1, 4])], close=False) if k > 2 else None; stroke(c, BLUE_, 1.3, 0.45); c.set_dash([])
        pv = self.to_px(P[0] + [0, Sim.MAST])
        c.move_to(cx, cy - 10); c.line_to(*pv); stroke(c, INK, 6); c.arc(pv[0], pv[1], 8, 0, 2 * math.pi); fill(c, INK, 1)
        for a_, b_ in ((pv, S[1]), (S[1], S[2]), (S[2], S[3])):
            c.move_to(*a_); c.line_to(*b_); stroke(c, INK, 4)
        self.spring(c, S[2], S[4], n=8, w=10, col=BLUE_)
        self.mass(c, S[1], '1', (240, 200, 90)); self.mass(c, S[2], '2', (230, 140, 120)); self.mass(c, S[3], '3', (160, 200, 150), 18)
        rrect(c, S[4][0] - 24, S[4][1] - 18, 48, 36, 4); fill(c, (150, 170, 220), 1); rrect(c, S[4][0] - 24, S[4][1] - 18, 48, 36, 4); stroke(c, INK, 2)
        text(c, 'x', cx, y0 + 720, 'texi', 30, RED_); text(c, '(t)', cx + 24, y0 + 720, 'tex', 26, RED_)
        c.move_to(cx - 60, y0 + 695); c.line_to(cx + 60, y0 + 695); stroke(c, RED_, 2)
        poly(c, [(cx + 60, y0 + 688), (cx + 72, y0 + 695), (cx + 60, y0 + 702)]); fill(c, RED_, 1)
        # given / find, then the solution with its plots filling in
        parts = [('Given:  ', 'tex', INK, 30)]
        for sym_, sub in (('m', '1'), ('m', '2'), ('m', '3'), ('m', '4'), ('m', '5'), ('k', '1'), ('k', '2'), ('k', '3'), ('c', '1'), ('r', 'p'), ('J', 'p')):
            parts += [(sym_, 'texi', INK, 30), (sub, 'tex', INK, 19, 8), (', ', 'tex', INK, 30)]
        parts += [('g', 'texi', INK, 30)]
        stack(c, parts, 70, 1180, anchor='l')
        text(c, 'Time allowed: 12 minutes. No calculators. ' + terms, 70, 1226, 'texi', 30, RED_, 1, 'l')
        sol = smooth(ramp(b, 4, 6))
        if sol > 0:
            text(c, 'Solution.', 70, 1370, 'texb', 36, INK, sol, 'l')
            text(c, 'Step 1.  Left as an easy exercise for the reader.', 70, 1420, 'tex', 28, (90, 90, 100), sol, 'l')
            cols = [RED_, BLUE_, GREEN_, ORANGE_, (120, 80, 160), (60, 60, 70)]
            series = [self.hist[:, 0, 0], self.hist[:, 1, 0], self.hist[:, 2, 1], self.hist[:, 3, 0], self.hist[:, 4, 1], self.hist[:, 5, 0]]
            names = ['x_0', 'x_1', 'y_2', 'x_3', 'y_4', 'x_5']
            for q_, (sr, col, nm) in enumerate(zip(series, cols, names)):
                gx, gy = 70 + (q_ % 3) * 320, 1470 + (q_ // 3) * 150; gw, gh = 300, 120
                rrect(c, gx, gy, gw, gh, 6); fill(c, (252, 250, 245), sol); rrect(c, gx, gy, gw, gh, 6); stroke(c, (190, 190, 200), 1.2, sol)
                lo_, hi_ = sr.min(), sr.max(); m_ = k + 1
                if m_ > 2:
                    xs = np.linspace(gx + 6, gx + 6 + (gw - 12) * m_ / len(sr), m_)
                    ys = gy + gh - 10 - (sr[:m_] - lo_) / (hi_ - lo_ + 1e-9) * (gh - 20)
                    poly(c, list(zip(xs, ys)), close=False); stroke(c, col, 2.0, sol)
                a_, b_ = nm.split('_'); stack(c, [(a_, 'texi', col, 24), (b_, 'tex', col, 15, 6), ('(t)', 'tex', col, 22)], gx + 12, gy + 20, a=sol, anchor='l')
