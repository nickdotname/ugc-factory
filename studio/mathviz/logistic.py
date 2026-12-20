"""Math In Time: the logistic map: one rule, order, then chaos. Six bars.
python studio/mathviz/logistic.py out.mp4 [--seed N] [--frames a,b,c]

x -> r x (1 - x), again and again. For each r the values x ends up visiting are plotted above it (the bifurcation
diagram, computed: 600 steps thrown away, 500 kept, per column) while r sweeps from 2.6 to 4; beside it the first
40 steps at the current r, from the start value `x0`. The line under r says how many values it settles on: that
count is measured from the orbit at that r (a repeat to within 1e-6 after 20,000 steps), so the period-3 window
in the chaos shows up too."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
X_START = float(knob('x0', [0.2, 0.3, 0.4, 0.6, 0.7], SEED, 83))
R0, R1 = 2.6, 4.0
GO, FULL = 3.0, 16.0
HITS = {FULL: 0.6, END: 0.9}
DX0, DX1, DY0, DY1 = 150, 930, 425, 850                    # the diagram's box
TY0, TY1 = 955, 1150                                       # the time series under it
COLS_N = DX1 - DX0; ROWS_N = DY1 - DY0
RS = np.linspace(R0, R1, COLS_N)
def diagram():
    x = np.full(COLS_N, 0.37); img = np.zeros((ROWS_N, COLS_N), np.float32)
    for _ in range(600): x = RS * x * (1 - x)
    cols = np.arange(COLS_N)
    for _ in range(500):
        x = RS * x * (1 - x); np.add.at(img, (np.clip(((1 - x) * (ROWS_N - 1)).astype(int), 0, ROWS_N - 1), cols), 1.0)
    img = np.minimum(1.0, img / 6.0) ** 0.5
    return cv2.dilate(img, np.ones((3, 3), np.uint8))
DIAG = diagram()

_P = {}
def settles(r):
    """How many values the orbit ends up cycling through at this r (1, 2, 4, ... or 3 in the window), or 0: none found up to 64."""
    key = round(r, 4)
    if key not in _P:
        x = 0.37                                           # not 0.5: at r = 4 that start lands exactly on 0 and stays
        for _ in range(20000): x = r * x * (1 - x)
        orb = [x]
        for _ in range(128): orb.append(r * orb[-1] * (1 - orb[-1]))
        _P[key] = next((p for p in range(1, 65) if all(abs(orb[j + p] - orb[j]) < 1e-6 for j in range(64))), 0)
    return _P[key]
assert settles(2.8) == 1 and settles(3.2) == 2 and settles(3.5) == 4 and settles(3.83) == 3 and settles(3.9) == 0 and settles(4.0) == 0

def r_at(k): return R0 + (R1 - R0) * float(np.clip((k - GO) / (FULL - GO), 0, 1))

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k)
    r = r_at(k); col_n = int(round((r - R0) / (R1 - R0) * (COLS_N - 1)))
    box = [(DX0, DY0), (DX1, DY0), (DX1, DY1), (DX0, DY1)]
    fill(c, box, mix(ST.bg, ST.fg, 0.04), 1)
    if k < TITLE + 0.8: blit(c, np.array(ST.d, np.float32), DX0, DY0, 0.45 * (1 - show), DIAG)
    if k >= GO and col_n > 0:
        blit(c, np.array(ST.d, np.float32), DX0, DY0, 1.0, DIAG[:, :col_n + 1])
        if k < FULL + 0.5: poly(c, [(DX0 + col_n, DY0), (DX0 + col_n, DY1)], ST.a, 3)
    poly(c, box, mix(ST.bg, ST.muted, 0.6), 2, closed=True)
    for rv in (3.0, 3.5, 4.0): label(c, '%.1f' % rv, MONO, 30, ST.muted, DX0 + (rv - R0) / (R1 - R0) * (COLS_N - 1), DY1 + 28, 0.4 + 0.6 * show)
    label(c, 'r', FONT, 40, ST.a, DX0 + 30, DY1 + 28, 0.4 + 0.6 * show); label(c, 'where x ends up', INTER, 32, ST.muted, DX0 + 14, DY0 + 26, show, 'l')
    if k >= GO:                                            # the first 40 steps at this r
        x = X_START; ys = [x]
        for _ in range(40): x = r * x * (1 - x); ys.append(x)
        pts = [(DX0 + (DX1 - DX0) * j / 40, TY1 - (TY1 - TY0) * v) for j, v in enumerate(ys)]
        poly(c, pts, mix(ST.bg, ST.c, 0.9), 3); dots(c, pts, 6, ST.c)
        label(c, '40 steps from x = %.1f' % X_START, INTER, 32, ST.muted, DX1, TY0 - 30, 1, 'r')
    hook(c, ST, k, kick, [('one rule, repeated:', 70, ST.fg, 335), ('x → r·x·(1 − x)', 84, ST.fg, 1240), ('order, then chaos.', 112, ST.a, 1360)])
    chips(c, ST, k, [(GO, GO + 4, 1, 'turn r up, slowly', ST.a), (GO + 4, FULL, 2, 'it splits: 1, 2, 4, 8 …', ST.d), (FULL, END, 3, 'same rule the whole way', ST.c)])
    if GO <= k < END:
        p = settles(r)
        put(c, 'r = %.3f' % r, MONO, 96, ST.a, 1235, 1, 1 + 0.03 * kick)
        words = {1: 'x settles on 1 value', 0: 'chaos: x never settles'}.get(p, 'x cycles round %d values' % p)
        put(c, words, FONT, 62, ST.c if p == 0 else ST.fg, 1340, 1)
        put(c, 'x → r·x·(1 − x)', MONO, 48, ST.muted, 1432, 1)
    if k >= END:
        e = pop(k, END); put(c, 'order → chaos', FONT, 120, ST.a, 1245, e, e * (1 + 0.05 * kick))
        put(c, 'one rule: x → r·x·(1 − x). only r changed.', INTER, 44, ST.fg, 1352, rise(k, END + 1.2, 0.6))
        put(c, 'it splits 1, 2, 4, 8 … chaos by r ≈ 3.57.', INTER, 40, ST.muted, 1420, rise(k, END + 2.5, 0.6))
        put(c, 'the logistic map (Robert May, 1976)', INTER, 38, ST.muted, 1470, rise(k, END + 3.3, 0.6))
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, 540, 800)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
