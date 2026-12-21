"""studio/mazerun_video.py (algorithm.races, style `mazerun`): every lit cell a real step, the same maze for all four."""
import re, sys
from pathlib import Path
import pytest

REPO = Path(__file__).resolve().parent.parent
BAIT = re.compile(r"\b(comment|tag a|tag your|like this|follow|share this|watch (till|to) the end|save this|link in bio)\b", re.I)


@pytest.fixture(scope="module")
def MR():
    for m in ("numpy", "cv2", "librosa", "cairocffi"): pytest.importorskip(m)
    for p in ("studio", "studio/mathviz", "studio/csviz"): sys.path.insert(0, str(REPO / p))
    return pytest.importorskip("mazerun_video")


def test_one_maze_turned_four_ways_and_real_searches(MR):
    import numpy as np
    q = 25; g = MR.whole(MR.carve(q, 11))
    assert g.shape == (2 * q + 3,) * 2 and (g == np.rot90(g)).all()                     # the same maze from every corner
    part = g.copy(); part[:, q + 1:] = True; part[q + 1:, :] = True; start, goal = (1, 1), (q, q); d = MR.left(part, goal)
    for kind in MR.NAME:
        order, route = MR.search(part, start, goal, kind, 3)
        assert order[0] == route[0] == start and order[-1] == route[-1] == goal, kind
        assert not any(part[p] for p in order), kind                                    # never through a wall
        assert all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in zip(route, route[1:])), kind
        if kind in ("bfs", "astar"): assert len(route) - 1 == d[start], kind             # these two find the shortest way
        if kind == "wall": assert all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in zip(order, order[1:]))


def test_the_winner_is_the_one_with_fewest_steps(MR):
    line = MR.LINEUPS[0].split("-"); g, runs, near, d, steps, swaps = MR.draw_lots(line, 25, 5, tries=60)
    assert len(set(steps.values())) >= 2 and all(len(runs[k][0]) == steps[k] for k in line)
    assert near[min(line, key=steps.get)][-1] == 0


def test_caption_bank():
    t = (REPO / "campaigns" / "algo_races" / "captions" / "mazerun.txt").read_text(encoding="utf-8")
    assert t.count("---") >= 3 and not BAIT.search(t)
