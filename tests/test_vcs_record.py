"""A result that has already happened must reach the branch.

On 2026-11-24 a publishing run sent two posts, could not push the file that
said so (another job had changed one of them first), and exited. The next run
read both as unsent and sent them again.
"""

from __future__ import annotations

import io
import json
import subprocess
from pathlib import Path

import pytest

from src.logging import StructuredLogger
from src.vcs import GitVcs, VcsError


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.test", *args],
        cwd=cwd, check=True, capture_output=True, text=True,
    ).stdout


def repos(tmp_path: Path) -> tuple[Path, Path]:
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    clones = []
    for name in ("a", "b"):
        clone = tmp_path / name
        subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True, capture_output=True)
        clones.append(clone)
    a, b = clones
    (a / "outbox").mkdir()
    (a / "outbox" / "one.json").write_text(json.dumps({"id": "one", "status": "queued"}, indent=2) + "\n")
    (a / "outbox" / "two.json").write_text(json.dumps({"id": "two", "status": "queued"}, indent=2) + "\n")
    git(a, "checkout", "-q", "-B", "main")
    git(a, "add", "."); git(a, "commit", "-q", "-m", "held"); git(a, "push", "-q", "-u", "origin", "main")
    git(b, "pull", "-q", "origin", "main")
    return a, b


def vcs(root: Path) -> GitVcs:
    return GitVcs(root, StructuredLogger({}, io.StringIO()), sleep=lambda _s: None)


def write(root: Path, name: str, **fields) -> Path:
    path = root / "outbox" / f"{name}.json"
    path.write_text(json.dumps({"id": name, **fields}, indent=2) + "\n")
    return path


def test_sync_reads_what_the_run_before_left(tmp_path):
    a, b = repos(tmp_path)
    vcs(a).commit([write(a, "one", status="published", media_id="m1")], "publish one")
    assert json.loads((b / "outbox" / "one.json").read_text())["status"] == "queued"
    vcs(b).sync()
    assert json.loads((b / "outbox" / "one.json").read_text())["status"] == "published"


def test_a_claim_is_refused_when_someone_else_changed_the_post(tmp_path):
    a, b = repos(tmp_path)
    vcs(a).commit([write(a, "one", status="published", media_id="m1")], "publish one")
    with pytest.raises(VcsError):
        vcs(b).commit([write(b, "one", status="publishing", container_id="c2")], "publishing one")


def test_a_result_lands_even_when_the_same_file_changed_first(tmp_path):
    a, b = repos(tmp_path)
    vcs(a).commit([write(a, "one", status="published", media_id="m1")], "publish one")
    # b was checked out before that, sent both posts, and now has to say so.
    one = write(b, "one", status="published", media_id="m2")
    two = write(b, "two", status="published", media_id="m3")
    assert vcs(b).record([one, two], "publish 2") is True

    git(a, "pull", "-q", "--rebase")
    assert json.loads((a / "outbox" / "two.json").read_text()) == {"id": "two", "status": "published", "media_id": "m3"}
    assert json.loads((a / "outbox" / "one.json").read_text())["status"] == "published"
    assert git(b, "status", "--porcelain").strip() == ""


