"""Buffer GraphQL publisher (SPEC §0, §8).

Responsibility: implement ``Publisher`` against Buffer's GraphQL API.

API surface (verified against the live schema on 2026-08-12 — see README §0):

* One endpoint, ``POST https://api.buffer.com``, ``Authorization: Bearer <key>``
  with a personal API key. The legacy REST API is not used: Buffer stopped
  accepting new developer app registrations there (SPEC §0).
* ``createPost(input: CreatePostInput!): PostActionPayload!`` — a *union*, not a
  nullable object. Every failure mode is a distinct member type, which is what
  lets this module map errors to typed exceptions without ever reading a message
  string (SPEC §2.2).
* Media is URL-only: ``VideoAssetInput.url`` is ``String!`` and there is no
  upload field. ``thumbnailUrl`` is documented as "do not use — the API rejects
  video assets that set this field", so it is never sent.
* ``schedulingType: automatic`` asks Buffer's workers to publish unattended;
  ``notification`` only sends a reminder to a human. SPEC §0 is emphatic that
  reminder mode is not automation, so this module requests ``automatic`` and
  *verifies* what came back rather than assuming.
* A trial reel is ``metadata.instagram.trialReelGraduationStrategy``: ``manual``
  or ``automatic`` (developers.buffer.com, read 2026-12-23). Buffer cannot tell
  whether Instagram has given the channel trial reels: if it has not, Instagram
  refuses the post at its slot and it ends in ``error``, unposted. It never goes
  out as a normal reel instead. A trial cannot have collaborators.
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta
from typing import Any, Callable, Mapping

import requests

from src.config import PostType
from src.errors import (
    AuthError,
    InvalidPostError,
    PublishError,
    QuotaError,
    RateLimitError,
)
from src.logging import StructuredLogger
from src.platforms import Service
from src.publishers.base import (
    QueueState,
    MetricRow,
    PostMetrics,
    PublishedPost,
    Publisher,
    PublishRequest,
)

ENDPOINT = "https://api.buffer.com"
REQUEST_TIMEOUT_SEC = 60

#: Selection set shared by createPost and editPost. ``__typename`` first because
#: it is what the error mapping dispatches on.
_POST_ACTION_PAYLOAD = """
    __typename
    ... on PostActionSuccess {
      post { id dueAt status schedulingType }
    }
    ... on NotFoundError { message }
    ... on UnauthorizedError { message }
    ... on UnexpectedError { message }
    ... on LimitReachedError { message }
    ... on InvalidInputError { message }
    ... on RestProxyError { code message link }
