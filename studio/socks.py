"""A pile of 24 socks, twelve pairs, four ways to pair them, really run. Behind `socks` (socks_video.py).

  hope    grab any two; if they are a pair, good, if not, throw them back
  twin    take one, then dig through the pile for the other one
  table   take one, look along what lies on the table; the other one is there: a pair; if not, put it down
  colour  first throw everything on four piles by colour, then `table` with one pile at a time

One pair of hands, the same pile lying the same way. What things cost is my guess and the same for all: getting a sock off a pile and putting it
somewhere is 1, throwing it on a colour pile .65, holding it next to another one to compare .28, pulling the next one out of the pile while digging
.55, putting a pair away .5. Times are in those units."""
import random

PAIRS = 12; TAKE, TOSS, LOOK, DIG, PAIR = 1.0, .65, .28, .55, .5
DONE = [(-6.05 + 1.1 * k, 5.75) for k in range(PAIRS)]; SLOT = [(-5.5 + 2.2 * (k % 6), 3.15 - 2.65 * (k // 6)) for k in range(12)]
HEAP = [(-5.1, 3.0), (-1.7, 3.0), (1.7, 3.0), (5.1, 3.0)]; HELD = (4.9, -1.2)


class Hands:
    """Keeps the clock, where every sock is, and what the hands do. moves[s]: (t0, t1, from, to, hop) with places (x, y, z, turn)."""
    def __init__(self, seed):
        r = self.r = random.Random(seed); S = list(range(2 * PAIRS)); r.shuffle(S); self.pile = S; self.t = 0.0; self.moves = [[] for _ in S]; self.hand = []; self.pairs = []; self.at = [None] * len(S)          # pile[0] lies on top; sock s belongs to pair s // 2, colour s // 2 % 4
        for k, s in enumerate(S): a, d = r.uniform(0, 6.283), 3.3 * r.random() ** .6; self.at[s] = (1.25 * d * _cos(a), -3.5 + .62 * d * _sin(a), .10 + .11 * (len(S) - 1 - k), r.uniform(0, 6.283))
        self.start = list(self.at); self.where = (0.0, -3.0, 2.0)

    def go(self, s, to, took, hop=1.4, reach=.35, wait=0.0):
        """The hands go to sock s and carry it somewhere, in `took`."""
        a = self.at[s]; t0 = self.t; t1 = t0 + took * reach; t2 = t0 + took * (1 - wait); self.hand += [(t0, t1, self.where, a[:3], .6, 0), (t1, t2, a[:3], to[:3], hop, 1)]; self.moves[s].append((t1, t2, a, to, hop)); self.at[s] = to; self.where = to[:3]; self.t = t0 + took

    def carry(self, s, to, took, hop=.3): self.go(s, to, took, hop, 0.0)

    def pair(self, a, b):
        """Both rolled into one and put away."""
        d = DONE[len(self.pairs)]; t0, t1 = self.t, self.t + PAIR; p = (d[0], d[1], .45, 0.0)
        for s in (a, b): self.moves[s].append((t0, t1, self.at[s], p, 1.8)); self.at[s] = p
        self.hand.append((t0, t1, self.where, p[:3], 1.8, 1)); self.where = p[:3]; self.t = t1; self.pairs.append((t1, a, b, t0))


def _cos(a): import math; return math.cos(a)
def _sin(a): import math; return math.sin(a)


def lay(H, pile, slots):
    """`table` on one pile."""
    out = {}
    while pile:
        s = pile.pop(0); H.go(s, (H.at[s][0] * .5, -.9, 2.4, .0), TAKE * .8); hit = None
        for k in sorted(out):
            x, y = slots[k]; H.carry(s, (x + .25, y - .35, 1.5, 0.0), LOOK)
            if out[k] // 2 == s // 2: hit = k; break
        if hit is not None: H.pair(s, out.pop(hit))
        else: k = min(k for k in range(len(slots)) if k not in out); H.carry(s, (*slots[k], .10, H.r.uniform(-.12, .12)), TAKE * .2); out[k] = s


def run(plan, seed, limit=400):
    H = Hands(seed); r = random.Random(seed + 77)
    if plan == 'table': lay(H, H.pile, SLOT)
    elif plan == 'colour':
        heaps = [[] for _ in range(4)]
        for s in list(H.pile): c = s // 2 % 4; x, y = HEAP[c]; H.go(s, (x + r.uniform(-.55, .55), y + r.uniform(-.5, .5), .10 + .12 * len(heaps[c]), r.uniform(0, 6.283)), TOSS, 2.2); heaps[c].insert(0, s)
        for h in heaps: lay(H, h, [(-3.6, -.6), (-1.2, -.6), (1.2, -.6), (3.6, -.6)])
    elif plan == 'twin':
        while H.pile:
            s = H.pile.pop(0); H.go(s, (*HELD, 1.4, 0.0), TAKE); n = 0; put = []
            while True:
                q = H.pile.pop(0)
                if q // 2 == s // 2: H.go(q, (HELD[0] - 1.2, HELD[1], 1.5, 0.0), DIG); H.pair(s, q); break
                a = r.uniform(0, 6.283); d = 3.2 * r.random() ** .6; H.go(q, (1.25 * d * _cos(a), -3.5 + .62 * d * _sin(a), .10 + .02 * len(put), r.uniform(0, 6.283)), DIG, 1.6); put.append(q)
            H.pile += put
            if H.t > limit: break
    else:
        while H.pile and H.t < limit:
            a, b = r.sample(H.pile, 2); pa, pb = H.at[a], H.at[b]; t0 = H.t; m = ((-1.0, .9, 2.2, 0.0), (1.0, .9, 2.2, 0.0))
            for s, p, q in ((a, pa, m[0]), (b, pb, m[1])): H.moves[s].append((t0 + .3, t0 + 1.0, p, q, .8)); H.at[s] = q
            H.hand += [(t0, t0 + .3, H.where, pa[:3], .6, 0), (t0 + .3, t0 + 1.0, pa[:3], (0, .9, 2.2), .8, 1)]; H.where = (0, .9, 2.2); H.t = t0 + 1.0 + LOOK
            if a // 2 == b // 2: H.pair(a, b); H.pile.remove(a); H.pile.remove(b); continue
            for s in (a, b): x, d = r.uniform(0, 6.283), 3.3 * r.random() ** .6; q = (1.25 * d * _cos(x), -3.5 + .62 * d * _sin(x), .15 + r.uniform(0, .8), r.uniform(0, 6.283)); H.moves[s].append((H.t, H.t + .5, H.at[s], q, 1.5)); H.at[s] = q
            H.t += .42
    return dict(H=H, last=H.t if len(H.pairs) == PAIRS else 999.0, pairs=H.pairs)


if __name__ == '__main__':
    import collections, statistics as st
    R = {p: [run(p, s) for s in range(60)] for p in ('hope', 'twin', 'table', 'colour')}
    for p, v in R.items(): print(p, round(st.median(q['last'] for q in v), 1), min(q['last'] for q in v), max(q['last'] for q in v))
    print(collections.Counter(min(R, key=lambda p: R[p][s]['last']) for s in range(60)))
