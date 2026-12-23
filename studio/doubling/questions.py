"""The questions of the `doubling` style, as plain numbers: no imports, so the tests and the renderers read the same ones.

Every one has the same shape (an obvious side a, a hopeless side b, and b level or past a only on the last step) and a different true
surprise. a(k) and b(k) are what lies on each side after k steps, whole numbers in `unit`. `built`: has a renderer and may be picked.
tests/test_doubling.py checks that b is behind at every step before the last one and level or ahead on it."""

QUESTIONS = {
    # 50,000 grains poured on every step against one grain that doubles. 1,048,576 to 1,000,000.
    'sand': dict(steps=20, a=lambda k: 50000 * k, b=lambda k: 2 ** k, unit='grains', built=True, says='a slow start is not a small one'),
    # a hundred blocks doubling against one block tripling. 531,441 to 409,600. The solids: 80 x 80 x 64 and 81 x 81 x 81.
    'blocks': dict(steps=12, a=lambda k: 100 * 2 ** k, b=lambda k: 3 ** k, unit='blocks', built=True, says='a head start is only a number of steps'),
    # two ponds the size of 65,536 lily pads, one given 4,096 pads a step, one pad doubling in the other. They are full on the SAME step:
    # a dead heat. One step before, the first is 94 % covered and the second half empty.
    'pond': dict(steps=16, a=lambda k: 4096 * k, b=lambda k: 2 ** k, unit='lily pads', built=True, says='half full is one step from full'),
    # a tower that gets 15 m taller a step against a row of dominoes, the first 5 mm high and each 1.5 times the one before (about the most a
    # domino can knock over: L. Whitehead, American Journal of Physics 51, 1983). Domino 29 is 426 m, the tower 420 m. Then the 5 mm one is pushed. In micrometres, so the numbers stay whole.
    'dominoes': dict(steps=28, a=lambda k: 15 * 10 ** 6 * k, b=lambda k: 5000 * 3 ** k // 2 ** k, unit='micrometres', built=True, says='a fingertip can bring down a tower'),
    # a million dollars today against one cent that doubles every day: day 27 is $671,088.64, day 28 is $1,342,177.28. The million is ten
    # thousand notes, a small stack; the cents are a heap as big as a house. In cents.
    'penny': dict(steps=28, a=lambda k: 10 ** 8, b=lambda k: 2 ** (k - 1) if k else 0, unit='cents', built=True, says='patience is worth more than a million'),
    # ten times more every step against times 1, times 2, times 3 ...: 25! is the first factorial past the same power of ten.
    'factorial': dict(steps=25, a=lambda k: 10 ** k, b=lambda k: _fact(k), unit='', built=False, says='it is the rule that grows, not the number'),
    # a broadcast heard by 250 million new people a round against a rumour that everybody tells to two more: 32 rounds.
    'rumour': dict(steps=32, a=lambda k: 250 * 10 ** 6 * k, b=lambda k: 2 ** (k + 1) - 1, unit='people', built=False, says='two each is enough for everybody alive'),
    # rice on a chessboard, a year of the whole world's rice on every square against one grain doubling. In milligrams: a grain is taken
    # as 25 mg and a year's milled rice as 540 million tonnes; BOTH need a source checked before this one is drawn.
    'rice': dict(steps=61, a=lambda k: 540 * 10 ** 15 * k, b=lambda k: 25 * (2 ** k - 1), unit='milligrams', built=False, says='it passes on square 61 of 64'),
}


def _fact(k):
    n = 1
    for j in range(2, k + 1): n *= j
    return n


BUILT = sorted(q for q, v in QUESTIONS.items() if v['built'])
HELD = ('dominoes', 'pond', 'penny')                 # drawn, waiting for Dylan's yes (2026-12-23): never picked by dice; `retire` in studio/nightly.yaml holds the learner
