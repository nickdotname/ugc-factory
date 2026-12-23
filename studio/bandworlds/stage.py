"""The camera: lays the pieces of a set and the two people over each other, far to near, each moving as much as its depth says."""
import math
import numpy as np, cv2
W, H = 1080, 1920


def over(dst, pic, M, add=None, shade=1.):
    """pic (RGBA bytes) onto dst (RGB bytes) through a 2 x 3 matrix, touching only the part of the frame it covers."""
    h, w = pic.shape[:2]; c = M @ np.array([[0, w, 0, w], [0, 0, h, h], [1, 1, 1, 1]], float); x0, y0 = np.floor(c.min(1)).astype(int) - 1; x1, y1 = np.ceil(c.max(1)).astype(int) + 1
    if add is not None: g = 160
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if X1 - X0 < 2 or Y1 - Y0 < 2: return
    N = M.copy(); N[:, 2] -= [X0, Y0]; s = math.sqrt(abs(np.linalg.det(M[:, :2]))); q = cv2.warpAffine(pic, N, (X1 - X0, Y1 - Y0), flags=cv2.INTER_AREA if s < .5 else cv2.INTER_LINEAR); a = q[..., 3:].astype(np.uint16); r = dst[Y0:Y1, X0:X1]
    if shade != 1: q = np.dstack([np.clip(q[..., :3] * shade, 0, 255).astype(np.uint8), q[..., 3]])
    r[:] = ((q[..., :3].astype(np.uint16) * a + r * (255 - a) + 127) // 255).astype(np.uint8)
    if add is not None: K = N @ np.diag([4., 4., 1.]); r[:] = cv2.add(r, cv2.warpAffine(add, K, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR))


def place(at, size, depth, cam, move=(0, 0, 0, 1.)):
    """The matrix that puts a picture (w, h) with its middle at `at` on the plane at `depth`, seen by cam = (x, y, zoom, roll)."""
    w, h = size; dx, dy, a, k = move; z = 1 + (cam[2] - 1) * (.25 + .75 * depth) if depth < 1 else 1 + (cam[2] - 1) * depth; c, s = math.cos(a) * k, math.sin(a) * k; A = np.array([[c, -s, at[0] + dx - c * w / 2 + s * h / 2], [s, c, at[1] + dy - s * w / 2 - c * h / 2], [0, 0, 1]])
    C = np.array([[1, 0, -W / 2 - cam[0] * depth], [0, 1, -H * .5 - cam[1] * depth], [0, 0, 1]]); c, s = math.cos(cam[3]) * z, math.sin(cam[3]) * z; R = np.array([[c, -s, W / 2], [s, c, H * .5], [0, 0, 1]]); return (R @ C @ A)[:2]


def front(f, words, cam):
    """Words over everything, on a pale edge of their own: on the drop, where the pieces of the last world fly through the picture."""
    P = np.vstack([place((W / 2, H / 2), (W, H), .55, cam), [0, 0, 1]])
    for pic, M, _ in words:
        a = np.pad(pic[..., 3], 30); e = cv2.GaussianBlur(cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))), (0, 0), 4); edge = np.dstack([np.full(a.shape + (3,), (246, 241, 230), np.uint8), (e * .92).astype(np.uint8)]); M = np.vstack([M, [0, 0, 1]]); over(f, edge, (P @ M @ np.array([[1, 0, -30], [0, 1, -30], [0, 0, 1.]]))[:2])
    for pic, M, _ in words: over(f, pic, (P @ np.vstack([M, [0, 0, 1]]))[:2])
    return f


def look(pieces, people, t, b, cam, words=()):
    """One frame, RGB bytes. people: [(pic, matrix on the plane, glow)] at depth 1, drawn between the pieces behind and in front."""
    f = np.zeros((H, W, 3), np.uint8); done = False
    for p in sorted(pieces, key=lambda p: p.depth) + [None]:
        if not done and (p is None or p.depth > 1):
            for pic, M, add in words: over(f, pic, (np.vstack([place((W / 2, H / 2), (W, H), .55, cam), [0, 0, 1]]) @ np.vstack([M, [0, 0, 1]]))[:2], add)          # behind the two, in front of everything else
            for pic, M, add in people: over(f, pic, (np.vstack([place((W / 2, H / 2), (W, H), 1., cam), [0, 0, 1]]) @ np.vstack([M, [0, 0, 1]]))[:2], add)
            done = True
        if p is None: break
        over(f, p.pic, place(p.at, p.pic.shape[1::-1], p.depth, cam, p.go(t, b) if p.go else (0, 0, 0, 1.)), p.add)
    return f
