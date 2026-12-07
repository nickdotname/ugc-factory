#!/usr/bin/env python3
"""ascii.cinema.tty: public-domain films played back as type in a terminal, cut on the beat of one song.

    python studio/cinema_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c [--full]]     (CQ_WINDOW="t0,t1")

How the clips are chosen (this matters more than the look):
  - only the footage library (studio/footage.py), and only clips footage.blocked() lets through (title, query and
    key checked here as well, so a clip the block list now rules out never gets in even if it is still cached), less
    SKIP below: films that do not read as type (dark, mostly titles, landscapes) or that this account does not want
  - a reel is one kind of footage (2026-12-02: bright, one-big-subject sources, footage theme 'bright'): launch (NASA
    launches and engine test fires, colour), orbit (spacewalks, the Earth from orbit, rovers, landings), machine
    (Prelinger trains, cars, machines) or comedy (Keaton, Chaplin, Lloyd). Split (Dylan, 2026-12-02): only the machine
    reel takes the new path (readable() gate, U²-Netp subject mask, small coloured letters on the subject only, black
    elsewhere, crop on the subject); launch, orbit and comedy render exactly as main did (look, knobs, shot choice)
  - every clip is surveyed once at low size (cached beside it as .cinema.json): movement, contrast, how much of
    the picture is clear outline at letter size, where across the frame the movement is (the crop follows it),
    which frames are unusable (an intertitle, black, a fade), and the black bars baked into a copy
  - the opener is picked for its first half-second (movement x contrast x outline), so frame 0 is mid-action, never
    a card or black; films alternate, no clip twice, each cut uses its clip's liveliest clean stretch, and the last
    cut runs into the opening frame, so the video loops
  - cuts land on the beat grid, every bar (two beats at slow tempos), about 1.2-2.6 s apart

How it looks: each frame is cut into letter cells (12 or 14 px wide, bold mono). A cell's brightness picks a letter
by its measured ink ( . : - = + * o x O 0 # % @ ); where a clear outline crosses the cell (difference-of-Gaussians
edges, their direction from the structure tensor) it becomes a stroke along it ( | / - \\ ), so a figure keeps its
outline at phone size. Behind the letters, a dim wash of the same picture, so the image still reads at arm's
length; up close it is all type. On a cut the new shot "types in" (a few frames of scrambled letters settling).
The kick pushes in, the snare flashes the brightest letters white. Text: the play command with the film's title and
year (from the footage index: sourced) and the song credit, both under the picture, inside Instagram's safe area.
On the machine reel, bright sources get a true black page, full-strength local contrast, colour per letter at the source's own
hue whenever it has any, and big even areas (sky, steam) thinned out so the subject is not hidden behind a wall of @.
Knobs: reel (launch, machine, orbit, comedy), cell (12, 14), look (paper, phosphor, amber; colour films keep their own
colour under paper), crt (scanlines on/off), glyph (ink: the brightness ramp over a dim wash; shape: each letter by the
shape of the light in its cell, asciiviz/glyphs.py, on a black page: docs/brain/research/ascii.md).
"""
import json, os, random, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import footage
import used as _used
sys.path.append(os.path.join(HERE, 'asciiviz'))     # glyphs.py (the shape letters), after the studio's own modules

# What this account has already shown (studio/used.py, from nightly's CQ_USED): no stretch of a film goes out twice,
# in another look or under another song (Instagram's 2026 rule recommends only the first of near-identical videos;
# rocket.league.lit's repeats got 7-17 views against 136-381). Empty for a contact sheet made by hand.
USED = _used.load()
SKIP_EXIT = 3                                    # nightly's code for "no video from this stretch": nothing unseen fits
_FPS = {}


def src_fps(e):
    """The clip's own frame rate (offsets are its frames; the record is in seconds of the source film)."""
    k = e['asset']
    if k not in _FPS:
        cap = cv2.VideoCapture(os.path.join(footage.CACHE, k)); f = cap.get(cv2.CAP_PROP_FPS) or 0; cap.release()
        _FPS[k] = f if 1 <= f <= 120 else float(FPS)
    return _FPS[k]


def avoid(e):
    """The stretches of this clip the account has shown, in this clip's frames: [] for none, None for all of it."""
    k = e.get('key') or e['asset']
    if not _used.seen(USED, k): return []
    segs = (USED.get('segments') or {}).get(k)
    if not segs: return None
    f, st = src_fps(e), float(e.get('start') or 0)       # the record is in seconds of the source film; this clip starts `start` into it
    return [((a - st) * f, (b - st) * f) for a, b in segs]

W, H, FPS = 1080, 1920, 30
PIC_Y0, PIC_Y1 = 130, 1424                       # the picture (it may run under the top bar: it is not text); the text sits under it, above Instagram's bottom 420 px
TONE = (1.35, -0.04, 0.14)                       # contrast, offset, black point
EDGE = (0.35, 0.7, 90)                           # outline share of a cell, one-way-ness, strength percentile
INK = (0.3, 1.2)                                 # letter brightness floor and curve
INK_SHAPE = (0.3, 0.9)                          # ... in the shape mode: the letters carry the light (no wash), so brighter
WASH = 0.24                                      # the picture behind the letters
SHAPE_ENHANCE = (1.3, 1.2)                       # glyphs.py contrast steps; film texture (sand, foam, skin) needs gentle ones, (2.2, 1.6) crushed it to dots
SHAPE_TONE = 1.2                                 # the shape mode's contrast
SHAPE_BLACK = 0.08                               # the shape mode's black point: dim ground is empty page, so the figure stands out
WASH_SHAPE = 0.13                                # ... in the shape mode: nearly a black page, the letters carry the picture
# Clean sources (2026-12-02: NASA, Prelinger; everything but the silent prints): no grain to hide, so a true black page,
# full-strength local contrast (a bright flame or a white rocket keeps its texture instead of a wall of @) and no wash.
CLEAN = dict(clahe=1.0, black=0.2, cap=0.9, wash=0.12,
             sat=1.5, v0=0.6, ink=0.68, flat=0.4)
SUBJECT_FILL = 0.6                               # bright sources: the subject's box fills this much of the picture
MIN_CROP = 0.42                                  # ... but the crop is never under this share of the source's height (its grain)
MASK = (0.03, 0.7, 0.6)                          # a shot plays only if its salient object is 3-70% of the frame and >= 60% one piece
WIDE = 0.2                                       # a stretch whose detail is spread wider than this (std across, 0..1) is a wide shot: skipped
OUTSIDE = 0.0                                    # letter weight outside the subject (0: a black page)
SEG_EVERY = 3                                    # the subject mask is computed every this many frames (U²-Netp ~0.2 s at 320 px on CPU)
SUB = 4                                          # picture pixels per letter cell, each way, when a cell is analysed


def _font(*names):
    for n in names:
        for r in (os.path.join(REPO, 'fonts'), '/usr/share/fonts/truetype/dejavu', '/usr/share/fonts'):
            p = os.path.join(r, n)
            if os.path.exists(p): return p
            for d, _, fs in (os.walk(r) if os.path.isdir(r) else ()):
                if n in fs: return os.path.join(d, n)
    raise SystemExit('no font: %s' % (names,))


