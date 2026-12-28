"""Openers: what moves in the first second, so a thumb has a reason to stop (the `opener` knob).

    import opener
    op = opener.Opener('fluid', seed, obstacle='guitar')      # picks the `opener` knob on its own dice
    frame = op(frame, i)                                      # i = frame number; returns the frame untouched after 1.2 s

or, for a renderer whose Video sets `self.opener`, `Video.frame = opener.wrap(Video.frame)`.

Why: @tiny.code.loops' typing opener (2026-11-27, the program typed into an empty editor from frame 0, the picture up
by ~2 s since 11-28) took the account's skip rate from a median 75.5% (15 posts) to 67% (7 posts) and its views from a
median 145 to 222 (all 7 typed posts; 1,110 for the 5 since the 11-28 fix), with three posts at 1,110-2,094 views against a previous best of 242 (docs/brain/research/openers.md;
small sample). Instagram's `reels_skip_rate` is the share of views that leave within 3 seconds, and every account's
frame-0 audit (2026-12-02) found most styles hold still for that first second: a question over a picture that has not
started moving yet (races: the mazes sit at "0 cells checked" for 1.5 s; 8bit.tests, museum zoom, the 1,500-ring escape,
the satellites globe barely change). So every active picture style now tries two or three openers of its own against
'none' (the control), each picked 1:1:1 on its own dice, recorded as `knob:opener` and scored by studio/learn.py like
any other knob (nightly.py then leans toward winners by Thompson sampling, and retires losers).

Rules every opener keeps (tests/test_opener.py checks them):
  - motion from frame 1 (by frame 3 at the latest): something types, ticks, zooms or sweeps;
  - over by MAX_S (1.2 s): from then on the frame is returned untouched, and nothing is held back: the openers draw OVER
    the video, which runs underneath from frame 0, so the payoff is never later than it was;
  - frame 0 is still the video's own picture (dimmed or cropped a little at most), so it stays a usable cover;
  - every word true of the video (counts, sources, shapes come from the renderer's own ctx) and no asks: nothing like
    "watch till the end" / "wait for it" / "comment"; a countdown is a countdown;
  - text inside Instagram's safe area (x 60-930, y 250-1500).
The five text pages (notes, notes_her, notes_him, notes_date, notes_college) have no opener and never will: Dylan,
2026-12-01, "no animations, no extra bs". They are simply not in MENU, so no knob is asked for or recorded.

Kinds (the shared drawing; a style picks which of them it offers and with what words):
  typed     a terminal line typed in from frame 0 ("$ solve navier-stokes --shape guitar"), done by 0.6 s, fades by 1.2 s
  punch     the frame starts 1.15x on its centre and eases out to full size by 0.5 s (a camera settling on the shot)
  hit       a chromatic split + 6% scale bump on frame 0 that decays in 8 frames: a visual drum hit
  count     3-2-1 (0.33 s each) in a ring that sweeps round once a number (not where the format has its own countdown)
  ticker    a number counting up to the video's real count ("15,805 satellites") by 0.9 s
  rec       a camcorder REC dot and a running timecode, top left
  progress  "corrupting... NN%" with a bar to 100% by 0.9 s, the picture breaking up in 16 px blocks as it fills
  print     the picture printed top to bottom like a terminal, 55% shown on frame 0, whole by frame 10
  sweep     a soft diagonal light glint crossing the frame in 0.6 s
A renderer can also have a native opener the shared code does not draw (tinycode's `live` and `fast`): it asks for the knob the
same way (Opener(...).kind) and draws that kind itself; __call__ leaves kinds it does not know alone.

Not wired yet, because other work had those files open on 2026-12-02 (ideas in docs/brain/research/openers.md):
ascii (ascii_video.py), illusion / stare / hue, lowpoly / town. Plugging in is two lines: add the style to MENU (and
STYLE for words/positions), then `op = opener.Opener(style, seed, **ctx)` and `frame = op(frame, i)` in the renderer.
"""
import os, random
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

