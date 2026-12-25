"""Puts a cold opener in front of a finished lyric film: a small event whose outcome you want to see, and the thing it happens to IS the film.

    from openers3d import join
    name = join.ask(seed)                        # the knob `opener`: none, or one of NAMES ('none' for everybody until nightly.yaml `dice:` says otherwise)
    join.put(out, song_dir, name, t0, first)     # out: the film's mp4, t0: where it starts in the song, first: when its first word is sung

The film starts on the word at `first`; whatever it had before that is cut. The opener's clip is in clips/<name>/ (drawn once by set3d.py; no
opener depends on a song), and carries where the film shows: `m` (a screen or a skin), the screen's corners in every frame, what flies on after
the switch (`d`, with alpha). What the film had before that word runs on the screen, or inside the rubber, up to the switch. Three ways in: a screen that
comes to fill the picture (phone, dominoes), a skin that tears (balloon), a splash (glass)."""
import json, math, os, random, subprocess, sys, tempfile, time
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import knobs as K
W, H, FPS, LONGEST = 1080, 1920, 30, 25.0
NAMES = ('glass', 'phone', 'balloon', 'dominoes'); WAY = dict(glass='splash', phone='screen', balloon='skin', dominoes='screen')
CLIPS = os.path.join(HERE, 'clips')
LIN = (np.arange(256, dtype=np.float32) / 255) ** 2.2


def ask(seed):
    """The knob. Its own dice, so a film's other choices do not change with it. Weight 0 on every opener here: paused."""
    name = K.pick('opener', ('none',) + NAMES, random.Random(int(seed) * 31 + 5), weights=[1] + [0] * len(NAMES))
    return name if name == 'none' or ready(name) else drop('the clip of %s is missing or not whole' % name)


def ready(name):
    """Its clip is here and whole (counted, not decoded): a film never waits for an opener or fails over one."""
    try:
        i = info(name); d = os.path.join(CLIPS, name); need = dict(a=i['pre'] + i['tail']); need.update(dict(d=i['debris']) if i['debris'] else {}, **({} if WAY[name] == 'splash' else dict(m=i['pre'])))
        return all(int(cv2.VideoCapture(os.path.join(d, f + '.mp4')).get(cv2.CAP_PROP_FRAME_COUNT)) >= n for f, n in need.items()) and (WAY[name] != 'screen' or len(i['quads']) >= i['pre'])
    except (OSError, ValueError, KeyError): return False


def drop(why):
    """An opener that was drawn and cannot be used: the film goes out plain and is counted as plain."""
    print('no opener: ' + why, flush=True); K.CHOSEN['opener'] = 'none'; return 'none'


_Q = {}


def fine(name):
    """The film is encoded twice when something goes in front of it: the first time nearly without loss (call it before the film is written)."""
    if name != 'none': _Q.update({k: os.environ.get(k) for k in ('CQ_CRF', 'CQ_MAXRATE', 'CQ_BUFSIZE')}); os.environ.update(CQ_CRF='12', CQ_MAXRATE='80M', CQ_BUFSIZE='160M')
    return name


def info(name):
    with open(os.path.join(CLIPS, name, 'clip.json')) as fh: return json.load(fh)


def secs(name): return info(name)['pre'] / FPS


def read(path):
    c = cv2.VideoCapture(path); out = []
    while True:
        ok, f = c.read()
        if not ok: return out
        out.append(f)


