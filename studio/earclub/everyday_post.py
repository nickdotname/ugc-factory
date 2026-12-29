"""The proof, laid over everyday.py's pictures. python everyday_post.py DIR OUT_DIR FONT"""
import sys, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
src, out, font = sys.argv[1:4]; W, H = 1080, 1920


def words(a, text, y=262, size=78):
    p = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)); f = ImageFont.truetype(font, size); d = ImageDraw.Draw(p)
    for i, l in enumerate(text.split('\n')): d.text((W / 2, y + i * size * 1.16), l, font=f, fill=(255, 255, 255), anchor='mm', stroke_width=7, stroke_fill=(24, 16, 20))
    return p


def save(a, name, text, **k): words(a, text, **k).save(f'{out}/{name}.jpg', quality=96, subsampling=0)


def beds():
    a = cv2.imread(src + '/beds.png')[..., ::-1].astype(np.float32); m = cv2.imread(src + '/beds_mask.png')[..., ::-1].astype(np.float32) / 255; A, B = m[..., 0], m[..., 1]
    cen = lambda q: np.array([(q * np.arange(W)).sum(), (q * np.arange(H)[:, None]).sum()]) / q.sum(); ca, cb = cen(A), cen(B)
    def lay(k):      # k: 0 on its own bed, 1 on the other; only turned and moved, never stretched
        t = 69.93 * k; R = cv2.getRotationMatrix2D((float(ca[0]), float(ca[1])), -t, 1); c = ca + (cb - ca) * k; R[:, 2] += c - ca; up = np.sin(np.pi * k)
        sp = cv2.warpAffine(a * A[..., None], R, (W, H), flags=cv2.INTER_CUBIC); al = np.clip(cv2.warpAffine(A, R, (W, H), flags=cv2.INTER_LINEAR), 0, 1); base = a * (1 - A[..., None]) + np.array([226, 220, 208.]) * A[..., None]
        sh = cv2.GaussianBlur(cv2.warpAffine(al, np.float32([[1, 0, 26 * up + 3], [0, 1, 46 * up + 4]]), (W, H)), (0, 0), 14 * up + 3) * .5; base = base * (1 - sh * (1 - al))[..., None]; return sp + base * (1 - al)[..., None], al
    save(a, 'beds_1', 'which blanket is longer?', y=225, size=70); save(lay(.5)[0], 'beds_2', 'hold on', y=225, size=70); z, al = lay(1); print('blanket left uncovered, share:', round(float((B * (al < .5)).sum() / B.sum()), 4), 'spilling over:', round(float((al * (B < .5)).sum() / B.sum()), 4)); save(z, 'beds_3', 'same blanket', y=225, size=70)


def tiles():
    a = cv2.imread(src + '/tiles.png')[..., ::-1].astype(np.float32); m = cv2.imread(src + '/tiles_mask.png')[..., ::-1].astype(int); T = []
    for i in range(-7, 7):
        for j in range(-7, 12):
            q = (abs(m[..., 0] - round(255 * (i + 8) / 16)) < 3) & (abs(m[..., 1] - round(255 * (j + 8) / 32)) < 3) & (m[..., 2] > 250); e = cv2.erode(q.astype(np.uint8), np.ones((9, 9)))
            if e.sum() > 5000: v = a[e > 0].mean(1); T.append((i, j, (i + j) % 2, v.mean(), v.std(), int(e.sum()), q, a[e > 0].mean(0)))
    for t in sorted(T, key=lambda t: t[3]): print(t[:6])
    L = [t for t in T if t[2] and t[4] < 9 and t[3] < 170]; K = [t for t in T if not t[2] and t[4] < 6 and t[3] > 70]
    if not L or not K: print('no pair'); return
    s, l = max(((s, l) for s in L for l in K), key=lambda p: min(p[0][5], 16000) / 400 - 2.0 * abs(p[0][3] - p[1][3]) - 8 * np.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1]) * .4); g = np.round((s[7] + l[7]) / 2); print('pair', s[:5], l[:5], 'grey', g)
    b = a.copy(); M = {}
    for k, t in (('s', s), ('l', l)):
        e = cv2.erode(t[6].astype(np.uint8), np.ones((9, 9))).astype(np.float32); e = np.clip(cv2.GaussianBlur(e, (0, 0), 1.2), 0, 1)[..., None]; b = b * (1 - e) + g * e; M[k] = e[..., 0]
    cen = lambda q: np.array([(q * np.arange(W)).sum(), (q * np.arange(H)[:, None]).sum()]) / q.sum(); cs, cl = cen(M['s']), cen(M['l'])
    def ring(z, q, c=(255, 214, 40)): d = cv2.dilate((q > .5).astype(np.uint8), np.ones((3, 3))); con, _ = cv2.findContours(d, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); z = np.ascontiguousarray(z.astype(np.uint8)); cv2.drawContours(z, con, -1, c, 7, cv2.LINE_AA); return z.astype(np.float32)
    def tag(z, c, l): p = Image.fromarray(np.clip(z, 0, 255).astype(np.uint8)); ImageDraw.Draw(p).text((float(c[0]), float(c[1])), l, font=ImageFont.truetype(font, 64), fill=(20, 20, 20), anchor='mm'); return np.asarray(p).astype(np.float32)
    save(tag(tag(b, cs, 'A'), cl, 'B'), 'tiles_1', 'these two tiles are\nthe same grey')
    z = b.copy(); k = .55; q = np.clip(cv2.warpAffine(M['l'], np.float32([[1, 0, (cs - cl)[0] * k], [0, 1, (cs - cl)[1] * k]]), (W, H)), 0, 1)[..., None]; z = z * (1 - q) + g * q; save(tag(tag(ring(z, q[..., 0]), cs, 'A'), cl + (cs - cl) * k, 'B'), 'tiles_2', 'watch it slide\ninto the shade')
    z = b.astype(np.uint8).copy(); w = np.array([-(cs - cl)[1], (cs - cl)[0]]); w = w / np.linalg.norm(w) * 38; cv2.fillConvexPoly(z, np.round(np.array([cs + w, cl + w, cl - w, cs - w]) * 16).astype(np.int32), [float(v) for v in g], cv2.LINE_AA, 4); save(z, 'tiles_3', 'told you')


if __name__ == '__main__':
    for f in (beds, tiles):
        if __import__('os').path.exists(f'{src}/{f.__name__}_mask.png'): f()