FPS = 30
MAX_S = 1.2                      # every opener is over by then (frames >= MAX_F come back untouched)
MAX_F = int(round(MAX_S * FPS))
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
TEXT_STYLES = ('notes', 'notes_her', 'notes_him', 'notes_date', 'notes_college')   # never: static gradient cards only

# Each style's openers ('none' is the control and always first). Two or three of its own, chosen for its format.
MENU = {
    'tinycode': ['none', 'live', 'fast'],         # native, all over a running picture since 2026-12-22 (`peek`, the picture shown and taken away, is gone): the program whole on frame 0; typed in over 1.5 s; over 0.6 s
    'physics':  ['none', 'typed', 'punch'],       # the run command for this scene typed in
    'fluid':    ['none', 'typed', 'punch'],       # "$ solve navier-stokes --shape guitar"
    'stopit':   ['none', 'count', 'punch'],       # 3-2-1 before the thing flies at the line
    'earth':    ['none', 'typed', 'ticker'],      # the data fetch typed in; the count ticking up to the real number
    'glitch':   ['none', 'progress', 'typed'],    # corrupting... 100%; "$ mosh <the footage's name>"
    'nyc':      ['none', 'rec', 'punch'],         # a REC dot and a running timecode; the camera settling
    'cinema':   ['none', 'print', 'typed'],       # the film printed down the terminal; "$ ascii --film metropolis_1929"
    'alife':    ['none', 'typed', 'punch'],       # "$ spawn 1,200,000 agents"
    'race':     ['none', 'typed', 'punch'],       # "$ race --solvers 3 --same-maze" (no 3-2-1: the race has its own before "go")
    'tests8':   ['none', 'hit', 'punch'],         # no 3-2-1: every test has its own countdown to the answer
    'toon':     ['none', 'hit', 'punch'],
    'zoom':     ['none', 'punch', 'sweep'],       # the painting settles; a gallery light glints across the varnish
    'artplay':  ['none', 'punch', 'sweep'],       # zoom.into.art's games: as zoom
    'dream':    ['none', 'sweep', 'punch'],       # nostalgia.hub.vhs dream: a light passes over the place; the picture settles
    'reveal':   ['none', 'typed', 'punch'],       # "$ draw --fourier --circles 3" (never the country: that is the payoff)
    'psy':      ['none', 'hit', 'sweep'],
    'type':     ['none', 'hit', 'punch'],
    'rocket':   ['none', 'punch', 'hit'],
    'satisfy':  ['none', 'punch', 'sweep'],       # digital.petri.dish dishes: the camera settling on the dish; a glint of the key light across it
    'sandart':  ['none', 'punch', 'sweep'],       # digital.petri.dish coloured sand (2026-12-16 experiment): as satisfy
    'soapfilm': ['none', 'punch', 'sweep'],       # digital.petri.dish soap film (2026-12-16 experiment): as satisfy
    'cover':    ['none', 'print', 'typed'],       # ascii cover art: the art printed down like a terminal; "$ python great_wave.py"
    'cover_ascii': ['none', 'print', 'typed'],    # the same on ascii.terminal.dreams (cover_ascii_video.py)
    'cover_band': ['none', 'print', 'typed'],     # the same on close__quarters (cover_band_video.py draws it as style 'cover')
}

