"""The song credit on screen (the `credit` knob): so a viewer can search or Shazam the song.

    import credit as _credit
    _credit.attach(Video, 'tinycode')          # one line at the bottom of a renderer whose Video is Video(song_dir, seed, t0, t1)

or, for a renderer without a Video class (psy):

    cr = _credit.Credit('psy', seed, n_frames, song_dir)
    if cr.small(i): <draw the style's own small credit>
    frame = cr(frame, i)                       # draws the end card (and, for a style with no credit of its own, the small line)

Why: every network post goes out as the account's own "original audio" (the API cannot attach Instagram's licensed
track, docs/brain/songs.md), so Meta counts 0 plays and a viewer has no tappable song. What is left is the screen: most
picture styles already carry a small grey '♪ song — close quarters' line (24-36 px, often 60-70% grey), readable if you
look for it but not something people notice. This adds a bigger, plainly legible end card at the payoff, and lets the
numbers decide between the four ways of showing the credit:

    persistent   the style's own small line all the way through (what every video had until 2026-12-07: the control)
    end          no small line; a card fades in for the last END_S seconds: '♪ Song Title' / 'Close Quarters'
    both         the small line, which gives way to the card for the last END_S seconds
    none         nothing on screen (the caption and first comment still name the song)
    tag          (TAGGED styles, 2026-12-22, Dylan: send the winners' viewers to the band) '♪ Song · @close__quarters', bigger, up from
                 the song's second bar to the end; the whole video where it loops without a fade

The card is a credit, never an ask (no "listen now", no "link in bio"), in the song's real title case so it can be
typed into a search box, set inside Instagram's safe area (x 60-930, y 250-1500), on a dark translucent plate so it
reads over any picture. It fades out over the last 9 frames, so a video that loops (its last frames fading into frame 0)
still loops without a seam.

The knob is picked on its own dice (the renderer's other knobs come out as before), recorded like any knob, scored by
studio/learn.py as `knob:credit`, and chosen by nightly.py's Thompson sampling from then on. Forcing one:
CQ_KNOBS='{"credit":"end"}'. The five text pages (static cards, "no extra") have no credit and no knob.

How the small line is switched: a renderer that keeps its credit in `self.credit` (almost all of them) draws whatever
that string holds each frame, so attach() sets it to '' for the frames where it should not show. A style whose renderer
draws no credit of its own (OWN_NONE) gets the small line from here instead.
"""
import json, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS = 30
W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
MODES = ['persistent', 'end', 'both', 'none']
ODDS = [2, 2, 2, 1]                 # 'none' is the floor we expect to lose: tried, but less
END_S = 2.4                         # how long the end card is up (at most 40% of a short loop)
FADE_IN = 9                         # frames
FADE_OUT = 9                        # frames: the loop fade of the renderers is 9 frames too
TEXT_STYLES = ('notes', 'notes_her', 'notes_him', 'notes_date', 'notes_college')   # never: static cards, "no extra bs"
OWN_NONE = ('nyc',)                 # renderers that draw no credit of their own: the small line comes from here

