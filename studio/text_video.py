#!/usr/bin/env python3
"""The notes account (@moth.ate.my.notes): one thought on a soft colour gradient, the way people post text on Instagram.

    python studio/text_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]        (CQ_WINDOW="t0,t1")

The nightly job's renderer for the "notes" style and, through the voice wrappers (text_her_video.py and the others), for
the other text pages. Since 2026-12-01 every card is a STILL (Dylan: "we just want the normal this style for all of
these text based accounts, no animations, no extra bs"): a full-frame soft gradient, the whole thought set big and
centred on it from the first frame to the last, the song under it. Nothing moves: no typing, no beat reveal, no drift
or breathing of the gradient, no zoom, shake, grain animation or loop fade, and nothing else is on the card (no song
label, handle, timestamp or app chrome). The paper and notes-app looks and the Remotion engine are gone.

A block from studio/notes/<bank> is set lower case as it was written, in one face, white with a soft shadow or near
black with none, inside x 90-990 and y 250-1500. When the line has a setup and a payoff (beats(): the rows before the
block's first blank line, or the first line of a several-line block, or what is before a "/", or a long one-liner's
last clause) both are on screen from frame 0; when the block was written with a pause (a blank line, a second line
or a "/"), the payoff sits under the setup after a small gap, else the line is set as one block. A card with a payoff
runs 9 s at most, one without 7 s (the lengths the two-beat cards had).

Knobs: line (which thought), look (the page's gradients), ink (white / black), face (round / tall / strong). `kind`
(song / friend / self / list / two-beat) is read off the line, not chosen, and recorded so the learner can see the kinds
of writing. The .json beside the video carries plan.caption, the card's own text (its first beat when the block was
written with a pause), which src/cli.py puts first in the post's caption. A line is not used twice: lines already in
campaigns/notes_app/recipes.json are left out until all have been (nightly.py also chooses the line, off everything
posted and everything rendered tonight).
"""
import json, os, random, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K

W, H, FPS = 1080, 1920, 30
MAX_SEC = {'one': 7.0, 'two': 9.0, 'roster': 11.0}      # a text post is read in a few seconds: short, so a re-read is a second loop
SAFE_X = (90, 990)                      # the text's column: centred, clear of the frame's edges
SAFE_Y = (250, 1500)                    # and its band: clear of Instagram's header and its caption and buttons
BANK = os.path.join(HERE, 'notes', 'lines.txt'); RECIPES = os.path.join(REPO, 'campaigns', 'notes_app', 'recipes.json')
PREFIX = 'n'            # line ids: n001, n002, ... (each voice's bank has its own letter)
HANDLE = 'moth.ate.my.notes'            # the page (kept for the wrappers; never drawn)
# Which looks, inks and faces a page uses, with weights. The voice wrappers (text_her_video.py, ...) set their own
# before running; no look is shared between two pages (docs/brain/reviews/2026-11-26/notes.md §9.6), and every page
# has at least four gradients.
LOOK_W = {'violet': 1}
INK_W = {'white': 1}
FACE_W = {'plain': 1}
FACES = {'round': ('Figtree.ttf', 800, 96, 1.18), 'tall': ('BarlowCondensed-Medium.ttf', None, 122, 1.10),
         'plain': ('Figtree.ttf', 800, 84, 1.2), 'strong': ('Montserrat-ExtraBold.ttf', None, 104, 1.16)}   # file, weight, size, line pitch
