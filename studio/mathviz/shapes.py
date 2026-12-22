"""Math In Time: "every shape has a wave." Four shapes traced at once, six bars.
python studio/mathviz/shapes.py out.mp4 [--seed N] [--frames a,b,c]

A dot runs round each shape at a steady speed, all in the same time, and its height is drawn out to the right: a circle gives a sine, a
polygon a wave with corners. All four go at the same time, the whole page on screen from frame 0 (the scout's
2026-12-21 note: everything at once is what people replay). Then the four waves slide onto one another: the more
sides, the closer to the sine. How far each is from it is measured from the wave drawn (its largest gap, as a share
of the wave's height). `sides` picks the polygons."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
SET = [int(v) for v in knob('sides', ['3-4-6', '3-5-8', '4-6-10'], SEED, 97).split('-')] + [0]      # 0: the circle
NAMES = {3: 'triangle', 4: 'square', 5: 'pentagon', 6: 'hexagon', 8: 'octagon', 10: 'decagon', 0: 'circle'}
GO, FULL, JOIN = 2.6, 14.6, 15.6                              # the dots run; both turns are drawn; the waves meet
HITS = {JOIN + 1.4: 0.5, END: 0.9}
ROWS = [530.0, 760.0, 990.0, 1220.0]; SX, R = 190.0, 92.0; WX0, WX1 = 310.0, 985.0; TURNS = 2
COLS = [ST.c, ST.a, ST.b, ST.d] if ST.theme != 'mono' else [(255, 255, 255), (190, 255, 90), (255, 122, 92), (92, 190, 255)]     # mono has two colours; four shapes need four
M = 720

def walk(n):
    """M + 1 points round the shape at a steady speed, from the rightmost point, anticlockwise, y up, on the unit circle."""
    if not n: th = np.linspace(0, 2 * np.pi, M + 1); return np.stack([np.cos(th), np.sin(th)], 1)
    v = np.stack([np.cos(2 * np.pi * np.arange(n + 1) / n), np.sin(2 * np.pi * np.arange(n + 1) / n)], 1)
    u = np.linspace(0, n, M + 1); j = np.minimum(n - 1, u.astype(int)); f = (u - j)[:, None]
    return v[j] * (1 - f) + v[j + 1] * f

PATH = [walk(n) for n in SET]
SINE = np.sin(np.linspace(0, 2 * np.pi, M + 1))
OFF = [float(np.abs(p[:, 1] - SINE).max()) / 2 for p in PATH]    # the largest gap, of the sine's full height (2)
assert OFF[-1] < 1e-12 and all(a > b for a, b in zip(OFF, OFF[1:]))   # the claim: fewer sides, further from the sine
WAVE = [np.concatenate([p[:-1, 1]] * TURNS + [p[-1:, 1]]) for p in PATH]
XS = np.linspace(0, 1, len(WAVE[0]))

def frame(i):
    k, kick, c = begin(CL, BG, i)
    u = float(np.clip((k - GO) / (FULL - GO), 0, 1)); m = int(round(u * (len(XS) - 1)))
    j = float(ease_in_out((k - JOIN) / 1.4)); gone = 1 - float(ease_out((k - JOIN) / 0.7)); quiet = 0.30 * (1 - float(ease_out((k - GO) / 6.0)))
    for r, (p, w, col) in enumerate(zip(PATH, WAVE, COLS)):
        y0 = ROWS[r] + (775 - ROWS[r]) * j; amp = R + (190 - R) * j; x0 = WX0 + (110 - WX0) * j
        X = x0 + (WX1 - x0) * XS; Y = y0 - amp * w
        if gone > 0.01:
            poly(c, np.stack([SX + R * p[:, 0], y0 - R * p[:, 1]], 1), mix(ST.bg, col, gone), 5, closed=True)
            q = p[m % M]; px, py = SX + R * q[0], y0 - R * q[1]
            if m: poly(c, [(px, py), (X[m], Y[m])], mix(ST.bg, ST.fg, 0.38 * gone), 2)
            circle(c, (px, py), 13 + 4 * kick, mix(ST.bg, ST.fg, gone), -1)
        if quiet > 0.01: poly(c, np.stack([X, Y], 1), mix(ST.bg, col, quiet), 3)      # the finished waves, faint, from frame 0
        if m > 1:
            poly(c, np.stack([X[:m + 1], Y[:m + 1]], 1), col, 6, glow=(0.4 + 0.6 * kick) * ST.glow)
            if gone > 0.01 and u < 1: circle(c, (X[m], Y[m]), 9 + 3 * kick, ST.fg, -1)
    hook(c, ST, k, kick, [('every shape has a wave', 86, ST.fg, 350)], until=99)      # the title stays: the page is whole on frame 0
    if k < JOIN:
        a = 1 - float(ease_out((k - JOIN + 0.5) / 0.5))
        put(c, 'one lap each, in the same time. how high is the dot?', INTER, 42, ST.muted, 1405, a)
    e = rise(k, JOIN + 1.4, 0.5)
    for r, (n, o, col) in enumerate(zip(SET, OFF, COLS)):          # how far each is from the sine, measured
        x = 540 + (r - 1.5) * 215
        label(c, NAMES[n], INTER, 38, col, x, 1080, e); label(c, 'a sine' if not n else '%.0f%% off' % (100 * o) if o >= 0.095 else '%.1f%% off' % (100 * o), MONO, 32, ST.fg, x, 1130, e)
    payoff(c, ST, k, kick, [('more sides, closer to a sine', ST.a)], ST.a, ['a circle, drawn out in time, is exactly one.'], at=END, y=1275, size=78)
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, 540, 800)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
