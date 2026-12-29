"""What is really in a posted video, for the comment replies (studio/replies.py). Standard library only: the publish job
has no renderer libraries.

2026-12-26 (Dylan: "it still seems to not understand the video. B8 is not the corner"): the model was told one general
sentence per style, so on an odd-one-out grid it made up where a square sits. Two things here:

  Posts.about(post)     what that very video shows, from the recipe its renderer wrote (campaigns/*/recipes.json, joined to
                        the post by the campaign's history), on top of the sentence in reply_context.json
  made_up(reply, ...)   the places, colours, numbers and squares a reply names that are in neither the video's facts nor
                        the comment. Such a reply is not sent

The answer of a puzzle is never in the facts (`plan.answer`, a race's winner and a hidden picture's name are never read), so the model cannot leak it.
"""
import glob, json, os, re

# ---------------------------------------------------------------- the odd-one-out grid (oddone_video.py draws it from these)

PEOPLE = ('spin', 'moonwalk', 'nod')


def grid(kind, level):
    """(columns, rows) of one level's grid. A video with one level is level 1."""
    if level == 1: return 8, 10
    if level == 2: return (9, 10) if kind in PEOPLE else (9, 11)
    return (10, 10) if kind in PEOPLE else (10, 13)


ODD = {'arrows': 'little arrows, each making quarter turns on the beat; one turns the other way',
       'clocks': 'little clocks whose hands go round on the beat; one runs backwards',
       'bars': 'little bars that jump up on the beat; one jumps a moment late',
       'records': 'little vinyl records turning on the beat; one goes backwards',
       'spin': 'copies of the same little pixel guy in a red coat and a red and white hat, hopping round on the spot to the beat; one turns the other way',
       'moonwalk': 'copies of the same little pixel guy in a blue coat and a blue hat, walking to the beat; one is moonwalking',
       'nod': 'little pixel guys in red or blue nodding yes on the beat; one shakes his head no',
       'choir': 'little round monsters singing the song'}
SLIP = {'shut': '; one never opens its mouth', 'late': '; one sings a beat late', 'part': '; the yellow ones sing the voice, the blue ones the drums, and one blue one sings the yellow part'}


def levels(rec):
    """[(columns, rows)] of an odd-one-out video, a level each."""
    kn = rec.get('knobs') or {}
    return [grid(kn.get('kind'), n) for n in ((1, 2, 3) if kn.get('level') == 'three' else (1,))]


def oddone(rec):
    kn = rec.get('knobs') or {}; g = levels(rec); size = lambda c, r: 'columns A to %s and rows 1 to %d' % ('ABCDEFGHIJ'[c - 1], r)
    s = 'a grid of ' + ODD.get(kn.get('kind'), 'little pixel things all moving to the beat; one breaks the rule') + (SLIP.get(kn.get('slip'), '') if kn.get('kind') == 'choir' else '')
    s += '. Viewers hunt for the odd one, and a comment like C4 is the square they guess: a letter for the column, a number for the row. '
    if len(g) == 1: return s + 'The grid has %s' % size(*g[0])
    return s + 'It has three levels, each with an odd one of its own: ' + ', '.join('level %d has %s' % (i + 1, size(*q)) for i, q in enumerate(g))


_square = re.compile(r'\b([b-hj-z][ -]?|[ai])(\d{1,2})\b(?!/)', re.I)                      # "B8", "B 8", not "a 10" or "a10/10"
_square_back = re.compile(r'\b(\d{1,2})([a-j])\b', re.I)                                  # "8B"


def squares(text):
    """The squares a comment names, as ('B', 8)."""
    t = str(text or ''); found = [(a[0].upper(), int(b)) for a, b in _square.findall(t)] or [(b.upper(), int(a)) for a, b in _square_back.findall(t)]
    return list(dict.fromkeys(found))