# Words and places per style. y: the top of the opener's panel (count/ticker: its centre), in 1080x1920 pixels,
# put where that style has room in its first second (from the 2026-12-02 frame audit). Text templates are filled from
# the renderer's ctx; a key the renderer did not pass falls back to the default in DEFAULTS.
STYLE = {
    'physics': dict(y=440, typed={'escape': '$ python escape.py --rings {rings}', 'rings': '$ python rings.py --hits from_song',
                                  'circle': '$ python bounce.py --rule {rule}', '': '$ python bounce.py --hits from_song'}),
    'fluid':   dict(y=1090, typed={'': '$ solve navier-stokes --shape {obstacle}', 'pour': '$ pour --paint --into {obstacle}'}),
    'stopit':  dict(y=1040),
    'earth':   dict(y=440, typed={'flights': '$ curl api.adsb.lol --tracked', 'quakes': '$ curl earthquake.usgs.gov --m2.5',
                                  'satellites': '$ curl celestrak.org --active', 'iss': '$ sgp4 --norad 25544',
                                  'fires': '$ curl firms.modaps.eosdis.nasa.gov --24h', 'aurora': '$ curl services.swpc.noaa.gov --ovation',
                                  'fireballs': '$ curl ssd-api.jpl.nasa.gov/fireball.api', 'storms': '$ curl ncei.noaa.gov --ibtracs',
                                  'daylight': '$ python sunrise.py --every-latitude',
                                  '': '$ curl celestrak.org --active'},
                     ticker='{count} {what}'),
    'glitch':  dict(y=1240, typed='$ mosh {name}'),
    'nyc':     dict(y=420),
    'cinema':  dict(y=1250, typed='$ ascii --film {film}'),
    'cover':   dict(y=1120, typed='$ python {file}'),
    'cover_ascii': dict(y=1120, typed='$ python {file}'),
    'cover_band': dict(y=1120, typed='$ python {file}'),
    'alife':   dict(y=980, typed='$ spawn {agents} agents --smell --turn'),
    'race':    dict(y=1000, typed={'sorts': '$ race --sorts --bars {bars} --same-numbers', 'paths': '$ race --solvers 3 --same-maze',
                                   '': '$ race --same-start'}),
    'tests8':  dict(y=760),
    'reveal':  dict(y=1190, typed='$ draw --fourier --circles {circles}'),
}
DEFAULTS = dict(bars='48', rings='1500', rule='grow', obstacle='shape', name='clip.mp4', film='film.mp4', file='cover.py', agents='1,200,000',
                circles='3', count='', what='')

_FONTS = {}
def _font(name, size):
    key = (name, size)
    if key not in _FONTS:
        p = {'mono': os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf'), 'head': os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf')}[name]
        if not os.path.exists(p): p = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
        _FONTS[key] = ImageFont.truetype(p, size)
    return _FONTS[key]


def slug(s):
    """'Antares launch' -> 'antares_launch': a name as a file name, for a typed command."""
    import re
    return re.sub(r'[^a-z0-9]+', '_', str(s).lower()).strip('_') or 'clip'


def menu(style):
    """The opener options a style offers ('none' first), or [] for a style with no opener (the text pages)."""
    if style in TEXT_STYLES: return []
    return list(MENU.get(style, []))


def ease(u):
    u = min(1.0, max(0.0, u)); return 1 - (1 - u) ** 3


class _Fmt(dict):
    def __missing__(self, k): return DEFAULTS.get(k, '')


