#!/usr/bin/env python3
"""earth.data.live, style `journeys` (2026-12-24, Dylan: "more of the 3D earth videos about topics like texts"): the real way of an everyday thing,
followed from a hand to the whole planet and back, in one move.

    python studio/journeys_video.py SONG_DIR SEED OUT.mp4 [--steps 0,2,5 | --frames a,b]    (CQ_KNOBS='{"topic":"text"}')

text: a message from New York to Tokyo. phone, cell tower, data centre, the United States, the Pacific floor, the planet, a Japanese beach, a tower, a
phone that buzzes on a bar line where the song lifts. What is true and where it is from: studio/journeys.json (sources, limits, the scripts of the topics
not made into films yet). The clock is a measured network delay (half of a round trip), shared out along the way by distance: phones, towers and an app's
own servers add to it, and it says "one way, on the network". The sea route is a straight line on the globe between the published landing towns of one
real cable (Bandon, Oregon and Chikura, Japan); no cable company's map is used. Ground: scripts/build_journeys.py. Knobs: topic (SUBJECT)."""
import json, math, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import earth3d as E

DATA = os.path.join(E.HERE, 'data', 'journeys'); BOX = (120., 300., 15., 63.); PQ = 40; TERRA = os.path.join(E.HERE, 'animkit', 'skills', 'terra'); SR = 48000
STEPS = 10; HIT = 9                                       # the phone buzzes on step 9
NY, BANDON, CHIKURA, TOKYO = (40.713, -74.006), (43.119, -124.408), (34.976, 139.955), (35.68, 139.76)
ONE_WAY = .0718                                           # s: half of 143.5 ms, the median of 50 probes New York - Tokyo, 2026-12-24 (journeys.json)
LIVE = ['text']                                           # topics with a whole film; the others have stills only


def topics():
    with open(os.path.join(E.HERE, 'journeys.json'), encoding='utf-8') as fh: return json.load(fh)


def arc(a, b, n):
    """n points of the shortest way from a to b (degrees) and its length in km."""
    import numpy as np
    v = [np.array([math.cos(math.radians(p[0])) * math.cos(math.radians(p[1])), math.cos(math.radians(p[0])) * math.sin(math.radians(p[1])), math.sin(math.radians(p[0]))]) for p in (a, b)]
    w = math.acos(float(v[0] @ v[1])); t = np.linspace(0, 1, n)[:, None]; q = (np.sin((1 - t) * w) * v[0] + np.sin(t * w) * v[1]) / math.sin(w)
    return [[round(math.degrees(math.asin(z)), 3), round(math.degrees(math.atan2(y, x)), 3)] for x, y, z in q], w * 6371.0