def where(rec, comment):
    """(what to tell the model about the squares in the comment, the place tokens that are true of them, whether any of
    them is on the grid). A place is only true when it holds on every level that has the square."""
    g = levels(rec); said, true, on = [], set(), False
    for a, row in squares(comment)[:4]:
        col = ord(a) - 64; has = [(i + 1, c, r) for i, (c, r) in enumerate(g) if 1 <= col <= c and 1 <= row <= r]
        if not has: continue
        on = True; every = lambda f: all(f(c, r) for _i, c, r in has)
        rim = lambda c, r: (col in (1, c)) + (row in (1, r)); t = {'row:%d' % row, 'col:%d' % col, 'col:' + a.lower(), 'row', 'col'}
        if every(lambda c, r: row == r): t.add('row:last')
        if every(lambda c, r: col == c): t.add('col:last')
        v = 'top' if every(lambda c, r: row <= .35 * r) else 'bottom' if every(lambda c, r: row > .65 * r) else ''
        h = 'left' if every(lambda c, r: col <= .35 * c) else 'right' if every(lambda c, r: col > .65 * c) else ''
        t |= {v, h} - {''}
        s = '%s%d is column %d from the left and row %d from the top' % (a, row, col, row)
        if v or h: s += ', towards the %s' % ' '.join(x for x in (v, h) if x)
        elif every(lambda c, r: .35 * c < col <= .65 * c and .35 * r < row <= .65 * r): t.add('middle'); s += ', around the middle'
        if every(lambda c, r: rim(c, r) == 2): t |= {'corner', 'edge'}; s += '. It is a corner'
        elif every(lambda c, r: rim(c, r) >= 1): t.add('edge'); s += '. It is on the edge, not in a corner'
        elif every(lambda c, r: rim(c, r) == 0): s += '. It is not a corner and not on an edge'
        else: s += '. Do not call it a corner or an edge: that changes from level to level'
        if len(has) < len(g): s += '. Only level %s that square' % (' and '.join(str(i) for i, _c, _r in has) + (' has' if len(has) == 1 else ' have')); t |= {'level:%d' % i for i, _c, _r in has}
        said.append(s); true |= t
    return '. '.join(said), true, on


# ---------------------------------------------------------------- every other style

# the knob that says which sort of video it is: reply_context.json may have a sentence of its own for "style:value"
KIND = dict(oddscene='scene', playtest='test', illusion='kind', stare='kind', tests8='test', timing='test', race='topic', race2='topic', cs='topic', sides='game', artplay='play', fluid='scene',
            physics='scene', satisfy='scene', earth='scene', nyc='kind', hue='kind', math='topic')
# the knob that names what is in the picture, where it is a word a person would use and gives no puzzle away. The other knobs are
# our own words for looks ("scatter", "swirl", "three"), and the model took them for things in the video
SHOWS = dict(cover='scene', cover_ascii='scene', ascii='scene', bytes='photo', tinycode='program', track='subject', drops='place', under='place', people='land', fits='host',
             drain='route', stopit='thing', shadowplay='toy', boss='boss', stunt='stunt', finespin='thing', nycroute='place', nycfeel='borough', liminal='place', dream='scene')
PLANS = dict(bfs='breadth first', dfs='depth first', astar='A*', greedy='greedy', dijkstra='Dijkstra', both='searching from both ends', wall='follow the wall')
CLEAN = dict(bounce='random bounce', spiral='spiral', edges='follow the edge', nearest='nearest dirt first', greedy='dirtiest spot first', rows='neat rows from a map')
MAZE = dict(left='left hand on the wall (red)', right='right hand on the wall (blue)', greedy='greedy (yellow)', dfs='depth first (green)', coin='coin flip (purple)')


def names(codes, table):
    """'greedy+rows' or ['greedy', 'rows'] in words, or None when one of them has no name here."""
    codes = re.split(r'[-+]', codes) if isinstance(codes, str) else list(codes or ())
    return ', '.join(sorted(table[c] for c in codes)) if codes and all(c in table for c in codes) else None      # sorted: the order could tell who won


def details(style, rec):
    """Sentences that are true of this one video."""
    kn, plan = rec.get('knobs') or {}, rec.get('plan') or {}; out = []
    if style in ('vacuum', 'mower', 'plow', 'poolbot', 'sweeper', 'windows', 'harvest'): n = names(kn.get('lineup') or kn.get('order'), CLEAN); out += ['The plans racing here: ' + n] if n else []
    elif style == 'mazedash': n = names(plan.get('lineup'), MAZE); out += ['The runners here: ' + n] if n else []
    elif style == 'mazerun' or (style == 'race' and kn.get('topic') == 'paths'): n = names(kn.get('maze') or kn.get('lineup'), PLANS); out += ['Racing here: ' + n] if n else []
    elif style == 'sides' and len(plan.get('sides') or ()) == 2: out.append('Left is the %s, right is the %s' % tuple(plan['sides']))
    elif style == 'missed' and plan.get('count'): out.append('There are %d places it can be, so a number is their guess' % plan['count'])
    elif style == 'spot' and kn.get('count'): out.append('%s things are different' % kn['count'])
    elif style == 'morph' and plan.get('countries'): out.append('The countries: ' + ', '.join(plan['countries']))
    if style == 'satisfy' and kn.get('scene', 'groove') == 'groove':      # 2026-12-28: "the pattern makes no sense its not possible" (30 likes)
        out.append('How it works: it is a computer simulation. The dish turns under a bar that stays still, and every time round the comb fills the damage in a little more'
                   + {'star': '. The lines are zigzags because the comb slides in and out along the bar while the dish turns', 'petals': '. The lines are wavy because the comb slides in and out along the bar while the dish turns'}.get(kn.get('pattern'), ''))
    if kn.get(SHOWS.get(style)): out.append('It shows: ' + re.sub(r'^sorted_', '', str(kn[SHOWS[style]])).replace('_', ' '))
    words = [' '.join(str(w).split()) for w in (plan.get('caption'), plan.get('line'), kn.get('line')) if isinstance(w, str) and ' ' in w.strip()]
    if style != 'oddone' and words: out.append('Its words: ' + ' / '.join('"%s"' % w[:160] for w in dict.fromkeys(words)))
    return out


