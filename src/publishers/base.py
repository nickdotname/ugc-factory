"""The publishing seam (SPEC §8, §16).

Responsibility: define what the pipeline needs from *any* scheduling backend, so
that swapping Buffer for the Instagram Graph API — or adding TikTok — is a new
file rather than a refactor.

SPEC §16: "the ``Publisher`` ABC is the seam. Honor it in v1 even though only
Buffer exists." Nothing above this layer may know that Buffer is GraphQL, that
its queue cap is 10, or that its errors are a union type.

``find_scheduled_post`` is here because of SPEC §11's crash-resume requirement:
after a job dies between ``claimed`` and ``pushed``, the next run must ask the
backend what actually exists before deciding whether to push again.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.config import PostType
from src.logging import StructuredLogger
from src.platforms import Service, check_description, check_title


class PublishRequest(BaseModel):
    """One post to be scheduled. Backend-neutral by construction."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    channel_id: str = Field(min_length=1)
    #: The description posted alongside the video. Instagram's caption box,
    #: TikTok's caption, YouTube's description — never drawn onto the frame.
    text: str
    #: Separate short title. Required by YouTube (100 chars), absent elsewhere.
    title: str | None = None
    #: Which network this channel is, so the backend knows which metadata block
    #: to build and which text limits apply.
    service: Service = Service.INSTAGRAM
    #: Must be publicly fetchable — every backend worth using pulls by URL
    #: rather than accepting an upload.
    video_url: str = Field(min_length=1)
    scheduled_for: datetime
    post_type: PostType = PostType.REEL
    #: Instagram-specific but harmless elsewhere: whether a Reel also appears in
    #: the main feed. Backends that have no such concept ignore it.
    share_to_feed: bool = True
    #: Posted as the first comment rather than in the caption. Where a link
    #: belongs on Instagram: putting it in the caption is not clickable and
    #: costs reach, while a first comment is pinned to the top and carries it
    #: without touching the caption's opening — which is the part search and
    #: the scroll-stop both read.
    first_comment: str | None = None
    #: YouTube only: push the Short to subscribers' feeds. Off is the safe
    #: default for a channel posting many times a day, on is a reach lever
    #: for one posting a few.
    notify_subscribers: bool = False
    #: Instagram only, directly or through Buffer: publish as a
    #: trial reel, which is shown to people who do not follow the account and
    #: kept off its profile until it is graduated. ``trial_graduation`` is
    #: Instagram's own switch for who decides that — ``MANUAL`` (in the app)
    #: or ``SS_PERFORMANCE`` (Instagram, if it does well).
    trial: bool = False
    trial_graduation: str | None = None
    #: A trial reel that may go out as a normal reel instead: one the trial lane made (studio/nightly.yaml ``trial:``)
    #: on an account that otherwise posts normal reels. Instagram offers trial reels account by account and the API
    #: does not say to whom, so a refusal sends the reel the ordinary way. Never set for an account that posts trials
    #: only (accounts.yaml ``trial_reels``): there a refused trial stays unposted. Never set for an account that posts
    #: through Buffer either, whose publisher has no such second try.
    trial_optional: bool = False
    #: Instagram only: where in the video its cover frame is, in milliseconds
    #: (Instagram's ``thumb_offset``). None leaves it to Instagram: frame 0.
    cover_at_ms: int | None = Field(default=None, ge=0)
    #: Instagram only, Facebook Login only: a track from Instagram's music
    #: catalogue to attach, so the Reel links to the song's own audio page
    #: instead of being labelled "Original audio". Volumes are 1-100.
    audio_id: str | None = None
    audio_volume: int | None = Field(default=None, ge=1, le=100)
    video_volume: int | None = Field(default=None, ge=1, le=100)
    #: Instagram only: what the Reel's own sound is called. Without it every
    #: Reel's sound reads "Original audio" under the account's name; with it
    #: the song and artist sit on every view, and on the sound's own page.
    #: Instagram allows it to be set once, at creation.
    audio_name: str | None = None

    @model_validator(mode="after")
    def _within_platform_limits(self) -> "PublishRequest":
        """Refuse a request the platform would reject.

        Last line of defence: the description bank is validated at load, but a
        request assembled any other way must not reach the network only to come
        back as an opaque provider error that costs quota to discover.
        """
        problems = check_description(self.text, self.service) + check_title(
            self.title, self.service
        )
        if problems:
            raise ValueError("; ".join(problems))
        return self

    def redacted(self) -> dict[str, object]:
        """A log-safe view: no full caption, no channel id."""
        return {
            "channel_id_suffix": self.channel_id[-4:],
            "video_url": self.video_url,
            "scheduled_for": self.scheduled_for.isoformat(),
            "post_type": self.post_type.value,
            "service": self.service.value,
            "trial": self.trial,
            "text_chars": len(self.text),
            "title_chars": len(self.title) if self.title else 0,
        }


