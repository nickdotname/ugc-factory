"""Raise a creature (@digital.petri.dish, style `creature`): it hatches on day 1, small, unnamed and hungry, and from then on it eats whatever the
top comment says, and is changed by it for good. No numpy: the things, the body, the words and the state. studio/creature_video.py draws it.

The state is campaigns/petri_dish/creature.json: one entry a day, in order, with what it ate. The body is never stored: `body(meals)` works it out
from the meals, so any run of comments gives one consistent creature and a day can be made again. As with the Vacuum League, a day counts once it
has been POSTED (its outbox record says published); the next one is not made before that.

The comment is picked by a person, who reads the top comment under the last day's post and hands it in:

    python studio/creature.py feed "a whole pizza"                 # onto the last posted day; prints what will happen
    python studio/creature.py feed "my ex" --group heavy           # the group can be set when the guess is a bad one
    python studio/creature.py try "a tuba"                         # only says what it would do

The video quotes it as 'Top comment: ...', with no username, so hand in the real top comment and nothing else. A comment is drawn as letters if it
is not one of THINGS. Nothing handed in WAIT_H after the post: it chooses for itself, and the video says that no comment was picked."""
import datetime as dt, difflib, glob, json, os, random, re, sys, unicodedata, zlib

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
CAMP, WAIT_H, LONGEST = 'petri_dish', 6, 32

# What a body is on day 1: butter yellow jelly, two eyes, two little arms, two feelers. Every number is drawn (creature_video.py draw_nub).
START = dict(color=(1.0, .74, .30), size=1.0, fat=0.0, glow=0.0, horns=0, spikes=0, legs=0, eyes=2, eye=1.0, tail=1.0, spots=0.0, stripes=0.0, fins=0.0, frills=0.0, stars=0.0, puffs=0, clear=0.0, metal=0.0, leaves=0, ears=0.0, zoom=1.0, cap=0)
GROW, BIGGEST = 1.02, 1.35                            # it grows a little a day whatever it eats, up to what fits the dish

# A change: what it does to the body, how far it can go, and what the video says (the first time, and again).
CHANGES = {
    'horns': (2, 4, 'It grew horns.', 'It grew more horns.'), 'spikes': (5, 10, 'It got spiky.', 'It got even spikier.'), 'legs': (1, 3, 'It grew legs.', 'It grew more legs.'),
    'eyes': (2, 4, 'It grew two more eyes.', ''), 'eye': (.36, 1.36, 'Its eyes got huge.', ''), 'tail': (.6, 2.2, 'Its tail got longer.', 'Its tail got even longer.'),
    'spots': (1.0, 1.0, 'It has spots now.', ''), 'stripes': (1.0, 1.0, 'It has stripes now.', ''), 'fins': (1.0, 1.0, 'It grew fins.', ''), 'frills': (1.0, 1.0, 'It grew pink frills.', ''),
    'stars': (1.0, 1.0, 'It sparkles now.', ''), 'glow': (1.0, 1.0, 'It glows now.', ''), 'puffs': (5, 5, 'Its head popped.', ''), 'clear': (.6, .6, 'It went see-through.', ''),
    'metal': (1.0, 1.0, 'It turned to metal.', ''), 'leaves': (3, 6, 'It is sprouting.', 'It is sprouting more.'), 'ears': (1.0, 1.0, 'It grew ears.', ''), 'fat': (.5, 1.0, 'It got very round.', 'It got even rounder.'),
    'zoom': (.5, 1.5, 'It cannot sit still.', '')}
