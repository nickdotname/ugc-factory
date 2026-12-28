"""Campaign configuration: schema, loading, and fail-loud validation.

Responsibility: turn ``campaigns/<slug>/config.yaml`` into a typed, fully
validated object, or raise ``ConfigError`` naming the offending key.

SPEC §2.2: "No campaign-specific logic anywhere in src/." This module is the
*only* place campaign differences are expressed. If a campaign needs a new
behaviour, it gets a new field here — never an ``if slug == ...`` anywhere.

SPEC §9: "Schema-validated on load. Fail loud with the offending key; never
silently default." ``extra="forbid"`` is what enforces the second half: a typo'd
key is an error, not a silently ignored line.
"""

from __future__ import annotations

import re
import zoneinfo
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, ClassVar, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.errors import ConfigError
from src.models import DEFAULT_CREATIVE
from src.platforms import Service
from src.variety import shared_slot


class DedupeDimension(str, Enum):
    """A component of the combination tuple that dedupe can key on.

    An enum rather than free strings so a typo in ``dedupe_on`` fails at load
    (SPEC §2.2: "No stringly-typed status values").
    """

    HOOK = "hook"
    BODY = "body"
    MUSIC = "music"
    CAPTION = "caption"


class Statistic(str, Enum):
    """Which summary of an option's posts decides its rank.

    ``MEDIAN`` is the safe default and the original behaviour: one viral post
    cannot carry whichever clip happened to be in it.

    ``MEAN`` exists because median has a specific blind spot on these
    platforms. Every post is served to a seed audience whether or not it is
    any good — on the Instagram data that floor is a tight cluster around 130
    views — so for any clip whose breakouts are rarer than one post in two,
    the median simply reports the floor. It measures what the platform hands
    out, not what the creative earned, and ranking by it separated the best
    hook from the worst by 1.30x while the mean separated them by 2.43x over
    the same posts.

    Short-form outcomes are power-law: value lives in how often a clip breaks
    out, not in how it does on a typical day. When the medians of a dimension
    are bunched, the mean is the more honest ranking, and the rank-based,
    capped weighting downstream already limits what a single lucky post can
    win.
    """

    MEDIAN = "median"
    MEAN = "mean"


class NotifyEvent(str, Enum):
    """Events that can trigger an alert to the campaign's webhook."""

    FAILURE = "failure"
    QUEUE_EMPTY = "queue_empty"
    QUOTA_HIGH = "quota_high"
    LICENSE_MISSING = "license_missing"
    DEDUPE_RELAXED = "dedupe_relaxed"
    #: A rendered video aged out before the channel got round to publishing it.
    #: Distinct from QUEUE_EMPTY, which is the opposite problem: this means the
    #: queue is filling faster than it drains, and posts_per_day is too high.
    QUEUE_STALE = "queue_stale"
    #: Posts stopped being served — the network withholding distribution,
    #: not viewers ignoring the content. Distinct from a quiet week, and
    #: the one failure here that no job reports because nothing errored.
    DISTRIBUTION_LOST = "distribution_lost"
    #: The copy has drifted away from what people actually search for.
    #: Not a failure of the machine — everything published fine — but a
    #: failure of aim, and the only one visible before a post goes out.
    DEMAND_UNMET = "demand_unmet"
    #: Buffer is holding posts but none of them go out for hours. A queue
    #: full by count and empty in time — which no other event notices,
    #: because nothing failed.
    SCHEDULE_GAP = "schedule_gap"
    DIGEST = "digest"


class TitleStrategy(str, Enum):
    """How a post title is obtained for platforms that require one.

    Only YouTube has a separate title today. Requiring a hand-written one for
    every description is real friction — and friction on the cheapest asset to
    grow is the wrong place to put it — so the default derives a title and
    shows you exactly what it derived.
    """

    #: Take the description's first line, trimmed at a word boundary.
    DERIVE = "derive"
    #: Every record must carry an explicit `title:` line, or preflight fails.
    REQUIRE = "require"


class PostType(str, Enum):
    """Channel-specific post type.

    Values match Buffer's ``PostType`` GraphQL enum exactly (verified against
    the live schema — see README §0). Keeping the wire values here means the
    publisher never translates, and a Buffer-side rename surfaces as one edit.
    """

    POST = "post"
    REEL = "reel"
    STORY = "story"
    SHORT = "short"


class Yaml12Loader(yaml.SafeLoader):
    """A YAML loader that does NOT treat ``on``/``off``/``yes``/``no`` as booleans.

    PyYAML implements YAML 1.1, where those four words resolve to booleans. That
    turns SPEC §9's ``notify.on:`` key into the Python key ``True``, and would
    equally turn a caption or filename of ``no`` into ``False``. YAML 1.2 (and
    every other modern parser) restricts booleans to ``true``/``false``.

    Overriding the resolver here rather than quoting keys in every config file
    means campaign authors can write the config the spec documents, and a future
    ``off:``-shaped key cannot silently reintroduce the bug.
    """


