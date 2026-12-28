"""The old games that turn real (studio/remade): their rules hold, whatever the seed."""
import shutil, sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "studio" / "remade"))
import moth, wayin  # noqa: E402


@pytest.mark.skipif(not shutil.which("gcc"), reason="needs gcc")
def test_the_ball_is_in_on_the_drop_and_the_field_is_empty_after():
    for level in wayin.LEVELS:
        path, last, facts = wayin.find(level, 432, 3)
        assert len(path) == 432 * wayin.Q + 1 and facts["first"] < 4
        _, when, _, left, f = wayin.crowd(level, last, 432, 432 + 147, 3)
        assert left[-1] == 0 and (when >= 432).sum() == left[0] + (when == 432).sum()


def test_a_bat_only_goes_where_the_moth_has_eaten_and_never_catches_it():
    link, lamp, m, bats, eaten, facts = moth.find(3, 50, 600)
    assert m[-1] == lamp and lamp not in m[:-1] and all(b in link[a] for a, b in zip(m, m[1:]))
    for b in bats:
        assert all(q != p for p, q in zip(m, b))
        for k in range(1, len(b)):
            assert b[k] == b[k - 1] or (b[k] in link[b[k - 1]] and eaten[b[k]] < k)
