"""Media hosting on GitHub Releases (SPEC §5).

Responsibility: fetch a campaign's source assets, publish rendered MP4s at a
public URL Buffer can fetch, and delete Releases past their retention window.

Why GitHub Releases: Buffer's media upload is URL-only (verified — see README
§0, ``VideoAssetInput.url`` is a non-null String), so the rendered file must be
reachable unauthenticated at publish time. A public repo's Release assets are,
which avoids standing up Cloudflare R2 — no extra account, no card, no domain.

The URL must stay live until Buffer actually publishes, which is why the cleanup
window (14 days) is comfortably longer than the deepest possible queue.

This module and ``publishers/`` are the only places in ``src/`` that make HTTP
calls (SPEC §2.2).
"""

from __future__ import annotations

import mimetypes
import os
import random
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Iterator

import requests

from src.errors import AuthError, MediaStoreError
from src.logging import StructuredLogger
from src.ports import Clock

GITHUB_API = "https://api.github.com"
GITHUB_UPLOADS = "https://uploads.github.com"

#: GitHub's per-file cap on Release assets (SPEC §3).
MAX_ASSET_BYTES = 2 * 1024 * 1024 * 1024

#: How long a job may sleep for GitHub's hourly allowance to come back, in
#: seconds (0: fail at once). render.yml sets it: its jobs have the time, and a
#: render that gives up leaves a page with nothing booked (2026-12-22: 19 pages
#: in one run). A publish run must never sleep, so the default stays 0.
RATE_WAIT_ENV = "UGC_RATE_WAIT_SEC"

REQUEST_TIMEOUT_SEC = 60
UPLOAD_TIMEOUT_SEC = 600


@dataclass(frozen=True)
class RemoteAsset:
    """One file published to the media store."""

    name: str
    url: str
    size_bytes: int


class MediaStore(ABC):
    """Somewhere to put rendered videos and get back a public URL.

    The seam that lets GitHub Releases be swapped for R2/S3 without touching
    render, queue or publish (SPEC §2.2).
    """

    @abstractmethod
    def download_assets(self, tag: str, dest_dir: Path) -> list[Path]:
        """Fetch every asset from a named collection into ``dest_dir``."""

    @abstractmethod
    def list_assets(self, tag: str) -> list[str]:
        """Names already in a collection, without downloading them.

        Ingest needs this to continue a numbering sequence rather than
        clobbering an existing ``hook_03.mp4``; downloading a whole library to
        answer that would be absurd.
        """

    @abstractmethod
    def publish(self, tag: str, files: list[Path]) -> list[RemoteAsset]:
        """Upload files and return their public URLs."""

    @abstractmethod
    def delete_assets(self, tag: str, names: list[str]) -> list[str]:
        """Remove named files from a collection. Returns what was actually gone.

        Distinct from ``cleanup``, which drops whole expired Releases: this is
        an operator retiring one clip from a library that stays.
        """

    @abstractmethod
    def cleanup(self, prefix: str, older_than_days: int) -> list[str]:
        """Delete collections older than the retention window. Returns names."""


