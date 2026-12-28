"""Typed models passed between modules.

Responsibility: define the shapes that cross module boundaries, so no module
hands another a bare ``dict``.

SPEC §2.2: "Pydantic models for config, queue items, and every API payload. No
dicts passed between modules. No stringly-typed status values — use enums."

Models that belong to exactly one module (Buffer wire payloads, for instance)
live with that module; this file holds only the shared vocabulary.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field, SerializerFunctionWrapHandler, model_serializer

from src.platforms import Service

#: Name of the creative every pre-Phase-1 history/queue entry implicitly
#: belongs to. Old rows have no ``creative`` field at all; Pydantic fills this
#: default in on load, so an entry written before creatives existed still
#: matches the campaign's first creative — as long as that creative is named
#: ``"default"`` too (see ``config.CreativeConfig``). That equality is what
#: makes migrating an existing campaign's clips into "the first creative" cost
#: nothing: no row in history.json or queue.json has to be rewritten.
DEFAULT_CREATIVE = "default"


class Model(BaseModel):
    """Base: unknown fields are errors, instances are immutable."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class PartKind(str, Enum):
    """The role a source asset plays in a composition."""

    HOOK = "hook"
    BODY = "body"
    MUSIC = "music"


class MediaProbe(Model):
    """What ffprobe reports about a media file.

    Deliberately a narrow subset: only the fields the pipeline makes decisions
    on. ``has_audio`` in particular drives the silent-track substitution that
    SPEC §6 calls "the single most common cause of concat corruption".
    """

    path: Path
    duration_sec: float = Field(ge=0)
    width: int = Field(ge=0)
    height: int = Field(ge=0)
    fps: float = Field(ge=0)
    has_video: bool
    has_audio: bool
    video_codec: str | None = None
    audio_codec: str | None = None
    size_bytes: int = Field(ge=0)

    @property
    def is_vertical(self) -> bool:
        return self.height > self.width


class Selection(Model):
    """One chosen combination of parts plus its caption (SPEC §10).

    This is the selector's output and the renderer's input. It names assets by
    *filename* rather than absolute path so the same selection is meaningful
    across the render machine and the history file.
    """

    hook: str
    #: Empty for a single-clip video (``composition.bodies_per_video: 0``):
    #: a meme reel is one clip under one song, with nothing to cut to.
    bodies: tuple[str, ...] = ()
    music: str | None
    #: The text the video is posted with — Instagram's caption box, TikTok's
    #: caption, YouTube's description. Never drawn onto the video.
    caption: str
    #: Separate short title, for platforms that have one (YouTube: 100 chars).
    #: None everywhere else, where the description is the only text field.
    title: str | None = None
    #: Where in the track the bed starts, in seconds. Quantised to the
    #: configured grid so it is a dedupe-able identity, not a free float.
    music_offset_sec: float = Field(default=0.0, ge=0.0)

    @property
    def tuple_key(self) -> tuple[str, ...]:
        """Stable ordering of the parts, for hashing and logging."""
        return (self.hook, *self.bodies, self.music or "", self.caption)


class RenderRequest(Model):
    """Everything the renderer needs to produce one video.

    Paths are absolute and already downloaded; the renderer never fetches.
    """

    item_id: str
    hook_path: Path
    body_paths: tuple[Path, ...] = ()
    music_path: Path | None
    music_offset_sec: float = Field(default=0.0, ge=0.0)
    output_path: Path
    #: Text drawn onto the frame for the whole video, or None for a clean
    #: picture. The one place this pipeline writes on a video: a meme format
    #: is a clip plus a line of text, and baking the line into the clip by
    #: hand means re-exporting the clip for every line.
    overlay_text: str | None = None
    #: Text drawn over the last seconds only (see ``config.FunnelConfig``).
    end_card_text: str | None = None


class RenderResult(Model):
    """A rendered file that has passed every validation in SPEC §6."""

    item_id: str
    output_path: Path
    probe: MediaProbe
    #: What the renderer actually applied, so the caller can record it
    #: without re-deriving it and risking a different answer.
    treatment: dict[str, float] | None = None