class Opener:
    """The opener of one video. kind is 'none' for a style without openers (and then no knob is recorded)."""

    def __init__(self, style, seed, fps=FPS, **ctx):
        self.style, self.fps, self.ctx = style, fps, {k: v for k, v in ctx.items() if v not in (None, '')}
        opts = menu(style)
        if not opts:
            self.kind = 'none'; return
        import knobs as K
        r = random.Random((int(seed) * 2654435761 + 977) & 0xffffffff)      # own dice: the renderer's other knobs come out as before
        self.kind = K.pick('opener', opts, r)
        self.cfg = STYLE.get(style, {})
        self.max_f = int(round(MAX_S * fps))
        self._cache = {}

    def __bool__(self): return self.kind != 'none'

    def text(self, what):
        t = self.cfg.get(what, '')
        if isinstance(t, dict): t = t.get(str(self.ctx.get('scene', '')), t.get(''))
        return str(t).format_map(_Fmt(self.ctx))

    def __call__(self, frame, i):
        if self.kind == 'none' or i >= self.max_f or not isinstance(frame, np.ndarray): return frame
        draw = getattr(self, '_' + self.kind, None)
        if draw is None: return frame                                       # a native kind: the renderer draws it
        out = draw(np.ascontiguousarray(frame), int(i))
        return out if out.dtype == np.uint8 else np.clip(out, 0, 255).astype(np.uint8)

    # -- the kinds ---------------------------------------------------------------------------------------------------
    def _fade(self, i, start=0.9):
        """1 until `start` s, then down to 0 at MAX_S."""
        t = i / self.fps
        return 1.0 if t < start else max(0.0, 1 - (t - start) / (MAX_S - start))

    def _blend(self, frame, lay, y0, alpha):
        """Alpha-blend an RGBA strip (PIL image) onto frame rows y0.. (clipped to the frame)."""
        a = np.asarray(lay, np.float32); h = a.shape[0]; H = frame.shape[0]
        y0 = int(max(0, min(H - h, y0)))
        m = a[..., 3:] / 255.0 * alpha
        reg = frame[y0:y0 + h, :a.shape[1]].astype(np.float32)
        frame = frame.copy(); frame[y0:y0 + h, :a.shape[1]] = (reg * (1 - m) + a[..., :3] * m).astype(np.uint8)
        return frame

    def _panel(self, W, txt, shown, cursor, size=38, check=False):
        full = '$ ' + txt if not txt.startswith('$') else txt
        while size > 28 and _font('mono', size).getlength(full) + size * 1.6 + 40 > 870: size -= 2   # long names: smaller type
        f = _font('mono', size)
        while len(full) > 12 and f.getlength(full) + size * 1.6 + 40 > 870: full = full[:-2] + '…'   # still too long: cut the end
        h = int(38 * 2.1)
        width = min(int(f.getlength(full) + size * 1.6 + 40), 930 - 60)
        lay = Image.new('RGBA', (W, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rounded_rectangle((60, 0, 60 + width, h - 1), int(size * 0.35), fill=(12, 14, 18, 215), outline=(80, 220, 120, 160), width=2)
        s = full[:shown]; x = 60 + size * 0.6; y = h / 2
        if s:
            d.text((x, y), s[:1], font=f, fill=(110, 235, 140, 255), anchor='lm')
            d.text((x + f.getlength(s[:1]), y), s[1:], font=f, fill=(236, 238, 244, 255), anchor='lm')
        if cursor:
            cx = x + f.getlength(s) + 4; d.rectangle((cx, y - size * 0.45, cx + size * 0.5, y + size * 0.45), fill=(236, 238, 244, 230))
        if check:
            d.text((60 + width - size * 0.5, y), '↵', font=f, fill=(110, 235, 140, 255), anchor='rm')
        return lay

    def _typed(self, frame, i):
        txt = self.text('typed') or '$ run'
        n = len(txt if txt.startswith('$') else '$ ' + txt)
        end = 0.6 * self.fps                                                 # typed by 0.6 s
        shown = min(n, 2 + int(n * i / end))                                 # "$ " is there on frame 0, a character or more every frame after
        key = ('typed', shown, (i // 4) % 2 == 0 or shown < n, shown >= n and i > end + 2)
        if key not in self._cache: self._cache[key] = self._panel(frame.shape[1], txt, shown, key[2], check=key[3])
        return self._blend(frame, self._cache[key], self.cfg.get('y', 1200), self._fade(i))

    def _punch(self, frame, i):
        u = ease(i / (0.5 * self.fps)); s = 1 + 0.15 * (1 - u)
        if s <= 1.0005: return frame
        H, W = frame.shape[:2]; h, w = H / s, W / s
        x0, y0 = (W - w) / 2, (H - h) / 2
        M = np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]])
        return cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    def _hit(self, frame, i):
        k = max(0.0, 1 - i / 8.0) ** 2
        if k <= 0: return frame
        H, W = frame.shape[:2]; px = int(round(18 * k)); s = 1 + 0.06 * k
        M = np.float32([[s, 0, (1 - s) * W / 2], [0, s, (1 - s) * H / 2]])
        f = cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if px:
            f = f.copy(); f[:, px:, 0] = f[:, :-px, 0].copy(); f[:, :-px, 2] = f[:, px:, 2].copy()
        lift = (255 - f.astype(np.float32)) * (0.18 * k)
        return f.astype(np.float32) + lift

    def _count(self, frame, i):
        per = self.fps / 3.0; n = 3 - int(i // per)
        if n < 1:                                                            # 1.0-1.2 s: the last ring fades out
            n, u = 1, 1.0
        else: u = (i % per) / per
        a = self._fade(i, start=1.0)
        H, W = frame.shape[:2]; cy = self.cfg.get('y', H // 2); R = 110; S = 2 * R + 40
        lay = Image.new('RGBA', (W, S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); cx = W // 2 - 75     # centred left of the right-hand 150 px
        d.ellipse((cx - R, 20, cx + R, 20 + 2 * R), fill=(10, 10, 14, 170))
        d.arc((cx - R, 20, cx + R, 20 + 2 * R), -90, -90 + 360 * max(0.02, u), fill=(255, 255, 255, 255), width=10)
        f = _font('head', int(150 * (1 + 0.25 * max(0, 1 - u * 4))))
        d.text((cx, 20 + R), str(n), font=f, fill=(255, 255, 255, 255), anchor='mm')
        return self._blend(frame, lay, cy - S // 2, a)

    def _ticker(self, frame, i):
        try: target = int(str(self.ctx.get('count', '')).replace(',', ''))
        except ValueError: return self._typed(frame, i)                      # nothing to count: the fetch line instead
        what = str(self.ctx.get('what', ''))
        v = int(round(target * ease(i / (0.9 * self.fps))))
        txt = '{:,} {}'.format(v, what).strip()
        H, W = frame.shape[:2]; f = _font('mono', 54); h = 110
        lay = Image.new('RGBA', (W, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        wdt = f.getlength('{:,} {}'.format(target, what).strip()) + 60
        x0 = max(60, (W - 150 - wdt) / 2)
        d.rounded_rectangle((x0, 0, x0 + wdt, h - 1), 18, fill=(12, 14, 18, 205))
        d.text((x0 + 30, h / 2), txt, font=f, fill=(255, 255, 255, 255), anchor='lm')
        return self._blend(frame, lay, self.cfg.get('y', 1200), self._fade(i, start=1.0))

    def _rec(self, frame, i):
        H, W = frame.shape[:2]; f = _font('mono', 40); y0 = self.cfg.get('y', 420)
        lay = Image.new('RGBA', (W, 80), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rounded_rectangle((60, 4, 470, 76), 14, fill=(0, 0, 0, 120))
        if (i // 8) % 2 == 0: d.ellipse((84, 24, 116, 56), fill=(235, 40, 40, 255))
        d.text((130, 40), 'REC  00:00:%02d:%02d' % (i // self.fps, i % self.fps), font=f, fill=(255, 255, 255, 255), anchor='lm')
        return self._blend(frame, lay, y0, self._fade(i, start=1.0))

    def _progress(self, frame, i):
        p = min(1.0, ease(i / (0.9 * self.fps)))
        H, W = frame.shape[:2]; f = frame
        if p < 1:                                                            # the picture breaks up as the bar fills
            rr = np.random.default_rng(1000 + i); B = 16; f = frame.copy()
            nb = int(220 * p * p)
            for _ in range(nb):
                y = int(rr.integers(0, H // B)) * B; x = int(rr.integers(0, W // B - 4)) * B; w = int(rr.integers(3, 24)) * B
                dx = int(rr.integers(-6, 7)) * B
                lo, hi = max(0, x + dx, dx), min(W, x + dx + w, W + dx)          # dest columns whose source (col - dx) is inside the frame
                if hi > lo: f[y:y + B, lo:hi] = frame[y:y + B, lo - dx:hi - dx]
        txt = 'corrupting... %3d%%' % int(round(100 * p))
        fnt = _font('mono', 40); h = 120
        lay = Image.new('RGBA', (W, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rounded_rectangle((60, 0, 900, h - 1), 14, fill=(8, 8, 10, 215))
        d.text((90, 36), txt, font=fnt, fill=(255, 255, 255, 255), anchor='lm')
        d.rectangle((90, 76, 870, 96), outline=(255, 255, 255, 200), width=2)
        d.rectangle((92, 78, 92 + int(776 * p), 94), fill=(255, 60, 90, 255))
        return self._blend(f, lay, self.cfg.get('y', 1240), self._fade(i, start=1.0))

    def _print(self, frame, i):
        H = frame.shape[0]; u = min(1.0, 0.55 + 0.45 * i / 10.0)
        if u >= 1: return frame
        cut = int(H * u); f = frame.astype(np.float32)
        f[cut:] *= 0.12
        f[max(0, cut - 6):cut] = np.minimum(255, f[max(0, cut - 6):cut] * 1.6 + 60)
        return f

    def _sweep(self, frame, i):
        u = i / (0.6 * self.fps)
        if u >= 1: return frame
        H, W = frame.shape[:2]
        key = ('sweepgrid', H, W)
        if key not in self._cache:
            y, x = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32); self._cache[key] = (x * 4 + y * 4 * 0.55) / (W + H * 0.55)
        g = self._cache[key]; c = -0.15 + 1.3 * u
        band = np.exp(-((g - c) / 0.06) ** 2) * 0.55
        band = cv2.resize(band, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
        f = frame.astype(np.float32)
        return 255 - (255 - f) * (1 - band)


def wrap(fn):
    """Video.frame = opener.wrap(Video.frame): the frame with the video's opener (self.opener) drawn over it."""
    def g(self, i, *a, **k):
        img = fn(self, i, *a, **k); op = getattr(self, 'opener', None)
        return op(img, i) if op else img
    return g


def attach(Video, style, ctx=None, seed_arg=1):
    """One line at the bottom of a renderer whose Video is Video(song_dir, seed, t0, t1) and has frame(self, i):

        opener.attach(Video, 'fluid', lambda v: dict(obstacle=v.kind))

    After __init__ the video gets self.opener (the knob is picked then, on its own dice, from ctx(self) for the words),
    and frame(i) draws it over the finished (polished) frame for the first 1.2 s."""
    init = Video.__init__

    def __init__(self, *a, **k):
        init(self, *a, **k)
        seed = k.get('seed', a[seed_arg] if len(a) > seed_arg else 0)
        try: c = ctx(self) if ctx else {}
        except Exception: c = {}
        self.opener = Opener(style, seed, **c)
    Video.__init__ = __init__
    Video.frame = wrap(Video.frame)
    return Video


def demo(src, style, kind, out, seconds=6.0, **ctx):
    """Draw an opener over an existing video (a posted one): python studio/opener.py demo IN.mp4 STYLE KIND OUT.mp4 [k=v ...]."""
    import subprocess, json
    os.environ['CQ_KNOBS'] = json.dumps({'opener': kind})
    import importlib, knobs; importlib.reload(knobs)
    op = Opener(style, 0, **ctx)
    cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS) or FPS
    W, H = int(cap.get(3)), int(cap.get(4)); op.fps = fps; op.max_f = int(round(MAX_S * fps))
    p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(fps), '-i', '-',
                          '-i', src, '-map', '0:v', '-map', '1:a?', '-t', str(seconds), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                          '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    i = 0
    while i < seconds * fps:
        ok, bgr = cap.read()
        if not ok: break
        p.stdin.write(op(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), i).tobytes()); i += 1
    p.stdin.close(); p.wait(); print('demo', out, op.kind)


if __name__ == '__main__':
    import sys
    if len(sys.argv) >= 6 and sys.argv[1] == 'demo':
        demo(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], **dict(a.split('=', 1) for a in sys.argv[6:]))
    else:
        for s in sorted(MENU): print('%-10s %s' % (s, ', '.join(MENU[s])))