class GitHubReleasesStore(MediaStore):
    """MediaStore backed by GitHub Releases on a public repo."""

    def __init__(
        self,
        repo: str,
        token: str,
        log: StructuredLogger,
        clock: Clock,
        *,
        session: requests.Session | None = None,
        sleep: Callable[[float], None] = time.sleep,
        rate_wait_sec: float | None = None,
    ) -> None:
        if "/" not in repo:
            raise MediaStoreError(f"repo must be 'owner/name', got {repo!r}")
        self._repo = repo
        self._token = token
        self._log = log
        self._clock = clock
        self._session = session or requests.Session()
        # Injected so tests exercise the retry path without actually waiting;
        # backoff delay is behaviour, not something to skip in tests.
        self._sleep = sleep
        self._rate_wait_sec = (
            float(os.environ.get(RATE_WAIT_ENV) or 0)
            if rate_wait_sec is None else rate_wait_sec
        )

    # ------------------------------------------------------------------ http

    def _headers(self, **extra: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/vnd.github+json",
            # Pinning the API version stops a future GitHub default from
            # silently changing response shapes under a long-running cron.
            "X-GitHub-Api-Version": "2022-11-28",
            **extra,
        }

    def _request(
        self,
        method: str,
        url: str,
        *,
        timeout: int = REQUEST_TIMEOUT_SEC,
        attempts: int = 3,
        **kwargs: Any,
    ) -> requests.Response:
        """Issue a request, retrying only what is worth retrying (SPEC §12)."""
        last: Exception | None = None
        # Taken out once, before the loop: popped inside it, a second try went
        # out without its Accept / Content-Type and got JSON for a video.
        headers = self._headers(**kwargs.pop("headers", {}))
        body = kwargs.get("data")
        waits_left = 2
        attempt = 0
        while attempt < attempts:
            attempt += 1
            if attempt > 1 or waits_left < 2:
                # The try before read the file to its end; send it from the start.
                if body is not None and hasattr(body, "seek"):
                    body.seek(0)
            try:
                response = self._session.request(
                    method, url, headers=headers, timeout=timeout, **kwargs
                )
            except requests.RequestException as exc:
                last = exc
                self._log.warning(
                    "github_request_error", url=url, attempt=attempt, error=str(exc)
                )
                if attempt == attempts:
                    raise MediaStoreError(f"{method} {url} failed: {exc}") from exc
                self._sleep(2 ** attempt)
                continue

            if response.status_code in (401, 403):
                # 403 is also GitHub's rate-limit status; distinguish by header
                # rather than by message text (SPEC §2.2).
                if response.headers.get("X-RateLimit-Remaining") == "0":
                    reset = response.headers.get("X-RateLimit-Reset", "?")
                    if waits_left and self._wait_for_reset(reset):
                        waits_left -= 1
                        attempt -= 1   # not this request's fault
                        continue
                    raise MediaStoreError(
                        f"GitHub rate limit exhausted, resets at {reset}"
                    )
                raise AuthError(
                    f"GitHub rejected credentials for {method} {url} "
                    f"({response.status_code}) — check GITHUB_TOKEN scope"
                )
            if response.status_code >= 500:
                last = MediaStoreError(f"GitHub {response.status_code} on {url}")
                if attempt == attempts:
                    raise last
                self._sleep(2 ** attempt)
                continue
            return response

        raise MediaStoreError(f"{method} {url} exhausted retries: {last}")

    def _wait_for_reset(self, reset: str) -> bool:
        """Sleep until the hourly allowance is back; False if that is too far off."""
        if self._rate_wait_sec <= 0 or not reset.isdigit():
            return False
        # Jobs that ran dry together must not all come back on the same second.
        seconds = max(0.0, int(reset) - self._clock.now().timestamp()) + 5 + random.random() * 40
        if seconds > self._rate_wait_sec:
            return False
        self._log.warning("github_rate_wait", seconds=round(seconds), reset=reset)
        self._sleep(seconds)
        return True

    # -------------------------------------------------------------- releases

    def _get_release(self, tag: str) -> dict[str, Any] | None:
        response = self._request(
            "GET", f"{GITHUB_API}/repos/{self._repo}/releases/tags/{tag}"
        )
        if response.status_code == 404:
            return None
        if not response.ok:
            raise MediaStoreError(
                f"could not read release {tag}: {response.status_code} {response.text[:300]}"
            )
        data: dict[str, Any] = response.json()
        return data

    def _ensure_release(self, tag: str) -> dict[str, Any]:
        existing = self._get_release(tag)
        if existing is not None:
            return existing
        response = self._request(
            "POST",
            f"{GITHUB_API}/repos/{self._repo}/releases",
            json={
                "tag_name": tag,
                "name": tag,
                "body": f"Rendered videos for {tag}. Managed by ugc-factory; "
                        f"deleted automatically by the cleanup job.",
                # Not a draft: draft releases have no public asset URLs, so
                # Buffer could not fetch the video.
                "draft": False,
                "prerelease": True,
            },
        )
        if not response.ok:
            raise MediaStoreError(
                f"could not create release {tag}: "
                f"{response.status_code} {response.text[:300]}"
            )
        created: dict[str, Any] = response.json()
        self._log.info("release_created", tag=tag, id=created.get("id"))
        return created

    # -------------------------------------------------------------- download

    def download_assets(self, tag: str, dest_dir: Path) -> list[Path]:
        release = self._get_release(tag)
        if release is None:
            raise MediaStoreError(
                f"assets release {tag!r} not found in {self._repo} — "
                f"create it and upload hooks/, bodies/ and music/ first"
            )
        dest_dir.mkdir(parents=True, exist_ok=True)

        downloaded: list[Path] = []
        for asset in release.get("assets") or []:
            name = str(asset["name"])
            dest = dest_dir / name
            # Assets are immutable once uploaded, so a size match is a safe
            # cache hit and saves re-downloading a library every render.
            if dest.is_file() and dest.stat().st_size == int(asset["size"]):
                downloaded.append(dest)
                continue
            if not self._download_public(asset, dest):
                self._download_one(int(asset["id"]), dest)
            downloaded.append(dest)

        self._log.info("assets_downloaded", tag=tag, count=len(downloaded))
        return downloaded

    def list_assets(self, tag: str) -> list[str]:
        release = self._get_release(tag)
        if release is None:
            return []
        return [str(a["name"]) for a in (release.get("assets") or [])]

    def _download_public(self, asset: dict[str, Any], dest: Path) -> bool:
        """Fetch a clip from its public link, which costs no API request.

        Every clip of every library used to be an API call: about 2,900 a
        render run, against an hourly allowance the whole repo shares. The
        second render inside an hour then failed on 19 of 28 pages
        (2026-12-22). False (a private repo, a hiccup, a short file) sends the
        caller to the API instead. No token goes along: the link redirects to
        another host.
        """
        url = str(asset.get("browser_download_url") or "")
        if not url:
            return False
        temp = dest.with_suffix(dest.suffix + ".part")
        try:
            response = self._session.request(
                "GET", url, stream=True, timeout=UPLOAD_TIMEOUT_SEC
            )
            if response.ok:
                with temp.open("wb") as handle:
                    for chunk in response.iter_content(chunk_size=1024 * 1024):
                        handle.write(chunk)
                if temp.stat().st_size == int(asset["size"]):
                    temp.replace(dest)
                    return True
            why = f"HTTP {response.status_code}, {temp.stat().st_size if temp.exists() else 0} bytes"
        except requests.RequestException as exc:
            why = str(exc)
        temp.unlink(missing_ok=True)
        self._log.warning("asset_public_download_failed", name=dest.name, why=why[:200])
        return False

    def _download_one(self, asset_id: int, dest: Path) -> None:
        response = self._request(
            "GET",
            f"{GITHUB_API}/repos/{self._repo}/releases/assets/{asset_id}",
            headers={"Accept": "application/octet-stream"},
            stream=True,
            timeout=UPLOAD_TIMEOUT_SEC,
        )
        if not response.ok:
            raise MediaStoreError(
                f"download of asset {asset_id} failed: {response.status_code}"
            )
        # Write to a temp path and rename, so an interrupted download cannot
        # leave a truncated file that the size-based cache check then accepts.
        temp = dest.with_suffix(dest.suffix + ".part")
        with temp.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                handle.write(chunk)
        temp.replace(dest)

    # ---------------------------------------------------------------- upload

    def publish(self, tag: str, files: list[Path]) -> list[RemoteAsset]:
        release = self._ensure_release(tag)
        upload_url = str(release["upload_url"]).split("{", 1)[0]
        existing = {str(a["name"]): a for a in (release.get("assets") or [])}

        published: list[RemoteAsset] = []
        for path in files:
            if not path.is_file():
                raise MediaStoreError(f"cannot publish missing file: {path}")
            size = path.stat().st_size
            if size == 0:
                raise MediaStoreError(f"refusing to publish empty file: {path}")
            if size > MAX_ASSET_BYTES:
                raise MediaStoreError(
                    f"{path.name} is {size} bytes, over GitHub's 2 GB asset cap"
                )

            if path.name in existing:
                # Re-uploading the same name silently 422s; deleting first makes
                # a re-run of a partially failed render idempotent.
                self._delete_asset(int(existing[path.name]["id"]))

            content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            with path.open("rb") as handle:
                response = self._request(
                    "POST",
                    f"{upload_url}?name={path.name}",
                    headers={"Content-Type": content_type},
                    data=handle,
                    timeout=UPLOAD_TIMEOUT_SEC,
                )
            if not response.ok:
                raise MediaStoreError(
                    f"upload of {path.name} failed: "
                    f"{response.status_code} {response.text[:300]}"
                )
            asset = response.json()
            published.append(
                RemoteAsset(
                    name=path.name,
                    url=str(asset["browser_download_url"]),
                    size_bytes=size,
                )
            )
            self._log.info("asset_uploaded", tag=tag, name=path.name, size_bytes=size)

        return published

    def _delete_asset(self, asset_id: int) -> None:
        self._request(
            "DELETE", f"{GITHUB_API}/repos/{self._repo}/releases/assets/{asset_id}"
        )

    def delete_assets(self, tag: str, names: list[str]) -> list[str]:
        """Delete named assets from one Release, ignoring ones already gone.

        A name that is not there is not an error: the caller's intent is "this
        should not exist", and it does not.
        """
        release = self._get_release(tag)
        if release is None:
            return []
        wanted = set(names)
        deleted: list[str] = []
        for asset in release.get("assets") or []:
            name = str(asset["name"])
            if name not in wanted:
                continue
            self._delete_asset(int(asset["id"]))
            deleted.append(name)
            self._log.info("asset_deleted", tag=tag, name=name)
        return deleted

    # --------------------------------------------------------------- cleanup

    def cleanup(self, prefix: str, older_than_days: int) -> list[str]:
        """Delete Releases whose tag starts with ``prefix`` and are past retention.

        The window must stay comfortably longer than the deepest queue: deleting
        a Release whose video Buffer has not published yet breaks that post.
        """
        cutoff = self._clock.now() - timedelta(days=older_than_days)
        deleted: list[str] = []
        for release in self._iter_releases():
            tag = str(release.get("tag_name") or "")
            if not tag.startswith(prefix):
                continue
            created_raw = str(release.get("created_at") or "")
            try:
                created = datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
            except ValueError:
                self._log.warning("release_unparseable_date", tag=tag, raw=created_raw)
                continue
            if created >= cutoff:
                continue

            response = self._request(
                "DELETE",
                f"{GITHUB_API}/repos/{self._repo}/releases/{release['id']}",
            )
            if not response.ok:
                self._log.warning(
                    "release_delete_failed", tag=tag, status=response.status_code
                )
                continue
            deleted.append(tag)
            self._log.info("release_deleted", tag=tag, created_at=created_raw)
        return deleted

    def _iter_releases(self) -> Iterator[dict[str, Any]]:
        page = 1
        while True:
            response = self._request(
                "GET",
                f"{GITHUB_API}/repos/{self._repo}/releases",
                params={"per_page": 100, "page": page},
            )
            if not response.ok:
                raise MediaStoreError(
                    f"could not list releases: {response.status_code}"
                )
            batch: list[dict[str, Any]] = response.json()
            if not batch:
                return
            yield from batch
            if len(batch) < 100:
                return
            page += 1