BOLD = _font('DejaVuSansMono-Bold.ttf', 'DejaVuSansMono.ttf')
MONO = _font('DejaVuSansMono.ttf', 'DejaVuSansMono-Bold.ttf')
FILL = " .:-=+*oxO0#%@"                          # sorted by measured ink below
FILL_CLEAN = " .:-=+*#%@"                        # bright sources: a short, clean ramp, so texture reads as tone, not as noise
STROKES = "|\\-/"
LOOKS = {'paper': [(70, 66, 58), (214, 206, 188), (255, 250, 236)],
         'phosphor': [(20, 70, 40), (90, 235, 140), (215, 255, 225)],
         'amber': [(80, 40, 0), (255, 170, 40), (255, 238, 196)],
         'duo': [(46, 40, 150), (255, 84, 104), (255, 240, 200)]}

# What each reel may use: (themes, a regex its title, query or key must match)
# 2026-12-02 (Dylan): the source moved from dark 1910s-20s prints (murky blobs in type, 26-132 views, 80%+ skip) to
# bright, high-contrast footage with one big subject: NASA launches and engines (colour), spacecraft and the Earth from
# orbit, and Prelinger's trains, jets, fireworks and steel mills (footage theme 'bright', docs/brain/footage.md). The
# best post ever was a colour rocket launch (213). Silent comedy stays only for shots that pass BRIGHT; dream is retired.
LAUNCH = r'launch|lift.?off|saturn v|rocket|engine test|rs-25|test.?fire|\bsls\b'
REELS = {
    'launch': (('bright', 'space'), LAUNCH),
    'orbit': (('bright', 'space'), r'spacewalk|\beva\b|space station|\biss\b|earth (from|views)|from orbit|rover|lunar|x-15|landing'),
    'machine': (('bright', 'archive'), r'locomotive|streamliner|train|railroad|jet|airliner|airplane|firework|neon|steel mill|foundry|'
                                       r'race car|racing|assembly line|wheels of progress'),
    'comedy': (('silent',), r'keaton|chaplin|lloyd|speedy|freshman|seven chances|sherlock|navigator|cameraman|steamboat|floorwalker|'
                            r'easy street|adventurer|immigrant|west of hot dog|2 a\.?m\.? in the subway|girl shy|safety last'),
}
# A clip plays only if it reads as type at phone size (survey(): median brightness, contrast, one big subject):
# the 1920s prints that failed this were the murky blobs. Silent films must clear a higher bar (their grain).
BRIGHT = dict(lum=0.25, con=0.17, subj=0.3)
BRIGHT_SILENT = dict(lum=0.3, con=0.2, subj=0.4)
# Not this account's: military films the 'jet' and 'locomotive' queries can find, and ads for a product.
NOT_OURS = re.compile(r'air force|military|missile|bomber|fighter|warplane|defen[cs]e|marine corps|soldier', re.I)
# Clips that do not read as type, or that this account does not want, whatever their query: a 1914 film with
# blackface scenes, a war epic, title-card travelogues, a dark night-street film, a mislabelled highway opening
# (crowds standing about), talking heads and explainers, a cable ship, an onboard rocket camera (a blur), and an
# office drama the 'Girl Shy' query found instead of Lloyd's film.
SKIP = re.compile(r'florida enchantment|four horsemen|rainbow trail|rien que les heures|iron mask|highway 101|'
                  r'we asked|expert|space weather|cable ship|space station live|replays|sounding rocket|girl who found herself|'
                  r'remembers|olympics on|aurora 7|final space shuttle|cartoon schematic|zinnias|ice minimum|icesat|moon phase|diviner|magnetosphere|'
                  r'bananas|eating habits|using the bank|dating|thanksgiving|spring fever|beef rings|ask me|'
                  # the 'bright' fetch of 2026-12-02, looked at frame by frame: people talking or dressing, not the machine
                  # (a NASA astronaut tour, spacesuit prep, a webcam interview, a 1950s marriage drama), eye diagrams, and the
                  # Medicus amateur reels of the 1939 World's Fair (a segregated-era sign in shot)
                  r'return to the pad|suiting up|spacewalk 101|all-woman|landsat-9 live|relaxed wife|once upon a honeymoon|'
                  r'how you see it|medicus|world trade center|our shrinking world|spacecraft mate', re.I)   # mate: hangar/cleanroom work, not a launch
# Single pieces of otherwise good films that are about people (a machinist's face, hands at a lathe, a control room,
# passengers on a platform): by asset, since the film's other pieces are the machine itself.
SKIP_ASSETS = {'7489cfccdde51470.mp4', '89ace6d3a37a741f.mp4', '1d3258e12e7d0aa0.mp4', '70d4d610c9a62113.mp4', '8d042f76bf1a82c7.mp4',
               '004bde2e9afc830c.mp4',
               # the 2018 RS-25 test seen from afar: a test stand in a cloud of steam, a field of letters at phone size
               'c2936a59afca0a73.mp4', '06e7ad26b3ebee50.mp4', '66976e542827f07c.mp4',
               '98be136689bb923e.mp4'}   # The Big Train's hands and control-room operator (Coney Island is out of the machine reel: a child with an ice cream)
# Shapes, not people: the opener score (motion x contrast x outline) loved these, and a viewer cannot name what they are.
# Never the opener, never inside the first bar (review 2026-11-26).
ABSTRACT = re.compile(r'ballet m[eé]canique|emak|rhythmus|lichtspiel', re.I)


def abstract(e):
    return ABSTRACT.search('%s %s %s' % (e.get('title', ''), e.get('query', ''), e.get('key', ''))) is not None


# Méliès' stage films: one fixed wide shot of painted flats, and in type a soft blob nobody can read. The three posts
# that opened on one were the account's floor (109, 40 and 11 views, 2026-11-24; the 11 was also the 40's footage shown
# again, which used.py now prevents); a figure (Nosferatu), a launch or a train opens instead, and the stage films may follow it.
STAGE = re.compile(r"m[eé]li[eè]s|haunted castle|impossible voyage|le monstre|trip to the moon", re.I)


def stage(e):
    return STAGE.search('%s %s %s' % (e.get('title', ''), e.get('query', ''), e.get('key', ''))) is not None


