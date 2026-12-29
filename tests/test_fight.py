"""studio/fight_sim.py + studio/fight_video.py (algorithm.races, style `fight`): every strategy does what its card
says, the fight is fair, and the numbers on screen add up."""
import math, os, re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)


@pytest.fixture(scope="module")
def S():
    pytest.importorskip("numpy")
    sys.path.insert(0, str(REPO / "studio"))
    import fight_sim
    return fight_sim


def alone(S, kind, n=31, start=None, open_=None, seed=1):
    import numpy as np
    op = np.ones((n, n), bool) if open_ is None else open_
    return S.run([kind], open_=op, start_cells=[start or (n // 2, n // 2)], seed=seed)


def order(r, k=0):
    """Competitor k's cells in the order it claimed them (rounds are unique when it is alone)."""
    import numpy as np
    ys, xs = np.nonzero(r.owner == k); idx = np.argsort(r.round[ys, xs], kind="stable")
    return [(int(ys[i]), int(xs[i])) for i in idx]


def adj(a, b): return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1


def test_bfs_claims_in_order_of_steps_from_its_start(S):
    r = alone(S, "bfs"); seq = order(r); s = r.starts[0]
    d = [abs(y - s[0]) + abs(x - s[1]) for y, x in seq]
    assert d == sorted(d) and len(seq) == 31 * 31


def test_dfs_carves_a_maze_on_its_lattice(S):
    r = alone(S, "dfs", n=21, start=(10, 10)); seq = set(order(r))
    rooms = {(y, x) for y in range(0, 21, 2) for x in range(0, 21, 2)}
    assert rooms <= seq                                                   # every room reached
    assert not any(y % 2 and x % 2 for y, x in seq)                       # the odd-odd corners stay wall
    assert len(seq) == 2 * len(rooms) - 1                                 # rooms + the passages of a spanning tree


def test_random_walk_is_not_spatially_ordered_but_covers(S):
    r = alone(S, "walk", n=21, seed=3); seq = order(r); s = r.starts[0]
    d = [abs(y - s[0]) + abs(x - s[1]) for y, x in seq]
    inv = sum(1 for i in range(len(d) - 1) if d[i + 1] < d[i])
    assert len(seq) == 21 * 21 and inv > len(seq) * 0.2                  # wanders back toward the start a lot


def test_most_open_steps_toward_open_space(S):
    import numpy as np
    op = np.zeros((21, 41), bool); op[:, 21:] = True; op[10, :21] = True  # a corridor to the left, a big room to the right
    r = S.run(["open"], open_=op, start_cells=[(10, 20)], seed=2); seq = order(r)
    assert seq[1][1] == 21                                                # its first step is into the room


def test_astar_heads_for_the_middle_then_grows_from_it(S):
    r = alone(S, "astar", n=31, start=(0, 0)); seq = order(r); c = r.centre
    k = seq.index(c)
    assert k <= 3 * (c[0] + c[1])                                         # few detours on the way in
    d = [math.hypot(y - c[0], x - c[1]) for y, x in seq[k + 1:]]
    assert sum(1 for i in range(len(d) - 1) if d[i + 1] < d[i] - 1.5) == 0   # then nearest the middle first (to a cell)


def test_spiral_sweeps_rings_outward_clockwise(S):
    r = alone(S, "spiral", n=41); seq = order(r); sy, sx = r.starts[0]
    ring = lambda y, x: int(max(abs(y - sy), abs(x - sx)) + (math.sqrt(2) - 1) * min(abs(y - sy), abs(x - sx)))
    rs = [ring(*p) for p in seq]
    assert sum(1 for i in range(len(rs) - 1) if rs[i + 1] < rs[i]) <= len(rs) * 0.01
    ring5 = [p for p in seq if ring(*p) == 5]
    ang = [math.atan2(x - sx, -(y - sy)) % (2 * math.pi) for y, x in ring5]
    assert ang == sorted(ang)                                             # one ring: clockwise from twelve o'clock


def test_frontier_fills_nearby_and_hops_to_the_nearest_gap(S):
    r = alone(S, "frontier", n=25, seed=4); seq = order(r); hops = 0
    for i in range(1, len(seq)):
        if adj(seq[i], seq[i - 1]): continue
        hops += 1
        taken = set(seq[:i]); prev = seq[i - 1]
        free_nb = [(prev[0] + dy, prev[1] + dx) for dy, dx in S.D4 if 0 <= prev[0] + dy < 25 and 0 <= prev[1] + dx < 25 and (prev[0] + dy, prev[1] + dx) not in taken]
        assert not free_nb                                                # it only hops when boxed in
        front = {(y + dy, x + dx) for y, x in taken for dy, dx in S.D4 if 0 <= y + dy < 25 and 0 <= x + dx < 25} - taken
        best = min((q[0] - prev[0]) ** 2 + (q[1] - prev[1]) ** 2 for q in front)
        assert (seq[i][0] - prev[0]) ** 2 + (seq[i][1] - prev[1]) ** 2 == best
    assert hops > 0 and len(seq) == 25 * 25


def test_voronoi_takes_its_own_cell_first(S):
    import numpy as np
    op = np.ones((31, 31), bool)
    r = S.run(["voronoi", "bfs"], open_=op, start_cells=[(15, 5), (15, 25)], seed=1); seq = order(r, 0)
    own = lambda p: math.hypot(p[0] - 15, p[1] - 5) - math.hypot(p[0] - 15, p[1] - 25)
    assert all(own(p) < 0 for p in seq[:150])
    assert own(seq[1]) < own(seq[60])                                    # the most clearly its own first: away from the rival


def test_wall_follower_keeps_its_hand_on_the_wall(S):
    r = alone(S, "wall", n=21, start=(0, 0), seed=1); seq = order(r)
    near = sum(adj(seq[i], seq[i - 1]) for i in range(1, len(seq)))
    assert len(seq) == 21 * 21 and near >= len(seq) - 3                  # one unbroken path: an inward square spiral
    edge = [p for p in seq[:80] if p[0] in (0, 20) or p[1] in (0, 20)]
    assert len(edge) >= 76                                                # its first lap is the arena's edge (one curl at the start)


def test_levy_flight_dashes_in_straight_lines(S):
    r = alone(S, "levy", n=61, seed=5); seq = order(r)
    long_ = sum(1 for i in range(len(seq) - 10) if math.dist(seq[i], seq[i + 10]) >= 7)
    assert long_ > 0                                                      # 10 claims that went 7+ cells: a dash


def test_everyone_contiguous_fair_and_the_numbers_add_up(S):
    import numpy as np
    r = S.run(S.STRATEGIES, "circle", 120, "scatter", seed=7)
    k = len(S.STRATEGIES)
    for j in range(k):                                                    # every claim touches the claimer's ground
        seq = order(r, j); seen = {seq[0]}
        for p in seq[1:]:
            assert any((p[0] + dy, p[1] + dx) in seen for dy, dx in S.D4); seen.add(p)
    for rnd in (0, 10, 100, r.rounds // 2, r.rounds):
        cnt = r.counts(rnd); assert (cnt <= rnd + 1).all()                # one claim a round, never more
        sh = r.shares(rnd); claimed = ((r.round >= 0) & (r.round <= rnd)).sum() / r.open.sum()
        assert abs(sh.sum() - claimed) < 1e-9 and sh.sum() <= 1 + 1e-9
    assert ((r.owner >= 0) <= r.open).all()                              # nothing claimed off the arena
    r2 = S.run(S.STRATEGIES, "circle", 120, "scatter", seed=7)
    assert (r2.owner == r.owner).all() and (r2.round == r.round).all()   # deterministic per seed


@pytest.mark.parametrize("shape", ["circle", "square", "ring", "maze", "rocks"])
def test_arenas_are_connected(S, shape):
    import numpy as np
    op = S.largest(S.arena(shape, 200, 3)); assert op.sum() >= S.arena(shape, 200, 3).sum() - 40; seen = np.zeros_like(op)
    ys, xs = np.nonzero(op); st = [(ys[0], xs[0])]; seen[st[0]] = True
    while st:
        y, x = st.pop()
        for dy, dx in S.D4:
            q = (y + dy, x + dx)
            if 0 <= q[0] < 200 and 0 <= q[1] < 200 and op[q] and not seen[q]: seen[q] = True; st.append(q)
    assert seen.sum() == op.sum() and op.sum() > 200 * 200 * 0.4


def test_caption_bank():
    t = (REPO / "campaigns" / "algo_races" / "captions" / "fight.txt").read_text(encoding="utf-8")
    entries = [e.strip() for e in t.split("---") if e.strip()]
    assert len(entries) >= 5
    for e in entries:
        lines = e.splitlines(); assert len(lines) == 2
        assert not BAIT.search(lines[0]), lines[0]
        assert lines[1].startswith("🎧 {name} – @close__quarters")


def test_video_frames_and_lengths():
    for m in ("numpy", "cv2", "cairocffi", "librosa", "soundfile"): pytest.importorskip(m)
    if not (REPO / "studio" / "songs" / "talk" / "master.ogg").exists(): pytest.skip("no song files")
    sys.path.insert(0, str(REPO / "studio")); sys.argv = ["fight_video.py"]
    os.environ["CQ_KNOBS"] = '{"lineup": "bfs-dfs-spiral-frontier", "shape": "circle"}'
    try:
        import importlib, knobs
        importlib.reload(knobs); V = importlib.import_module("fight_video"); importlib.reload(V)
        for bpm in (105, 122, 140, 162, 180):
            race, hold = V.lengths(60.0 / bpm); total = (V.INTRO + race + hold) * 60.0 / bpm
            assert 15 <= total <= 30 and hold * 60.0 / bpm >= 1.8 and race % 4 == 0
        f = V.Fight(str(REPO / "studio" / "songs" / "talk"), 5, 30.0)
        assert f.lineup == ["bfs", "dfs", "spiral", "frontier"]
        assert 0 < f.rnd[0] < 30 and f.rnd[-1] == f.sim.rounds and (f.rnd[1:] >= f.rnd[:-1]).all()
        import numpy as np
        land = int(np.searchsorted(f.bpos, f.land)); assert f.rnd[land] == f.sim.rounds and f.rnd[land - 3] < f.sim.rounds
        for i in (0, land // 2, land + 5): assert f.picture(i).shape == (1920, 1080, 3)
    finally:
        os.environ.pop("CQ_KNOBS", None); importlib.reload(knobs)


def test_off_on_algorithm_races_its_slot_to_mower():
    # 2026-12-29 Muse builder: fight off (last three 181-275), its slot to mower (4 of 4 past 11.9K)
    yaml = pytest.importorskip("yaml")
    with open(REPO / "studio" / "nightly.yaml") as fh: y = yaml.safe_load(fh)
    t = [t for t in y["targets"] if t.get("campaign") == "algo_races" and t.get("style") == "fight"]
    assert len(t) == 1 and t[0]["per_night"] == 0
    with open(REPO / "campaigns" / "algo_races" / "config.yaml") as fh: c = yaml.safe_load(fh)
    assert "fight" not in c["selection"]["style_quota"] and c["selection"]["style_quota"]["mower"] == 2 and c["posting"]["posts_per_day"] == 11  # 2026-12-28: + 1 object race. 2026-12-25 experiments: + 1 race2. 2026-12-23 experiments: + 1 race2 again. 2026-12-22 experiments: + 1 race2
