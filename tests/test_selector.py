"""M3 — selection, dedupe and relaxation (SPEC §10, §14).

Pure and fast: no ffmpeg, no network, no wall clock.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone

import pytest

from src.config import DedupeDimension, SelectionConfig
from src.errors import SelectionError
from src.logging import StructuredLogger
from src.models import History, HistoryEntry, Selection
from src.ports import FrozenClock, SeededRng
from src.selector import (
    AssetLibrary,
    _lru_weights,
    performance_multipliers,
    Relaxation,
    Selector,
    days_until_first_repeat,
    tuple_hash,
)

NOW = datetime(2026, 8, 13, 5, 0, tzinfo=timezone.utc)


def make_library(hooks: int = 5, bodies: int = 6, music: int = 3, captions: int = 8):
    return AssetLibrary(
        hooks=tuple(f"hook_{i:02d}.mp4" for i in range(hooks)),
        bodies=tuple(f"body_{i:02d}.mp4" for i in range(bodies)),
        music=tuple(f"track_{i:02d}.mp3" for i in range(music)),
        captions=tuple(f"caption text {i}" for i in range(captions)),
    )


def make_selector(seed: int = 1234, **cfg) -> Selector:
    import io

    return Selector(
        SelectionConfig(**cfg),
        FrozenClock(NOW),
        SeededRng(seed),
        StructuredLogger({}, io.StringIO()),
    )


def entry(sel: Selection, when: datetime, dims=None) -> HistoryEntry:
    dims = dims or list(DedupeDimension)
    return HistoryEntry(
        tuple_hash=tuple_hash(sel, dims),
        timestamp=when,
        item_id="x",
        hook=sel.hook,
        bodies=sel.bodies,
        music=sel.music,
        caption=sel.caption,
    )


class TestTupleHash:
    def test_same_tuple_same_hash(self) -> None:
        a = Selection(hook="h", bodies=("b",), music="m", caption="c")
        b = Selection(hook="h", bodies=("b",), music="m", caption="c")
        assert tuple_hash(a, list(DedupeDimension)) == tuple_hash(b, list(DedupeDimension))

    def test_different_tuple_different_hash(self) -> None:
        a = Selection(hook="h1", bodies=("b",), music="m", caption="c")
        b = Selection(hook="h2", bodies=("b",), music="m", caption="c")
        assert tuple_hash(a, list(DedupeDimension)) != tuple_hash(b, list(DedupeDimension))

    def test_body_order_does_not_change_hash(self) -> None:
        """Same two bodies in either order is the same combination."""
        a = Selection(hook="h", bodies=("b1", "b2"), music="m", caption="c")
        b = Selection(hook="h", bodies=("b2", "b1"), music="m", caption="c")
        assert tuple_hash(a, list(DedupeDimension)) == tuple_hash(b, list(DedupeDimension))

    def test_only_configured_dimensions_matter(self) -> None:
        """Deduping on [hook] alone ignores a music difference."""
        a = Selection(hook="h", bodies=("b",), music="m1", caption="c")
        b = Selection(hook="h", bodies=("b",), music="m2", caption="c")
        dims = [DedupeDimension.HOOK]
        assert tuple_hash(a, dims) == tuple_hash(b, dims)
        assert tuple_hash(a, list(DedupeDimension)) != tuple_hash(b, list(DedupeDimension))

    def test_no_boundary_collision_between_fields(self) -> None:
        a = Selection(hook="ab", bodies=("c",), music=None, caption="x")
        b = Selection(hook="a", bodies=("bc",), music=None, caption="x")
        assert tuple_hash(a, list(DedupeDimension)) != tuple_hash(b, list(DedupeDimension))


class TestDeterminism:
    """SPEC §2.2 — a fixed seed must produce identical picks."""

    def test_same_seed_same_picks(self) -> None:
        lib, hist = make_library(), History()
        a = make_selector(seed=7).select_batch(lib, hist, 10, 1)
        b = make_selector(seed=7).select_batch(lib, hist, 10, 1)
        assert [o.selection for o in a] == [o.selection for o in b]

    def test_different_seed_different_picks(self) -> None:
        lib, hist = make_library(), History()
        a = make_selector(seed=7).select_batch(lib, hist, 10, 1)
        b = make_selector(seed=8).select_batch(lib, hist, 10, 1)
        assert [o.selection for o in a] != [o.selection for o in b]


class TestBatchUniqueness:
    def test_batch_has_no_duplicate_tuples(self) -> None:
        """SPEC §14 — render 30 videos, zero duplicate tuples."""
        outcomes = make_selector().select_batch(make_library(), History(), 30, 1)
        hashes = [tuple_hash(o.selection, list(DedupeDimension)) for o in outcomes]
        assert len(set(hashes)) == 30

    def test_batch_avoids_history(self) -> None:
        lib = make_library()
        first = make_selector(seed=1).select_batch(lib, History(), 20, 1)
        history = History(entries=[entry(o.selection, NOW - timedelta(days=30))
                                   for o in first])
        second = make_selector(seed=2).select_batch(lib, history, 20, 1)
        used = {e.tuple_hash for e in history.entries}
        for o in second:
            assert tuple_hash(o.selection, list(DedupeDimension)) not in used
            assert o.relaxation is Relaxation.NONE

    def test_multi_body_selection_picks_distinct_bodies(self) -> None:
        outcomes = make_selector().select_batch(make_library(), History(), 10, 3)
        for o in outcomes:
            assert len(o.selection.bodies) == 3
            assert len(set(o.selection.bodies)) == 3


class TestCooldowns:
    def test_hook_within_cooldown_is_not_reused(self) -> None:
        lib = AssetLibrary(
            hooks=("hot.mp4", "cold.mp4"),
            bodies=("b1.mp4", "b2.mp4"),
            music=(),
            captions=("c1", "c2", "c3", "c4"),
        )
        # "hot" was used yesterday; cooldown is 3 days.
        history = History(entries=[
            entry(Selection(hook="hot.mp4", bodies=("b1.mp4",), music=None, caption="c1"),
                  NOW - timedelta(days=1))
        ])
        sel = make_selector(hook_cooldown_days=3, caption_cooldown_days=0)
        for _ in range(15):
            out = sel.select_one(lib, history, 1)
            assert out.selection.hook == "cold.mp4"
            assert out.relaxation is Relaxation.NONE

    def test_hook_past_cooldown_is_available_again(self) -> None:
        lib = AssetLibrary(
            hooks=("only.mp4",), bodies=("b1.mp4",), music=(),
            captions=("c1", "c2"),
        )
        history = History(entries=[
            entry(Selection(hook="only.mp4", bodies=("b1.mp4",), music=None, caption="c1"),
                  NOW - timedelta(days=10))
        ])
        out = make_selector(hook_cooldown_days=3, caption_cooldown_days=0).select_one(
            lib, history, 1
        )
        assert out.relaxation is Relaxation.NONE

    def test_caption_within_cooldown_is_not_reused(self) -> None:
        lib = AssetLibrary(
            hooks=("h1.mp4", "h2.mp4"), bodies=("b1.mp4",), music=(),
            captions=("recent", "stale"),
        )
        history = History(entries=[
            entry(Selection(hook="h1.mp4", bodies=("b1.mp4",), music=None,
                            caption="recent"), NOW - timedelta(days=2))
        ])
        sel = make_selector(hook_cooldown_days=0, caption_cooldown_days=14)
        for _ in range(15):
            assert sel.select_one(lib, history, 1).selection.caption == "stale"


class TestRelaxationLadder:
    """SPEC §10/§14 — relax in documented order and report it."""

    def test_relaxes_hook_cooldown_first(self) -> None:
        # One hook, used yesterday, cooldown 3 days -> hook cooldown must give.
        lib = AssetLibrary(
            hooks=("only.mp4",), bodies=("b1.mp4",), music=(),
            captions=("c1", "c2", "c3"),
        )
        history = History(entries=[
            entry(Selection(hook="only.mp4", bodies=("b1.mp4",), music=None,
                            caption="c1"), NOW - timedelta(days=1))
        ])
        out = make_selector(hook_cooldown_days=3, caption_cooldown_days=0).select_one(
            lib, history, 1
        )
        assert out.relaxation is Relaxation.HOOK_COOLDOWN

    def test_relaxes_caption_cooldown_second(self) -> None:
        # Single hook and single caption, both recently used.
        lib = AssetLibrary(
            hooks=("only.mp4",), bodies=("b1.mp4", "b2.mp4"), music=(),
            captions=("c1",),
        )
        history = History(entries=[
            entry(Selection(hook="only.mp4", bodies=("b1.mp4",), music=None,
                            caption="c1"), NOW - timedelta(days=1))
        ])
        out = make_selector(hook_cooldown_days=3, caption_cooldown_days=14).select_one(
            lib, history, 1
        )
        # b2 is still free, so tuple dedupe need not give — only the cooldowns.
        assert out.relaxation is Relaxation.CAPTION_COOLDOWN
        assert out.selection.bodies == ("b2.mp4",)

    def test_relaxes_tuple_dedupe_last(self) -> None:
        """Every combination used: only then may an exact repeat be emitted."""
        lib = AssetLibrary(
            hooks=("h.mp4",), bodies=("b.mp4",), music=(), captions=("c",),
        )
        only = Selection(hook="h.mp4", bodies=("b.mp4",), music=None, caption="c")
        history = History(entries=[entry(only, NOW - timedelta(days=1))])
        out = make_selector(hook_cooldown_days=3, caption_cooldown_days=14).select_one(
            lib, history, 1
        )
        assert out.relaxation is Relaxation.TUPLE_DEDUPE
        assert out.selection == only

    def test_relaxation_is_logged_for_alerting(self) -> None:
        """SPEC §10 — 'Notify on any relaxation'."""
        import io

        stream = io.StringIO()
        sel = Selector(
            SelectionConfig(hook_cooldown_days=3, caption_cooldown_days=14),
            FrozenClock(NOW),
            SeededRng(1),
            StructuredLogger({}, stream),
        )
        lib = AssetLibrary(hooks=("h.mp4",), bodies=("b.mp4",), music=(), captions=("c",))
        only = Selection(hook="h.mp4", bodies=("b.mp4",), music=None, caption="c")
        sel.select_one(lib, History(entries=[entry(only, NOW - timedelta(days=1))]), 1)
        assert "dedupe_relaxed" in stream.getvalue()

    def test_no_relaxation_logged_when_library_is_healthy(self) -> None:
        import io

        stream = io.StringIO()
        sel = Selector(
            SelectionConfig(), FrozenClock(NOW), SeededRng(1),
            StructuredLogger({}, stream),
        )
        sel.select_batch(make_library(), History(), 5, 1)
        assert "dedupe_relaxed" not in stream.getvalue()


class TestLruWeighting:
    def test_never_used_assets_are_reached_quickly(self) -> None:
        """SPEC §7 — drop a file in and it is live next render."""
        lib = AssetLibrary(
            hooks=tuple(f"old_{i}.mp4" for i in range(5)) + ("brand_new.mp4",),
            bodies=("b.mp4",), music=(),
            captions=tuple(f"c{i}" for i in range(10)),
        )
        history = History(entries=[
            entry(Selection(hook=f"old_{i}", bodies=("b.mp4",), music=None,
                            caption=f"c{i}"), NOW - timedelta(days=1))
            for i in range(5)
        ])
        sel = make_selector(seed=3, hook_cooldown_days=0, caption_cooldown_days=0)
        picks = [sel.select_one(lib, history, 1).selection.hook for _ in range(30)]
        assert "brand_new.mp4" in picks

    def test_recently_used_assets_are_deprioritised(self) -> None:
        """Uniform random would pick ~50/50; LRU must favour the older asset."""
        lib = AssetLibrary(
            hooks=("fresh.mp4", "ancient.mp4"), bodies=("b.mp4",), music=(),
            captions=tuple(f"c{i}" for i in range(50)),
        )
        history = History(entries=[
            entry(Selection(hook="fresh.mp4", bodies=("b.mp4",), music=None,
                            caption="c0"), NOW - timedelta(days=1)),
            entry(Selection(hook="ancient.mp4", bodies=("b.mp4",), music=None,
                            caption="c1"), NOW - timedelta(days=120)),
        ])
        sel = make_selector(seed=11, hook_cooldown_days=0, caption_cooldown_days=0)
        picks = [sel.select_one(lib, history, 1).selection.hook for _ in range(100)]
        assert picks.count("ancient.mp4") > picks.count("fresh.mp4")


class TestLibraryValidation:
    def test_empty_hooks_is_a_selection_error(self) -> None:
        lib = AssetLibrary(hooks=(), bodies=("b",), music=(), captions=("c",))
        with pytest.raises(SelectionError, match="hooks"):
            make_selector().select_one(lib, History(), 1)

    def test_empty_captions_is_a_selection_error(self) -> None:
        lib = AssetLibrary(hooks=("h",), bodies=("b",), music=(), captions=())
        with pytest.raises(SelectionError, match="captions"):
            make_selector().select_one(lib, History(), 1)

    def test_too_few_bodies_for_bodies_per_video(self) -> None:
        lib = AssetLibrary(hooks=("h",), bodies=("b1", "b2"), music=(), captions=("c",))
        with pytest.raises(SelectionError, match="zero combinations"):
            make_selector().select_batch(lib, History(), 1, 5)

    def test_music_is_optional(self) -> None:
        lib = AssetLibrary(hooks=("h",), bodies=("b",), music=(), captions=("c1", "c2"))
        assert make_selector().select_one(lib, History(), 1).selection.music is None


class TestCeilingAndRunway:
    def test_ceiling_multiplies_the_dimensions(self) -> None:
        lib = make_library(hooks=5, bodies=6, music=3, captions=8)
        assert lib.ceiling(1) == 5 * 6 * 3 * 8

    def test_ceiling_uses_combinations_for_multi_body(self) -> None:
        lib = make_library(hooks=2, bodies=4, music=1, captions=1)
        assert lib.ceiling(2) == 2 * 6 * 1 * 1  # C(4,2) == 6

    def test_ceiling_treats_no_music_as_one_option(self) -> None:
        lib = AssetLibrary(hooks=("h",), bodies=("b",), music=(), captions=("c1", "c2"))
        assert lib.ceiling(1) == 2

    def test_runway_reports_days_until_first_repeat(self) -> None:
        lib = make_library(hooks=5, bodies=6, music=3, captions=8)  # 720 combos
        assert days_until_first_repeat(lib, History(), 1, 6) == 120.0

    def test_runway_accounts_for_history(self) -> None:
        lib = make_library(hooks=5, bodies=6, music=3, captions=8)
        hist = History(entries=[
            entry(Selection(hook=f"h{i}", bodies=("b",), music=None, caption=f"c{i}"),
                  NOW) for i in range(600)
        ])
        assert days_until_first_repeat(lib, hist, 1, 6) == 20.0

    def test_ceiling_is_logged_each_render(self) -> None:
        """SPEC §10 — log the combinatorial ceiling every render."""
        import io

        stream = io.StringIO()
        sel = Selector(SelectionConfig(), FrozenClock(NOW), SeededRng(1),
                       StructuredLogger({}, stream))
        sel.select_batch(make_library(), History(), 3, 1)
        assert "combinatorial_ceiling" in stream.getvalue()


class TestMusicSegments:
    """Whole songs cut into beds, rather than pre-clipped snippets."""

    def lib_with_durations(self, seconds: float = 180.0, segment: float = 15.0):
        return AssetLibrary(
            hooks=("h1.mp4", "h2.mp4"),
            bodies=("b1.mp4", "b2.mp4"),
            music=("song_a.mp3", "song_b.mp3"),
            captions=tuple(f"c{i}" for i in range(6)),
            music_durations={"song_a.mp3": seconds, "song_b.mp3": seconds},
            music_segment_sec=segment,
        )

    def test_a_long_track_yields_many_segments(self) -> None:
        lib = self.lib_with_durations(180.0, 15.0)
        assert lib.segments_for("song_a.mp3") == 12

    def test_unknown_duration_degrades_to_one_segment(self) -> None:
        """No probe data must still work — just always from 0:00."""
        lib = AssetLibrary(hooks=("h",), bodies=("b",), music=("m.mp3",),
                           captions=("c",))
        assert lib.segments_for("m.mp3") == 1
        assert lib.offset_for("m.mp3", 0) == 0.0

    def test_track_shorter_than_one_segment_yields_one(self) -> None:
        lib = self.lib_with_durations(8.0, 15.0)
        assert lib.segments_for("song_a.mp3") == 1

    def test_intro_skip_shifts_offsets(self) -> None:
        lib = AssetLibrary(
            hooks=("h",), bodies=("b",), music=("m.mp3",), captions=("c",),
            music_durations={"m.mp3": 100.0},
            music_segment_sec=10.0, music_skip_intro_sec=20.0,
        )
        assert lib.offset_for("m.mp3", 0) == 20.0
        assert lib.segments_for("m.mp3") == 8   # (100-20)/10

    def test_ceiling_counts_segments_not_tracks(self) -> None:
        """3 songs x 12 segments is 36 beds, not 3 — the point of the feature."""
        lib = AssetLibrary(
            hooks=("h",), bodies=("b",), captions=("c",),
            music=("a.mp3", "b.mp3", "c.mp3"),
            music_durations={"a.mp3": 180.0, "b.mp3": 180.0, "c.mp3": 180.0},
            music_segment_sec=15.0,
        )
        assert lib.total_music_options() == 36
        assert lib.ceiling(1) == 36

    def test_selection_carries_a_quantised_offset(self) -> None:
        lib = self.lib_with_durations()
        for _ in range(20):
            out = make_selector(seed=5).select_one(lib, History(), 1)
            offset = out.selection.music_offset_sec
            assert offset % 15.0 == 0, "offsets must snap to the grid"
            assert 0 <= offset < 180.0

    def test_offsets_actually_vary_across_a_batch(self) -> None:
        outcomes = make_selector(seed=9).select_batch(
            self.lib_with_durations(), History(), 20, 1
        )
        offsets = {o.selection.music_offset_sec for o in outcomes}
        assert len(offsets) > 1, "every video got the same bed"

    def test_same_track_different_offset_is_not_a_duplicate(self) -> None:
        """Two beds cut from one song are different content, not a repeat."""
        a = Selection(hook="h", bodies=("b",), music="m.mp3", caption="c",
                      music_offset_sec=0.0)
        b = Selection(hook="h", bodies=("b",), music="m.mp3", caption="c",
                      music_offset_sec=30.0)
        dims = list(DedupeDimension)
        assert tuple_hash(a, dims) != tuple_hash(b, dims)

    def test_identical_offsets_still_collide(self) -> None:
        a = Selection(hook="h", bodies=("b",), music="m.mp3", caption="c",
                      music_offset_sec=30.0)
        b = Selection(hook="h", bodies=("b",), music="m.mp3", caption="c",
                      music_offset_sec=30.0)
        dims = list(DedupeDimension)
        assert tuple_hash(a, dims) == tuple_hash(b, dims)

    def test_offsets_are_deterministic_under_a_fixed_seed(self) -> None:
        lib = self.lib_with_durations()
        a = make_selector(seed=3).select_batch(lib, History(), 10, 1)
        b = make_selector(seed=3).select_batch(lib, History(), 10, 1)
        assert [o.selection.music_offset_sec for o in a] == \
               [o.selection.music_offset_sec for o in b]

    def test_no_music_means_no_offset(self) -> None:
        lib = AssetLibrary(hooks=("h",), bodies=("b",), music=(),
                           captions=("c1", "c2"))
        out = make_selector().select_one(lib, History(), 1)
        assert out.selection.music is None
        assert out.selection.music_offset_sec == 0.0


class TestWithinBatchRecency:
    """The batch must not pick as if none of its own choices had happened.

    Before this, ``history`` did not change while a batch was built, so every
    pick in a night saw identical last-used data. Whichever clip started the
    evening least-recently-used stayed the heaviest-weighted choice for the
    whole batch and the night clustered on it — the exact failure LRU
    weighting exists to prevent.
    """

    def library(self, bodies: int = 4) -> AssetLibrary:
        return AssetLibrary(
            hooks=("h1.mp4", "h2.mp4", "h3.mp4"),
            bodies=tuple(f"b{i}.mp4" for i in range(bodies)),
            music=(),
            captions=tuple(f"c{i}" for i in range(40)),
        )

    def test_a_batch_spreads_across_the_pool(self) -> None:
        sel = make_selector(seed=7, hook_cooldown_days=0, caption_cooldown_days=0)
        outcomes = sel.select_batch(self.library(), History(), 8, 1)
        used = {o.selection.bodies[0] for o in outcomes}
        # Eight picks over four bodies must touch every one of them.
        assert used == set(self.library().bodies)

    def test_no_body_dominates_a_batch(self) -> None:
        from collections import Counter

        sel = make_selector(seed=3, hook_cooldown_days=0, caption_cooldown_days=0)
        outcomes = sel.select_batch(self.library(), History(), 12, 1)
        counts = Counter(o.selection.bodies[0] for o in outcomes)
        # An even split is 3 each. Allow slack for rejection sampling, but a
        # run of the old behaviour regularly put 6+ on one clip.
        assert max(counts.values()) <= 5, counts

    def test_the_batch_is_still_deterministic(self) -> None:
        """Same seed, same history, same picks — the acceptance tests rely on it."""
        first = make_selector(seed=99).select_batch(self.library(), History(), 6, 1)
        second = make_selector(seed=99).select_batch(self.library(), History(), 6, 1)
        assert [o.selection for o in first] == [o.selection for o in second]

    def test_cooldowns_are_not_applied_inside_a_batch(self) -> None:
        """Deliberate: a cooldown is a claim about library size, not a
        within-render rule.

        Three hooks cannot fill twelve videos under a 3-day cooldown. Enforcing
        it inside the batch would relax dedupe on every render of every night
        and bury the signal; ``library_health`` and preflight are where a
        too-small library is reported.
        """
        sel = make_selector(seed=5, hook_cooldown_days=3, caption_cooldown_days=14)
        outcomes = sel.select_batch(self.library(), History(), 12, 1)
        assert all(o.relaxation is Relaxation.NONE for o in outcomes)

    def test_history_is_not_mutated_by_selection(self) -> None:
        """Picks are not committed history — the caller writes that after the
        videos actually render."""
        history = History()
        make_selector(seed=1).select_batch(self.library(), history, 5, 1)
        assert history.entries == []


class TestRankWeighting:
    def test_never_used_outranks_everything(self) -> None:
        weights = _lru_weights(
            ("used", "fresh"),
            {"used": NOW - timedelta(days=1)},
            NOW,
        )
        assert weights[1] > weights[0]

    def test_order_is_by_recency_not_elapsed_time(self) -> None:
        """Scale-free: a microsecond apart ranks the same as a month apart.

        This is the whole point — within one batch every pick shares a moment,
        and an elapsed-days formula rounded them all to the same weight.
        """
        close = _lru_weights(
            ("a", "b"),
            {"a": NOW - timedelta(microseconds=2), "b": NOW - timedelta(microseconds=1)},
            NOW,
        )
        far = _lru_weights(
            ("a", "b"),
            {"a": NOW - timedelta(days=60), "b": NOW - timedelta(days=1)},
            NOW,
        )
        assert close == far
        assert close[0] > close[1]  # 'a' is older in both

    def test_the_most_recent_asset_stays_reachable(self) -> None:
        """Weight 0 would ban it outright; that is what cooldowns are for."""
        weights = _lru_weights(
            ("a", "b", "c"),
            {"a": NOW - timedelta(days=3), "b": NOW - timedelta(days=2),
             "c": NOW - timedelta(days=1)},
            NOW,
        )
        assert min(weights) >= 1.0

    def test_an_empty_pool_is_not_an_error(self) -> None:
        assert _lru_weights((), {}, NOW) == []


class TestVariableBodyCount:
    """Structural variation: a two-body cut is a different shape *and* a
    different length from a one-body cut, from the same four clips."""

    def library(self, bodies: int = 4) -> AssetLibrary:
        return AssetLibrary(
            hooks=("h1", "h2", "h3"),
            bodies=tuple(f"b{i}" for i in range(bodies)),
            music=(),
            captions=tuple(f"c{i}" for i in range(40)),
        )

    def test_a_range_produces_more_than_one_shape(self) -> None:
        sel = make_selector(seed=4, hook_cooldown_days=0, caption_cooldown_days=0)
        outcomes = sel.select_batch(self.library(), History(), 20, 1, 2)
        sizes = {len(o.selection.bodies) for o in outcomes}
        assert sizes == {1, 2}

    def test_no_range_keeps_every_video_the_same_shape(self) -> None:
        sel = make_selector(seed=4, hook_cooldown_days=0, caption_cooldown_days=0)
        outcomes = sel.select_batch(self.library(), History(), 12, 2)
        assert {len(o.selection.bodies) for o in outcomes} == {2}

    def test_counts_stay_inside_the_range(self) -> None:
        sel = make_selector(seed=9, hook_cooldown_days=0, caption_cooldown_days=0)
        for o in sel.select_batch(self.library(), History(), 25, 2, 3):
            assert 2 <= len(o.selection.bodies) <= 3

    def test_the_range_is_clamped_to_the_library(self) -> None:
        """Asking for up to five bodies from a library of two must not fail;
        it just cannot exceed what exists."""
        sel = make_selector(seed=2, hook_cooldown_days=0, caption_cooldown_days=0)
        outcomes = sel.select_batch(self.library(bodies=2), History(), 8, 1, 5)
        assert all(len(o.selection.bodies) <= 2 for o in outcomes)

    def test_bodies_within_one_video_are_distinct(self) -> None:
        sel = make_selector(seed=6, hook_cooldown_days=0, caption_cooldown_days=0)
        for o in sel.select_batch(self.library(), History(), 20, 1, 3):
            assert len(set(o.selection.bodies)) == len(o.selection.bodies)

    def test_different_shapes_are_different_combinations(self) -> None:
        """One body and two bodies hash differently, so both count toward the
        ceiling rather than one replacing the other."""
        one = Selection(hook="h1", bodies=("b0",), music=None, caption="c")
        two = Selection(hook="h1", bodies=("b0", "b1"), music=None, caption="c")
        dims = list(DedupeDimension)
        assert tuple_hash(one, dims) != tuple_hash(two, dims)

    def test_reordering_is_still_not_a_new_combination(self) -> None:
        """Deliberate. The same two clips in a different order is very nearly
        the same video to a viewer, and treating it as new would let visibly
        similar cuts through."""
        ab = Selection(hook="h1", bodies=("b0", "b1"), music=None, caption="c")
        ba = Selection(hook="h1", bodies=("b1", "b0"), music=None, caption="c")
        dims = list(DedupeDimension)
        assert tuple_hash(ab, dims) == tuple_hash(ba, dims)


class TestCeilingOverARange:
    def test_each_count_contributes_its_own_combinations(self) -> None:
        lib = AssetLibrary(hooks=("h",), bodies=("a", "b", "c", "d"),
                           music=(), captions=("c1",))
        # C(4,1)=4 and C(4,2)=6, so a 1-2 range offers 10 body shapes.
        assert lib.ceiling(1) == 4
        assert lib.ceiling(1, 2) == 10
        assert lib.ceiling(2, 2) == 6

    def test_a_max_below_the_min_is_ignored_not_negative(self) -> None:
        lib = AssetLibrary(hooks=("h",), bodies=("a", "b"), music=(),
                           captions=("c1",))
        assert lib.ceiling(2, 1) == lib.ceiling(2)

    def test_a_max_beyond_the_library_is_clamped(self) -> None:
        lib = AssetLibrary(hooks=("h",), bodies=("a", "b"), music=(),
                           captions=("c1",))
        # C(2,1)+C(2,2) = 3, and there is no third body to ask for.
        assert lib.ceiling(1, 9) == 3


class TestPerformanceWeighting:
    """Favouring what works, without letting it run away.

    Weighting toward winners is a feedback loop by construction: a clip that
    is picked more gathers more evidence, which gets it picked more. These
    tests are mostly about the brakes.
    """

    MEDIANS = {"best": 2000.0, "mid": 800.0, "worst": 300.0}
    POOL = ["best", "mid", "worst"]

    def test_zero_weight_changes_nothing(self) -> None:
        assert performance_multipliers(self.POOL, self.MEDIANS, 0.0, 3.0) == [1.0] * 3

    def test_the_best_is_favoured(self) -> None:
        best, mid, worst = performance_multipliers(
            self.POOL, self.MEDIANS, 1.0, 3.0
        )
        assert best > mid > worst

    def test_the_advantage_is_capped(self) -> None:
        """Raw medians differ 6.7x here. Uncapped, one lucky clip would take
        almost every slot and never be disproved."""
        best, _, worst = performance_multipliers(
            self.POOL, self.MEDIANS, 1.0, 3.0
        )
        assert best / worst == pytest.approx(3.0)

    def test_an_enormous_gap_is_still_capped(self) -> None:
        extreme = {"best": 500_000.0, "mid": 800.0, "worst": 1.0}
        best, _, worst = performance_multipliers(self.POOL, extreme, 1.0, 3.0)
        assert best / worst == pytest.approx(3.0)

    def test_ranking_not_magnitude_decides(self) -> None:
        """Social metrics span orders of magnitude and the size of a gap is
        mostly noise; the order is the durable part."""
        a = performance_multipliers(self.POOL, self.MEDIANS, 1.0, 3.0)
        b = performance_multipliers(
            self.POOL, {"best": 2001.0, "mid": 2000.0, "worst": 1999.0}, 1.0, 3.0
        )
        assert a == b

    def test_nothing_is_ever_zeroed(self) -> None:
        """A bad early run has to be recoverable, or one unlucky week retires
        a clip permanently."""
        assert min(performance_multipliers(self.POOL, self.MEDIANS, 1.0, 10.0)) >= 1.0

    def test_an_unmeasured_clip_sits_in_the_middle(self) -> None:
        """Neither rewarded nor punished for being new — punished, and a fresh
        clip could never gather the data that would clear it."""
        pool = [*self.POOL, "brand_new"]
        *_, fresh = performance_multipliers(pool, self.MEDIANS, 1.0, 3.0)
        assert 1.0 < fresh < 3.0

    def test_a_single_measurement_is_not_a_comparison(self) -> None:
        assert performance_multipliers(
            ["only", "other"], {"only": 999.0}, 1.0, 3.0
        ) == [1.0, 1.0]

    def test_weighting_shifts_the_mix_without_starving_anyone(self) -> None:
        from collections import Counter

        lib = AssetLibrary(
            hooks=tuple(f"h{i}" for i in range(6)), bodies=("b1", "b2"),
            music=(), captions=tuple(f"c{i}" for i in range(40)),
        )
        perf = {"hook": {f"h{i}": float(100 * (i + 1)) for i in range(6)}}
        sel = make_selector(seed=7, hook_cooldown_days=0, caption_cooldown_days=0,
                            performance_weight=1.0)
        picks = Counter(
            o.selection.hook
            for o in sel.select_batch(lib, History(), 120, 1, performance=perf)
        )
        assert picks["h5"] > picks["h0"], "the better hook should win more slots"
        # Recency weighting still spreads underneath, so nothing is starved.
        assert all(picks[f"h{i}"] >= 5 for i in range(6))


class TestSelectBatchMulti:
    """HANDOFF phase 1: multiple creatives per campaign.

    ``select_batch_multi`` is the seam this delegates to — ``select_one``
    itself is untouched, so these are really testing that a weighted creative
    is picked per slot and that each creative's own history/recency/dedupe
    stays walled off from every other creative's.
    """

    def _two_libraries(self, *, same_names: bool = False):
        if same_names:
            # Deliberately reused filenames: two creatives each have their
            # own Release tag, so "hook_00.mp4" in creative A and creative B
            # are different files that happen to share a name. Isolation must
            # hold even then.
            a = make_library(hooks=4, bodies=4, music=0, captions=20)
            b = make_library(hooks=4, bodies=4, music=0, captions=20)
        else:
            a = AssetLibrary(
                hooks=tuple(f"a_hook_{i:02d}.mp4" for i in range(4)),
                bodies=tuple(f"a_body_{i:02d}.mp4" for i in range(4)),
                music=(), captions=tuple(f"a caption {i}" for i in range(20)),
            )
            b = AssetLibrary(
                hooks=tuple(f"b_hook_{i:02d}.mp4" for i in range(4)),
                bodies=tuple(f"b_body_{i:02d}.mp4" for i in range(4)),
                music=(), captions=tuple(f"b caption {i}" for i in range(20)),
            )
        return a, b

    def test_never_mixes_clips_across_creatives(self) -> None:
        a, b = self._two_libraries()
        sel = make_selector(seed=11, hook_cooldown_days=0, caption_cooldown_days=0)
        pools = {"a": (a, History()), "b": (b, History())}
        picks = sel.select_batch_multi(pools, {"a": 1.0, "b": 1.0}, 60, 1)

        assert len(picks) == 60
        assert {name for name, _ in picks} == {"a", "b"}, \
            "both creatives should win at least one slot at equal weight"
        for name, outcome in picks:
            selection = outcome.selection
            pool = a if name == "a" else b
            other = b if name == "a" else a
            assert selection.hook in pool.hooks
            assert selection.hook not in other.hooks
            assert set(selection.bodies) <= set(pool.bodies)
            assert not set(selection.bodies) & set(other.bodies)

    def test_an_exhausted_creative_sits_out_instead_of_failing_the_batch(self) -> None:
        """One song with nothing left to post used to fail the whole account's
        render; now the other songs fill the batch, and a batch with nothing
        left anywhere comes back short instead of raising."""
        a, b = self._two_libraries()
        sel = make_selector(seed=3, hook_cooldown_days=0, caption_cooldown_days=0)
        real = sel.select_one

        def select_one(library, *args, **kwargs):
            if library is a:
                raise SelectionError("no valid combination exists; library has 0 hooks")
            return real(library, *args, **kwargs)

        sel.select_one = select_one
        picks = sel.select_batch_multi({"a": (a, History()), "b": (b, History())}, {"a": 9.0, "b": 1.0}, 4, 1)
        assert len(picks) == 4 and {n for n, _ in picks} == {"b"}

        sel.select_one = lambda *args, **kwargs: (_ for _ in ()).throw(SelectionError("empty"))
        assert sel.select_batch_multi({"a": (a, History()), "b": (b, History())}, {"a": 1.0, "b": 1.0}, 4, 1) == []

    def test_a_single_clip_creative_is_not_picked_twice_while_others_wait(self) -> None:
        """One video per song (the studio styles): three posts in a batch must be
        three different videos, not the same clip with two captions."""
        pools = {
            name: (
                AssetLibrary(
                    hooks=(f"{name}_hook.mp4",), bodies=(), music=(),
                    captions=tuple(f"{name} caption {i}" for i in range(10)),
                    bodies_required=False,
                ),
                History(),
            )
            for name in ("suspended", "fixation", "full_ride", "myth")
        }
        for seed in range(25):
            sel = make_selector(seed=seed, hook_cooldown_days=0, caption_cooldown_days=0)
            picks = sel.select_batch_multi(
                pools, {"suspended": 5.0, "fixation": 1.0, "full_ride": 1.0, "myth": 1.0}, 3, 0
            )
            assert len({name for name, _ in picks}) == 3, seed
        # more slots than videos: every video once before any repeats
        sel = make_selector(seed=1, hook_cooldown_days=0, caption_cooldown_days=0)
        picks = sel.select_batch_multi(pools, {n: 1.0 for n in pools}, 6, 0)
        assert len({name for name, _ in picks[:4]}) == 4

    def test_a_video_from_yesterdays_batch_waits_for_the_unseen_ones(self) -> None:
        """Across batches too: a single-clip creative rendered within the hook
        cooldown sits out while another creative's clip has not been used."""
        def lib(name):
            return AssetLibrary(
                hooks=(f"{name}_hook.mp4",), bodies=(), music=(),
                captions=tuple(f"{name} caption {i}" for i in range(10)),
                bodies_required=False,
            )
        seen = History(entries=[entry(
            Selection(hook="suspended_hook.mp4", bodies=(), music=None, caption="suspended caption 0"),
            NOW - timedelta(hours=3),
        )])
        for seed in range(20):
            pools = {"suspended": (lib("suspended"), seen), "fixation": (lib("fixation"), History()),
                     "full_ride": (lib("full_ride"), History())}
            sel = make_selector(seed=seed, hook_cooldown_days=3, caption_cooldown_days=0)
            picks = sel.select_batch_multi(pools, {"suspended": 9.0, "fixation": 1.0, "full_ride": 1.0}, 2, 0)
            assert {name for name, _ in picks} == {"fixation", "full_ride"}, seed

    def test_one_creatives_exhausted_history_does_not_touch_another(self) -> None:
        """The whole point of separate pools: A being tapped out cannot cool
        down or relax B, even when their filenames are identical."""
        a, b = self._two_libraries(same_names=True)
        sel = make_selector(seed=3, hook_cooldown_days=3, caption_cooldown_days=14)

        # Every one of A's hooks was used an hour ago — all within the 3-day
        # hook cooldown, so A cannot pick at Relaxation.NONE and must relax.
        # B's history is empty and, if pools are properly isolated from each
        # other, must never need to.
        now = NOW
        exhausted = History(entries=[
            entry(
                Selection(hook=h, bodies=(bd,), music=None, caption=c),
                now - timedelta(hours=1),
            )
            for h in a.hooks for bd in a.bodies for c in a.captions[:1]
        ])
        pools = {"a": (a, exhausted), "b": (b, History())}

        picks = sel.select_batch_multi(pools, {"a": 1.0, "b": 1.0}, 40, 1)
        by_creative = {"a": [], "b": []}
        for name, outcome in picks:
            by_creative[name].append(outcome)

        assert by_creative["b"], "expected at least one slot to land on b"
        assert all(
            o.relaxation is Relaxation.NONE for o in by_creative["b"]
        ), "b's history is untouched and empty — it must never need to relax"

    def test_no_repeats_draws_past_spent_songs_to_unposted_videos(self) -> None:
        """tiny_code, 2026-12-06: three songs whose only video was posted 12 days ago (outside the 10-day
        cooldown, so they look fresh to the spread) and one song with two unposted videos. With repeats off,
        every slot must land on an unposted video instead of drawing a spent song and dropping the pick."""
        def lib(name, hooks):
            return AssetLibrary(
                hooks=tuple(hooks), bodies=(), music=(),
                captions=tuple(f"{name} caption {i}" for i in range(24)), bodies_required=False,
            )
        dims = [DedupeDimension.HOOK]
        old = NOW - timedelta(days=12)
        pools = {
            name: (lib(name, [f"{name}.mp4"]), History(entries=[
                entry(Selection(hook=f"{name}.mp4", bodies=(), music=None, caption=f"{name} caption 0"), old, dims),
            ]))
            for name in ("suspended", "notta", "subway")
        }
        pools["talk"] = (lib("talk", ["talk_a.mp4", "talk_b.mp4"]), History())
        weights = {"suspended": 5.0, "notta": 5.0, "subway": 5.0, "talk": 1.0}
        for seed in range(30):
            sel = make_selector(seed=seed, dedupe_on=dims, hook_cooldown_days=10, caption_cooldown_days=0)
            picks = sel.select_batch_multi(pools, weights, 3, 0, repeats=False)
            assert all(o.relaxation is Relaxation.NONE for _, o in picks), seed
            assert {o.selection.hook for _, o in picks} == {"talk_a.mp4", "talk_b.mp4"}, seed
        # the default keeps the old behaviour: spent songs still come back as relaxed picks
        sel = make_selector(seed=1, dedupe_on=dims, hook_cooldown_days=10, caption_cooldown_days=0)
        picks = sel.select_batch_multi(pools, weights, 3, 0)
        assert len(picks) == 3

    def test_weights_shift_the_pick_rate(self) -> None:
        # Weights decide which song gets a slot when there are fewer slots than
        # songs: one slot, drawn 200 times, lands on the 9x song far more often.
        a, b = self._two_libraries()
        pools = {"a": (a, History()), "b": (b, History())}
        counts: Counter[str] = Counter()
        for seed in range(200):
            sel = make_selector(seed=seed, hook_cooldown_days=0, caption_cooldown_days=0)
            counts.update(name for name, _ in sel.select_batch_multi(pools, {"a": 9.0, "b": 1.0}, 1, 1))
        assert counts["a"] > 130
        assert counts["b"] < 70

    def test_a_song_does_not_repeat_in_a_day_while_others_are_unused(self) -> None:
        a, b = self._two_libraries()
        sel = make_selector(seed=5, hook_cooldown_days=0, caption_cooldown_days=0)
        pools = {"a": (a, History()), "b": (b, History())}
        picks = [name for name, _ in sel.select_batch_multi(pools, {"a": 9.0, "b": 1.0}, 6, 1)]
        counts = Counter(picks)
        assert counts["a"] == counts["b"] == 3      # the heavy song cannot take the day

    def test_a_favoured_clip_is_picked_more_often(self) -> None:
        # selection.favour_styles: the band's own footage clips get a boost within their song
        lib = make_library(hooks=4)
        favoured = lib.hooks[0]
        hits = 0
        for seed in range(200):
            sel = make_selector(seed=seed, hook_cooldown_days=0, caption_cooldown_days=0)
            (name, out), = sel.select_batch_multi({"a": (lib, History())}, {"a": 1.0}, 1, 1, boost={"a": {favoured: 3.0}})
            hits += out.selection.hook == favoured
        assert hits > 85          # 3 of 6 weight-units: about half, against a quarter unboosted

    def test_an_opening_line_is_not_reused_across_songs(self) -> None:
        # Every song's bank holds the same lines; the account should run through
        # them before opening two posts with the same one.
        lines = ("line one", "line two", "line three", "line four")
        def lib(tag: str) -> AssetLibrary:
            return AssetLibrary(
                hooks=tuple(f"{tag}_h{i}.mp4" for i in range(6)), bodies=(f"{tag}_b.mp4",), music=(),
                captions=tuple(f"{ln}\n{tag} – Close Quarters" for ln in lines),
            )
        pools = {"a": (lib("a"), History()), "b": (lib("b"), History())}
        sel = make_selector(seed=3, hook_cooldown_days=0, caption_cooldown_days=0)
        picks = sel.select_batch_multi(pools, {"a": 1.0, "b": 1.0}, 4, 1)
        openers = [o.selection.caption.split("\n")[0] for _, o in picks]
        assert sorted(openers) == sorted(lines)

    def test_equal_weights_split_roughly_evenly(self) -> None:
        a, b = self._two_libraries()
        sel = make_selector(seed=9, hook_cooldown_days=0, caption_cooldown_days=0)
        pools = {"a": (a, History()), "b": (b, History())}

        even = sel.select_batch_multi(pools, {"a": 1.0, "b": 1.0}, 200, 1)
        counts = Counter(name for name, _ in even)
        assert 70 < counts["a"] < 130
        assert 70 < counts["b"] < 130

    def test_performance_is_looked_up_per_creative(self) -> None:
        """Two creatives can share a filename; a performance boost recorded
        for A's clip must never be applied to B's same-named clip."""
        a, b = self._two_libraries(same_names=True)
        sel = make_selector(seed=13, hook_cooldown_days=0, caption_cooldown_days=0,
                            performance_weight=1.0)
        pools = {"a": (a, History()), "b": (b, History())}
        # Only A's performance is provided; B gets none at all.
        performance = {"a": {"hook": {a.hooks[0]: 999.0, a.hooks[1]: 1.0}}}

        picks = sel.select_batch_multi(
            pools, {"a": 1.0, "b": 1.0}, 80, 1, performance=performance
        )
        a_hooks = Counter(o.selection.hook for name, o in picks if name == "a")
        b_hooks = Counter(o.selection.hook for name, o in picks if name == "b")

        # a's boosted hook wins far more of a's own slots than its unboosted
        # sibling of the same name.
        assert a_hooks[a.hooks[0]] > a_hooks[a.hooks[1]]
        # b has no performance data at all, so its identically-named hooks[0]
        # must not inherit a's boost — recency weighting alone governs b, and
        # every one of its hooks stays reachable.
        assert all(b_hooks[h] > 0 for h in b.hooks)