# Footage whose index title is a YouTube-style upload name ("Ultimate Saturn V Launch w Enhanced Sound"): the name the
# terminal plays and the title on screen, said plainly. (regex on the title, file name, on-screen title)
NAMED = [
    (r'saturn v', 'saturn_v_launch', 'Saturn V launch'),
    (r'artemis ii', 'artemis_ii_launch_2026', 'Artemis II launch, 2026'),
    (r'artemis i\b', 'artemis_i_launch_2022', 'Artemis I launch, 2022'),
    (r'gemini xii', 'gemini_xii_1966', 'Gemini XII, 1966'),
    (r'noaa-m.*titan|titan ii', 'titan_ii_launch_2002', 'Titan II launch, 2002'),
    (r'apollo 11', 'apollo_11_1969', 'Apollo 11, 1969'),
    (r'rs-25 engine test.*2018', 'rs_25_engine_test_2018', 'RS-25 engine test, 2018'),
    (r'rs-25 engine test.*2025', 'rs_25_engine_test_2025', 'RS-25 engine test, 2025'),
    (r'rs-25|moon rocket engine|rocket engine', 'rs_25_engine_test', 'RS-25 engine test'),
    (r'landsat-9 atlas v', 'atlas_v_rollout_2021', 'Atlas V rollout, 2021'),
    (r'perseverance', 'perseverance_landing_2021', 'Perseverance landing on Mars, 2021'),
    (r'shuttle orbiter imagery', 'space_shuttle_landing', 'Space Shuttle landing'),
    (r'spacewalk', 'spacewalk', 'Spacewalk'),
    (r'earth from orbit|earth views from|space to ground', 'earth_from_orbit', 'Earth from orbit'),
    (r'besler', 'besler_steam_vehicles', 'Besler steam vehicles'),
]
CREDIT = {'nasa': 'NASA', 'svs': 'NASA', 'prelinger': 'Prelinger Archives'}


def credit(e):
    """Who the footage is from, for the on-screen title: NASA, Prelinger Archives, or nothing (a silent film's title is enough)."""
    if re.search(r'nesdis|noaa', e.get('title', ''), re.I) and 'titan' not in e.get('title', '').lower(): return 'NOAA'
    if e.get('source') == 'commons' and e.get('theme') in ('space', 'bright'): return 'NASA'
    return CREDIT.get(e.get('source'), '')


def film_title(e):
    """('Nosferatu', '1922') from the file name the terminal shows: the top title for the first two seconds."""
    for rx, _n, shown in NAMED:
        if re.search(rx, e.get('title', ''), re.I): return tuple(shown.rsplit(', ', 1)) if re.search(r', \d{4}$', shown) else (shown, '')
    m = re.match(r'(.*?)_?((?:1[89]|20)\d\d)?$', film_name(e)); words = (m.group(1) if m else film_name(e)).replace('_', ' ').strip()
    return ' '.join(w if k and w in ('a', 'of', 'the', 'in', 'to') else (w.upper() if w in ('nasa', 'iss', 'sls', 'eva', 'ii', 'iii', 'iv', 'xii') else w.capitalize())
                    for k, w in enumerate(words.split())), (m.group(2) or '') if m else ''   # "The Lost World", not "the Lost World"


def on_screen(e):
    """The title over the first two seconds: 'Apollo 11, 1969, NASA', 'The Big Train, Prelinger Archives', 'Nosferatu, 1922'."""
    return ', '.join(x for x in film_title(e) + (credit(e),) if x)


def usable(e, reel):
    themes, rx = REELS[reel]
    words = '%s %s %s' % (e.get('title', ''), e.get('query', ''), e.get('key', ''))
    return (e.get('theme') in themes and not footage.blocked(words) and not footage.BLOCK.search(e.get('title', ''))
            and not SKIP.search(words) and not NOT_OURS.search(words) and e.get('asset') not in SKIP_ASSETS and re.search(rx, words, re.I) is not None)


def library(reel):
    return [e for e in footage.pull(REELS[reel][0]) if usable(e, reel)]


def film_name(e):
    """The film's title as a file name, from the footage index: 'steamboat_bill_jr_1928', 'ballet_mecanique_1924'."""
    t = e.get('title', '')
    for rx, name, _s in NAMED:
        if re.search(rx, t, re.I): return name
    q = re.search(r'"([^"]+)"', t)
    t = q.group(1) if q else t
    t = re.sub(r"^charlie chaplin's\s*|\s+george m[eé]li[eè]s$|\s+at camera speed\b.*$", '', t, flags=re.I)
    t = re.sub(r"^nasa'?s?\s+|\b(ultimate|in 4k|4k|hd|b-?roll|w(ith)? enhanced sound|replay|\d+(st|nd|rd|th) anniversary)\b", ' ', t, flags=re.I).strip()
    t = re.split(r'\s+(?:-|/|aka|by|starring)\s+|\s*\(|\.webm|\.ogv|_dvd', t, maxsplit=1, flags=re.I)[0]
    m = re.match(r'^(.*),\s*(the|a|an)$', t.strip(), re.I)
    if m: t = m.group(2) + ' ' + m.group(1)
    t = t.lower().translate(str.maketrans('éèêàâçü', 'eeeaacu'))
    t = re.sub(r'[^a-z0-9]+', '_', t).strip('_')[:34] or 'reel'
    year = e.get('year') or footage._yr(e.get('licence')) or footage._yr(e.get('title'))
    return t + ('_%d' % year if year and str(year) not in t else '')


# ---------------------------------------------------------------- reading the library
def subject(g):
    """How much a frame (grey 0..1, ~160x120) is ONE big clear subject on a plain ground, 0..1: a face, a figure, a
    train, a rocket, not a crowd or leaves. The largest blob on either side of the frame's own threshold, scored by
    its size (best at a sixth to half of the frame), how solid it is, how far its brightness stands off the rest,
    and how quiet the rest is (fine detail everywhere is a crowd)."""
    u8 = (cv2.GaussianBlur(g, (0, 0), 1.5) * 255).astype(np.uint8)
    t, fg = cv2.threshold(u8, 0, 1, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    k = np.ones((5, 5), np.uint8); best = 0.0
    for m in (fg, 1 - fg):
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, k)
        n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
        if n < 2: continue
        j = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])); a = st[j, cv2.CC_STAT_AREA] / m.size
        if a < 0.04 or a > 0.7: continue
        bw, bh = st[j, cv2.CC_STAT_WIDTH], st[j, cv2.CC_STAT_HEIGHT]
        if bw > 0.97 * m.shape[1] and bh > 0.97 * m.shape[0] and a > 0.45: continue   # the ground itself, not a thing on it
        solid = st[j, cv2.CC_STAT_AREA] / float(bw * bh)
        inside = lab == j; sep = abs(float(g[inside].mean()) - float(g[~inside].mean()))
        size = min(1.0, a / 0.16) * (1.0 if a < 0.5 else (0.7 - a) / 0.2)
        best = max(best, size * min(1.0, sep / 0.35) * (0.4 + 0.6 * solid))
    fine = np.abs(g - cv2.GaussianBlur(g, (0, 0), 1.2)).mean()
    return float(best * np.clip(1.4 - fine / 0.03, 0.2, 1.0))