# Posts made by hand (post_file.py) before it wrote the style into the outbox
BY_HAND = {'igo-02591998-': 'bodybeat', 'igo-13d97e04-': 'bodybeat', 'igo-3ce1b1f3-': 'stillswim', 'igo-92c7d5e0-': 'journeys'}


def read(path, default):
    try:
        with open(path, encoding='utf-8') as fh: return json.load(fh)
    except Exception: return default


def recipes(repo):
    """post id -> the recipe of its video. A clip is named by its song and file; history and queue say which post carried it."""
    out = {}
    for c in glob.glob(os.path.join(repo, 'campaigns', '*', 'recipes.json')):
        r = read(c, {}); made = {(e.get('creative'), e['clip']): e for e in (r.get('nightly') or [] if isinstance(r, dict) else []) if e.get('clip')}
        if not made: continue
        q = read(os.path.join(os.path.dirname(c), 'queue.json'), {})
        for it in (q.get('items') if isinstance(q, dict) else q) or []:
            if not isinstance(it, dict): continue
            e = made.get((it.get('creative'), (it.get('parts') or {}).get('hook')))
            for p in it.get('posts') or []:
                if e and p.get('buffer_post_id'): out[p['buffer_post_id']] = e
        for h in (read(os.path.join(os.path.dirname(c), 'history.json'), {}).get('entries') or []):
            e = made.get((h.get('creative'), h.get('hook')))
            for pid in (h.get('post_ids') or {}).values():
                if e and pid: out[pid] = e
    return out


class Post:
    """What is known about one posted video: `style` and `rec` (its recipe; either may be empty) and `about` (for the model, or None)."""

    def __init__(self, style, rec, general, about=None):
        self.style, self.rec = style, rec or {}; kn = self.rec.get('knobs') or {}
        s = oddone(self.rec) if style == 'oddone' and kn else general.get('%s:%s' % (style, kn.get(KIND.get(style)))) or general.get(style)
        self.about = about or ('. '.join([s] + details(style, self.rec)) if s else None)      # one film's own sentence beats its style's


def posts(repo, general):
    """media id -> Post, for every post the outbox knows and whose style has a sentence. The recipe comes first; the
    dashboard's row (the style) stands in where the recipe is gone."""
    films = read(os.path.join(repo, 'studio', 'reply_videos.json'), {}); made = recipes(repo); rows = read(os.path.join(repo, 'cqdash', 'data.json'), {}).get('posts', [])
    dash = {p.get('id'): p for p in rows}; dash.update({p['video']: p for p in rows if p.get('video')}); out = {}
    for f in glob.glob(os.path.join(repo, 'outbox', 'igo-*.json')):
        d = read(f, {}); pid = str(d.get('id') or '')
        if not d.get('media_id'): continue
        row = dash.get(d.get('video_url')) or dash.get(pid) or {}; rec = made.get(pid) or {}
        style = rec.get('style') or row.get('style') or d.get('style') or next((s for k, s in BY_HAND.items() if pid.startswith(k)), None)
        if not style and '/render-factreels-' in str(d.get('video_url')): style = 'factreel'
        p = Post(style, rec, general, d.get('about') or films.get(pid[:12]))
        if p.about: out[str(d['media_id'])] = p
    return out


def style_of(path, known):
    """The style in a hand-posted file's name ("band/bandtake_talk.mp4" -> bandtake), or None."""
    stem = os.path.splitext(os.path.basename(str(path or '')))[0].lower()
    return max((s for s in known if ':' not in s and re.match(re.escape(s) + r'(?![a-z0-9])', stem)), key=len, default=None)


# ---------------------------------------------------------------- does a reply say something nobody told it?

