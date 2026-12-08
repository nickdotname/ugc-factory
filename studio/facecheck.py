"""Is anyone recognisable? A face detector run over a finished render (CPU, OpenCV only).

    python studio/facecheck.py VIDEO.mp4 [--region 0,262,1080,1094]     -> share of sampled frames with a face

Band clips and covers may appear on two niche pages (@ascii.cinema.tty as ASCII, @glitch.archive.exe as a heavy mosh;
Dylan, 2026-12-07) only when they are processed so far that nobody can be recognised. The renderers check that here:
FRAMES frames spread over the video are searched with OpenCV's Haar cascades (frontal alt2 and profile, both sides;
the cascade files ship with opencv-python and a copy is in studio/facecheck_models/ for builds without them). A face
must be found with at least MIN_NEIGHBOURS overlapping detections and MIN_SIZE pixels wide. If more than MAX_SHARE of
the frames have one, the render is not used (cover_video.py draws it once more with stronger processing and drops it
if a face is still found; glitch_video.py the same).

Haar cascades find a face's light-dark pattern (eyes, nose bridge, cheeks), which is exactly what survives a light
processing and what a viewer recognises a person by; they are not a privacy guarantee, which is why the processing is
heavy to begin with and the band pieces are capped at 1 in 4 posts on those pages (nightly.yaml `cap:`).
"""
import os, subprocess, sys
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = 16
MAX_SHARE = 0.10             # more than 1 sampled frame in 10 with a face: not used
MIN_NEIGHBOURS = 6
MIN_SIZE = 36
_CASCADES = []


def cascades():
    if not _CASCADES:
        for name in ('haarcascade_frontalface_alt2.xml', 'haarcascade_profileface.xml'):
            roots = [getattr(getattr(cv2, 'data', None), 'haarcascades', '') or '', os.path.join(HERE, 'facecheck_models')]
            p = next((os.path.join(r, name) for r in roots if r and os.path.exists(os.path.join(r, name))), None)
            c = cv2.CascadeClassifier(p) if p else None
            if c is None or c.empty(): raise RuntimeError('no face cascade %s' % name)
            _CASCADES.append(c)
    return _CASCADES


def faces(img):
    """Faces found in one RGB or grey picture: a list of (x, y, w, h)."""
    g = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    g = cv2.equalizeHist(g)
    found = []
    for k, c in enumerate(cascades()):
        for flip in ((False, True) if k == 1 else (False,)):   # the profile cascade only looks one way
            src = cv2.flip(g, 1) if flip else g
            for (x, y, w, h) in c.detectMultiScale(src, 1.1, MIN_NEIGHBOURS, minSize=(MIN_SIZE, MIN_SIZE)):
                found.append((g.shape[1] - x - w if flip else x, y, w, h))
    return found


def frames(path, n=FRAMES, region=None):
    """n frames spread evenly over a video (skipping the first and last half second), RGB, cropped to region."""
    cap = cv2.VideoCapture(path); total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1; fps = cap.get(cv2.CAP_PROP_FPS) or 30
    a, b = int(0.5 * fps), max(int(0.5 * fps) + 1, total - int(0.5 * fps))
    out = []
    for k in np.linspace(a, b - 1, n).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(k)); ok, f = cap.read()
        if not ok: continue
        f = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
        if region: x0, y0, x1, y1 = region; f = f[y0:y1, x0:x1]
        out.append(f)
    cap.release()
    return out


def share(path, region=None, n=FRAMES):
    """The share of sampled frames (0..1) in which a face is found."""
    fs = frames(path, n, region)
    return sum(1 for f in fs if faces(f)) / max(1, len(fs))


def ok(path, region=None):
    return share(path, region) <= MAX_SHARE


if __name__ == '__main__':
    reg = tuple(int(v) for v in sys.argv[sys.argv.index('--region') + 1].split(',')) if '--region' in sys.argv else None
    print('%.2f' % share(sys.argv[1], reg))
