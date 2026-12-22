"""scripts/push_retry.sh: lands a commit when another job pushed first, and fetches only its own branch.

2026-12-22: its bare `git pull --rebase`, on the jobs' depth-1 checkouts, fetched every branch and every release tag;
the commit step of a render job took 2 to 12 minutes.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "push_retry.sh"
WORKFLOWS = ROOT / ".github" / "workflows"


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.test", *args],
        cwd=cwd, check=True, capture_output=True, text=True,
    ).stdout


def commit(clone: Path, name: str, text: str) -> None:
    (clone / name).write_text(text)
    git(clone, "add", "."); git(clone, "commit", "-q", "-m", name)


def setup(tmp_path: Path) -> tuple[Path, Path]:
    """A remote with main, a side branch and a tag; `a` is another job, `b` a depth-1 checkout like the runner's."""
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    a = tmp_path / "a"
    subprocess.run(["git", "clone", "-q", str(remote), str(a)], check=True, capture_output=True)
    git(a, "checkout", "-q", "-B", "main")
    commit(a, "one", "1\n"); git(a, "push", "-q", "-u", "origin", "main")
    b = tmp_path / "b"
    subprocess.run(["git", "clone", "-q", "--depth", "1", "--no-single-branch", f"file://{remote}", str(b)], check=True, capture_output=True)
    git(b, "config", "user.name", "t"); git(b, "config", "user.email", "t@example.test")
    git(a, "checkout", "-q", "-b", "someones-pr"); commit(a, "pr", "x\n"); git(a, "push", "-q", "origin", "someones-pr")
    git(a, "checkout", "-q", "main"); commit(a, "two", "2\n"); git(a, "tag", "render-x"); git(a, "push", "-q", "origin", "main", "render-x")
    return a, b


def run(cwd: Path, attempts: str = "4") -> subprocess.CompletedProcess[str]:
    return subprocess.run(["bash", str(SCRIPT), attempts], cwd=cwd, capture_output=True, text=True,
                          env={**os.environ, "PUSH_RETRY_SLEEP": "0"}, timeout=60)


def test_a_rejected_push_is_rebased_and_lands(tmp_path):
    a, b = setup(tmp_path)
    commit(b, "mine", "m\n")
    r = run(b)
    assert r.returncode == 0, r.stdout + r.stderr
    git(a, "pull", "-q", "origin", "main")
    assert (a / "mine").exists() and (a / "two").exists()


def test_only_the_branch_is_fetched(tmp_path):
    _, b = setup(tmp_path)
    commit(b, "mine", "m\n")
    assert run(b).returncode == 0
    assert "someones-pr" not in git(b, "branch", "-r")
    assert git(b, "tag").strip() == ""


def test_an_uncommitted_file_does_not_stop_it(tmp_path):
    _, b = setup(tmp_path)
    commit(b, "mine", "m\n"); (b / "one").write_text("half done\n")
    assert run(b).returncode == 0
    assert (b / "one").read_text() == "half done\n"


def test_a_real_conflict_fails_and_overwrites_nothing(tmp_path):
    a, b = setup(tmp_path)
    commit(b, "two", "mine\n")
    r = run(b)
    assert r.returncode == 1 and "::error::" in r.stdout
    assert git(a, "show", "origin/main:two") == "2\n"


@pytest.mark.parametrize("path", sorted(WORKFLOWS.glob("*.yml")), ids=lambda p: p.stem)
def test_no_workflow_pulls_every_branch(path):
    """`git pull` / `git fetch` in a job names its remote and branch."""
    for job in (yaml.safe_load(path.read_text()).get("jobs") or {}).values():
        for step in job.get("steps") or []:
            for line in str(step.get("run") or "").splitlines():
                code = line.split("#", 1)[0]
                if "git pull" in code or "git fetch" in code:
                    assert "origin" in code, f"{path.name}: {line.strip()}"


@pytest.mark.parametrize("name", ["render", "topup", "metrics", "analytics", "queue"])
def test_jobs_that_wait_their_turn_read_the_branch_tip(name):
    steps = yaml.safe_load((WORKFLOWS / f"{name}.yml").read_text())["jobs"][name]["steps"]
    checkout = next(s for s in steps if str(s.get("uses", "")).startswith("actions/checkout"))
    assert checkout["with"]["ref"] == "${{ github.ref_name }}"


def test_a_lost_booking_turns_the_job_red():
    """The three-try loop these steps had ended in `sleep`, so a commit that never landed left a green job: a fact reel or a
    file held in outbox/ would simply not be posted, and a reply would be written again."""
    for path in WORKFLOWS.glob("*.yml"):
        for job in (yaml.safe_load(path.read_text()).get("jobs") or {}).values():
            for step in job.get("steps") or []:
                run = str(step.get("run") or "")
                if "git add outbox" in run or "git add replies" in run:
                    assert "bash scripts/push_retry.sh" in run, f"{path.name}: {step.get('name')}"
