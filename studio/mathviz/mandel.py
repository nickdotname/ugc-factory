"""Math In Time: the Mandelbrot set is one rule, z -> z² + c. Six bars.
python studio/mathviz/mandel.py out.mp4 [--seed N] [--frames a,b,c]

Two points are tried on screen with the real rule (start at 0, square, add c): one stays close for ever (it is in
the set: dark), one flies off (outside: coloured by how many steps it took, counted). Then the picture, which is
that test done for every pixel, is zoomed 1,024 times into `spot`, a point on the boundary. Each octave of the
zoom is computed for real (numpy, float64; kept in the temp folder) and the frames move between octaves; the
magnification shown is the one drawn."""
import tempfile
from lab import *

SLUG, SEED, ST, CL, CREDIT, BG, FONT = setup('talk', 96)
SPOTS = {'seahorse': (-0.743643887037151, 0.131825904205330), 'spiral': (-0.761574, -0.0847596), 'tendril': (-0.1011, 0.9563),
         'feigenbaum': (-1.401155189, 0.0), 'triple': (-0.56267837374, 0.65679461735), 'star': (-0.77568377, 0.13646737)}   # each checked at 1,024x: still on the boundary
SPOT = knob('spot', sorted(SPOTS), SEED, 79)
TX, TY = SPOTS[SPOT]
S0X, S0Y, W0 = -0.65, 0.0, 3.1                              # the whole set: centre and width of the first view
OCT = 10                                                    # octaves: 2^10 = 1,024 times
BOX, RES = 760, 960                                         # the picture is 760 px square on screen; each octave is computed at 960
X0, Y0 = (W - BOX) // 2, 425
GO, OUT, ZOOM, DEEP = 3.0, 5.5, 8.5, 17.0                   # a point that stays; one that leaves; the zoom; it holds
HITS = {OUT: 0.3, ZOOM: 0.5, END: 0.9}

def centre(m): return TX + (S0X - TX) / m, TY + (S0Y - TY) / m     # zooming about the spot: it keeps its place on screen

def escape(cx, cy, width, n, res=RES):
    """Smooth escape time for a res x res view (nan where z never left in n steps: inside the set)."""
    xs = cx + (np.arange(res) + 0.5 - res / 2) * width / res; ys = cy - (np.arange(res) + 0.5 - res / 2) * width / res
    C = (xs[None, :] + 1j * ys[:, None]).ravel(); Z = np.zeros_like(C); out = np.full(C.shape, np.nan); live = np.arange(C.size)
    for it in range(n):
        Z = Z * Z + C
        a2 = Z.real * Z.real + Z.imag * Z.imag; gone = a2 > 65536.0
        if gone.any():
            out[live[gone]] = it + 1 - np.log2(0.5 * np.log(a2[gone])) + 3.0
            keep = ~gone; live, Z, C = live[keep], Z[keep], C[keep]
        if not live.size: break
    return out.reshape(res, res)

_dk = lambda col, t: mix(ST.bg, col, t)
PAL = np.array([_dk(ST.d, 0.12), _dk(ST.d, 0.75), ST.a, ST.c, _dk(ST.b, 0.85), _dk(ST.d, 0.45), _dk(ST.d, 0.12)], np.float32)   # far outside is dark; the bands repeat every 6
INSIDE = np.array(mix(ST.bg, (0, 0, 0), 0.6) if not ST.light else ST.fg, np.float32)

def paint(nu):
    v = np.maximum(0.0, np.sqrt(np.nan_to_num(nu, nan=0.0)) * 0.95 - 1.9) % 6.0
    i0 = v.astype(int); f = (v - i0)[..., None]
    img = PAL[i0] * (1 - f) + PAL[i0 + 1] * f
    img[np.isnan(nu)] = INSIDE
    return img.astype(np.float32)

def keyframes():
    path = os.path.join(tempfile.gettempdir(), 'cq_mandel2_%s_%d_%d.npz' % (SPOT, RES, OCT))
    if os.path.exists(path):
        try:
            with np.load(path) as z: return [z['k%d' % j] for j in range(OCT + 1)]
        except Exception: pass
    ks = []
    for j in range(OCT + 1):
        cx, cy = centre(2.0 ** j); ks.append(escape(cx, cy, W0 / 2.0 ** j, 160 + 85 * j).astype(np.float32))
    try: np.savez_compressed(path, **{'k%d' % j: k for j, k in enumerate(ks)})
    except OSError: pass
    return ks
_K = keyframes()
# "it never runs out of detail" is said over the last view: it must have some (edges in over 3% of it), or the scene will not render
assert (np.abs(np.diff(np.nan_to_num(_K[-1], nan=-40.0), axis=1)) > 0.5).mean() > 0.03, 'the zoom into %s ends on a blank view' % SPOT
KEYS = [paint(k) for k in _K]

