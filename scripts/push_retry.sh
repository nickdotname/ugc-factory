#!/usr/bin/env bash
# Push the current branch, rebasing on every rejection, and FAIL if it never lands.
#
# The parallel matrix jobs (render, metrics, analytics, queue) all commit to main at
# once. The old inline loop (`for i in 1 2 3 4; do git push && break; git pull
# --rebase; done`) rebased after the 4th rejection and then stopped without pushing,
# and the step still exited 0: on 2026-11-28 four campaigns' renders (ascii_art,
# cq_producer, rocket_league, tiny_code) were made and uploaded but their queue.json
# never reached main, so topup found nothing and those accounts had no posts booked.
#
# Only the branch being pushed is fetched, and no tags (2026-12-22). The jobs check out with
# fetch-depth 1, where a bare `git pull` follows the default refspec: every one of the ~500
# branches with its history, and ~1,000 release tags. One rejected push cost a render or metrics
# job 2 to 12 minutes, metrics (one campaign after another) ran up to 4 hours, longer than the 3
# hours between its starts, and the next run then conflicted with it. Same trap as src/vcs.py.
#
# usage: scripts/push_retry.sh [attempts]   (default 12)
set -u
attempts="${1:-12}"
branch="$(git rev-parse --abbrev-ref HEAD)"
[ "$branch" != HEAD ] || { echo "::error::push_retry.sh: not on a branch"; exit 1; }
for i in $(seq 1 "$attempts"); do
  if git push origin "HEAD:refs/heads/$branch"; then
    exit 0
  fi
  echo "push rejected, rebasing (attempt $i of $attempts)"
  # spread the retries so the jobs stop colliding on the same second
  sleep "${PUSH_RETRY_SLEEP:-$(( (RANDOM % 8) + i ))}"
  if ! timeout -k 5 120 git fetch -q --no-tags origin "+refs/heads/$branch:refs/remotes/origin/$branch"; then
    echo "fetch failed or hung; trying again"
    continue
  fi
  if ! git rebase --autostash "refs/remotes/origin/$branch"; then
    git rebase --abort 2>/dev/null
    echo "::error::rebase failed; commit not pushed"
    exit 1
  fi
done
echo "::error::push still rejected after $attempts attempts; commit not pushed"
exit 1
