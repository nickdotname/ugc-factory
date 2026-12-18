"""The month race, decided before anything is drawn (style `months`, algorithm.races): 12 roaches, one a month, run
down a kitchen floor; 10 traps, each landing on a beat, take 11 of them (one trap takes two); the last one left wins.
Pure Python: the Blender process (render.py) and the overlay (studio/months_video.py) both read the same plan.

Units are metres-ish on the floor: x across (-1.4 .. 1.4), y along the run, z up. Times in seconds from the start."""
import math, random

MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
LONG = ['JANUARY', 'FEBRUARY', 'MARCH', 'APRIL', 'MAY', 'JUNE', 'JULY', 'AUGUST', 'SEPTEMBER', 'OCTOBER', 'NOVEMBER', 'DECEMBER']
COLOURS = [(150, 200, 255), (255, 140, 200), (120, 220, 110), (255, 170, 60), (200, 240, 90), (240, 140, 70),
           (240, 80, 70), (230, 110, 230), (70, 220, 210), (170, 120, 255), (90, 140, 255), (240, 240, 240)]
TRAPS = {  # kind: what the log says
    'swatter': 'SWATTED FLAT', 'glue': 'STUCK IN GLUE', 'vacuum': 'VACUUMED UP', 'mousetrap': 'MOUSETRAPPED',
    'pin': 'ROLLED FLAT', 'orange': 'BOWLED OVER', 'toast': 'FLATTENED BY TOAST', 'spray': 'BUG-SPRAYED',
    'glass': 'CAUGHT IN A GLASS', 'cat': 'SNATCHED BY THE CAT',
}
NICE = {'swatter': 'FLY SWATTER', 'glue': 'GLUE TRAP', 'vacuum': 'VACUUM', 'mousetrap': 'MOUSETRAP', 'pin': 'ROLLING PIN',
        'orange': 'ROLLING ORANGE', 'toast': 'FALLING TOAST', 'spray': 'BUG SPRAY', 'glass': 'DROPPED GLASS', 'cat': 'THE CAT'}
GO = 2.0                       # the start: a title card, 3-2-1, GO at 2 s
SPEED = 1.15                   # metres a second


def plan(seed, beat_times, total):
    """beat_times: seconds (from the video's start) of every beat; total: the video's length."""
    r = random.Random(seed * 1009 + 17)
    winner = r.randrange(12)
    kinds = list(TRAPS); r.shuffle(kinds)
    # trap times: on beats, spread from ~3.5 s to ~4 s before the end, the double one not first
    usable = [t for t in beat_times if GO + 1.5 <= t <= total - 4.5]
    picks = [usable[int(round(k * (len(usable) - 1) / 9))] for k in range(10)]
    double = r.randrange(2, 9)
    alive = [i for i in range(12) if i != winner]; r.shuffle(alive)
    events = []
    for k, (kind, t) in enumerate(zip(kinds, picks)):
        n = 2 if k == double else 1
        vic = [alive.pop() for _ in range(n)]
        events.append(dict(k=k, kind=kind, t=t, victims=vic, says=TRAPS[kind], name=NICE[kind]))
    # each roach's run: a speed that wanders, a lane that wanders; victims stop at their trap
    roaches = []
    for i in range(12):
        lane = -1.6 + 3.2 * (i + 0.5) / 12 + r.uniform(-0.06, 0.06)
        ph = [r.uniform(0, 6.28) for _ in range(4)]
        sp = SPEED * r.uniform(0.94, 1.06)
        die = next((e for e in events if i in e['victims']), None)
        roaches.append(dict(i=i, month=MONTHS[i], colour=COLOURS[i], lane=lane, ph=ph, speed=sp,
                            dies=die['t'] if die else None, kind=die['kind'] if die else None))
    # where each victim is when its trap lands: the trap is put there
    for e in events:
        e['at'] = [pos(roaches[v], e['t']) for v in e['victims']]
    return dict(seed=seed, winner=winner, events=events, roaches=roaches, total=total, go=GO)


def pos(rc, t):
    """(x, y, heading) of a roach at time t; stopped (still) after it dies."""
    if rc.get('dies') is not None: t = min(t, rc['dies'])
    run = max(0.0, t - GO)
    a, b, c, d = rc['ph']
    y = rc['speed'] * run + 0.22 * math.sin(0.9 * run + a) - 0.22 * math.sin(a) + 0.12 * math.sin(2.3 * run + b) - 0.12 * math.sin(b)
    x = rc['lane'] + 0.16 * math.sin(0.7 * run + c) * min(1, run) + 0.06 * math.sin(2.9 * run + d) * min(1, run)
    dx = 0.16 * 0.7 * math.cos(0.7 * run + c) + 0.06 * 2.9 * math.cos(2.9 * run + d)
    dy = rc['speed'] + 0.22 * 0.9 * math.cos(0.9 * run + a) + 0.12 * 2.3 * math.cos(2.3 * run + b)
    head = math.atan2(dx * min(1, run), dy) if run > 0 else 0.0
    return (x, y, head)


def alive_at(P, t):
    return [rc['i'] for rc in P['roaches'] if rc['dies'] is None or t < rc['dies']]
