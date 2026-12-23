#!/usr/bin/env python3
"""An ice rink after a night of skating, put back to glass by one ice resurfacer; the last strip closes on a bar line
(@digital.petri.dish, style `rink`).

    python studio/rink_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1")
    python studio/rink_video.py SONG_DIR SEED SHEET.png --frames 0,60,200

The groove garden's mechanism with ice for sand and a machine for the comb. Seen from above: a rounded rink, its ice cut up
by a few hundred skate tracks (arcs, loops, stops that leave a fan of snow), all drawn in code. The machine starts at the
boards and drives rings inwards, each ring one machine-width in; behind it the ice is wet, dark and clean, then sets.
"N% smooth" is measured off the ice. Nothing on it is a real rink, league or make of machine.
Knobs: ice (the subject: day, night, rose, mint, pond), tracks (loops, hearts, chaos), line."""
from onewait import *

ICES = {   # the ice, its lines, a second line colour, the boards, what is around it, the machine
    'day': ((214, 232, 242), (206, 42, 52), (36, 84, 190), (246, 246, 248), (40, 48, 62), (222, 62, 52)),
    'night': ((112, 150, 196), (120, 240, 255), (255, 110, 190), (30, 36, 60), (10, 12, 26), (255, 196, 40)),
    'rose': ((246, 214, 222), (226, 60, 110), (120, 60, 150), (255, 250, 250), (92, 40, 62), (60, 170, 180)),
    'mint': ((206, 240, 228), (18, 128, 108), (244, 126, 70), (250, 252, 250), (20, 64, 60), (250, 170, 50)),
    'pond': ((176, 206, 222), (176, 206, 222), (176, 206, 222), (238, 243, 248), (222, 232, 240), (214, 54, 48))}
TRACKS = ['chaos', 'hearts', 'loops']
LINES = ['closing time at the rink', 'the ice, at the end of the night', 'one lap at a time', 'the last strip is the best one']
X0, X1, Y0, Y1, RAD = 96, 984, 372, 1372, 300         # the ice
MW = 118                                             # the machine cleans this wide


def inset(d):
    """The rounded rectangle d px in from the boards, as (centreline points, length): one ring of the drive, clockwise from the top left straight."""
    x0, x1, y0, y1 = X0 + d, X1 - d, Y0 + d, Y1 - d; r = max(8.0, min(RAD - d, (x1 - x0) / 2, (y1 - y0) / 2)); P = []
    arc = lambda cx, cy, a: [(cx + r * math.cos(math.radians(a + 90 * k / 24)), cy + r * math.sin(math.radians(a + 90 * k / 24))) for k in range(25)]
    P += [(x0 + r, y0), (x1 - r, y0)] + arc(x1 - r, y0 + r, -90) + arc(x1 - r, y1 - r, 0) + arc(x0 + r, y1 - r, 90) + arc(x0 + r, y0 + r, 180) + [(x0 + r, y0)]
    return P


