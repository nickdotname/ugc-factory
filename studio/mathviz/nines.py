"""Math In Time: "is 0.999... really 1?" Six bars.
python studio/mathviz/nines.py out.mp4 [--seed N] [--frames a,b,c]

A number line, zoomed in ten times on every beat. Each beat adds a 9: the number jumps nine tenths of the way to 1,
and the gap left is a tenth of the last one (written out in full: 0.1, 0.01, ...). After ten 9s the gap is
0.0000000001 and the picture looks exactly the same, so no gap survives all the 9s. Then one line of arithmetic,
`proof`: thirds (1/3 = 0.333..., times 3) or tenx (x = 0.999..., 10x - x = 9). Decimal strings are built exactly."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
PROOF = knob('proof', ['thirds', 'tenx'], SEED, 59)
GO, NIN = 3.0, 10                                          # a 9 a beat on beats 3..12; the question at 13; the line of arithmetic from 14.5
ASK, ALG = GO + NIN, GO + NIN + 1.5
HITS = {ASK: 0.5, END: 0.9}
LY = 870.0; XT, XL = 900.0, 180.0                          # 1 sits at x 900; a whole gap spans 720 px after each zoom
nines = lambda n: '0.' + '9' * n
gap = lambda n: '0.' + '0' * (n - 1) + '1'
from fractions import Fraction
assert all(Fraction(nines(n)) + Fraction(gap(n)) == 1 for n in range(1, NIN + 2))     # the two strings on screen always add to 1

def view(k):
    """(n, g): how many 9s are written, and the gap (as a power of ten, fractional while zooming) that spans the line."""
    if k < GO: return 1, 1.0                               # the cover: 0.9 at the left, its gap of 0.1 across the line
    j = min(NIN - 1, int(math.floor(k - GO))); u = k - GO - j
    z = float(ease_in_out((u - 0.45) / 0.5)) if j < NIN - 1 or u < 1 else 1.0     # the hop on the beat, the zoom in its second half
    return j + 2, j + 1 + min(1.0, z)

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k)
    n, g = view(k)
    X = lambda m: XT - (XT - XL) * 10.0 ** (g - m)        # where 1 - 10^-m is drawn (m = 0: the number before the first 9)
    poly(c, [(90, LY), (990, LY)], mix(ST.bg, ST.fg, 0.6), 4)
    for m in range(0, n + 3):
        x = X(m)
        if 90 <= x <= XT - 6:
            poly(c, [(x, LY - 30), (x, LY + 30)], mix(ST.bg, ST.fg, 0.7), 4)
    poly(c, [(XT, LY - 300), (XT, LY + 70)], ST.a, 6); label(c, '1', FONT, 120, ST.a, XT, LY - 375, 1)
    xs = X(n)
    if k >= GO:
        u = k - GO - (n - 2)
        if u < 0.35: xs = X(n - 1) + (X(n) - X(n - 1)) * float(ease_out(u / 0.3))    # the hop to the new 9
    circle(c, (xs, LY), 22 + 7 * kick, ST.d, -1)
    label(c, nines(n) if n <= 4 else '0.999…9', MONO, 60, ST.d, min(max(xs, 250), 740), LY + 96, 0.5 + 0.5 * show)
    if xs < XT - 40:                                       # the gap, bracketed
        y = LY - 150; poly(c, [(xs, y + 40), (xs, y), (XT, y), (XT, y + 40)], ST.c, 5)
        label(c, 'gap', FONT, 64, ST.c, (xs + XT) / 2, y - 52, (0.5 + 0.5 * show) * min(1.0, (XT - xs) / 300))
    hook(c, ST, k, kick, [('is 0.999…', 110, ST.fg, 350), ('really equal to', 74, ST.fg, 1250), ('1 ?', 150, ST.a, 1375)])
    chips(c, ST, k, [(GO, GO + 3, 1, 'add a 9: nine tenths of the way', ST.d), (GO + 3, ASK, 2, 'zoom in 10×. same picture', ST.c), (ASK, END, 3, 'no gap survives every 9', ST.a)])
    if GO <= k < ALG:
        put(c, nines(n), MONO, 70, ST.d, 1200, 1)
        put(c, 'gap to 1:  ' + gap(n), MONO, 58, ST.c, 1290, 1, 1 + 0.03 * kick)
        put(c, '%d nine%s. zoomed in %s×' % (n, '' if n == 1 else 's', commas(10 ** int(g))), INTER, 42, ST.muted, 1375, 1)
        if k >= ASK: put(c, 'name any gap: enough 9s get inside it.', INTER, 44, ST.fg, 1455, rise(k, ASK, 0.4))
    if ALG <= k < END:
        rows = ['1/3 = 0.333…', '3 × 1/3 = 0.999…', '1 = 0.999…'] if PROOF == 'thirds' else ['x = 0.999…', '10x = 9.999…', '10x − x = 9, so x = 1']
        for j, s in enumerate(rows):
            put(c, s, MONO, 60, ST.a if j == 2 else ST.fg, 1215 + 100 * j, window(k, ALG + 1.0 * j, END - 0.3, 0.3), pop(k, ALG + 1.0 * j, 0.35))
    payoff(c, ST, k, kick, [('0.999… = 1', ST.a)], ST.a, ['not close to 1. the same number, written twice.', 'no gap can fit between them.'], size=124)
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, XT, LY)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