class PostMetrics(BaseModel):
    """Everything a backend reports about one published post.

    Distinct from ``MetricRow``, which is a single figure aggregated over a
    window. This is the per-post record, and it is what makes attribution
    possible at all: a window total cannot say which hook earned it.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    post_id: str
    service: str
    sent_at: datetime | None = None
    metrics: tuple["MetricRow", ...] = ()
    #: Which account in ``accounts.yaml`` published this (HANDOFF phase 2).
    #: ``service`` alone stopped being enough the moment two accounts shared
    #: a network: without this, one brand's Instagram figures and another's
    #: would pool into a single number nobody could take apart again.
    #:
    #: Optional because every post fetched before fan-out predates the idea,
    #: and a campaign that posts to one channel needs no dimension to tell
    #: its posts apart.
    account: str | None = None
    #: When these figures were read. Optional: older caches predate it.
    fetched_at: datetime | None = None

    def value(self, metric_type: str) -> float | None:
        for row in self.metrics:
            if row.type == metric_type:
                return row.value
        return None


class MetricRow(BaseModel):
    """One measured value from a backend, before it is cached."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    type: str
    name: str
    value: float
    unit: str = "count"


class PublishedPost(BaseModel):
    """What a backend reports back about a scheduled post."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    post_id: str = Field(min_length=1)
    scheduled_for: datetime | None = None
    #: False means the backend will only *remind* someone to post by hand.
    #: SPEC §0: "Reminder mode is not automation." A publisher that cannot
    #: guarantee automatic publishing must surface it here rather than
    #: reporting a success that will never publish itself.
    will_publish_automatically: bool = True


@dataclass(frozen=True)
class QueueState:
    """What the backend is holding for a channel, and when it next fires.

    Depth alone is not enough to tell whether a channel is healthy. A queue can
    be full by count and empty in time: ten posts all scheduled for tomorrow
    satisfy the cap while nothing goes out for eighteen hours, and a top-up
    that only reads the count declines to fix it. ``next_due`` is what makes
    that visible, and it costs nothing — the depth query already fetches it.
    """

    depth: int
    #: Earliest scheduled post, or None when nothing is queued.
    next_due: datetime | None = None
    #: Each post holding a slot, as (backend post id, due time or None). Two
    #: campaigns can feed one channel; this is what lets each count its own
    #: share of the queue, and what the dashboard shows as booked. Empty when a
    #: backend cannot list them.
    scheduled: tuple[tuple[str, datetime | None], ...] = ()

    def gap_hours(self, now: datetime) -> float | None:
        """Hours until the next post, or None when nothing is scheduled.

        Negative would mean a slot already past and unpublished, which is a
        different fault; clamped to zero so a caller comparing against a
        threshold cannot read it as healthy.
        """
        if self.next_due is None:
            return None
        return max(0.0, (self.next_due - now).total_seconds() / 3600.0)


class Publisher(ABC):
    """A scheduling backend."""

    @abstractmethod
    def queue_state(self, channel_id: str) -> QueueState:
        """What is queued for this channel, and when it next publishes."""

    def queue_depth(self, channel_id: str) -> int:
        """How many posts are currently queued for this channel (SPEC §4.1).

        Concrete rather than abstract: every backend answers it the same way
        once ``queue_state`` exists, and two abstract methods returning
        overlapping facts is how they drift apart.
        """
        return self.queue_state(channel_id).depth

    @abstractmethod
    def create_post(self, request: PublishRequest) -> PublishedPost:
        """Schedule one post, or raise a ``PublishError`` subclass."""

    @abstractmethod
    def find_scheduled_post(
        self, channel_id: str, scheduled_for: datetime
    ) -> PublishedPost | None:
        """Find an existing post at this slot, for crash reconciliation."""

    def scheduled_slots(self, channel_id: str) -> list[datetime]:
        """When the posts already waiting on this channel are due.

        The top-up keeps new posts off these minutes. A render drops pushed items
        from queue.json, so after a late or an extra render the new batch can be
        handed slots that posts pushed the day before still hold. Backends that
        cannot list their queue return nothing and lose only this guard.
        """
        return []

    @abstractmethod
    def delete_post(self, post_id: str) -> None:
        """Remove a still-queued post. Raises if it has already published."""

    @abstractmethod
    def fetch_metrics(
        self, channel_id: str, start: datetime, end: datetime
    ) -> tuple[list["MetricRow"], datetime | None]:
        """Aggregated performance for a channel over a window.

        Returns the rows plus the backend's own freshness marker, which is not
        the same as "now": networks report engagement on a lag of hours to days,
        so a caller must be able to show how stale the numbers are.
        """


class DryRunPublisher(Publisher):
    """Records what would have been published without contacting anything.

    SPEC §9's ``dry_run`` and SPEC §13 M6 ("dry_run first"). Deliberately not a
    subclass of the real publisher: inheriting would risk one un-overridden
    method reaching the network, which is the exact thing dry run must rule out.
    """

    def __init__(
        self,
        log: StructuredLogger,
        *,
        queue_depth: int = 0,
        next_due: datetime | None = None,
    ) -> None:
        self._log = log
        self._depth = queue_depth
        self._next_due = next_due
        self.published: list[PublishRequest] = []

    def queue_state(self, channel_id: str) -> QueueState:
        return QueueState(depth=self._depth, next_due=self._next_due)

    def create_post(self, request: PublishRequest) -> PublishedPost:
        self.published.append(request)
        self._log.info("dry_run_post", **request.redacted())
        return PublishedPost(
            post_id=f"dry-run-{len(self.published)}",
            scheduled_for=request.scheduled_for,
        )

    def find_scheduled_post(
        self, channel_id: str, scheduled_for: datetime
    ) -> PublishedPost | None:
        return None

    def delete_post(self, post_id: str) -> None:
        self._log.info("dry_run_delete", post_id=post_id)

    def fetch_metrics(
        self, channel_id: str, start: datetime, end: datetime
    ) -> tuple[list[MetricRow], datetime | None]:
        return [], None
