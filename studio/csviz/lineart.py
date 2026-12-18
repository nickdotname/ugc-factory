"""A picture as one closed line, for Fourier circles to draw: smooth the paint away (median, bilateral, mean shift),
find its lines with a difference of Gaussians, thin them to one pixel, trace each stroke, and join the strokes into
one tour (nearest stroke next). The tour is resampled to n points evenly by length; `jump` marks the samples on the
straight hops between strokes, so a detailed drawing can lift the pen there."""
import cv2
import numpy as np
from skimage.morphology import skeletonize, remove_small_objects


def lines(img, box, H=700, sigma=1.8, eps=-0.35, keep=80):
    hh, ww = img.shape[:2]
    crop = img[int(box[1] * hh):int(box[3] * hh), int(box[0] * ww):int(box[2] * ww)]
    crop = cv2.resize(crop, (int(crop.shape[1] * H / crop.shape[0]), H), interpolation=cv2.INTER_AREA)
    sm = cv2.medianBlur(crop, 7)
    for _ in range(2): sm = cv2.bilateralFilter(sm, 9, 30, 7)
    sm = cv2.pyrMeanShiftFiltering(sm, 8, 18)
    g = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY).astype(np.float32)
    d = cv2.GaussianBlur(g, (0, 0), sigma) - 0.99 * cv2.GaussianBlur(g, (0, 0), sigma * 1.6)
    b = remove_small_objects(d < eps, max_size=keep)
    return skeletonize(b), crop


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
    """A clean line drawing (black lines on white, studio/csviz/faces/*.png) as one tour, like path()."""
    g = cv2.imread(png, cv2.IMREAD_GRAYSCALE)
    sk = skeletonize(g < 128)
    return _tour_path(tour(strokes(sk)), n)


def path(img, box, n=32768, **kw):
    sk, crop = lines(img, box, **kw)
    z, J = _tour_path(tour(strokes(sk)), n)
    return z, J, crop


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
