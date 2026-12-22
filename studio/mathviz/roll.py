"""Math In Time: "one of these circles draws a straight line." All at once, a loop with no seam, six bars.
python studio/mathviz/roll.py out.mp4 [--seed N] [--frames a,b,c]

Inside one big circle roll four to six smaller ones, 1/2, 1/3 ... of its size, all touching it at the same point; a dot on
each rim draws. They all come home together after one trip round, because the big rim is a whole number of small ones:
as many as it has corners. The half-size one's dot goes straight across (the Tusi couple, 13th century). Everything is on screen
from frame 0: the ring, the circles, the finished curves (faint), the names. The first trip draws, the second
wipes, so the last frame runs into the first. One curve is lit every two or three beats."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
ST.shake = 0
KS = [int(v) for v in knob('wheels', ['2-3-4-5-6-7', '2-3-5-7', '2-4-6-8'], SEED, 101, weights=[2, 1, 1]).split('-')]; TRIP = 12.0; R, CX, CY = 432.0, 540.0, 856.0; M = 1680
dark = sum(ST.bg) < 380
COLS = [(255, 214, 64), (255, 122, 72), (255, 84, 158), (170, 112, 255), (74, 158, 255), (52, 220, 178)] if dark else \
       [(214, 140, 0), (222, 74, 28), (208, 30, 106), (112, 56, 204), (24, 98, 214), (6, 138, 104)]


def dot(k, th):
    """The dot of the circle of radius 1/k rolling in the unit circle, when it touches at the angle th (it starts there)."""
    r = 1.0 / k; return np.stack([(1 - r) * np.cos(th) + r * np.cos((1 - r) / r * th), (1 - r) * np.sin(th) - r * np.sin((1 - r) / r * th)], -1)


TH = np.linspace(0, 2 * np.pi, M + 1); CURVE = {k: dot(k, TH) for k in KS}


def check():
    """Rolls without slipping, closes after one trip, k corners, and k = 2 is a straight line."""
    for k in KS:
        P = CURVE[k]; r = 1.0 / k; c = (1 - r) * np.stack([np.cos(TH), np.sin(TH)], -1)
        assert np.allclose(np.hypot(*(P - c).T), r) and np.allclose(P[0], P[-1])
        spin = np.unwrap(np.arctan2(*(P - c).T[::-1])) - TH                    # the dot's angle from the touching point: rim used = rim passed
        assert np.allclose(np.abs(spin) * r, TH)
        v = np.hypot(*np.diff(P, axis=0).T); rim = np.isclose(np.hypot(*P[:-1].T), 1, rtol=0, atol=1e-6)
        assert rim.sum() == k and v[1:-1].min() < 0.12 * v.max()              # it stands still k times, each time on the big rim
    assert np.abs(CURVE[2][:, 1]).max() < 1e-12


check()


def frame(i):
    k, kick, c = begin(CL, BG, i)
    u = (k % (2 * TRIP)) / TRIP; th = 2 * np.pi * (u % 1.0); m = int(round((u % 1.0) * M)); step = TRIP / len(KS); lit = int(k // step) % len(KS)
    since = k - step * math.floor(k / step)
    S = lambda P: np.stack([CX + R * P[..., 0], CY - R * P[..., 1]], -1)
    circle(c, (CX, CY), R, mix(ST.bg, ST.fg, 0.80), 5)
    for j in reversed(range(len(KS))):
        col = COLS[j]; P = S(CURVE[KS[j]]); on = j == lit; poly(c, P[::3], mix(ST.bg, col, 0.42), 3)
        Q = P[:m + 1] if u < 1 else P[m:]
        if len(Q) > 2: poly(c, Q[::2] if len(Q) % 2 else np.vstack([Q[::2], Q[-1:]]), col, 10 if on else 6, glow=(0.9 if on else 0.35) * ST.glow)
    for j in range(len(KS)):
        r = R / KS[j]; x, y = CX + (R - r) * math.cos(th), CY - (R - r) * math.sin(th); on = j == lit
        circle(c, (x, y), r, mix(ST.bg, COLS[j], 0.95 if on else 0.62), 5 if on else 3); p = S(dot(KS[j], np.array(th)))
        poly(c, [(x, y), tuple(p)], mix(ST.bg, COLS[j], 0.6), 2)
    for j in range(len(KS)):
        p = S(dot(KS[j], np.array(th))); circle(c, tuple(p), (17 if j == lit else 11) + 4 * kick, COLS[j], -1); circle(c, tuple(p), 5, ST.fg if dark else (255, 255, 255), -1)
    hook(c, ST, k, kick, [('one of these circles draws', 66, ST.fg, 268), ('a straight line', 92, COLS[0], 352)], until=99)
    for j, n in enumerate(KS):
        x = 540 + (j - (len(KS) - 1) / 2) * 900 / len(KS); on = j == lit; a = float(ease_out(since / 0.35)) if on else 0
        label(c, '1/%d' % n, MONO, 38 + int(8 * a), COLS[j], x, 1338); label(c, '2 ends' if n == 2 else '%d corners' % n, INTER, 27, mix(ST.muted, ST.fg, a), x, 1388)
    paste(c, tex(r'$x=(R-r)\,\cos\theta+r\,\cos\frac{R-r}{r}\theta$', 46, ST.hx(ST.muted)), 540, 1456)
    put(c, CREDIT, DEJAVU, 27, ST.muted, 1524)
    return np.clip(finish(c, k, 0, 0, 1.0, CX, CY, ST), 0, 255).astype(np.uint8)      # no progress bar: this one has no beginning and no end


if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
