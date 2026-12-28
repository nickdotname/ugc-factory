"""Vacuum League (@algorithm.races, style `league`): the same four robot vacuums, a new room every race, seven races, a final. No numpy.

What is fixed before anybody races: who they are, the order of the rooms, the dock, and the dice the two random ones roll (all from the season's
and the day's number, here). What is not: the results. studio/league_video.py runs the race; whoever is first is first. Rendering a day again, or
on another song, gives the same result.

The state is campaigns/algo_races/league.json: one entry a race, in order. A race counts once it has been POSTED (its outbox record says
published), and the next one is not made before that, so the table on screen is always the table of the races people could have seen.
Follow the edge is not in it: it won 30 of 36 trial runs (12 rooms, 3 docks), so there was no league with it. Atlas and Grubby are close, and so
are Bumper and Dizzy."""
import glob, json, os, random
from cleanrooms import PLACES

TEAM = {   # plan: (name, colour); where they stand on screen never changes
    'rows': ('Atlas', (90, 168, 255)), 'greedy': ('Grubby', (255, 170, 60)), 'bounce': ('Bumper', (255, 88, 210)), 'spiral': ('Dizzy', (60, 240, 176))}
IDEA = {'rows': 'mapped rows', 'greedy': 'dirtiest first', 'bounce': 'random bounce', 'spiral': 'spiral'}
POINTS = (3, 2, 1, 0); DAYS = 7; FINAL = 2                 # points per finish; races in a season; the last one counts double


def race_of(season, day):
    """Where race `day` of a season is run. Every room of two seasons is a different one until all have been used."""
    rooms = sorted(PLACES['vacuum']); k = (season - 1) * DAYS + day - 1; lap = k // len(rooms); random.Random('rooms %d' % lap).shuffle(rooms)
    r = random.Random('season %d day %d' % (season, day)); return dict(season=season, day=day, room=rooms[k % len(rooms)], dock=r.choice(['left', 'middle', 'right']), dice=r.randrange(10 ** 6))


def points(cells, day):
    """Cells cleaned when the first one was done -> points. Level is level: both get the better place's points."""
    return {p: POINTS[sum(v > c for v in cells.values())] * (FINAL if day == DAYS else 1) for p, c in cells.items()}


def table(races):
    """[(plan, points, races won)], best first. `races`: the season's, each with points and cells. Level on points: more wins, then more floor."""
    t = {p: [0, 0, 0] for p in TEAM}
    for x in races:
        top = max(x['cells'].values())
        for p in TEAM: t[p][0] += x['points'][p]; t[p][1] += x['cells'][p] == top; t[p][2] += x['cells'][p]
    return [(p, v[0], v[1]) for p, v in sorted(t.items(), key=lambda q: (-q[1][0], -q[1][1], -q[1][2], list(TEAM).index(q[0])))]


def posted(state, season): return [x for x in state['races'] if x['season'] == season and x.get('posted')]


def waiting(state): return state['races'][-1] if state['races'] and not state['races'][-1].get('posted') else None


def coming(state):
    """The next race and the season's posted ones before it, or None while the last one has not gone out."""
    if waiting(state): return None
    last = state['races'][-1] if state['races'] else dict(season=1, day=0); s, d = (last['season'], last['day'] + 1) if last['day'] < DAYS else (last['season'] + 1, 1)
    return dict(race_of(s, d), before=[{k: x[k] for k in ('day', 'points', 'cells')} for x in posted(state, s)])


def _read(p, empty):
    if not os.path.exists(p): return empty
    with open(p, encoding='utf-8') as fh: return json.load(fh)


def sync(repo, camp, nightly):
    """league.json brought up to date with what was made (recipes.json `nightly`) and what was posted (the outbox), and written. Called by nightly.py."""
    d = os.path.join(repo, 'campaigns', camp); path = os.path.join(d, 'league.json'); state = _read(path, dict(races=[])); old = json.dumps(state)
    have = {x['file'] for x in state['races']}
    for e in nightly:                                       # made and in the library, in the order they were made
        x = (e.get('plan') or {}).get('league')
        if e.get('style') != 'league' or not x or not e.get('clip') or e['file'] in have or e['file'] in state.get('void', []): continue
        w = waiting(state); due = None if w else coming(state)
        if due and (due['season'], due['day']) == (x['season'], x['day']): state['races'].append(dict({k: x[k] for k in ('season', 'day', 'room', 'dock', 'cells', 'points')}, file=e['file'], creative=e['creative'], clip=e['clip'], made=e['date'], posted=None))
    w = waiting(state)
    if w:
        ids = [h['item_id'] for h in _read(os.path.join(d, 'history.json'), {}).get('entries', []) if h.get('creative') == w['creative'] and h.get('hook') == w['clip']]
        for f in glob.glob(os.path.join(repo, 'outbox', '*.json')) if ids else []:
            o = _read(f, {})
            if o.get('status') == 'published' and any(i in str(o.get('video_url')) for i in ids): w['posted'] = o.get('published_at'); w['post'] = o.get('id')
        gone = {i['id'] for i in _read(os.path.join(d, 'queue.json'), {}).get('items', []) if i.get('status') == 'cancelled'}
        if not w['posted'] and ids and set(ids) <= gone: state['races'].pop(); state.setdefault('void', []).append(w['file'])          # booked, then cancelled: that day is made again (same result)
    if json.dumps(state) != old or not os.path.exists(path):
        with open(path, 'w', encoding='utf-8') as fh: json.dump(state, fh, indent=1)
    return state