def survey(e, seg=False):
    """Per-frame facts about one clip, read once at low size: movement, contrast, outline (how much of the picture
    is clear edge at letter size), where the movement is (0..1 across), unusable frames (intertitle, black, fade),
    whether the copy is in colour, and the crop that removes black bars."""
    memo = os.path.join(footage.CACHE, e['asset'] + '.cinema.json')
    try:
        s = json.load(open(memo))
        if seg and e.get('theme') != 'silent' and not s.get('seg'): raise KeyError('no subject masks yet')
        return dict(s, **{k: np.array(s[k], bool if k == 'bad' else float) for k in ('mot', 'con', 'edge', 'cx', 'bad', 'subj', 'lum')}, crop=tuple(s['crop']), sat=float(s['sat']), wh=tuple(s['wh']),
                    **{k: np.array(s[k], float) for k in ('ex', 'ey', 'sx', 'sy')},
                    **{k: np.array(s[k], float) for k in ('marea', 'mfrag') if k in s})
    except (OSError, ValueError, KeyError): pass
    cap = cv2.VideoCapture(os.path.join(footage.CACHE, e['asset'])); prev = None
    mot, con, edge, cx, bad, sat, subj, lum = [], [], [], [], [], [], [], []; acc = None; size = None
    box = []                                                     # where the subject is: centre and spread of detail + movement
    seg = seg and e.get('theme') != 'silent'; ma, mf = [], []           # the salient object's share of the frame and how whole it is (salient.py)
    YY, XX = np.mgrid[0:120, 0:160]; XX = XX / 159.0; YY = YY / 119.0
    xs = np.linspace(0, 1, 160)
    while True:
        ok, f = cap.read()
        if not ok: break
        size = f.shape[:2]
        sm = cv2.resize(f, (160, 120), interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        acc = g.copy() if acc is None else np.maximum(acc, g)
        d = np.abs(g - prev) if prev is not None else np.zeros_like(g)
        mot.append(float(d.mean())); prev = g
        col = d.sum(0); cx.append(float((col * xs).sum() / col.sum()) if col.sum() > 1e-3 else 0.5)
        con.append(float(g.std())); lum.append(float(g.mean()))
        en = np.abs(g - cv2.GaussianBlur(g, (0, 0), 2.0)) + 3 * d
        eb = cv2.GaussianBlur(en, (0, 0), 6); pk = np.unravel_index(int(eb.argmax()), eb.shape)
        _, lab_ = cv2.connectedComponents((eb > 0.45 * eb[pk]).astype(np.uint8)); by, bx = np.where(lab_ == lab_[pk])
        box.append(((bx.min() + bx.max()) / 318.0, (by.min() + by.max()) / 238.0, (bx.max() - bx.min() + 1) / 640.0, (by.max() - by.min() + 1) / 480.0))
        dog = cv2.GaussianBlur(g, (0, 0), 1.0) - cv2.GaussianBlur(g, (0, 0), 1.6)
        edge.append(float((np.abs(dog) > 0.025).mean()))
        sat.append(float(cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)[..., 1].mean()))
        subj.append(subject(g))
        if seg and len(mot) % 15 == 1:
            import salient
            m = salient.mask(cv2.resize(f, (320, 320 * f.shape[0] // f.shape[1]))[..., ::-1]) > 0.5
            nl, lb, stt, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
            tot = float(m.sum()); big = float(stt[1:, cv2.CC_STAT_AREA].max()) if nl > 1 else 0.0
            ma.append((len(mot), tot / m.size)); mf.append((len(mot), big / tot if tot else 0.0))
        card = False
        if len(mot) % 4 == 1:
            bg = cv2.medianBlur((g * 255).astype(np.uint8), 15).astype(np.float32) / 255
            card = bg[15:-15, 15:-15].std() < 0.12 and (((bg - g) > 0.25).mean() > 0.035 or ((g - bg) > 0.25).mean() > 0.035)
        bad.append(bool(card or g.mean() < 0.07 or g.std() < 0.05))
    cap.release()
    n = len(mot)
    if n < 10: return None
    mot = np.array(mot); mot[0] = mot[1]
    bad = np.convolve(np.array(bad, float), np.ones(13), 'same') > 0
    cx = np.convolve(np.pad(np.array(cx), 15, mode='edge'), np.ones(31) / 31, 'valid')
    cols = np.where(acc.max(0) > 0.12)[0]; rows = np.where(acc.max(1) > 0.12)[0]
    h, w = size
    if len(cols) > 20 and len(rows) > 20:
        pad = 0.012 * w
        crop = (int(cols[0] / 160 * w + pad), int(rows[0] / 120 * h + pad), int((cols[-1] + 1) / 160 * w - pad), int((rows[-1] + 1) / 120 * h - pad))
    else: crop = (0, 0, w, h)
    out = dict(n=n, wh=[w, h], mot=mot, con=np.array(con), edge=np.array(edge), cx=cx, bad=bad, crop=crop, colour=bool(np.median(sat) > 40), sat=float(np.median(sat)),
               subj=np.convolve(np.pad(np.array(subj), 7, mode='edge'), np.ones(15) / 15, 'valid'), lum=np.array(lum),
               **({k: np.interp(np.arange(n), [p[0] - 1 for p in v], [p[1] for p in v]) for k, v in (('marea', ma), ('mfrag', mf))}
                  if ma else {}), seg=bool(ma),
               **{k: np.convolve(np.pad(np.array(box)[:, j], 15, mode='edge'), np.ones(31) / 31, 'valid') for j, k in enumerate(('ex', 'ey', 'sx', 'sy'))})
    try: json.dump(dict(out, **{k: [round(float(x), 5) for x in out[k]] for k in ('mot', 'con', 'edge', 'cx', 'subj', 'lum', 'ex', 'ey', 'sx', 'sy', 'marea', 'mfrag') if k in out}, bad=[bool(x) for x in bad], crop=list(crop)), open(memo, 'w'))
    except OSError: pass
    return out


def _subj(s):
    """The per-frame subject score (subject()), or a flat middling one for a survey made without it."""
    v = s.get('subj')
    return v if v is not None and len(v) == s['n'] else np.full(s['n'], 0.3)


def readable(e, s):
    """Whether a clip reads as type at phone size (BRIGHT): bright enough, contrasty enough, one big subject in it. Over
    its clean frames; a survey made before 'lum' was recorded is read again (survey() needs every key)."""
    lim = BRIGHT_SILENT if e.get('theme') == 'silent' else BRIGHT
    ok = ~s['bad'] if (~s['bad']).sum() >= 15 else np.ones(s['n'], bool)
    lum = s.get('lum'); lum = lum if lum is not None and len(lum) == s['n'] else np.full(s['n'], 0.4)
    return bool(np.median(lum[ok]) >= lim['lum'] and np.mean(s['con'][ok]) >= lim['con'] and np.percentile(_subj(s)[ok], 75) >= lim['subj'])


def best_window(s, L, rng, skip=()):
    """The start of one of the liveliest L-frame stretches with no unusable frame in it (None if there is none),
    touching none of the `skip` stretches (frames this account has shown; None: the whole clip is shown)."""
    if skip is None: return None
    n = s['n']; L = min(L, n)
    # lively AND one clear subject (2026-12-02): a busy crowd or a wall of leaves is lively and reads as noise in type
    lum = s.get('lum') if s.get('nw') else None; lum = np.clip(lum / 0.4, 0.3, 1.0) if lum is not None and len(lum) == s['n'] else 1.0   # a dark stretch reads as a blob
    cs = np.concatenate([[0], np.cumsum(s['mot'] * (0.08 + _subj(s)) * lum)]); bs = np.concatenate([[0], np.cumsum(s['bad'])])
    starts = np.arange(0, n - L + 1)
    ok = (bs[starts + L] - bs[starts]) == 0
    for a, b in skip: ok &= (starts + L <= a) | (starts >= b)
    if not ok.any(): return None
    score = np.where(ok, (cs[starts + L] - cs[starts]) / L, -1)
    top = [int(t) for t in np.argsort(score)[::-1][:3] if score[t] >= 0]
    return int(starts[rng.choice(top)])


def reads(s, a=0, b=None):
    """How well a stretch reads as type: movement x contrast x outline."""
    b = s['n'] if b is None else b
    # one big clear subject counts most (a face, a figure, a train: s['subj'], see subject()); the old score's reward
    # for outline at letter size also rewarded crowds and leaves, so it is capped
    return float(s['mot'][a:b].mean()) * float(s['con'][a:b].mean()) * (0.05 + float(_subj(s)[a:b].mean())) ** 1.5 \
        * (0.5 + min(float(s['edge'][a:b].mean()) * 6, 0.6))


class Plan:
    """Which clip plays when, from which frame, and where the crop sits, cut on the beat grid."""
    def __init__(self, lib, n, cuts, rng, bar=2 * FPS, new=False):
        self.n = n; self.cache = {}; stats = {}
        for e in lib:
            s = survey(e, seg=new)
            if not new:                                          # launch, orbit, comedy: main's shot choice (2026-12-02 split)
                if s and s['bad'].mean() < 0.7 and s['mot'].mean() > 0.004: stats[e['asset']] = s
                continue
            if s and e.get('theme') != 'silent' and 'marea' in s:
                # a wide shot (detail everywhere) or a dim stretch (a far-off rocket against the sky) does not read as type on
                # a phone, however tight the crop: those frames count as unusable
                s = dict(s, bad=s['bad'] | ((s['sx'] > WIDE) & (s['sy'] > WIDE)) | (s['lum'] < 0.15)
                         | (s['marea'] < MASK[0]) | (s['marea'] > MASK[1]) | (s['mfrag'] < MASK[2]))
            if s and s['bad'].mean() < 0.7 and s['mot'].mean() > 0.004 and readable(e, s): stats[e['asset']] = dict(s, nw=True)
        self.stats = stats
        lib = [e for e in lib if e['asset'] in stats]
        if not lib: sys.exit('no usable clips for this reel')
        segs = [(c, (cuts[k + 1] if k + 1 < len(cuts) else n) - c) for k, c in enumerate(cuts)]
        quality = {e['asset']: reads(stats[e['asset']]) for e in lib}
        hooks = []
        for e in lib:
            if abstract(e): continue
            s = stats[e['asset']]; off = best_window(s, segs[0][1], random.Random(1), avoid(e))
            if off is not None: hooks.append((reads(s, off, off + 15), e, off))
        if any(not stage(h[1]) for h in hooks): hooks = [h for h in hooks if not stage(h[1])]
        hooks.sort(key=lambda h: -h[0]); best = []
        for h in hooks:
            if film_name(h[1]) not in [film_name(b[1]) for b in best]: best.append(h)
        if not best:
            if USED: print('nothing unseen on this account can open the video'); sys.exit(SKIP_EXIT)
            sys.exit('no clip has a clean opening stretch')
        _, first, off0 = rng.choice(best[:4])
        # one or two films a video (six films in ten seconds was the old plan: nothing stayed long enough to be seen)
        films = {film_name(first)}; others = sorted({film_name(e) for e in lib} - films)
        if others and rng.random() < 0.6:
            films.add(rng.choices(others, weights=[max(quality[e['asset']] for e in lib if film_name(e) == f) + 1e-6 for f in others])[0])
        cast = [e for e in lib if film_name(e) in films]
        self.plan = [(0, first, off0)]; used = {first['asset']}; last = film_name(first)
        for k, (c, L) in enumerate(segs[1:], 1):
            if k == len(segs) - 1 and len(segs) > 2 and off0 >= L and not stats[first['asset']]['bad'][off0 - L:off0].any() \
                    and all(off0 <= a or off0 - L >= b for a, b in avoid(first) or ()):
                self.plan.append((c, first, off0 - L)); break                     # the last shot runs into the first frame: a loop
            ok = [e for e in cast if c >= bar or not abstract(e)]
            pool = [e for e in ok if film_name(e) != last and e['asset'] not in used] or [e for e in ok if e['asset'] not in used] or ok or [first]
            e, off = first, None
            left = pool[:]
            while left and off is None:                                  # weighted, without replacement, until one has an unseen stretch
                e = rng.choices(left, weights=[quality[x['asset']] + 1e-6 for x in left])[0]; left.remove(e)
                off = best_window(stats[e['asset']], L, rng, avoid(e))
            if off is None: e, off = first, off0                         # the opener again: this video's own footage, not an old one
            self.plan.append((c, e, off)); used.add(e['asset']); last = film_name(e)

    def segment(self, i):
        k = max(j for j, (c, *_r) in enumerate(self.plan) if c <= i); return k, self.plan[k]

    def length(self, k):
        return (self.plan[k + 1][0] if k + 1 < len(self.plan) else self.n) - self.plan[k][0]

    def frames(self, k):
        if k not in self.cache:
            for old in [j for j in self.cache if j < k - 1]: del self.cache[old]
            c, e, off = self.plan[k]
            x0, y0, x1, y1 = self.stats[e['asset']]['crop']
            cap = cv2.VideoCapture(os.path.join(footage.CACHE, e['asset'])); cap.set(cv2.CAP_PROP_POS_FRAMES, off); fr = []
            while len(fr) < min(self.length(k) + 1, 400):
                ok, f = cap.read()
                if not ok:
                    if not fr: break
                    fr += fr[::-1]; continue
                fr.append(np.ascontiguousarray(f[y0:y1, x0:x1, ::-1]))
            cap.release(); self.cache[k] = fr or [np.zeros((10, 10, 3), np.uint8)]
        return self.cache[k]

    def centre(self, k):
        """Where across the frame this shot's movement is (0..1), so the crop follows the action."""
        c, e, off = self.plan[k]; s = self.stats[e['asset']]
        return float(np.median(s['cx'][off:off + max(1, self.length(k))])) if off < s['n'] else 0.5


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        r = random.Random(seed)
        # launch first (2026-11-28): the rocket launch is the account's best post (211 views, 4.5 s watched, 3 saves), the
        # space and train clips hold ~116-128, comedy (Speedy) 112, and the dream reel's Méliès openers were the floor
        # 2026-12-02: bright sources (footage theme 'bright'). dream is off the menu (nightly.yaml retires it too); comedy
        # stays small, and only its shots that pass BRIGHT_SILENT
        self.reel = K.pick('reel', ['launch', 'machine', 'orbit', 'comedy'], r, weights=[5, 4, 2, 1])
        # 2026-12-02 (weights.json, 20 posts): paper 0.92 is the weakest look and was the most picked; phosphor 1.04, crt on 1.04.
        # duo: a black-and-white print in two strong colours (deep blue shadows, coral, cream light); a colour print keeps
        # its own colour under paper and duo (the rocket launch in colour is the account's best post)
        self.look = K.pick('look', ['paper', 'phosphor', 'amber', 'duo'], r, weights=[1, 3, 2, 3])
        self.crt = K.pick('crt', ['on', 'off'], r, weights=[2, 1]) == 'on'
        # glyph (2026-12-02, docs/brain/research/ascii.md): 'shape' picks each letter by the shape of the light in its cell
        # (six parts per cell, asciiviz/glyphs.py) on a black page; 'ink' is the old brightness ramp over a dim wash
        # 2026-12-02 split (Dylan): the subject-mask look (small coloured letters on the subject only) is for the machine reel
        # (trains, cars, machines), where it won the review; launch, orbit and comedy render as main did (shape letters 1:3,
        # big cells 1:3, main's shot choice and colour rule)
        self.new = self.reel == 'machine'
        self.glyph = K.pick('glyph', ['ink', 'shape'], r, weights=[5, 1] if self.new else [1, 3])     # 2026-12-02: on bright sources the ink ramp at big cells reads as the picture at phone size; shape as texture
        # cell (shape letters only): small = 12 px (90 across: a halftone on a phone), big = 18 px (60 across: each letter
        # reads as a letter at phone size). The ink look stays at 12 px and records no cell.
        # 2026-12-02 review: small letters read as the picture on a phone; big ones as texture. small is the default now
        if self.new: self.cell_name = K.pick('cell', ['small', 'big'], r, weights=[5, 1])
        else: self.cell_name = K.pick('cell', ['small', 'big'], r, weights=[1, 3]) if self.glyph == 'shape' else 'small'   # main's rule
        self.cell = 18 if self.cell_name == 'big' else 12
        lib = library(self.reel)
        if len(lib) < 3: lib = library('launch') + library('machine')
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']; spb = a['spb']
        self.kick = audio.hits(a['kicks'], n, 5.0); self.snare = audio.hits(a['snares'], n, 9.0)
        self.bass = np.convolve(a['bass'], np.ones(5) / 5, 'same')
        per = 4                                                  # a bar a shot, two bars on a fast song: every shot >= 2 s (review 2026-11-26)
        while per * spb < 2.0: per *= 2
        beats = [(int(b), int(round(fr))) for b, fr in a['beats'] if 0 <= fr < n]
        cuts = [0]
        for b, fr in beats:
            if b % per == 0 and FPS * 2.0 <= fr <= n - FPS * 1.2 and fr - cuts[-1] >= FPS * 2.0: cuts.append(fr)
        if len(cuts) == 1 and n > FPS * 4: cuts += list(range(int(FPS * 2), n - int(FPS * 1.2), int(FPS * 2)))
        self.cuts = cuts
        self.plan = Plan(lib, n, cuts, r, bar=int(4 * spb * FPS), new=self.new)
        # the letter atlas, sorted by measured ink
        self.cw = self.cell; self.ch = int(round(self.cell * 1.8))
        f = ImageFont.truetype(BOLD, int(round(self.cell * 1.62)))
        chars = sorted(set(FILL + STROKES))
        atlas = []
        for c in chars:
            im = Image.new('L', (self.cw, self.ch)); ImageDraw.Draw(im).text((self.cw / 2, self.ch / 2), c, font=f, fill=255, anchor='mm')
            atlas.append(np.asarray(im, np.float32) / 255)
        self.atlas = np.stack(atlas); self.idx = {c: k for k, c in enumerate(chars)}
        ink = {c: self.atlas[self.idx[c]].mean() for c in chars}
        self.fill = np.array([self.idx[c] for c in sorted(FILL, key=lambda c: ink[c])])
        self.fill_clean = np.array([self.idx[c] for c in sorted(FILL_CLEAN, key=lambda c: ink[c])])
        self.stroke = np.array([self.idx[c] for c in STROKES])
        if self.glyph == 'shape':
            import glyphs
            self.shapes = glyphs.Shapes(BOLD, self.cw, self.ch, enhance=SHAPE_ENHANCE)
            self.clahe = cv2.createCLAHE(clipLimit=1.6, tileGridSize=(4, 6))
            self.atlas, self.idx = self.shapes.atlas, self.shapes.idx
            self.fill = np.array([self.idx[c] for c in sorted(FILL, key=lambda c: self.shapes.ink[self.idx[c]])])
            self.stroke = np.array([self.idx[c] for c in STROKES])
        self.cols = W // self.cw; self.rows = (PIC_Y1 - PIC_Y0) // self.ch
        self.ox = (W - self.cols * self.cw) // 2; self.oy = PIC_Y0 + ((PIC_Y1 - PIC_Y0) - self.rows * self.ch) // 2
        self.lohi = None; self.prev_k = -1; self.seg = {}; self.box = None; self.box_k = -1; self.mask_now = None
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — close quarters' % song.get('title', self.slug).lower()
        self.f_ui = ImageFont.truetype(MONO, 27); self.f_small = ImageFont.truetype(MONO, 23); self.f_title = ImageFont.truetype(BOLD, 52)
        self.title = on_screen(self.plan.plan[0][1])
        size = 52
        while size > 30 and ImageFont.truetype(BOLD, size).getlength(self.title) > W - 90: size -= 2     # 'The Big Train, Prelinger Archives' fits
        self.f_title = ImageFont.truetype(BOLD, size)
        self.clean_page = self.new and all(e.get('theme') != 'silent' for _, e, _ in self.plan.plan)   # a true black page
        K.MENU['film'] = sorted({film_name(e) for e in lib}); K.CHOSEN['film'] = film_name(self.plan.plan[0][1])

    # ------------------------------------------------------------ the picture
    def grab(self, i):
        """The film under frame i, cropped to the picture's shape around the action, as a (rows*SUB, cols*SUB) RGB."""
        k, (c, e, off) = self.plan.segment(i); fr = self.plan.frames(k); f = fr[min(i - c, len(fr) - 1)]
        h, w = f.shape[:2]; aspect = (self.cols * self.cw) / (self.rows * self.ch)
        zoom = (1.0 + 0.05 * self.kick[i]) * (1 + 0.03 * (i - c) / max(1, self.plan.length(k)))
        cw_, ch_ = (h * aspect, h) if w / h > aspect else (w, w / aspect)
        st = self.plan.stats[e['asset']]; j = min(off + i - c, st['n'] - 1)
        if self.new and e.get('theme') != 'silent':
            # 2026-12-02 (third pass): the salient object (U²-Netp, salient.py), every 3rd frame, smoothed within the shot;
            # the crop puts its box at ~60% of the picture with a slow push-in, and letters are drawn only on it
            m = self.salient(i, k, f)
            ys, xs = np.where(m > 0.5)
            if len(xs) > 20:
                b = np.array([xs.min(), ys.min(), xs.max() + 1, ys.max() + 1], np.float32)
                self.box = b if (self.box is None or self.box_k != k) else 0.85 * self.box + 0.15 * b
            elif self.box is None or self.box_k != k: self.box = np.array([0, 0, w, h], np.float32)
            self.box_k = k; bx0, by0, bx1, by1 = self.box
            need = max((by1 - by0) / SUBJECT_FILL, (bx1 - bx0) / SUBJECT_FILL / aspect)
            s_ = float(np.clip(need / ch_, MIN_CROP, 1.0)) * (1 - 0.06 * (i - c) / max(1, self.plan.length(k))) / zoom
            cw_, ch_ = cw_ * s_, ch_ * s_
            x0 = int(np.clip((bx0 + bx1) / 2 - cw_ / 2, 0, w - cw_)); y0 = int(np.clip((by0 + by1) / 2 - ch_ / 2, 0, h - ch_))
            crop = f[y0:y0 + int(ch_), x0:x0 + int(cw_)]; mc = m[y0:y0 + int(ch_), x0:x0 + int(cw_)]
            self.mask_now = cv2.resize(mc, (self.cols * SUB, self.rows * SUB), interpolation=cv2.INTER_AREA)
            return cv2.resize(crop, (self.cols * SUB, self.rows * SUB), interpolation=cv2.INTER_AREA), k, e
        self.mask_now = None
        cw_, ch_ = cw_ / zoom, ch_ / zoom
        x0 = int(np.clip(self.plan.centre(k) * w - cw_ / 2, 0, w - cw_)); y0 = int((h - ch_) / 2)
        crop = f[y0:y0 + int(ch_), x0:x0 + int(cw_)]
        return cv2.resize(crop, (self.cols * SUB, self.rows * SUB), interpolation=cv2.INTER_AREA), k, e

    def salient(self, i, k, f):
        """The subject mask for frame i of shot k (0..1, the frame's size): U²-Netp every SEG_EVERY frames, the frames between
        interpolated, then a running average within the shot and a small dilation, so the letters' edge does not flicker."""
        import salient
        c = self.plan.plan[k][0]; j = i - c; a = j - j % SEG_EVERY
        key = lambda t: (k, t)
        for t in (a, a + SEG_EVERY):
            if key(t) not in self.seg:
                fr = self.plan.frames(k); g = fr[min(t, len(fr) - 1)]
                sm = cv2.resize(g, (320, max(1, 320 * g.shape[0] // g.shape[1])), interpolation=cv2.INTER_AREA)
                self.seg[key(t)] = salient.mask(sm)
                for old in [q for q in self.seg if q[0] < k or (q[0] == k and q[1] < a - SEG_EVERY)]: del self.seg[old]
        u = (j - a) / SEG_EVERY; m = (1 - u) * self.seg[key(a)] + u * self.seg[key(a + SEG_EVERY)]
        m = cv2.dilate(m, np.ones((5, 5), np.uint8))
        self.mprev = m if (j == 0 or getattr(self, 'mprev', None) is None or self.mprev.shape != m.shape) else 0.6 * m + 0.4 * self.mprev
        return cv2.resize(self.mprev, (f.shape[1], f.shape[0]), interpolation=cv2.INTER_LINEAR)

    def cells(self, v):
        return v.reshape(self.rows, SUB, self.cols, SUB, *v.shape[2:]).mean((1, 3))

    def letters(self, i):
        rgb, k, e = self.grab(i); R, C = self.rows, self.cols
        if k != self.prev_k: self.lohi = None
        cut_age = i - self.plan.plan[k][0]; self.prev_k = k
        g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
        g = cv2.GaussianBlur(g, (0, 0), 0.8)
        Lc = self.cells(g)
        lo, hi = np.percentile(Lc, 1), np.percentile(Lc, 99.5)
        self.lohi = (lo, hi) if self.lohi is None else (0.85 * self.lohi[0] + 0.15 * lo, 0.85 * self.lohi[1] + 0.15 * hi)
        lo, hi = self.lohi
        L = np.clip((Lc - lo) / max(hi - lo, 0.12), 0, 1)
        L = np.clip((L - 0.5) * TONE[0] + 0.5 + TONE[1], 0, 1)                   # an S of contrast: a figure stands off its ground
        L = np.where(L < TONE[2], 0, L)                                       # shadow is empty page, not noise
        clean = self.new and e.get('theme') != 'silent'
        if clean and self.mask_now is not None:
            mk = np.clip((self.cells(self.mask_now) - 0.25) / 0.35, 0, 1)          # letters on the subject only, black elsewhere
            if (mk > 0.5).sum() > 12:                                                  # the subject's own range, not the frame's
                L = np.clip(L / max(float(np.percentile(L[mk > 0.5], 92)), 0.35), 0, 1)
            L = L * (OUTSIDE + (1 - OUTSIDE) * mk)
        if clean and CLEAN['flat'] > 0:
            # a big even bright area (sky, a test-stand's steam, a white wall) was a solid wall of o and @ that hid the
            # subject: there, letters thin out to their texture, while edges and detailed parts keep full weight
            sm = cv2.GaussianBlur(Lc, (0, 0), 2.5)
            detail = cv2.GaussianBlur(np.abs(Lc - sm), (0, 0), 1.0) + 0.5 * np.hypot(*np.gradient(cv2.GaussianBlur(Lc, (0, 0), 0.8)))
            d = np.clip(detail / max(np.percentile(detail, 80), 1e-3), 0, 1)
            L = L * (1 - CLEAN['flat'] * (1 - d) * np.clip((L - 0.15) / 0.3, 0, 1))
        if self.glyph == 'shape':                                             # each letter by the shape of the light in its cell
            # film grain is the enemy here (it turns into letters that flicker): an edge-keeping blur, then a short
            # running average over frames within the shot, so a still wall holds its letters
            gb = cv2.bilateralFilter(g, 5, 0.08, 3)
            # local contrast (CLAHE): a grey figure on a grey set still separates, and a dark corner keeps its shapes
            mix = CLEAN['clahe'] if clean else 0.5
            gb = (1 - mix) * gb + mix * self.clahe.apply((gb * 255).astype(np.uint8)).astype(np.float32) / 255
            self.gprev = gb if (cut_age == 0 or getattr(self, 'gprev', None) is None or self.gprev.shape != gb.shape) else 0.55 * gb + 0.45 * self.gprev
            gt = np.clip((self.gprev - lo) / max(hi - lo, 0.12), 0, 1)
            gt = np.clip((gt - 0.5) * SHAPE_TONE + 0.5, 0, 1)                    # a hard S: the subject bright, the ground black
            bp = CLEAN['black'] if clean else SHAPE_BLACK
            gt = np.where(gt < bp, 0, (gt - bp) / (1 - bp)) ** 0.8
            if clean: gt = gt * CLEAN['cap']                                     # the brightest parts are heavy letters, not a solid wall of @
            v = self.shapes.sample(gt, R, C); ch = self.shapes.pick(v, keep=cut_age > 0)
            L = np.maximum(L, 0.85 * v.max(-1))                                  # a thin letter on an edge is drawn at the light it shows, not the cell's mean
            # no | / - \ overlay here: the six-part match already draws an outline as / \ _ ' |, and on grainy film the
            # voted outline (Acerola's) mostly made rows of dashes (looked at 2026-12-02)
            edge = np.zeros((R, C), bool)
        else:
            fl = self.fill_clean if clean else self.fill
            ch = fl[np.clip(np.rint(L ** 0.9 * (len(fl) - 1)).astype(int), 0, len(fl) - 1)]
            # outlines: difference of Gaussians, direction from the structure tensor, only where one direction rules
            dog = cv2.GaussianBlur(g, (0, 0), 1.2) - cv2.GaussianBlur(g, (0, 0), 2.2)
            sm = cv2.GaussianBlur(g, (0, 0), 1.0)
            gx = cv2.Sobel(sm, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(sm, cv2.CV_32F, 0, 1, ksize=3)
            jxx, jyy, jxy = self.cells(gx * gx), self.cells(gy * gy), self.cells(gx * gy)
            one_way = np.sqrt((jxx - jyy) ** 2 + 4 * jxy ** 2) / (jxx + jyy + 1e-6)
            ang = (np.degrees(0.5 * np.arctan2(2 * jxy, jxx - jyy)) + 180) % 180         # the gradient's direction
            line = (ang + 90) % 180                                                          # the outline runs across it
            dg = self.cells((np.abs(dog) > 0.03).astype(np.float32))
            strength = np.sqrt(jxx + jyy)
            edge = (dg > EDGE[0]) & (one_way > EDGE[1]) & (strength > max(0.08, np.percentile(strength, EDGE[2]))) & (L > 0.05)
            # array y runs down, so a line at 45 degrees here falls to the right on screen: '\'
            sid = np.where((line < 22.5) | (line >= 157.5), 2, np.where(line < 67.5, 1, np.where(line < 112.5, 0, 3)))
            ch = np.where(edge, self.stroke[sid], ch)
        Ls = np.where(edge, np.maximum(L, 0.55), L)
        s = self.plan.stats[e['asset']]
        if (s['colour'] or s.get('sat', 0) > 20) if clean else (s['colour'] and self.look in ('paper', 'duo')):                                                                # a colour film keeps its colour, per letter (2026-12-02: whatever the look; the look tints black-and-white prints)
            c = self.cells(rgb.astype(np.float32))
            hsv = cv2.cvtColor(c / 255, cv2.COLOR_RGB2HSV); hsv[..., 1] = np.clip(hsv[..., 1] * (CLEAN['sat'] if clean else 1.35), 0, 1)
            hsv[..., 2] = (CLEAN['v0'] + (1 - CLEAN['v0']) * Ls ** 0.7) if clean else 0.38 + 0.62 * Ls ** 0.8; col = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB) * 255
        else:
            p = np.array(LOOKS[self.look], np.float32); u = Ls[..., None]
            col = np.where(u < 0.5, p[0] + (p[1] - p[0]) * u * 2, p[1] + (p[2] - p[1]) * (u - 0.5) * 2)
        ink = (CLEAN['ink'], 1.0) if clean else INK if self.glyph == 'ink' else INK_SHAPE
        col = col * (ink[0] + (1 - ink[0]) * Ls[..., None] ** ink[1])            # a dim part is a light letter AND a dim one
        if self.snare[i] > 0.5: col = np.where((L > 0.86)[..., None], 255.0, col)
        blank = (L <= 0) | (ch == self.idx[' '])
        if 0 < i and cut_age < 4:                                                 # a new shot types itself in
            rng = np.random.default_rng(i); frac = (0.55, 0.3, 0.14, 0.05)[cut_age]
            scr = (rng.random((R, C)) < frac) & ~blank
            ch = np.where(scr, self.fill[rng.integers(3, len(self.fill), (R, C))], ch)
        ch = np.where(blank, self.idx[' '], ch)
        mask = self.atlas[ch].transpose(0, 2, 1, 3).reshape(R * self.ch, C * self.cw)[..., None]
        big = np.repeat(np.repeat(col, self.ch, 0), self.cw, 1)
        wash = cv2.resize((col * (L ** 1.2)[..., None]).astype(np.float32), (C * self.cw, R * self.ch), interpolation=cv2.INTER_LINEAR) * (CLEAN['wash'] if clean else WASH if self.glyph == 'ink' else WASH_SHAPE)
        layer = mask * big
        small = cv2.resize(layer, (layer.shape[1] // 4, layer.shape[0] // 4), interpolation=cv2.INTER_AREA)
        glow = cv2.resize(cv2.GaussianBlur(small, (0, 0), 2.5), layer.shape[1::-1]) * (0.30 + 0.25 * self.bass[i])
        out = np.clip(np.maximum(layer, wash + glow * (1 - mask)), 0, 255)
        if self.crt: out[1::3] *= 0.8
        return out, e

    def frame(self, i):
        img = np.full((H, W, 3), (0, 0, 0) if self.clean_page else (9, 9, 11), np.float32)
        a, e = self.letters(i)
        if i == 0 and getattr(self, 'opener', None): self.opener.ctx.setdefault('film', film_name(e))   # the typed opener names the film it opens on
        img[self.oy:self.oy + a.shape[0], self.ox:self.ox + a.shape[1]] = a
        im = Image.fromarray(img.astype(np.uint8)); d = ImageDraw.Draw(im)
        p = (i + 1) / self.n; t = i / FPS
        d.rectangle([self.ox, PIC_Y1 + 6, self.ox + int((W - 2 * self.ox) * p), PIC_Y1 + 9], fill=(120, 120, 128))
        d.text((40, PIC_Y1 + 38), '$ play %s.mp4' % film_name(e), font=self.f_ui, fill=(126, 231, 135), anchor='lm')
        d.text((40, PIC_Y1 + 76), ('%s   %02d:%02d' % (self.credit, int(t) // 60, int(t) % 60)).strip(), font=self.f_small, fill=(205, 205, 212), anchor='lm')
        if i < 2 * FPS + 10:                                                  # the film's name and year, two seconds from frame 0, then it fades
            a = int(255 * min(1.0, (2 * FPS + 10 - i) / 10)); hi = LOOKS[self.look][2]
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(lay).text((W / 2, 330), self.title, font=self.f_title, fill=hi + (a,), anchor='mm', stroke_width=5, stroke_fill=(0, 0, 0, a))
            im.paste(lay, (0, 0), lay)
        return np.asarray(im)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            frames = {}
            for f in fs:                                                          # the exposure eases in: warm up a few frames first
                for j in range(max(0, f - 6), f + 1): fr = self.frame(j)
                frames[f] = fr
            ims = [Image.fromarray(frames[f]).resize((360, 640), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out)
            if '--full' in sys.argv:
                for f in fs: Image.fromarray(frames[f]).save(out[:-4] + '_f%d.png' % f)
            print('sheet', out, K.record()['knobs'], [film_name(e) for _, e, _ in self.plan.plan]); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '20'),
                              '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        json.dump(dict(K.record(), **self.shown()), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])

    def shown(self):
        """What this video shows, for the account's record (studio/used.py): each shot as [key, start, end] in seconds of
        its source film."""
        segs = []
        for k, (c, e, off) in enumerate(self.plan.plan):
            f, st = src_fps(e), float(e.get('start') or 0)
            segs.append([e.get('key') or e['asset'], round(st + off / f, 2), round(st + (off + self.plan.length(k)) / f, 2)])
        return dict(footage=list(dict.fromkeys(x[0] for x in segs)), segments=segs)


import polish as _polish
Video.frame = _polish.wrap(Video.frame, 'ascii')      # phosphor glow, grain, vignette: studio/polish.py
import opener as _opener
_opener.attach(Video, 'cinema', None)      # the `opener` knob: what moves in the first 1.2 s (studio/opener.py)
_credit.attach(Video, 'cinema')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 45.0)
    Video(song_dir, seed, t0, t1).render(out)