BLOCK_SQUEEZE, BLOCK_PITCH = 0.675, 0.95       # the block setting: how narrow the face is drawn, and the row pitch in font sizes (1.31 ascenders)
GAP = 0.55                              # the space between setup and payoff, in rows
# Gradients as a few soft blobs of colour: (x, y, colour), x and y in 0..1 of the frame. Drawn once per card.
LOOKS = {
    # moth.ate.my.notes
    'dusk': [(0.0, -0.05, (48, 132, 250)), (0.9, 0.25, (112, 70, 245)), (0.15, 0.6, (128, 60, 240)), (1.0, 0.8, (214, 44, 220)), (0.4, 1.1, (190, 60, 235))],
    'orchid': [(0.5, -0.1, (196, 110, 248)), (1.0, 0.15, (150, 44, 232)), (0.0, 0.42, (240, 142, 244)), (0.85, 0.75, (232, 54, 190)), (0.25, 1.1, (232, 50, 140))],
    'peach': [(0.5, -0.1, (246, 120, 150)), (0.0, 0.3, (250, 150, 120)), (1.05, 0.45, (244, 104, 128)), (0.3, 0.8, (252, 182, 96)), (0.9, 1.1, (250, 206, 110))],
    'berry': [(0.2, -0.1, (120, 40, 200)), (1.0, 0.2, (200, 40, 170)), (0.0, 0.6, (226, 60, 120)), (0.9, 0.8, (240, 96, 80)), (0.4, 1.1, (246, 150, 70))],
    # crying.in.trader.joes: the light rainbow wash (yellow top left, teal top right, orange through red, violet bottom right)
    'rainbow': [(0.0, -0.05, (240, 222, 80)), (1.05, 0.0, (70, 160, 210)), (0.55, 0.12, (150, 200, 110)), (0.1, 0.5, (240, 150, 50)),
                (0.95, 0.55, (180, 120, 170)), (0.2, 0.95, (232, 60, 70)), (0.95, 1.05, (160, 70, 200))],
    'citrus': [(0.3, -0.1, (232, 64, 72)), (0.0, 0.35, (236, 110, 52)), (1.05, 0.55, (246, 214, 92)), (0.45, 0.7, (238, 140, 56)), (0.2, 1.1, (232, 96, 48))],
    'blush': [(0.5, -0.1, (250, 176, 206)), (0.0, 0.35, (236, 150, 220)), (1.05, 0.5, (250, 190, 170)), (0.3, 0.8, (214, 160, 240)), (0.9, 1.1, (246, 140, 180))],
    'sorbet': [(0.2, -0.1, (250, 110, 140)), (1.0, 0.2, (252, 150, 110)), (0.0, 0.6, (250, 196, 110)), (0.9, 0.8, (244, 120, 170)), (0.4, 1.1, (240, 90, 120))],
    # grip.tape.thoughts
    'meadow': [(0.6, -0.1, (80, 160, 230)), (1.05, 0.3, (110, 180, 240)), (0.0, 0.45, (70, 190, 170)), (0.8, 0.8, (90, 200, 110)), (0.2, 1.1, (200, 200, 60))],
    'lagoon': [(0.1, -0.1, (40, 200, 190)), (1.0, 0.2, (60, 120, 240)), (0.0, 0.55, (70, 210, 160)), (0.9, 0.8, (90, 90, 235)), (0.3, 1.1, (40, 150, 220))],
    'reef': [(0.5, -0.1, (30, 170, 210)), (0.0, 0.3, (40, 120, 220)), (1.05, 0.5, (30, 200, 180)), (0.2, 0.85, (60, 90, 210)), (0.9, 1.1, (40, 180, 230))],
    'cobalt': [(0.2, -0.1, (40, 90, 230)), (1.0, 0.25, (90, 70, 230)), (0.0, 0.6, (50, 140, 240)), (0.9, 0.85, (130, 70, 220)), (0.4, 1.1, (60, 110, 235))],
    # situationship.notes
    'sunset': [(0.5, -0.1, (176, 30, 62)), (0.0, 0.3, (232, 62, 52)), (1.05, 0.5, (246, 206, 80)), (0.4, 0.62, (238, 122, 40)), (0.0, 1.0, (214, 60, 48)), (0.9, 1.05, (232, 110, 40))],
    'flamingo': [(0.5, -0.1, (240, 90, 130)), (0.0, 0.35, (248, 120, 110)), (1.05, 0.5, (236, 80, 150)), (0.3, 0.85, (250, 150, 120)), (0.9, 1.1, (230, 70, 110))],
    'ember': [(0.3, -0.1, (150, 30, 90)), (1.0, 0.2, (210, 40, 80)), (0.0, 0.55, (230, 70, 60)), (0.9, 0.8, (240, 120, 50)), (0.3, 1.1, (200, 50, 70))],
    'mauve': [(0.5, -0.1, (150, 90, 170)), (0.0, 0.35, (190, 100, 170)), (1.05, 0.5, (170, 80, 190)), (0.3, 0.85, (220, 120, 150)), (0.9, 1.1, (200, 110, 120))],
    # dining.hall.philosopher
    'mint': [(0.5, -0.1, (150, 230, 220)), (0.0, 0.35, (120, 220, 210)), (1.05, 0.5, (170, 236, 200)), (0.3, 0.85, (130, 210, 230)), (0.9, 1.1, (160, 230, 190))],
    'sky': [(0.5, -0.1, (120, 190, 250)), (0.0, 0.35, (150, 170, 250)), (1.05, 0.5, (110, 210, 240)), (0.3, 0.85, (170, 160, 240)), (0.9, 1.1, (130, 200, 250))],
    'tangerine': [(0.3, -0.1, (250, 150, 60)), (1.0, 0.2, (250, 190, 80)), (0.0, 0.6, (246, 120, 60)), (0.9, 0.8, (250, 170, 70)), (0.4, 1.1, (240, 100, 70))],
    'lilac': [(0.5, -0.1, (190, 160, 250)), (0.0, 0.35, (170, 140, 240)), (1.05, 0.5, (220, 160, 240)), (0.3, 0.85, (200, 150, 250)), (0.9, 1.1, (240, 170, 220))],
    # 2026-12-24: ONE gradient per page, every post, so a page is known by its colour (@mrn1che); as bright as Instagram's own create mode
    'violet': [(0, 0, (140, 80, 255)), (1, 0, (215, 60, 240)), (0.4, 0.5, (110, 60, 255)), (1, 0.6, (200, 0, 240)), (0, 1, (0, 130, 255)), (1, 1, (150, 0, 220))],
    'spectrum': [(0, 0, (250, 215, 0)), (1, 0, (40, 200, 150)), (0, 0.45, (255, 120, 0)), (0.6, 0.6, (255, 60, 60)), (0, 1, (255, 0, 90)), (1, 1, (130, 70, 220))],
    'fuchsia': [(0, 0, (255, 20, 110)), (1, 0.1, (255, 60, 170)), (0.5, 0.55, (255, 60, 190)), (0, 1, (255, 120, 225)), (1, 1, (170, 0, 255))],
    'lawn': [(0, 0, (160, 190, 0)), (1, 0, (0, 215, 110)), (0.4, 0.45, (0, 205, 110)), (1, 0.6, (60, 180, 255)), (0, 1, (40, 200, 190)), (1, 1, (60, 170, 255))],
    'sunup': [(0, 0, (255, 25, 95)), (0.6, 0, (255, 60, 50)), (0, 0.55, (255, 95, 20)), (1, 0.45, (255, 205, 60)), (0.3, 1, (255, 120, 0)), (1, 1, (255, 160, 30))],
}
VIVID = {'violet', 'spectrum', 'fuchsia', 'lawn', 'sunup'}     # blended tighter than the older looks
BLACK_OK = {'spectrum', 'fuchsia', 'lawn', 'sunup', 'peach', 'sunset', 'lagoon', 'rainbow', 'citrus', 'meadow', 'blush', 'sorbet', 'reef', 'flamingo', 'mint', 'sky', 'tangerine', 'lilac'}   # black text only where the gradient is light enough to carry it
SHADOW = 0.30                           # how dark the soft halo under white text is
KINDS = ('song', 'friend', 'self', 'list', 'two-beat')
SONG_RE = re.compile(r"\b(songs?|playlists?|album|music|speakers?|headphones|earbuds|aux|volume|lyrics?|chorus|the sound|this sound|on repeat|sing(s|ing)?|tracks?|melody|concert|setlist|loop)\b")
FRIEND_RE = re.compile(r"\b(he|she|they|him|her|them|his|hers|their|bestie|ex|boyfriend|girlfriend|bro|the boys|the girls|friends?|roommate|crush|situationship|talking stage|homie|mutuals|my (man|girl|guy)|the (gc|group chat))\b")
CLAUSE = ('. ', '? ', '! ', ': ', ', ')
JOIN = (' and ', ' but ', ' so ', ' like ', ' because ', ' then ')     # where an unpunctuated one-liner turns


