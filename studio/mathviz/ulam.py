"""Math In Time: the Ulam spiral. Six bars.
python studio/mathviz/ulam.py out.mp4 [--seed N] [--frames a,b,c]

Write the whole numbers in a square spiral from `centre` (1, 41 or 17) and mark the primes (a sieve). First 49 of
them, numbers showing; then the view pulls back to a 201 x 201 spiral (40,401 numbers), where the primes turn out
to sit along diagonals. The counts on screen are counted from the cells in view. From 41 the main diagonal carries
Euler's n² + n + 41: the run of primes on it is measured, not quoted."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
CENTRE = int(knob('centre', [1, 41, 17], SEED, 89, weights=[2, 2, 1]))
SIDE = 201; HALF = SIDE // 2

def spiral(side):
    """grid[y, x] = the 0-based place along a square spiral (centre 0, first step right, turning anticlockwise)."""
    g = np.zeros((side, side), np.int64); x = y = side // 2; n = 0; g[y, x] = 0
    dx, dy, run = 1, 0, 1
    while True:
        for _ in range(2):
            for _ in range(run):
                x += dx; y += dy; n += 1
                if not (0 <= x < side and 0 <= y < side): return g
                g[y, x] = n
            dx, dy = dy, -dx
        run += 1
ORDER = spiral(SIDE)
assert sorted(ORDER.ravel().tolist()) == list(range(SIDE * SIDE))      # every cell numbered once
TOP = CENTRE + SIDE * SIDE
SIEVE = np.ones(TOP + 1, bool); SIEVE[:2] = False
for p in range(2, int(TOP ** 0.5) + 1):
    if SIEVE[p]: SIEVE[p * p::p] = False
NUM = ORDER + CENTRE; PRIME = SIEVE[NUM]
PM = PRIME.astype(np.float32)
def diag_run():
    """The longest unbroken run of primes on either diagonal through the centre."""
    best = 0
    for d in (np.diagonal(PRIME), np.diagonal(PRIME[::-1])):
        run = 0
        for v in d: run = run + 1 if v else 0; best = max(best, run)
    return best
RUN = diag_run()
GO, OUTB, FULL = 3.0, 8.0, 15.0                            # 49 numbers one by one; the pull back; all 40,401
HITS = {OUTB: 0.4, FULL: 0.6, END: 0.9}
CX, CY, BOXH = 540.0, 800.0, 380.0                         # the spiral's window: 760 px square
S0, S1 = 100.0, 760.0 / SIDE                               # px per cell: at the start, and pulled all the way back
SEQ = np.argsort(ORDER.ravel())                            # cell index for each place along the spiral

def cell_px(k):
    if k < OUTB: return S0
    return S0 * (S1 / S0) ** float(ease_in_out((k - OUTB) / (FULL - OUTB)))

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k)
    cover = k < TITLE + 0.3
    s = S1 if cover else cell_px(k)
    vis = int(min(HALF, math.ceil(BOXH / s - 0.5)))            # cells each side of the centre that are (at least partly) in view
    n_seen = SIDE * SIDE if cover or k >= OUTB else int(min(49, max(0, (k - GO) * 49 / (OUTB - GO - 0.8)) + 1)) if k >= GO else 0
    x0, y0 = int(CX - BOXH), int(CY - BOXH); box = [(x0, y0), (x0 + 760, y0), (x0 + 760, y0 + 760), (x0, y0 + 760)]
    fill(c, box, mix(ST.bg, ST.fg, 0.04), 1)
    if s < 30 or cover:                                    # far out: the primes as lit cells, one picture
        sub = PM[HALF - vis:HALF + vis + 1, HALF - vis:HALF + vis + 1]
        size = int(round((2 * vis + 1) * s))
        m = cv2.resize(sub, (size, size), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_NEAREST)
        o = (size - 760) // 2
        if o > 0: m = m[o:o + 760, o:o + 760]; px, py = x0, y0
        else: px, py = int(CX - size / 2), int(CY - size / 2)
        blit(c, np.array(ST.a, np.float32), px, py, (0.4 * (1 - show)) if cover and k < TITLE + 0.8 else float(ease_out((30 - s) / 8)) if s > 22 else 1.0, np.minimum(1.0, m * (1.0 if s > 6 else 1.25)))
    if s >= 22 and not cover and n_seen:                    # close in: every number, primes filled
        al = float(np.clip((s - 22) / 10, 0, 1)); prim, comp, labels = [], [], []
        for place in range(min(n_seen, (2 * vis + 1) ** 2)):
            gy, gx = divmod(int(SEQ[place]), SIDE); dxc, dyc = gx - HALF, gy - HALF
            if max(abs(dxc), abs(dyc)) > vis: continue
            x, y = CX + dxc * s, CY + dyc * s
            if abs(x - CX) > BOXH - s * 0.3 or abs(y - CY) > BOXH - s * 0.3: continue
            (prim if PRIME[gy, gx] else comp).append((x, y)); labels.append((x, y, int(NUM[gy, gx]), bool(PRIME[gy, gx]), place == n_seen - 1))
        dots(c, prim, s * 0.42, ST.a, al); dots(c, comp, s * 0.42, mix(ST.bg, ST.fg, 0.10), al)
        if s >= 46:
            ta = float(np.clip((s - 46) / 20, 0, 1))
            for x, y, v, isp, new in labels:
                sp = text(str(v), F(MONO, 30 if v < 100 else 24), ST.bg if isp else ST.muted)
                paste(c, sp, x, y, (s / 100.0) * (1.25 if new and k < OUTB else 1.0), ta)
    poly(c, box, mix(ST.bg, ST.muted, 0.6), 2, closed=True)
    hook(c, ST, k, kick, [('write the numbers in a spiral.', 58, ST.fg, 312), ('light up the primes.', 58, ST.fg, 380), ('why do they line up?', 96, ST.a, 1290)])
    chips(c, ST, k, [(GO, OUTB, 1, 'a spiral of numbers from %d' % CENTRE, ST.d), (OUTB, FULL, 2, 'primes lit. now step back', ST.a), (FULL, END, 3, 'diagonals. everywhere', ST.c)])
    if GO <= k < END:
        if k < OUTB: shown_n = n_seen; primes_n = int(PRIME.ravel()[SEQ[:n_seen]].sum())
        else:
            full = int(min(HALF, math.floor(BOXH / s - 0.5 + 1e-9))); side = 2 * full + 1     # the whole cells in view
            shown_n = side * side; primes_n = int(PRIME[HALF - full:HALF + full + 1, HALF - full:HALF + full + 1].sum())
        label(c, 'numbers', INTER, 42, ST.muted, 150, 1245, 1, 'l'); label(c, commas(shown_n), MONO, 56, ST.fg, 930, 1245, 1, 'r')
        label(c, 'primes', INTER, 42, ST.a, 150, 1315, 1, 'l'); label(c, commas(primes_n), MONO, 56, ST.a, 930, 1315, 1, 'r')
        put(c, 'a prime: only 1 and itself divide it' if k < OUTB else 'primes are meant to look random…', INTER, 44, ST.muted, 1410, 1)
    if k >= END:
        e = pop(k, END); put(c, 'the primes line up.', FONT, 104, ST.a, 1250, e, e * (1 + 0.05 * kick))
        put(c, 'Stanisław Ulam doodled this in a meeting in 1963.', INTER, 42, ST.fg, 1350, rise(k, END + 1.2, 0.6))
        extra = 'from 41, one diagonal is %d primes in a row.' % RUN if CENTRE == 41 else 'why the diagonals are so prime-rich: unproven.'
        put(c, extra, INTER, 40, ST.muted, 1410, rise(k, END + 2.5, 0.6))
        if CENTRE == 41: put(c, 'why the diagonals are so prime-rich: unproven.', INTER, 40, ST.muted, 1464, rise(k, END + 3.3, 0.6))
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, CX, CY)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
