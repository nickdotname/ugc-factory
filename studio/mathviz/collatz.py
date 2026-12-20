"""Math In Time: the Collatz conjecture ("3n + 1"). Six bars.
python studio/mathviz/collatz.py out.mp4 [--seed N] [--frames a,b,c]

Pick a number. Even: halve it. Odd: times 3, plus 1. The path of `start` is computed and drawn step by step (the
height is the number), with the rule applied at each step named; the step count and the peak on the last frame are
counted from that path. Every start up to 2^68 has been checked by computer (Barina, 2020); nobody has a proof."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
START = int(knob('start', [27, 97, 871, 703, 6171, 31, 73, 649, 327, 255], SEED, 61))
PATH = [START]
while PATH[-1] != 1: PATH.append(PATH[-1] // 2 if PATH[-1] % 2 == 0 else 3 * PATH[-1] + 1)
STEPS = len(PATH) - 1; PEAK = max(PATH); PEAK_AT = PATH.index(PEAK)
assert all(b == (a // 2 if a % 2 == 0 else 3 * a + 1) for a, b in zip(PATH, PATH[1:])) and PATH[-1] == 1
GO, FULL = 3.0, 15.0
HITS = {FULL: 0.6, END: 0.9}
X0, X1, Y0, Y1 = 130.0, 950.0, 1090.0, 500.0
PX = lambda s: X0 + (X1 - X0) * s / STEPS
PY = lambda v: Y0 - (Y0 - Y1) * v / PEAK
PTS = np.array([(PX(s), PY(v)) for s, v in enumerate(PATH)])

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k)
    poly(c, [(X0, Y0), (X1, Y0)], mix(ST.bg, ST.muted, 0.5), 2); poly(c, [(X0, Y0), (X0, Y1 - 20)], mix(ST.bg, ST.muted, 0.5), 2)
    if k < TITLE + 0.8: poly(c, PTS, mix(ST.bg, ST.d, 0.32 * (1 - show)), 4)
    s = STEPS * min(1.0, max(0.0, (k - GO) / (FULL - GO))); n = int(s); f = s - n
    if k >= GO:
        head = PTS[n] + (PTS[min(STEPS, n + 1)] - PTS[n]) * f
        poly(c, np.vstack([PTS[:n + 1], head]), ST.d, 4, glow=(0.6 + kick) * ST.glow)
        if n >= PEAK_AT:
            px, py = PTS[PEAK_AT]; circle(c, (px, py), 12, ST.c, 3)
            label(c, 'peak ' + commas(PEAK), FONT, 40, ST.c, min(max(px, 260), 820), py - 44, rise(k, GO + (FULL - GO) * PEAK_AT / STEPS, 0.3))
        circle(c, tuple(head), 11 + 5 * kick, ST.a, -1)
        label(c, 'steps →', INTER, 32, ST.muted, X1, Y0 + 34, 1, 'r'); label(c, str(START), MONO, 34, ST.muted, X0 + 8, PY(START) - 28 if PY(START) < Y0 - 60 else Y0 + 34, 1, 'l')
    hook(c, ST, k, kick, [('pick a number: %s.' % commas(START), 80, ST.fg, 330), ('even? halve it.  odd? ×3, +1.', 54, ST.fg, 1235), ('does it always', 74, ST.fg, 1330), ('reach 1?', 124, ST.a, 1440)])
    chips(c, ST, k, [(GO, GO + 4, 1, 'even: ÷ 2.   odd: × 3 + 1', ST.d), (GO + 4, FULL, 2, 'it climbs, it crashes', ST.c), (FULL, END, 3, 'and it lands on 1', ST.a)])
    if GO <= k < END:
        v = PATH[n]
        put(c, commas(v), FONT, 112, ST.a if v == 1 else ST.fg, 1215, 1, 1 + 0.04 * kick)
        if n < STEPS: put(c, 'even: ÷ 2  →  %s' % commas(PATH[n + 1]) if v % 2 == 0 else 'odd: × 3 + 1  →  %s' % commas(PATH[n + 1]), MONO, 46, ST.d if v % 2 == 0 else ST.c, 1325, 1)
        else: put(c, 'it reached 1.', MONO, 46, ST.a, 1325, 1)
        put(c, 'step %d of %d' % (n, STEPS), INTER, 42, ST.muted, 1410, 1)
    if k >= END:
        e = pop(k, END); put(c, '%s → 1' % commas(START), FONT, 124, ST.a, 1230, e, e * (1 + 0.05 * kick))
        put(c, 'in %d steps, after climbing to %s.' % (STEPS, commas(PEAK)), INTER, 44, ST.fg, 1335, rise(k, END + 1.0, 0.6))
        put(c, 'checked for every start up to 2⁶⁸.', INTER, 42, ST.muted, 1408, rise(k, END + 2.3, 0.6))
        put(c, 'nobody has proved it always will.', INTER, 42, ST.c, 1464, rise(k, END + 3.4, 0.6))
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, 540, 800)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
