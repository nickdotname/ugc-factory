"""How a looping video gets back to its first frame when there are words on it.

    o = loopend.turn(last, first, u)        # u 0..1 over the last frames; `first` is frame 0

The last 8 or 9 frames used to dissolve into frame 0. Under a picture that is invisible, but two headlines dissolved into each other are a third
of a second of type nobody can read, on the frame that decides whether the replay is watched (2026-12-22, races, fight, vacuum, blocks, turbine,
seek). Now frame 0 is pushed across along a leaning edge: every pixel is one picture or the other, and where the two agree (a turning wheel, a
page of the same colour) nothing shows at all."""

LEAN, SOFT = 260.0, 10.0                 # px the edge leans over the height of a 1080-wide frame; px it is soft over
_X = {}


def turn(o, first, u):
    import numpy as np                       # here, so a renderer can still be imported where numpy is not (the unit-test job)
    h, w = o.shape[:2]; s = w / 1080.0
    if (h, w) not in _X: _X[h, w] = np.arange(w, dtype=np.float32)[None, :] + np.arange(h, dtype=np.float32)[:, None] / h * LEAN * s
    e = u * u * (3 - 2 * u); at = e * (w + (LEAN + 2 * SOFT) * s) - SOFT * s
    m = np.clip((at - _X[h, w]) / (SOFT * s) + 0.5, 0, 1)[..., None]
    return (o.astype(np.float32) * (1 - m) + np.asarray(first, np.float32) * m + 0.5).astype(np.uint8)