"""

CREATE_POST = f"""
mutation UgcFactoryCreatePost($input: CreatePostInput!) {{
  createPost(input: $input) {{{_POST_ACTION_PAYLOAD}}}
}}
"""

#: The same for a trial reel, asking what Buffer kept of the trial setting. A
#: separate document on purpose: if Buffer renames that field, trials stop and
#: every ordinary post (the daily show) still goes out.
CREATE_TRIAL_POST = CREATE_POST.replace(
    "schedulingType }",
    "schedulingType metadata { ... on InstagramPostMetadata "
    "{ trialReelGraduationStrategy } } }",
)

DELETE_POST = """
mutation UgcFactoryDeletePost($input: DeletePostInput!) {
  deletePost(input: $input) {
    __typename
    ... on DeletePostSuccess { id }
    ... on VoidMutationError { message }
  }
}
"""

ACCOUNT = """
query UgcFactoryAccount {
  account { id organizations { id name } }
}
"""

POSTS = """
query UgcFactoryPosts($input: PostsInput!, $first: Int) {
  posts(input: $input, first: $first) {
    edges { node { id dueAt status schedulingType channelId } }
  }
}
"""

# Diagnostic only: adds the fields that explain a post that did not publish.
# `error` is where Buffer surfaces the network's own refusal, which is the
# single most useful field when something sits in the queue past its slot.
POSTS_DIAGNOSTIC = """
query UgcFactoryPostsDiagnostic($input: PostsInput!, $first: Int) {
  posts(input: $input, first: $first) {
    edges { node {
      id dueAt sentAt status schedulingType notificationStatus
      error { message supportUrl }
      externalLink channelService
      metadata { ... on InstagramPostMetadata {
        type shouldShareToFeed trialReelGraduationStrategy
      } }
    } }
  }
}
"""

#: What a trial reel needs of the schema. Introspection only: reads types,
#: touches no post.
TRIAL_SCHEMA = """
query UgcFactoryTrialSchema {
  input: __type(name: "InstagramPostMetadataInput") {
    inputFields { name type { kind name ofType { kind name } } }
  }
  strategy: __type(name: "InstagramTrialReelGraduationStrategy") {
    enumValues { name }
  }
  output: __type(name: "InstagramPostMetadata") { fields { name } }
}
"""

#: Instagram's names for who shows a trial to followers, and Buffer's.
_TRIAL_STRATEGY = {"MANUAL": "manual", "SS_PERFORMANCE": "automatic"}

#: Per-post metrics. ``metrics`` takes no arguments and travels with the post,
#: so this costs the same handful of paginated requests as listing posts alone
#: — attribution is close to free, which was not obvious until the schema was
#: actually introspected.
POST_METRICS = """
query UgcFactoryPostMetrics($input: PostsInput!, $first: Int, $after: String) {
  posts(input: $input, first: $first, after: $after) {
    pageInfo { hasNextPage endCursor }
    edges { node {
      id sentAt channelService
      metrics { type name value unit }
    } }
  }
}
"""

#: Union members that mean "this will never succeed as sent". Mapping by
#: ``__typename`` — not by message text — is what SPEC §2.2 requires: Buffer can
#: reword every one of these without inverting our retry logic.
_ERROR_MAP: dict[str, type[PublishError]] = {
    "UnauthorizedError": AuthError,
    "InvalidInputError": InvalidPostError,
    "NotFoundError": InvalidPostError,
    "LimitReachedError": QuotaError,
    # Genuinely unexpected server-side trouble is the one union member worth
    # retrying; PublishError.retryable is True.
    "UnexpectedError": PublishError,
}


class BufferPublisher(Publisher):
    """Publishes to a Buffer channel over GraphQL."""

    def __init__(
        self,
        api_key: str,
        log: StructuredLogger,
        *,
        organization_id: str | None = None,
        session: requests.Session | None = None,
        sleep: Callable[[float], None] = time.sleep,
        max_attempts: int = 3,
    ) -> None:
        if not api_key:
            raise AuthError("Buffer API key is empty")
        self._api_key = api_key
        self._log = log
        self._session = session or requests.Session()
        self._sleep = sleep
        self._max_attempts = max_attempts
        self._organization_id = organization_id
        #: SPEC §3 — the free plan allows 3,000 requests per 30 days. Counting
        #: here rather than at the call sites means nothing can bypass the meter.
        self.request_count = 0

    # ----------------------------------------------------------------- plumbing

    def _gql(self, query: str, variables: Mapping[str, Any]) -> dict[str, Any]:
        """Execute one GraphQL operation, retrying only transient failures."""
        last: Exception | None = None
        for attempt in range(1, self._max_attempts + 1):
            self.request_count += 1
            try:
                response = self._session.request(
                    "POST",
                    ENDPOINT,
                    json={"query": query, "variables": dict(variables)},
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {self._api_key}",
                    },
                    timeout=REQUEST_TIMEOUT_SEC,
                )
            except requests.RequestException as exc:
                last = RateLimitError(f"Buffer request failed: {exc}")
                if attempt == self._max_attempts:
                    raise last from exc
                self._sleep(2**attempt)
                continue

            if response.status_code in (401, 403):
                raise AuthError(
                    f"Buffer rejected the API key (HTTP {response.status_code}). "
                    f"Check the key is a current personal access token."
                )
            if response.status_code == 429:
                # Retryable, but each retry costs another request against the
                # 3,000/30-day budget, so back off rather than hammering.
                last = RateLimitError("Buffer rate limited the request (HTTP 429)")
                if attempt == self._max_attempts:
                    raise last
                self._sleep(2**attempt)
                continue
            if response.status_code >= 500:
                last = PublishError(f"Buffer returned HTTP {response.status_code}")
                if attempt == self._max_attempts:
                    raise last
                self._sleep(2**attempt)
                continue
            if response.status_code >= 400:
                raise InvalidPostError(
                    f"Buffer rejected the request (HTTP {response.status_code}): "
                    f"{response.text[:400]}"
                )

            try:
                body: dict[str, Any] = response.json()
            except ValueError as exc:
                raise PublishError(
                    f"Buffer returned non-JSON: {response.text[:300]}"
                ) from exc

            # Top-level `errors` means the *document* failed (validation, auth),
            # which no amount of retrying fixes.
            if body.get("errors"):
                messages = "; ".join(
                    str(e.get("message", e)) for e in body["errors"]
                )
                raise InvalidPostError(f"Buffer GraphQL error: {messages[:500]}")
            data = body.get("data")
            if not isinstance(data, dict):
                raise PublishError(f"Buffer response had no data: {str(body)[:300]}")
            return data

        raise last or PublishError("Buffer request exhausted retries")

    def _raise_for_payload(self, payload: Mapping[str, Any], operation: str) -> None:
        """Translate a union error member into a typed exception."""
        typename = str(payload.get("__typename", ""))
        message = str(payload.get("message", "")) or "(no message)"

        if typename == "RestProxyError":
            # Buffer proxying an upstream (Instagram) error. The numeric code is
            # the stable signal; 4xx from the network is our bad payload, 5xx is
            # theirs and worth a retry.
            code = payload.get("code")
            detail = f"Buffer RestProxyError code={code}: {message[:300]}"
            try:
                numeric = int(code)  # type: ignore[arg-type]
            except (TypeError, ValueError):
                raise PublishError(detail)
            if 400 <= numeric < 500:
                raise InvalidPostError(detail)
            raise PublishError(detail)

        error_cls = _ERROR_MAP.get(typename)
        if error_cls is not None:
            raise error_cls(f"Buffer {operation} failed ({typename}): {message[:300]}")

        raise PublishError(
            f"Buffer {operation} returned unrecognised payload {typename!r} — "
            f"the schema may have changed: {str(payload)[:300]}"
        )

    def _org_id(self) -> str:
        """Resolve and cache the organization id the API requires for queries."""
        if self._organization_id:
            return self._organization_id
        data = self._gql(ACCOUNT, {})
        orgs = ((data.get("account") or {}).get("organizations")) or []
        if not orgs:
            raise AuthError(
                "Buffer account has no organizations — the API key may belong "
                "to a user without an organization"
            )
        self._organization_id = str(orgs[0]["id"])
        self._log.info("buffer_org_resolved", organization_id=self._organization_id)
        return self._organization_id

    # ------------------------------------------------------------------- reads

    def queue_state(self, channel_id: str) -> QueueState:
        """Count posts occupying a queue slot, and find the earliest (SPEC §4.1).

        ``scheduled`` and ``sending`` both hold a slot; ``sent`` has released
        one and ``draft``/``error`` never held one. Counting anything else would
        make the top-up job push too few or too many.

        ``dueAt`` was always in this query and always discarded. Returning it
        is what lets the caller tell a queue that is full from one that is
        merely full *by count* while nothing publishes for hours.
        """
        data = self._gql(
            POSTS,
            {
                "input": {
                    "organizationId": self._org_id(),
                    "filter": {
                        "channelIds": [channel_id],
                        "status": ["scheduled", "sending"],
                    },
                },
                "first": 100,
            },
        )
        edges = ((data.get("posts") or {}).get("edges")) or []
        due: list[datetime] = []
        scheduled: list[tuple[str, datetime | None]] = []
        for edge in edges:
            node = (edge or {}).get("node") or {}
            raw = node.get("dueAt")
            at: datetime | None = None
            if raw:
                try:
                    at = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
                    due.append(at)
                except ValueError:
                    # One unparseable timestamp must not cost the whole reading —
                    # the depth is still correct and still worth returning.
                    self._log.warning("buffer_due_at_unparsable", value=str(raw)[:40])
            if node.get("id"):
                scheduled.append((str(node["id"]), at))
        state = QueueState(
            depth=len(edges), next_due=min(due) if due else None,
            scheduled=tuple(scheduled),
        )
        self._log.info(
            "buffer_queue_depth",
            channel_id_suffix=channel_id[-4:],
            depth=state.depth,
            next_due=state.next_due.isoformat() if state.next_due else None,
        )
        return state

    def scheduled_slots(self, channel_id: str) -> list[datetime]:
        data = self._gql(
            POSTS,
            {
                "input": {
                    "organizationId": self._org_id(),
                    "filter": {"channelIds": [channel_id], "status": ["scheduled", "sending"]},
                },
                "first": 100,
            },
        )
        edges = ((data.get("posts") or {}).get("edges")) or []
        return [d for d in (_parse_dt((e.get("node") or {}).get("dueAt")) for e in edges) if d]

    def find_scheduled_post(
        self, channel_id: str, scheduled_for: datetime
    ) -> PublishedPost | None:
        """Look for a post already occupying this slot (SPEC §11 crash resume).

        Matching happens here rather than in a server-side ``dueAt`` filter.
        An earlier version passed ``{gte, lte}``, which is not the shape of
        Buffer's ``DateTimeComparator`` — and because this path only runs after
        a crash, the mistake sat undiscovered until the first real stranded
        item, then broke the whole top-up. Comparing client-side costs the same
        single request and depends on nothing but ``dueAt`` itself.

        A one-minute tolerance, because Buffer normalises ``dueAt`` to its own
        granularity; an exact match would report "not found" and cause the
        double-push this function exists to prevent.
        """
        window = timedelta(minutes=1)
        data = self._gql(
            POSTS,
            {
                "input": {
                    "organizationId": self._org_id(),
                    "filter": {
                        "channelIds": [channel_id],
                        "status": ["scheduled", "sending", "sent"],
                    },
                },
                "first": 100,
            },
        )
        edges = ((data.get("posts") or {}).get("edges")) or []
        for edge in edges:
            node = edge.get("node") or {}
            due = _parse_dt(node.get("dueAt"))
            if due is None:
                continue
            if abs((due - scheduled_for).total_seconds()) <= window.total_seconds():
                return PublishedPost(
                    post_id=str(node["id"]),
                    scheduled_for=due,
                    will_publish_automatically=(
                        node.get("schedulingType") == "automatic"
                    ),
                )
        return None

    # ------------------------------------------------------------------ writes

    def create_post(self, request: PublishRequest) -> PublishedPost:
        self._log.info("buffer_create_post", **request.redacted())

        metadata = _metadata_for(request)
        variables = {
            "input": {
                "channelId": request.channel_id,
                "text": request.text,
                # URL-only: VideoAssetInput.url is String! and there is no
                # upload path. thumbnailUrl is deliberately omitted — the schema
                # documents that setting it makes the API reject the asset.
                "assets": [{"video": {"url": request.video_url}}],
                # customScheduled + dueAt pins the post to our computed slot.
                # addToQueue would instead defer to Buffer's own schedule and
                # silently ignore the spread we calculated.
                "mode": "customScheduled",
                "dueAt": request.scheduled_for.isoformat(),
                # The whole point of the system (SPEC §0/§1).
                "schedulingType": "automatic",
                # NON_NULL in the schema. True would park every post in an
                # approval queue that no cron job can clear.
                "needsApproval": False,
                **({"metadata": metadata} if metadata else {}),
            }
        }

        data = self._gql(
            CREATE_TRIAL_POST if request.trial else CREATE_POST, variables
        )
        payload = data.get("createPost") or {}
        if payload.get("__typename") != "PostActionSuccess":
            self._raise_for_payload(payload, "createPost")

        post = payload.get("post") or {}
        post_id = post.get("id")
        if not post_id:
            raise PublishError(
                f"Buffer reported success without a post id: {str(payload)[:300]}"
            )

        scheduling = post.get("schedulingType")
        automatic = scheduling == "automatic"
        if not automatic:
            # SPEC §0: reminder mode is a push notification someone taps by
            # hand. Surfacing it as a hard failure is deliberate — a silent
            # downgrade would look like a working pipeline that never posts.
            raise InvalidPostError(
                f"Buffer accepted post {post_id} in {scheduling!r} mode, not "
                f"'automatic'. The channel is set to reminder-based publishing, "
                f"so nothing will publish unattended. Turn off reminders for "
                f"this channel in Buffer, or the account is not an Instagram "
                f"Business/Creator account."
            )

        if request.trial and not (post.get("metadata") or {}).get(
            "trialReelGraduationStrategy"
        ):
            # Buffer took the post and dropped the trial setting, so at its slot
            # it would be an ordinary reel on the page's grid. Take back the
            # post we have just made rather than let that happen.
            self.delete_post(str(post_id))
            raise InvalidPostError(
                f"Buffer accepted post {post_id} without its trial setting; "
                f"it was taken back rather than posted as a normal reel"
            )

        result = PublishedPost(
            post_id=str(post_id),
            scheduled_for=_parse_dt(post.get("dueAt")),
            will_publish_automatically=automatic,
        )
        self._log.info(
            "buffer_post_created",
            post_id=result.post_id,
            due_at=post.get("dueAt"),
            status=post.get("status"),
            trial=request.trial,
        )
        return result

    def fetch_metrics(
        self, channel_id: str, start: datetime, end: datetime
    ) -> tuple[list[MetricRow], datetime | None]:
        """Aggregate this channel's post metrics over a window.

        One request covers the whole window, which is what makes a daily cached
        snapshot affordable against the 3,000/30-day budget.
        """
        data = self._gql(
            AGGREGATED_METRICS,
            {
                "input": {
                    "organizationId": self._org_id(),
                    "channelIds": [channel_id],
                    "startDateTime": start.isoformat(),
                    "endDateTime": end.isoformat(),
                }
            },
        )
        payload = data.get("aggregatedPostMetrics") or {}
        rows = [
            MetricRow(
                type=str(m.get("type", "")),
                name=str(m.get("name", "")),
                # Buffer defaults a metric a network did not report to 0, so a
                # missing value is genuinely zero rather than unknown.
                value=float(m.get("value") or 0),
                unit=str(m.get("unit") or "count"),
            )
            for m in (payload.get("metrics") or [])
            if m.get("type")
        ]
        self._log.info(
            "buffer_metrics_fetched",
            channel_id_suffix=channel_id[-4:], rows=len(rows),
        )
        return rows, _parse_dt(payload.get("metricsUpdatedAt"))

    def diagnose_posts(
        self, channel_id: str, limit: int = 20
    ) -> list[dict[str, Any]]:
        """Recent posts with the fields that explain a failure to publish.

        Not part of the ``Publisher`` contract: this exists for a human staring
        at a queue that did not drain, not for the pipeline.
        """
        data = self._gql(
            POSTS_DIAGNOSTIC,
            {
                "input": {
                    "organizationId": self._org_id(),
                    "filter": {
                        "channelIds": [channel_id],
                        "status": ["scheduled", "sending", "sent", "error"],
                    },
                },
                "first": limit,
            },
        )
        edges = ((data.get("posts") or {}).get("edges")) or []
        return [e["node"] for e in edges if e.get("node")]

    def trial_schema_problems(self) -> list[str]:
        """What Buffer's live schema lacks for a trial reel; empty when it has it all."""
        data = self._gql(TRIAL_SCHEMA, {})
        fields = {f["name"]: f["type"] for f in (data.get("input") or {}).get("inputFields") or []}
        values = {v["name"] for v in (data.get("strategy") or {}).get("enumValues") or []}
        output = {f["name"] for f in (data.get("output") or {}).get("fields") or []}
        problems: list[str] = []
        strategy = fields.get("trialReelGraduationStrategy")
        if strategy is None:
            problems.append("InstagramPostMetadataInput has no trialReelGraduationStrategy")
        elif strategy.get("name") != "InstagramTrialReelGraduationStrategy":
            problems.append(f"trialReelGraduationStrategy is now {strategy}")
        problems += [
            f"no graduation strategy {v!r}, only {sorted(values)}"
            for v in _TRIAL_STRATEGY.values() if v not in values
        ]
        problems += [
            f"InstagramPostMetadata has no {name}"
            for name in ("trialReelGraduationStrategy", "shouldShareToFeed", "type")
            if name not in output
        ]
        sent = {"type", "shouldShareToFeed", "trialReelGraduationStrategy"}
        problems += [
            f"InstagramPostMetadataInput now requires {name}"
            for name, kind in fields.items()
            if kind.get("kind") == "NON_NULL" and name not in sent
        ]
        return problems

    def fetch_post_metrics(
        self, channel_id: str, limit: int = 200
    ) -> list[PostMetrics]:
        """Per-post figures for everything this channel has published.

        Paginated because a channel accumulates posts indefinitely and the
        default page is small; capped by ``limit`` so a long-running campaign
        cannot spend the whole request allowance in one call.

        Only ``sent`` posts are asked for. A scheduled post has no metrics and
        would only dilute the join with rows that can never be attributed.
        """
        collected: list[PostMetrics] = []
        cursor: str | None = None

        while len(collected) < limit:
            data = self._gql(
                POST_METRICS,
                {
                    "input": {
                        "organizationId": self._org_id(),
                        "filter": {
                            "channelIds": [channel_id],
                            "status": ["sent"],
                        },
                    },
                    "first": min(100, limit - len(collected)),
                    "after": cursor,
                },
            )
            posts = data.get("posts") or {}
            for edge in posts.get("edges") or []:
                node = edge.get("node") or {}
                collected.append(
                    PostMetrics(
                        post_id=str(node.get("id") or ""),
                        service=str(node.get("channelService") or ""),
                        sent_at=_parse_dt(node.get("sentAt")),
                        metrics=tuple(
                            MetricRow(
                                type=str(m.get("type") or ""),
                                name=str(m.get("name") or ""),
                                value=float(m.get("value") or 0.0),
                                unit=str(m.get("unit") or "count"),
                            )
                            for m in (node.get("metrics") or [])
                        ),
                    )
                )
            page = posts.get("pageInfo") or {}
            if not page.get("hasNextPage"):
                break
            cursor = page.get("endCursor")
            if not cursor:
                break

        self._log.info(
            "buffer_post_metrics_fetched",
            channel_id=channel_id, posts=len(collected),
            requests=self.request_count,
        )
        return collected

    def delete_post(self, post_id: str) -> None:
        """Remove a still-queued post.

        SPEC §4.2 assumed no delete existed; the live schema does expose
        ``deletePost`` (README §0). It only helps while the post is queued —
        once Instagram has published, deletion in Buffer changes nothing.
        """
        data = self._gql(DELETE_POST, {"input": {"id": post_id}})
        payload = data.get("deletePost") or {}
        if payload.get("__typename") != "DeletePostSuccess":
            raise PublishError(
                f"Buffer deletePost failed: {payload.get('message', payload)}"
            )
        self._log.info("buffer_post_deleted", post_id=post_id)


