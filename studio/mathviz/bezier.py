"""Math In Time: "how does a computer draw a smooth curve?" Bezier curves by de Casteljau, six bars.
python studio/mathviz/bezier.py out.mp4 [--seed N] [--frames a,b,c]

A few control points joined by straight lines. A dot slides along every line at the same fraction t; join those
dots and slide dots along the new lines, until one dot is left: it traces the curve. Nothing but straight lines
and one number. The construction drawn is the real one (the last dot equals the Bernstein-polynomial point, asserted).
`curve` is the set of control points."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
CURVES = {'arch': [(170, 1060), (290, 470), (790, 470), (910, 1060)],
          'ess': [(170, 1000), (760, 1110), (320, 450), (910, 580)],
          'loop': [(300, 1070), (940, 500), (140, 500), (780, 1070)],
          'hook': [(180, 580), (900, 470), (930, 1090), (400, 1000)],
          'wave': [(150, 780), (345, 440), (540, 1120), (735, 440), (930, 780)],
          'swoop': [(160, 520), (200, 1100), (640, 1120), (920, 480)]}
NAME = knob('curve', sorted(CURVES), SEED, 71)
CP = np.array(CURVES[NAME], np.float64); D = len(CP) - 1
GO, SLIDE, TRACE, FULL = 3.0, 4.0, 6.5, 15.0
HITS = {SLIDE: 0.3, TRACE: 0.4, FULL: 0.7, END: 0.9}
LV = [ST.muted, ST.d, ST.c, ST.b, ST.a]

def levels(t):
    """de Casteljau: every level of points, from the control points down to the one point on the curve."""
    out = [CP]
    while len(out[-1]) > 1: out.append(out[-1][:-1] * (1 - t) + out[-1][1:] * t)
    return out

def bernstein(t): return sum(math.comb(D, j) * (1 - t) ** (D - j) * t ** j * CP[j] for j in range(D + 1))
assert all(np.allclose(levels(t)[-1][0], bernstein(t)) for t in (0.0, 0.25, 0.5, 0.9, 1.0))
CURVE = np.array([levels(t)[-1][0] for t in np.linspace(0, 1, 301)])

def tt(k):
    if k < SLIDE: return 0.0
    if k < TRACE: return 0.25 * float(ease_in_out((k - SLIDE) / (TRACE - SLIDE - 0.5)))
    return min(1.0, 0.25 + 0.75 * (k - TRACE) / (FULL - TRACE))

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k)
    if k < TITLE + 0.8: poly(c, CURVE, mix(ST.bg, ST.a, 0.4 * (1 - show) + 0.0), 7)
    t = tt(k); L = levels(t)
    fade = 1 - float(ease_out((k - FULL - 0.6) / 1.2))     # the scaffolding goes once the curve is whole
    if k >= GO - 0.6 or k < TITLE + 0.8:
        a0 = (0.35 + 0.65 * show) * (0.25 + 0.75 * fade)
        poly(c, CP, mix(ST.bg, ST.muted, 0.8 * a0), 3)
        for j, p in enumerate(CP):
            circle(c, tuple(p), 15, mix(ST.bg, ST.fg, a0), -1)
    if k >= SLIDE and fade > 0.02:
        depth = D if k >= TRACE else (1 if k < SLIDE + 1.2 else min(D, 2 + int((k - SLIDE - 1.2) / 0.6)))
        for lv in range(1, depth + 1):
            col = mix(ST.bg, LV[min(lv, 4)] if lv < D else ST.a, fade)
            if len(L[lv]) > 1: poly(c, L[lv], col, 3)
            if lv < D: dots(c, L[lv], 10, col)
    if t > 0:
        m = max(2, int(t * 300) + 1); poly(c, np.vstack([CURVE[:m], L[-1]]) if k >= TRACE else CURVE[:2], ST.a, 8, glow=(0.7 + kick) * ST.glow) if k >= TRACE else None
        if k >= TRACE and fade > 0.02: circle(c, tuple(L[-1][0]), 15 + 5 * kick, ST.fg, -1)
    hook(c, ST, k, kick, [('how does a computer', 76, ST.fg, 330), ('draw a', 74, ST.fg, 1250), ('smooth curve?', 124, ST.a, 1365)])
    chips(c, ST, k, [(GO, SLIDE, 1, '%d points, joined by straight lines' % (D + 1), ST.d), (SLIDE, TRACE, 2, 'slide a dot along each line', ST.d), (TRACE, FULL, 3, 'join the dots. repeat. follow the last one', ST.a), (FULL, END, 4, 'only straight lines were used', ST.c)])
    if SLIDE <= k < END:
        put(c, 't = %.2f' % t, MONO, 100, ST.fg, 1215, 1, 1 + 0.03 * kick)
        put(c, 'every dot is this far along its line', INTER, 42, ST.muted, 1310, 1)
        n_lines = sum(len(L[lv]) - 1 for lv in range(D))
        put(c, '%d lines → %d dot → the curve' % (n_lines, 1) if k >= TRACE else '%d points → %d dots' % (D + 1, D), FONT, 58, ST.a if k >= TRACE else ST.d, 1400, 1)
    payoff(c, ST, k, kick, [('a Bézier curve.', ST.a)], ST.a, ['every letter on this screen is drawn this way.', 'de Casteljau worked it out at Citroën in 1959.'], size=112)
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, 540, 800)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