@dataclass(frozen=True)
class LocalLibrary:
    """Source clips on disk, grouped by the folder they came from.

    SPEC §7: hooks/, bodies/ and music/ are populated by dropping files in — no
    registration step, no config edit. Grouping is therefore by filename prefix,
    since GitHub Release assets are a flat namespace with no directories.
    """

    hooks: tuple[Path, ...]
    bodies: tuple[Path, ...]
    music: tuple[Path, ...]

    VIDEO_SUFFIXES = (".mp4", ".mov", ".m4v", ".webm")
    AUDIO_SUFFIXES = (".mp3", ".m4a", ".wav")

    @classmethod
    def from_directory(cls, root: Path) -> "LocalLibrary":
        """Group a flat directory of downloaded assets by ``<kind>_`` prefix."""
        def pick(prefix: str, suffixes: tuple[str, ...]) -> tuple[Path, ...]:
            return tuple(
                sorted(
                    p for p in root.iterdir()
                    if p.is_file()
                    and p.name.lower().startswith(prefix)
                    and p.suffix.lower() in suffixes
                )
            )

        return cls(
            hooks=pick("hook", cls.VIDEO_SUFFIXES),
            bodies=pick("body", cls.VIDEO_SUFFIXES),
            music=pick("music", cls.AUDIO_SUFFIXES),
        )

    def with_videos_from(self, pool: "LocalLibrary") -> "LocalLibrary":
        """This library's music over another library's videos."""
        return LocalLibrary(hooks=pool.hooks, bodies=pool.bodies, music=self.music)

    def by_name(self) -> dict[str, Path]:
        """Filename -> path, for resolving a Selection back to real files."""
        return {p.name: p for p in (*self.hooks, *self.bodies, *self.music)}