# Where the card goes, per style (2026-12-07, from an end frame of every wired style). Rule: the card takes the place of
# the style's own small credit (which is hidden while the card is up, in `end` and `both`), as one bold line
# '♪ Title · Close Quarters' (line=True) centred on that credit's y (cy) and aligned like it (x: a left edge, else
# centred), so it never lands on the style's own HUD, counters or labels, which were laid out around that credit line.
# stopit keeps the two-line card in the empty road (its credit sits at y 1536, below the safe area).
# Styles whose bottom rows cannot take a card get none (CARDLESS): the knob offers them only `persistent | none`, or,
# when their credit is drawn inline and cannot be hidden, no knob at all.
LOOK = {
    'tinycode': dict(face='mono', line=True, size=26, top=1464, x=40),   # under its status line (y 1433-1456), where its credit was
    'alife':    dict(face='mono', line=True, size=28, cy=1476, x=40),    # its HUD lines end ~y 1440
    'cinema':   dict(face='mono', line=True, size=24, cy=1504, x=40),    # under '$ play film.mp4' (y 1462)
    'glitch':   dict(line=True, size=28, cy=1462, x=96),
    'earth':    dict(face='mono', line=True, size=28, cy=1455, x='c495'),  # its credit's own spot in the stats column
    'physics':  dict(line=True, size=26, cy=1490),                      # under 'escaped' (1360) / 'after N bounces' (1430-1468): its credit's low spot
    'fluid':    dict(line=True, size=30, cy=1466),
    'illusion': dict(line=True, size=30, cy=1474),                      # the wheel's '214 turns a minute' ends ~y 1440
    'satisfy':  dict(line=True, size=30, cy=1476),
    'sandart':  dict(line=True, size=30, cy=1476),                      # under chladni's note line (y 1418)
    'soapfilm': dict(line=True, size=30, cy=1476),
    'oddone':   dict(line=True, size=30, cy=452),                       # 2026-12-23: the default sat on row 9 of its grid; this is the tag's row, over the grid
    'cane':     dict(line=True, size=30, cy=1476),
    'hollow':   dict(line=True, size=30, cy=1476),
    'reveal':   dict(line=True, size=30, cy=1470),
    'hue':      dict(line=True, size=28, cy=1480),
    'stare':    dict(line=True, size=28, cy=1482),
    'measure':  dict(line=True, size=28, cy=1470),
    'defrag':   dict(line=True, size=30, cy=1484),                      # 2026-12-21: the two-line card covered the finished drive, the payoff
    'brick':    dict(line=True, size=30, cy=1516),                      # and the title behind the wall
    'harmo':    dict(line=True, size=30, cy=1476),                      # and the finished drawing
    'ebru':     dict(line=True, size=28, cy=1512),                      # under its 'drops N' counter (y 1452)
    'depth':    dict(line=True, size=28, cy=1650),                      # these three keep their credit's place, low (backlog)
    'turing':   dict(line=True, size=28, cy=1476),                      # 2026-12-22: up from 1650, under Instagram's caption
    'angle':    dict(line=True, size=28, cy=1590),
    'rocket':   dict(line=True, size=30, cy=1473),
    'retro':    dict(line=True, size=30, cy=1480, x='c465'),
    'toon':     dict(line=True, size=30, cy=1476),
    'zoom':     dict(line=True, size=30, cy=1476),
    'vintage':  dict(line=True, size=30, cy=1476),
    'lowpoly':  dict(line=True, size=30, cy=1476),                      # town's payoff pill is at y 1270
    'nyc':      dict(line=True, size=30, cy=1470),
    'psy':      dict(line=True, size=30, cy=1450),
    'ascii':    dict(face='mono', line=True, size=28, top=256),         # pixel worlds and letter scenes: the sky / the label's row
    'stopit':   dict(line=False, y=1430),                                # the two-line card, in the empty road
}
TAGGED = {'satisfy': dict(size=40, cy=1476), 'oddone': dict(size=34, cy=452, whole=True),
          # 2026-12-22: each in the place and the type its own credit already has, only bigger, and naming the band's page
          'illusion': dict(size=38), 'hue': dict(size=34), 'stare': dict(size=36), 'track': dict(size=34), 'duel': dict(size=34), 'tinycode': dict(size=30)}      # the pages with the audience
HANDLE = '@close__quarters'
CARDLESS = ('type', 'math', 'race', 'tests8', 'oddscene', 'playtest')   # inline credit and a full page of type: no card, no knob
DEFAULT = dict(face='head', line=True, size=30, cy=1470)
FACES = {'head': ('Montserrat-ExtraBold.ttf', 44, 'Figtree.ttf', 30), 'mono': ('DejaVuSansMono-Bold.ttf', 40, 'DejaVuSansMono-Bold.ttf', 28)}
_FONTS = {}