class QueueStatus(str, Enum):
    """State machine for a queue item (SPEC §11).

    ``pending -> claimed -> pushed``, with ``-> failed`` from any state and
    ``failed -> pending`` on retry while ``attempts < 3``.

    ``cancelled`` is the operator's own verdict, reachable from any state a
    human can act on. It is deliberately not ``failed``: nothing went wrong,
    somebody decided this video should not go out, and conflating the two would
    put a deliberate choice into the failure alerts.

    ``claimed`` exists solely to make a crash mid-push detectable: the top-up
    job writes and commits ``claimed`` *before* calling the publisher, so a job
    that dies between the two leaves evidence rather than an ambiguous
    ``pending`` that a naive rerun would push twice.
    """

    PENDING = "pending"
    CLAIMED = "claimed"
    PUSHED = "pushed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AccountPost(Model):
    """One rendered video's trip to one Buffer channel (HANDOFF phase 2).

    Fan-out renders once and posts everywhere, so "did this publish" stops
    being a property of the video and becomes a property of the pairing. Each
    account tracks its own attempts, its own Buffer post id and its own
    failure: a channel rejecting a post — a stale slot, a disconnected
    account — must have no bearing on the other five.
    """

    model_config = ConfigDict(extra="forbid", frozen=False)

    #: Name from ``accounts.yaml``. Half of the (campaign, creative, account,
    #: network) key everything downstream is filed under.
    account: str
    network: Service
    status: QueueStatus = QueueStatus.PENDING
    attempts: int = Field(default=0, ge=0)
    buffer_post_id: str | None = None
    last_error: str | None = None
    #: When this channel was actually told to publish. Separate from the
    #: item's own slot because accounts are staggered — the same video landing
    #: on two accounts of one network at the same minute is a visible double
    #: to anyone following both.
    scheduled_for: datetime | None = None

    @property
    def is_terminal(self) -> bool:
        return self.status in (QueueStatus.PUSHED, QueueStatus.CANCELLED) or (
            self.status is QueueStatus.FAILED
            and self.attempts >= QueueItem.MAX_ATTEMPTS
        )


class Variant(Model):
    """One account's own version of a video (``variation.per_account``).

    Everything that can differ between two accounts' copies of one post:
    the file itself, and whatever went into it.
    """

    video_url: str = ""
    caption: str | None = None
    title: str | None = None
    overlay: str | None = None
    parts: dict[str, str] = Field(default_factory=dict)
    treatment: dict[str, float] | None = None
    #: Where this version's cover frame is, in ms (src/cover.py; Instagram's ``thumb_offset``). None: frame 0.
    cover_at_ms: int | None = Field(default=None, ge=0)


class QueueItem(Model):
    """One rendered video awaiting publication (SPEC §11)."""

    model_config = ConfigDict(extra="forbid", frozen=False)

    id: str
    scheduled_for: datetime
    #: When the video was rendered and uploaded. Media Releases are deleted
    #: after a retention window, so a carried-forward item outlives its own
    #: video eventually; this is what makes that detectable. Optional so queue
    #: files written before it existed still load.
    rendered_at: datetime | None = None
    video_url: str
    caption: str
    title: str | None = None
    parts: dict[str, str]
    #: The creative treatment this video was rendered with, when variation is
    #: on. Recorded rather than recomputed: ``treatment_for`` depends on the
    #: campaign's variation config, and that drifts — so once the config
    #: changes, the recipe behind an older winner is unrecoverable unless it
    #: was written down.
    treatment: dict[str, float] | None = None
    #: Which of the campaign's creatives this video was drawn from. Recorded
    #: on the item (not just in history) so the queue itself can be read
    #: creative-by-creative — the dashboard and the digest both want that
    #: without re-deriving it from history.json.
    creative: str = DEFAULT_CREATIVE
    #: On-screen text this video was rendered with, if any.
    overlay: str | None = None
    #: Which accounts this video may go to. None means every account the
    #: campaign reaches; a list narrows it — set from the creative's own
    #: ``accounts`` or from a hand-written lineup entry, so one song can live
    #: on one account while another song runs everywhere.
    accounts: list[str] | None = None
    #: The lineup entry this video was made from, when it was hand-picked
    #: rather than drawn by the randomizer.
    lineup_id: str | None = None
    #: Per-account versions, keyed by account name. An account with no entry
    #: (one connected after this rendered) gets the item's own video.
    variants: dict[str, Variant] = Field(default_factory=dict)
    #: First comment to post with this video where the network takes one.
    first_comment: str | None = None
    #: Choices made for the caption rather than the picture (``{"kw": "line"}``: the search keyword A/B,
    #: src/captions.py). Copied to history, where studio/learn.py scores them as ``knob:<name>``.
    caption_knobs: dict[str, str] = Field(default_factory=dict)
    #: Where the video's cover frame is, in milliseconds (src/cover.py picks the frame with the most to see, past the
    #: opener). Sent as Instagram's ``thumb_offset`` unless the campaign fixes ``posting.cover_at_sec``. None: frame 0.
    cover_at_ms: int | None = Field(default=None, ge=0)
    #: One entry per account this video is going to (HANDOFF phase 2). Empty
    #: means "not expanded yet": top-up fills it in from the resolved accounts
    #: at push time, which is what lets a video rendered before fan-out
    #: existed still fan out, and keeps render itself unchanged.
    #:
    #: While this is empty the fields below are the item's own publish state,
    #: exactly as before. Once it is populated they become a rollup of it —
    #: see ``queue.recompute_status``.
    posts: list[AccountPost] = Field(default_factory=list)
    #: The text this video posts with on each network, keyed by
    #: ``Service`` value. Fan-out sends one video to several networks whose
    #: copy is genuinely different — not one caption rephrased, a different
    #: caption — so each network's is chosen at render time, where the
    #: cooldowns and recency weighting already live, and simply looked up at
    #: push time. A network with no entry falls back to ``caption``.
    captions: dict[str, str] = Field(default_factory=dict)
    #: Per-network titles, same keying. Only networks with a separate title
    #: field (YouTube today) have one.
    titles: dict[str, str] = Field(default_factory=dict)
    status: QueueStatus = QueueStatus.PENDING
    attempts: int = Field(default=0, ge=0)
    buffer_post_id: str | None = None
    last_error: str | None = None

    # SPEC §12 — retry 3 times, then stop and alert. ClassVar so it is a policy
    # constant rather than a per-item field that could be serialised and drift.
    MAX_ATTEMPTS: ClassVar[int] = 3

    @property
    def is_terminal(self) -> bool:
        """True when no further action will be taken on this item."""
        return self.status in (QueueStatus.PUSHED, QueueStatus.CANCELLED) or (
            self.status is QueueStatus.FAILED and self.attempts >= self.MAX_ATTEMPTS
        )