def view(m):
    """The picture at magnification m, cut from the octave computed just below it (scaled up by at most 2 x 760/960)."""
    j = int(min(OCT, math.floor(math.log2(m) + 1e-9))); cx, cy = centre(m); w = W0 / m
    kx, ky = centre(2.0 ** j); kw = W0 / 2.0 ** j; s = (w / kw) * RES / BOX
    ox = (cx - w / 2 - (kx - kw / 2)) / kw * RES; oy = ((ky + kw / 2) - (cy + w / 2)) / kw * RES
    return cv2.warpAffine(KEYS[j], np.array([[s, 0, ox], [0, s, oy]], np.float32), (BOX, BOX), flags=cv2.WARP_INVERSE_MAP | cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

def orbit(c, n=60):
    z = 0j; out = [z]
    for _ in range(n):
        z = z * z + c; out.append(z)
        if abs(z) > 2: break
    return out
C_IN, C_OUT = complex(-0.35, 0.45), complex(0.37, 0.42)
ORB_IN, ORB_OUT = orbit(C_IN, 400), orbit(C_OUT, 400)
assert len(ORB_IN) == 401 and max(abs(z) for z in ORB_IN) < 2 and abs(ORB_OUT[-1]) > 2      # one never leaves (400 steps), one does
STEPS_OUT = len(ORB_OUT) - 1
SC = lambda z: (X0 + BOX / 2 + (z.real - S0X) / W0 * BOX, Y0 + BOX / 2 - (z.imag - S0Y) / W0 * BOX)

def mag(k): return 2.0 ** (OCT * float(np.clip((k - ZOOM) / (DEEP - ZOOM), 0, 1)))

def frame(i):
    k, kick, c = begin(CL, BG, i)
    show = shown(k)
    # The title asks what happens when you zoom in, so the picture leans in under it from the first frame and is back at 1x when the
    # first point is tried (2026-12-22: it sat still and dimmed for the first 2.4 s of the video, the seconds people leave in).
    m = mag(k) if k >= ZOOM else 1.0 + 1.4 * math.sin(math.pi * k / GO) ** 2 if k < GO else 1.0
    blit(c, view(m), X0, Y0, 1.0)
    poly(c, [(X0, Y0), (X0 + BOX, Y0), (X0 + BOX, Y0 + BOX), (X0, Y0 + BOX)], mix(ST.bg, ST.fg, 0.5), 3, closed=True)
    for a, b, orb, col, cc in ((GO, OUT, ORB_IN[:40], ST.fg, C_IN), (OUT, ZOOM, ORB_OUT, ST.c, C_OUT)):
        if a <= k < b:
            n = int(min(len(orb) - 1, (k - a) * (len(orb) - 1) / (b - a - 0.9))) + 1
            pts = [SC(z) for z in orb[:n + 1]]; pts = [(min(max(x, X0 + 4), X0 + BOX - 4), min(max(y, Y0 + 4), Y0 + BOX - 4)) for x, y in pts]
            al = window(k, a, b - 0.1, 0.25)
            if len(pts) > 1: poly(c, pts, mix(ST.bg, col, al), 3)
            dots(c, pts, 8, col, al); circle(c, SC(cc), 16 + 4 * kick, col, 4)
            label(c, 'c', FONT, 44, col, SC(cc)[0] + 34, SC(cc)[1] - 30, al)
    hook(c, ST, k, kick, [('this whole shape is one rule:', 60, ST.fg, 335), ('z → z² + c', 124, ST.a, 1290), ('what happens when you zoom in?', 50, ST.fg, 1400)])
    chips(c, ST, k, [(GO, OUT, 1, 'pick a point c. start at 0', ST.fg), (OUT, ZOOM, 2, 'square it, add c, repeat', ST.c), (ZOOM, END, 3, 'that test, for every pixel', ST.a)])
    if GO <= k < ZOOM:
        put(c, 'z → z² + c', MONO, 76, ST.a, 1262, 1)
        if k < OUT:
            put(c, 'this c: z stays close, for ever', INTER, 46, ST.fg, 1355, rise(k, GO + 0.6))
            put(c, 'it is in the set. paint it dark.', INTER, 44, ST.muted, 1420, rise(k, GO + 1.4))
        else:
            n = max(1, int(min(STEPS_OUT, (k - OUT) * STEPS_OUT / (ZOOM - OUT - 0.9))))      # never "flies off after 0 steps"
            put(c, 'this c: z after %d step%s …' % (n, '' if n == 1 else 's') if n < STEPS_OUT else 'this c: z flew off in %d steps' % STEPS_OUT, INTER, 46, ST.c, 1355, 1)
            put(c, 'outside. the colour says how fast.', INTER, 44, ST.muted, 1420, rise(k, OUT + 1.0))
    if ZOOM <= k < END:
        put(c, 'zoom ×%s' % commas(int(round(m))), FONT, 100, ST.fg, 1275, 1, 1 + 0.03 * kick)
        put(c, 'same rule. nothing new was added.', INTER, 46, ST.muted, 1375, rise(k, ZOOM + 1))
        put(c, 'z → z² + c', MONO, 50, ST.a, 1448, rise(k, ZOOM + 2))
    if k >= END:
        e = pop(k, END); put(c, 'z → z² + c', FONT, 120, ST.a, 1265, e, e * (1 + 0.05 * kick))
        put(c, 'zoomed in %s×. it never runs out of detail.' % commas(2 ** OCT), INTER, 42, ST.fg, 1375, rise(k, END + 1.2, 0.6))
        put(c, 'the Mandelbrot set: every bit of it, that one rule.', INTER, 40, ST.muted, 1440, rise(k, END + 2.6, 0.6))
    return end(c, ST, CL, CREDIT, k, kick, HITS, 1.0, 540, Y0 + BOX / 2)

if __name__ == '__main__':
    render(frame, CL, sys.argv[1])