SPARE = ['eyes', 'legs', 'spots', 'tail', 'stripes', 'fins', 'ears', 'horns', 'stars', 'frills', 'spikes', 'leaves', 'fat', 'eye', 'puffs', 'glow', 'zoom']      # when a thing's own changes are used up
HUES = {'moon': (.70, .76, .95), 'red': (1.0, .20, .12), 'orange': (1.0, .52, .10), 'yellow': (1.0, .86, .14), 'green': (.30, .82, .24), 'mint': (.24, .95, .64), 'blue': (.20, .42, 1.0), 'purple': (.62, .28, .95), 'pink': (1.0, .42, .66), 'white': (.96, .93, .92), 'brown': (.60, .36, .20), 'grey': (.62, .66, .74)}

# group: (what it does, best first; colour or None; words that belong to it)
GROUPS = {
    'spicy':  (['horns', 'spikes', 'zoom'], 'red', 'spicy hot chili chilli jalapeno sriracha tabasco curry salsa wasabi garlic onion ginger mustard kimchi fire lava dragon cinnamon ghost reaper takis'),
    'metal':  (['metal', 'horns', 'spikes'], 'grey', 'metal iron steel gold silver copper robot spoon fork sword nail screw bolt chain magnet coin money key wrench tool toaster fridge phone laptop computer keyboard scissors ring crown trophy'),
    'sweet':  (['stars', 'frills', 'spots'], 'pink', 'sweet sugar candy chocolate cake cookie donut doughnut icecream cupcake honey syrup jam gum lollipop brownie pie pancake waffle pudding jelly gummy fruit berry cherry apple banana grape peach melon watermelon strawberry raspberry mango pineapple'),
    'light':  (['glow', 'stars', 'eye'], 'mint', 'light bulb lamp torch candle sun moon star lightning electricity neon laser glow firefly rainbow sunshine planet galaxy universe space comet saturn mars disco'),
    'water':  (['fins', 'clear', 'tail'], 'blue', 'water rain ice snow ocean sea river lake wave fish shark whale dolphin octopus squid shrimp crab lobster sushi seaweed kelp algae boat duck soup tea juice milk soda bubble glass'),
    'music':  (['ears', 'zoom', 'stripes'], 'purple', 'music song drum guitar bass piano violin trumpet tuba saxophone flute bell speaker headphones microphone radio vinyl record cassette synth ukulele banjo harp album band beat'),
    'plants': (['leaves', 'tail', 'frills'], 'green', 'plant tree leaf leaves flower rose tulip grass bush moss cactus lettuce salad spinach broccoli kale cabbage cucumber pickle carrot potato mushroom corn tomato avocado bean sprout seed forest garden vegetable veggie bamboo'),
    'heavy':  (['fat', 'legs', 'stripes'], 'purple', 'heavy rock stone brick anvil boulder mountain house building car truck tractor bus train plane tank ship elephant hippo rhino whale couch piano bowling concrete dumbbell gym homework loans loan rent taxes tax bills debt job school exam math ex'),
    'tiny':   (['eyes', 'spots', 'legs'], None, 'tiny small little pea ant bug fly bee ladybug spider mouse crumb rice sand dust atom germ bacteria blueberry popcorn button bead marble lego dot coffee'),
    'soft':   (['puffs', 'fat', 'clear'], 'white', 'soft fluffy marshmallow pillow cloud cotton sock blanket sweater hoodie teddy bear cat kitten dog puppy bunny rabbit sheep wool feather sponge tofu bread dough hug love friend'),
    'meals':  (['legs', 'tail', 'spikes', 'eye'], 'orange', 'food pizza burger hamburger cheeseburger noodle noodles pasta spaghetti ramen taco burrito cheese egg sandwich hotdog fries chicken steak bacon sausage nugget nuggets meat lasagna rice breakfast lunch dinner snack chip chips lemon lime orange')}

