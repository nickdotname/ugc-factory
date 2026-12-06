"""Combination picking and dedupe (SPEC §10).

Responsibility: choose ``(hook, body…, music, caption)`` tuples that have not
been used before, respecting per-dimension cooldowns, and say loudly when the
library is too small to keep doing so.

Pure functions over injected ``Clock`` and ``Rng`` (SPEC §2.2) — given a fixed
seed and a fixed history, this module produces identical picks every time, which
is what makes the acceptance tests in SPEC §14 meaningful rather than flaky.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Iterable, Mapping, Sequence

from src.config import DedupeDimension, SelectionConfig
from src.errors import SelectionError
from src.logging import StructuredLogger
from src.models import History, HistoryEntry, Selection
from src.ports import Clock, Rng


class Relaxation(str, Enum):
    """How far the selector had to bend its rules to find a pick.

    SPEC §10 fixes the order: hook cooldown, then caption cooldown, then
    full-tuple dedupe. Each step is strictly more permissive than the last, and
    any step past ``NONE`` means the library is too small for the cadence and
    must be reported.
    """

    NONE = "none"
    HOOK_COOLDOWN = "hook_cooldown"
    CAPTION_COOLDOWN = "caption_cooldown"
    TUPLE_DEDUPE = "tuple_dedupe"


#: The ladder, most restrictive first. Order is load-bearing: relaxing tuple
#: dedupe first would produce visible exact repeats while cooldowns — a much
#: softer constraint — were still being honoured.
RELAXATION_ORDER: tuple[Relaxation, ...] = (
    Relaxation.NONE,
    Relaxation.HOOK_COOLDOWN,
    Relaxation.CAPTION_COOLDOWN,
    Relaxation.TUPLE_DEDUPE,
)


@dataclass(frozen=True)
class AssetLibrary:
    """The pool of parts available for one campaign, by filename."""

    hooks: tuple[str, ...]
    bodies: tuple[str, ...]
    music: tuple[str, ...]
    captions: tuple[str, ...]
    #: Track filename -> duration in seconds. Empty means "unknown", which
    #: degrades to a single segment per track starting at 0:00 — the old
    #: behaviour, so a campaign that cannot probe still works.
    music_durations: Mapping[str, float] = field(default_factory=dict)
    #: Grid the offsets snap to. Mirrors composition.music_segment_sec.
    music_segment_sec: float = 15.0
    music_skip_intro_sec: float = 0.0
    #: Track filename -> exact start points. A track with cues starts only at
    #: one of them; the grid above is for tracks that have none.
    music_cues: Mapping[str, tuple[float, ...]] = field(default_factory=dict)
    #: False for a single-clip campaign, where an empty body pool is the
    #: intended shape rather than a missing upload.
    bodies_required: bool = True

    def validate(self) -> None:
        """Fail loud on an unusable library rather than picking from nothing."""
        required = [("hooks", self.hooks), ("captions", self.captions)]
        if self.bodies_required:
            required.insert(1, ("bodies", self.bodies))
        empty = [name for name, pool in required if not pool]
        if empty:
            raise SelectionError(
                f"asset library is missing required parts: {', '.join(empty)}"
            )

    def segments_for(self, track: str) -> int:
        """How many distinct beds one track yields.

        Because the renderer loops the track, an offset near the end is fine —
        it wraps. So this depends only on track length, not on video length.
        """
        cues = self.music_cues.get(track)
        if cues:
            return len(cues)
        duration = self.music_durations.get(track, 0.0)
        usable = duration - self.music_skip_intro_sec
        if usable <= 0 or self.music_segment_sec <= 0:
            return 1
        return max(1, int(usable // self.music_segment_sec))

    def offset_for(self, track: str, segment: int) -> float:
        """Start time in seconds for a given segment index."""
        cues = self.music_cues.get(track)
        if cues:
            return cues[segment % len(cues)]
        return self.music_skip_intro_sec + segment * self.music_segment_sec

    def total_music_options(self) -> int:
        """Every (track, segment) pair — the real size of the music dimension."""
        if not self.music:
            return 1
        return sum(self.segments_for(t) for t in self.music)

    def ceiling(self, bodies_per_video: int, bodies_max: int | None = None) -> int:
        """Total distinct combinations available.

        SPEC §10 asks for this to be logged every render: at 6 posts/day you
        want >= 90 days of unique combos (540) before the first repeat.

        When a range of body counts is allowed, every count contributes its own
        combinations — a one-body cut and a two-body cut are different videos
        and hash differently, so the totals add rather than replace.
        """
        from math import comb

        if len(self.bodies) < bodies_per_video:
            return 0
        # Clamped from both ends: a max below the min would otherwise make the
        # range empty and report zero combinations for a library that has
        # plenty, and a max above the library size cannot be satisfied. Config
        # rejects an inverted range, but this is public and should not depend
        # on the caller having been validated.
        top = min(
            max(bodies_max or bodies_per_video, bodies_per_video),
            len(self.bodies),
        )
        body_combos = sum(
            comb(len(self.bodies), n)
            for n in range(bodies_per_video, top + 1)
        )
        # Counts (track, segment) pairs, not tracks: three songs cut into
        # twelve segments each is thirty-six distinct beds, not three.
        music_options = self.total_music_options()
        return len(self.hooks) * body_combos * music_options * len(self.captions)

    def distinct_visuals(
        self, bodies_per_video: int, bodies_max: int | None = None
    ) -> int:
        """Hook x body combinations only — what a viewer can actually see.

        CONTEXT §3: every runway figure ``ceiling()`` reports counts music and
        caption permutations too, which are a dedupe guarantee, not a variety
        measure — a caption or music-offset change is invisible. This is the
        number that answers "how many different-looking videos exist," which
        is a much smaller and more honest figure to weigh a cadence against.
        """
        from math import comb

        if len(self.bodies) < bodies_per_video:
            return 0
        top = min(
            max(bodies_max or bodies_per_video, bodies_per_video),
            len(self.bodies),
        )
        body_combos = sum(
            comb(len(self.bodies), n)
            for n in range(bodies_per_video, top + 1)
        )
        return len(self.hooks) * body_combos


@dataclass(frozen=True)
class SelectionOutcome:
    """One pick plus how much rule-bending it required."""

    selection: Selection
    relaxation: Relaxation


def tuple_hash(selection: Selection, dimensions: Sequence[DedupeDimension]) -> str:
    """Stable hash of the dimensions a campaign dedupes on.

    Only the configured dimensions contribute, so a campaign that dedupes on
    ``[hook, body]`` treats two tuples differing only by music as the same
    combination — which is what it asked for.

    Sorted-and-joined with a separator that cannot appear in a filename, so
    ``("ab", "c")`` and ``("a", "bc")`` cannot collide.
    """
    parts: list[str] = []
    for dim in sorted(dimensions, key=lambda d: d.value):
        if dim is DedupeDimension.HOOK:
            parts.append(f"hook={selection.hook}")
        elif dim is DedupeDimension.BODY:
            parts.append("body=" + ",".join(sorted(selection.bodies)))
        elif dim is DedupeDimension.MUSIC:
            # The offset is part of the music identity: two beds cut from
            # different points of one track are genuinely different content,
            # and hashing only the filename would collapse them into one.
            offset = f"@{selection.music_offset_sec:.0f}" if selection.music else ""
            parts.append(f"music={selection.music or ''}{offset}")
        elif dim is DedupeDimension.CAPTION:
            # Captions are free text and can be long; hash rather than embed.
            digest = hashlib.sha256(selection.caption.encode("utf-8")).hexdigest()[:16]
            parts.append(f"caption={digest}")
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()


def _last_used(
    entries: Iterable[HistoryEntry], extract: str
) -> dict[str, datetime]:
    """Most recent use time per asset, for cooldowns and LRU weighting."""
    seen: dict[str, datetime] = {}
    for entry in entries:
        values: Sequence[str]
        if extract == "hook":
            values = entry_hooks(entry)
        elif extract == "caption":
            values = (entry.caption,)
        elif extract == "music":
            values = (entry.music,) if entry.music else ()
        else:
            values = entry.bodies
        for value in values:
            prior = seen.get(value)
            if prior is None or entry.timestamp > prior:
                seen[value] = entry.timestamp
    return seen


def entry_hooks(entry: HistoryEntry) -> tuple[str, ...]:
    """Every clip one history entry put out: its own hook and each account version's."""
    extra = tuple(
        v.get("hook", "") for v in (entry.variants or {}).values()
        if v.get("hook") and v.get("hook") != entry.hook
    )
    return (entry.hook, *extra)


