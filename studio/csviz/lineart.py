"""A line drawing as one closed line, for Fourier circles to draw: thin its lines to one pixel, trace each stroke, and join the strokes into
one tour (nearest stroke next). The tour is resampled to n points evenly by length; `jump` marks the samples on the
straight hops between strokes, so a detailed drawing can lift the pen there."""
import cv2
import numpy as np


def thin(m):
    """A boolean picture thinned to lines one pixel wide (Zhang and Suen, 1984), in numpy: no scikit-image on Actions."""
    m = np.pad(m.astype(np.uint8), 1)
    while True:
        gone = 0
        for step in (0, 1):
            P = [np.roll(m, s, (0, 1)) for s in ((1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1))]     # N, NE, E, SE, S, SW, W, NW
            near = sum(P); turns = sum((P[k] == 0) & (P[(k + 1) % 8] == 1) for k in range(8)); N, E, S, W_ = P[0], P[2], P[4], P[6]
            sides = (N * E * S == 0) & (E * S * W_ == 0) if step == 0 else (N * E * W_ == 0) & (N * S * W_ == 0)
            kill = (m == 1) & (near >= 2) & (near <= 6) & (turns == 1) & sides
            m[kill] = 0; gone += int(kill.sum())
        if not gone: return m[1:-1, 1:-1].astype(bool)


def strokes(sk, least=12):
    """Each stroke of the skeleton as a point list (its contour: along the stroke and back)."""
    cs, _ = cv2.findContours(sk.astype(np.uint8) * 255, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    return [c[:, 0, :].astype(np.float64) for c in cs if len(c) >= least]


def tour(cs):
    """Strokes in nearest-next order, each entered at the point nearest to where the pen is."""
    cs = sorted(cs, key=len, reverse=True)
    order = [cs.pop(0)]; pen = order[0][-1]
    while cs:
        best, bi, bj = 1e18, 0, 0
        for i, c in enumerate(cs):
            d = np.hypot(*(c - pen).T); j = int(d.argmin())
            if d[j] < best: best, bi, bj = d[j], i, j
        c = cs.pop(bi); c = np.roll(c, -bj, axis=0)       # a closed contour: start where we are nearest
        order.append(c); pen = c[-1]
    return order


def from_drawing(png, n=32768):
    """A clean line drawing (black lines on white, studio/csviz/faces/*.png) as one tour: its points as complex numbers, and which of them are on a hop."""
    g = cv2.imread(png, cv2.IMREAD_GRAYSCALE)
    sk = thin(g < 128)
    return _tour_path(tour(strokes(sk)), n)


def _tour_path(cs, n):
    pts, hop = [], []
    for i, c in enumerate(cs):
        pts.append(c); hop.append(np.zeros(len(c), bool))
        if i + 1 < len(cs):                                # the straight hop to the next stroke
            a, b = c[-1], cs[i + 1][0]; k = max(2, int(np.hypot(*(b - a)) / 2))
            t = np.linspace(0, 1, k + 2)[1:-1, None]; pts.append(a + (b - a) * t); hop.append(np.ones(k, bool))
    a, b = cs[-1][-1], cs[0][0]; k = max(2, int(np.hypot(*(b - a)) / 2))      # and home
    t = np.linspace(0, 1, k + 2)[1:-1, None]; pts.append(a + (b - a) * t); hop.append(np.ones(k, bool))
    P = np.vstack(pts); J = np.concatenate(hop)
    seg = np.hypot(*np.diff(np.vstack([P, P[:1]]), axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    s = np.linspace(0, cum[-1], n, endpoint=False); idx = np.searchsorted(cum, s, side='right') - 1
    f = ((s - cum[idx]) / np.maximum(seg[idx], 1e-9))[:, None]
    Q = np.vstack([P, P[:1]]); out = Q[idx] + (Q[idx + 1] - Q[idx]) * f
    return out[:, 0] + 1j * out[:, 1], J[idx % len(J)]