# The things with a picture of their own: name: (group, the change it tries first, its colour or None, other names)
THINGS = {
    'hot pepper': ('spicy', 'horns', 'red', 'pepper chili chilli jalapeno'), 'hot sauce': ('spicy', 'zoom', 'red', 'sriracha tabasco'), 'garlic': ('spicy', 'spikes', 'white', ''), 'onion': ('spicy', 'eye', 'purple', ''),
    'kid': ('meals', 'legs', None, 'child boy toddler'),          # swallowed whole, waves from inside, comes out again without his hat (creature_video.py)
    'spoon': ('metal', 'metal', 'grey', ''), 'key': ('metal', 'horns', 'yellow', 'keys'), 'magnet': ('metal', 'horns', 'red', 'magnets'), 'coin': ('metal', 'metal', 'yellow', 'coins money gold'),
    'donut': ('sweet', 'spots', 'pink', 'doughnut'), 'candy': ('sweet', 'stripes', 'pink', 'candies sweets'), 'ice cream': ('sweet', 'frills', 'pink', 'icecream gelato'), 'strawberry': ('sweet', 'frills', 'pink', 'strawberries'), 'cherry': ('sweet', 'eyes', 'red', 'cherries'),
    'light bulb': ('light', 'glow', 'yellow', 'lightbulb bulb lamp'), 'moon': ('light', 'glow', 'white', ''), 'whole moon': ('light', 'glow', 'moon', ''), 'candle': ('light', 'glow', 'orange', ''), 'star': ('light', 'stars', 'yellow', 'stars'),
    'ice cube': ('water', 'clear', None, 'ice'), 'water': ('water', 'clear', 'blue', 'raindrop'), 'fish': ('water', 'fins', 'orange', 'goldfish'), 'kelp': ('water', 'fins', 'green', 'seaweed'), 'algae': ('water', 'glow', 'mint', ''),
    'drum': ('music', 'ears', 'red', 'drums'), 'guitar': ('music', 'stripes', 'orange', ''), 'bell': ('music', 'ears', 'yellow', 'bells'), 'headphones': ('music', 'ears', 'purple', 'earphones'),
    'carrot': ('plants', 'eye', 'orange', 'carrots'), 'potato': ('plants', 'eyes', 'brown', 'potatoes'), 'mushroom': ('plants', 'spots', 'red', 'mushrooms'), 'flower': ('plants', 'frills', 'pink', 'flowers daisy'), 'cactus': ('plants', 'spikes', 'green', ''),
    'rock': ('heavy', 'fat', 'grey', 'stone rocks'), 'brick': ('heavy', 'fat', 'red', 'bricks'), 'bowling ball': ('heavy', 'fat', 'purple', ''), 'car': ('heavy', 'zoom', 'blue', ''),
    'coffee bean': ('tiny', 'zoom', 'brown', 'coffee espresso'), 'pea': ('tiny', 'eyes', 'green', 'peas'), 'blueberry': ('tiny', 'spots', 'blue', 'blueberries'), 'popcorn': ('tiny', 'puffs', None, ''),
    'marshmallow': ('soft', 'fat', 'white', 'marshmallows'), 'pillow': ('soft', 'fat', 'white', ''), 'sock': ('soft', 'stripes', 'blue', 'socks'), 'cloud': ('soft', 'puffs', 'white', 'clouds'),
    'pizza': ('meals', 'legs', 'orange', ''), 'burger': ('meals', 'fat', 'brown', 'hamburger cheeseburger'), 'noodles': ('meals', 'tail', 'yellow', 'noodle ramen spaghetti pasta'), 'cheese': ('meals', 'spots', 'yellow', ''), 'egg': ('meals', 'eyes', 'white', 'eggs'), 'lemon': ('meals', 'spikes', 'yellow', 'lemons'), 'beetroot': ('plants', 'stripes', 'purple', 'beet beets')}


# ---------------------------------------------------------------- the words

class Unusable(ValueError): pass