def test_a_hung_pull_is_retried_not_crashed(tmp_path, monkeypatch):
    a, b = repos(tmp_path)
    vcs(a).commit([write(a, "one", status="published", media_id="m1")], "publish one")
    real = subprocess.run
    hung = {"n": 0}

    def flaky(cmd, *args, **kwargs):
        if cmd[:2] in (["git", "pull"], ["git", "fetch"]) and hung["n"] < 2:
            hung["n"] += 1
            raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout"))
        return real(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", flaky)
    vcs(b).sync()
    assert hung["n"] == 2
    assert json.loads((b / "outbox" / "one.json").read_text())["status"] == "published"


def test_a_pull_that_never_answers_is_a_vcs_error(tmp_path, monkeypatch):
    a, b = repos(tmp_path)
    real = subprocess.run

    def hang(cmd, *args, **kwargs):
        if cmd[:2] in (["git", "pull"], ["git", "fetch"]):
            raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout"))
        return real(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", hang)
    with pytest.raises(VcsError, match="timed out 3x"):
        vcs(b).sync()


def test_a_hung_pull_while_pushing_is_retried_not_crashed(tmp_path, monkeypatch):
    # 2026-12-19: topup (museum_zoom) died on TimeoutExpired from the pull
    # inside _push_with_rebase after another campaign's commit landed first.
    a, b = repos(tmp_path)
    git(b, "pull", "-q")
    # The rebase rewrites b's commit, so b needs an identity (the workflows set one).
    git(b, "config", "user.name", "t")
    git(b, "config", "user.email", "t@example.test")
    vcs(a).commit([write(a, "one", status="published", media_id="m1")], "publish one")
    real = subprocess.run
    hung = {"n": 0}

    def flaky(cmd, *args, **kwargs):
        if cmd[:2] in (["git", "pull"], ["git", "fetch"]) and hung["n"] < 2:
            hung["n"] += 1
            raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout"))
        return real(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", flaky)
    assert vcs(b).commit([write(b, "two", status="published", media_id="m2")], "publish two")
    assert hung["n"] == 2
    git(a, "pull", "-q")
    assert json.loads((a / "outbox" / "two.json").read_text())["status"] == "published"


def test_a_retry_ignores_a_fetch_head_left_by_a_killed_pull(tmp_path, monkeypatch):
    # 2026-12-19: after a timed-out pull, its orphaned `git fetch` kept writing
    # FETCH_HEAD and the retry failed "Cannot rebase onto multiple branches".
    # The update must not read FETCH_HEAD at all: scribble on it after every
    # fetch, as the orphan did, and the sync still lands.
    a, b = repos(tmp_path)
    vcs(a).commit([write(a, "one", status="published", media_id="m1")], "publish one")
    sha = git(b, "rev-parse", "HEAD").strip()
    real = subprocess.run

    def orphan(cmd, *args, **kwargs):
        out = real(cmd, *args, **kwargs)
        if cmd[:2] == ["git", "fetch"]:
            (b / ".git" / "FETCH_HEAD").write_text(
                f"{sha}\t\tbranch 'main' of x\n{sha}\t\tbranch 'other' of x\n"
            )
        return out

    monkeypatch.setattr(subprocess, "run", orphan)
    vcs(b).sync()
    assert json.loads((b / "outbox" / "one.json").read_text())["status"] == "published"


def test_a_fetch_that_fails_is_retried(tmp_path, monkeypatch):
    a, b = repos(tmp_path)
    vcs(a).commit([write(a, "one", status="published", media_id="m1")], "publish one")
    real = subprocess.run
    n = {"n": 0}

    def locked(cmd, *args, **kwargs):
        if cmd[:2] == ["git", "fetch"] and n["n"] < 1:
            n["n"] += 1
            return subprocess.CompletedProcess(cmd, 1, "", "cannot lock ref 'refs/remotes/origin/main'")
        return real(cmd, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", locked)
    vcs(b).sync()
    assert json.loads((b / "outbox" / "one.json").read_text())["status"] == "published"


def test_sync_fetches_only_the_upstream_branch(tmp_path):
    # 2026-12-20: on a fetch-depth 1 checkout a bare `git fetch` pulled every
    # one of ~480 branches with full history and timed out in every publish run.
    a, b = repos(tmp_path)
    git(a, "checkout", "-q", "-b", "some-pr-branch")
    write(a, "pr", status="queued"); git(a, "add", "."); git(a, "commit", "-q", "-m", "pr")
    git(a, "push", "-q", "origin", "some-pr-branch")
    git(a, "checkout", "-q", "main")
    vcs(a).commit([write(a, "one", status="published", media_id="m1")], "publish one")
    vcs(b).sync()
    assert json.loads((b / "outbox" / "one.json").read_text())["status"] == "published"
    assert "some-pr-branch" not in git(b, "branch", "-r")
