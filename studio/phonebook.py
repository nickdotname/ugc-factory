"""The phone book behind `phonebook` (phonebook_video.py): 512 pages of invented names with 555-01xx numbers, and the four ways of looking a
name up in it. A look is one opening of the book: the two pages that face each other. Everybody gets one look per tick.

  page    page by page: the next spread, from the front; for the next name it goes on, or starts again when the name is behind it
  half    open what is left in the middle, tear off the half that cannot have it (binary search); a new book for every name
  guess   open where the letters say it should be, between what is already ruled out (interpolation search)
  random  any spread it has not opened for this name yet

Nothing here is drawn; `race(seed, winner)` finds three names whose race is close and says so in its result: a race where one method is far
ahead is not shown, which is a choice, not a law. `averages()` gives the plain truth over many names."""
import random
from bisect import bisect_right

SPREADS, ROWS, COLS = 256, 30, 3
PER = ROWS * COLS                                          # names on a page; two pages a spread
SHARE = dict(a=3.6, b=9, c=7.6, d=4.8, e=1.9, f=3.5, g=5.2, h=7.4, i=.5, j=2.9, k=3.8, l=4.7, m=9.4, n=1.8, o=1.5, p=4.9, q=.25, r=5.6, s=10, t=3.6, u=.3, v=1.4, w=6.5, y=.6, z=.6)
VOWEL = {'a': 'bcdlmnrstw', 'e': 'dlmnrv', 'i': 'dnrv', 'o': 'dklnrstw', 'u': 'lnpr'}
SECOND = {'b': 'aeiolruy', 'c': 'aehiloru', 'd': 'aeioruw', 'f': 'aeiloru', 'g': 'aeilorw', 'h': 'aeiou', 'j': 'aeou', 'k': 'aeilnoruw', 'l': 'aeiou', 'm': 'aeiouc', 'n': 'aeiou', 'p': 'aehiloru',
          'q': 'u', 'r': 'aeiou', 's': 'acehiklmnoptuw', 't': 'aehiorw', 'v': 'aeio', 'w': 'aehior', 'y': 'aeo', 'z': 'aeiou'}
MID = ['b', 'bb', 'ck', 'd', 'dd', 'ff', 'g', 'l', 'll', 'm', 'mb', 'mp', 'n', 'nd', 'ng', 'nk', 'p', 'pp', 'r', 'rb', 'rl', 'rn', 'sk', 'st', 't', 'tt', 'v', 'x', 'zz']
END = ['le', 'er', 'ick', 'on', 'wick', 'by', 'ow', 'ley', 'ford', 'ish', 'um', 'et', 'ock', 'ly', 'in', 'worth', 'kin', 'some', 'well', 'dle', 'ard', 'ers']
FIRST = 'Ada Abe Bea Cal Dot Eli Fay Gus Hal Ida Jed Kit Lou Mae Ned Ola Pat Ray Sid Tess Una Vic Wes Yve Zed Nell Otis Hugo June Opal'.split()


def surname(rng):
    c = rng.choices(list(SHARE), list(SHARE.values()))[0]
    if c in VOWEL: w = c + rng.choice(VOWEL[c]); w += rng.choice('aeiou')
    else:
        w = c + rng.choice(SECOND[c])
        while w[-1] not in 'aeiouy': w += {'h': 'aeiou', 'c': 'aou', 'k': 'eiy', 'l': 'aeiou', 'r': 'aeiou', 'm': 'aio', 'n': 'aeio', 'p': 'aeio', 't': 'aeou', 'w': 'aei'}.get(w[-1], 'aeiou')[rng.randrange(3)]
    m = rng.choice(MID); return (w + m + rng.choice([e for e in END if e[0] in 'aeiou'] if len(m) > 1 or m == 'x' else END)).capitalize()


def book(seed):
    """Every line of the book in order: (surname, first name, number)."""
    rng = random.Random(seed); names = sorted({surname(rng) for _ in range(9000)}); out = []; n = SPREADS * 2 * PER; w = [max(1, int(rng.expovariate(1 / 5.0))) for _ in names]; k = n / sum(w)
    acc = 0.0
    for s, q in zip(names, w):
        acc += q * k; m = max(1, int(acc)); acc -= m
        out += [(s, f, '555-01%02d' % rng.randrange(100)) for f in sorted(rng.choice(FIRST) for _ in range(m))]
    while len(out) > n: out.pop(rng.randrange(len(out)))
    while len(out) < n: out.append(('Zuzzworth', 'Zed', '555-01%02d' % rng.randrange(100)))
    return sorted(out)