_BAD = re.compile(r"(?:fuck|shit|cunt|bitch|nigg|fag+(?:ot)?\b|retard|rape|porn|penis|dick\b|cock\b|pussy|vagina|\bcum\b|\btits?\b|boob|\bsex|\bnaz|hitler|suicid|kill (?:your|my|him|her)self|\bkys\b|cocaine|heroin|\bmeth\b)", re.I)
_LEAD = re.compile(r"^(?:(?:please|pls|plz|ok|okay|so|just|feed|give|let|make|it|him|her|them|eat|eats|should|must|needs?|to|have|has|try|some|an?|the|whole|entire|one|with|day|i say|i think|definitely|maybe|top comment)\b[\s:,]*)+", re.I)
_TAIL = re.compile(r"[\s,]*\b(?:please|pls|plz|lol|lmao|haha+|next|first|tomorrow|today|now|bro|fr)\b[\s.!?]*$", re.I)


def clean(text):
    """A comment as it may be shown: plain letters and simple signs, one line, at most LONGEST long. Raises Unusable with the reason."""
    t = unicodedata.normalize('NFKC', str(text or '')).replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '').replace('\u201d', '').replace('"', '')
    if re.search(r'@\s*\w|https?:|www\.|\w\.(?:com|net|org|io|me)\b', t, re.I): raise Unusable('it names an account or a site')
    if re.search(r'\d{5,}|\d[\d\s().-]{6,}\d', t): raise Unusable('it holds a long number')
    if _BAD.search(t) or _BAD.search(re.sub(r'[\W_]+', '', t.lower().translate(str.maketrans('013457$!', 'oieastsi')))): raise Unusable('not on this page')
    if any(unicodedata.category(c)[0] == 'L' and not (c.isascii() or '\u00c0' <= c <= '\u017f') for c in t): raise Unusable('letters the font does not have')
    t = ''.join(c if c.isascii() and (c.isalnum() or c in " '-!?.,&") or '\u00c0' <= c <= '\u017f' else ' ' for c in t); t = re.sub(r"([!?.,'&-])\1+", r'\1', ' '.join(t.split())).strip(" ,-.&'")
    if not re.search(r'[^\W\d_]', t): raise Unusable('no words in it')
    if len(t) > LONGEST: raise Unusable('longer than %d letters: hand in a shorter one, never a changed one' % LONGEST)
    return t


def object_of(comment):
    """The thing inside the comment: 'feed it a whole tractor lol' -> 'tractor'."""
    t = comment; old = None
    while old != t: old = t; t = _TAIL.sub('', t)
    t = _LEAD.sub('', t).strip(" !?.,'"); return t.lower() or comment.lower()


_NAMES = {w: n for n, (_, _, _, more) in THINGS.items() for w in [n, *more.split()]}
_WORDS = {w: g for g, (_, _, words) in reversed(list(GROUPS.items())) for w in words.split()}


NIGHT = {'whole moon': 'It is the moon now.'}               # who eats this puts the light out, and is the light (creature_video.py)