_NUM = dict(first=1, second=2, third=3, fourth=4, fifth=5, sixth=6, seventh=7, eighth=8, ninth=9, tenth=10, one=1, two=2, three=3, four=4, five=5, six=6, seven=7, eight=8, nine=9, ten=10)
_ORD = r'(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|last|top|bottom|front|back|\d{1,2}(?:st|nd|rd|th))'
_LINE = r'(row|column|col|lane)s?'
_line_ord = re.compile(r'\b%s %s\b' % (_ORD, _LINE)); _line_no = re.compile(r'\b%s (\d{1,2}|[a-j])\b' % _LINE); _line = re.compile(r'\b%s\b' % _LINE)
_level = re.compile(r'\b(?:level|lvl|round) ?(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b')
_PLACES = {'corner': r'corner\w*', 'edge': r'edges?|borders?|rim', 'middle': r'middle|cent(?:er|re|ral)', 'top': r'top|upper', 'bottom': r'bottom|lower'}
_places = {k: re.compile(r'\b(?:%s)\b' % v) for k, v in _PLACES.items()}
_side = re.compile(r'\b(?:top|bottom|upper|lower|far|(?:on|to|in|from) the) (left|right)\b(?! (?:now|time|moment|track|place|answer))|\b(left|right)[ -](?:side|hand|half|corner|edge|one|lane|column)\b')
_colour = re.compile(r'\b(red|blue|green|yellow|orange|pink|purple|white|black|brown|gr[ae]y|gold|teal)\b')


def claims(text, known=False):
    """The checkable things a text says: squares, rows, columns, levels, places, colours, numbers. With `known` a bare left or
    right counts too, so that a reply may say "the left one" to somebody who said "left"."""
    t = ' '.join(str(text or '').lower().replace('’', "'").split()); out = set()
    n = lambda w: 'last' if w in ('last', 'bottom', 'back') else '1' if w in ('top', 'front') else str(_NUM.get(w) or re.sub(r'\D', '', w))
    def take(rx, f):
        nonlocal t
        for m in rx.finditer(t): out.update(f(m))
        t = rx.sub(' ', t)
    kind = lambda w: 'row' if w == 'row' else 'lane' if w == 'lane' else 'col'
    take(_line_ord, lambda m: {'%s:%s' % (kind(m[2]), n(m[1]))}); take(_line_no, lambda m: {'%s:%s' % (kind(m[1]), m[2])}); take(_line, lambda m: {kind(m[1])})
    take(_level, lambda m: {'level:%s' % (_NUM.get(m[1]) or m[1])})
    take(_square, lambda m: {'at:%s%s' % (m[1][0], m[2])})
    take(_square_back, lambda m: {'at:%s%s' % (m[2], m[1])})
    if known: out |= {w for w in ('left', 'right') if re.search(r'\b%s\b' % w, t)} | {c.split(':')[0] for c in out if c[:4] in ('row:', 'col:')}
    out |= {m[1] or m[2] for m in _side.finditer(t)}
    out |= {k for k, rx in _places.items() if rx.search(t)} | {'colour:' + m[1].replace('grey', 'gray') for m in _colour.finditer(t)}
    return out | {'number:%s' % int(x) for x in re.findall(r'(?<![\w.])\d{1,9}(?!\w)', t.replace(',', ''))}


_words = re.compile(r"\b(?:by|near|next to|beside|behind|under|below|above|around|with) (?:the|that|those) (?:text|words?|title|writing|letter(?:s|ing)|caption|song name)\b")
_who = r"\b(?:he|she|it|they|the odd one|the (?:right|wrong|other|real) one)"
_spot = re.compile(_who + r"(?:'s|'re| is| are| was| were)(?: \w+ly| just| still)? (?:hiding|blending|hanging|sitting|lurking|camping|tucked|swimming|floating|by|near|next to|behind|under|right (?:there|by|next))\b"
                   r"|" + _who + r" (?:hides?|blends?|hangs?|sits?|lurks?)\b")


def places_it(reply):
    """Does a reply say where the odd one of a hunt is? Nobody told it, so it is made up, or it tells them their guess is right."""
    t = ' '.join(str(reply or '').lower().replace('\u2019', "'").split())
    return bool(_words.search(t) or _spot.search(t))


def made_up(reply, facts, comment, true=()):
    """What `reply` claims about the video that neither the facts nor the comment say (`true`: tokens from where()). A
    row, column or square needs its own fact: that a grid has rows does not make any row the right one."""
    told = {c for c in claims(facts, True) if not re.match('row:|col:|at:', c)}
    return sorted(claims(reply) - told - claims(comment, True) - set(true))
