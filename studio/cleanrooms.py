"""The places of the clean-up races (algorithm.races: `vacuum`, `mower`, `plow`) and who races where. No numpy: studio/nightly.py reads it too.

PLACES[style][place] = the things to go round, (x, y, w, h, kind) in cells of a 48 x 46 floor.
cleanraces.json (written by `python studio/vacuum_video.py --table`) lists, for every place, the line-ups worth showing, each really run:
[winner, runner-up, the other two, dock, steps, the runner-up's share of the floor when the winner is done, how many spots it missed]."""
import datetime, json, os, random

GW, GH = 48, 46
PLACES = {
    'vacuum': {
        'living': [(0, 8, 9, 22, 'sofa'), (17, 12, 13, 11, 'table'), (40, 0, 8, 7, 'plant'), (31, 38, 17, 8, 'tv')],
        'bedroom': [(14, 0, 21, 21, 'bed'), (0, 0, 7, 7, 'box'), (42, 26, 6, 16, 'box')],
        'kitchen': [(0, 0, 48, 6, 'box'), (16, 18, 16, 12, 'table'), (0, 36, 8, 10, 'box')],
        'hall': [(0, 0, 10, 8, 'plant'), (38, 0, 10, 8, 'plant')],
        'office': [(26, 0, 22, 9, 'tv'), (0, 0, 7, 22, 'box'), (26, 24, 8, 8, 'plant')],
        'studio': [(0, 0, 18, 17, 'bed'), (39, 14, 9, 18, 'sofa'), (18, 28, 9, 9, 'table')],
        # 2026-12-24, after 484K views in 15 hours: messier homes, each with its own floor and its own mess (vacuum_video.LOOK)
        'kids': [(0, 0, 15, 22, 'kidbed'), (33, 0, 15, 7, 'shelf'), (30, 24, 10, 10, 'roundtable')],
        'party': [(0, 0, 25, 8, 'sofah'), (15, 21, 18, 9, 'bar'), (40, 0, 8, 10, 'speaker'), (40, 36, 8, 10, 'speaker')],
        'pets': [(0, 0, 13, 11, 'petbed'), (37, 14, 11, 20, 'sofar'), (17, 26, 10, 10, 'cattree')],
        'salon': [(0, 0, 48, 5, 'mirrors'), (8, 14, 8, 8, 'chair'), (25, 14, 8, 8, 'chair'), (0, 37, 13, 9, 'basin')],
        'workshop': [(0, 0, 31, 8, 'bench'), (18, 21, 13, 12, 'saw'), (41, 20, 7, 18, 'planks')],
        'flour': [(0, 0, 48, 6, 'counter'), (13, 18, 21, 10, 'island'), (40, 34, 8, 12, 'fridge')]},
    'mower': {
        'garden': [(29, 7, 11, 11, 'pond'), (8, 25, 9, 9, 'tree'), (0, 0, 11, 9, 'shed')],
        'pool': [(16, 13, 18, 14, 'pool'), (0, 0, 9, 14, 'deck')],
        'orchard': [(9, 9, 7, 7, 'tree'), (31, 9, 7, 7, 'tree'), (9, 28, 7, 7, 'tree'), (31, 28, 7, 7, 'tree')],
        'playground': [(0, 0, 16, 12, 'sand'), (27, 20, 12, 10, 'trampoline')],
        'cottage': [(12, 0, 24, 13, 'house'), (0, 30, 8, 16, 'flowers'), (40, 30, 8, 16, 'flowers')],
        'campsite': [(7, 8, 13, 10, 'tent'), (30, 24, 10, 10, 'tree'), (38, 0, 10, 9, 'shed')]},
    'plow': {
        'parking': [(10, 10, 7, 11, 'car'), (31, 10, 7, 11, 'car'), (19, 29, 12, 7, 'island')],
        'streets': [(8, 8, 12, 11, 'roof'), (28, 8, 12, 11, 'roof'), (8, 27, 12, 11, 'roof'), (28, 27, 12, 11, 'roof')],
        'shop': [(0, 0, 48, 8, 'store'), (12, 18, 7, 11, 'car'), (30, 26, 7, 11, 'car')],
        'school': [(0, 0, 21, 14, 'roof'), (34, 21, 7, 14, 'bus')],
        'fuel': [(12, 15, 24, 11, 'canopy'), (0, 36, 12, 10, 'store')],
        'square': [(17, 16, 14, 13, 'fountain'), (0, 0, 9, 9, 'roof'), (39, 37, 9, 9, 'roof')]}}
# the plans' names: a key of its own per plan, the same three words of idea in every race
NAMES = {'bounce': 'Random bounce', 'spiral': 'Spiral', 'nearest': 'Nearest dirt', 'edges': 'Follow the edge', 'rows': 'Mapped rows', 'greedy': 'Dirtiest first'}
WORDS = {'mower': {'nearest': 'Nearest grass', 'greedy': 'Longest grass'}, 'plow': {'nearest': 'Nearest snow', 'greedy': 'Deepest snow'}}
WEEK = 7


def name(style, plan): return WORDS.get(style, {}).get(plan) or NAMES[plan]


def races(style, place=None):
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cleanraces.json'), encoding='utf-8') as fh: t = json.load(fh)[style]
    return t if place is None else t[place]


def menu_of(style, menu):
    """The renderer's menu before it has recorded one: every place."""
    return dict(menu, room=sorted(PLACES[style]))


def key(race): return '+'.join(sorted(race[:2] + race[2]))


def fresh(style, kn, entries, today, seed):
    """kn with who wins and who races chosen for its room: never a line-up this room had within a week, and another winner than the page's
    last video of the style if the room allows it. `entries`: recipes.json nightly, oldest first, tonight's added."""
    r = random.Random(seed); all_ = races(style, kn['room']); since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=WEEK)).isoformat()
    mine = [e for e in entries if e.get('style') == style]
    shown = set()
    for e in mine:
        if (e.get('knobs') or {}).get('room') == kn['room'] and str(e.get('date') or today) > since:
            k = e['knobs'].get('lineup') or (e['knobs'].get('order') or '').replace('-', '+')
            shown.add('+'.join(sorted(k.split('+'))))
    left = [x for x in all_ if key(x) not in shown]
    if not left: return None                                                                    # one video fewer, not the same race again
    last = next(((e.get('knobs') or {}).get('winner') or (e.get('plan') or {}).get('winner') for e in reversed(mine)), None)
    other = [x for x in left if x[0] != last] or left
    win = r.choice(sorted({x[0] for x in other})); pick = r.choice([x for x in other if x[0] == win])
    return dict({k: v for k, v in kn.items() if k not in ('order', 'dock')}, winner=win, lineup=key(pick))