class Queue(Model):
    """The committed render output: a dated batch of items (SPEC §11)."""

    model_config = ConfigDict(extra="forbid", frozen=False)

    generated_at: datetime
    items: list[QueueItem] = Field(default_factory=list)


class HistoryEntry(Model):
    """One published combination, appended forever (SPEC §11).

    Never pruned: the dedupe guarantee is only as good as the history behind it.
    """

    tuple_hash: str
    timestamp: datetime
    item_id: str
    hook: str
    bodies: tuple[str, ...]
    music: str | None
    music_offset_sec: float = 0.0
    caption: str
    title: str | None = None
    #: See ``QueueItem.creative``. Selection is scoped to look only at the
    #: matching creative's own entries for cooldowns and dedupe — clips never
    #: mix across creatives, so history for one must never suppress a pick in
    #: another.
    creative: str = DEFAULT_CREATIVE
    #: What each network was given, keyed by ``Service`` value. Recorded so a
    #: network's own caption cooldown has something to look back at — without
    #: it, per-network copy would repeat as often as chance allowed.
    captions: dict[str, str] = Field(default_factory=dict)
    #: See ``QueueItem.treatment``. History is append-only and never pruned,
    #: so this is the lasting record a performance figure can be joined to.
    treatment: dict[str, float] | None = None
    buffer_post_id: str | None = None
    #: Every account's own Buffer post id, keyed by account name. Fan-out
    #: produces one per channel and ``buffer_post_id`` can hold only the
    #: first; queue items are pruned once they finish, so without this the
    #: other channels' figures could never be joined back to the clips.
    post_ids: dict[str, str] = Field(default_factory=dict)
    overlay: str | None = None
    lineup_id: str | None = None
    #: What each account's own version was made of, keyed by account name:
    #: ``{"hook": ..., "caption": ..., "music_offset_sec": ...}``. Without it
    #: an account that was shown a different clip would be credited with the
    #: base one.
    variants: dict[str, dict[str, str]] = Field(default_factory=dict)
    #: See ``QueueItem.caption_knobs``: what the caption was given (the kw A/B), for studio/learn.py.
    caption_knobs: dict[str, str] = Field(default_factory=dict)
    #: The ids in ``post_ids`` that were handed to Buffer as trial reels (a
    #: direct post's outbox file says it instead). Written only when there are
    #: any, so no other campaign's history file changes.
    trial_post_ids: tuple[str, ...] = ()

    @model_serializer(mode="wrap")
    def _without_empty_trials(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        out: dict[str, Any] = handler(self)
        if not out.get("trial_post_ids"):
            out.pop("trial_post_ids", None)
        return out


class History(Model):
    """Append-only log of every combination ever used."""

    model_config = ConfigDict(extra="forbid", frozen=False)

    entries: list[HistoryEntry] = Field(default_factory=list)