def meal(comment, group=None):
    """A comment as a meal: dict(said, name, thing or None, group). `thing` has a picture; without one it comes in as its letters. How the group was
    found is in `by`: thing, word, spelling, or guess (nothing near: the same one every time for the same word; look at it, and set --group)."""
    said = clean(comment); name = object_of(said); w = re.findall(r"[^\W\d_]+", name)
    if group and group not in GROUPS: raise Unusable('no group %s: %s' % (group, ', '.join(GROUPS)))
    spans = [(' '.join(w[i:j])) for n in (2, 1) for i in range(len(w) - n, -1, -1) for j in (i + n,)]
    # a picture only when it is what the comment asks for ('two pizzas', not 'a pizza oven' and not 'my old car keys and a sofa')
    small = {'my', 'your', 'our', 'his', 'her', 'big', 'giant', 'huge', 'tiny', 'small', 'little', 'hot', 'cold', 'old', 'new', 'raw', 'two', 'three', 'ten', 'hundred', 'thousand', 'million', 'of', 'a', 'slice', 'piece', 'bowl', 'bag', 'box', 'cup', 'pile', 'red', 'green', 'blue', 'super', 'very', 'really', 'more', 'spicy'}
    rest = ' '.join(w[next((k for k, x in enumerate(w) if x not in small), max(0, len(w) - 1)):]); hit = next((_NAMES[x] for x in (name, rest, rest[:-1] if rest.endswith('s') else rest) if x in _NAMES), None)
    if hit == 'moon' and re.search(r'\b(?:whole|entire|full)\b', said, re.I): hit = 'whole moon'
    if hit: return dict(said=said, name=name, thing=hit, group=group or THINGS[hit][0], by='thing')
    by = 'word'; g = next((_WORDS[k] for x in spans for k in (x.replace(' ', ''), x.replace(' ', '')[:-1] if x.endswith('s') else x) if k in _WORDS), None) or next((THINGS[_NAMES[x]][0] for x in spans if x in _NAMES), None)
    if not g:
        by = 'spelling'; near = next((m[0] for x in reversed(w) if len(x) > 3 for m in [difflib.get_close_matches(x, list(_WORDS), 1, .85)] if m), None); g = _WORDS.get(near)
    if not g: by = 'guess'; g = sorted(GROUPS)[zlib.crc32(name.encode()) % len(GROUPS)]
    return dict(said=said, name=name, thing=None, group=group or g, by='set' if group else by)


# ---------------------------------------------------------------- the body

def eat(b, m):
    """(the body after one meal, what the video says it did). Every meal changes something you can see: what the thing does, else what its group
    does, else a change it has not had yet, else its colour."""
    if m.get('thing') == 'kid': return dict(b, size=round(min(BIGGEST, b['size'] * GROW), 4), cap=1), 'It kept the hat.'
    does, hue, _ = GROUPS[m['group']]; first = [THINGS[m['thing']][1]] if m.get('thing') else []; hue = THINGS[m['thing']][2] if m.get('thing') else hue
    out = dict(b, size=round(min(BIGGEST, b['size'] * GROW), 4)); k = next((k for k in first + does + SPARE if b[k] < CHANGES[k][1] - 1e-6), None)
    if hue is None and k == 'zoom': k = None                                  # a change of pace alone cannot be seen in a still
    if k is None:                                                             # nothing left to grow: the furthest colour from the one it has
        far = lambda h: sum((x - y) ** 2 for x, y in zip(HUES[h], b['color'])); hue = hue if hue and far(hue) > .25 else max(HUES, key=far)
    says = 'It turned %s.' % hue
    if k: step, cap, once, again = CHANGES[k]; out[k] = min(cap, round(b[k] + step, 4)); says = again if again and b[k] > START[k] else once
    if m.get('thing') in NIGHT: says = NIGHT[m['thing']]; out['spots'] = 1.0
    if hue: out['color'] = tuple(round(x + (y - x) * .78, 4) for x, y in zip(b['color'], HUES[hue]))
    return out, says


def body(meals):
    b = dict(START)
    for m in meals: b = eat(b, m)[0]
    return b


# ---------------------------------------------------------------- the state

def waiting(state):
    d = state['days']; return d[-1] if d and not d[-1].get('posted') else None


def meals(state): return [d['meal'] for d in state['days'] if d['meal']]


def own_choice(day, before):
    """What it takes when no comment was picked: something with a picture that it has not had, by a die fixed by the day."""
    had = {m.get('thing') for m in before}; t = random.Random('creature day %d' % day).choice([x for x in sorted(THINGS) if x not in had] or sorted(THINGS)); return dict(said=None, name=t, thing=t, group=THINGS[t][0], by='itself')


def _when(s): return dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))