#: Directory name for the campaign-wide video pool under a work directory.
#: Creative names must start with a letter, so this can never be one.
SHARED_POOL_DIR = "_shared"


def fetch_library(
    store: "MediaStore",
    root: Path,
    name: str,
    tag: str,
    video_tag: str,
) -> LocalLibrary:
    """Download one creative's clips into ``root`` and group them.

    ``tag`` holds the creative's own files; ``video_tag`` is where its videos
    come from. They differ for a creative that shares the campaign's video
    pool, in which case only the music is taken from its own Release — and a
    missing own Release just means no track has been added yet.
    """
    own_dir = root / name
    if tag == video_tag:
        store.download_assets(tag, own_dir)
        # A store with nothing to download may not create the directory.
        own_dir.mkdir(parents=True, exist_ok=True)
        return LocalLibrary.from_directory(own_dir)

    own_dir.mkdir(parents=True, exist_ok=True)
    if store.list_assets(tag):
        store.download_assets(tag, own_dir)
    shared_dir = root / SHARED_POOL_DIR
    store.download_assets(video_tag, shared_dir)
    shared_dir.mkdir(parents=True, exist_ok=True)
    return LocalLibrary.from_directory(own_dir).with_videos_from(
        LocalLibrary.from_directory(shared_dir)
    )


