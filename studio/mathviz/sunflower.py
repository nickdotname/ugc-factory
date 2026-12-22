"""Math In Time: why sunflowers use the golden angle. Six bars.
python studio/mathviz/sunflower.py out.mp4 [--seed N] [--frames a,b,c]

Seed j sits at angle j x (one fixed turn) and distance sqrt(j) from the middle. With a simple fraction of a turn
(`rival`: 90, 120, 144, 135 degrees) the seeds line up in spokes and most of the head is empty; half a degree off
the golden angle (137 or 138) leaves spiral gaps; at 360/phi² = 137.5077...° they pack evenly. The angle on
screen is the one being drawn."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
RIVAL = float(knob('rival', [90, 120, 144, 135, 137, 138], SEED, 67))
PHI = (1 + math.sqrt(5)) / 2; GOLD = 360.0 / PHI ** 2
assert abs(GOLD - 137.50776405) < 1e-7 and abs(GOLD - 360 * (1 - 1 / PHI)) < 1e-9
SPOKES = {90.0: (1, 4), 120.0: (1, 3), 144.0: (2, 5), 135.0: (3, 8)}.get(RIVAL)        # (turns, seeds) before it repeats
if SPOKES: assert abs(RIVAL * SPOKES[1] - 360 * SPOKES[0]) < 1e-9
M = 500; CX, CY, R = 540.0, 790.0, 335.0
J = np.arange(1, M + 1); RAD = R * np.sqrt(J / M)
GO, TURN, FULL = 3.0, 8.0, 15.0                           # seeds arrive at the rival angle; the angle turns to the golden one; it is there
HITS = {TURN: 0.4, FULL: 0.7, END: 0.9}

def angle(k):
    if k < TITLE + 0.3: return GOLD                        # the cover: the finished head
    return RIVAL + (GOLD - RIVAL) * float(ease_in_out((k - TURN) / (FULL - TURN)))

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k)
    a = angle(k); th = np.radians(a) * J - math.pi / 2
    n = M if k < TITLE + 0.3 or k >= TURN else int(min(M, 24 + (M - 24) * (max(0.0, k - GO) / (TURN - GO - 0.5)) ** 1.5))      # a couple of dozen seeds at once: one dot on its own was a blank second
    P = np.stack([CX + RAD * np.cos(th), CY + RAD * np.sin(th)], 1)[:n]
    circle(c, (CX, CY), R + 16, mix(ST.bg, ST.muted, 0.35), 2)
    col = ST.a if abs(a - GOLD) < 0.005 else ST.d
    dots(c, P, 6.5 + 1.5 * kick, col, 0.35 + 0.65 * show if k < TITLE + 0.8 else 1.0)
    hook(c, ST, k, kick, [('why do sunflowers', 78, ST.fg, 330), ('keep choosing one', 74, ST.fg, 1250), ('angle?', 140, ST.a, 1375)])
    two = '%d/%d of a turn: only %d spokes' % (SPOKES[0], SPOKES[1], SPOKES[1]) if SPOKES else 'half a degree off: gaps spiral out'
    chips(c, ST, k, [(GO, GO + 2.5, 1, 'each seed turns by one fixed angle', ST.d), (GO + 2.5, TURN, 2, two, ST.c), (TURN, FULL, 3, 'now change the angle', ST.d), (FULL, END, 4, 'no spokes, no gaps', ST.a)])
    if GO <= k < END:
        put(c, '%.2f°' % a, MONO, 110, col, 1215, 1, 1 + 0.03 * kick)
        put(c, 'the turn between one seed and the next', INTER, 42, ST.muted, 1310, 1)
        put(c, '%d seeds' % n if k < TURN else ('the golden angle' if k >= FULL else 'same %d seeds, new angle' % M), FONT, 60, ST.fg if k < FULL else ST.a, 1400, 1)
    if k >= END:
        e = pop(k, END); put(c, '%.1f°' % GOLD, FONT, 150, ST.a, 1240, e, e * (1 + 0.05 * kick))
        put(c, 'the golden angle: 360° ÷ φ² = %.4f°' % GOLD, INTER, 44, ST.fg, 1350, rise(k, END + 1.0, 0.6))
        put(c, 'no fraction of a turn fits it, so seeds never line up', INTER, 38, ST.muted, 1418, rise(k, END + 2.3, 0.6))
        put(c, 'and every seed gets the same room.', INTER, 38, ST.muted, 1468, rise(k, END + 2.3, 0.6))
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, CX, CY)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
