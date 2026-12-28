"""Boarding a plane, really run: 12 rows of four seats, one aisle, 48 people, the same 48 people and bags for every method. Behind `boarding`
(boarding_video.py).

  back    the back rows first, four rows at a time ("rows 9 to 12, please"), nobody sorted inside a group
  window  window seats first, then the middle ones, then the aisle
  mixed   no order: everybody at once, each with a seat number
  any     no seat numbers: people walk in and take a seat they like (window or aisle, not all in the
          first rows), or the one beside them when the aisle stops

The rules are the ones that cost time in the measured test (Steffen and Hotchkiss, arXiv 1108.5211): nobody can pass in the aisle, a bag has to go
up before you can sit, and whoever sits between you and your seat has to get up. Times are in seconds of video, not of an airport."""
import random

ROWS, SEATS = 12, 4                                        # seats 0 1 | 2 3, the windows are 0 and 3; a small plane, so that people are big on a phone
HALF = SEATS // 2
WALK, GAP, DT = 4.0, .74, 1 / 60                           # rows a second, rows between two people in the aisle, one step
SIT, UP = .16, .30                                         # getting in from the aisle; more for everybody who has to stand up first
DOOR = -1.6                                                # where people come in, in rows


def people(seed):
    r = random.Random(seed); P = [dict(seat=(a, b), bag=r.choice([0, .3, .45, .6, .6, .8, 1.0]) + r.uniform(0, .12), who=k, like=r.choice('wwa'), deep=r.randrange(0, 9)) for k, (a, b) in enumerate((a, b) for a in range(ROWS) for b in range(SEATS))]
    r.shuffle(P)
    for k, p in enumerate(P): p['who'] = k
    return P


def order(plan, P, seed):
    r = random.Random(seed * 3 + 1); Q = list(P); r.shuffle(Q)
    if plan == 'back': Q.sort(key=lambda p: -(p['seat'][0] // 4))
    if plan == 'window': Q.sort(key=lambda p: min(p['seat'][1], SEATS - 1 - p['seat'][1]))
    return Q


def board(plan, seed):
    """Returns (T, log): when the last one sits, and for every person a dict of times: at the door, the way up the aisle as a list of positions, seated."""
    P = people(seed); Q = order(plan, P, seed); taken = {}; aisle = []; t = 0.0; log = {p['who']: dict(p, enter=None, path=[], stow=None, sit=None, down=None, moved=[]) for p in P}; wait = list(Q); held = {}
    cost = lambda s: sum((s[0], q) in taken for q in (range(s[1] + 1, HALF) if s[1] < HALF else range(HALF, s[1])))
    def pick(p, row, stuck):
        """Where someone without a seat number would sit in this row, if anywhere."""
        free = [b for b in range(SEATS) if (row, b) not in taken]; easy = [b for b in free if not cost((row, b))]
        good = [b for b in easy if (b in (0, SEATS - 1)) == (p['like'] == 'w')]; ahead = sum(1 for q in aisle if q['x'] > p['x'] and q['goal'] is None); last = sum((x, y) not in taken for x in range(row + 1, ROWS) for y in range(SEATS)) <= ahead
        if good and (row >= p['deep'] or stuck > .1): return good[p['who'] % len(good)]
        if easy and (stuck > .1 or last): return easy[p['who'] % len(easy)]
        return free[0] if free and last else None
    while len(taken) < ROWS * SEATS or aisle:
        if t > 90: break
        if wait and (not aisle or aisle[-1]['x'] > DOOR + GAP): p = wait.pop(0); aisle.append(dict(p, x=DOOR, busy=0.0, state='walk', stuck=0.0, goal=p['seat'] if plan != 'any' else None)); log[p['who']]['enter'] = t
        ahead = 1e9; out = []
        for q in aisle:                                                             # the one furthest in first
            L = log[q['who']]
            if q['state'] == 'walk':
                row = int(round(q['x'])); at = abs(q['x'] - row) < WALK * DT * .75 and 0 <= row < ROWS
                if q['goal'] is None and at:
                    b = pick(q, row, q['stuck'])
                    if b is not None: q['goal'] = (row, b); taken[(row, b)] = q['who']; q['x'] = float(row)
                stop = q['goal'][0] if q['goal'] else ROWS - 1; nx = min(q['x'] + WALK * DT, stop, ahead - GAP)
                if nx > q['x'] + 1e-6: q['x'] = nx; q['stuck'] = 0.0
                else: q['stuck'] += DT
                if q['goal'] and abs(q['x'] - q['goal'][0]) < 1e-6:
                    k = cost(q['goal']); q['state'] = 'stow'; L['stow'] = t; L['seat'] = q['goal']; q['busy'] = q['bag'] + SIT + UP * k; L['up'] = [taken[(q['goal'][0], b)] for b in (range(q['goal'][1] + 1, HALF) if q['goal'][1] < HALF else range(HALF, q['goal'][1])) if (q['goal'][0], b) in taken]
            else:
                q['busy'] -= DT
                if q['busy'] <= 0: L['sit'] = t; taken[q['goal']] = q['who']; out.append(q)
            L['path'].append(q['x']); ahead = q['x'] if q not in out else ahead
        aisle = [q for q in aisle if q not in out]; t += DT
    return max(l['sit'] or 99 for l in log.values()), log


if __name__ == '__main__':
    import collections, statistics as st
    R = {p: [board(p, s)[0] for s in range(30)] for p in ('back', 'window', 'mixed', 'any')}
    for p, v in R.items(): print(p, round(st.mean(v), 1), round(min(v), 1), round(max(v), 1))
    print(collections.Counter(min(R, key=lambda p: R[p][s]) for s in range(30)), [round(sorted(R[p][s] for p in R)[1] - min(R[p][s] for p in R), 2) for s in range(30)])
