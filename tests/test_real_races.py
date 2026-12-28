"""algorithm.races' races with everyday objects: the phone book and the plane. The rules that make them honest."""
import os, shutil, sys
import pytest
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(REPO, 'studio'))
import boarding as B
import phonebook as P


def test_every_search_opens_the_page_the_name_is_on():
    book, want = P.race(3, 'half'); assert len(book) == P.SPREADS * 2 * P.PER == 46080 and book == sorted(book)
    for plan in ('page', 'half', 'guess', 'random'):
        S = P.Search(plan, book, want, 3)
        for j, t in enumerate(want): s = S.looks[S.done(j) - 1][1]; assert t in book[s * 2 * P.PER:(s + 1) * 2 * P.PER]


def test_the_race_shown_is_close_and_the_numbers_are_invented():
    for win, other in (('half', 'guess'), ('guess', 'half')):
        book, want = P.race(2, win); n = {p: len(P.Search(p, book, want, 2).looks) for p in ('page', 'half', 'guess')}; assert n[win] + 1 == n[other] < n['page']
    assert all(q[2].startswith('555-01') for q in book)


def test_everybody_sits_once_and_nobody_passes_in_the_aisle():
    for plan in ('back', 'window', 'mixed', 'any'):
        T, log = B.board(plan, 7); assert T < 60 and len({l['seat'] for l in log.values()}) == B.ROWS * B.SEATS
        at = {}
        for l in log.values():
            for k, x in enumerate(l['path']): at.setdefault(round(l['enter'] / B.DT) + k, []).append((l['enter'], x))
        for row in at.values():
            xs = [x for _, x in sorted(row)]; assert all(a - b > .5 for a, b in zip(xs, xs[1:]))


def test_the_same_people_with_the_same_bags_board_every_plane():
    logs = [B.board(p, 4)[1] for p in ('back', 'any')]; assert all(logs[0][k]['bag'] == logs[1][k]['bag'] for k in logs[0])


def test_the_shop_serves_everybody_once_and_one_line_keeps_its_order():
    import checkout as C
    for plan in ('one', 'short', 'items', 'express'):
        R = C.run(plan, 5); assert R['last'] < 60 and len(R['done']) == C.N
        for f in R['F'][::20]: at = [q[4] for q in f if q[2] == 2]; assert len(at) == len(set(at))      # one shopper at a till


def test_every_pair_of_socks_is_a_pair():
    import socks as X
    for plan in ('twin', 'table', 'colour'):
        R = X.run(plan, 3); assert len(R['pairs']) == X.PAIRS and all(a // 2 == b // 2 for _, a, b, _ in R['pairs']) and len({a // 2 for _, a, _, _ in R['pairs']}) == X.PAIRS


def test_no_two_cars_touch_and_all_get_through():
    np = pytest.importorskip('numpy')
    if not shutil.which('gcc'): pytest.skip('no compiler')
    import crossing as X
    for plan in X.RULES: R = X.drive(plan, 4000); assert np.isfinite(R['last']) and X.touch(R) > 1.7


def test_the_dead_bulb_is_never_ruled_out_and_the_race_is_close():
    import bulbs as X
    for win, other in (('half', 'eight'), ('eight', 'half')):
        dead = X.race(4, win); R = {p: X.Run(p, dead, 4) for p in ('one', 'half', 'eight', 'random')}; assert R[win].done[-1] + 1 == R[other].done[-1] < R['one'].done[-1]
        for q in R.values():
            assert all(dead[j] in left and lit == (not a <= dead[j] < b) for j, a, b, lit, left in q.tests) and all(q.tests[d - 1][4] == [dead[j]] for j, d in enumerate(q.done))
