"""A million items, six complexities. First the curves (operations against n, the axis rescaling as n grows, the fast
growers leaving the chart), then a race against one real clock at one microsecond per operation: O(1) is done in a
microsecond, O(n^2) takes 11.6 days, O(2^n) never finishes in this universe. Every time is computed from n = 10^6."""
import math
from core import *

N = 1_000_000
US = 1e-6
ALGOS = [  # big-O text, colour, f(n) on the chart, seconds at n = 10^6 (log10, since 2^n overflows)
    ('1', C['teal'], lambda n: 1.0, math.log10(1 * US)),
    ('log n', C['green'], lambda n: math.log2(max(n, 1)), math.log10(math.log2(N) * US)),
    ('n', C['yellow'], lambda n: n, math.log10(N * US)),
    ('n log n', C['orange'], lambda n: n * math.log2(max(n, 1)), math.log10(N * math.log2(N) * US)),
    ('n^2', C['red'], lambda n: n * n, math.log10(N * N * US)),
    ('2^n', C['pink'], lambda n: 2.0 ** n, N * math.log10(2) + math.log10(US)),
]
CH = (130, 470, 790, 1150)          # chart box x0, y0, x1, y1
L0, L1 = -6.0, 7.6                  # the race clock, log10 seconds
RACE0, RACE1 = 13.0, 29.5


def dur(lg):
    """log10 seconds -> how a person says it."""
    s = 10 ** lg
    if s < 1e-3: return '%d \u00b5s' % round(s * 1e6)
    if s < 1: return '%d ms' % round(s * 1e3)
    if s < 60: return ('%.1f s' % s) if s < 10 else '%d s' % round(s)
    if s < 3600: return '%d min' % round(s / 60)
    if s < 86400: return '%.1f hours' % (s / 3600)
    if s < 86400 * 365.25: return '%.1f days' % (s / 86400)
    return '%.1f years' % (s / 86400 / 365.25)