def coming(state, now=None):
    """The next day, or None: the last one is not posted, or nothing was handed in and it has not been up WAIT_H hours."""
    days = state['days']
    if not days: return dict(day=1, meal=None, before=[])
    x = days[-1]
    if waiting(state): return None
    m = x.get('fed'); before = meals(state)
    if not m:
        if ((now or dt.datetime.now(dt.timezone.utc)) - _when(x['posted'])).total_seconds() < WAIT_H * 3600: return None
        m = own_choice(x['day'] + 1, before)
    return dict(day=x['day'] + 1, meal=m, before=before)


def _read(p, empty):
    if not os.path.exists(p): return empty
    with open(p, encoding='utf-8') as fh: return json.load(fh)


def path_of(repo, camp=CAMP): return os.path.join(repo, 'campaigns', camp, 'creature.json')


def _write(path, state):
    with open(path, 'w', encoding='utf-8') as fh: json.dump(state, fh, indent=1, ensure_ascii=False)


def sync(repo, camp, nightly):
    """creature.json brought up to date with what was made (recipes.json `nightly`) and what was posted (the outbox). As vacuumleague.sync."""
    d = os.path.join(repo, 'campaigns', camp); path = path_of(repo, camp); state = _read(path, dict(days=[])); old = json.dumps(state)
    have = {x['file'] for x in state['days']}
    for e in nightly:
        x = (e.get('plan') or {}).get('creature')
        if e.get('style') != 'creature' or not x or not e.get('clip') or e['file'] in have or e['file'] in state.get('void', []): continue
        if not waiting(state) and x['day'] == len(state['days']) + 1: state['days'].append(dict(day=x['day'], meal=x['meal'], file=e['file'], creative=e['creative'], clip=e['clip'], made=e['date'], posted=None))
    w = waiting(state)
    if w:
        ids = [h['item_id'] for h in _read(os.path.join(d, 'history.json'), {}).get('entries', []) if h.get('creative') == w['creative'] and h.get('hook') == w['clip']]
        for f in glob.glob(os.path.join(repo, 'outbox', '*.json')) if ids else []:
            o = _read(f, {})
            if o.get('status') == 'published' and any(i in str(o.get('video_url')) for i in ids): w['posted'] = o.get('published_at'); w['post'] = o.get('id')
        gone = {i['id'] for i in _read(os.path.join(d, 'queue.json'), {}).get('items', []) if i.get('status') == 'cancelled'}
        if not w['posted'] and ids and set(ids) <= gone: state['days'].pop(); state.setdefault('void', []).append(w['file'])     # booked, then cancelled: that day is made again (same meal)
    if json.dumps(state) != old or not os.path.exists(path): _write(path, state)
    return state


def feed(repo, comment, group=None, camp=CAMP):
    """Hand in the top comment under the last posted day. Returns the meal."""
    m = meal(comment, group); state = sync(repo, camp, _read(os.path.join(repo, 'campaigns', camp, 'recipes.json'), {}).get('nightly', []))
    if not state['days']: raise Unusable('day 1 has not been made')
    if waiting(state): raise Unusable('day %d is not posted yet, so it has no top comment' % state['days'][-1]['day'])
    state['days'][-1]['fed'] = m; _write(path_of(repo, camp), state); return m


def main(argv):
    import argparse
    p = argparse.ArgumentParser(); p.add_argument('do', choices=['feed', 'try']); p.add_argument('comment'); p.add_argument('--group', choices=sorted(GROUPS)); a = p.parse_args(argv)
    try: m = feed(REPO, a.comment, a.group) if a.do == 'feed' else meal(a.comment, a.group)
    except Unusable as e: sys.exit('not usable: %s' % e)
    print('Top comment: "%s" -> %s, group %s (%s)%s' % (m['said'], 'picture of ' + m['thing'] if m['thing'] else 'its letters: ' + m['name'], m['group'], m['by'], '. Nothing near it: look at the group, set --group if it is a bad one' if m['by'] == 'guess' else ''))
    print(eat(body(meals(_read(path_of(REPO), dict(days=[])))), m)[1])


if __name__ == '__main__': main(sys.argv[1:])