def big(a): return cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC)
def ease(x): x = min(1., max(0., x)); return x * x * (3 - 2 * x)
def light(a): return cv2.LUT(a, LIN)
def paper(a): return (np.clip(a, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8)


class Clip:
    def __init__(s, name):
        d = os.path.join(CLIPS, name); s.name, s.i = name, info(name); s.way = WAY[name]; s.pre, s.tail, s.deb = (s.i[k] for k in ('pre', 'tail', 'debris'))
        s.a = read(os.path.join(d, 'a.mp4')); s.m = read(os.path.join(d, 'm.mp4')) if s.way != 'splash' else []; s.d = [cv2.medianBlur(x, 3) for x in read(os.path.join(d, 'd.mp4'))] if s.deb else []; s.n = s.pre + max(s.tail, s.deb); s.hit = s.i.get('hit') or [.5, .5]
        if len(s.a) != s.pre + s.tail or len(s.d) != s.deb: sys.exit('opener %s: its clip is not whole (%d, %d)' % (name, len(s.a), len(s.d)))
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); hx, hy = s.hit[0] * W, s.hit[1] * H; th = np.arctan2(yy - hy, xx - hx); q = random.Random(5); s.far = np.hypot(xx - hx, yy - hy)
        s.rag = 1 + sum(a * np.sin(f * th + q.uniform(0, 6.28)) for f, a in ((3, .07), (7, .05), (13, .04), (29, .03), (53, .02)))

    def screen(s, k, film):
        """The film as light from the screen, eight moments of this frame together."""
        fill = ease((k - (s.pre - 6)) / 5.); acc = np.zeros((H, W, 3), np.float32); Q = s.i['quads'][k]; src = np.float32([[0, 0], [W, 0], [W, H], [0, H]]); full = src
        small = max(1, min(6, int(.5 * W / max(8., np.hypot(*(np.array(Q[0][1][:2]) - Q[0][0][:2]) * (W, H))))))      # a far screen: soften first or it shimmers
        f = light(film); f = cv2.GaussianBlur(f, (0, 0), small * .45) if small > 1 else f; step = 1 if fill < 1 else 8
        for q in Q[::step]:
            dst = np.float32([[x * W, y * H] for x, y, _ in q]) * (1 - fill) + full * fill; acc += cv2.warpPerspective(f, cv2.getPerspectiveTransform(src, np.float32(dst)), (W, H), flags=cv2.INTER_LINEAR)
        acc /= len(Q[::step]); m = big(s.m[k])[..., :1].astype(np.float32) / 255; m = m * (1 - fill) + fill; return light(big(s.a[k])) * (1 - fill) + acc * m * (.78 + .22 * fill)

    def hole(s, k):
        """1 where the film is, `k` frames after the switch (0 = the switch): out from where it broke, with a torn edge."""
        R = (860, 1500, 2300, 3200)[min(k, 3)]; return np.clip((R * s.rag - s.far) / (26 + 30 * k) + .5, 0, 1)[..., None].astype(np.float32)

    def frame(s, k, film):
        """Frame k of the video; film: the film's own picture for it (its first one until the switch). BGR uint8."""
        if s.way == 'screen': return film if k >= s.pre else paper(s.screen(k, film))
        if k < s.pre:
            a = big(s.a[k])
            if s.way == 'skin' and s.m:                          # the film shines through the rubber as it gets thin
                g = .62 * ease((k / s.pre - .25) / .75); m = big(s.m[k])[..., :1].astype(np.float32) / 255; x = cv2.GaussianBlur(light(film), (0, 0), 7 - 4 * k / s.pre); a = paper(light(a) * (1 - .30 * g * m) + x * m * g * np.float32([.42, .46, 1.0]))
            return a
        j = k - s.pre; o = film
        if j < min(s.tail, 4): h = s.hole(j); e = np.clip(1 - np.abs(h - .5) * 2, 0, 1); o = np.clip(big(s.a[k]) * (1 - h) + film * h + (55 if s.way == 'splash' else 0) * e, 0, 255).astype(np.uint8)
        if j < s.deb:
            d = s.d[j]; w = d.shape[1] // 2; go = 1 - ease((j - s.deb * .45) / (s.deb * .55))      # gone before the next words;
            c, al = big(d[:, :w]).astype(np.float32), big(d[:, w:])[..., :1].astype(np.float32) / 255; o = np.clip(o * (1 - al * go) + c * go, 0, 255).astype(np.uint8)
        return o


