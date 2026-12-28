"""algorithm.races' races with everyday objects: the phone book and the plane. The rules that make them honest."""
import os, sys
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
