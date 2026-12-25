"""The plates of a night80 place on disk: pack (16-bit PNG, square-root coded), load, and small 8-bit copies for work on
a laptop.   python studio/night80/plates.py pack DIR | small DIR OUT_DIR"""
import glob, json, os, shutil, sys
import numpy as np, cv2

TOP = 16.0                    # the brightest value kept; a square root spends the codes where the dark blues are


def pack(d):
    for p in glob.glob(os.path.join(d, '*.npy')):
        a = np.load(p).astype(np.float32); top = 64.0 if os.path.basename(p) == 'depth.npy' else TOP; c = np.sqrt(np.clip(a[..., :3], 0, top) / top)
        if a.shape[2] == 4: c = np.dstack([c, np.clip(a[..., 3], 0, 1)])
        cv2.imwrite(p[:-4] + '.png', (c[..., [2, 1, 0, 3][:c.shape[2]]] * 65535 + .5).astype(np.uint16)); os.remove(p)


def read(p, size=None):
    """One plate as linear float RGB(A)."""
    small = not os.path.exists(p + '.png'); im = cv2.imread(p + ('.webp' if small else '.png'), cv2.IMREAD_UNCHANGED); c = im.astype(np.float32) / (255.0 if im.dtype == np.uint8 else 65535.0)
    if size and (c.shape[1], c.shape[0]) != size: c = cv2.resize(c, size, interpolation=cv2.INTER_CUBIC if size[0] > c.shape[1] else cv2.INTER_AREA)
    c = np.clip(c, 0, 1); top = 64.0 if os.path.basename(p) == 'depth' else TOP; out = c[..., :3][..., ::-1] ** 2 * top
    return np.ascontiguousarray(np.dstack([out, c[..., 3]]) if c.shape[2] == 4 else out)


def names(d): return sorted({os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(d, '*.png')) + glob.glob(os.path.join(d, '*.webp'))})


def small(d, out, w=540):
    os.makedirs(out, exist_ok=True); shutil.copy(os.path.join(d, 'plan.json'), out)
    for n in names(d):
        im = cv2.imread(os.path.join(d, n + '.png'), cv2.IMREAD_UNCHANGED); im = cv2.resize(im, (w, w * 16 // 9), interpolation=cv2.INTER_AREA); cv2.imwrite(os.path.join(out, n + '.png'), im) if n == 'depth' else cv2.imwrite(os.path.join(out, n + '.webp'), (im / 257.0 + .5).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])


if __name__ == '__main__': {'pack': pack, 'small': small}[sys.argv[1]](*sys.argv[2:])
