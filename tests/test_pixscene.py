"""studio/oddscene_video.py and playtest_video.py (@8bit.tests): one of them is odd and nothing marks it, the cables end where the answer says,
every blackout changes one thing, and each video runs into its own start."""
import pathlib
import random
import sys

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("PIL")
REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "studio" / "pixscene"), str(REPO / "studio")]
import blackout  # noqa: E402
import cables  # noqa: E402
import cats  # noqa: E402
import kit  # noqa: E402
import knobs as K  # noqa: E402
import neighbors  # noqa: E402
import sushi  # noqa: E402
import washers  # noqa: E402

SONGS = REPO / "studio" / "songs"
ALL = [cats.Cats, washers.Washers, neighbors.Neighbors, sushi.Sushi, cables.Cables, blackout.Blackout]


def made(cls, seed, song="talk", win=(23.4, 40.0)):
    v = cls(); v.song = kit.Song(str(SONGS / song), *win); v.n = v.song.n; v.credit = "x"; v.plan(random.Random(seed), K); return v


@pytest.mark.parametrize("cls", ALL)
def test_whole_bars_and_a_loop_without_a_jump(cls) -> None:
    v = made(cls, 4); assert v.song.beats % 4 == 0 and 8.5 < v.n / 30 <= 16.1
    a, b, c = (np.asarray(v.small(i), int) for i in (v.n - 1, 0, 1)); step = np.abs(b - c).mean(); seam = np.abs(a - b).mean()
    if cls in (cats.Cats, washers.Washers, neighbors.Neighbors): assert seam < 3 * step + 5        # the last frame leads into the first
    assert np.array_equal(np.asarray(v.small(0)), np.asarray(v.small(v.n % v.n)))


def test_one_cat_looks_at_us_and_the_rest_after_the_feather() -> None:
    v = made(cats.Cats, 3); seen = {}
    real = v.sprite
    v.sprite = lambda *a: seen.setdefault("looks", []).append(a[2]) or real(*a)
    mid = int(v.song.at[2] + .8 * (v.song.at[3] - v.song.at[2])); v.small(mid); looks = seen["looks"]
    assert len(looks) == cats.ROWS * cats.COLS and looks.count(0) == 1 and len(set(looks)) == 2
    assert v.answer == kit.LETTERS[looks.index(0) % cats.COLS] + str(looks.index(0) // cats.COLS + 1)


def test_one_drum_goes_the_other_way() -> None:
    v = made(washers.Washers, 5); turns = []
    v.drum = lambda c, th, load, b: turns.append(th) or kit.Image.new("RGB", (2 * washers.R + 1,) * 2)
    v.small(int(v.song.at[4]) + 2); first = turns[:]; turns.clear(); v.small(int(v.song.at[4]) + 6)
    ways = [b > a for a, b in zip(first, turns)]; assert ways.count(False) == 1 and str(ways.index(False) + 1) == v.answer


def test_one_neighbor_is_half_a_beat_late() -> None:
    v = made(neighbors.Neighbors, 6); beats = []; real = v.act; v.act = lambda w, b: beats.append(b) or real(w, b); v.small(100); top = max(beats)
    late = [k for k, b in enumerate(beats) if b < top - .4]; assert len(late) == 1
    assert v.answer == kit.LETTERS[late[0] % neighbors.COLS] + str(late[0] // neighbors.COLS + 1)


@pytest.mark.parametrize("seed", range(6))
def test_the_sushi_that_is_alive_stays_in_sight(seed) -> None:
    v = made(sushi.Sushi, seed)
    for go in range(0, 9): x, y = v.at(v.odd + go); assert 16 <= x <= 344 and 150 < y < 540      # on the belt, never off the picture, the whole way
    assert v.order[v.odd % 8] == v.kind and len(set(v.order)) == 8


@pytest.mark.parametrize("seed", range(8))
def test_every_cable_ends_where_the_answer_says(seed) -> None:
    v = made(cables.Cables, seed, "prologue", (27, 58)); assert len(v.lv) == 3
    for L in v.lv:
        ends = [round(w[-1][0]) for w in L["wires"]]; assert sorted(ends) == cables.LANES                # four cables, four listeners
        assert [round(w[0][0]) for w in L["wires"]] == cables.LANES and ends[L["ask"]] == cables.LANES[L["end"] - 1]
        assert cables.longest(L["wires"]) < 46                                                          # they cross, they never lie along each other
    assert len(set(v.lv[0]["hue"])) == 4 and len(set(v.lv[1]["hue"])) == 2 and len(set(v.lv[2]["hue"])) == 1


def test_every_blackout_changes_one_thing_that_can_be_seen() -> None:
    v = made(blackout.Blackout, 2); s = v.song; assert v.changes == s.bars - 1 == len(set(v.order))
    for t in blackout.THINGS:                                                    # each of them is a real difference: over 60 of the canvas's pixels
        a, b = (kit.Image.new("RGB", (kit.LW, kit.LH)) for _ in range(2)); [v.room(im, kit.ImageDraw.Draw(im), .5, on) for im, on in ((a, lambda q: False), (b, lambda q, t=t: q == t))]
        assert (np.asarray(a) != np.asarray(b)).any(2).sum() > 60, t
    dark = [np.asarray(v.small(i)).mean() < 25 for i in range(v.n)]; assert 6 * s.bars <= sum(dark) <= 10 * s.bars and not dark[30]


def test_the_wiring() -> None:
    import yaml
    src = (REPO / "studio" / "nightly.py").read_text(encoding="utf-8"); cfg = yaml.safe_load((REPO / "campaigns" / "pixel_tests" / "config.yaml").read_text(encoding="utf-8"))
    T = [t for t in yaml.safe_load((REPO / "studio" / "nightly.yaml").read_text(encoding="utf-8"))["targets"] if t["campaign"] == "pixel_tests"]
    for style in ("oddscene", "playtest"):
        assert "VISUAL['%s']" % style in src and [t["style"] for t in T].count(style) == 1; bank = (REPO / "campaigns" / "pixel_tests" / "captions" / (style + ".txt")).read_text(encoding="utf-8")
        assert not any(w in bank.lower() for w in ("comment", "tag ", "follow", "like if", "share"))
    assert sum(cfg["selection"]["style_quota"].values()) == cfg["posting"]["posts_per_day"]