def _lru_weights(
    pool: Sequence[str], last_used: Mapping[str, datetime], now: datetime
) -> list[float]:
    """Weight each asset by its position in the recency order.

    SPEC §10: "Weight toward least-recently-used assets, not uniform random —
    uniform random clusters repeats visibly."

    **Rank, not elapsed time.** An earlier version used ``age_in_days + 1``,
    which has no resolution below a day — and a night's batch is picked in one
    instant, so every asset chosen that evening collapsed to the same weight.
    Once each clip had been used once, the remaining twenty-odd picks were
    uniform random, which is precisely what the weighting exists to avoid. It
    showed up in the output as a near-2x spread between the most and least used
    body clip over 148 renders.

    Ranking is scale-free: it discriminates identically whether two uses are a
    month apart or a microsecond apart, so the same function serves the
    across-days case and the within-batch case.

    Never-used assets sort oldest and so carry the maximum weight, which keeps
    SPEC §7's promise that a clip dropped in is picked up promptly. The
    least-weighted asset still has weight 1 rather than 0 — a just-used clip
    stays reachable, because banning it outright is what cooldowns are for.
    """
    if not pool:
        return []
    # Never used sorts first: no timestamp is older than any timestamp.
    floor = datetime.min.replace(tzinfo=now.tzinfo)
    order = sorted(range(len(pool)), key=lambda i: (last_used.get(pool[i]) or floor))

    weights = [0.0] * len(pool)
    for rank, index in enumerate(order):
        # rank 0 is the least recently used and gets the largest weight.
        weights[index] = float(len(pool) - rank)
    return weights


