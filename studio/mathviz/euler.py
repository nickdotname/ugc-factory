"""Math In Time: "why is e^(i pi) = -1?" Six bars.
python studio/mathviz/euler.py out.mp4 [--seed N] [--frames a,b,c]

e^z is the limit of (1 + z/n)^n. With z = i*theta, multiplying by (1 + i*theta/n) is a small turn (and a tiny
stretch); doing it n times walks a chain of triangles round the origin. As n doubles the chain hugs the unit circle
and its end lands on e^(i*theta). Every endpoint printed is computed: (1 + i*theta/n)^n. `turn`: pi (-1), third (-1/2 + 0.87i,
a third of a turn), half (i, a quarter turn)."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
TURN = knob('turn', ['pi', 'half', 'third'], SEED, 41, weights=[3, 1, 1])
TH, SYM, GOAL, GOALS, WORDS, TX, TG = {'pi': (math.pi, 'π', -1 + 0j, '−1', 'half a turn', r'\pi', '-1'),
    'half': (math.pi / 2, 'π/2', 1j, 'i', 'a quarter turn', r'\pi/2', 'i'),
    'third': (2 * math.pi / 3, '2π/3', complex(-0.5, math.sqrt(3) / 2), '−½ + 0.87i', 'a third of a turn', r'2\pi/3', r'-\frac{1}{2} + \frac{\sqrt{3}}{2}\,i')}[TURN]
assert abs(GOAL - complex(math.cos(TH), math.sin(TH))) < 1e-12
NS = [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 64, 128, 1000]     # one a beat from GO
GO = 3.0; LIM = GO + len(NS)                                # beat 16: the limit
HITS = {LIM: 0.6, END: 0.9}
OX, OY = 540.0, 800.0
S = {'pi': 128.0, 'third': 170.0, 'half': 215.0}[TURN]     # px per unit: the n = 1, 2 chains overshoot furthest and must stay on screen
OX, OY = {'pi': (540.0, 870.0), 'third': (600.0, 900.0), 'half': (390.0, 920.0)}[TURN]
P = lambda z: (OX + z.real * S, OY - z.imag * S)
def chain(n): return (1 + 1j * TH / n) ** np.arange(n + 1)
CH = {n: chain(n) for n in NS}
assert abs(CH[1000][-1] - GOAL) < 0.02                      # the claim on the last frame: the chain's end is at the goal
ARC = [P(complex(math.cos(t), math.sin(t))) for t in np.linspace(0, 2 * math.pi, 181)]

def zs(z):
    """A complex number as words, to 2 places, never '-0.00'."""
    re, im = round(z.real, 2) + 0.0, round(z.imag, 2) + 0.0
    return '%s%.2f %s %.2fi' % ('−' if re < 0 else '', abs(re), '−' if im < 0 else '+', abs(im))

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k); ax = mix(ST.bg, ST.muted, 0.4)
    poly(c, [(90, OY), (990, OY)], ax, 2); poly(c, [(OX, 430), (OX, 1150)], ax, 2)
    poly(c, ARC, mix(ST.bg, ST.muted, 0.55), 2, closed=True)
    j = int(min(len(NS) - 1, max(0, math.floor(k - GO)))); n = NS[j]
    if show < 1: n = 8
    z = CH[n]; pts = [P(v) for v in z]
    col = ST.d if k < LIM else ST.a
    if n <= 64:
        for v in pts[1:]: poly(c, [(OX, OY), v], mix(ST.bg, col, 0.35 * (0.4 + 0.6 * show)), 2)
    poly(c, pts, mix(ST.bg, col, 0.4 + 0.6 * show), 5, glow=(0.6 + kick) * ST.glow * show)
    if n <= 32: dots(c, pts, 7, ST.fg, 0.4 + 0.6 * show)
    circle(c, pts[-1], 13 + 5 * kick, ST.c, -1)
    gx, gy = P(GOAL); circle(c, (gx, gy), 22 + 8 * math.exp(-max(0, k - LIM) * 3), ST.a if k >= LIM else mix(ST.bg, ST.a, 0.7), 3)
    label(c, GOALS if TURN != 'third' else '−½ + 0.87i', FONT, 46, ST.a, gx + {'pi': -52, 'half': 44, 'third': -175}[TURN], gy + {'pi': 52, 'half': -30, 'third': 40}[TURN], 0.5 + 0.5 * show)
    label(c, '1', FONT, 40, ST.muted, P(1)[0] + 30, OY + 40, show)
    hook(c, ST, k, kick, [('why is', 74, ST.fg, 330)])
    if k < TITLE + 0.8: paste(c, tex(r'$e^{\,i%s} = %s\ ?$' % (TX, TG), 118 if TURN != 'third' else 84, ST.hx(ST.a)), W / 2, 1300, 1 + 0.05 * kick, 1 - float(ease_out((k - TITLE) / 0.5)))
    chips(c, ST, k, [(GO, GO + 4, 1, 'multiply by (1 + i·%s/n), n times' % SYM, ST.d), (GO + 4, LIM, 2, 'more, smaller steps', ST.d), (LIM, END, 3, 'never stop: that is what e to a power means', ST.a)])
    if GO <= k < END:
        e = pop(k, GO + j, 0.3)
        put(c, 'n = %s' % commas(n), FONT, 92, col, 1215, 1, e * (1 + 0.04 * kick))
        paste(c, tex(r'$\left(1 + \frac{i%s}{n}\right)^{n}$' % TX, 42, ST.hx(ST.fg)), 330, 1345, 1, 1)
        label(c, '= ' + zs(z[-1]), MONO, 50, ST.fg, 520, 1345, 1, 'l')
        put(c, '%s small turn%s' % (commas(n), '' if n == 1 else 's') + (': %s' % WORDS if k >= LIM else ''), INTER, 42, ST.muted, 1450, 1)
    if k >= END:
        e = pop(k, END); paste(c, tex(r'$e^{\,i%s} = %s$' % (TX, TG), 118 if TURN != 'third' else 84, ST.hx(ST.a)), W / 2, 1265, e * (1 + 0.05 * kick), min(1, e))
        put(c, 'multiplying by an imaginary number turns you.', INTER, 40, ST.fg, 1400, rise(k, END + 1.6, 0.6))
        put(c, '%s of turning is %s.' % (SYM, WORDS), INTER, 40, ST.muted, 1454, rise(k, END + 2.9, 0.6))
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, OX, OY)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
