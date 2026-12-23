"""Band piece: the band's own dance footage (studio/lofi, the cut-outs) as flat letter silhouettes over a field of
diagonal strokes, a ball of letters rolling along the floor on the beat. Only the outline of each dancer is used (the
cut-out's mask, blurred, in three flat tones), so nobody is recognisable; studio/facecheck.py checks every render.
The panel shows everything below the `# ---` line."""
import os, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
FILE = 'dance.py'
TITLE, ARTIST, YEAR = 'EDUCATION', 'Close Quarters', '2026'
WASH = 0                          # the band stays letters on black (faces: studio/facecheck.py)
PALETTE = dict(accent=(140, 96, 255), hud=(190, 180, 220))
BLUR = (6.0, 10.0)


def clips(slug, t0, t1):
    import lofi_lib
    return [c for c in lofi_lib.clips_for(slug)
            if c['offset'] <= t0 + .5 and c['offset'] + c['frames'] / c['fps'] >= min(t1, t0 + 6)]


def available(slug, t0, t1):
    return bool(clips(slug, t0, t1))


def choose(scene, slug, strength=0):
    global SLUG, SOFT
    SLUG, SOFT = slug, BLUR[max(0, strength)]


def meta():
    return dict(source='Close Quarters (own dance footage)', licence='Own work (Close Quarters)', footage=[c['id'] for c in CLIPS])


def cutout(T, h, w):
    """Every dancer at song time T as one mask (0..1) and its tone (0..1), h x w; a clip that has ended holds its last frame."""
    import lofi_lib
    mask = np.zeros((h, w), np.float32); tone = np.zeros((h, w), np.float32)
    use = CLIPS[:2]; dw = int(h * (832 / h) / (1078 / w) * 540 / 960)      # each dancer upright, at its own shape
    for k, c in enumerate(use):
        f = int(np.clip((T - c['offset']) * c['fps'], 0, c['frames'] - 1)) + 1
        im = None
        while im is None and f > 0: im = lofi_lib.frame(c['id'], f); f -= 1
        if im is None: continue
        a = np.asarray(im.resize((dw, h)), np.float32) / 255
        x0 = int(w * ((k + 1) / (len(use) + 1)) - dw / 2); x0 = max(0, min(w - dw, x0))
        mask[:, x0:x0 + dw] = np.maximum(mask[:, x0:x0 + dw], a[..., 3])
        tone[:, x0:x0 + dw] = np.where(a[..., 3] > .5, a[..., :3].mean(-1), tone[:, x0:x0 + dw])
    return mask, tone


# ---
# two dancers, as letters, over a field of strokes
import numpy as np, cv2
from ink import grid, blank, slope, mix, paint

FIELD = [(60, 36, 130), (120, 80, 230), (190, 160, 255)]  # purples
BODY = [(150, 30, 40), (255, 80, 50), (255, 180, 90)]     # reds
BALL = '#*=+'


def setup(s):
    global S, X, Y, CLIPS
    S = s; X, Y = grid(s.R, s.C)
    CLIPS = clips(SLUG, s.t0, s.t0 + s.dur)


def draw(i):
    t = i / S.fps
    kick = S.pulse[i]
    ch, col = blank(S.R, S.C)
    a = .8 + .35 * np.sin(3 * X + 2 * Y - 1.3 * t)        # the field
    wave = .5 + .5 * np.sin(18 * (X + Y) - 4 * t)
    paint(ch, col, Y < 1, slope(a), mix(FIELD[0], FIELD[1], wave))
    paint(ch, col, wave > .92, slope(a), FIELD[2])
    m, tone = cutout(S.t0 + t, S.R * 6, S.C * 4)   # the dancers
    m = cv2.GaussianBlur(m, (0, 0), SOFT)          # outline only:
    tone = cv2.GaussianBlur(tone, (0, 0), SOFT * 1.5)  # no faces
    m = cv2.resize(m, (S.C, S.R), interpolation=cv2.INTER_AREA)
    tone = cv2.resize(tone, (S.C, S.R), interpolation=cv2.INTER_AREA)
    body = m > .5
    level = np.digitize(tone, [.33, .55])          # three tones
    fill = np.array(list(':=#'))[level]
    paint(ch, col, body, fill, mix(BODY[0], BODY[1], level / 2))
    gy, gx = np.gradient(m)
    rim = body & (np.hypot(gx, gy) > .12)
    edge = slope(np.arctan2(gy, gx) + np.pi / 2)   # along the edge
    paint(ch, col, rim, edge, mix(BODY[1], BODY[2], .5 + .5 * kick))
    beat = S.beat[i] - S.beat[0]       # the ball rolls with the beat
    bx = (.1 + .8 * (beat / 16 % 1)) * S.C
    by = S.R - 5
    cols, rows = np.arange(S.C)[None], np.arange(S.R)[:, None]
    d = np.hypot((cols - bx) * .55, rows - by)
    ball = d < 3.4 + .6 * kick
    turn = (cols + rows + int(beat * 4)) % 4
    glyph = np.array(list(BALL))[turn]
    paint(ch, col, ball, glyph, mix(BODY[2], (255, 255, 255), d / 4))
    return ch, col