def performance_multipliers(
    pool: Sequence[str],
    medians: Mapping[str, float],
    weight: float,
    max_boost: float,
) -> list[float]:
    """Scale each option by how it has actually performed, gently.

    Ranked rather than proportional. Social metrics span orders of magnitude
    — one video catching an algorithm outruns a hundred — so scaling directly
    by median views would hand a single lucky clip almost every future slot.
    Position in the order is the durable signal; the size of the gap is
    mostly noise.

    Three properties keep this from becoming a feedback loop:

    * an option with no measurement sits at the middle, neither rewarded nor
      punished for being new — otherwise a fresh clip could never earn data;
    * the best option is at most ``max_boost`` times the worst, however far
      apart their numbers are;
    * nothing reaches zero, so every clip keeps a path back into rotation and
      a bad early run is recoverable.
    """
    if weight <= 0 or not pool:
        return [1.0] * len(pool)

    measured = [name for name in pool if name in medians]
    if len(measured) < 2:
        # One measurement is not a comparison, and ranking a field of one
        # would just declare it the winner.
        return [1.0] * len(pool)

    order = sorted(measured, key=lambda n: medians[n])
    position = {name: i / (len(order) - 1) for i, name in enumerate(order)}

    span = max_boost - 1.0
    return [
        1.0 + weight * span * position.get(name, 0.5)
        for name in pool
    ]