def key(s):
    """Where a name stands between a and z, by its letters alone."""
    v = 0.0
    for i, c in enumerate(s.lower()[:6]): v += (ord(c) - 97) / 26.0 ** (i + 1)
    return v


class Search:
    """All spreads a method opens for a list of names. looks: (name index, spread, lo, hi before, found)."""
    def __init__(self, plan, B, targets, seed=0):
        self.plan = plan; heads = [B[s * 2 * PER] for s in range(SPREADS)]; self.looks = []; rng = random.Random(seed * 7 + 1); at = -1
        for j, t in enumerate(targets):
            goal = bisect_right(heads, t) - 1; lo, hi = 0, SPREADS - 1; klo, khi = 0.0, 1.0; seen = set()
            if plan == 'page' and at >= 0 and goal < at: at = -1
            while True:
                if plan == 'page': m = at + 1
                elif plan == 'half': m = (lo + hi) // 2
                elif plan == 'guess': m = min(hi, max(lo, lo + int((key(t[0]) - klo) / max(1e-9, khi - klo) * (hi - lo + 1))))
                else:
                    m = rng.randrange(SPREADS)
                    while m in seen: m = rng.randrange(SPREADS)
                seen.add(m); left = {'page': SPREADS - m, 'random': SPREADS - len(seen) + 1}.get(plan, hi - lo + 1); self.looks.append((j, m, left, m == goal, goal)); at = m
                if m == goal: break
                if plan in ('half', 'guess'):
                    if goal < m: hi = m - 1; khi = key(heads[m][0])
                    else: lo = m + 1; klo = key(B[m * 2 * PER + 2 * PER - 1][0])
                if len(self.looks) > 1500: return

    def done(self, j):
        """The tick after which name j is found."""
        return next(i + 1 for i, q in enumerate(self.looks) if q[0] == j and q[3])


def singles(B):
    n = {}
    for s, _, _ in B: n[s] = n.get(s, 0) + 1
    return [q for q in B if n[q[0]] == 1 and 5 <= len(q[0]) <= 9]


def race(seed, winner='half', tries=60000):
    """Three names. The first is near the front, so page by page has it as soon as anybody and tearing in half is last; the other of `half` and `guess`
    has two names first; `winner` has all three one look before the runner-up."""
    B = book(seed); S = singles(B); rng = random.Random(seed * 13 + 5); early = [t for t in S if 1 <= (bisect_right(B, t) - 1) // (2 * PER) <= 5]; other = 'guess' if winner == 'half' else 'half'
    n = lambda p, t: len(Search(p, B, [t]).looks); T = {}
    def both(t):
        if t not in T: T[t] = (n('half', t), n('guess', t))
        return T[t]
    best = None
    for _ in range(tries):
        a = rng.choice(early) if early else rng.choice(S); b, c = rng.sample(S, 2)
        if len({a[0][0], b[0][0], c[0][0]}) < 3: continue
        g = (bisect_right(B, a) - 1) // (2 * PER) + 1; H, G = zip(*(both(t) for t in (a, b, c))); w, o = (H, G) if winner == 'half' else (G, H)
        if not (g <= min(H[0], G[0]) and sum(w) + 1 == sum(o) and sum(o[:2]) < sum(w[:2]) and 19 <= sum(w) <= 23): continue
        if (bisect_right(B, min(b, c)) - 1) // (2 * PER) < 40: continue
        return B, [a, b, c]
    raise SystemExit('no close race for this seed')


def averages(seed=1, n=400):
    B = book(seed); S = random.Random(3).sample(singles(B), n); return {p: sum(len(Search(p, B, [t]).looks) for t in S) / n for p in ('half', 'guess', 'page', 'random')}


if __name__ == '__main__':
    print(averages())
    for w in ('half', 'guess'):
        for s in range(1, 5):
            B, T = race(s, w); print(w, s, [t[0] for t in T], {p: [q.done(j) if any(x[0] == j and x[3] for x in q.looks) else None for j in range(3)] for p in ('page', 'half', 'guess', 'random') for q in [Search(p, B, T, s)]})
