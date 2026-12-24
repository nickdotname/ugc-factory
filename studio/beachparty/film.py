"""From Blender's linear pictures to the film: haze in the depth, glow round the lamps, a film curve, the song's name small."""
import os
import numpy as np, cv2, OpenEXR
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); W, H = 1080, 1920
EXPO = 1.35


def tone(x):
    """Hable-like shoulder per channel, with a little of it on the brightness only so colours stay clean."""
    f = lambda v: (v * (2.51 * v + .03)) / (v * (2.43 * v + .59) + .14); x = np.maximum(x, 0); a = f(x * .62); l = x @ np.array([.114, .587, .299], np.float32); k = f(l * .62) / (l + 1e-5); return np.clip(.65 * a + .35 * np.minimum(x * k[..., None], 1.0), 0, 1)


def read(p):
    """An EXR as BGRA float32 (this OpenCV has no EXR; needs `pip install OpenEXR`)."""
    with OpenEXR.File(p) as f: c = f.channels(); a = c['RGBA'].pixels if 'RGBA' in c else np.stack([c[k].pixels for k in 'RGBA'], -1)
    return a[..., [2, 1, 0, 3]].astype(np.float32)


def finish(exr, i=0, haze=(.125, .052, .070), size=(W, H), credit=None):
    a = read(exr); mist = np.clip(a[..., 3], 0, 1); x = np.nan_to_num(np.clip(a[..., :3], 0, 60)); h, w = x.shape[:2]
    hz = (1 - np.exp(-mist * 1.9))[..., None] * (mist < .995)[..., None] + .16 * (mist >= .995)[..., None]; hz = cv2.GaussianBlur(hz.astype(np.float32), (0, 0), w / 400)[..., None]; x = x * (1 - .55 * hz) + np.array(haze, np.float32) * hz
    b = np.minimum(np.maximum(x - .75, 0), 9); g = 0      # glow in three widths
    for s, k in ((w / 180, .20), (w / 50, .10), (w / 16, .055)): q = max(1, int(s / 3)); y = cv2.resize(b, (max(8, w // q), max(8, h // q)), interpolation=cv2.INTER_AREA); g = g + k * cv2.resize(cv2.GaussianBlur(y, (0, 0), s / q), (w, h))
    x = tone((x + g) * EXPO); x = np.clip(x, 0, 1) ** (1 / 2.2)
    if (w, h) != size: x = cv2.resize(x, size, interpolation=cv2.INTER_LANCZOS4); x = np.clip(x + .55 * (x - cv2.GaussianBlur(x, (0, 0), 1.2)), 0, 1)
    v = vign(size); x = x * v; g = grain(i, size); x = np.clip(x * 255 + g, 0, 255).astype(np.uint8)
    return words(x, credit) if credit else x


_C = {}
def vign(s):
    if ('v', s) not in _C: y, x = np.mgrid[0:s[1], 0:s[0]].astype(np.float32); r = np.hypot((x / s[0] - .5) * 1.0, (y / s[1] - .5) * 1.1) * 2; _C['v', s] = (1 - .30 * np.clip(r - .55, 0, 1) ** 1.5)[..., None].astype(np.float32)
    return _C['v', s]
def grain(i, s):
    if ('g', s) not in _C: _C['g', s] = cv2.GaussianBlur(np.random.default_rng(3).standard_normal((s[1] + 64, s[0] + 64)).astype(np.float32), (0, 0), .8) * 3.0
    y, x = np.random.default_rng(i).integers(0, 64, 2); return _C['g', s][y:y + s[1], x:x + s[0], None]


def words(img, credit):
    s = img.shape[1], img.shape[0]
    if ('w', s, credit) not in _C:
        k = s[0] / W; f = ImageFont.truetype(os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), int(30 * k)); l = Image.new('L', s); ImageDraw.Draw(l).text((s[0] / 2, 1512 * k), credit, font=f, fill=255, anchor='mm'); m = np.asarray(l, np.float32) / 255; sh = np.clip(cv2.GaussianBlur(m, (0, 0), 9 * k) * 1.6, 0, 1) * .55; _C['w', s, credit] = (m[..., None] * .92, sh[..., None])
    m, sh = _C['w', s, credit]; x = img * (1 - sh); return (x * (1 - m) + 252 * m).astype(np.uint8)


def sheet(exrs, path, cols=6, w=360, credit=None):
    P = [finish(e, k, size=(w, w * 16 // 9), credit=credit) for k, e in enumerate(exrs)]; P += [np.zeros_like(P[0])] * (-len(P) % cols); cv2.imwrite(path, np.concatenate([np.concatenate(P[r:r + cols], 1) for r in range(0, len(P), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
