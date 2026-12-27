"""Picture scenes: a public-domain painting, a NASA photograph, the band's album cover or a stretch of the band's own
video, set in letters chosen by shape (studio/asciiviz/glyphs.py, after Alex Harri) and kept moving by code: a slow
push and drift, a flow field that ripples the water and the sky, a ring on every kick. The panel shows the code below
the `# ---` line (the generic part; this piece's settings are filled in at the top by choose()).

Band pieces (scene in cover_video.BAND) are processed hard enough that nobody is recognisable: the picture is blurred
and cut to a few flat tones before any letter is chosen (BLUR, TONES); studio/facecheck.py checks the render.
"""
import json, os, subprocess, sys
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); STUDIO = os.path.dirname(HERE); REPO = os.path.dirname(STUDIO)
sys.path.insert(0, os.path.join(STUDIO, 'asciiviz')); sys.path.insert(0, STUDIO)
FONT = os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf')
FILE, TITLE, ARTIST, YEAR = 'picture.py', '', '', ''
WASH = 0                          # the band stays letters on black (faces: studio/facecheck.py)
PALETTE = dict(accent=(150, 110, 255), hud=(178, 184, 200))
ART_REL = 'art-library'

# scene -> where its picture is, how it moves, and where the eye goes (focus x, y in 0..1 of the picture; zoom >= 1)
PIECES = {
    'great_wave': dict(src='coverart', flow='water', focus=(.45, .45), zoom=1.05),
    'wheat_cypresses': dict(src='coverart', flow='sky', focus=(.5, .45)),
    'water_lilies': dict(src='coverart', flow='water', focus=(.5, .5)),
    'irises': dict(src='coverart', flow='wind', focus=(.5, .5)),
    'water_pitcher': dict(src='coverart', flow='still', focus=(.5, .4), zoom=1.1),
    'starry_night': dict(src='coverart', flow='sky', focus=(.5, .45)),
    'scream': dict(src='coverart', flow='sky', focus=(.5, .63), zoom=1.75),
    'blue_marble': dict(src='coverart', flow='spin', focus=(.5, .5), fit=True),
    'fuji_red': dict(src='art', key='cleveland:111654', flow='sky', focus=(.5, .5), title='Fine Wind, Clear Morning (Red Fuji)'),
    'awa': dict(src='art', key='cleveland:111650', flow='water', focus=(.5, .5), title='The Whirlpools of Awa'),
    'ryogoku': dict(src='art', key='cleveland:120225', flow='sky', focus=(.5, .35), title='Fireworks at Ryōgoku'),
    # 2026-12-27: for `sorted_` only (unsort.py): six of its first six passed 1,200, and eight paintings last three days
    'grande_jatte': dict(src='art', key='aic:27992', flow='sky', focus=(0.5, 0.5), title='A Sunday on La Grande Jatte'),
    'bedroom': dict(src='art', key='aic:28560', flow='sky', focus=(0.5, 0.5), title='The Bedroom'),
    'van_gogh': dict(src='art', key='nga:106382', flow='sky', focus=(0.5, 0.42), title='Self-Portrait'),
    'parliament': dict(src='art', key='nga:46523', flow='sky', focus=(0.55, 0.45), title='The Houses of Parliament, Sunset'),
    'haystacks': dict(src='art', key='aic:81545', flow='sky', focus=(0.45, 0.5), title='Stacks of Wheat (Sunset, Snow Effect)'),
    'monet_garden': dict(src='art', key='nga:52189', flow='sky', focus=(0.5, 0.5), title="The Artist's Garden at Vétheuil"),
    'sudden_shower': dict(src='art', key='cleveland:103244', flow='sky', focus=(0.5, 0.55), title='Sudden Shower over Shin-Ōhashi Bridge'),
    'tiger': dict(src='art', key='cleveland:126769', flow='sky', focus=(0.5, 0.6), title='Fight Between a Tiger and a Buffalo'),
    'twilight': dict(src='art', key='cleveland:141639', flow='sky', focus=(0.5, 0.5), title='Twilight in the Wilderness'),
    'poppies': dict(src='art', key='aic:4783', flow='sky', focus=(0.5, 0.5), title='Poppy Field (Giverny)'),
    # 2026-12-27 (later): at three a day eighteen paintings come round in six days; these make it more than a week
    'two_sisters': dict(src='art', key='aic:14655', flow='sky', focus=(0.5, 0.4), title='Two Sisters (On the Terrace)'),
    'mousme': dict(src='art', key='nga:46626', flow='sky', focus=(0.5, 0.2), title='La Mousmé'),
    'farmhouse': dict(src='art', key='nga:52178', flow='sky', focus=(0.5, 0.45), title='Farmhouse in Provence'),
    'apples': dict(src='art', key='aic:111436', flow='sky', focus=(0.5, 0.5), title='The Basket of Apples'),
    'watering_can': dict(src='art', key='nga:46681', flow='sky', focus=(0.5, 0.2), title='A Girl with a Watering Can'),
    'argenteuil': dict(src='art', key='nga:61374', flow='sky', focus=(0.5, 0.5), title='The Bridge at Argenteuil'),
    'education': dict(src='coverart', flow='wind', focus=(.5, .5), band=True, fit=True),     # the whole square cover, black either side
    'paris': dict(src='mv', key='montage', flow='wind', focus=(.5, .5), band=True),
}
BAND_BLUR, BAND_TONES = (5.0, 9.0), (5, 3)      # by strength 0 / 1: blur (px at the working size) and flat tones


