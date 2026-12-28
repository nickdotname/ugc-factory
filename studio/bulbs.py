"""Four strings of 32 lights with one dead bulb in each, four ways to find it. Behind `bulbs` (bulbs_video.py).

An old string is wired in a row: one dead bulb and all of it is dark. A tester goes on any stretch of it: if the stretch lights up, everything
in it is good; if not, the dead one is in there. Every test takes the same time, however long the stretch.

  one     one bulb after the other, from the plug
  half    half of what is left, every time (binary search)
  eight   eight at a time, then one by one in the eight that stay dark (jump search)
  random  any bulb it has not tried yet

A test that leaves only one bulb it can be has found it. `race` looks for four places where the first two are one test apart, which is a choice:
halving always needs 5 tests a string, eight at a time 6.6 on average, the other two about 16 (`averages`)."""
import random

N, STRINGS, STEP = 32, 4, 8


def search(plan, dead, rng):
    """The tests for one string: (first, last + 1, lit, what it can still be afterwards as (first, last + 1) or a sorted list)."""
    left = list(range(N)); out = []
    while len(left) > 1:
        if plan == 'one' or (plan == 'eight' and len(left) <= STEP): a, b = left[0], left[0] + 1
        elif plan == 'half': a, b = left[0], left[0] + len(left) // 2
        elif plan == 'eight': a, b = left[0], left[0] + STEP
        else: a = rng.choice(left); b = a + 1
        lit = not a <= dead < b; left = [k for k in left if (k < a or k >= b) == lit]; out.append((a, b, lit, list(left)))
    return out


class Run:
    """Every test of a method over the four strings. tests: (string, first, end, lit, left after); done[j]: tests used when string j is found."""
    def __init__(self, plan, dead, seed):
        rng = random.Random(seed * 11 + 3); self.plan, self.tests, self.done = plan, [], []
        for j, d in enumerate(dead): self.tests += [(j, *t) for t in search(plan, d, rng)]; self.done.append(len(self.tests))


def race(seed, winner='half'):
    """Four places: one by one is through the first string before anybody; the other of `half` and `eight` leads after three; `winner` ends one test ahead."""
    rng = random.Random(seed); other = 'eight' if winner == 'half' else 'half'
    for _ in range(200000):
        dead = [rng.randrange(1, 4)] + [rng.randrange(N) for _ in range(STRINGS - 1)]
        if min(abs(a - b) for i, a in enumerate(dead) for b in dead[:i]) < 2: continue
        w, o = Run(winner, dead, seed).done, Run(other, dead, seed).done
        if w[-1] + 1 == o[-1] and o[2] < w[2] and Run('one', dead, seed).done[0] < 5: return dead
    raise SystemExit('no close race for this seed')


def averages(n=2000):
    r = random.Random(1); return {p: sum(len(search(p, r.randrange(N), r)) for _ in range(n)) / n for p in ('half', 'eight', 'one', 'random')}


if __name__ == '__main__':
    print(averages())
    for w in ('half', 'eight'):
        for s in (1, 2, 3): d = race(s, w); print(w, s, d, {p: Run(p, d, s).done for p in ('one', 'half', 'eight', 'random')})
