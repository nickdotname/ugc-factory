"""The crew's faces, drawn with a brush: ink lines that swell and thin, as the block cutters did them."""
import numpy as np, cv2
NAMES = ['flat', 'shut', 'yell', 'side', 'strain', 'grin', 'sing1', 'sing2', 'sing3']; N = 512; K = 3
INKC = (20, 30, 48)


def _brush(im, P, w, col=INKC):
    P = np.asarray(P, float); n = len(P); t = np.linspace(0, n - 1 - 1e-6, 90); i = t.astype(int); u = (t - i)[:, None]; g = lambda j: P[np.clip(j, 0, n - 1)]; a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2); q = .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - 3 * c + d - a) * u ** 3); s = np.linspace(0, 1, 90)
    for (x, y), v in zip(q, s): cv2.circle(im, (int((x * .5 + .5) * N * K * 16), int((.5 - y * .5) * N * K * 16)), int(max(.004, w * (.35 + .65 * np.sin(np.pi * min(1, v * .85 + .12)))) * N * K * .5 * 16), (*col, 255), -1, cv2.LINE_AA, 4)


def face(kind):
    im = np.zeros((N * K, N * K, 4), np.uint8); im[..., :3] = INKC; b = lambda P, w, c=INKC: _brush(im, P, w, c); px = lambda x, y: (int((x * .5 + .5) * N * K), int((.5 - y * .5) * N * K)); el = lambda x, y, rx, ry, c, a=0: cv2.ellipse(im, px(x, y), (int(rx * .5 * N * K), int(ry * .5 * N * K)), a, 0, 360, (*c, 255), -1, cv2.LINE_AA)
    for s in (-1, 1): el(s * .46, -.24, .13, .085, (232, 150, 118))
    look = {'side': -.05, 'yell': 0, 'flat': 0, 'strain': 0}.get(kind, 0)
    for s in (-1, 1):
        x = s * .33
        if kind in ('flat', 'side', 'sing1', 'sing2'):
            el(x, .05, .165, .082, (252, 246, 232)); el(x + look * 1.2, .055, .062, .074, INKC); el(x + look * 1.2 - .018, .078, .018, .018, (255, 255, 255)); b([(x - .19, .055), (x - .06, .14), (x + .08, .14), (x + .19, .055)], .044); b([(x - .15, .005), (x, -.035), (x + .15, .005)], .016); b([(x - s * .16, .22), (x, .30), (x + s * .19, .27)], .062)
        elif kind == 'shut': b([(x - .17, .06), (x, .0), (x + .17, .06)], .046); b([(x - s * .16, .20), (x, .27), (x + s * .19, .24)], .06)
        elif kind == 'yell': el(x, .10, .175, .165, INKC); el(x, .10, .150, .140, (253, 248, 236)); el(x + .01, .10, .050, .054, INKC); b([(x - s * .17, .33), (x, .42), (x + s * .2, .36)], .066)
        elif kind == 'strain': el(x, .10, .165, .150, INKC); el(x, .10, .140, .125, (253, 248, 236)); el(x - .045, .09, .046, .050, INKC); b([(x - s * .17, .36), (x, .40), (x + s * .2, .31)], .062)
        elif kind in ('grin', 'sing3'): b([(x - .17, .03), (x, .13), (x + .17, .03)], .052); b([(x - s * .16, .25), (x, .34), (x + s * .19, .29)], .06)
    b([(-.05, .12), (-.085, -.10), (-.10, -.20), (-.02, -.235), (.055, -.205)], .026)
    if kind == 'yell': el(0, -.52, .25, .205, INKC); el(0, -.53, .222, .178, (120, 26, 34)); el(0, -.63, .15, .075, (214, 92, 84)); cv2.rectangle(im, px(-.14, -.355), px(.14, -.405), (250, 244, 228, 255), -1)
    elif kind in ('sing1', 'sing2', 'sing3'):
        q = {'sing1': (.15, .085), 'sing2': (.19, .15), 'sing3': (.25, .20)}[kind]; el(0, -.50, *q, INKC); el(0, -.505, q[0] - .026, q[1] - .026, (120, 26, 34))
        if kind != 'sing1': el(0, -.50 - q[1] * .5, q[0] * .55, q[1] * .34, (214, 92, 84)); cv2.rectangle(im, px(-q[0] * .5, -.50 + q[1] * .78), px(q[0] * .5, -.50 + q[1] * .52), (250, 244, 228, 255), -1)
    elif kind == 'grin': b([(-.27, -.40), (-.12, -.53), (.12, -.53), (.27, -.40)], .045); b([(-.25, -.41), (0, -.44), (.25, -.41)], .028)
    elif kind == 'strain': el(0, -.49, .26, .125, INKC); el(0, -.49, .235, .100, (250, 244, 228)); [b([(q, -.39), (q, -.59)], .016) for q in (-.16, -.08, 0, .08, .16)]; b([(-.23, -.49), (.23, -.49)], .018)
    else: b([(-.14, -.455), (-.03, -.435), (.05, -.452), (.16, -.445)], .034); b([(-.05, -.54), (.05, -.54)], .018)
    return cv2.resize(im, (N, N), interpolation=cv2.INTER_AREA)


def sheet(): return np.ascontiguousarray(np.stack([face(k) for k in NAMES]))
