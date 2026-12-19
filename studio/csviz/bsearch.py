"""One number in a sorted list of a million: binary search checks the middle, throws half away, and the camera zooms
into what is left, once a beat, until the cells are big enough to read. Under it, a linear scan on the same clock
(one check a beat) has barely started. The list is 1 .. 1,000,000, the target is drawn from the seed, every step is
the real algorithm's. The `duo` knob (studio/duo.py): one of the network's two characters is the probe that drops on the
middle, the other walks the one-by-one bar (or none: the white dot and the plain bar)."""
import math, random
from core import *
import knobs as K
import duo as _duo

N = 1_000_000
X0, X1, YS = 70, 1010, 760          # the strip
STEP0 = 3.0                          # first check on beat 3, then one a beat


def nice(width):
    raw = width / 4.0; e = 10 ** math.floor(math.log10(max(raw, 1e-9)))
    for m in (1, 2, 5, 10):
        if raw <= m * e: return m * e
    return 10 * e


class Scene:
    beats = 32

    def __init__(self, r):
        self.target = r.randrange(120_000, 880_000)
        lo, hi = 1, N; self.steps = []                     # (lo, hi, mid, verdict) before each check
        while lo <= hi:
            mid = (lo + hi) // 2
            v = 'found' if mid == self.target else ('up' if mid < self.target else 'down')
            self.steps.append((lo, hi, mid, v))
            if v == 'found': break
            if v == 'up': lo = mid + 1
            else: hi = mid - 1
        self.end = STEP0 + len(self.steps)
        self.duo = K.pick('duo', _duo.PICK, random.Random(self.target * 7919 + 19), weights=_duo.ODDS)   # its own dice

    def view(self, b):
        """The visible range at beat b: the live interval of the current step, padded, eased in log width."""
        def box(k):
            if k < 0: return (1 - N * 0.02, N + N * 0.02)
            lo, hi = self.steps[min(k, len(self.steps) - 1)][:2]
            if k >= len(self.steps) - 1:                  # the last: about 11 cells either side of the target
                return (self.target - 3.5, self.target + 3.5)
            pad = max((hi - lo) * 0.06, 3); return (lo - pad, hi + pad)
        k = int(math.floor(b - STEP0)); t = smoother(ramp(b - STEP0 - k, 0.45, 1.0))
        a, c2 = box(k), box(k + 1)
        ca, cb = (a[0] + a[1]) / 2, (c2[0] + c2[1]) / 2; wa, wb = a[1] - a[0], c2[1] - c2[0]
        w = wa * (wb / wa) ** t; cc = lerp(ca, cb, t)
        return cc - w / 2, cc + w / 2

    def draw(self, c, b, f):
        kick = f['kick']
        vlo, vhi = self.view(b)
        X = lambda v: X0 + (v - vlo) / (vhi - vlo) * (X1 - X0)
        k = max(-1, min(int(math.floor(b - STEP0)), len(self.steps) - 1))
        phase = b - STEP0 - k if k >= 0 else 0
        lo, hi = (self.steps[k][:2] if k >= 0 else (1, N))
        if k >= 0 and phase > 0.3 and self.steps[k][3] != 'found':
            mid, v = self.steps[k][2:]
            nlo, nhi = (mid + 1, hi) if v == 'up' else (lo, mid - 1)
            cut = smoother(ramp(phase, 0.3, 0.55))
        else:
            nlo, nhi, cut = lo, hi, 0
        found = k == len(self.steps) - 1 and phase > 0.2
        width = vhi - vlo
        # the strip: the whole visible part dim, the live interval lit; the half being thrown away fades out
        rrect(c, X0 - 6, YS - 46, X1 - X0 + 12, 92, 14); fill(c, (24, 28, 38), 1)
        c.save(); rrect(c, X0 - 6, YS - 46, X1 - X0 + 12, 92, 14); c.clip()
        def band(a, z, col, al):
            xa, xz = max(X(a - 0.5), X0 - 10), min(X(z + 0.5), X1 + 10)
            if xz > xa: c.rectangle(xa, YS - 40, xz - xa, 80); fill(c, col, al)
        band(lo, hi, C['blue'], 0.16 + 0.06 * kick)
        if width >= 12:                                   # a sorted list: thin bars rising left to right
            nb = 140; vs = np.linspace(vlo, vhi, nb)
            for j, v in enumerate(vs):
                if v < 1 or v > N: continue
                x = X0 + (X1 - X0) * j / (nb - 1); hgt = 10 + 62 * j / (nb - 1)
                live = nlo <= v <= nhi
                c.rectangle(x - 2, YS + 38 - hgt, 4, hgt); fill(c, C['blue'] if live else C['grey'], 0.75 if live else 0.25)
        if cut > 0:
            gone = (lo, nlo - 1) if nlo > lo else (nhi + 1, hi)
            band(*gone, BG, 0.75 * cut)
        if width < 12:                                    # close enough to see the cells and their numbers
            for v in range(int(math.ceil(vlo)), int(vhi) + 1):
                x = X(v); cw = (X1 - X0) / width
                rrect(c, x - cw / 2 + 3, YS - 36, cw - 6, 72, 8)
                hit = found and v == self.target
                live = nlo <= v <= nhi
                fill(c, C['yellow'] if hit else (C['blue'] if live else C['dim']), (0.9 if hit else 0.35 if live else 0.25))
                if cw > 38: text(c, '{:,}'.format(v), x, YS, 'semi' if hit else 'mono', min(34, cw * 0.26), (20, 20, 24) if hit else (C['white'] if live else C['grey']), 0.95, 'c')
        c.restore()
        # ticks under the strip
        if width >= 12:
            st = nice(width); v = math.ceil(vlo / st) * st
            while v <= vhi:
                x = X(v)
                if X0 <= x <= X1:
                    c.move_to(x, YS + 50); c.line_to(x, YS + 62); stroke(c, C['grey'], 2)
                    text(c, '{:,}'.format(int(v)), x, YS + 88, 'mono', 24, C['grey'], 0.9)
                v += st
        # the target, always marked, and the middle being checked
        tx = X(self.target)
        if X0 - 20 < tx < X1 + 20:
            poly(c, [(tx, YS - 54), (tx - 12, YS - 74), (tx + 12, YS - 74)]); fill(c, C['yellow'], 1)
        if k >= 0 and not found:
            mid, v = self.steps[k][2:]
            drop = out_back(ramp(phase, 0.0, 0.3)); mx = X(mid)
            c.move_to(mx, YS - 160 + 110 * drop); c.line_to(mx, YS + 44); stroke(c, C['white'], 4, drop)
            if self.duo in _duo.WHO: _duo.head(c, mx, YS - 160 + 110 * drop - 14, 26 + 3 * kick, 0, self.duo, alpha=min(1.0, max(0.0, drop)))
            else: c.arc(mx, YS - 160 + 110 * drop, 10 + 4 * kick, 0, 2 * math.pi); fill(c, C['white'], drop)
            word = 'too small \u2192' if v == 'up' else '\u2190 too big'
            text(c, 'middle: {:,}'.format(mid), W / 2, YS - 230, 'semi', 42, C['white'], drop)
            text(c, word, W / 2, YS - 180, 'bold', 38, C['orange'] if v == 'up' else C['pink'], smooth(ramp(phase, 0.15, 0.35)))
        # the counters
        done = min(k + 1, len(self.steps)) if k >= 0 else 0
        left = (nhi - nlo + 1) if not found else 1
        checks = done
        text(c, 'step %d' % max(done, 0), 270, 1010, 'bold', 64, C['teal'], scale=1 + 0.05 * kick * (not found))
        text(c, '{:,} left'.format(max(left, 1)), 810, 1010, 'bold', 64, C['blue'] if not found else C['yellow'])
        # the decisions as a row of dots
        for j in range(20):
            x = 115 + j * 45; y = 1110
            if j < done:
                st = self.steps[j][3]
                c.arc(x, y, 14, 0, 2 * math.pi); fill(c, {'up': C['orange'], 'down': C['pink'], 'found': C['yellow']}[st], 1)
            else:
                c.arc(x, y, 14, 0, 2 * math.pi); stroke(c, C['dim'], 2.5)
        # the linear scan on the same clock: one check a beat
        ly = 1300
        text(c, 'checking one by one, same speed:', 70, ly - (88 if self.duo in _duo.WHO else 60), 'semi', 34, C['white'], 0.9, 'l')
        rrect(c, 70, ly - 14, 940, 28, 14); fill(c, C['dim'], 0.6)
        px = 70 + 940 * checks / N
        rrect(c, 70, ly - 14, max(28, px - 70), 28, 14); fill(c, C['red'], 1)
        if self.duo in _duo.WHO: _duo.head(c, 70 + max(28, px - 70), ly - 6, 24, 4 * math.sin(b * math.pi), _duo.other(self.duo))
        tx2 = 70 + 940 * self.target / N
        poly(c, [(tx2, ly - 22), (tx2 - 11, ly - 40), (tx2 + 11, ly - 40)]); fill(c, C['yellow'], 0.9)
        text(c, 'checked {:,} of 1,000,000'.format(checks), 70, ly + 56, 'mono', 30, C['grey'], 1, 'l')
        if b > self.end + 0.4:
            e = smooth(ramp(b, self.end + 0.4, self.end + 1.4))
            rrect(c, 90, 1500, W - 180, 170, 28); fill(c, C['yellow'], 0.1 * e)
            text(c, 'binary search: %d checks' % len(self.steps), W / 2, 1550, 'bold', 46, C['yellow'], e)
            text(c, 'one by one: {:,} checks'.format(self.target), W / 2, 1616, 'semi', 38, C['red'], e)
        # the question, from frame 0
        text(c, 'find {:,}'.format(self.target), W / 2, 168, 'bold', 66, C['yellow'], scale=1 + 0.03 * kick)
        text(c, 'in a sorted list of a million numbers', W / 2, 240, 'semi', 40, C['white'])
        text(c, 'binary search checks the middle and throws half away', W / 2, 300, 'sans', 30, C['grey'], 0.9)