class Video(Base):
    STYLE, SECS = 'rink', (13, 18)

    def plan(self, r):
        self.ice = K.pick('ice', sorted(ICES), r); self.kind = K.pick('tracks', TRACKS, r); self.lineno = int(K.pick('line', ['0', '1', '2', '3'], r)); s = self.seed
        ice, l1, l2, boards, out, self.paint = [np.array(c, np.float32) for c in ICES[self.ice]]
        ys, xs = np.mgrid[0:H, 0:W].astype(np.float32); cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
        q = np.maximum(np.abs(xs - cx) - (X1 - X0) / 2 + RAD, 0), np.maximum(np.abs(ys - cy) - (Y1 - Y0) / 2 + RAD, 0)
        sd = np.hypot(*q) + np.minimum(np.maximum(np.abs(xs - cx) - (X1 - X0) / 2 + RAD, np.abs(ys - cy) - (Y1 - Y0) / 2 + RAD), 0) - RAD; self.sd = sd
        # clean ice: the colour, the painted lines under it, long soft reflections of the lamps
        clean = np.empty((H, W, 3), np.float32); clean[:] = ice; clean *= (1 + .018 * noise(H, W, 60, s))[..., None]
        if self.ice != 'pond':
            ln = np.zeros((H, W), np.float32); l2m = np.zeros((H, W), np.float32)
            cv2.line(ln, (X0, int(cy)), (X1, int(cy)), 1, 16, cv2.LINE_AA)
            for y in (Y0 + 330, Y1 - 330): cv2.line(l2m, (X0, y), (X1, y), 1, 16, cv2.LINE_AA)
            cv2.circle(l2m, (int(cx), int(cy)), 132, 1, 6, cv2.LINE_AA); cv2.circle(l2m, (int(cx), int(cy)), 12, 1, -1, cv2.LINE_AA)
            for x in (cx - 236, cx + 236):
                for y in (Y0 + 176, Y1 - 176): cv2.circle(ln, (int(x), int(y)), 92, 1, 6, cv2.LINE_AA); cv2.circle(ln, (int(x), int(y)), 12, 1, -1, cv2.LINE_AA)
            for m, c in ((ln, l1), (l2m, l2)): clean += (c - clean) * (m * .62)[..., None]
        lamp = sum(np.exp(-((xs - x) / 74) ** 2 - ((ys - y) / 230) ** 2) for x in (cx - 210, cx + 210) for y in (Y0 + 250, Y1 - 250))
        self.clean = np.clip(clean * .965 + lamp[..., None] * 46, 0, 255)
        # the skating: tracks cut into a height map, each with a little snow along one edge
        S = 1; hm = np.zeros((H, W), np.float32); snow = np.zeros((H, W), np.float32)
        for k in range(330 if self.kind != 'hearts' else 170):
            x, y = r.uniform(X0, X1), r.uniform(Y0, Y1); a = r.uniform(0, 6.3); L = r.randrange(26, 74); bend = r.gauss(0, .05); kind = self.kind
            if kind == 'loops' and k % 3 == 0: L, bend = 70, r.choice([-1, 1]) * r.uniform(.09, .16)
            P = []
            for j in range(L): a += bend; x += 9 * math.cos(a); y += 9 * math.sin(a); P.append((x, y))
            if kind == 'hearts' and k < 26:
                sc = r.uniform(3.2, 7.5); ox, oy, ro = r.uniform(X0 + 100, X1 - 100), r.uniform(Y0 + 110, Y1 - 110), r.uniform(-.5, .5)
                P = [(16 * math.sin(t) ** 3, -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, 6.3, 60)]
                P = [(ox + sc * (u * math.cos(ro) - v * math.sin(ro)), oy + sc * (u * math.sin(ro) + v * math.cos(ro))) for u, v in P]
            p = (np.array(P) * 16).astype(np.int32); w = r.choice([1, 2, 2, 3]) + (4 if kind == 'hearts' and k < 26 else 0)
            for off in ((0, 0), (12, 7)) if k % 2 else ((0, 0),):
                cv2.polylines(hm, [p + np.array(off) * 16], False, -r.uniform(3, 7), w, cv2.LINE_AA, 4); cv2.polylines(snow, [p + np.array(off) * 16 + 34], False, r.uniform(.4, .95), w, cv2.LINE_AA, 4)
        for k in range(46):                                                            # a hockey stop: a fan of snow
            x, y, a = r.uniform(X0 + 40, X1 - 40), r.uniform(Y0 + 40, Y1 - 40), r.uniform(0, 360); f = np.zeros((160, 160), np.float32)
            cv2.ellipse(f, (80, 80), (r.randrange(30, 62), r.randrange(9, 20)), a, 0, 360, 1, -1, cv2.LINE_AA); f = cv2.GaussianBlur(f, (0, 0), 5)
            x, y = int(x) - 80, int(y) - 80; a0, a1 = max(0, x), max(0, y); snow[a1:y + 160, a0:x + 160] += f[a1 - y:, a0 - x:][:snow[a1:y + 160].shape[0], :snow[:1, a0:x + 160].shape[1]]
        n1 = noise(H, W, 1.4, s + 2); n2 = noise(H, W, 30, s + 3); snow = np.clip(snow * (.7 + .4 * n1) + .22 + .16 * n2 + .07 * n1, 0, 1); hm += snow * 5 + n1 * .5
        rough = clean * .84 * (1 - snow[..., None] * .8) + np.array((250, 252, 255), np.float32) * (.98 if self.ice != 'night' else .74) * snow[..., None] * .8
        self.rough = np.clip(rough * relief(hm, .3)[..., None], 0, 255)
        # around it: boards with a lit top edge, a shadow inside, the floor outside
        o = np.empty((H, W, 3), np.float32); o[:] = out; o *= (1 + .05 * noise(H, W, 3 if self.ice == 'pond' else 1.2, s + 4) + .04 * noise(H, W, 40, s + 5))[..., None]
        o *= (1 - .5 * np.exp(-np.clip(sd - 34, 0, None) / 26))[..., None]; b = np.clip(sd + .5, 0, 1) * np.clip(34 - sd + .5, 0, 1); bev = 1 - .13 * (sd - 17) / 17
        self.over = o * (1 - b[..., None]) + boards * bev[..., None] * b[..., None]; self.inside = np.clip(.5 - sd, 0, 1)[..., None]
        self.shade = (1 - .36 * np.exp(np.clip(sd, None, 0) / 16))[..., None]
        for n in ('clean', 'rough'): setattr(self, n, np.clip(getattr(self, n) * self.shade * self.inside + self.over * (1 - self.inside), 0, 255).astype(np.uint8))
        # the drive
        P = []; d = MW / 2 - 6
        while d < (X1 - X0) / 2 - 8: P += inset(d); d += MW - 22
        P += [(cx, Y0 + (X1 - X0) / 2 - 40), (cx, Y1 - (X1 - X0) / 2 + 40)]
        P = np.array(P); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; keep = np.r_[True, np.diff(L) > 1e-6]; self.P, self.L = P[keep], L[keep]
        self.start = -int(.035 * self.land); self.facts = dict(drive_px=int(self.L[-1]), px_s=int(self.L[-1] / (self.land - self.start) * FPS)); self.ic = float(self.inside.sum()); self.rewind()

    def at(self, i):
        s = self.L[-1] * min(max((i - self.start) / (self.land - self.start), 0), 1); return np.array([np.interp(s, self.L, self.P[:, k]) for k in (0, 1)])

    def rewind(self): self.mask = np.zeros((H, W), np.uint8); self.wet = np.zeros((H // 4, W // 4), np.float32); self.done = self.start - 1; self.last = self.at(self.start); self.ang = 0.0

    def step(self, j):
        p = self.at(j); v = p - self.last; m = np.hypot(*v)
        if m > .3:
            cv2.line(self.mask, tuple(int(q * 16) for q in self.last), tuple(int(q * 16) for q in p), 255, MW, cv2.LINE_AA, 4)
            cv2.line(self.wet, tuple(int(q / 4) for q in self.last), tuple(int(q / 4) for q in p), 1.0, MW // 4)
            a = math.atan2(v[1], v[0]); self.ang += ((a - self.ang + math.pi) % (2 * math.pi) - math.pi) * .42
        self.wet *= .982; self.last = p; self.done = j

    def machine(self, o, p, k):
        """From above: a long body, a snow tank, the seat, the conditioner behind it, two lamps ahead. Our own, no make."""
        S = 3; n = 260; c = n / 2; im = np.zeros((n * S, n * S, 4), np.uint8); R = lambda x0, y0, x1, y1, col, rad=8: self._rr(im, (c + x0) * S, (c + y0) * S, (c + x1) * S, (c + y1) * S, col, rad * S)
        pc = tuple(int(v) for v in self.paint); dk = tuple(int(v * .62) for v in self.paint); lt = tuple(int(min(255, v * 1.12 + 22)) for v in self.paint)
        for x in (-46, 40):
            for y in (-44, 32): R(x - 14, y, x + 14, y + 12, (24, 26, 30), 4)
        R(-98, -58, -64, 58, (70, 76, 88), 6); R(-94, -54, -78, 54, (150, 158, 172), 4)
        R(-66, -38, 74, 38, dk, 14); R(-62, -34, 72, 34, pc, 12); R(-4, -28, 66, 28, lt, 8); R(4, -21, 58, 21, (238, 244, 250), 6); R(-54, -26, -10, 26, (44, 48, 58), 8); R(-46, -13, -22, 13, (92, 98, 112), 6)
        for y in (-24, 16): R(68, y, 78, y + 9, (255, 246, 200), 3)
        cv2.circle(im, (int((c - 30) * S), int(c * S)), 11 * S, (238, 190, 150, 255), -1, cv2.LINE_AA); cv2.circle(im, (int((c - 33) * S), int(c * S)), 10 * S, (40, 60, 120, 255), -1, cv2.LINE_AA)     # the driver, in a cap
        M = cv2.getRotationMatrix2D((c * S, c * S), -math.degrees(self.ang), 1 / S); M[:, 2] += (c + p[0] - int(p[0]) - c * S, c + p[1] - int(p[1]) - c * S)
        pm = im.astype(np.float32); pm[..., :3] *= pm[..., 3:] / 255
        sp = cv2.warpAffine(pm, M, (n, n), flags=cv2.INTER_AREA); x, y = int(p[0]) - n // 2, int(p[1]) - n // 2
        sh = cv2.GaussianBlur(sp[..., 3], (0, 0), 7); roi = o[y + 16:y + 16 + n, x + 12:x + 12 + n]; roi[:] = (roi * (1 - .42 * sh[..., None] / 255)).astype(np.uint8)
        h = np.array([math.cos(self.ang), math.sin(self.ang)]); t = np.array([-h[1], h[0]]); f = np.zeros((H // 4, W // 4), np.float32)              # its lamps on the ice
        cv2.fillPoly(f, [((np.array([p + h * 70 + t * 22, p + h * 250 + t * 92, p + h * 250 - t * 92, p + h * 70 - t * 22])) / 4).astype(np.int32)], .3 + .16 * k)
        f = cv2.resize(cv2.GaussianBlur(f, (0, 0), 7), (W, H)); y0, y1 = max(0, int(p[1]) - 340), min(H, int(p[1]) + 340); o[y0:y1] = np.clip(o[y0:y1] + f[y0:y1, :, None] * self.inside[y0:y1] * np.array((90, 82, 50), np.float32), 0, 255).astype(np.uint8)
        roi = o[y:y + n, x:x + n]; roi[:] = np.clip(roi * (1 - sp[..., 3:] / 255) + sp[..., :3], 0, 255).astype(np.uint8)

    @staticmethod
    def _rr(im, x0, y0, x1, y1, col, r):
        x0, y0, x1, y1, r = (int(v) for v in (x0, y0, x1, y1, r)); r = min(r, (x1 - x0) // 2, (y1 - y0) // 2); c = tuple(col) + (255,)
        cv2.rectangle(im, (x0 + r, y0), (x1 - r, y1), c, -1); cv2.rectangle(im, (x0, y0 + r), (x1, y1 - r), c, -1)
        for x in (x0 + r, x1 - r):
            for y in (y0 + r, y1 - r): cv2.circle(im, (x, y), r, c, -1, cv2.LINE_AA)

    def picture(self, i):
        for j in range(self.done + 1, min(i, self.land) + 1): self.step(j)
        for j in range(max(self.done + 1, self.land), i + 1): self.wet *= .982; self.done = j
        m = self.mask if i < self.land else np.full((H, W), 255, np.uint8); m3 = cv2.merge([m] * 3)
        o = cv2.add(cv2.multiply(self.clean, m3, scale=1 / 255), cv2.multiply(self.rough, 255 - m3, scale=1 / 255))
        w = cv2.resize(cv2.GaussianBlur(self.wet, (0, 0), 2), (W, H))[..., None] * self.inside; o = np.clip(o * (1 - .2 * w) + 12 * w, 0, 255).astype(np.uint8)     # fresh water: darker, then it sets
        pct = 100 * float((m.astype(np.float32)[..., None] / 255 * self.inside).sum()) / self.ic
        if i < self.land: self.machine(o, self.last, float(self.kick[i]))
        else:
            u = (i - self.land) / 32.0; self.machine(o, self.last, 0)
            if u < 1: g = np.exp(-((np.arange(W, dtype=np.float32)[None] + np.arange(H, dtype=np.float32)[:, None] * .5 - 300 - 1600 * u) / 90) ** 2)[..., None] * self.inside; o = np.clip(o + 80 * g, 0, 255).astype(np.uint8)
        light = self.ice == 'pond'; ink = (30, 40, 56) if light else (255, 255, 255); hit = (20, 130, 90) if light else (150, 255, 180); end = i >= self.land
        return self.type(o, [(LINES[self.lineno], BODY, 58, ink, W / 2, 286), ('100%' if end else '%d%%' % min(99, int(pct)), HEAD, 92, hit if end else ink, W / 2 - 110, 1450), ('smooth', BODY, 50, ink, W / 2 + 140, 1454)], credit=(60, 70, 88) if light else (180, 186, 200), cy=1524)


if __name__ == '__main__': main(Video)
