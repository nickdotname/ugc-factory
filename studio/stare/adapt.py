"""What a colour afterimage does, as a small model, and the picture that makes the strongest one. Pure numpy and OpenCV.

    I, info = inducer(true)         # the picture to stare at, computed from the true-colour one (uint8 sRGB both)
    G = grey(true)                  # what is shown after: its lightness only, R = G = B in every pixel
    P = seen(I, G, stare=11, t=0)   # what the model says you see t seconds after the switch

The model (docs/brain/styles.md, afterglow, has the sources): the light of each pixel becomes the three cones' catches, those two opponent
signals (long against middle, short against both). While the eye holds still each signal adapts toward what it is given and the
adaptation is SUBTRACTED (Zaidi et al., Current Biology 2012: ganglion cells adapt subtractively and slowly, and rebound when the picture goes):
        a = GAIN x (1 - e^(-stare / RISE)) x opponent(inducer), smeared by the eye's small movements, fading as e^(-t / FALL)
        seen = opponent(grey) - a
GAIN, RISE, FALL and JITTER are this file's own round numbers, not measured ones: they set how strong and how long, never which colour.
So the model is used to compare pictures and to check directions, not to promise anybody a brightness."""
import numpy as np, cv2

GAIN, RISE, FALL = .40, 6.0, 4.0            # share of the colour that adapts; seconds to build, seconds to fade
JITTER = 20.0                               # px of a 1080 px wide picture: about a quarter of a degree on a phone at reading distance
XYZ = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]); HPE = np.array([[.4002, .7076, -.0808], [-.2263, 1.1653, .0457], [0, 0, .9182]])
RGB2LMS = HPE @ XYZ; RGB2LMS = RGB2LMS / RGB2LMS.sum(1, keepdims=True)      # white = (1, 1, 1)
LUM = XYZ[1]
# opponent axes: light, long - middle, short - both; every grey is (Y, 0, 0)
TO = np.stack([LUM, RGB2LMS[0] - RGB2LMS[1], RGB2LMS[2] - (RGB2LMS[0] + RGB2LMS[1]) / 2]); BACK = np.linalg.inv(TO)


def lin(a): a = np.asarray(a, np.float32) / 255; return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4).astype(np.float32)
def out(a): a = np.clip(a, 0, 1); return np.round(255 * np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)).astype(np.uint8)
def opp(a): return lin(a) @ TO.T.astype(np.float32)
def rgb(o): return o @ BACK.T.astype(np.float32)
def blur(a, s): return cv2.GaussianBlur(a, (0, 0), s, borderType=cv2.BORDER_REFLECT) if s > .3 else a
def lab(a): return cv2.cvtColor(np.clip(a, 0, 1).astype(np.float32), cv2.COLOR_LRGB2Lab)
def light(Y): return np.where(Y > .008856, 116 * np.cbrt(np.maximum(Y, 1e-6)) - 16, 903.3 * Y)
def lum(L): return np.where(L > 8, ((L + 16) / 116) ** 3, L / 903.3).astype(np.float32)


def grey(a, lo=24.0, span=.64):
    """Its lightness only, in a softer range (a thin colour does not show on white). Three equal channels, exactly."""
    g = out(lum(lo + span * light(opp(a)[..., 0]))); return np.repeat(g[..., None], 3, -1)


LO, HI, POW = .004, .97, 10                 # nothing pure black or at the phone's full glare
def room(d, Y):
    """How far one can go from grey Y along the opponent direction d (.., 2) before a channel leaves LO..HI."""
    v = np.concatenate([np.zeros(d.shape[:-1] + (1,), np.float32), d], -1) @ BACK.T.astype(np.float32); Y = np.asarray(Y, np.float32)[..., None]
    return np.where(v > 1e-6, (HI - Y) / np.maximum(v, 1e-6), np.where(v < -1e-6, (Y - LO) / np.maximum(-v, 1e-6), 1e3)).min(-1)


def inducer(true, target=None, soft=9.0, detail=.05, full=.20, keep=1.0):
    """The opposite colours, as strong as the screen can hold them.
    target: opponent colours (.., 2) to aim for when they differ from `true`'s own (the mean of a moving picture, a sun that is not there).
    Every pixel's colour is turned to its opposite about grey, its lightness moved to where that colour has the most room, and it is
    pushed out as far as the screen goes; pale things stay pale. The colour layer is a little soft, the light and dark edges are sharp.
    keep: share of the full strength (the stare builds from .8 to 1)."""
    H, W = true.shape[:2]; k = W / 1080; o = opp(true); L = light(o[..., 0]); c = o[..., 1:] if target is None else target; c = blur(c, soft * k)
    w, h = max(90, W // 6), max(160, H // 6); d = -cv2.resize(c, (w, h), interpolation=cv2.INTER_AREA); n = np.linalg.norm(d * [4, 1], axis=-1, keepdims=True) + 1e-5; u = (d / n).astype(np.float32)
    Ys = np.array([.10, .14, .19, .25, .32, .40, .48], np.float32); R = np.stack([room(u, np.full(u.shape[:2], y, np.float32)) for y in Ys]); p = R ** POW; Y0 = (p * Ys[:, None, None]).sum(0) / p.sum(0)
    L0 = cv2.resize(blur(light(Y0).astype(np.float32), 22 * w / 1080), (W, H), interpolation=cv2.INTER_CUBIC); hi = L - blur(L.astype(np.float32), 60 * k); Y = lum(np.clip(L0 + detail * hi, 30, 82))
    N = np.linalg.norm(c * [4, 1], axis=-1).astype(np.float32); u = (-c / (N[..., None] + 1e-5)).astype(np.float32); q = np.percentile(N, 97) + 1e-6; s = np.clip((N / q - .07) / (full - .07), 0, 1); s = s * s * (3 - 2 * s)
    m = np.minimum(room(u, Y), 1.0) * s; f = lambda q: out(rgb(np.concatenate([Y[..., None], u * (m * q)[..., None]], -1).astype(np.float32)))
    return f(keep) if np.isscalar(keep) else [f(q) for q in keep]


def adapted(I, stare=11.0, jitter=JITTER): return GAIN * (1 - np.exp(-stare / RISE)) * blur(opp(I)[..., 1:], jitter * I.shape[1] / 1080)


def seen(I, G, stare=11.0, t=0.0, jitter=JITTER):
    """The model's view of the grey picture G, t seconds after staring at I (0..1 linear light)."""
    g = opp(G); return np.clip(rgb(np.concatenate([g[..., :1], g[..., 1:] - adapted(I, stare, jitter) * np.exp(-t / FALL)], -1).astype(np.float32)), 0, 1)


def check(true, view, target=None):
    """view against the true colours, in Lab: chroma = mean strength of the colour seen; right = share of the coloured pixels whose seen hue is
    within 45 degrees of the true one; off = median angle; warm/cool etc. are not judged, only the angle."""
    A = lab(lin(true)) if target is None else lab(np.clip(rgb(np.concatenate([opp(true)[..., :1], target], -1).astype(np.float32)), 0, 1)); B = lab(view); a, b = A[..., 1:], B[..., 1:]; na, nb = np.linalg.norm(a, axis=-1), np.linalg.norm(b, axis=-1)
    m = na > 25; ang = np.degrees(np.arccos(np.clip((a * b).sum(-1) / (na * nb + 1e-6), -1, 1)))[m]; return dict(chroma=round(float(nb.mean()), 1), right=round(float((ang < 45).mean()), 3), off=round(float(np.median(ang)), 1))