class Selector:
    """Picks combinations for one campaign."""

    def __init__(
        self,
        config: SelectionConfig,
        clock: Clock,
        rng: Rng,
        log: StructuredLogger,
        *,
        max_attempts_per_level: int = 400,
    ) -> None:
        self._config = config
        self._clock = clock
        self._rng = rng
        self._log = log
        # Rejection sampling is simple and fast while the library is large
        # relative to history. The cap bounds the pathological case where almost
        # every combination is already used, at which point relaxing is correct.
        self._max_attempts = max_attempts_per_level

    def select_batch(
        self,
        library: AssetLibrary,
        history: History,
        count: int,
        bodies_per_video: int,
        bodies_max: int | None = None,
        performance: Mapping[str, Mapping[str, float]] | None = None,
    ) -> list[SelectionOutcome]:
        """Pick ``count`` combinations, none repeating within the batch.

        Within-batch uniqueness matters independently of history: two identical
        videos scheduled four hours apart is the most visible possible failure.
        """
        library.validate()
        if count <= 0:
            return []

        ceiling = library.ceiling(bodies_per_video, bodies_max)
        self._log.info(
            "combinatorial_ceiling",
            hooks=len(library.hooks),
            bodies=len(library.bodies),
            music=len(library.music),
            captions=len(library.captions),
            bodies_per_video=bodies_per_video,
            total_combinations=ceiling,
            used_combinations=len(history.entries),
        )
        if ceiling == 0:
            raise SelectionError(
                f"library yields zero combinations: {len(library.bodies)} bodies "
                f"cannot fill bodies_per_video={bodies_per_video}"
            )

        outcomes: list[SelectionOutcome] = []
        batch_hashes: set[str] = set()

        # Each pick becomes history for the picks that follow it.
        #
        # Without this the whole batch saw identical last-used data, because
        # ``history`` does not change while the batch is being built. LRU
        # weighting then does nothing *within* a night: whichever clip started
        # the evening with the highest age stayed the heaviest-weighted choice
        # for all of it, so the batch clustered on it — the exact failure the
        # weighting exists to prevent, and measurable in the output as a
        # near-2x spread between the most and least used body clip.
        #
        # Kept separate from ``history`` rather than appended to a copy of it:
        # these picks must not count as committed history for cooldowns or
        # tuple dedupe, only for recency.
        recent: list[HistoryEntry] = []
        now = self._clock.now()

        for _ in range(count):
            outcome = self.select_one(
                library, history, bodies_per_video,
                exclude=batch_hashes, recent=recent, bodies_max=bodies_max,
                performance=performance,
            )
            selection = outcome.selection
            digest = tuple_hash(selection, self._config.dedupe_on)
            batch_hashes.add(digest)
            recent.append(
                HistoryEntry(
                    tuple_hash=digest,
                    # Spaced by a microsecond each so the recency ranking can
                    # order picks made within this batch. Identical stamps
                    # would tie, and ties are what made the weighting inert
                    # here in the first place.
                    timestamp=now + timedelta(microseconds=len(recent)),
                    # No id exists yet — the render has not run. This entry
                    # never leaves this method.
                    item_id="",
                    hook=selection.hook,
                    bodies=selection.bodies,
                    music=selection.music,
                    music_offset_sec=selection.music_offset_sec,
                    caption=selection.caption,
                )
            )
            outcomes.append(outcome)
        return outcomes

    def select_batch_multi(
        self,
        pools: Mapping[str, tuple[AssetLibrary, History]],
        weights: Mapping[str, float],
        count: int,
        bodies_per_video: int,
        bodies_max: int | None = None,
        performance: Mapping[str, Mapping[str, Mapping[str, float]]] | None = None,
        boost: Mapping[str, Mapping[str, float]] | None = None,
        visual_pools: Mapping[str, str] | None = None,
        repeats: bool = True,
    ) -> list[tuple[str, SelectionOutcome]]:
        """Pick ``count`` combinations, weighted-choosing a creative per slot.

        ``repeats=False`` (an account that never reposts, ``selection.repeats``):
        a creative that can only give a relaxed pick (a video already posted)
        sits out like an exhausted one and the slot goes to another creative.
        The caller used to drop such picks after the batch, so a draw that kept
        landing on spent songs left the night empty while other songs still had
        unposted videos (tiny_code, 2026-12-06: 3 picks dropped, 2 fresh videos
        never drawn).

        ``visual_pools`` maps a creative to the clip library its hooks come
        from (its Release tag). Creatives that name the same pool share their
        clips (``shared_videos``): ``hook_05.mp4`` under one song is the very
        same picture as ``hook_05.mp4`` under another. For those, the hook
        cooldown is kept per CLIP across every creative in the pool (and every
        account version of a post, ``HistoryEntry.variants``), and a clip
        already picked in this batch is not picked again for another song.
        Without it, one 15-clip pool shared by six songs let the same meme go
        out eleven times in a week, three times in one day.

        HANDOFF phase 1: "clips never mix across creatives." Each creative in
        ``pools`` gets its own within-batch dedupe set and its own recency
        tracking, built only from *that* creative's ``History`` — so a pick in
        one creative can never be blocked, cooled down, or LRU-weighted by
        what another creative did. This is exactly ``select_one`` used the way
        ``select_batch`` already uses it, just called once per slot against
        whichever creative that slot's weighted draw lands on, instead of
        always the same single library.

        ``performance``, when given, is keyed by creative name first and then
        by dimension — the same shape ``select_one`` expects, just one level
        deeper. Two creatives can legitimately reuse a filename (each has its
        own Release tag), so a single dimension-keyed dict shared across every
        creative would silently attribute one creative's measured views to a
        same-named clip in another.
        """
        if count <= 0:
            return []
        names = tuple(pools)
        if not names:
            return []
        for library, _ in pools.values():
            library.validate()

        w = tuple(max(0.0, weights.get(name, 1.0)) for name in names)
        now = self._clock.now()
        recent: dict[str, list[HistoryEntry]] = {name: [] for name in names}
        batch_hashes: dict[str, set[str]] = {name: set() for name in names}
        picks: list[tuple[str, SelectionOutcome]] = []
        # A creative whose every distinct visual is already in this batch sits out
        # while another still has one unused: with one clip per song, a weighted
        # draw would otherwise put the same video on the account twice in a day,
        # differing only by caption. When every creative is used up, the plain
        # weights apply again.
        visuals = {
            name: pools[name][0].distinct_visuals(bodies_per_video, bodies_max)
            for name in names
        }
        # Visuals already rendered inside the hook cooldown (at least a day) count
        # as used too: a batch tomorrow should not open with yesterday's video
        # while another creative still has one nobody has seen.
        cutoff = now - timedelta(days=max(1, self._config.hook_cooldown_days))
        used = {
            name: len({
                (e.hook, tuple(e.bodies))
                for e in pools[name][1].entries if e.timestamp > cutoff
            })
            for name in names
        }
        pool_of = {n: (visual_pools or {}).get(n) for n in names}
        # (pool, clip) -> when it last went out under ANY creative of the pool.
        pool_last: dict[tuple[str, str], datetime] = {}
        for name in names:
            pool = pool_of[name]
            if pool is None:
                continue
            for e in pools[name][1].entries:
                for clip in entry_hooks(e):
                    key = (pool, clip)
                    if key not in pool_last or e.timestamp > pool_last[key]:
                        pool_last[key] = e.timestamp
        hook_cutoff = now - timedelta(days=self._config.hook_cooldown_days)
        pool_batch: set[tuple[str, str]] = set()

        def _blocked(name: str) -> set[str]:
            """Clips of this creative another creative of its pool has used lately (or tonight)."""
            pool = pool_of[name]
            if pool is None:
                return set()
            return {
                clip for (p, clip), at in pool_last.items() if p == pool and at > hook_cutoff
            } | {clip for p, clip in pool_batch if p == pool}

        for name in names:
            if pool_of[name] is not None:
                # A shared pool's "used" is the pool's, not this song's alone.
                used[name] = max(used[name], len(_blocked(name) & set(pools[name][0].hooks)))

        # A song whose library has nothing left that may be posted sits out, and
        # the others fill the batch. One exhausted song used to fail the whole
        # account's render, so an account with plenty of fresh videos for other
        # songs posted nothing at all.
        # Songs spread across the day: a song already in this batch sits out until
        # every other live song has had as many slots, and a song the account
        # posted in the last day is drawn at a quarter of its weight, so the
        # same song does not open and close an account's day.
        in_batch = {name: 0 for name in names}
        day_ago = now - timedelta(days=1)
        yesterday = {
            name for name in names
            if any(e.timestamp > day_ago for e in pools[name][1].entries)
        }
        account: list[HistoryEntry] = [
            e for name in names for e in pools[name][1].entries
        ]
        exhausted: set[str] = set()
        while len(picks) < count:
            live = tuple(0.0 if n in exhausted else wi for n, wi in zip(names, w))
            if not any(live):
                self._log.warning(
                    "libraries_exhausted", wanted=count, picked=len(picks),
                    creatives=sorted(exhausted),
                )
                break
            fresh = tuple(
                wi if used[n] < visuals[n] else 0.0 for n, wi in zip(names, live)
            )
            pool_w = fresh if any(fresh) else live
            least = min(in_batch[n] for n, wi in zip(names, pool_w) if wi > 0)
            spread = tuple(
                (wi * (0.25 if n in yesterday else 1.0)) if wi > 0 and in_batch[n] == least else 0.0
                for n, wi in zip(names, pool_w)
            )
            name = self._rng.weighted_choice(names, spread)
            library, history = pools[name]
            try:
                outcome = self.select_one(
                    library, history, bodies_per_video,
                    exclude=batch_hashes[name], recent=recent[name],
                    bodies_max=bodies_max,
                    performance=(performance or {}).get(name),
                    account_recent=[*account, *(e for r in recent.values() for e in r)],
                    boost=(boost or {}).get(name),
                    hook_block=_blocked(name),
                )
            except SelectionError as exc:
                exhausted.add(name)
                self._log.warning("creative_exhausted", creative=name, reason=str(exc)[:200])
                continue
            if not repeats and outcome.relaxation is not Relaxation.NONE:
                exhausted.add(name)
                self._log.info("creative_spent", creative=name, level=outcome.relaxation.value)
                continue
            used[name] += 1
            in_batch[name] += 1
            selection = outcome.selection
            mine = pool_of[name]
            if mine is not None:
                pool_batch.add((mine, selection.hook))
                for other in names:
                    if other != name and pool_of[other] == pool_of[name]:
                        used[other] += 1
            digest = tuple_hash(selection, self._config.dedupe_on)
            batch_hashes[name].add(digest)
            recent[name].append(
                HistoryEntry(
                    tuple_hash=digest,
                    timestamp=now + timedelta(microseconds=len(recent[name])),
                    item_id="",
                    hook=selection.hook,
                    bodies=selection.bodies,
                    music=selection.music,
                    music_offset_sec=selection.music_offset_sec,
                    caption=selection.caption,
                    creative=name,
                )
            )
            picks.append((name, outcome))
        return picks

    def select_one(
        self,
        library: AssetLibrary,
        history: History,
        bodies_per_video: int,
        *,
        exclude: set[str] | None = None,
        recent: Sequence[HistoryEntry] = (),
        bodies_max: int | None = None,
        performance: Mapping[str, Mapping[str, float]] | None = None,
        account_recent: Sequence[HistoryEntry] = (),
        boost: Mapping[str, float] | None = None,
        hook_block: Iterable[str] = (),
    ) -> SelectionOutcome:
        """Pick one combination, relaxing rules in SPEC §10's documented order.

        ``account_recent`` is what the account posted lately under *any*
        creative, plus this batch so far. Its captions' opening lines steer the
        caption pick: every song's bank holds the same lines, so per-song
        cooldowns alone let one line open three posts on the same day.

        ``recent`` carries picks already made in the current batch. They feed
        the LRU *weighting* only, never the cooldown filter or tuple dedupe.

        The distinction is deliberate. Weighting is about spreading choices
        evenly, and a clip chosen ninety seconds ago is plainly the most
        recently used one — ignoring that is what let a batch cluster. Cooldown
        is a different claim: that a library can sustain a cadence. Applying it
        inside a batch would mean six hooks could not fill thirty videos under
        a three-day cooldown — true, but a statement about library size that
        belongs in ``library_health`` and preflight, not something to discover
        by relaxing dedupe mid-render every single night.

        ``hook_block`` names clips under cooldown for reasons outside this
        creative's own history (a pool shared with other creatives). They are
        treated exactly like this creative's own cooled-down hooks: kept out
        at the strict level, allowed back only by relaxing the hook cooldown.
        """
        hook_block = frozenset(hook_block)
        library.validate()
        exclude = exclude or set()
        now = self._clock.now()

        used_hashes = {e.tuple_hash for e in history.entries}
        # Cooldowns judge the committed history only.
        hook_cooldown_last = _last_used(history.entries, "hook")
        caption_cooldown_last = _last_used(history.entries, "caption")
        # Weighting also sees this batch, so each pick pushes its own parts
        # down the order for the picks that follow.
        weighted = [*history.entries, *recent]
        hook_last = _last_used(weighted, "hook")
        caption_last = _last_used(weighted, "caption")
        music_last = _last_used(weighted, "music")
        body_last = _last_used(weighted, "body")
        line_last = _line_last(account_recent)

        # How many body clips this particular video gets. Chosen once, before
        # the relaxation ladder, so a pick that needs relaxing keeps the shape
        # it started with rather than quietly becoming a different structure.
        top = min(bodies_max or bodies_per_video, len(library.bodies))
        wanted = (
            bodies_per_video if top <= bodies_per_video
            else self._rng.choice(tuple(range(bodies_per_video, top + 1)))
        )

        for level in RELAXATION_ORDER:
            candidate = self._try_level(
                library=library,
                bodies_per_video=wanted,
                level=level,
                now=now,
                used_hashes=used_hashes,
                exclude=exclude,
                hook_cooldown_last=hook_cooldown_last,
                caption_cooldown_last=caption_cooldown_last,
                hook_last=hook_last,
                caption_last=caption_last,
                music_last=music_last,
                body_last=body_last,
                performance=performance,
                line_last=line_last,
                boost=boost,
                hook_block=hook_block,
            )
            if candidate is None:
                continue
            if level is not Relaxation.NONE:
                # SPEC §10: "Notify on any relaxation — it means the library is
                # too small for the cadence." Logged at warning so the digest
                # and the alerting path both see it.
                self._log.warning(
                    "dedupe_relaxed",
                    level=level.value,
                    hooks=len(library.hooks),
                    bodies=len(library.bodies),
                    captions=len(library.captions),
                    history_size=len(history.entries),
                )
            return SelectionOutcome(selection=candidate, relaxation=level)

        raise SelectionError(
            "no valid combination exists even with all dedupe rules relaxed; "
            f"library has {len(library.hooks)} hooks, {len(library.bodies)} bodies, "
            f"{len(library.captions)} captions, {len(library.music)} music tracks"
        )

    def _try_level(
        self,
        *,
        library: AssetLibrary,
        bodies_per_video: int,
        level: Relaxation,
        now: datetime,
        used_hashes: set[str],
        exclude: set[str],
        hook_cooldown_last: Mapping[str, datetime],
        caption_cooldown_last: Mapping[str, datetime],
        hook_last: Mapping[str, datetime],
        caption_last: Mapping[str, datetime],
        music_last: Mapping[str, datetime],
        body_last: Mapping[str, datetime],
        performance: Mapping[str, Mapping[str, float]] | None = None,
        line_last: Mapping[str, datetime] | None = None,
        boost: Mapping[str, float] | None = None,
        hook_block: frozenset[str] = frozenset(),
    ) -> Selection | None:
        """Attempt a pick under one relaxation level, or return None."""
        # Each level switches off exactly one more constraint than the previous.
        enforce_hook_cooldown = level is Relaxation.NONE
        enforce_caption_cooldown = level in (Relaxation.NONE, Relaxation.HOOK_COOLDOWN)
        enforce_tuple_dedupe = level is not Relaxation.TUPLE_DEDUPE

        hook_cutoff = now - timedelta(days=self._config.hook_cooldown_days)
        caption_cutoff = now - timedelta(days=self._config.caption_cooldown_days)

        hooks = list(library.hooks)
        if enforce_hook_cooldown:
            hooks = [
                h for h in hooks if h not in hook_block and hook_cooldown_last.get(
                    h, datetime.min.replace(tzinfo=now.tzinfo)) <= hook_cutoff
            ]
        captions = list(library.captions)
        if enforce_caption_cooldown:
            captions = [
                c for c in captions if caption_cooldown_last.get(
                    c, datetime.min.replace(tzinfo=now.tzinfo)) <= caption_cutoff
            ]
        if not hooks or not captions:
            return None
        # An opening line the account used in the last LINE_COOLDOWN_DAYS (under
        # any song) sits out while the bank still has one it has not; among what
        # is left, the account's least recently used lines are favoured.
        if line_last:
            line_cutoff = now - timedelta(days=LINE_COOLDOWN_DAYS)
            floor = datetime.min.replace(tzinfo=now.tzinfo)
            unused = [c for c in captions if line_last.get(opening_line(c), floor) <= line_cutoff]
            captions = unused or captions

        hook_w = _lru_weights(hooks, hook_last, now)
        if boost:                       # clips of a favoured style (SelectionConfig.favour_styles)
            hook_w = [w * boost.get(h, 1.0) for h, w in zip(hooks, hook_w)]
        caption_w = _lru_weights(captions, caption_last, now)
        if line_last:
            line_w = _lru_weights([opening_line(c) for c in captions], line_last, now)
            caption_w = [a * b for a, b in zip(caption_w, line_w)]
        body_w = _lru_weights(library.bodies, body_last, now)
        music_w = _lru_weights(library.music, music_last, now) if library.music else []

        # Performance scales recency rather than replacing it. Multiplying
        # keeps the spread-evenly behaviour underneath: a proven clip is
        # favoured, but a proven clip used an hour ago still yields to one
        # that has not been seen for a week. Replacing the weights would let
        # a single winner run every slot until its cooldown bit.
        if performance:
            config = self._config
            for pool, weights, dimension in (
                (hooks, hook_w, "hook"),
                (captions, caption_w, "caption"),
                (list(library.bodies), body_w, "body"),
                (list(library.music), music_w, "music"),
            ):
                medians = performance.get(dimension) or {}
                if not medians or not pool:
                    continue
                boosts = performance_multipliers(
                    pool, medians,
                    config.performance_weight, config.performance_max_boost,
                )
                for index, factor in enumerate(boosts):
                    weights[index] *= factor

        for _ in range(self._max_attempts):
            hook = self._rng.weighted_choice(hooks, hook_w)
            bodies = self._pick_bodies(library.bodies, body_w, bodies_per_video)
            if bodies is None:
                return None
            music = (
                self._rng.weighted_choice(library.music, music_w)
                if library.music
                else None
            )
            # Segment choice is uniform rather than LRU-weighted: segments of
            # one track are interchangeable, and tracking recency per segment
            # would bloat history for no perceptible gain.
            music_offset = 0.0
            if music is not None:
                segments = library.segments_for(music)
                index = self._rng.choice(tuple(range(segments)))
                music_offset = library.offset_for(music, index)
            caption = self._rng.weighted_choice(captions, caption_w)

            candidate = Selection(
                hook=hook, bodies=bodies, music=music, caption=caption,
                music_offset_sec=music_offset,
            )
            digest = tuple_hash(candidate, self._config.dedupe_on)
            if digest in exclude:
                # Always enforced: two identical videos in one batch is the most
                # visible failure there is, and no relaxation level excuses it.
                continue
            if enforce_tuple_dedupe and digest in used_hashes:
                continue
            return candidate
        return None

    def _pick_bodies(
        self, pool: Sequence[str], weights: Sequence[float], n: int
    ) -> tuple[str, ...] | None:
        """Pick ``n`` distinct bodies, LRU-weighted, order preserved as picked."""
        if len(pool) < n:
            return None
        remaining = list(pool)
        remaining_w = list(weights)
        chosen: list[str] = []
        for _ in range(n):
            pick = self._rng.weighted_choice(remaining, remaining_w)
            index = remaining.index(pick)
            remaining.pop(index)
            remaining_w.pop(index)
            chosen.append(pick)
        return tuple(chosen)