class TestSharedClipPool:
    """Songs that share one clip library (``shared_videos``) share each clip's cooldown.

    closequarters: six songs over the same 15 meme clips, each song's history
    seen alone, so hook_05 went out eleven times in a week (three in one day).
    """

    @staticmethod
    def _pools(history_b: History | None = None):
        lib = AssetLibrary(
            hooks=tuple(f"hook_{i:02d}.mp4" for i in range(4)),
            bodies=(), music=(), captions=("a\\nx", "b\\nx", "c\\nx"),
            bodies_required=False,
        )
        return {"a": (lib, History()), "b": (lib, history_b or History())}

    def test_clip_used_under_one_song_cools_for_the_other(self) -> None:
        used = Selection(hook="hook_00.mp4", bodies=(), music=None, caption="a\\nx")
        pools = self._pools(History(entries=[entry(used, NOW - timedelta(days=5))]))
        sel = make_selector(hook_cooldown_days=21, caption_cooldown_days=0)
        picks = sel.select_batch_multi(
            pools, {"a": 1.0, "b": 1.0}, 3, 0, visual_pools={"a": "pool", "b": "pool"},
        )
        strict = [o.selection.hook for _, o in picks if o.relaxation is Relaxation.NONE]
        assert "hook_00.mp4" not in strict
        assert len(strict) == len(set(strict)) == 3      # and no clip twice tonight, across songs

    def test_without_pools_songs_stay_independent(self) -> None:
        used = Selection(hook="hook_00.mp4", bodies=(), music=None, caption="a\\nx")
        pools = self._pools(History(entries=[entry(used, NOW - timedelta(days=5))]))
        sel = make_selector(hook_cooldown_days=21, caption_cooldown_days=0)
        hooks = {
            o.selection.hook
            for seed in range(30)
            for name, o in make_selector(seed, hook_cooldown_days=21, caption_cooldown_days=0)
            .select_batch_multi(pools, {"a": 1.0, "b": 0.0}, 1, 0)
        }
        assert "hook_00.mp4" in hooks

    def test_pool_runs_dry_instead_of_repeating(self) -> None:
        sel = make_selector(hook_cooldown_days=21, caption_cooldown_days=0)
        picks = sel.select_batch_multi(
            self._pools(), {"a": 1.0, "b": 1.0}, 8, 0, visual_pools={"a": "pool", "b": "pool"},
        )
        strict = [o.selection.hook for _, o in picks if o.relaxation is Relaxation.NONE]
        assert sorted(strict) == [f"hook_{i:02d}.mp4" for i in range(4)]

    def test_an_account_versions_clip_counts_as_used(self) -> None:
        used = Selection(hook="hook_00.mp4", bodies=(), music=None, caption="a\\nx")
        e = entry(used, NOW - timedelta(days=2)).model_copy(
            update={"variants": {"tt": {"hook": "hook_01.mp4"}}}
        )
        pools = self._pools(History(entries=[e]))
        sel = make_selector(hook_cooldown_days=21, caption_cooldown_days=0)
        picks = sel.select_batch_multi(
            pools, {"a": 1.0, "b": 1.0}, 4, 0, visual_pools={"a": "pool", "b": "pool"},
        )
        strict = {o.selection.hook for _, o in picks if o.relaxation is Relaxation.NONE}
        assert strict == {"hook_02.mp4", "hook_03.mp4"}
