"""Math In Time: the Galton board. Random bounces, a bell curve. Six bars.
python studio/mathviz/galton.py out.mp4 [--seed N] [--frames a,b,c]

Balls drop through `rows` rows of pegs; at every peg a ball goes left or right, a fair coin flip (numpy, seeded by
the video's seed). The bars count the balls that have really landed in each slot; at the end the curve the maths
predicts (the binomial: balls x C(rows, slot) / 2^rows) is drawn over them. The number of paths to the middle slot
is computed."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
ROWS = int(knob('rows', [8, 10, 12], SEED, 73))
M = 400
RNG = np.random.default_rng(SEED * 7919 + 73)
FLIP = RNG.integers(0, 2, (M, ROWS)); BIN = FLIP.sum(1)
EXPECT = np.array([M * math.comb(ROWS, j) / 2 ** ROWS for j in range(ROWS + 1)])
MID = math.comb(ROWS, ROWS // 2); ALL = 2 ** ROWS
assert sum(math.comb(ROWS, j) for j in range(ROWS + 1)) == ALL and abs(EXPECT.sum() - M) < 1e-9
GO, FULL, FALL = 3.0, 15.0, 1.6                          # the first ball; the last one lands; beats a ball takes to fall
REL = GO + (FULL - FALL - GO) * np.sqrt(np.arange(M) / M)   # release beats: a trickle, then a flood
LAND = REL + FALL
HITS = {FULL: 0.6, END: 0.9}
TOP, PEG_H = 450.0, 390.0; DY = PEG_H / ROWS; DX = 760.0 / (ROWS + 1)
FLOOR, BAR_H = 1135.0, 255.0
UNIT = BAR_H / max(EXPECT.max() * 1.25, np.bincount(BIN, minlength=ROWS + 1).max())
PEGS = np.array([(540 + (j - r / 2) * DX, TOP + (r + 0.5) * DY) for r in range(ROWS) for j in range(r + 1)])
SLOT_X = lambda j: 540 + (j - ROWS / 2) * DX
# each ball's x after 0..ROWS bounces
XS = 540 + (np.concatenate([np.zeros((M, 1)), np.cumsum(FLIP, 1)], 1) - np.arange(ROWS + 1) / 2) * DX

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k)
    cover = k < TITLE + 0.3
    dots(c, PEGS, 5, mix(ST.bg, ST.muted, 0.9), 0.4 + 0.6 * show)
    landed = np.bincount(BIN[LAND <= k], minlength=ROWS + 1) if not cover else np.bincount(BIN, minlength=ROWS + 1)
    bars = [[(SLOT_X(j) - DX * 0.42, FLOOR), (SLOT_X(j) + DX * 0.42, FLOOR), (SLOT_X(j) + DX * 0.42, FLOOR - UNIT * n), (SLOT_X(j) - DX * 0.42, FLOOR - UNIT * n)] for j, n in enumerate(landed) if n]
    fill_many(c, bars, ST.d, 0.35 * (1 - show) if k < TITLE + 0.8 and cover else 1.0)
    poly(c, [(SLOT_X(0) - DX * 0.6, FLOOR + 2), (SLOT_X(ROWS) + DX * 0.6, FLOOR + 2)], mix(ST.bg, ST.muted, 0.7), 3)
    if not cover:
        air = np.nonzero((REL <= k) & (LAND > k))[0]
        if len(air):
            p = (k - REL[air]) / FALL * (ROWS + 1.6)                   # bounces done (fractional); the last 1.6 is the drop into the slot
            r = np.minimum(ROWS - 1, np.floor(p)).astype(int); f = np.clip(p - r, 0, 1)
            e = f * f * (3 - 2 * f)
            x = np.where(p < ROWS, XS[air, r] + (XS[air, r + 1] - XS[air, r]) * e, XS[air, ROWS])
            y = np.where(p < ROWS, TOP - DY * 0.5 + p * DY - np.sin(np.clip(p - r, 0, 1) * math.pi) * DY * 0.25,
                         TOP + PEG_H - DY * 0.5 + (p - ROWS) / 1.6 * (FLOOR - UNIT * landed[BIN[air]] - (TOP + PEG_H - DY * 0.5)))
            dots(c, np.stack([x, y], 1), 9, ST.a)
    if k >= FULL:                                          # what the maths predicts, over what happened
        a = rise(k, FULL, 0.8)
        pts = [(SLOT_X(j), FLOOR - UNIT * EXPECT[j]) for j in range(ROWS + 1)]
        poly(c, pts, mix(ST.bg, ST.c, a), 5); dots(c, pts, 8, ST.c, a)
    hook(c, ST, k, kick, [('%d balls. every bounce' % M, 72, ST.fg, 322), ('is a coin flip.', 72, ST.fg, 404), ('so why this shape?', 104, ST.a, 1290)])
    chips(c, ST, k, [(GO, GO + 4, 1, 'each peg: left or right, 50/50', ST.a), (GO + 4, FULL, 2, 'more ways to reach the middle', ST.d), (FULL, END, 3, 'the curve the maths predicts', ST.c)])
    if GO <= k < END:
        n = int((LAND <= k).sum())
        put(c, '%d ball%s landed' % (n, '' if n == 1 else 's'), MONO, 60, ST.fg, 1215, 1)
        put(c, '%d bounces each: %s possible paths' % (ROWS, commas(ALL)), INTER, 44, ST.muted, 1300, rise(k, GO + 1))
        put(c, '%s of them end in the middle slot' % commas(MID), FONT, 56, ST.d, 1385, rise(k, GO + 4, 0.4), min(1.0, pop(k, GO + 4)))
        if k >= FULL: put(c, 'predicted there: %.0f balls.  landed: %d' % (EXPECT[ROWS // 2], landed[ROWS // 2]), INTER, 44, ST.c, 1465, rise(k, FULL + 0.5, 0.4))
    payoff(c, ST, k, kick, [('one ball: pure chance.', ST.fg), ('%d balls: a bell curve.' % M, ST.a)], ST.a,
           ['the middle has the most paths: %s of %s.' % (commas(MID), commas(ALL)), 'this board is Francis Galton’s, from the 1870s.'], size=92)
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, 540, 800)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