def check_music_licenses(
    music: tuple[Path, ...], licenses_file: Path, log: StructuredLogger
) -> list[str]:
    """Return music filenames with no entry in LICENSES.md (SPEC §4.4, §7).

    A warning rather than a hard failure: a missing licence line is a
    bookkeeping problem, and blocking the whole night's render over one would be
    worse than posting. The names are returned so the digest can carry them.
    """
    if not music:
        return []
    if not licenses_file.is_file():
        names = [p.name for p in music]
        log.warning("music_licenses_file_missing", path=str(licenses_file), tracks=names)
        return names

    text = licenses_file.read_text(encoding="utf-8", errors="replace")
    missing = [p.name for p in music if p.name not in text]
    if missing:
        log.warning("music_licenses_missing", tracks=missing, path=str(licenses_file))
    return missing


def github_token_from_env(env: dict[str, str] | None = None) -> str:
    """Read the token Actions injects, failing loud if it is absent."""
    source = env if env is not None else dict(os.environ)
    token = source.get("GITHUB_TOKEN") or source.get("GH_TOKEN") or ""
    if not token:
        raise AuthError(
            "GITHUB_TOKEN is not set — the media store cannot read or write "
            "Releases without it"
        )
    return token


#: Seconds to wait before asking again when the media site answers 5xx / 429
#: or cannot be reached. A lone 502 from the site (retro_arcade's 04:00 topup,
#: 2026-11-24) used to fail that campaign's whole topup; the same video posted
#: fine later that day.
READABLE_RETRY_WAITS: tuple[float, ...] = (4.0, 12.0)


def assert_publicly_readable(
    url: str,
    *,
    get: Callable[..., requests.Response] = requests.get,
    sleep: Callable[[float], None] = time.sleep,
    waits: tuple[float, ...] | None = None,
) -> None:
    """Fail unless ``url`` can be fetched by someone who is not signed in.

    Buffer answers an unreadable link with "Video could not be read from its
    URL" and that rejection is final, so pushing blind turns one broken
    address into a queue full of permanently failed posts. Asking for the
    first byte first costs nothing and leaves every item untouched.

    A server-side hiccup (5xx, 429, a dropped connection) is asked again after
    a short wait; 401/403/404 are final at once.
    """
    waits = READABLE_RETRY_WAITS if waits is None else waits
    for attempt in range(len(waits) + 1):
        try:
            response = get(
                url, headers={"Range": "bytes=0-0"}, stream=True, timeout=30,
                allow_redirects=True,
            )
            status = response.status_code
            response.close()
        except requests.RequestException as exc:
            if attempt < len(waits):
                sleep(waits[attempt])
                continue
            raise MediaStoreError(
                f"the rendered video at {url} could not be reached: {exc}. "
                f"Nothing was sent to Buffer."
            ) from exc
        if (status >= 500 or status == 429) and attempt < len(waits):
            sleep(waits[attempt])
            continue
        break
    if status not in (200, 206):
        raise MediaStoreError(
            f"the rendered video at {url} is not publicly readable (HTTP "
            f"{status}), so Buffer could not fetch it. Nothing was sent. Check "
            f"that site.yaml's media_base_url is right and the site is up."
        )
