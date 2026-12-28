"""A cut of an old film -> what studio/stunt_video.py draws from: studio/stunts/<key>.mp4, three grey pictures on top of each
other: the film (its flicker and grain taken out), where the person is, where the thing that can kill them is.

    python studio/stunts_prep.py KEY RAW.mp4        RAW: the stretch from `at` seconds on (stunts.json; see docs/brain/styles.md `stunt`)

Run by hand when a stunt is added; the result is kept in the repo. In stunts.json, all in a 640 x 480 picture and film frames of
RAW: `man` holds an outline of each person at a few frames (null: hidden from there on); between them the outline is carried along by the
picture's own motion and fitted to the edges by GrabCut. `ink`: the person is the darkest thing there, so only pixels under it
count; `plain`: the outlines as they are. `danger` is one outline moved in straight lines between its keys."""
import json, os, subprocess, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); W, H = 640, 480


def keyed(track, f):
    """The value of {frame: numbers or null} at frame f, straight lines between the keys; None where a neighbour is null."""
    ks = sorted(int(k) for k in track); lo = max([k for k in ks if k <= f], default=ks[0]); hi = min([k for k in ks if k >= f], default=ks[-1])
    a, b = track[str(lo)], track[str(hi)]
    if a is None or b is None: return np.float32(a) if a is not None and f == lo else np.float32(b) if b is not None and f == hi else None
    a, b = np.float32(a), np.float32(b); return a if hi == lo else a + (b - a) * (f - lo) / (hi - lo)


def clean(F):
    m = np.array([f.mean() for f in F]); k = cv2.getGaussianKernel(13, 3).ravel(); s = np.convolve(np.pad(m, 6, 'edge'), k, 'valid')
    F = [np.clip(f * float(np.clip(q / p, .85, 1.18)), 0, 255).astype(np.uint8) for f, p, q in zip(F, m, s)]          # the flicker
    return [cv2.fastNlMeansDenoisingMulti(F, j, 3, None, 7, 5, 9) if 1 <= j < len(F) - 1 else cv2.fastNlMeansDenoising(F[j], None, 7, 5, 9) for j in range(len(F))]


def fit(rgb, m, dark):
    """An outline that is about right -> the person's own edge."""
    q = 2 * int(np.clip((m > 0).sum() ** .5 / 28, 1, 5)) + 1; near, core = cv2.dilate(m, np.ones((q, q), np.uint8)), cv2.erode(m, np.ones((5, 5), np.uint8)); g = np.full((H, W), cv2.GC_BGD, np.uint8)
    g[near > 0] = cv2.GC_PR_BGD; g[m > 0] = cv2.GC_PR_FGD; g[core > 0] = cv2.GC_FGD; ys, xs = np.nonzero(near)
    if len(ys) < 40 or not (core > 0).any(): return m
    y0, y1, x0, x1 = max(0, ys.min() - 20), ys.max() + 20, max(0, xs.min() - 20), xs.max() + 20; q = g[y0:y1, x0:x1].copy()
    try: cv2.grabCut(rgb[y0:y1, x0:x1], q, None, np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_MASK)
    except cv2.error: return m
    r = np.zeros((H, W), np.uint8); r[y0:y1, x0:x1] = ((q == 1) | (q == 3)) * 255
    if dark is not None: r = np.where((rgb[..., 0] < dark * 255) & (cv2.dilate(m, np.ones((7, 7), np.uint8)) > 0) | (core > 0), 255, 0).astype(np.uint8)
    r = cv2.morphologyEx(cv2.morphologyEx(r, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    return r if .55 < (r > 0).sum() / max(1, (m > 0).sum()) < 1.7 else m                                             # it ran away: the outline stands


def person(track, G, C, a, dark):
    """One mask a frame: from each key outward, half way to the next one, carried by the motion between frames."""
    n = len(G); out = [None] * n; ks = sorted(int(k) for k in track if a <= int(k) < a + n); flow = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); grid = np.stack(np.meshgrid(np.arange(W), np.arange(H)), -1).astype(np.float32)
    for j, k in enumerate(ks):
        if track[str(k)] is None: continue
        lo = a if j == 0 else k if track[str(ks[j - 1])] is None else (ks[j - 1] + k) // 2 + 1; hi = a + n - 1 if j == len(ks) - 1 else k if track[str(ks[j + 1])] is None else (k + ks[j + 1]) // 2
        z = np.zeros((H, W), np.uint8); cv2.fillPoly(z, [np.int32(track[str(k)])], 255); y = fit(C[k - a], z, dark); out[k - a] = y; z = y if dark is None else z
        for way, end in ((1, hi), (-1, lo)):
            m = z; f = k
            while f != end and 0 <= f + way - a < n:
                fl = flow.calc(G[f + way - a], G[f - a], None); m = cv2.remap(m, grid + fl, None, cv2.INTER_LINEAR); m = (m > 127).astype(np.uint8) * 255; f += way; r = fit(C[f - a], m, dark); out[f - a] = r; m = r if dark is None else m
    return out


def by_hand(track, a, n):
    """`plain`: a person who hardly moves, too close in tone to what is behind them for GrabCut: the outlines themselves, one melting into the next."""
    def even(P):
        P = np.float32(P); Q = np.vstack([P, P[:1]]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]); u = np.linspace(0, s[-1], 97)[:-1]; return np.stack([np.interp(u, s, Q[:, k]) for k in (0, 1)], -1)
    T = {k: None if v is None else even(v) for k, v in track.items()}; out = []
    for f in range(a, a + n):
        P = keyed(T, f); z = np.zeros((H, W), np.uint8)
        if P is not None: cv2.fillPoly(z, [np.int32(np.round(P * 16))], 255, cv2.LINE_AA, 4)
        out.append(z)
    return out


def main(key, raw):
    with open(os.path.join(HERE, 'stunts', 'stunts.json')) as fh: S = json.load(fh)[key]
    a, b = S['cut']; c = cv2.VideoCapture(raw); F = []; i = 0
    while i < b:
        ok, im = c.read()
        if not ok: break
        if i >= a: F.append(cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (W, H), interpolation=cv2.INTER_CUBIC))
        i += 1
    keep = raw + '.%d-%d.npy' % (a, b)                                                                     # the slow part, once
    if not os.path.exists(keep): np.save(keep, np.stack(clean(F)))
    G = list(np.load(keep)); eq = cv2.createCLAHE(3, (6, 6)); C = [cv2.cvtColor(eq.apply(g) if not S.get('ink') else g, cv2.COLOR_GRAY2BGR) for g in G]
    P = [by_hand(t, a, len(G)) if S.get('plain') else person(t, G, C, a, S.get('ink')) for t in S['man']]; out = os.path.join(HERE, 'stunts', key + '.mp4')
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', '%dx%d' % (W, H * 3), '-r', str(S['fps']), '-i', '-', '-c:v', 'libx264', '-preset', 'veryslow', '-crf', '24', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for j, g in enumerate(G):
        man = np.zeros((H, W), np.uint8); dan = man.copy()
        for q in P:
            if q[j] is not None: man = np.maximum(man, q[j])
        d = keyed(S['danger'], a + j)
        if d is not None: cv2.fillPoly(dan, [np.round(d).astype(np.int32)], 255)
        p.stdin.write(np.vstack([g, cv2.GaussianBlur(man, (0, 0), 1), cv2.GaussianBlur(dan, (0, 0), 1)]).tobytes())
    p.stdin.close(); p.wait(); print(key, len(G), 'frames', os.path.getsize(out) // 1024, 'KB')


if __name__ == '__main__': main(*sys.argv[1:3])