class Word:
    """The first words sung, in broken glass: the pieces come up from the smash, lock as the word, hold while it is sung and drop.
    hold: how long it stands, out: how long it takes to be gone after that. Nothing of it is left at hold + out, when the next words are up."""
    def __init__(s, rows, font, y, hit, hold, out=.30, seed=3):
        from PIL import Image, ImageDraw, ImageFont
        lay = Image.new('L', (W, H)); d = ImageDraw.Draw(lay); sizes = []
        for r in rows:
            z = 420; f = ImageFont.truetype(font, z); z = int(z * min(1, W * .74 / f.getlength(r))); sizes.append(z)
        tot = sum(sizes) * 1.02; yy = y - tot / 2
        for r, z in zip(rows, sizes): d.text((W / 2, yy + z * .51), r, font=ImageFont.truetype(font, z), fill=255, anchor='mm'); yy += z * 1.02
        m = np.asarray(lay); q = np.random.default_rng(seed); ys, xs = np.nonzero(m > 128); pick = q.choice(len(ys), 46, replace=False); P = np.stack([xs[pick], ys[pick]], 1).astype(np.float32); gy, gx = np.mgrid[0:H, 0:W].astype(np.float32); D = np.full((H, W), 1e9, np.float32); L = np.zeros((H, W), np.int32)
        for k, (px, py) in enumerate(P): e = (gx - px) ** 2 + (gy - py) ** 2; n = e < D; D[n] = e[n]; L[n] = k
        s.p = []; s.hold, s.out = hold, max(.07, out); s.hit = np.float32([hit[0] * W, hit[1] * H])
        for k in range(len(P)):
            a = ((L == k) & (m > 128)).astype(np.uint8)
            if a.sum() < 60: continue
            ys, xs = np.nonzero(a); x0, x1, y0, y1 = xs.min() - 14, xs.max() + 15, ys.min() - 14, ys.max() + 15; x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1); a = cv2.erode(a[y0:y1, x0:x1], np.ones((3, 3), np.uint8)); dt = cv2.distanceTransform(a, cv2.DIST_L2, 5); hgt = cv2.GaussianBlur(np.minimum(dt, 11), (0, 0), 1.6); nx, ny = cv2.Sobel(hgt, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(hgt, cv2.CV_32F, 0, 1) / 8
            tilt = q.normal(0, .16, 2); nx, ny = nx + tilt[0] * a, ny + tilt[1] * a; al = np.clip(cv2.GaussianBlur(a.astype(np.float32), (0, 0), .8), 0, 1); shine = np.clip(-(nx * .55 + ny * .83), 0, 1) ** 1.3; dark = np.clip(nx * .55 + ny * .83, 0, 1); streak = np.clip(np.cos((gx[y0:y1, x0:x1] * .8 + gy[y0:y1, x0:x1]) / (90 + 50 * q.random()) + q.uniform(0, 6)) - .72, 0, 1) * 2.2
            s.p.append(dict(box=(x0, y0, x1, y1), a=al, nx=nx, ny=ny, shine=shine, dark=dark, streak=streak, c=np.float32([(x0 + x1) / 2, (y0 + y1) / 2]), lag=q.uniform(0, .035), spin=q.uniform(-220, 220), far=q.uniform(.7, 1.6), fall=(q.uniform(-120, 120), q.uniform(-160, 60), q.uniform(-160, 160), q.uniform(0, .07))))

    def draw(s, img, t):
        """t: seconds since the switch."""
        if t >= s.hold + s.out: return img
        fast = .30 / s.out; left = 1 - ease((t - s.hold - .1 * s.out) / (.85 * s.out))      # a short gap before the next words: the same fall, quicker
        o = img.astype(np.float32); sh = np.zeros((H, W), np.float32); todo = []
        for p in s.p:
            u = min(1, max(0, (t + .034 - p['lag']) / .12)); u = 1 - (1 - u) ** 2.4; x0, y0, x1, y1 = p['box']; c = p['c']
            pos = s.hit + (c - s.hit) * u; ang, k = p['spin'] * (1 - u), (1 - u) * p['far'] + 1.0; v = (t - s.hold) * fast - p['fall'][3]
            if v > 0: pos = pos + np.float32([p['fall'][0] * v, p['fall'][1] * v * 4 + 5200 * v * v]); ang += p['fall'][2] * v * 3
            M = cv2.getRotationMatrix2D((float((x1 - x0) / 2), float((y1 - y0) / 2)), ang, k); hw = int((x1 - x0 + y1 - y0) * k * .75) + 4; M[:, 2] += (hw - (x1 - x0) / 2, hw - (y1 - y0) / 2); cx, cy = int(round(pos[0])), int(round(pos[1])); X0, Y0, X1, Y1 = max(0, cx - hw), max(0, cy - hw), min(W, cx + hw), min(H, cy + hw)
            if X1 <= X0 or Y1 <= Y0: continue
            cut = (slice(Y0 - cy + hw, Y1 - cy + hw), slice(X0 - cx + hw, X1 - cx + hw)); w = {n: cv2.warpAffine(p[n].astype(np.float32), M, (2 * hw, 2 * hw), flags=cv2.INTER_LINEAR)[cut] for n in ('a', 'nx', 'ny', 'shine', 'dark', 'streak')}; todo.append(((X0, Y0, X1, Y1), w)); np.maximum(sh[Y0:Y1, X0:X1], w['a'], out=sh[Y0:Y1, X0:X1])
        halo = cv2.GaussianBlur(cv2.dilate(sh, np.ones((17, 17), np.uint8)), (0, 0), 9); halo = np.roll(halo, 7, 0) * left; o *= 1 - .62 * halo[..., None]; src = img
        for (X0, Y0, X1, Y1), w in todo:
            gy, gx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32); r = cv2.remap(src, np.clip(gx + w['nx'] * 60, 0, W - 1), np.clip(gy + w['ny'] * 60, 0, H - 1), cv2.INTER_LINEAR).astype(np.float32)
            g = r * .34 + np.float32([252, 250, 240]) * .60 + 120 * w['shine'][..., None] - np.float32([70, 90, 130]) * w['dark'][..., None] * 1.5 + 34 * w['streak'][..., None]; a = w['a'][..., None] * left; o[Y0:Y1, X0:X1] = o[Y0:Y1, X0:X1] * (1 - a) + g * a
        return np.clip(o, 0, 255).astype(np.uint8)