def _art_entry(key):
    idx = json.load(open(os.path.join(STUDIO, 'art', 'index.json')))
    return next((e for e in idx['works'] if e['key'] == key), None)


def _art_path(e):
    cache = os.path.join(STUDIO, 'art', 'cache'); p = os.path.join(cache, e['asset'])
    if not os.path.exists(p):
        import urllib.request
        os.makedirs(cache, exist_ok=True)
        url = 'https://github.com/%s/releases/download/%s/%s' % (os.environ.get('GITHUB_REPOSITORY', 'nickdotname/ugc-factory'), ART_REL, e['asset'])
        urllib.request.urlretrieve(url, p + '.part'); os.replace(p + '.part', p)
    return p


def available(scene, slug, t0, t1):
    """Whether this piece can be drawn here: its picture is in a library, and a band clip covers the stretch."""
    if scene == 'dance':
        import dance; return dance.available(slug, t0, t1)
    cfg = PIECES.get(scene)
    if not cfg: return False
    if cfg['src'] == 'coverart':
        import coverart; return coverart.entry(cfg.get('key', scene)) is not None
    if cfg['src'] == 'art': return _art_entry(cfg['key']) is not None
    if cfg['src'] == 'mv':
        import mv_lib; return mv_lib.cover(slug, (t0, t1)) >= 1.0
    return False


SRC = None; META = {}
def choose(scene, slug, strength=0):
    """Fill in this piece's settings (the names the code below reads)."""
    global SRC, FILE, TITLE, ARTIST, YEAR, FLOW, FOCUS, ZOOM, BLUR, TONES, META, FIT
    cfg = PIECES[scene]; META = {}; FIT = cfg.get('fit', False)
    FLOW, FOCUS, ZOOM = cfg['flow'], cfg['focus'], cfg.get('zoom', 1.0)
    BLUR, TONES = (BAND_BLUR[strength], BAND_TONES[strength]) if cfg.get('band') and strength >= 0 else (0.0, 0)
    FILE = scene + '.py'
    if cfg['src'] == 'coverart':
        import coverart; e = coverart.entry(cfg.get('key', scene)); SRC = ('still', coverart.path(e['key']))
        TITLE, ARTIST, YEAR = e['title'], e['artist'], e['year']; META = dict(source=e.get('source'), licence=e.get('licence'), page=e.get('page'))
    elif cfg['src'] == 'art':
        e = _art_entry(cfg['key']); SRC = ('still', _art_path(e))
        TITLE, ARTIST, YEAR = cfg.get('title', e['title']), e['artist'], str(e.get('date') or e.get('year') or '')
        META = dict(source=e.get('museum'), licence=e.get('licence'), page=e.get('page'))
    else:
        import mv_lib
        c = next(x for x in mv_lib.index()['clips'] if x['id'] == cfg['key'])
        SRC = ('clip', mv_lib.fetch(c), c); TITLE, ARTIST, YEAR = 'EDUCATION', 'Close Quarters', '2026'
        META = dict(source='Close Quarters (own video)', licence='Own work (Close Quarters)', page=c.get('source'))


def meta():
    out = dict(META)
    if SRC and SRC[0] == 'clip': out['footage'] = [SRC[2]['id']]
    return out


def _clip_frames(path, clip, t0, n, size):
    """The clip's frames from song time t0 on (n of them, 30 fps), upright and landscape, as one array."""
    v0 = t0 - clip['offset']; turn = 'transpose=2,' if clip.get('rotate') else ''
    vf = turn + 'scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,fps=30' % (size[0], size[1], size[0], size[1])
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', '%.3f' % v0, '-i', path, '-t', '%.3f' % (n / 30 + .3), '-vf', vf,
                          '-an', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    k = len(raw) // (size[0] * size[1] * 3)
    fr = np.frombuffer(raw, np.uint8)[:k * size[0] * size[1] * 3].reshape(k, size[1], size[0], 3)
    if not len(fr): fr = np.zeros((1, size[1], size[0], 3), np.uint8)
    return fr[np.minimum(np.arange(n), len(fr) - 1)]


