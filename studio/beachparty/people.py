"""The two at the decks: drawn characters after studio/duo.py (red Santa hat, blue elf hat; a round pale head, two dot eyes, an open shirt of his
colour over a white one). Nobody's likeness. One mesh each, colour per point, posed per picture. Height about 1.9, forward +Y."""
import numpy as np
from beast import Beast, unit, smooth, grid_faces, snap, dip
from mats import lin

COL = {'santa': ('#d8261f', '#8d1512'), 'elf': ('#1f86e6', '#0f4a90')}; SKINC, FUR, TEE, DARK, HAIR = '#f3c9a6', '#f7f4ee', '#eeeae2', '#1b1a22', '#3a2418'


class Dj(Beast):
    def __init__(self, kind): self.who = kind; self.first = True; self.F, self.M, self.A1, self.A2, self.R, self.C = [], [], [], [], [], []; self.pose(0, True)

    def paint(self, c):
        if self.first: n = self.nv - sum(len(x) for x in self.C); c = np.asarray(lin(c) if isinstance(c, str) else c, np.float32); self.C.append(np.broadcast_to(c, (n, 4)).copy())

    def pose(self, b, first=False, up=0.0, look=0.0, tilt=0.0, amp=1.0):
        """up 0..1: hands off the decks and in the air; look: head turns up; b beats."""
        self.first = first; self.V = []; self.nv = 0; self.eyes = []; red = self.who == 'santa'; ph = 0 if red else 1; d = dip(b) * amp; s = np.cos(np.pi * (b + ph)) * amp; I = np.eye(3); main, dark = COL[self.who]
        hip = np.array([.03 * s, 0, .78 - .05 * d]); lean = .10 * s; chest = hip + [.10 * s, .05 + .03 * d, .46 - .03 * d]; neck = chest + [.03 * s, .01, .17]; nod = .22 * d - .55 * look
        for z in (-1, 1):
            f = np.array([z * .17, 0, .05]); k = np.array([z * .19, .07 * d, .42]); t = np.linspace(0, 1, 9)[:, None]; C = (1 - t) ** 2 * (hip + [z * .10, 0, 0]) + 2 * t * (1 - t) * k + t ** 2 * f; self.tube(C, np.repeat(I[:1], 9, 0), np.linspace(.125, .10, 9), np.linspace(.125, .10, 9)); self.paint('#27304a'); self.ball(f + [0, .07, .01], *I, (.10, .17, .075), 0); self.paint(FUR if red else '#cfe6ff')
        t = np.linspace(0, 1, 16)[:, None]; C = hip * (1 - t) + neck * t + np.array([0, 0, -.06]) * (1 - t); w = np.interp(t[:, 0], [0, .06, .3, .7, .9, 1], [.05, .20, .215, .235, .16, .07]); seg = 28; self.tube(C, np.repeat(I[:1], 16, 0), w, w * .78, seg=seg)
        if first: a = np.linspace(0, 2 * np.pi, seg, endpoint=False); fr = np.tile(np.sin(a), (16, 1)); cx = np.tile(np.cos(a), (16, 1)); T = np.repeat(t, seg, 1); c = np.where((fr.ravel()[:, None] > 0) & (np.abs(cx.ravel()[:, None]) < .42 - .1 * T.ravel()[:, None]), lin(TEE), lin(main)); c = np.where(((T.ravel() < .10))[:, None], lin(dark), c); self.paint(c.astype(np.float32))
        R = np.array([[1, 0, 0], [0, np.cos(nod), -np.sin(nod)], [0, np.sin(nod), np.cos(nod)]]).T; a = -.14 * s + tilt; Z = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]]); H = I @ R @ Z; X, Y, U = H; r = .345; h = neck + U * (.05 + r * .80)
        self.tube(np.stack([neck - [0, 0, .05], neck + U * .12]), np.repeat(I[:1], 2, 0), np.array([.08, .08]), np.array([.08, .08])); self.paint(SKINC)
        self.ball(h, X, Y, U, (r, r * .95, r * .93), 0, None, 26, 36); self.paint(SKINC); q = lambda x, y, z, rr, c: (self.ball(h + X * x * r + Y * y * r + U * z * r, X, Y, U, np.array(rr) * r, 0), self.paint(c))
        for z in (-1, 1): q(z * .33, .86, .05 + .12 * look, (.075, .05, .115), '#120c10'); q(z * .33 + .03, .905, .09 + .12 * look, (.022, .02, .03), '#ffffff'); q(z * .36, .83, .27, (.12, .05, .025), HAIR); q(z * .55, .74, -.16, (.12, .06, .08), '#f09a8a'); q(z * .985, 0, .0, (.10, .17, .19), SKINC)
        q(0, .95, -.06, (.075, .09, .065), '#eab08c'); u = np.linspace(-1, 1, 11); m = h + np.stack([X * x * .27 * r + Y * np.sqrt(1 - (x * .27) ** 2 - .08) * r * .965 + U * r * (-.30 + .10 * x * x) for x in u]); op = .022 + .05 * up + .03 * look; e = np.sqrt(1 - u ** 2) * op; self.tube(m, np.repeat(U[None], 11, 0), e, e * .4, seg=10); self.paint('#7c1f2a')
        # headphones: band under the hat's brim, two cups with a lit ring
        for z in (-1, 1): q(z * 1.04, -.02, .0, (.13, .27, .30), DARK); q(z * 1.16, -.02, .0, (.05, .17, .19), main)
        # the hat
        by = h + U * r * .50 - Y * r * .06; k = np.linspace(0, 2 * np.pi, 29); rim = by + (np.cos(k)[:, None] * X + np.sin(k)[:, None] * Y) * r * .93; self.tube(rim, np.repeat(U[None], 29, 0), np.full(29, .062 if red else .052), np.full(29, .052 if red else .035), seg=10); self.paint(FUR if red else '#96d6ff')
        lag = np.cos(np.pi * (b + ph) - .9) * amp; bob = np.cos(2 * np.pi * b - 1.3) * amp; side = 1 if red else -1
        if red: P = [by, by + U * .33 + X * .02, by + U * .47 + X * (.27 + .06 * lag) - Y * .03, by + U * (.16 + .05 * bob) + X * (.50 + .05 * lag) - Y * .04]
        else: P = [by, by + U * .32, by + U * .60 + X * (-.04 + .06 * lag), by + U * (.82 + .03 * bob) + X * (-.17 + .15 * lag) - Y * .05]
        t = np.linspace(0, 1, 22)[:, None]; C = (1 - t) ** 3 * P[0] + 3 * t * (1 - t) ** 2 * P[1] + 3 * t * t * (1 - t) * P[2] + t ** 3 * P[3]; w = r * .90 * (1 - t[:, 0]) ** (.62 if red else .8) + .02; self.tube(C, np.repeat(X[None], 22, 0), w, w, seg=26); self.paint(main); self.ball(C[-1], X, Y, U, .085 if red else .07, 0); self.paint(FUR)
        # arms: decks or air
        for z in (-1, 1):
            sh = chest + [z * .205, 0, .06]; k = snap(b + (0 if z > 0 else 1)); on = np.array([z * .30, .50, 1.18 - .02 * d + .05 * k * (z > 0)]); air = sh + [z * (.24 + .10 * s), .12, .62 + .10 * k]; u = np.clip(up * (1.15 if z == (1 if red else -1) else .9 * (up > .55) * up), 0, 1); hd = on * (1 - u) + air * u; el = (sh + hd) / 2 + np.array([z * .17, -.06, -.13 * (1 - u) + .02])
            t = np.linspace(0, 1, 14)[:, None]; C = (1 - t) ** 2 * sh + 2 * t * (1 - t) * (2 * el - (sh + hd) / 2) + t ** 2 * hd; self.tube(C, np.repeat(I[1:2], 14, 0), np.linspace(.092, .068, 14), np.linspace(.092, .068, 14)); 
            if first: c = np.tile(lin(main), (14 * 14, 1)); c[-28:] = lin(dark); self.paint(c.astype(np.float32))
            self.ball(hd + unit(hd - el) * .05, *I, (.075, .075, .085), 0); self.paint(SKINC)
        V = np.concatenate(self.V).astype(np.float32); self.now = V
        if first: self.faces = np.concatenate(self.F); self.cols = np.concatenate(self.C)
        return V
