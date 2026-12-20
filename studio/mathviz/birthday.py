"""Math In Time: the birthday paradox. Six bars.
python studio/mathviz/birthday.py out.mp4 [--seed N] [--frames a,b,c]

People walk into a room one at a time; each new one is joined to everyone already there, because every pair is a
chance of a shared birthday. The pairs (n(n-1)/2) and the chance that at least two share a birthday
(1 - 365/365 x 364/365 x ... , 365 equally likely days) are computed for the people on screen. `crowd` is how many
come in: 23 (the first room past 50%), 30, 40, 50 or 57 (the first past 99%)."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
N = int(knob('crowd', [23, 30, 40, 50, 57], SEED, 47, weights=[3, 1, 1, 1, 2]))

def chance(n):
    q = 1.0
    for j in range(n): q *= (365 - j) / 365
    return 1 - q
P = [chance(n) for n in range(N + 1)]
assert chance(22) < 0.5 < chance(23) and chance(56) < 0.99 < chance(57)      # what the docstring and the end lines say
GO, FULL = 3.0, 15.0
HITS = {FULL: 0.5, END: 0.9}
CX, CY, R = 540.0, 780.0, 315.0
ANG = [-math.pi / 2 + 2 * math.pi * j / N for j in range(N)]
PT = np.array([(CX + R * math.cos(a), CY + R * math.sin(a)) for a in ANG])
X0, Y0, SZ = int(CX - R - 4), int(CY - R - 4), int(2 * R + 8)
_L = dict(n=0, m=None)
PCT = lambda p: ('%.1f%%' % (100 * p))

def people(k):
    if k < GO: return 0
    return int(min(N, 1 + math.floor((N - 1) * min(1.0, (k - GO) / (FULL - GO)) + 1e-9)))

def web(n):
    """Every pair among the first n people as one mask (kept between frames: lines are only ever added)."""
    if _L['m'] is None or n < _L['n']: _L.update(n=0, m=np.zeros((SZ, SZ), np.uint8))
    q = np.round((PT - (X0, Y0)) * 16).astype(np.int32)
    for b in range(_L['n'], n):
        for a in range(b): cv2.line(_L['m'], tuple(q[a]), tuple(q[b]), 255, 1, cv2.LINE_AA, shift=4)
    _L['n'] = max(_L['n'], n)
    return _L['m']

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k)
    n = people(k) if k >= GO else 0
    if k < TITLE + 0.8:
        m = web(N).astype(np.float32) / 255.0; blit(c, np.array(ST.d, np.float32), X0, Y0, 0.22 * (1 - show), m)
        dots(c, PT, 13, mix(ST.bg, ST.fg, 0.5), 1 - show)
    if n:
        m = web(n).astype(np.float32) / 255.0; blit(c, np.array(ST.d, np.float32), X0, Y0, min(0.9, 0.35 + 3.0 / n), m)
        if n > 1 and k < FULL + 0.5:                           # the newest person's lines, bright
            for a in range(n - 1): poly(c, [PT[a], PT[n - 1]], ST.c, 2)
        dots(c, PT[:n], 14, ST.fg); dots(c, PT[n - 1:n], 17 + 5 * kick, ST.c)
    hook(c, ST, k, kick, [('%d people in a room.' % N, 80, ST.fg, 330), ('what are the odds', 70, ST.fg, 1240), ('two share a birthday?', 92, ST.a, 1345)])
    chips(c, ST, k, [(GO, GO + 4, 1, 'each new person meets everyone', ST.c), (GO + 4, FULL, 2, 'every pair is a chance to match', ST.d), (FULL, END, 3, 'the pairs pile up fast', ST.a)])
    if GO <= k < END and n:
        pairs = n * (n - 1) // 2
        label(c, 'people', INTER, 42, ST.muted, 150, 1195, 1, 'l'); label(c, str(n), MONO, 56, ST.fg, 930, 1195, 1, 'r')
        label(c, 'pairs', INTER, 42, ST.d, 150, 1262, 1, 'l'); label(c, commas(pairs), MONO, 56, ST.d, 930, 1262, 1, 'r')
        x0, x1, y = 150, 930, 1345
        fill(c, [(x0, y - 16), (x1, y - 16), (x1, y + 16), (x0, y + 16)], mix(ST.bg, ST.fg, 0.12), 1)
        xe = x0 + (x1 - x0) * P[n]; fill(c, [(x0, y - 16), (xe, y - 16), (xe, y + 16), (x0, y + 16)], ST.a, 1)
        xm = (x0 + x1) / 2; poly(c, [(xm, y - 26), (xm, y + 26)], ST.fg, 2); label(c, '50%', INTER, 30, ST.muted, xm, y - 46, 1)
        put(c, PCT(P[n]) + ' chance of a match', FONT, 70, ST.a, 1440, 1, 1 + 0.03 * kick)
    if k >= END:
        e = pop(k, END); put(c, '%d people: %s' % (N, PCT(P[N])), FONT, 112, ST.a, 1235, e, e * (1 + 0.05 * kick))
        put(c, 'that two of them share a birthday.', INTER, 46, ST.fg, 1335, rise(k, END + 1.0, 0.6))
        put(c, 'not %d chances: %s pairs, each one a chance.' % (N, commas(N * (N - 1) // 2)), INTER, 40, ST.muted, 1410, rise(k, END + 2.4, 0.6))
        put(c, 'it passes 50% at just 23 people.', INTER, 40, ST.muted, 1464, rise(k, END + 3.4, 0.6))
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, CX, CY)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