def bank():
    """[(id, text)] in file order; ids are n001, n002, ... so they stay put as long as new lines go at the end."""
    blocks = open(BANK, encoding='utf-8').read().split('\n---\n')[1:]
    return [('%s%03d' % (PREFIX, k + 1), b.strip('\n')) for k, b in enumerate(blocks) if b.strip()]


def captions():
    """{line id: what the post's caption opens with} (studio/notes/captions.json)."""
    try: return json.load(open(os.path.join(HERE, 'notes', 'captions.json'), encoding='utf-8'))
    except (OSError, ValueError): return {}


def unused(lines):
    try: seen = [(e.get('knobs') or {}).get('line') for e in json.load(open(RECIPES)).get('nightly', [])]
    except Exception: seen = []
    seen = [s for s in seen if s]; ids = [i for i, _ in lines]
    left = [i for i in ids if i not in seen]
    if left: return left
    last = {i: k for k, i in enumerate(seen)}                 # all used: start again from the ones used longest ago
    return sorted(ids, key=lambda i: last.get(i, -1))[:max(1, len(ids) // 2)]


class Hang(str):
    """A wrapped row of a role list's item, drawn past the width of the item's number (`lead`)."""
    lead = ''


def hang(text, lead):
    h = Hang(text); h.lead = lead; return h


def roster(text):
    """(header, items) of a role list: a header, a blank line, then three or more rows ("1. the one with the car"),
    else None. 2026-12-21: single thoughts were flat on every page (100-216 views whatever the line), so the banks
    carry lists where everyone in the chat is one of the rows: the thing a friend answers with a number. Set flush left."""
    if '\n\n' not in text.strip('\n'): return None
    a, b = text.strip('\n').split('\n\n', 1)
    items = [x for x in b.split('\n')]
    return (a, items) if '\n' not in a and len(items) >= 3 and all(x.strip() for x in items) else None


def kind_of(text):
    """What sort of writing a block is: a list, a line about the sound (song), a card written with a pause (two-beat),
    a line about someone else (friend), or about oneself (self). Read off the line, so the learner can compare kinds."""
    rows = [r for r in text.split('\n') if r.strip()]
    if sum(bool(re.match(r'\s*(-|\d+[.)])\s', r)) for r in rows) >= 2 or roster(text): return 'list'
    low = text.lower()
    if SONG_RE.search(low): return 'song'
    if '\n\n' in text.strip(): return 'two-beat'
    if FRIEND_RE.search(low): return 'friend'
    return 'self'


def beats(text):
    """(setup, payoff, gap): the card's two beats, or (text, None, False) when there is no place to split. The setup is
    everything before the block's first blank line (gap: a blank row stays between them), else the first line of a
    several-line block, else what is before a "/" in a one-liner, else (8+ words) everything before the last clause
    (the last ". " / ", " / ": " ...; with no punctuation at all, before the last "and" / "but" / "so" / "like")."""
    text = text.strip('\n')
    if '\n\n' in text:
        a, b = text.split('\n\n', 1); return a.rstrip(), b.strip('\n'), True
    if '\n' in text:
        a, b = text.split('\n', 1); return a, b, False
    if ' / ' in text:
        a, b = text.split(' / ', 1); return a.strip(), b.strip(), False
    if len(text.split()) >= 8:
        cut = max(text.rfind(p) for p in CLAUSE)
        if cut > 0:
            a, b = text[:cut + 1].strip(), text[cut + 2:].strip()
            if len(a.split()) >= 3 and len(b.split()) >= 2: return a, b, False
        else:
            cut = max(text.rfind(p) for p in JOIN)
            a, b = text[:cut].strip(), text[cut + 1:].strip()
            if cut > 0 and len(a.split()) >= 4 and len(b.split()) >= 3: return a, b, False
    return text, None, False


def caption_of(text):
    """What the post's caption opens with: the card's first beat when the block was written with a pause, a "/" or
    several lines (the payoff stays on the video), else the whole card on one line."""
    head, tail, gap = beats(text)
    if tail is not None and ('\n' in text.strip('\n') or ' / ' in text): return ' '.join(head.replace(' / ', ' ').split())
    return ' '.join(text.replace(' / ', ' ').split())


FILLER = set("""a an the and but or so if then than that this these those to of in on at by for with from into over under up down out off as is are was
were be been am do does did has have had i i'm i've i'll i'd me my mine you your you're we our they them their he she him her his it it's its not no
just like really very still even also too only when while because about how what who why where which will would could should can can't don't
didn't won't isn't one two get got going go gonna some any every all more most much many now here there again""".split())


def heavy(words, start=0):
    """Which word carries the thought: the longest word that is not a filler, looked for in the payoff (from `start`)
    when it has one, and never the very first word of the line when anything else will do (a poster needs a line above
    its big word). Ties go to the later word: a joke lands at its end."""
    plain = [w.strip('.,!?;:"()').lower() for w in words]
    for lo in (max(start, 1), 1, 0):
        pool = [k for k in range(lo, len(words)) if len(plain[k]) >= 4 and plain[k] not in FILLER and plain[k].isalpha()]
        if pool: return max(pool, key=lambda k: (len(plain[k]), k))
    return max(range(len(words)), key=lambda k: (len(plain[k]), k))


def wrap(text, font, width):
    """The card's rows: the block's own line breaks kept, long lines broken at spaces to fit the width. '' is a gap."""
    rows = []
    for line in text.replace(' / ', '\n').split('\n'):
        if not line.strip(): rows.append(''); continue
        cur = ''
        for word in line.split(' '):
            trial = (cur + ' ' + word).strip()
            if cur and font.getlength(trial) > width: rows.append(cur); cur = word
            else: cur = trial
        rows.append(cur)
    for k in range(len(rows) - 1):                             # a row does not end on "i" or "a": it starts the next one
        if rows[k].count(' ') >= 2 and rows[k + 1] and rows[k].rsplit(' ', 1)[1] in ('i', 'a', 'my', 'the', 'and', 'to'):
            head, tail = rows[k].rsplit(' ', 1)
            if font.getlength(tail + ' ' + rows[k + 1]) <= width: rows[k], rows[k + 1] = head, tail + ' ' + rows[k + 1]
    # no widows: a last row of one short word takes a word from the row above
    for k in range(1, len(rows)):
        if rows[k] and rows[k - 1] and ' ' not in rows[k] and len(rows[k]) < 6 and rows[k - 1].count(' ') >= 2:
            head, tail = rows[k - 1].rsplit(' ', 1); rows[k - 1], rows[k] = head, tail + ' ' + rows[k]
    return rows


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0 = t0
        r = random.Random(seed * 9973 + 5)
        lines = bank(); text = dict(lines); ids = unused(lines)
        want = K.FORCED.get('kind')                            # nightly may ask for a kind of writing; the line itself wins
        if want and 'line' not in K.FORCED: ids = [i for i in ids if kind_of(text[i]) == want] or ids
        self.line = K.pick('line', ids, r)
        self.text = text.get(self.line) or lines[0][1]
        self.kind = kind_of(self.text); K.MENU['kind'] = list(KINDS); K.CHOSEN['kind'] = self.kind   # recorded, not chosen
        looks = sorted(LOOK_W); self.look = K.pick('look', looks, r, weights=[LOOK_W[k] for k in looks])
        inks = sorted(INK_W); self.ink = K.pick('ink', inks, r, weights=[INK_W[k] for k in inks])
        if self.ink == 'black' and self.look not in BLACK_OK: self.ink = 'white'; K.CHOSEN['ink'] = 'white'
        faces = sorted(FACE_W); self.face = K.pick('face', faces, r, weights=[FACE_W[k] for k in faces])
        self.head, self.tail, self.gap = beats(self.text)
        # 'poster' (2026-12-10, after a reference Dylan sent: a small line, one huge word, a spaced line): the same thought
        # set with one word carrying the frame. Its own dice, so the other knobs come out as they did; 'card' is the old setting.
        # OFF (weight 0) until Dylan says so: on 2026-12-01 he asked for these pages to stay the plain card ("no extra bs").
        # 'block' (2026-12-16, after a picture Dylan sent: "let's experiment w this font style for the notes accounts"): the
        # thought as one block of narrow grotesque, every row pulled out to both edges, a little soft, on a flat colour.
        # OFF (weight 0) until he has seen the samples.
        # 2026-12-17: 'block' (the brat look) ON, two of every three cards (Dylan: "I haven't seen any of the new brat style
        # font... I want to start seeing all the new stuff being posted"); 'lime' is the brat cover's own green.
        self.set = K.pick('set', ['card', 'poster', 'block'], random.Random(seed * 31 + 7), weights=[1, 0, 0])   # 2026-12-24 Dylan: every page like the plain cards he saw. Before: 2026-12-20 Dylan: brat is an experiment, not a replacement: 1 in 3 (2 in 3 since 12-17)
        # the duo (studio/duo.py, 2026-12-19): the network's two drawn characters as one small sticker under the thought,
        # the only picture on the card. Its own dice; four cards in five. Not on the poster setting (its words fill the band).
        self.duo = K.pick('duo', ['sticker', 'none'], random.Random(seed * 7919 + 19), weights=[0, 1])   # off (Dylan 2026-12-01: plain cards, no extras); CQ_KNOBS can still draw it
        self.roster = roster(self.text)
        if self.roster and self.set != 'card': self.set = K.CHOSEN['set'] = 'card'      # the other settings run the rows together
        if self.set == 'poster': K.drop('duo'); self.duo = 'none'
        if self.set == 'block': self.paper = K.pick('paper', ['white', 'black', 'tint', 'lime'], random.Random(seed * 37 + 3), weights=[3, 1, 1, 2])
        self.written = '\n' in self.text.strip('\n') or ' / ' in self.text   # a pause the writer put in: the payoff goes under a gap
        self.t1 = min(t1, t0 + MAX_SEC['roster' if self.roster else 'one' if self.tail is None else 'two'])
        self.n = int(round((self.t1 - t0) * FPS))
        self.caption = captions().get(self.line) or caption_of(self.text)      # a throwaway, not the card said again
        K.MENU['tone'] = ['own']; K.CHOSEN['tone'] = 'own'                     # nightly.yaml `require: [tone]` retires the stock made before 2026-12-24
        self.card = None

    def layout(self):
        """(font, rows, baselines, size): the setup's rows, then (when the block was written with a pause: a blank line,
        a second line or a "/") a small gap and the payoff's rows; a split beats() derived from a one-liner's clauses
        is set as one block. As big as fits the column and band, centred in the band."""
        file, weight, size, pitch = FACES[self.face]
        width = SAFE_X[1] - SAFE_X[0]
        def font(sz):
            f = ImageFont.truetype(os.path.join(REPO, 'fonts', file), sz)
            if weight: f.set_variation_by_axes([weight])
            return f
        def lay(sz):
            f = font(sz)
            if getattr(self, 'roster', None):                    # a role list: each row under the last, a wrapped row indented past its number
                rows = wrap(self.roster[0], f, width) + ['']
                for item in self.roster[1]:
                    m = re.match(r'(\d+\. |[^ :]+: )', item); lead = m.group(1) if m and m.group(1)[0].isdigit() else ''
                    got = wrap(item[len(lead):], f, width - f.getlength(lead)); rows += [lead + got[0]] + [hang(g, lead) for g in got[1:]]
                return f, rows
            if self.tail is None or not self.written: return f, wrap(self.text, f, width)
            return f, wrap(self.head, f, width) + [''] + wrap(self.tail, f, width)
        ros = bool(getattr(self, 'roster', None)); most = 15 if ros else 11
        def tall(rows, sz):                                      # each row's height; a role list's items stand a little apart
            return [sz * pitch * ((1 if row else GAP) + (0.2 if ros and not isinstance(row, Hang) and row and '' in rows[:k] else 0)) for k, row in enumerate(rows)]
        def height(sz, rows): return sum(tall(rows, sz))
        f, rows = lay(size)
        big = int(size * 1.2); fb, rb = lay(big)
        if len([x for x in rb if x]) <= 4: size, f, rows = big, fb, rb                 # a short thought is set larger
        while (len(rows) > most or height(size, rows) > SAFE_Y[1] - SAFE_Y[0] - size * 0.4) and size > 44:   # a long one: smaller, never off the band
            size -= 4; f, rows = lay(size)
        heights = tall(rows, size)
        top = (SAFE_Y[0] + SAFE_Y[1]) / 2 - sum(heights) / 2
        ys = [top + sum(heights[:k + 1]) - size * (pitch - 0.82) for k in range(len(rows))]          # baselines
        return f, rows, ys, size

    def ink_rgb(self):
        return (255, 255, 255) if self.ink == 'white' else (20, 18, 24)

    def gradient(self):
        """The look's blobs, blended soft and full-frame, computed small and blown up; a fixed fine dither (the same on
        every frame) keeps it from banding."""
        gw, gh = 90, 160
        yy, xx = np.mgrid[0:gh, 0:gw].astype(np.float32); u = xx / (gw - 1); v = yy / (gh - 1)
        num = np.zeros((gh, gw, 3), np.float32); den = np.zeros((gh, gw, 1), np.float32)
        for bx, by, c in LOOKS[self.look]:
            soft, power = (0.035, 1.5) if self.look in VIVID else (0.12, 2.0)
            w = 1.0 / (((u - bx) ** 2 + ((v - by) * 1.3) ** 2) + soft) ** power
            num += w[..., None] * np.array(c, np.float32); den += w[..., None]
        if self.look in VIVID: num, den = cv2.GaussianBlur(num / den, (0, 0), 6), 1.0
        g = cv2.resize(num / den, (W, H), interpolation=cv2.INTER_CUBIC)
        return g + np.random.default_rng(7).normal(0, 1.0, (H, W, 1)).astype(np.float32)

    def draw_card(self):
        """The one picture every frame of the video is."""
        if self.card is not None: return self.card
        if self.set == 'block': self.card = self.stick(self.block_card()); return self.card
        g = self.gradient()
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
        shadow = Image.new('L', (W, H), 0); ds = ImageDraw.Draw(shadow)
        x = sum(SAFE_X) / 2
        if self.set == 'poster':
            rows = self.poster(); y = (SAFE_Y[0] + SAFE_Y[1]) / 2 - sum(r[3] for r in rows) / 2
            for text, f, track, hgt in rows:
                wide = f.getlength(text) + track * max(0, len(text) - 1); cx = x - wide / 2
                for chunk in (text if track else [text]):                       # spaced capitals go down a letter at a time
                    d.text((cx, y + hgt / 2), chunk, font=f, fill=self.ink_rgb() + (255,), anchor='lm')
                    ds.text((cx, y + hgt / 2 + 4), chunk, font=f, fill=255, anchor='lm')
                    cx += f.getlength(chunk) + track
                y += hgt
        else:
            f, rows, ys, _ = self.layout()
            left = None
            if getattr(self, 'roster', None):                    # flush left, the block centred in the column
                wide = max(f.getlength(row) + f.getlength(getattr(row, 'lead', '')) for row in rows); left = x - wide / 2
            for row, y in zip(rows, ys):
                if row and left is not None:
                    ind = f.getlength(getattr(row, 'lead', ''))
                    d.text((left + ind, y), row, font=f, fill=self.ink_rgb() + (255,), anchor='ls')
                    ds.text((left + ind, y + 4), row, font=f, fill=255, anchor='ls')
                elif row:
                    d.text((x, y), row, font=f, fill=self.ink_rgb() + (255,), anchor='ms')
                    ds.text((x, y + 4), row, font=f, fill=255, anchor='ms')
        if self.ink == 'white':                                                     # a soft dark halo under white text
            sh = np.asarray(shadow.filter(ImageFilter.GaussianBlur(7))).astype(np.float32) / 255.0
            g = g * (1 - SHADOW * sh[..., None])
        lay = np.asarray(layer).astype(np.float32); a = lay[..., 3:4] / 255.0
        self.card = np.clip(g * (1 - a) + lay[..., :3] * a, 0, 255).astype(np.uint8)
        if self.set != 'poster': self.text_box = (x, ys[-1] + f.size * 0.3)
        self.card = self.stick(self.card)
        return self.card

    def stick(self, card):
        """The duo's sticker (studio/duo.py), small, a little turned: under the last row of a gradient card, at the block's
        lower right corner on a block card. Left off when there is no room for it inside the safe band."""
        if self.duo != 'sticker': return card
        import duo as _duo
        st = _duo.sticker(150).rotate(-7, resample=Image.BICUBIC, expand=True)
        if self.set == 'block': x0, y0, col, hgt, _ = self.block_box; cx, top = x0 + col - st.width * 0.62, y0 + hgt + 26
        else: cx, top = self.text_box[0], self.text_box[1] + 30
        if top + st.height > SAFE_Y[1] + 60: K.drop('duo'); self.duo = 'none'; return card
        im = Image.fromarray(card); im.paste(st, (int(cx - st.width / 2), int(top)), st)
        return np.asarray(im)

    def block_rows(self):
        """(font, size, rows): the thought, lower case as written, broken into rows of whole words at the largest size that
        fits the column and the band. Measured in the font's own widths; the block is narrowed afterwards (BLOCK_SQUEEZE),
        so the column is that much wider here."""
        words = self.text.replace(' / ', ' ').split(); wide = (SAFE_X[1] - SAFE_X[0]) / BLOCK_SQUEEZE; band = SAFE_Y[1] - SAFE_Y[0]
        best = None
        for size in range(330, 76, -6):
            f = ImageFont.truetype(os.path.join(REPO, 'fonts', 'LiberationSans-Regular.ttf'), size)
            if max(f.getlength(w) for w in words) > wide: continue
            rows, cur = [], []
            for w in words:
                if cur and f.getlength(' '.join(cur + [w])) > wide: rows.append(cur); cur = [w]
                else: cur.append(w)
            rows.append(cur)
            if len(rows) > 8 or (len(rows) - 1) * size * BLOCK_PITCH + size * 0.95 > band: continue
            lone = sum(1 for r in rows if len(r) == 1)                         # a row of one word cannot be pulled out to both edges
            score = size - 90 * lone - (60 if len(rows) == 1 and len(words) > 2 else 0)
            if best is None or score > best[0]: best = (score, f, size, rows)
        return best[1:]

    def block_card(self):
        """The block setting: narrow grotesque (Liberation Sans, metric-compatible with Arial, squeezed to BLOCK_SQUEEZE of
        its width), each row of two words or more justified to both edges of the column by the spaces between words,
        tight rows, softened by drawing it small and blowing it up, on one flat colour. Measured off the picture Dylan
        sent (900 px wide): a word is 1.6 ascender-heights wide where the plain face gives 2.38 (so 0.675), rows are 1.31
        ascender-heights apart, an edge goes from ink to paper over ~5 px at an ascender of 133 px, margins 3%."""
        f, size, rows = self.block_rows(); wide = int(round((SAFE_X[1] - SAFE_X[0]) / BLOCK_SQUEEZE))
        pitch = size * BLOCK_PITCH; asc = size * 0.725; hgt = int((len(rows) - 1) * pitch + size * 0.95) + 8
        im = Image.new('L', (wide, hgt), 0); d = ImageDraw.Draw(im)
        for k, row in enumerate(rows):
            base = 4 + asc + k * pitch; ws = [f.getlength(w) for w in row]
            gap = (wide - sum(ws)) / (len(row) - 1) if len(row) > 1 else 0
            x0 = 0.0
            for attempt in (0, 1):                                              # set the row, see where its ink really starts and ends, set it again so the ink meets both edges
                rowim = Image.new('L', (wide + 80, int(size * 1.3)), 0); dr = ImageDraw.Draw(rowim); x = x0 + 40
                for w, wl in zip(row, ws): dr.text((x, size), w, font=f, fill=255, anchor='ls'); x += wl + gap
                if attempt: break
                cols = np.where(np.asarray(rowim).max(0) > 60)[0]; left, right = cols[0] - 40, cols[-1] - 40
                x0 = -float(left)
                if len(row) > 1: gap += (left + (wide - 1 - right)) / (len(row) - 1)
            im.paste(rowim.crop((40, 0, 40 + wide, int(size * 1.3))), (0, int(round(base - size))), rowim.crop((40, 0, 40 + wide, int(size * 1.3))))
        col = SAFE_X[1] - SAFE_X[0]
        a = cv2.resize(np.asarray(im), (col, hgt), interpolation=cv2.INTER_AREA)                  # narrowed
        q = max(2.0, asc * BLOCK_SQUEEZE / 40.0)                                               # softened: small, then big again
        small = cv2.resize(a, (max(1, int(col / q)), max(1, int(hgt / q))), interpolation=cv2.INTER_AREA)
        a = cv2.resize(small, (col, hgt), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
        if self.paper == 'tint':
            cols = np.array([c for _, _, c in LOOKS[self.look]], np.float32); paper = cols.mean(0)
        elif self.paper == 'lime': paper = np.array((138, 206, 0), np.float32)            # brat green, black ink
        else: paper = np.array((250, 250, 248) if self.paper == 'white' else (14, 14, 16), np.float32)
        ink = np.array((12, 12, 14) if (paper.mean() > 120 or self.paper == 'lime') else (246, 246, 244), np.float32)
        card = np.empty((H, W, 3), np.float32); card[:] = paper
        y0 = int((SAFE_Y[0] + SAFE_Y[1]) / 2 - hgt / 2); x0 = SAFE_X[0]
        card[y0:y0 + hgt, x0:x0 + col] = paper * (1 - a[..., None]) + ink * a[..., None]
        self.block_box = (x0, y0, col, hgt, rows)
        return np.clip(card, 0, 255).astype(np.uint8)

    def poster(self):
        """The rows of the poster setting: [(text, font, tracking px, row height)]. The thought is cut at its heaviest word
        (heavy(): the longest word that is not a filler, in the payoff when there is one): what comes before it is set
        small in sentence case, the word itself in capitals as wide as the column, what comes after in small spaced
        capitals. Nothing is added, dropped or reordered: read top to bottom it is the line as written."""
        words = self.text.replace(' / ', ' ').split(); k = heavy(words, len((self.head or '').split()) if self.tail else 0)
        width = SAFE_X[1] - SAFE_X[0]; fd = os.path.join(REPO, 'fonts')
        def fig(sz, wt):
            f = ImageFont.truetype(os.path.join(fd, 'Figtree.ttf'), sz); f.set_variation_by_axes([wt]); return f
        key = words[k].strip('.,!?;:"()').upper() or words[k].upper(); size = 330
        while size > 96 and ImageFont.truetype(os.path.join(fd, 'Montserrat-ExtraBold.ttf'), size).getlength(key) > width: size -= 6
        big = ImageFont.truetype(os.path.join(fd, 'Montserrat-ExtraBold.ttf'), size)
        rows = []; small = 76 if k <= 9 else 60; f = fig(small, 600)
        for row in wrap(' '.join(words[:k]), f, width) if k else []: rows.append((row, f, 0, small * 1.22))
        rows.append((key, big, 0, size * 0.98 + 26))
        rest = ' '.join(words[k + 1:]).upper()
        if rest:
            caps = 56 if len(rest) <= 44 else 46; f = fig(caps, 500); track = int(caps * 0.26)
            line = ''; cut = []
            for w in rest.split():                                              # wrapped by hand: the tracking widens every letter
                if line and f.getlength(line + ' ' + w) + track * (len(line) + len(w) + 1) > width: cut.append(line); line = w
                else: line = (line + ' ' + w).strip()
            for row in cut + [line]: rows.append((row, f, track, caps * 1.5))
        return rows

    def frame(self, i):
        return self.draw_card()

    def plan(self):
        """What the recipe keeps besides the knobs: the caption the post opens with, and the kind of writing."""
        return dict(caption=self.caption, kind=self.kind)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for k, im in enumerate(ims): sheet.paste(im, (360 * k, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.plan(), 'frames', self.n); return
        tmp = out[:-4] + '.part.mp4'
        self.draw(tmp); self.mux(tmp, out)

    def draw(self, tmp):
        """The card as a still, held for the clip's length (every decoded frame is byte-identical). No VBV cap: it starved
        the first frame, and the frames after it sharpened it bit by bit; a still is ~0.8 Mbit/s anyway."""
        png = tmp[:-4] + '.png'; Image.fromarray(self.draw_card()).save(png)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-loop', '1', '-framerate', str(FPS), '-i', png, '-frames:v', str(self.n),
                            '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-tune', 'stillimage', '-crf', os.environ.get('CQ_CRF', '18'),
                            '-x264-params', 'ipratio=10:aq-mode=0:mbtree=0',   # a sharp first frame the rest only repeat: every frame decodes the same
                            '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp])
        os.remove(png)
        if r.returncode: sys.exit('encode failed')

    def mux(self, tmp, out):
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        json.dump(dict(K.record(), plan=self.plan()), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


def run():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW')
    t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 39.0)
    Video(song_dir, seed, t0, t1).render(out)


if __name__ == '__main__':
    run()
