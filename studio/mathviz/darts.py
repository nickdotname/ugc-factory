"""Math In Time: "you can find pi by throwing darts." Monte Carlo, six bars.
python studio/mathviz/darts.py out.mp4 [--seed N] [--frames a,b,c]

Random darts land in a square with a circle inside it. The circle covers pi/4 of the square, so 4 x (darts inside) /
(darts thrown) heads for pi. The darts are really thrown (numpy, seeded by the video's seed), the count grows
geometrically to `darts` by beat 15, and every number shown is counted from the darts on screen: the estimate is
whatever it comes out as, with its real error."""
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
N = int(knob('darts', [5000, 10000, 20000, 40000], SEED, 43))
RNG = np.random.default_rng(SEED * 7919 + 43)
XY = RNG.uniform(-1, 1, (N, 2)); IN = (XY ** 2).sum(1) <= 1.0; CUM = np.concatenate([[0], np.cumsum(IN)])
GO, FULL = 3.0, 15.0
HITS = {FULL: 0.5, END: 0.9}
CX, CY, R = 540.0, 790.0, 330.0
SIDE = int(2 * R)
PX = np.clip(np.round((XY[:, 0] + 1) * R).astype(int), 1, SIDE - 2); PY = np.clip(np.round((1 - XY[:, 1]) * R).astype(int), 1, SIDE - 2)
CIN, COUT = np.array(ST.a, np.float32), np.array(ST.d, np.float32)
_L = dict(n=0, img=None, m=None)

def count(k):
    if k < GO: return 0
    return int(min(N, round(N ** min(1.0, (k - GO) / (FULL - GO)))))

def layer(n):
    """The first n darts as a picture (kept between frames: darts are only ever added)."""
    if _L['img'] is None or n < _L['n']:
        _L.update(n=0, img=np.zeros((SIDE, SIDE, 3), np.float32), m=np.zeros((SIDE, SIDE), np.float32))
    a, b = _L['n'], n
    if b > a:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if abs(dx) + abs(dy) == 2 and N > 10000: continue      # a plus-shaped dot when there are many: they stay countable
                _L['img'][PY[a:b] + dy, PX[a:b] + dx] = np.where(IN[a:b, None], CIN, COUT); _L['m'][PY[a:b] + dy, PX[a:b] + dx] = 1.0
        _L['n'] = b
    return _L['img'], _L['m']

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k)
    n = count(k) if show >= 1 or k >= GO else 0
    box = [(CX - R, CY - R), (CX + R, CY - R), (CX + R, CY + R), (CX - R, CY + R)]
    fill(c, box, mix(ST.bg, ST.fg, 0.05), 1)
    if k < TITLE + 0.8:                                    # the cover: every dart, dim, behind the question
        img, m = layer(N); blit(c, img, int(CX - R), int(CY - R), 0.30 * (1 - show), m)
    if n: img, m = layer(n); blit(c, img, int(CX - R), int(CY - R), 1.0, m)
    if 0 < n < 700:                                        # while there are few, each dart is a dot you can count
        rad = max(2.0, 8.0 - n / 110.0); q = np.stack([CX - R + PX[:n], CY - R + PY[:n]], 1)
        dots(c, q[IN[:n]], rad, ST.a); dots(c, q[~IN[:n]], rad, ST.d)
    poly(c, box, mix(ST.bg, ST.fg, 0.8), 3, closed=True)
    circle(c, (CX, CY), R, ST.fg, 3)
    hook(c, ST, k, kick, [('you can find π', 84, ST.fg, 330), ('by throwing', 74, ST.fg, 1240), ('random darts.', 124, ST.a, 1350)])
    chips(c, ST, k, [(GO, GO + 4, 1, 'throw darts at random', ST.d), (GO + 4, FULL, 2, 'the circle is π/4 of the square', ST.a), (FULL, END, 3, 'so 4 × the share inside ≈ π', ST.c)])
    if GO <= k < END and n:
        ins = int(CUM[n]); est = 4.0 * ins / n
        label(c, 'darts thrown', INTER, 40, ST.muted, 150, 1200, 1, 'l'); label(c, commas(n), MONO, 52, ST.fg, 930, 1200, 1, 'r')
        label(c, 'inside the circle', INTER, 40, ST.a, 150, 1268, 1, 'l'); label(c, commas(ins), MONO, 52, ST.a, 930, 1268, 1, 'r')
        put(c, '4 × %s ÷ %s' % (commas(ins), commas(n)), MONO, 46, ST.muted, 1352, 1)
        put(c, '= %.4f' % est, FONT, 104, ST.fg, 1445, 1, 1 + 0.04 * kick)
    if k >= END:
        ins = int(CUM[N]); est = 4.0 * ins / N; err = abs(est - math.pi)
        e = pop(k, END); put(c, 'π ≈ %.4f' % est, FONT, 128, ST.a, 1235, e, e * (1 + 0.05 * kick))
        put(c, 'from %s random darts. off by %.4f.' % (commas(N), err), INTER, 44, ST.fg, 1350, rise(k, END + 1.2, 0.6))
        put(c, 'the circle covers π/4 of the square,', INTER, 40, ST.muted, 1418, rise(k, END + 2.6, 0.6))
        put(c, 'so chance alone measures it.', INTER, 40, ST.muted, 1470, rise(k, END + 2.6, 0.6))
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, CX, CY)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