def _font(name, size):
    key = (name, size)
    if key not in _FONTS:
        p = os.path.join(REPO, 'fonts', name)
        if not os.path.exists(p): p = '/usr/share/fonts/truetype/dejavu/' + (name if name.startswith('DejaVu') else 'DejaVuSans-Bold.ttf')
        f = ImageFont.truetype(p, size)
        if name == 'Figtree.ttf':
            try: f.set_variation_by_axes([600])
            except Exception: pass
        _FONTS[key] = f
    return _FONTS[key]


def menu(style):
    """The credit options a style offers, or [] for the text pages. Four of the 20 biggest posts (12-10 to 12-27) never named the
    band and six did only in the last 2.4 s, past the median watch; `none` was no better watched on any of these pages taken together."""
    if style in TAGGED: return ['persistent', 'both', 'tag']      # 2026-12-27: named from the first second. `none` and `end` are gone from the pages with the audience
    return [] if style in TEXT_STYLES else list(MODES)


def handle(seed, line):
    """For a renderer that draws its own credit inline ('♪ Song — Close Quarters') all the way through: in half of the videos
    (knob `credit`: persistent | tag, on its own dice) the band is named by its page, '♪ Song — @close__quarters'."""
    import knobs as K
    r = random.Random((int(seed) * 2246822519 + 1013) & 0xffffffff)
    return line.replace('Close Quarters', HANDLE) if K.pick('credit', ['persistent', 'tag'], r) == 'tag' else line


def song_of(song_dir):
    """(title, artist) from the song's song.json, in their own case."""
    try:
        with open(os.path.join(song_dir, 'song.json')) as fh: s = json.load(fh)
    except (OSError, ValueError, TypeError):
        s = {}
    slug = os.path.basename(os.path.normpath(str(song_dir or '')))
    return s.get('title') or slug.replace('-', ' ').title(), s.get('artist') or 'Close Quarters'