#: How long an opening line stays out of an account's captions once used there
#: (while its bank still has a line the account has not used in that time).
LINE_COOLDOWN_DAYS = 7


def opening_line(caption: str) -> str:
    """A caption's first line, normalised: the part that is the same across songs."""
    return caption.strip().split("\n", 1)[0].strip().lower()


def _line_last(entries: Sequence[HistoryEntry]) -> dict[str, datetime]:
    """When each opening line was last used, over every creative of the account."""
    out: dict[str, datetime] = {}
    for e in entries:
        if not e.caption:
            continue
        line = opening_line(e.caption)
        if line not in out or e.timestamp > out[line]:
            out[line] = e.timestamp
    return out


def pick_by_recency(
    pool: Sequence[str],
    last_used: Mapping[str, datetime],
    now: datetime,
    rng: Rng,
    cooldown_days: int = 0,
) -> str:
    """Pick one option, favouring whatever has gone longest unused.

    The same rank-based weighting ``_lru_weights`` gives the main selector,
    exposed for a dimension picked outside the combination tuple — a
    network's own caption under fan-out, where the copy differs per network
    and so cannot be part of one shared tuple.

    Options inside the cooldown are held back, and the cooldown is dropped
    rather than failing if that would leave nothing: a caption repeating
    sooner than intended beats a video that cannot post at all.
    """
    if not pool:
        raise SelectionError("cannot pick from an empty description bank")

    floor = datetime.min.replace(tzinfo=now.tzinfo)
    eligible = list(pool)
    if cooldown_days > 0:
        cutoff = now - timedelta(days=cooldown_days)
        cooled = [c for c in pool if last_used.get(c, floor) <= cutoff]
        if cooled:
            eligible = cooled

    return rng.weighted_choice(eligible, _lru_weights(eligible, last_used, now))


def days_until_first_repeat(
    library: AssetLibrary, history: History, bodies_per_video: int, posts_per_day: float
) -> float:
    """Runway before the library is exhausted, for the weekly digest (SPEC §12).

    ``posts_per_day`` accepts a fraction: a creative that only wins part of a
    campaign's weighted draw exhausts its own pool at less than the
    campaign's full cadence (see ``cli._render``'s per-creative call).
    """
    if posts_per_day <= 0:
        return float("inf")
    remaining = library.ceiling(bodies_per_video) - len(history.entries)
    return max(0.0, remaining / posts_per_day)