def lift(song_dir, beats, steps, hit):
    """Where the film starts, in seconds: the bar line on which the song lifts and stays up is step `hit`."""
    import numpy as np, soundfile as sf, beat as audio
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: s = json.load(fh)
    y, sr = sf.read(os.path.join(song_dir, 'master.ogg'), dtype='float32', always_2d=True); n = int(.05 * sr); m = y.mean(1); db = 10 * np.log10((m[:len(m) // n * n].reshape(-1, n) ** 2).mean(1) + 1e-7); lv = lambda a, b: float(np.mean(db[max(0, int(a / .05)):max(1, int(b / .05))])); dur = len(y) / sr; top = np.percentile(db, 60); best = []
    for b0 in range(0, int(audio.beat_of_time(s, dur)) - beats * steps - 1, 4):
        a, h, e = (audio.time_of_beat(s, b0 + beats * k) for k in (0, hit, steps))
        if a < .3: continue
        best.append((lv(h, h + 2.5) - lv(h - 2.5, h) - .8 * max(0, top - 4 - lv(h, e)) - .5 * max(0, top - 14 - lv(a, h)), a))
    return max(best)[1] if best else 23.


def strip(files, work):
    """The sharp strip of the night globe: moonlit relief, the sea floor through the water, and the lights of the towns."""
    import cv2, numpy as np
    W = lambda s: os.path.join(work, s); z = cv2.imread(os.path.join(DATA, 'text.jp2'), cv2.IMREAD_UNCHANGED)
    if z is None: print('not rendered: no ground for journeys'); raise SystemExit(3)
    z = z.astype(np.float32) - E.OFF; H, Wd = z.shape; world = cv2.imread(os.path.join(E.HERE, 'data', 'drops', 'globe.webp'))[..., ::-1].astype(np.float32) / 255
    lat = BOX[3] - (np.arange(H) + .5) / PQ; lon = BOX[0] + (np.arange(Wd) + .5) / PQ
    files['strip.jpg'] = W('strip.jpg'); E.write_rgb(files['strip.jpg'], night(z, 111.2 / PQ, lat, pick(world, lat, lon)), 90)
    li = cv2.imread(os.path.join(DATA, 'text_lights.webp'), 0); files['strip_lights.jpg'] = W('strip_lights.jpg'); cv2.imwrite(files['strip_lights.jpg'], li, [cv2.IMWRITE_JPEG_QUALITY, 90])
    g = (1201, 321); cv2.resize(cv2.GaussianBlur(z, (0, 0), 2.2), g, interpolation=cv2.INTER_AREA).round().astype('<i2').tofile(W('strip.bin')); files['strip.bin'] = W('strip.bin'); return dict(box=BOX, grid=g)


def pick(world, lat, lon):
    import cv2, numpy as np
    h, w = world.shape[:2]; X, Y = np.meshgrid(((lon + 180) % 360) / 360 * w - .5, (90 - lat) / 180 * h - .5); return cv2.remap(np.concatenate([world, world[:, :2]], 1), X.astype(np.float32), Y.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def night(z, km, lat, rgb, day=0.):
    """Moonlight on relief z (metres, north up, `km` a pixel down): srgb. day: 0 night, 1 full light."""
    import cv2, numpy as np
    kx = (km * np.maximum(.2, np.cos(np.radians(lat))))[:, None]; s = np.where(z > 0, z, z * .85); out = 0
    for sg, w in ((.7, .55), (2.6, .45)): b = cv2.GaussianBlur(s, (0, 0), sg); gx = cv2.Sobel(b, cv2.CV_32F, 1, 0, ksize=3) / 8 / 1000 / kx; gy = cv2.Sobel(b, cv2.CV_32F, 0, 1, ksize=3) / 8 / 1000 / km; k = 14 if sg < 1 else 24; n = np.sqrt((gx * k) ** 2 + (gy * k) ** 2 + 1); out = out + w * np.clip((.62 * gx * k + .52 * gy * k * 1 + .60) / n, 0, 1.4)       # light from the north-west
    ao = np.clip(1 + (cv2.GaussianBlur(s, (0, 0), 1.2) - cv2.GaussianBlur(s, (0, 0), 14)) / 2600, .55, 1.4); shade = (out * 1.45 * ao)[..., None]
    a = np.clip(rgb, 0, 1) ** 2.2; g = (a @ np.float32([.3, .59, .11]))[..., None]; land = np.clip((z + 2) / 6, 0, 1)[..., None]
    moon = (g * .75 + a * .25) * np.float32([.36, .52, .86]) * 1.05 + np.float32([.010, .016, .030]); sun = (g + (a - g) * 1.15) * np.float32([1.9, 1.75, 1.55]) + .012
    sea = E.ramp(z, [(-8500, '#020817'), (-6000, '#0a1f45'), (-4800, '#0f2f60'), (-3200, '#163f74'), (-1500, '#1d5088'), (0, '#205a8c')]); c = (moon * (1 - day) + sun * day) * land + sea * (1 + .9 * day) * (1 - land); return np.clip(c * shade, 0, 1) ** (1 / 2.2)


def world(files, work, day=0.):
    import cv2, numpy as np
    W = lambda s: os.path.join(work, s); w = cv2.imread(os.path.join(E.HERE, 'data', 'drops', 'globe.webp'))[..., ::-1].astype(np.float32) / 255; w = cv2.resize(w, (4096, 2048), interpolation=cv2.INTER_CUBIC); z = cv2.resize(E.heights('world'), (4096, 2048), interpolation=cv2.INTER_AREA)
    files['world.jpg'] = W('world.jpg'); E.write_rgb(files['world.jpg'], night(z, 180 * 111.2 / 2048, 90 - (np.arange(2048) + .5) / 2048 * 180, w, day), 90)
    li = cv2.imread(os.path.join(DATA, 'world_lights.webp'), 0); files['world_lights.jpg'] = W('world_lights.jpg'); cv2.imwrite(files['world_lights.jpg'], li if li is not None else np.zeros((64, 128), np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88])


def js(files, name):
    for f in ('journey_kit.js', name): files[f] = os.path.join(TERRA, f)


def effects(events, dur, path):
    """The film's own small sounds, made here: a tap, air going past, a phone that buzzes on a table."""
    import numpy as np, soundfile as sf
    from scipy.signal import butter, sosfilt
    r = np.random.RandomState(3); o = np.zeros((int((dur + 1) * SR), 2), 'f4'); X = lambda s: np.arange(int(s * SR)) / SR; band = lambda y, a, b: sosfilt(butter(2, (a, b), 'band', fs=SR, output='sos'), y)
    for kind, t, a in events:
        if kind == 'tap': x = X(.12); y = (np.sin(2 * np.pi * (900 * x + 2600 * x * x)) * np.exp(-x * 45) + .3 * band(r.normal(0, 1, len(x)), 1500, 7000) * np.exp(-x * 160)) * .30
        elif kind == 'air': x = X(.9); y = band(r.normal(0, 1, len(x)), 200, 2600) * np.sin(np.pi * x / .9) ** 3 * .16
        elif kind == 'deep': x = X(1.8); y = band(r.normal(0, 1, len(x)), 50, 420) * np.sin(np.pi * x / 1.8) ** 2 * .5
        elif kind == 'buzz': x = X(.42); y = np.sign(np.sin(2 * np.pi * 158 * x)) * .5 + np.sin(2 * np.pi * 316 * x); y = band(y, 120, 1800) * np.minimum(1, x / .015) * np.minimum(1, (.42 - x) / .04) * .20
        else: continue
        i = int(t * SR); y = y[:len(o) - i] * a; o[i:i + len(y)] += y[:, None].astype('f4')
    sf.write(path, o, SR)


def when(st, x): return next((i for i, v in enumerate(st) if v >= x), len(st) - 1)


def depth(p):
    """Metres of water in the relief at points of a route."""
    import cv2, numpy as np
    z = cv2.imread(os.path.join(DATA, 'text.jp2'), cv2.IMREAD_UNCHANGED).astype(np.float32) - E.OFF; return [float(-z[int((BOX[3] - a) * PQ), int(((b % 360) - BOX[0]) * PQ)]) for a, b in p]


def plan_text(song_dir, seed, t0, work, info):
    clock = E.Clock(song_dir, t0, STEPS, least=1.45); files = {}; world(files, work); st = strip(files, work); js(files, 'journey_text.js')
    a, la = arc(NY, BANDON, 90); b, lb = arc(BANDON, CHIKURA, 220); c, lc = arc(CHIKURA, TOKYO, 12); d = depth(b[2:-2]); km = la + lb + lc
    spec = dict(clock.spec(seed), film='journey_text.js', strip=st, land=a, sea=b, last=c, share=[0, .012, .03, round(la / km, 4), round((la + lb) / km, 4)], total=ONE_WAY, title=info['title'], says=info['says'], count=info['unit'], src=info['credit'] + '<br>' + clock.credit)
    T = lambda x: when(clock.st, x) / E.FPS; fx = [('tap', T(.25), 1), ('air', T(.42), .9), ('air', T(1.6), .7), ('air', T(2.75), .8), ('deep', T(4.0), 1), ('air', T(5.9), .8), ('air', T(7.3), .8), ('buzz', T(9.0), 1), ('buzz', T(9.0) + .55, .8)]
    return spec, files, clock, dict(topic='text', km=[round(x) for x in (la, lb, lc)], deepest=round(max(d)), mean=round(sum(d) / len(d)), light_ms=round(km / 204.2, 1), fx=fx)


def plan(song_dir, seed, t0, work):
    import knobs as K, random
    r = random.Random(seed * 7919 + 101); topic = os.environ.get('CQ_TOPIC') or K.pick('topic', LIVE, r)      # CQ_TOPIC: stills of a topic that is not live; J = topics()[topic]
    if topic != 'text':
        import journeys_more as M
        return M.plan(topic, song_dir, seed, t0, work, J)
    return plan_text(song_dir, seed, lift(song_dir, beats(song_dir), STEPS, HIT), work, J)


def beats(song_dir, least=1.45):
    with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: spb = 60. / json.load(fh)['tempo']
    return next((b for b in (2, 4, 8) if b * spb >= least), 8)


def draw(spec, files, tmp, frames, png=0):
    """Frames of the page through the machine's Chrome, several browsers side by side (skills/spots/shoot.mjs); their paths in order."""
    kit = os.path.join(E.HERE, 'animkit', 'kit'); page = os.path.join(tmp, 'page.html')
    with open(os.path.join(TERRA, 'journeys.html'), encoding='utf-8') as fh: html = fh.read()
    with open(page, 'w', encoding='utf-8') as fh: fh.write(html.replace('__SPEC__', json.dumps(spec, ensure_ascii=False).replace('</', '<\\/')))
    with open(os.path.join(tmp, 'v.json'), 'w', encoding='utf-8') as fh: json.dump(dict(page=page, files=files, n=spec['n'], kit=kit), fh)
    r = subprocess.run(['node', os.path.join(E.HERE, 'animkit', 'skills', 'spots', 'shoot.mjs'), tmp, frames, str(png)], stdin=subprocess.DEVNULL, capture_output=True, text=True); print(r.stdout[-3000:], r.stderr[-1500:], flush=True); d = os.path.join(tmp, 'shots')
    if r.returncode: sys.exit('3D render failed')
    return sorted(os.path.join(d, x) for x in os.listdir(d) if x[0].isdigit())


def main(plan_):
    import knobs as K, shutil
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; w = os.environ.get('CQ_WINDOW'); tmp = tempfile.mkdtemp(prefix='journey-')
    try:
        spec, files, clock, info = plan_(song_dir, seed, float(w.split(',')[0]) if w else 23.0, tmp); fr = None
        if '--frames' in sys.argv: fr = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
        if '--steps' in sys.argv: fr = [when(clock.st, float(v)) for v in sys.argv[sys.argv.index('--steps') + 1].split(',')]      # by step, whatever the song's tempo
        if fr:
            from PIL import Image
            print(json.dumps(info)[:900], clock.n, 'frames', fr); fr = sorted(set(min(f, clock.n - 1) for f in fr)); ps = draw(spec, files, tmp, ','.join(map(str, fr)), 1); size = (1080, 1920) if len(ps) == 1 else (540, 960); sheet = Image.new('RGB', (size[0] * len(ps), size[1]))
            for j, p in enumerate(ps): sheet.paste(Image.open(p).convert('RGB').resize(size, Image.LANCZOS), (size[0] * j, 0))
            sheet.save(out); print('sheet', out); return
        ps = draw(spec, files, tmp, 'all'); d = spec['dur']
        if len(ps) < clock.n: sys.exit('3D render failed: %d of %d frames' % (len(ps), clock.n))
        cmd = ['ffmpeg', '-v', 'error', '-y', '-framerate', str(E.FPS), '-i', os.path.join(tmp, 'shots', '%05d.jpg'), '-ss', '%.4f' % clock.ts, '-t', '%.4f' % d, '-i', os.path.join(song_dir, 'master.ogg')]; af = 'afade=t=in:d=0.02,afade=t=out:st=%.3f:d=0.35' % (d - .35)
        if info.get('fx'): fx = os.path.join(tmp, 'fx.wav'); effects(info['fx'], d, fx); cmd += ['-i', fx, '-filter_complex', '[1:a]%s[m];[m][2:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.97:level=0[a]' % af, '-map', '0:v', '-map', '[a]']
        else: cmd += ['-map', '0:v', '-map', '1:a', '-af', af]
        r = subprocess.run(cmd + ['-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'), '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
        if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
        rec = dict(K.record(), plan=dict(info, t0=round(clock.ts, 3), t1=round(clock.ts + d, 3)))
        with open(out[:-4] + '.json', 'w', encoding='utf-8') as fh: json.dump(rec, fh, ensure_ascii=False)
        print('done', out, rec.get('knobs'))
    finally: shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__': main(plan)
