"""Which jobs a run starts, and how they get their packages."""

from __future__ import annotations

import os
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

from scripts.campaigns import slugs

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"


def campaign(root: Path, slug: str, text: str) -> None:
    (root / "campaigns" / slug).mkdir(parents=True)
    (root / "campaigns" / slug / "config.yaml").write_text(text)


def test_one_campaign_starts_one_job_and_paused_ones_start_none(tmp_path):
    campaign(tmp_path, "b_live", "posting: {paused: false}\n")
    campaign(tmp_path, "a_live", "posting: {}\n")
    campaign(tmp_path, "resting", "posting: {paused: true}\n")
    campaign(tmp_path, "broken", "posting: [\n")                  # its own job says what is wrong
    campaign(tmp_path, "_template", "posting: {}\n")
    assert slugs(tmp_path) == ["a_live", "b_live", "broken", "resting"]
    assert slugs(tmp_path, live=True) == ["a_live", "b_live", "broken"]
    assert slugs(tmp_path, only="resting", live=True) == ["resting"]
    with pytest.raises(SystemExit):
        slugs(tmp_path, only="nope")


@pytest.mark.parametrize("name,live", [("render", True), ("topup", True), ("metrics", False)])
def test_the_matrix_is_only_what_was_asked_for(name, live):
    steps = yaml.safe_load((WORKFLOWS / f"{name}.yml").read_text())["jobs"]["discover"]["steps"]
    step = next(s for s in steps if s.get("id") == "list")
    assert step["env"]["ONLY"] == "${{ inputs.campaign }}"
    assert ("--live" in step["run"]) is live


@pytest.mark.parametrize("name", ["render", "studio", "preflight"])
def test_the_busy_jobs_keep_their_packages(name):
    assert "apt_install.sh" not in (WORKFLOWS / f"{name}.yml").read_text()
    assert "uses: ./.github/actions/apt" in (WORKFLOWS / f"{name}.yml").read_text()


@pytest.mark.parametrize("cache,mirrors", [("good", 0), ("broken", 1), ("empty", 1)])
def test_cached_packages_need_no_mirror(tmp_path, cache, mirrors):
    """With stand-ins for sudo, apt-get and dpkg: a good cache never asks a mirror, a bad one falls back to it."""
    bin_, debs = tmp_path / "bin", tmp_path / "debs"
    bin_.mkdir(); debs.mkdir()
    if cache != "empty":
        (debs / "ffmpeg.deb").write_text("x")
    log, done = tmp_path / "log", tmp_path / "done"
    tools = {
        "sudo": 'while [ "${1#*=}" != "$1" ]; do export "$1"; shift; done\n[ "$1" = rm ] && exit 0\nexec "$@"\n',
        "timeout": 'shift 3; exec "$@"\n',
        "apt-get": f'echo "$*" >> {log}\ncase "$*" in *install*) touch {done};; esac\n',
        "dpkg": f'[ "$1" = -i ] || exit 0\n[ {cache} = good ] && touch {done}\n',
        "dpkg-query": f'[ -f {done} ] && echo "install ok installed"\n',
    }
    for name, body in tools.items():
        f = bin_ / name; f.write_text("#!/usr/bin/env bash\n" + body); f.chmod(f.stat().st_mode | stat.S_IXUSR)
    r = subprocess.run(["bash", str(ROOT / "scripts/apt_install.sh"), "ffmpeg"], capture_output=True, text=True, timeout=30,
                       env={**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "APT_CACHE_DIR": str(debs)})
    assert r.returncode == 0, r.stdout + r.stderr
    assert (log.read_text() if log.exists() else "").count(" update ") == mirrors


@pytest.mark.parametrize("touched,online", [("*", {"a", "b", "c"}), ("b", {"b"}), ("", set())])
def test_preflight_checks_every_campaign_in_one_job(tmp_path, touched, online):
    job = yaml.safe_load((WORKFLOWS / "preflight.yml").read_text())["jobs"]["config"]
    assert "strategy" not in job
    (tmp_path / "python").write_text('#!/bin/sh\necho "$5 $6" >> "$LOG"\n[ "$5" != b ]\n'); (tmp_path / "python").chmod(0o755)
    run = next(s for s in job["steps"] if s.get("name") == "Preflight campaign")["run"]
    log = tmp_path / "log"
    r = subprocess.run(["bash", "-e", "-c", run], capture_output=True, text=True, cwd=tmp_path,
                       env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "LOG": str(log), "CAMPAIGNS": "a b c", "TOUCHED": touched})
    seen = [line.split() for line in log.read_text().splitlines()]
    assert [x[0] for x in seen] == ["a", "b", "c"]               # one that fails does not hide the ones after it
    assert {x[0] for x in seen if len(x) == 1} == online
    assert r.returncode == 1 and "preflight failed for: b" in r.stdout