class Scene:
    beats = 32

    def __init__(self, r): self.r = r

    def chart(self, c, b, a, kick):
        x0, y0, x1, y1 = CH
        X = lerp(6, 40, smoother(ramp(b, 1.0, 11.0)))                  # n on the right edge grows
        Y = max(12.0, X * math.log2(X) * 1.6)                           # the top keeps up with n log n
        # axes and a few gridlines
        for j in range(1, 5):
            yy = y1 - (y1 - y0) * j / 4; c.move_to(x0, yy); c.line_to(x1, yy); stroke(c, C['dim'], 1.5, a * 0.5)
            text(c, '{:,}'.format(int(Y * j / 4)), x0 - 14, yy, 'mono', 24, C['grey'], a * 0.8, 'r')
        c.move_to(x0, y0 - 10); c.line_to(x0, y1); c.line_to(x1 + 10, y1); stroke(c, C['white'], 3, a)
        for j in range(0, 5):
            xx = x0 + (x1 - x0) * j / 4
            text(c, '%d' % round(X * j / 4), xx, y1 + 30, 'mono', 26, C['grey'], a * 0.8)
        text(c, 'n', x1 + 26, y1 + 2, 'texi', 44, C['white'], a)
        text(c, 'steps', x0, y0 - 36, 'sans', 28, C['grey'], a, 'l')
        labels = []
        for k, (o, col, f, _) in enumerate(ALGOS):
            on = smoother(ramp(b, 0.0 + 0.25 * k, 1.2 + 0.25 * k)) if b > 0 else 1.0   # frame 0: all drawn
            ns = np.linspace(1, X, 160)
            pts = []; gone = None
            for n in ns:
                v = f(n); py = y1 - (y1 - y0) * v / Y
                if py < y0 - 4:
                    pts.append((x0 + (x1 - x0) * n / X, y0 - 4)); gone = n; break
                pts.append((x0 + (x1 - x0) * n / X, py))
            c.save(); c.rectangle(x0, y0 - 6, x1 - x0 + 6, y1 - y0 + 6); c.clip()
            end = partial(c, pts, on); stroke(c, col, 6 + 2 * kick, a)
            c.restore()
            if end is not None and on > 0.98:
                ex, ey = pts[-1]
                if gone: labels.append((ex, y0 - 8, o, col, 'up', gone))
                else: labels.append((x1 + 22, ey, o, col, 'r', None))
        # labels: right-edge ones spread so they never overlap
        right = sorted([l for l in labels if l[4] == 'r'], key=lambda l: -l[1])
        last = y1 + 30
        for ex, ey, o, col, _, _ in right:
            ey = min(ey, last - 50); last = ey
            stack(c, big_o(o, col, 40), x1 + 26, ey, a=a, anchor='l')
        ups = [l for l in labels if l[4] == 'up']
        for j, (ex, ey, o, col, _, gone) in enumerate(ups):
            stack(c, big_o(o, col, 38), ex, ey - 40 - 56 * j, a=a, anchor='c')
            text(c, 'left the chart at n = %d' % round(gone), ex, ey - 84 - 56 * j + 38, 'sans', 24, col, a * 0.8) if j == 0 and False else None

    def race(self, c, b, a, kick):
        lg = lerp(L0, L1, smoother(ramp(b, RACE0 + 0.5, RACE1)))       # the shared clock, log10 seconds
        x0, x1, yt = 380, 980, 580
        # the time axis
        ticks = [(-6, '1 \u00b5s'), (-3, '1 ms'), (0, '1 s'), (math.log10(86400), '1 day'), (math.log10(86400 * 365.25), '1 yr')]
        c.move_to(x0, yt); c.line_to(x1, yt); stroke(c, C['grey'], 2, a)
        for v, s in ticks:
            xx = x0 + (x1 - x0) * (v - L0) / (L1 - L0)
            c.move_to(xx, yt - 8); c.line_to(xx, yt + 8); stroke(c, C['grey'], 2, a)
            text(c, s, xx, yt - 30, 'mono', 26, C['grey'], a)
        cx = x0 + (x1 - x0) * (lg - L0) / (L1 - L0)
        text(c, 'clock', W / 2, 395, 'sans', 30, C['grey'], a)
        text(c, dur(lg), W / 2, 448, 'bold', 64, C['white'], a, scale=1 + 0.04 * kick)
        c.move_to(cx, yt); c.line_to(cx, 1560); stroke(c, C['white'], 2, a * 0.35)
        for k, (o, col, f, T) in enumerate(ALGOS):
            y = 690 + k * 150
            ln = smoother(ramp(b, RACE0 + 0.15 * k - 0.6, RACE0 + 0.15 * k + 0.4)) * a
            if ln <= 0: continue
            done = lg >= T
            stack(c, big_o(o, col, 46), 70, y, a=ln, anchor='l')
            rrect(c, x0, y - 9, x1 - x0, 18, 9); fill(c, C['dim'], 0.5 * ln)
            p = min(lg, T); px = x0 + (x1 - x0) * clamp((p - L0) / (L1 - L0))
            if px > x0 + 2:
                rrect(c, x0, y - 9, px - x0, 18, 9); fill(c, col, ln)
            pulse = 0 if done else 3 * kick
            c.arc(px, y, 15 + pulse, 0, 2 * math.pi); fill(c, col, ln)
            c.arc(px, y, 7, 0, 2 * math.pi); fill(c, (255, 255, 255), ln)
            fin = ramp(lg, T, T + 0.4)
            if done:
                pop = out_back(fin)
                text(c, dur(T), x1, y + 46, 'bold', 38, col, ln, 'r', scale=0.8 + 0.2 * pop)
                text(c, '\u2713', x0 - 26, y + 3, 'sym', 34, col, ln * pop)
            elif T > L1:
                text(c, dur(lg) + ' \u2026 still going', x1, y + 46, 'semi', 34, col, ln * 0.9, 'r')
            else:
                text(c, dur(lg), x1, y + 46, 'semi', 34, C['grey'], ln, 'r')
        # O(2^n): what it would really need
        e = smooth(ramp(b, RACE1 - 0.2, RACE1 + 0.8)) * a
        if e > 0:
            yrs = ALGOS[5][3] - math.log10(86400 * 365.25)
            rrect(c, 90, 1600, W - 180, 110, 26); fill(c, C['pink'], 0.12 * e)
            stack(c, [('it needs 10', 'semi', C['white'], 40), ('{:,}'.format(int(yrs)), 'semi', C['pink'], 26, -16), ('  years', 'semi', C['white'], 40)], W / 2, 1636, a=e)
            text(c, 'the universe is 1.4 \u00d7 10\u00b9\u2070 years old', W / 2, 1684, 'sans', 28, C['grey'], e)

    def draw(self, c, b, f):
        kick = f['kick']
        ca = 1 - smooth(ramp(b, 11.2, 12.6))
        if ca > 0:
            c.save(); c.translate(W / 2, 800); s = 1 - 0.08 * (1 - ca); c.scale(s, s); c.translate(-W / 2, -800 - 60 * (1 - ca))
            self.chart(c, b, ca, kick); c.restore()
        ra = smooth(ramp(b, 12.2, 13.4))
        if ra > 0: self.race(c, b, ra, kick)
        text(c, '1,000,000 items', W / 2, 168, 'bold', 64, C['yellow'], scale=1 + 0.03 * kick)
        text(c, 'six algorithms. one microsecond a step.', W / 2, 240, 'semi', 40, C['white'])
        sub = 'how fast does the work grow?' if b < 12.5 else 'who finishes?'
        text(c, sub, W / 2, 300, 'sans', 32, C['grey'], 0.9)