def _metadata_for(request: PublishRequest) -> dict[str, Any] | None:
    """Build the channel-specific metadata block, keyed on the *service*.

    Keyed on service rather than post type: an earlier version branched on
    ``post_type`` alone, which meant a YouTube channel posting ``short`` fell
    through to no metadata at all — and YouTube rejects a post with no title.

    The field names match ``PostInputMetaData`` in Buffer's schema, and the
    NON_NULL members of each input are always sent; omitting one makes Buffer
    reject the whole mutation rather than defaulting it.
    """
    if request.service is Service.INSTAGRAM:
        instagram: dict[str, Any] = {
            "type": request.post_type.value,
            "shouldShareToFeed": request.share_to_feed,
        }
        if request.trial:
            if request.post_type is not PostType.REEL:
                raise InvalidPostError("only an Instagram Reel can be a trial")
            strategy = _TRIAL_STRATEGY.get(request.trial_graduation or "MANUAL")
            if strategy is None:
                raise InvalidPostError(
                    f"unknown trial graduation {request.trial_graduation!r}"
                )
            instagram["trialReelGraduationStrategy"] = strategy
            # NON_NULL, so it cannot be left out as our direct publisher does
            # (Instagram refuses share_to_feed on a trial). A trial is in
            # nobody's feed, so false is the only true answer.
            instagram["shouldShareToFeed"] = False
        # Only sent when there is one: an empty firstComment posts an empty
        # comment rather than none.
        if request.first_comment:
            instagram["firstComment"] = request.first_comment
        return {"instagram": instagram}
    if request.service is Service.YOUTUBE:
        # YouTube is the one platform with a separate title, capped at 100
        # characters. PublishRequest has already refused an over-long or missing
        # one, so reaching here without a title is a programming error.
        if not request.title:
            raise InvalidPostError(
                "YouTube requires a title and none was supplied"
            )
        return {
            "youtube": {
                "title": request.title,
                # Both are required by the API. 22 = People & Blogs, the safest
                # default; made-for-kids must be declared explicitly.
                "categoryId": "22",
                "madeForKids": False,
                "notifySubscribers": request.notify_subscribers,
            }
        }
    # TikTok: its metadata input exists but has no required members for a plain
    # video post — the description rides in `text`, as it does for Instagram.
    return None


def _parse_dt(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


AGGREGATED_METRICS = """
query UgcFactoryMetrics($input: AggregatedPostMetricsInput!) {
  aggregatedPostMetrics(input: $input) {
    metricsUpdatedAt
    metrics { type name value unit }
  }
}
"""
