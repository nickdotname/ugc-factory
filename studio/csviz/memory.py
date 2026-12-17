"""If reading L1 cache took one second: the memory hierarchy as low-poly slabs, a request falling from the CPU through
each level, and each level's real latency scaled up by the same factor (2 x 10^9), counting up as it arrives.

Latencies (the commonly quoted "numbers every programmer should know", rounded; an NVMe SSD for the SSD line): L1 0.5 ns,
L2 7 ns, L3 20 ns, RAM 100 ns, SSD 20 us, hard disk seek 10 ms, a packet to Europe and back from California 150 ms."""
import math
from core import *

LEVELS = [  # name, real seconds, capacity label, colour, slab width (scene units)
    ('L1 cache', 0.5e-9, '64 KB', C['teal'], 70),
    ('L2 cache', 7e-9, '1 MB', C['green'], 100),
    ('L3 cache', 20e-9, '32 MB', C['yellow'], 135),
    ('RAM', 100e-9, '16 GB', C['gold'], 175),
    ('SSD', 20e-6, '1 TB', C['orange'], 215),
    ('hard disk', 10e-3, '8 TB', C['red'], 255),
    ('the internet', 150e-3, 'EU & back', C['pink'], 295),
]
SCALE = 1.0 / LEVELS[0][1]                       # L1 -> 1 second
ARRIVE = [3, 6, 9, 12, 16, 20, 25]               # beats at which the request reaches each level (later ones get more room)
X0, Y0, GAP = 250, 600, 162                      # slab centre x, first row y, row spacing


def human(s):
    """Seconds as a person says them."""
    if s < 59.5: return '%d second%s' % (round(s), '' if round(s) == 1 else 's')
    if s < 3600: m, r = divmod(int(round(s)), 60); return '%d min %d s' % (m, r) if r else '%d min' % m
    if s < 86400 * 1.5: return '%.0f hours' % (s / 3600) if s >= 7200 else '%.1f hours' % (s / 3600)
    if s < 86400 * 45: return '%.0f days' % (s / 86400)
    if s < 86400 * 365.25 * 1.5: return '%.1f months' % (s / (86400 * 30.44))
    return '%.1f years' % (s / (86400 * 365.25))


def real(s):
    if s < 1e-6: return '%g ns' % round(s * 1e9, 1)
    if s < 1e-3: return '%g \u00b5s' % round(s * 1e6, 1)
    return '%g ms' % round(s * 1e3, 1)


class Scene:
    beats = 32

    def __init__(self, r):
        self.r = r

    def row_y(self, k): return Y0 + k * GAP

    def draw(self, c, b, f):
        kick = f['kick']
        # where the request is: falling between rows with an ease, a beat per hop
        k_now = max([k for k, a in enumerate(ARRIVE) if b >= a] or [-1])
        nxt = k_now + 1
        if nxt < len(LEVELS):
            start = ARRIVE[k_now] if k_now >= 0 else 1.0
            t = smoother(ramp(b, ARRIVE[nxt] - 1.0, ARRIVE[nxt]))
            y_from = self.row_y(k_now) if k_now >= 0 else 452
            py = lerp(y_from, self.row_y(nxt), t)
        else:
            py = self.row_y(len(LEVELS) - 1)
        # the camera leans toward the request, then pulls back to show the whole tower
        out = smooth(ramp(b, 27, 30.5))
        z = lerp(1.035, 1.0, out) + 0.008 * kick
        fy = lerp(py, H * 0.52, out)
        c.save()
        c.translate(W / 2, fy); c.scale(z, z); c.translate(-W / 2, -fy + (fy - H * 0.52) * 0.12 * (1 - out))

        # the bus: a dashed line from the CPU down through the slabs, drawn on as the request travels
        c.set_dash([10, 14], -b * 12)
        c.move_to(X0, 470); c.line_to(X0, max(470, py)); stroke(c, C['dim'], 3)
        c.set_dash([])

        # CPU chip on top
        c.save(); c.translate(X0, 452)
        iso(c, -38, -38, 0, 76, 76, 16, (70, 78, 98), edge=(170, 180, 200))
        c.restore()
        text(c, 'CPU', X0 + 92, 446, 'semi', 34, C['white'], 0.9, 'l')

        for k, (name, sec, cap, col, w) in enumerate(LEVELS):
            y = self.row_y(k)
            appear = 1.0                                              # the whole tower is there on frame 0
            if appear <= 0: continue
            lit = ramp(b, ARRIVE[k] - 0.05, ARRIVE[k] + 0.35)
            here = (k == k_now)
            base = mixc((44, 50, 64), col, 0.25 + 0.75 * lit)
            if here: base = mixc(base, (255, 255, 255), 0.18 * kick)
            c.save(); c.translate(X0, y - 10 + (1 - appear) * 40)
            s = appear * (1 + (0.05 * kick if here else 0))
            c.scale(s, s)
            iso(c, -w / 2, -w / 2 * 0.36, 0, w, w * 0.36, 26 + w * 0.08, base, a=min(1, appear), edge=mixc(base, (255, 255, 255), 0.5))
            c.restore()
            # the ripple when the request lands
            rp = ramp(b, ARRIVE[k], ARRIVE[k] + 1.2)
            if 0 < rp < 1:
                c.save(); c.translate(X0, y - 18); c.scale(1, 0.5)
                c.arc(0, 0, 40 + rp * (w * 0.9), 0, 2 * math.pi); stroke(c, col, 4 * (1 - rp), 1 - rp)
                c.restore()
            a_txt = min(1, appear) * (0.45 + 0.55 * lit)
            text(c, name, 470, y - 30, 'semi', 40, C['white'], a_txt, 'l')
            text(c, real(sec) + '  \u00b7  ' + cap, 470, y + 14, 'mono', 27, C['grey'], a_txt * 0.95, 'l')
            if lit > 0:
                cnt = out_cubic(ramp(b, ARRIVE[k], ARRIVE[k] + (1.6 if k < 4 else 2.6)))
                v = (sec * SCALE) ** cnt if cnt < 1 else sec * SCALE        # counts up on a log scale
                pop = out_back(ramp(b, ARRIVE[k], ARRIVE[k] + 0.6))
                text(c, human(v), 1010, y - 12, 'bold', 50, col, min(1, pop), 'r', scale=0.7 + 0.3 * pop + (0.04 * kick if here else 0))

        # the request: a glowing dot with a short trail
        if b >= 1.0:
            for j in range(6):
                yy = py - j * 14 * (1 if nxt < len(LEVELS) and ramp(b, ARRIVE[min(nxt, 6)] - 1, ARRIVE[min(nxt, 6)]) not in (0, 1) else 0)
                c.arc(X0, yy - 30, 11 - j * 1.4 + 3 * kick * (j == 0), 0, 2 * math.pi); fill(c, C['white'], 0.95 - j * 0.15)
        c.restore()

        # the question, held at the top from frame 0
        text(c, 'if reading L1 cache took', W / 2, 168, 'semi', 54, C['white'])
        text(c, '1 second...', W / 2, 238, 'bold', 64, C['teal'], scale=1 + 0.03 * kick)
        text(c, 'the same wait for everything else, scaled 2,000,000,000\u00d7', W / 2, 306, 'sans', 30, C['grey'], 0.9)
        if b >= 25.5:
            a = smooth(ramp(b, 25.6, 26.6))
            rrect(c, 120, 1648, W - 240, 82, 41); fill(c, C['pink'], 0.14 * a)
            text(c, 'every web request is a trip like this', W / 2, 1689, 'semi', 36, C['white'], a)