def load(s):
    """The picture, cropped to the art's shape around FOCUS, a little larger than the view (a clip: all its frames)."""
    w, h = s.C * 10, s.R * 16
    if SRC[0] == 'clip':
        return _clip_frames(SRC[1], SRC[2], s.t0, s.n, (int(w * 1.15), int(h * 1.15)))
    img = cv2.cvtColor(cv2.imread(SRC[1]), cv2.COLOR_BGR2RGB)
    if FIT:                                          # the whole picture, padded with black to the art's shape
        H0, W0 = img.shape[:2]; tw = int(H0 * w / h)
        if tw > W0: img = cv2.copyMakeBorder(img, 0, 0, (tw - W0) // 2, tw - W0 - (tw - W0) // 2, cv2.BORDER_CONSTANT)
    H0, W0 = img.shape[:2]; a = w / h
    cw, ch = (W0, W0 / a) if W0 / H0 < a else (H0 * a, H0)
    cw, ch = cw / ZOOM, ch / ZOOM
    x0 = np.clip(FOCUS[0] * W0 - cw / 2, 0, W0 - cw); y0 = np.clip(FOCUS[1] * H0 - ch / 2, 0, H0 - ch)
    crop = img[int(y0):int(y0 + ch), int(x0):int(x0 + cw)]
    return cv2.resize(crop, (int(w * 1.15), int(h * 1.15)), interpolation=cv2.INTER_AREA)[None]


# ---
# a picture set in letters, kept moving by code
import numpy as np, cv2
from ink import blank, slope


def setup(s):
    global S, pics, fx, fy
    S = s
    pics = load(s)                # the picture (a clip: every frame)
    h, w = s.R * 16, s.C * 10
    fy, fx = np.mgrid[0:h, 0:w].astype(np.float32)


def flow(t, kick):
    # how far every point of the picture is pushed this frame
    h, w = fx.shape
    dx = np.zeros_like(fx)
    dy = np.zeros_like(fy)
    if FLOW in ('water', 'sky', 'wind'):      # waves travel across
        dx += 5 * np.sin(fy / 23 + 2.1 * t)
        dy += 3 * np.sin(fx / 31 - 1.7 * t)
    if FLOW == 'spin':            # turn slowly about the middle
        a = .04 * np.sin(.5 * t)
        dx += -a * (fy - h / 2)
        dy += a * (fx - w / 2)
    r = np.hypot(fx - w / 2, fy - h / 2) + 1  # a ring on every kick
    push = 9 * kick * np.sin(r / 16 - 9 * t)
    dx += push * (fx - w / 2) / r
    dy += push * (fy - h / 2) / r
    return dx, dy


def draw(i):
    t = i / S.fps
    kick = S.pulse[i]
    pic = pics[min(i, len(pics) - 1)]
    h, w = fx.shape
    u = i / max(1, S.n - 1)                   # a slow push and drift
    ox = (pic.shape[1] - w) * (.5 + .4 * np.sin(1.3 + 2 * u))
    oy = (pic.shape[0] - h) * (.5 - .4 * np.cos(2 * u))
    dx, dy = flow(t, kick)
    mx = (fx + ox + dx).astype(np.float32)
    my = (fy + oy + dy).astype(np.float32)
    view = cv2.remap(pic, mx, my, cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REFLECT)
    if BLUR:                      # band pieces: shapes, not faces
        view = cv2.GaussianBlur(view, (0, 0), BLUR)
        step = 256 // TONES
        view = (view // step) * step + step // 2
    grey = view.astype(np.float32).mean(-1) / 255
    lo, hi = np.percentile(grey, (8, 99.5))
    grey = np.clip((grey - lo) / (hi - lo + 1e-6), 0, 1)
    L = cv2.resize(grey, (S.C, S.R), interpolation=cv2.INTER_AREA)
    gy, gx = np.gradient(cv2.GaussianBlur(L, (0, 0), .8))
    level = np.digitize(L, [.18, .38, .6, .8])  # five flat tones
    ch, col = blank(S.R, S.C)
    ch[:] = np.array(list(' .*=#'))[level]
    mid = (level == 2) | (np.hypot(gx, gy) > .12)
    along = slope(np.arctan2(gy, gx) + np.pi / 2)  # along the edges
    ch[mid & (level > 0)] = along[mid & (level > 0)]
    rgb = cv2.resize(view, (S.C, S.R), interpolation=cv2.INTER_AREA)
    rgb = rgb.astype(np.float32)
    vivid = rgb / (rgb.max(-1, keepdims=True) + 1) * 255
    col[:] = vivid * (.45 + .55 * L[..., None]) * (1 + .15 * kick)
    return ch, np.clip(col, 0, 255)