class Credit:
    """One video's credit. mode is 'persistent' for a style with no knob (and then nothing is recorded or drawn)."""

    def __init__(self, style, seed, n, song_dir, own=None, switch=True, card=True, look=None):
        self.style, self.n = style, max(1, int(n)); self.songcard = os.environ.get('CQ_SONGCARD') == 'on'
        self.title, self.artist = song_of(song_dir)
        self.own = (style not in OWN_NONE) if own is None else own
        opts = menu(style)
        if style in CARDLESS or not card: opts = [o for o in opts if o in ('persistent', 'none')]
        if not switch: opts = [o for o in opts if o in ('persistent', 'both')]   # a credit drawn inline cannot be taken away
        if opts == ['persistent']: opts = []                                  # nothing to choose: no knob
        if not opts:
            self.mode = 'persistent'; self.active = False; return
        import knobs as K
        r = random.Random((int(seed) * 2246822519 + 1013) & 0xffffffff)      # own dice: the other knobs come out as before
        self.mode = K.pick('credit', opts, r, weights=[4 if o == 'tag' else ODDS[MODES.index(o)] for o in opts])      # half of a tagged page's videos: the other half is what it is compared to
        self.active = True
        self.look = {**DEFAULT, **LOOK.get(style, {}), **(look or {})}
        span = min(int(round(END_S * FPS)), int(0.4 * self.n))
        self.start = self.n - span
        self._card = None
        if self.mode == 'tag': self.look = {**self.look, **TAGGED[style], 'line': True}; self.artist = HANDLE; self.start = 0 if self.look.get('whole') else min(int(4 * FPS), self.n // 4)

    # -- when -----------------------------------------------------------------------------------------------------
    def card_on(self, i):
        if self.songcard and self.mode != 'tag': return False             # the song card is this video's end card (studio/songcard.py)
        return self.active and self.mode in ('end', 'both', 'tag') and i >= self.start

    def small(self, i):
        """Should the style's own small credit be drawn on frame i?"""
        if not self.active: return True
        if self.mode == 'none' or self.mode == 'end': return False
        if self.mode == 'tag': return i < self.start + FADE_IN // 2
        if self.mode == 'both' and not self.songcard and i >= self.start + FADE_IN // 2: return False   # the card takes its place once it is half in
        return True

    def alpha(self, i):
        if not self.card_on(i): return 0.0
        if self.mode == 'tag' and self.look.get('whole'): return 1.0
        a = min(1.0, (i - self.start + 1) / FADE_IN)
        a = min(a, (self.n - i) / (FADE_OUT + 1))                         # gone by the last frame: a loop meets frame 0 clean
        return max(0.0, min(1.0, a))

    # -- drawing --------------------------------------------------------------------------------------------------
    def card(self):
        """The end card as an RGBA image and the top-left it goes at."""
        if self._card is not None: return self._card
        if self.look.get('line'): return self._line_card()
        big_n, big_s, sub_n, sub_s = FACES[self.look['face']]
        title, sub = self.title, self.artist
        maxw = 800                                                        # inside x 60-930 with the plate's padding
        note = lambda size: _font('DejaVuSans-Bold.ttf', size)          # the display faces have no ♪: it is set in DejaVu
        width = lambda size: note(size).getlength('\u266a ') + _font(big_n, size).getlength(title)
        while big_s > 30 and width(big_s) > maxw: big_s -= 2
        fb, fs, fn = _font(big_n, big_s), _font(sub_n, sub_s), note(big_s)
        tw = max(width(big_s), fs.getlength(sub)); pad_x, pad_y, gap = 32, 18, 8
        bh = big_s + gap + sub_s + 2 * pad_y + 6; bw = int(tw + 2 * pad_x)
        im = Image.new('RGBA', (bw, int(bh)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=min(28, int(bh / 3)), fill=(10, 10, 14, 178))
        x = (bw - width(big_s)) / 2; y = pad_y + big_s / 2 + 2
        d.text((x, y), '\u266a ', font=fn, fill=(255, 255, 255, 255), anchor='lm'); x += fn.getlength('\u266a ')
        d.text((x, y), title, font=fb, fill=(255, 255, 255, 255), anchor='lm')
        d.text((bw / 2, pad_y + big_s + gap + sub_s / 2 + 2), sub, font=fs, fill=(214, 214, 222, 255), anchor='mm')
        cx = min(max(W / 2, 60 + bw / 2), 930 - bw / 2)                   # centred, kept left of the right-hand buttons
        self._card = (im, (int(cx - bw / 2), int(self.look['y'] - bh / 2)))
        return self._card

    def _line_card(self):
        """The one-line card, '♪ Title · Close Quarters', at the style's own credit spot (LOOK)."""
        big_n = FACES[self.look['face']][0]; size = int(self.look.get('size', 30)); pad_x, pad_y = 18, 5
        text = self.title + '  \u00b7  ' + self.artist; note = lambda sz: _font('DejaVuSans-Bold.ttf', sz)
        x = self.look.get('x', 'c540'); cx = float(x[1:]) if isinstance(x, str) else None
        room = 2 * min(cx - 60, 930 - cx) if cx is not None else 930 - x
        while size > 20 and note(size).getlength('\u266a ') + _font(big_n, size).getlength(text) + 2 * pad_x > room: size -= 2
        f = _font(big_n, size); n = note(size); tw = n.getlength('\u266a ') + f.getlength(text)
        bw, bh = int(tw + 2 * pad_x), int(size + 2 * pad_y + 4)
        im = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, bw - 1, bh - 1), radius=bh // 2, fill=(10, 10, 14, 190))
        tx = pad_x; ty = bh / 2
        d.text((tx, ty), '\u266a ', font=n, fill=(255, 255, 255, 255), anchor='lm'); tx += n.getlength('\u266a ')
        d.text((tx, ty), text, font=f, fill=(255, 255, 255, 255), anchor='lm')
        x0 = int(cx - bw / 2) if cx is not None else int(x)
        y0 = int(self.look['top']) if 'top' in self.look else int(round(self.look['cy'] - bh / 2))
        self._card = (im, (x0, y0))
        return self._card

    def line(self, frame):
        """The small line, for a style with none of its own: '♪ song — close quarters', like the others."""
        f = _font('DejaVuSansMono-Bold.ttf', 30)
        im = Image.fromarray(frame); d = ImageDraw.Draw(im)
        d.text((W / 2, 1470), '♪ %s — %s' % (self.title.lower(), self.artist.lower()), font=f, fill=(240, 240, 244),
               anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
        return np.asarray(im)

    def __call__(self, frame, i):
        if not self.active or not isinstance(frame, np.ndarray) or frame.ndim != 3: return frame
        if not self.own and self.small(i): frame = self.line(np.ascontiguousarray(frame[..., :3]).astype(np.uint8))
        a = self.alpha(i)
        if a <= 0: return frame
        im, (x0, y0) = self.card()
        h, w = frame.shape[:2]
        if (h, w) != (H, W):                                              # a renderer at another size: scale the spot
            s = w / W; im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS); x0, y0 = int(x0 * s), int(y0 * s)
        lay = np.asarray(im, np.float32); ch, cw = lay.shape[:2]
        y0 = max(0, min(h - ch, y0)); x0 = max(0, min(w - cw, x0))
        m = lay[..., 3:] / 255.0 * a
        out = np.array(frame[..., :3], dtype=np.uint8, copy=True)
        reg = out[y0:y0 + ch, x0:x0 + cw].astype(np.float32)
        out[y0:y0 + ch, x0:x0 + cw] = np.clip(reg * (1 - m) + lay[..., :3] * m + 0.5, 0, 255).astype(np.uint8)
        return out


def wrap(fn, attr='credit'):
    """Video.frame = credit.wrap(Video.frame): the style's own credit switched per frame, the card drawn over."""
    def g(self, i, *a, **k):
        cr = getattr(self, 'song_credit', None)
        if cr is None or not cr.active: return fn(self, i, *a, **k)
        keep = getattr(self, '_credit_text', None)
        if keep is not None: setattr(self, attr, keep if cr.small(int(i)) else '')
        img = fn(self, i, *a, **k)
        return cr(img, int(i))
    return g


def attach(Video, style, seed_arg=1, method='frame', attr='credit', song_arg=0, look=None):
    """One line at the bottom of a renderer whose Video is Video(song_dir, seed, t0, t1) and has frame(self, i):

        credit.attach(Video, 'fluid')

    After __init__ the video gets self.song_credit (the knob is picked then, on its own dice), and every frame the style's
    own credit (self.credit, or `attr`) is shown or not and the end card drawn over the finished frame. A Video whose
    arguments are in another order says where the song dir and the seed are (song_arg, seed_arg); `look(video)` can move
    the card for that video, or return None when that video has no room for one (ascii's code layout)."""
    init = Video.__init__

    def __init__(self, *a, **k):
        init(self, *a, **k)
        seed = k.get('seed', a[seed_arg] if len(a) > seed_arg else 0)
        song_dir = k.get('song_dir', a[song_arg] if len(a) > song_arg else '')
        text = getattr(self, attr, None)
        switch = isinstance(text, str) and bool(text)                    # the renderer draws self.credit: it can be switched off
        self._credit_text = text if switch else None
        own = switch or style not in OWN_NONE                             # an inline credit (type) stays; OWN_NONE gets ours
        lk = look(self) if callable(look) else (look or {})                # a Video can say where its card goes, or (None) that it has no room
        self.song_credit = Credit(style, seed, getattr(self, 'n', 0) or 1, song_dir, own=own, switch=switch or not own,
                                  card=lk is not None, look=lk)
    Video.__init__ = __init__
    setattr(Video, method, wrap(getattr(Video, method), attr))
    return Video
