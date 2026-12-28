"""One shop, four tills, 30 shoppers, four ways to stand in line, really run. Behind `checkout` (checkout_video.py).

  one      one line for all the tills: whoever is in front goes to the first one that is free, and walks over while the last one there pays
  short    four lines, everybody joins the one with the fewest people
  items    four lines, everybody joins the one with the least in the trolleys
  express  four lines, one of them only for small baskets (SMALL things or fewer); the shortest of those you may join

The same shoppers with the same things come in at the same moment, and every till is equally fast. Some things have no price on them, which takes
a while and which nobody can see coming. Nobody changes lines. Times are in seconds of video."""
import random

N, TILLS, SMALL, HERE = 30, 4, 6, 15                        # HERE: this many stand in line when it starts
DT = 1 / 60; WALK = 7.0; SX = [-2.62, -.92, .78, 2.48]     # steps, units a second, where the shoppers stand at each till
HEAD_, STEP = 0.35, .98                                    # the first place, at the till, and from place to place


def snake():
    """Places in the one line: along the front, and back and forth behind it."""
    P = [(-.10 + .98 * k, -1.0) for k in range(3)] + [(2.75, -1.35)]
    for r in range(4): row = [(-2.70 + .98 * k, -2.25 - 1.10 * r) for k in range(6)]; P += row if r % 2 else row[::-1]
    return P


def shoppers(seed):
    r = random.Random(seed); t = 0.0; out = []
    for k in range(N):
        n = r.choice([2, 3, 4, 5, 6, 8, 10, 12, 14, 18]); out.append(dict(who=k, items=n, come=max(0.0, t), check=r.random() < .13)); t += r.uniform(.04, .34) if k >= HERE else 0.0
    return out


def need(p): return .30 + .105 * p['items'] + (1.25 if p['check'] else 0)


def run(plan, seed):
    """last: when the last one has paid; F: per step and shopper (x, y, state, share scanned, till); state 0 not in yet, 1 standing or walking, 2 at the till, 3 gone."""
    P = [dict(p, x=0.0, y=-8.4, st=0, till=None, line=None, go=0.0, done=None) for p in shoppers(seed)]; lines = [[] for _ in range(TILLS)]; one = []; nxt = [None] * TILLS; at = [None] * TILLS; F = []; idle = []; t = 0.0; S = snake(); r = random.Random(seed + 1)
    for p in P: p['x'] = r.uniform(-1.5, 1.5)
    count = lambda c: len(lines[c]) + (at[c] is not None); load = lambda c: sum(q['items'] for q in lines[c]) + (at[c]['items'] * (1 - at[c]['go']) if at[c] else 0)
    while any(p['done'] is None for p in P) and t < 90:
        for p in P:
            if p['st'] == 0 and t >= p['come']:
                p['st'] = 1
                if plan == 'one': one.append(p); q = S[min(len(one) - 1, len(S) - 1)]
                else:
                    C = list(range(TILLS))
                    if plan == 'express' and p['items'] > SMALL: C = C[:-1]
                    c = min(C, key=lambda c: (load(c) if plan == 'items' else count(c), abs(c - 1.4))); lines[c].append(p); p['line'] = c; q = (SX[c], HEAD_ - STEP * len(lines[c]))
                if p['who'] <= HERE: p['x'], p['y'] = q
        for c in range(TILLS):
            if at[c] is None:
                if plan == 'one': p, nxt[c] = nxt[c], None
                else: p = lines[c].pop(0) if lines[c] else None
                if p: at[c] = p; p['till'] = c
        if plan == 'one':
            for c in sorted(range(TILLS), key=lambda c: abs(SX[c])):
                if nxt[c] is None and one and abs(one[0]['x'] - S[0][0]) + abs(one[0]['y'] - S[0][1]) < 1.3 and (at[c] is None or (1 - at[c]['go']) * need(at[c]) < (abs(SX[c]) + .3) / WALK): nxt[c] = one.pop(0); nxt[c]['to'] = (SX[c], HEAD_ - STEP)
        if plan == 'one':
            for k, p in enumerate(one): p['to'] = S[min(k, len(S) - 1)]
        else:
            for c in range(TILLS):
                for k, p in enumerate(lines[c]): p['to'] = (SX[c], HEAD_ - STEP * (k + 1))
        for p in P:
            if p['till'] is not None: p['to'] = (SX[p['till']], HEAD_) if p['st'] < 3 else (SX[p['till']], 4.6)
            if p['st'] == 0 or 'to' not in p: continue
            dx, dy = p['to'][0] - p['x'], p['to'][1] - p['y']; d = (dx * dx + dy * dy) ** .5; w = min(d, WALK * DT * (1.5 if p['st'] == 1 and d > 2.5 else 1))
            if d > 1e-6: p['x'] += dx / d * w; p['y'] += dy / d * w
            if p['st'] == 1 and p['till'] is not None and d < .02: p['st'] = 2
            if p['st'] == 2:
                p['go'] += DT / need(p)
                if p['go'] >= 1: p['st'] = 3; p['done'] = t; at[p['till']] = None
        F.append([(p['x'], p['y'], p['st'], min(1.0, p['go']), -1 if p['till'] is None else p['till']) for p in P]); idle.append([at[c] is None for c in range(TILLS)]); t += DT
    return dict(last=max(p['done'] or 99 for p in P), done=[p['done'] or 99 for p in P], F=F, idle=idle, P=P)


if __name__ == '__main__':
    import collections, statistics as st
    R = {p: [run(p, s)['last'] for s in range(40)] for p in ('one', 'short', 'items', 'express')}
    for p, v in R.items(): print(p, round(st.mean(v), 1), round(min(v), 1), round(max(v), 1))
    print(collections.Counter(min(R, key=lambda p: R[p][s]) for s in range(40)), collections.Counter(max(R, key=lambda p: R[p][s]) for s in range(40)))