def song(song_dir, a, b):
    """The master from a to b seconds, (n, 2) at 48 kHz; silence before the song starts."""
    import pagetake as PT
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % max(0, a), '-t', '%.4f' % (b - max(0, a)), '-i', PT.master_of(song_dir), '-f', 'f32le', '-ac', '2', '-ar', '48000', '-'], capture_output=True); y = np.frombuffer(r.stdout, np.float32).reshape(-1, 2); n = int(round((b - a) * 48000)); pad = int(round(max(0, -a) * 48000)); o = np.zeros((n, 2), np.float32); m = min(len(y), n - pad); o[pad:pad + m] = y[:m]; return o


def onset(song_dir, t):
    """When the word heard at `t` really starts: where the voice alone rises (lines.json can be a few frames early). `t` itself without a stem."""
    p = next((os.path.join(song_dir, 'stems', 'Vocals' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'stems', 'Vocals' + e))), None)
    if not p or t < .3: return t
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % (t - .2), '-t', '0.5', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'], capture_output=True); y = np.frombuffer(r.stdout, np.float32)
    if len(y) < 7000: return t
    e = np.sqrt(np.convolve(y ** 2, np.ones(160) / 160, 'same'))[::80]; at = t - .2 + np.arange(len(e)) * .005; top = e[(at > t - .06) & (at < t + .16)].max()      # every 5 ms
    if top < .01: return t
    k = [i for i in range(1, len(e)) if t - .06 <= at[i] <= t + .12 and e[i] >= .3 * top > e[i - 1]]; return round(float(at[k[0]]), 3) if k else t


def hook(slug, a, b, need=7.0):
    """The start of the first line worth quoting between a and b that leaves `need` seconds of film (`hooks` in lyrics_confirmed.json, picked by hand), or None."""
    return next((h for h in hooks(slug) if a - .1 <= h <= b - need), None)


def hooks(slug):
    """Every line of a song picked as worth quoting: when each starts."""
    import lyrics as LY
    return [h for e in LY.confirmed(slug) for h in e.get('hooks') or ()]


def two_rows(tx):
    """A phrase as one row, or as the two most even ones when it is long: a word made of glass needs to be tall."""
    w = tx.split(' ')
    if len(tx) <= 7 or len(w) < 2: return [tx]
    k = min(range(1, len(w)), key=lambda k: max(len(' '.join(w[:k])), len(' '.join(w[k:])))); return [' '.join(w[:k]), ' '.join(w[k:])]