# Rebuild the bool resolver for this loader only, matching just true/false.
Yaml12Loader.yaml_implicit_resolvers = {
    key: [(tag, regex) for tag, regex in resolvers if tag != "tag:yaml.org,2002:bool"]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
Yaml12Loader.add_implicit_resolver(  # type: ignore[no-untyped-call]
    "tag:yaml.org,2002:bool",
    re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"),
    list("tTfF"),
)


class StrictModel(BaseModel):
    """Base for every config model: unknown keys are errors, values are frozen."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class PostingConfig(StrictModel):
    """When and how often to post (SPEC §9 ``posting``)."""

    # SPEC §4.5: Buffer's quota permits 24/day but Instagram's spam classifier
    # is a separate system. Build for 24, run at 6.
    posts_per_day: int = Field(default=6, ge=1, le=24)
    start_hour: int = Field(default=9, ge=0, le=23)
    end_hour: int = Field(default=22, ge=0, le=23)
    # SPEC §4.1: free-plan cap is queue *depth*, not a daily cap.
    max_buffer_queue: int = Field(default=10, ge=1, le=100)
    #: This campaign's own share of a channel's queue, when several campaigns
    #: feed one channel. The cap above is the channel's (Buffer's plan holds
    #: ten posts): the campaign topped up first used to fill all ten and the
    #: others were told the queue needed nothing, for ever. With a share, a
    #: campaign stops at this many posts of its own in the queue. None: no
    #: limit of its own (a channel only it posts to).
    buffer_share: int | None = Field(default=None, ge=1, le=100)
    #: Instagram, posting directly: the second of the video whose frame is the
    #: Reel's cover on the profile grid. Unset, Instagram takes the first
    #: frame, which for a video that builds a picture from nothing (the maths
    #: ones) is a blank square. Keep it shorter than the shortest video.
    cover_at_sec: float | None = Field(default=None, ge=0, le=60)
    #: The same for one studio style (`{harmo: 6}`): it beats ``cover_at_sec`` for that style's clips.
    cover_styles: dict[str, float] = Field(default_factory=dict)
    #: Shifts every slot by this many minutes.
    #:
    #: Campaigns sharing a cadence and a start hour produce *identical* slot
    #: times, so several posting the same library to different networks all
    #: fire on the same minute. Nothing collides — they are different channels
    #: — but the day's coverage collapses into a few instants, and anyone
    #: following two of them sees a double. Give each campaign a different
    #: offset to spread them across the gap.
    slot_offset_min: int = Field(default=0, ge=0, le=1439)
    #: How many days of unpublished videos to keep rendered and waiting.
    #:
    #: Render is demand-driven rather than fixed: it tops the local backlog up
    #: to this many days' worth and stops. Rendering ``posts_per_day`` every
    #: night regardless is what produced a backlog the channels could never
    #: drain — and since the old queue was replaced wholesale, the surplus was
    #: discarded unseen while still consuming unique combinations.
    #:
    #: Two days leaves room for a missed render without starving the queue,
    #: and converges on the channel's real publish rate within a week.
    max_backlog_days: int = Field(default=2, ge=1, le=14)
    #: A time of day ("20:00", the campaign's own timezone) that belongs to
    #: another post on the account, one this campaign does not book (the daily
    #: show). No slot is booked within ``keep_clear_min`` minutes of it, before
    #: or after; a hand-timed lineup post still goes where it was put.
    keep_clear_at: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    keep_clear_min: int = Field(default=120, ge=1, le=600)
    dry_run: bool = False
    #: Stop this campaign without parking its folder: render and top-up exit
    #: cleanly having done nothing. Unlike ``dry_run`` nothing is rendered or
    #: uploaded, and unlike renaming the folder its history and metrics stay
    #: where every tool expects them. Posts already sitting in Buffer still
    #: publish — withdraw those with ``ugc queue --discard pushed``.
    paused: bool = False
    #: Post every rendered video to every account in ``accounts.yaml`` rather
    #: than to this campaign's own single Buffer channel (HANDOFF phase 2).
    #:
    #: Off by default, and deliberately a switch rather than "on as soon as a
    #: registry exists": turning it on changes where real posts land. It must
    #: only be switched on for a campaign that is the *sole* source of its
    #: content — several campaigns carrying the same clips would each fan the
    #: same video out to every channel, and each channel would publish it
    #: once per campaign.
    fan_out: bool = False

    def is_clear(self, local: datetime) -> bool:
        """Whether a slot (already in the campaign's timezone) leaves ``keep_clear_at`` alone."""
        if self.keep_clear_at is None:
            return True
        hour, minute = self.keep_clear_at.split(":")
        apart = abs(local.hour * 60 + local.minute - int(hour) * 60 - int(minute))
        return min(apart, 1440 - apart) > self.keep_clear_min

    @property
    def window_hours(self) -> int:
        """Length of the posting window, in hours.

        The window may wrap past midnight: ``start_hour: 15`` with
        ``end_hour: 15`` is a full 24 hours beginning at 3pm, and
        ``15`` to ``2`` is the eleven hours from 3pm to 2am. Equal start and end
        means the whole day rather than a zero-length window, because a
        zero-length window is never what anyone means.
        """
        span = (self.end_hour - self.start_hour) % 24
        return span or 24

    @model_validator(mode="after")
    def _check_window(self) -> "PostingConfig":
        # Slots are spread across the window; N posts need N gaps of at least a
        # minute to land on distinguishable times.
        window_minutes = self.window_hours * 60
        if self.posts_per_day > 1 and window_minutes < self.posts_per_day:
            raise ValueError(
                f"posting window {self.start_hour}:00-{self.end_hour}:00 is "
                f"{window_minutes} minutes, too short for "
                f"{self.posts_per_day} posts/day"
            )
        return self


class VideoConfig(StrictModel):
    """Output video parameters (SPEC §9 ``video``)."""

    width: int = Field(default=1080, gt=0)
    height: int = Field(default=1920, gt=0)
    fps: int = Field(default=30, ge=1, le=120)
    crf: int = Field(default=23, ge=0, le=51)
    preset: str = "veryfast"
    # SPEC §4.3: Reels-tab eligibility is 5-90s. Outside that range Instagram
    # publishes a regular video post instead, so these are hard bounds, not
    # advisory ones. They are configurable but validated against the platform
    # limits below so a campaign cannot quietly opt out of Reel eligibility.
    min_duration_sec: float = Field(default=5.0, gt=0)
    max_duration_sec: float = Field(default=90.0, gt=0)
    max_file_mb: float = Field(default=100.0, gt=0)

    # Instagram's hard Reels bounds. A campaign may narrow, never widen.
    # ClassVar, not a field: these are platform facts, not campaign settings,
    # and must not be overridable from config.yaml.
    REELS_MIN_SEC: ClassVar[float] = 5.0
    REELS_MAX_SEC: ClassVar[float] = 90.0

    @field_validator("preset")
    @classmethod
    def _known_preset(cls, v: str) -> str:
        valid = {
            "ultrafast", "superfast", "veryfast", "faster", "fast",
            "medium", "slow", "slower", "veryslow", "placebo",
        }
        if v not in valid:
            raise ValueError(f"video.preset {v!r} is not an x264 preset")
        return v

    @model_validator(mode="after")
    def _check_durations(self) -> "VideoConfig":
        if self.max_duration_sec <= self.min_duration_sec:
            raise ValueError(
                f"video.max_duration_sec ({self.max_duration_sec}) must exceed "
                f"video.min_duration_sec ({self.min_duration_sec})"
            )
        if self.min_duration_sec < self.REELS_MIN_SEC:
            raise ValueError(
                f"video.min_duration_sec ({self.min_duration_sec}) is below "
                f"Instagram's {self.REELS_MIN_SEC}s Reels floor; below it the "
                f"post is not Reels-eligible (SPEC §4.3)"
            )
        if self.max_duration_sec > self.REELS_MAX_SEC:
            raise ValueError(
                f"video.max_duration_sec ({self.max_duration_sec}) exceeds "
                f"Instagram's {self.REELS_MAX_SEC}s Reels ceiling (SPEC §4.3)"
            )
        return self

    @model_validator(mode="after")
    def _check_vertical(self) -> "VideoConfig":
        # 9:16 is what makes a Reel eligible for the Reels tab. Allow a small
        # tolerance for odd dimensions but reject anything not clearly vertical.
        if self.height <= self.width:
            raise ValueError(
                f"video dimensions {self.width}x{self.height} are not vertical; "
                f"Reels require a 9:16 portrait frame (SPEC §4.3)"
            )
        return self


class CompositionConfig(StrictModel):
    """How the parts are assembled (SPEC §9 ``composition``)."""

    #: 0 makes every video a single clip (the "hook" alone) — the shape of a
    #: meme reel, where there is nothing to cut to.
    bodies_per_video: int = Field(default=1, ge=0, le=10)
    #: When set above ``bodies_per_video``, each video picks a count in that
    #: range instead of always using the same number. Structural variation
    #: rather than cosmetic: a two-body cut is a different shape *and* a
    #: different length from a one-body cut, and length is itself worth
    #: testing. None means every video uses ``bodies_per_video``.
    bodies_per_video_max: int | None = Field(default=None, ge=1, le=10)
    # SPEC §6: flat 10% for the whole video. No ducking, no per-section levels.
    music_volume: float = Field(default=0.10, ge=0.0, le=1.0)
    #: Level of the clips' own sound. 1.0 leaves it alone, which is right when
    #: the clip carries a voice and the music is a bed under it. 0 silences
    #: the clips entirely — with ``music_volume: 1.0`` that is the music-first
    #: mix, where the song IS the content and the picture rides on it.
    clip_volume: float = Field(default=1.0, ge=0.0, le=1.0)
    #: Repeat a cut that comes out shorter than the platform's minimum length
    #: until it clears it, instead of failing the render. A three-second meme
    #: clip is a normal thing to have and a looped one is a normal thing to
    #: post; without this, short clips simply cannot be used.
    loop_to_min: bool = False
    #: The music is yours to post everywhere (you own it, or hold a licence
    #: covering every network). Preflight otherwise refuses a fan-out
    #: campaign with music in rotation, because third-party tracks are what
    #: took TikTok to zero views (CONTEXT §4).
    music_cleared: bool = False
    music_fade_out_sec: float = Field(default=1.5, ge=0.0, le=10.0)

    # Take the bed from a random point in the track rather than always from
    # 0:00. Lets a campaign upload whole songs instead of hand-cut snippets,
    # and turns one track into many distinct beds.
    music_random_start: bool = True
    # Offsets are quantised to this grid instead of being continuous. A
    # continuous offset would make every combination trivially unique, which
    # would silently defeat the dedupe guarantee in SPEC §10 — the tuple would
    # never repeat even while the visible content did.
    music_segment_sec: float = Field(default=15.0, gt=0.0, le=120.0)
    # Skip a track's intro, which is often sparse or silent.
    music_skip_intro_sec: float = Field(default=0.0, ge=0.0)
    # A bed starting mid-phrase pops without this.
    music_fade_in_sec: float = Field(default=0.5, ge=0.0, le=10.0)


    @model_validator(mode="after")
    def _body_range_is_ordered(self) -> "CompositionConfig":
        if (
            self.bodies_per_video_max is not None
            and self.bodies_per_video_max < self.bodies_per_video
        ):
            raise ValueError(
                f"composition.bodies_per_video_max "
                f"({self.bodies_per_video_max}) is below bodies_per_video "
                f"({self.bodies_per_video})"
            )
        return self

class VariationConfig(StrictModel):
    """Per-variant creative treatment (see ``src/variation.py``).

    Off by default. Turning it on changes what every render looks like, which
    is not something a campaign should acquire by upgrading.

    The defaults are set to the low end of *perceptible* rather than the high
    end of imperceptible. A 0.5% grade shift is invisible, and two cuts a
    viewer cannot tell apart are the same cut for every purpose that matters —
    including whichever one you were hoping would perform better.
    """

    enabled: bool = False

    #: Extra scale before cropping back, as a fraction. 0.05 = up to 5% punch-in.
    zoom_max: float = Field(default=0.05, ge=0.0, le=0.25)
    #: Frame rotation, degrees either way. The crop hides the corners; see
    #: ``Treatment.required_overscan`` for why zoom has to cover it.
    rotate_max_deg: float = Field(default=0.5, ge=0.0, le=3.0)
    #: eq brightness either way, in ffmpeg's -1..1 scale.
    brightness_max: float = Field(default=0.04, ge=0.0, le=0.3)
    #: Saturation either side of 1.0.
    saturation_max: float = Field(default=0.08, ge=0.0, le=0.5)
    #: Hue rotation, degrees either way.
    hue_max_deg: float = Field(default=4.0, ge=0.0, le=30.0)
    #: Film-grain strength passed to ffmpeg's noise filter (0 disables).
    grain_max: float = Field(default=6.0, ge=0.0, le=40.0)
    #: Playback rate either side of 1.0. Retimes audio with the picture.
    speed_max: float = Field(default=0.03, ge=0.0, le=0.2)
    #: Horizontal flip. Off by default because it mirrors any on-screen text
    #: and reverses a logo — only safe on shots with neither.
    allow_mirror: bool = False

    #: Music bed tempo either side of 1.0, independent of the picture. The
    #: bed is under the voice, so it can move without dragging dialogue with
    #: it — unlike ``speed_max``, which retimes everything together.
    music_tempo_max: float = Field(default=0.03, ge=0.0, le=0.2)
    #: Shelf tilt on the music bed, in dB. Positive lifts air and cuts low
    #: end; negative does the reverse. A different balance per variant.
    music_tilt_db: float = Field(default=1.5, ge=0.0, le=6.0)

    #: Shave up to this many seconds off the head of each video's first clip.
    trim_start_max_sec: float = Field(default=0.0, ge=0.0, le=3.0)
    #: Move the on-screen text up or down by up to this fraction of the frame
    #: height.
    overlay_shift_max: float = Field(default=0.0, ge=0.0, le=0.2)

    #: Render a separate version of every video for every account it goes to,
    #: instead of sending all of them the same file.
    #:
    #: This is the setting that matters. Platforms compare what a video
    #: *shows and sounds like*, and their matching is built to survive a
    #: crop, a grade or a speed change — so the knobs above make two files
    #: different without making two videos different. What does make them
    #: different is listed in ``per_account_vary``.
    per_account: bool = False
    #: What actually differs between two accounts' versions of one post:
    #:   clip    — a different clip from the same creative
    #:   caption — a different record from the bank: different on-screen
    #:             line, different caption, different title
    #:   cue     — a different start point in the song
    #: Each is used only as far as the library allows; with one clip there is
    #: nothing to vary and every account gets that clip.
    per_account_vary: tuple[Literal["clip", "caption", "cue"], ...] = (
        "clip", "caption", "cue",
    )


class OverlayConfig(StrictModel):
    """On-screen text, drawn by the renderer (see ``src/render.py``).

    The text itself comes from the description bank: a record may open with
    an ``overlay:`` line, and that line is drawn on the video the record is
    posted with. No ``overlay:`` line, no text — so a bank without any keeps
    producing clean video whatever this block says.
    """

    enabled: bool = True
    #: Font file, relative to the repo root. Bundled rather than looked up on
    #: the machine: a render on a Mac and a render on the Actions runner must
    #: produce the same picture.
    font_file: str = "fonts/Montserrat-ExtraBold.ttf"
    #: Glyph height as a fraction of frame WIDTH, so the look holds across
    #: output sizes. 0.06 is ~65px on a 1080-wide frame.
    size: float = Field(default=0.06, gt=0.0, le=0.3)
    #: Vertical position of the text block's top edge, as a fraction of frame
    #: height. The default sits under the top UI of every app and above the
    #: caption/handle overlay at the bottom.
    y: float = Field(default=0.16, ge=0.0, le=0.95)
    #: Wrap after this many characters per line.
    max_chars: int = Field(default=24, ge=6, le=80)
    color: str = "white"
    outline_color: str = "black"
    #: Outline thickness as a fraction of the glyph height.
    outline: float = Field(default=0.09, ge=0.0, le=0.5)

    @field_validator("color", "outline_color")
    @classmethod
    def _plain_colour(cls, v: str) -> str:
        # Goes straight into an ffmpeg filter string, where a colon or comma
        # would start a new option.
        if not re.fullmatch(r"[A-Za-z]+|#?[0-9A-Fa-f]{6}", v):
            raise ValueError(
                f"{v!r} must be a colour name or a 6-digit hex value"
            )
        return v


class FunnelConfig(StrictModel):
    """Where every post is trying to send the viewer.

    A view is not the goal; a stream or an install is. This block is the one
    place that goal is stated, and everything that can carry it — the
    caption, the first comment, the last seconds of the video — is filled in
    from here, so a campaign cannot post something that asks for nothing.

    ``{link}`` and ``{name}`` in any text are replaced with the creative's
    own ``link`` and ``title`` when it has them, this block's otherwise.
    """

    #: The one place people should end up: a smart link, a store page.
    link: str = ""
    #: What is being promoted, as a viewer would say it.
    name: str = ""
    #: Lines appended to the caption, rotated so the ask is not word for word
    #: the same on every post.
    cta: tuple[str, ...] = ()
    #: A network's own lines, when the ask differs there — YouTube
    #: descriptions carry a clickable link, Instagram captions do not.
    cta_by_network: dict[Service, tuple[str, ...]] = Field(default_factory=dict)
    #: 1 puts the ask on every post, 2 on every other, and so on. An ask on
    #: every single post reads as an advert; none at all converts nobody.
    cta_every: int = Field(default=1, ge=1, le=20)
    #: Posted as the first comment where the network allows it (Instagram),
    #: rotated. A link belongs here rather than in a caption.
    first_comment: tuple[str, ...] = ()
    #: What a Reel's sound is called on Instagram, in place of "Original
    #: audio": ``"{name} – Close Quarters"``. Only used when posting to
    #: Instagram directly. Empty leaves Instagram's default.
    audio_name: str = ""
    #: Drawn on the last seconds of the video — the title and where to hear
    #: it, at the moment someone has just decided they like it. ``|`` breaks
    #: the line.
    end_card: str = ""
    end_card_sec: float = Field(default=2.0, gt=0.0, le=10.0)
    #: Vertical position of the end card, as a fraction of frame height.
    end_card_y: float = Field(default=0.68, ge=0.0, le=0.95)

    @property
    def active(self) -> bool:
        return bool(self.cta or self.cta_by_network or self.first_comment or self.end_card)


class SeoConfig(StrictModel):
    """What this campaign wants to be found for (SPEC §9 addendum).

    Both TikTok and YouTube index spoken and written words and serve them
    through search, which is a traffic source that does not decay the way the
    feed does. A caption that reads well and mentions nothing searchable is
    legal, publishes fine, and is invisible to it.

    Keywords are per campaign rather than per platform because the subject is
    the same everywhere; where the platforms differ is *which field* carries
    the weight, and that is handled in ``platforms.advice``.
    """

    #: Phrases this campaign wants to rank for, most important first. Matched
    #: case-insensitively and on word boundaries, so "nyu" does not match
    #: "denyung".
    keywords: tuple[str, ...] = ()

    #: How far into the text a keyword still counts as front-loaded. Four words
    #: is the usual advice for a caption; the check is a nudge, not a rule.
    front_load_words: int = Field(default=4, ge=1, le=20)



class SelectionConfig(StrictModel):
    """Combination picking and dedupe rules (SPEC §9/§10 ``selection``)."""

    dedupe_on: tuple[DedupeDimension, ...] = (
        DedupeDimension.HOOK,
        DedupeDimension.BODY,
        DedupeDimension.MUSIC,
        DedupeDimension.CAPTION,
    )
    caption_cooldown_days: int = Field(default=14, ge=0)
    hook_cooldown_days: int = Field(default=3, ge=0)
    # SPEC §10 suggests >=90 days of unique combinations before the first
    # repeat. That is a judgement call about a campaign's tolerance for
    # repetition, not a platform limit, so it belongs in config rather than
    # hardcoded in preflight — a campaign running 1 post/day off a small
    # library may legitimately accept a shorter runway.
    min_runway_days: int = Field(default=90, ge=0)

    #: How hard to favour clips that have actually performed, 0 to 1.
    #:
    #: 0 keeps selection blind to results, which is what it has always been.
    #: 1 makes a proven winner ``performance_max_boost`` times likelier than a
    #: proven loser. Anything in between scales that.
    #:
    #: Deliberately not a default-on feature. Weighting toward winners costs
    #: variety, and variety is most of what keeps a feed working — with four
    #: body clips, favouring two of them makes the repetition problem worse,
    #: not better. It earns its place on a dimension with many options
    #: (captions, hooks) and rarely on one with few.
    performance_weight: float = Field(default=0.0, ge=0.0, le=1.0)

    #: Studio styles to put up more often, and by how much: a clip whose recipe
    #: (``recipes.json``, written by the studio job) is one of these styles is
    #: that many times likelier to be picked than its song's other clips. For
    #: the band's own footage (lofi, cutout, scene), which is scarce and is
    #: what people come to the band's account for.
    favour_styles: dict[str, float] = Field(default_factory=dict)

    #: Slots a night reserved per studio style, ``{cutout: 2, band: 1}``:
    #: filled style by style from the clips recipes.json says are that style,
    #: clips never posted first, before the ordinary selector fills the rest.
    #: A boost (``favour_styles``) only tilts the odds, and a song's measured
    #: medians tilt them back: 27 cutouts sat unposted for four nights behind
    #: the band style they were meant to replace. A quota is a promise.
    #: A key may name several styles, ``{"boarding|socks|crossing": 1}``: they
    #: share the slot and take turns, the one posted longest ago first.
    style_quota: dict[str, int] | None = None

    #: Never one style twice in a row on this page (2026-12-27, @8bit.tests: four Odd One Outs one after another, twice).
    #: ``{}`` turns it on; ``{oddscene: oddone}`` says which styles read as one to a viewer. Booking then puts the style
    #: before the colour, and top-up lets posts booked for one day trade places. None: the order is as it was.
    never_in_a_row: dict[str, str] | None = None

    #: Who takes a quota style's slot when that style has nothing left to post, ``{gags: lyricmat}`` (zoom.into.art 2026-12-23: a
    #: hand-made lyric film a day while they last, the one that stages itself on the days without).
    stand_in: dict[str, str] | None = None

    #: Only the quota's styles are ever booked: when they are short, the slot stays empty instead of going to an
    #: older style still in the library (nyc.daily.aesthetic 2026-12-17: a `sides` clip took a postcard's slot).
    quota_only: bool = False

    #: Ceiling on the advantage a winner can accumulate. Uncapped weighting is
    #: a feedback loop: a clip that got lucky early is picked more, gathers
    #: more luck, and entrenches. Every option keeps a floor of 1 so nothing
    #: is ever banned outright — that is what cooldowns are for.
    performance_max_boost: float = Field(default=3.0, ge=1.0, le=10.0)

    #: Which summary of an option's posts decides its rank.
    #:
    #: ``median`` is the safe default. ``mean`` is the right choice when a
    #: platform serves every post a seed audience: that floor becomes the
    #: median for any clip that breaks out less than half the time, so the
    #: ranking measures the floor rather than the clip. See
    #: ``attribution.Statistic``.
    performance_statistic: Statistic = Statistic.MEDIAN

    #: Let the randomizer fill whatever slots the lineup leaves empty. Turn
    #: off and the campaign posts ONLY what ``lineup.yaml`` spells out — every
    #: clip, song, start point and caption chosen by hand.
    auto_fill: bool = True

    #: Whether a video this account has already posted may go up again. The
    #: studio campaigns set this false: their videos are finished pieces, not
    #: combinations, so a repeat is the same post twice on one profile. Then a
    #: pick that only exists by relaxing dedupe is dropped and the slot stays
    #: empty: posting less beats posting a duplicate.
    repeats: bool = True

    @field_validator("style_quota")
    @classmethod
    def _quota_is_whole_slots(cls, v: dict[str, int] | None) -> dict[str, int] | None:
        for style, slots in (v or {}).items():
            if not all(shared_slot(style)):
                raise ValueError("selection.style_quota has an empty style name")
            if slots < 1:
                raise ValueError(
                    f"selection.style_quota[{style!r}] is {slots}; a style with "
                    f"no slots is left out, not set to 0"
                )
        named = [s for key in v or {} for s in shared_slot(key)]
        if twice := sorted({s for s in named if named.count(s) > 1}):
            raise ValueError(f"selection.style_quota names {twice} more than once")
        return v or None

    @field_validator("dedupe_on")
    @classmethod
    def _non_empty_unique(
        cls, v: tuple[DedupeDimension, ...]
    ) -> tuple[DedupeDimension, ...]:
        if not v:
            raise ValueError("selection.dedupe_on must name at least one dimension")
        if len(set(v)) != len(v):
            raise ValueError(f"selection.dedupe_on contains duplicates: {list(v)}")
        return v


#: Which post types each network actually accepts. A YouTube channel
#: configured to post ``reel``, or an Instagram channel posting ``short``, is
#: a copy-paste error that would otherwise surface as an opaque Buffer
#: rejection at publish time.
#:
#: Module-level rather than buried in a validator because the same rule binds
#: a Buffer *channel* wherever it is described — on a campaign today, on an
#: account under fan-out (see ``src/accounts.py``). One copy, one place to fix
#: when a network changes what it takes.
POST_TYPES_BY_SERVICE: dict[Service, set[PostType]] = {
    Service.INSTAGRAM: {PostType.REEL, PostType.POST, PostType.STORY},
    Service.TIKTOK: {PostType.POST},
    Service.YOUTUBE: {PostType.SHORT, PostType.POST},
}


def check_post_type(service: Service, post_type: PostType) -> None:
    """Raise ``ValueError`` if this network will not take this post type."""
    permitted = POST_TYPES_BY_SERVICE[service]
    if post_type not in permitted:
        raise ValueError(
            f"post_type {post_type.value!r} is not valid for "
            f"{service.value}; expected one of "
            f"{sorted(p.value for p in permitted)}"
        )


#: How many separate Buffer accounts the workflows are wired for.
#: GitHub refuses to run a workflow that dumps the secrets context, so a
#: dynamic campaign list cannot discover per-campaign secret names. Fixed
#: SLOTS solve it: the workflows name these statically and forever, and adding
#: an account is `gh secret set BUFFER_API_KEY_3` plus one line of config —
#: never a workflow edit.
BUFFER_KEY_SLOTS: tuple[str, ...] = (
    "BUFFER_API_KEY",
    *(f"BUFFER_API_KEY_{n}" for n in range(2, 9)),
)


#: The same idea for accounts that post to Instagram directly: a fixed set of
#: token slots the workflows pass through.
INSTAGRAM_TOKEN_SLOTS: tuple[str, ...] = (
    "IG_TOKEN",
    *(f"IG_TOKEN_{n}" for n in range(2, 17)),
)

#: And for channels that post to YouTube directly: one OAuth refresh token per
#: channel (a Brand Account channel is picked at consent time, so even channels
#: under one Google login need one each). The Cloud project's client id and
#: secret are shared by every slot and have fixed names of their own.
YOUTUBE_TOKEN_SLOTS: tuple[str, ...] = tuple(
    f"YT_REFRESH_TOKEN_{n}" for n in range(1, 31)
)
YOUTUBE_CLIENT_ID_SECRET = "YT_CLIENT_ID"
YOUTUBE_CLIENT_SECRET_SECRET = "YT_CLIENT_SECRET"


class BufferConfig(StrictModel):
    """Buffer channel binding (SPEC §9 ``buffer``).

    Only *secret names* live here, never secret values — the config file is
    committed to a public repo (SPEC §3).
    """

    api_key_secret: str = Field(min_length=1)
    # The channel id may live directly in config: it identifies a channel but
    # grants nothing without the API key. Keeping it out of Secrets is what
    # lets the workflows name a FIXED set of secrets no matter how many
    # campaigns exist — GitHub refuses to run a workflow that dumps the whole
    # secrets context, so per-campaign secret names cannot be discovered.
    channel_id: str | None = None
    channel_id_secret: str | None = None
    post_type: PostType = PostType.REEL
    # Which network this channel is. Drives both the metadata block the
    # publisher builds and the text limits descriptions are validated against
    # (YouTube's 100-char title cap in particular). Buffer's channel id alone
    # does not tell us the service without an extra API call per run.
    service: Service = Service.INSTAGRAM
    #: Ignored by services with no separate title field (Instagram, TikTok).
    title_strategy: TitleStrategy = TitleStrategy.DERIVE
    #: Posted as the first comment on Instagram, where a link belongs. A link
    #: in the caption is not clickable and costs reach; a first comment is
    #: pinned to the top and carries it without touching the caption's
    #: opening, which is what search and the scroll-stop both read.
    #: Empty means no comment is posted.
    first_comment: str = ""
    #: YouTube: push each Short to subscribers' feeds. Off by default —
    #: notifying a subscriber list a dozen times a day is a good way to lose
    #: it. Worth turning on for a channel posting a few times a day.
    notify_subscribers: bool = False
    # Buffer's organization id. Not a secret — it identifies an account but
    # grants nothing without the API key — so it lives in config rather than
    # in GitHub Secrets. Setting it matters for QUOTA: without it every top-up
    # run spends one of the 3,000 monthly requests rediscovering it, which at
    # 3 campaigns x 6 runs/day is 540 requests a month.
    organization_id: str | None = None

    @model_validator(mode="after")
    def _exactly_one_channel_source(self) -> "BufferConfig":
        if bool(self.channel_id) == bool(self.channel_id_secret):
            raise ValueError(
                "set exactly one of buffer.channel_id (the id itself) or "
                "buffer.channel_id_secret (the name of an env var holding it)"
            )
        return self

    @model_validator(mode="after")
    def _post_type_suits_service(self) -> "BufferConfig":
        check_post_type(self.service, self.post_type)
        return self

    @field_validator("api_key_secret")
    @classmethod
    def _key_slot_is_wired(cls, v: str) -> str:
        """Reject a key name the workflows do not pass through.

        A campaign referencing BUFFER_API_KEY_MYBRAND would load fine and then
        fail at 05:00 with "not set", because no workflow exports that name.
        Failing here says so while someone is looking.
        """
        if v not in BUFFER_KEY_SLOTS:
            raise ValueError(
                f"buffer.api_key_secret must be one of {list(BUFFER_KEY_SLOTS)} — "
                f"these are the slots the workflows pass through. Got {v!r}."
            )
        return v

    @field_validator("api_key_secret", "channel_id_secret")
    @classmethod
    def _looks_like_a_secret_name(cls, v: str | None) -> str | None:
        if v is None:
            return v
        # A value that looks like an actual token rather than an env var name is
        # the failure mode that leaks credentials into git. Catch it at load.
        if not v.replace("_", "").isalnum() or not v.isupper():
            raise ValueError(
                f"{v!r} must be the NAME of an environment variable "
                f"(UPPER_SNAKE_CASE), not a secret value"
            )
        return v


class AnalyticsConfig(StrictModel):
    """Where to read this product's acquisition figures (optional).

    Absent by default: most campaigns have no admin API behind them, and a
    campaign without one must keep working exactly as before. Present, it
    names an endpoint and the *name* of the secret holding its bearer key —
    never the key, which lives in the environment like every other credential.
    """

    #: e.g. https://admin.example.org/api/v1 — no trailing slash needed.
    base_url: str = ""
    #: Environment variable holding the bearer token.
    api_key_secret: str = ""

    @property
    def configured(self) -> bool:
        return bool(self.base_url and self.api_key_secret)


class NotifyConfig(StrictModel):
    """Alerting (SPEC §9 ``notify``)."""

    webhook_secret: str = Field(min_length=1)
    # SPEC §12: "Weekly digest even on success. Silence must never be
    # ambiguous between 'healthy' and 'dead'." DIGEST belongs in the default
    # for exactly that reason — a campaign that has to opt in to knowing it is
    # alive will not.
    on: tuple[NotifyEvent, ...] = (
        NotifyEvent.FAILURE,
        NotifyEvent.QUEUE_EMPTY,
        NotifyEvent.QUOTA_HIGH,
        NotifyEvent.LICENSE_MISSING,
        NotifyEvent.DEDUPE_RELAXED,
        NotifyEvent.QUEUE_STALE,
        NotifyEvent.DISTRIBUTION_LOST,
        NotifyEvent.DIGEST,
    )

    #: Share of a day's posts reaching nobody before that day counts as
    #: lost. Measured, not guessed: this account's healthy days sit at 0%
    #: and its outage ran 92-100%, so anywhere in between separates them.
    distribution_dead_share: float = Field(default=0.7, gt=0.0, le=1.0)
    #: Consecutive posting days above that share before alerting. One bad
    #: day happens; three in a row is a channel, not a batch.
    distribution_days: int = Field(default=3, ge=2, le=14)

    #: Search terms to leave out of the demand calculation entirely.
    #:
    #: For queries the copy could not sensibly answer — a person's name, some
    #: other product someone searched for. They are real searches, but a
    #: caption cannot serve them, and counting them means the only way to
    #: clear the floor is to write them into the copy: the number improves
    #: while the writing gets worse. Keep this short, and only for terms you
    #: have actually looked at.
    demand_ignore: tuple[str, ...] = ()

    #: Alert when captions speak to less than this share of search volume.
    #: The gap sat at 53% before anyone looked and rose to 92% once the
    #: missing words went in; a floor between the two catches the drift
    #: back without firing on the terms not worth chasing.
    demand_coverage_floor: float = Field(default=0.75, ge=0.0, le=1.0)

    #: Hours the channel may have nothing scheduled before that is wrong.
    #: Derived from cadence rather than picked: at 12/day a slot comes
    #: every two hours, so six hours of silence is already three missed.
    #: Left generous so a campaign posting twice a day does not alert on a
    #: normal overnight gap.
    max_schedule_gap_hours: float = Field(default=6.0, gt=0.0, le=72.0)

    @field_validator("webhook_secret")
    @classmethod
    def _looks_like_a_secret_name(cls, v: str) -> str:
        if not v.replace("_", "").isalnum() or not v.isupper():
            raise ValueError(
                f"notify.webhook_secret {v!r} must be the NAME of an "
                f"environment variable (UPPER_SNAKE_CASE), not a URL"
            )
        return v


#: A creative name becomes a directory name (``campaigns/<slug>/creatives/
#: <name>/``) and a log/history field, so it is held to the same "safe
#: anywhere" bar as a campaign slug — see ``CampaignConfig._slug_is_path_safe``.
_CREATIVE_NAME = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


class AccountFilter(StrictModel):
    """Which accounts a campaign fans out to (HANDOFF phase 2).

    Defaults to **every** account, which is the confirmed intent: every
    campaign posts to every connected Buffer account. This exists so opting
    one out later is a line of config rather than a refactor — ``block`` with
    an empty list is "block nothing".

    There is deliberately no dashboard control for it.
    """

    mode: Literal["allow", "block"] = "block"
    names: tuple[str, ...] = ()

    @model_validator(mode="after")
    def _allow_nothing_is_a_mistake(self) -> "AccountFilter":
        # `allow` with an empty list reads as "allow everything" and means the
        # opposite — a campaign that renders nightly and posts nowhere, with
        # nothing failing to say so.
        if self.mode == "allow" and not self.names:
            raise ValueError(
                "accounts.mode 'allow' with no names would post to nothing; "
                "list the accounts to allow, or use mode 'block'"
            )
        return self

    def allows(self, name: str) -> bool:
        """Whether this campaign reaches the named account."""
        if self.mode == "allow":
            return name in self.names
        return name not in self.names


class CreativeConfig(StrictModel):
    """One self-contained clip pool within a campaign (HANDOFF phase 1).

    A creative owns its own hooks, bodies and music — its own Release tag,
    its own licence record — and nothing else. Captions stay campaign-wide on
    purpose: HANDOFF describes a creative as "its own hook/body/music pool"
    only, and phase 3's AI captions take the creative as an *input* rather
    than drawing from a per-creative bank, so splitting the caption bank now
    would just have to be undone.
    """

    name: str = DEFAULT_CREATIVE
    #: Relative chance of being picked for a slot, not a percentage — two
    #: creatives at weight 1 split evenly regardless of a third at weight 5.
    #: Uniform by default (SPEC-style: every creative equally likely until a
    #: campaign says otherwise).
    weight: float = Field(default=1.0, gt=0.0)
    #: This creative's own asset Release tag. None falls back to the
    #: campaign's own ``assets_tag`` — which is what makes the *first*
    #: creative of an existing campaign a zero-change migration: same tag,
    #: same filenames, same numbering.
    assets_release: str | None = None
    #: Draw the *videos* from the campaign's own library and only the music
    #: from this creative's. This is what a song is: its own track, its own
    #: captions, cut over any clip in the pool every song shares. Without it
    #: every song needs its own copy of every video, and a clip added for one
    #: is invisible to the rest.
    shared_videos: bool = False
    #: Exact start points for this creative's music, in seconds, by track
    #: filename: ``{music_01.mp3: [42, 73.5]}``. A track listed here only
    #: ever starts at one of its cues — the drop, the hook, the line the meme
    #: is about — instead of at a random point on the segment grid. Tracks
    #: not listed keep the grid.
    music_cues: dict[str, tuple[float, ...]] = Field(default_factory=dict)
    #: Accounts this creative posts to, by name from ``accounts.yaml``. Empty
    #: means every account the campaign reaches. Narrows the campaign's own
    #: ``accounts`` filter, never widens it.
    accounts: tuple[str, ...] = ()
    #: What this creative is called to a viewer — a song title — and where it
    #: lives. Fill ``{name}`` and ``{link}`` in the campaign's funnel text.
    title: str = ""
    link: str = ""
    #: The song's id in Instagram's music catalogue (``scripts/ig_audio_search.py``), attached to every Reel of
    #: this creative posted directly to a Facebook-login account so it is filed under the song's audio page.
    #: Normally left empty here and read from ``studio/songs/<slug>/song.json`` (``ig_audio_id``), where the
    #: song's other facts live; set here only to override that for one campaign.
    ig_audio_id: str | None = None

    @field_validator("music_cues")
    @classmethod
    def _cues_are_real_times(
        cls, v: dict[str, tuple[float, ...]]
    ) -> dict[str, tuple[float, ...]]:
        for track, cues in v.items():
            if not cues:
                raise ValueError(
                    f"music_cues[{track!r}] is empty; list at least one start "
                    f"time or remove the entry"
                )
            if any(c < 0 for c in cues):
                raise ValueError(f"music_cues[{track!r}] has a negative time")
        return v

    @field_validator("name")
    @classmethod
    def _name_is_safe(cls, v: str) -> str:
        if not _CREATIVE_NAME.match(v):
            raise ValueError(
                f"creative name {v!r} must be lowercase letters, digits and "
                f"underscore, starting with a letter — it becomes a "
                f"directory name under campaigns/<slug>/creatives/"
            )
        return v


class CampaignConfig(StrictModel):
    """One campaign: a brand, its assets, its channel, its cadence."""

    slug: str = Field(min_length=1, max_length=64)
    timezone: str
    # Which Release holds the source clips. Defaults to this campaign's own
    # ``assets-<slug>``, but several campaigns posting the same content to
    # different networks should point at ONE library rather than each holding
    # a duplicate copy of every clip.
    #
    # This is the campaign-level fallback a creative with no assets_release of
    # its own resolves to (``creative_assets_tag``) — it is not itself "the"
    # library once a campaign has more than one creative.
    assets_release: str | None = None
    posting: PostingConfig = PostingConfig()
    video: VideoConfig = VideoConfig()
    composition: CompositionConfig = CompositionConfig()
    selection: SelectionConfig = SelectionConfig()
    seo: SeoConfig = SeoConfig()
    variation: VariationConfig = VariationConfig()
    overlay: OverlayConfig = OverlayConfig()
    funnel: FunnelConfig = FunnelConfig()
    buffer: BufferConfig
    notify: NotifyConfig
    analytics: AnalyticsConfig = AnalyticsConfig()
    #: One self-contained clip pool by default — a campaign that has never
    #: heard of creatives keeps working exactly as before (SPEC §2.2: a
    #: campaign without a feature must not have to know the feature exists).
    creatives: tuple[CreativeConfig, ...] = (CreativeConfig(),)
    #: Which of the repo's Buffer accounts this campaign posts to. Empty
    #: block list = all of them, which is the intended default under fan-out
    #: (HANDOFF phase 2). Ignored until the fan-out publisher lands.
    accounts: AccountFilter = AccountFilter()

    @field_validator("creatives")
    @classmethod
    def _creatives_non_empty_unique(
        cls, v: tuple[CreativeConfig, ...]
    ) -> tuple[CreativeConfig, ...]:
        if not v:
            raise ValueError("campaign must declare at least one creative")
        names = [c.name for c in v]
        if len(set(names)) != len(names):
            raise ValueError(f"creatives has duplicate names: {names}")
        return v

    @model_validator(mode="after")
    def _creatives_do_not_share_a_tag(self) -> "CampaignConfig":
        """Two creatives resolving to the same Release tag would silently
        share every clip — the exact trap a creative exists to prevent
        (HANDOFF phase 1: "clips never mix across creatives"). The easiest
        way into it is forgetting to set ``assets_release`` on a second
        creative, which then quietly falls back to the campaign's own tag —
        the same one the first creative already uses. Caught here as a hard
        failure rather than a runway/dedupe number that just looks a little
        off.
        """
        for creative in self.creatives:
            if creative.shared_videos and not creative.assets_release:
                raise ValueError(
                    f"creative {creative.name!r} sets shared_videos but has no "
                    f"assets_release — it needs its own Release for its music"
                )
        by_tag: dict[str, list[str]] = {}
        for creative in self.creatives:
            by_tag.setdefault(self.creative_assets_tag(creative), []).append(
                creative.name
            )
        collisions = {tag: names for tag, names in by_tag.items() if len(names) > 1}
        if collisions:
            detail = "; ".join(
                f"{tag!r}: {', '.join(names)}" for tag, names in collisions.items()
            )
            raise ValueError(
                f"creatives must each have their own asset pool, but these "
                f"resolve to the same Release tag — {detail}. Set a distinct "
                f"assets_release on every creative but one."
            )
        return self

    @field_validator("slug")
    @classmethod
    def _slug_is_path_safe(cls, v: str) -> str:
        # The slug becomes a directory name and part of a secret name, so it has
        # to be safe in both. Rejecting here beats sanitising at each use site.
        if not all(c.isalnum() or c in "-_" for c in v):
            raise ValueError(
                f"slug {v!r} may contain only letters, digits, hyphen, underscore"
            )
        return v

    @field_validator("timezone")
    @classmethod
    def _real_timezone(cls, v: str) -> str:
        try:
            zoneinfo.ZoneInfo(v)
        except Exception as exc:
            raise ValueError(f"timezone {v!r} is not a valid IANA zone: {exc}") from exc
        return v

    @property
    def assets_tag(self) -> str:
        """Release tag holding this campaign's source clips."""
        return self.assets_release or f"assets-{self.slug}"

    @property
    def library_key(self) -> str:
        """Name of the drop folder feeding this campaign's clip library.

        Keyed off the Release, not the slug, so campaigns sharing one library
        share one inbox. Three campaigns posting the same clips to Instagram,
        TikTok and YouTube should be one folder you drop into — not three that
        each need the same three files, uploaded three times.

        Falls back to the slug for a campaign with its own Release, which is
        what ``assets-<slug>`` reduces to, so nothing moves for those.
        """
        return self.assets_tag.removeprefix("assets-") or self.slug

    def creative_assets_tag(self, creative: CreativeConfig) -> str:
        """Release tag holding one creative's source clips.

        Falls back to the campaign's own tag, so a campaign's first creative
        — the one with no ``assets_release`` of its own — resolves to exactly
        the tag it already used before creatives existed.
        """
        return creative.assets_release or self.assets_tag

    def creative_video_tag(self, creative: CreativeConfig) -> str:
        """Release tag holding the videos one creative cuts from.

        The campaign's own library for a creative that shares the pool, its
        own Release otherwise.
        """
        if creative.shared_videos:
            return self.assets_tag
        return self.creative_assets_tag(creative)

    def creative_library_key(self, creative: CreativeConfig) -> str:
        """Name of the drop folder feeding one creative's clip library.

        Mirrors ``library_key``, but per creative: a creative with its own
        Release tag gets its own ``inbox/`` folder, so dropping files for the
        second creative can never land in the first creative's pool.
        """
        tag = self.creative_assets_tag(creative)
        return tag.removeprefix("assets-") or f"{self.slug}-{creative.name}"

    def creative_dir(self, campaign_dir: Path, creative: CreativeConfig) -> Path:
        """Where one creative's own committed files live."""
        return campaign_dir / "creatives" / creative.name

    def creative_licenses_path(self, campaign_dir: Path, creative: CreativeConfig) -> Path:
        """Where this creative's music licence record is committed in git.

        Deliberately a file *in the repo*, not inside the downloaded Release:
        the two used to be separate copies an operator kept in sync by hand,
        which is exactly the kind of silent drift SPEC §9's "fail loud, never
        a silent default" exists to rule out. One committed file per creative
        is the only copy now.
        """
        return campaign_dir / "creatives" / creative.name / "LICENSES.md"

    @property
    def zone(self) -> zoneinfo.ZoneInfo:
        """The campaign's timezone as a usable object."""
        return zoneinfo.ZoneInfo(self.timezone)


def load_config(path: Path) -> CampaignConfig:
    """Load and validate a campaign config, or raise ``ConfigError``.

    Every failure mode — missing file, unparseable YAML, wrong shape, bad value
    — surfaces as ``ConfigError`` with the offending key named. Nothing here
    falls back to a default when the file is wrong.
    """
    if not path.is_file():
        raise ConfigError(f"config not found: {path}")

    try:
        raw: Any = yaml.load(path.read_text(encoding="utf-8"), Loader=Yaml12Loader)
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path} is not valid YAML: {exc}") from exc

    if raw is None:
        raise ConfigError(f"{path} is empty")
    if not isinstance(raw, dict):
        raise ConfigError(f"{path} must contain a YAML mapping, got {type(raw).__name__}")

    try:
        return CampaignConfig.model_validate(raw)
    except Exception as exc:
        # Pydantic's own message already names the offending key path; wrapping
        # it in our type keeps the CLI's error handling uniform.
        raise ConfigError(f"{path} failed validation:\n{exc}") from exc


def load_campaign(campaigns_dir: Path, slug: str) -> CampaignConfig:
    """Load ``campaigns/<slug>/config.yaml`` and check it agrees with its folder.

    A config whose ``slug`` disagrees with its directory name is the kind of
    copy-paste error that silently posts campaign A's content to campaign B's
    channel, so it is a hard failure.
    """
    config = load_config(campaigns_dir / slug / "config.yaml")
    if config.slug != slug:
        raise ConfigError(
            f"campaigns/{slug}/config.yaml declares slug {config.slug!r}; "
            f"it must match its directory name"
        )
    return config