def film_frames(path, first):
    """The film's pictures from frame `first` on, one at a time."""
    c = cv2.VideoCapture(path); k = 0
    while True:
        ok, f = c.read()
        if not ok: return
        if k >= first: yield f if f.shape[1] == W else big(f)
        k += 1


def note(out, **plan):
    """The record beside the film: what is in front of it, and where in the song it now starts. opener=None: it went out plain after all."""
    meta = out[:-4] + '.json'
    if not os.path.exists(meta): return
    with open(meta) as fh: r = json.load(fh)
    if plan.get('opener') is None: r.setdefault('knobs', {})['opener'] = 'none'
    else: r['plan'] = dict(r.get('plan') or {}, **plan)
    with open(meta, 'w') as fh: json.dump(r, fh, ensure_ascii=False)


def put(out, song_dir, name, t0, first, **how):
    """`_put`, and whatever goes wrong in it leaves the film as it was, plain and recorded as plain: a hand-made film is not lost over its opener."""
    try: return _put(out, song_dir, name, t0, first, **how)
    except (Exception, SystemExit) as e:
        if how.get('stills') is not None: raise
        drop('%s: %s' % (type(e).__name__, e)); note(out, opener=None); half = out[:-4] + '.open.mp4'
        if os.path.exists(half): os.remove(half)
        return False


def _put(out, song_dir, name, t0, first, word=None, tail_fade=.03, stills=None):
    """The opener in front of the film `out` (written over), and the record beside it brought up to date. `word`: a Word for the splash.
    stills: frame numbers -> returns the pictures and writes nothing."""
    if name == 'none': return False
    from openers3d import sound as S; began = time.time()
    c = Clip(name); cap = cv2.VideoCapture(out); total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); first = onset(song_dir, first); f0 = max(0, int(round((first - t0) * FPS))); sw = t0 + f0 / FPS; n = c.pre + total - f0
    if n / FPS >= LONGEST: drop('%.1f s with it' % (n / FPS)); note(out, opener=None); return False
    lead = min(c.pre, f0); src = film_frames(out, f0 - lead); held = next(src);      # what comes before the line runs on the phone, or inside the balloon, up to the switch
    tmp = tempfile.mkdtemp(prefix='opener-'); wav, new = os.path.join(tmp, 's.wav'), out[:-4] + '.open.mp4'; got = {}
    if stills is None:
        from scipy.io import wavfile                             # not `wave`: a renderer's folder on the path has one of its own
        y = S.mix(name, song(song_dir, sw - c.pre / FPS, sw + (total - f0) / FPS), c.pre / FPS, tail_fade)
        wavfile.write(wav, S.SR, (np.clip(y, -1, 1) * 32767).astype('<i2'))
        env = lambda k, d: (_Q.get(k) if _Q else os.environ.get(k)) or d; enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-crf', env('CQ_CRF', '18'), '-preset', os.environ.get('CQ_PRESET', 'medium'), '-maxrate', env('CQ_MAXRATE', '16M'), '-bufsize', env('CQ_BUFSIZE', '32M'), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', new], stdin=subprocess.PIPE)
    for k in range(n):
        if k > c.pre - lead:                                           # until then the film stands on its first frame
            f = next(src, None)
            if f is not None: held = f
        if stills is not None and k not in stills: 
            if k > max(stills): break
            continue
        o = c.frame(k, held) if k < c.n else held; o = word.draw(o, (k - c.pre) / FPS) if word is not None and k >= c.pre else o
        if stills is not None: got[k] = o
        else: enc.stdin.write(np.ascontiguousarray(o).tobytes())
    if stills is not None: return got
    enc.stdin.close()
    if enc.wait(): sys.exit('opener: encode failed')
    os.replace(new, out); os.remove(wav); os.rmdir(tmp)
    note(out, t0=round(sw - c.pre / FPS, 3), t1=round(sw + (total - f0) / FPS, 3), opener=dict(name=name, secs=round(c.pre / FPS, 3), switch=round(sw, 3)))
    print('opener %s: %.2f s, the switch at %.2f in the song, %.1f s in all; put in front in %d s' % (name, c.pre / FPS, sw, n / FPS, time.time() - began), flush=True); return True
