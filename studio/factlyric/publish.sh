#!/bin/bash
# puts out/ on the branch factlyric-out (used by .github/workflows/factlyric_try.yml); $T is the job's own token
set -e
url="https://x-access-token:$T@github.com/$GITHUB_REPOSITORY"; d="$RUNNER_TEMP/o"
git config --global user.name cq-bot; git config --global user.email "41898282+github-actions[bot]@users.noreply.github.com"
for i in 1 2 3 4 5; do
  rm -rf "$d"; git clone -q --depth 1 --branch factlyric-out "$url" "$d" 2>/dev/null || { git init -q -b factlyric-out "$d"; git -C "$d" remote add origin "$url"; }
  cp -r out/. "$d/"; git -C "$d" add -A; git -C "$d" commit -qm "factlyric samples" || exit 0
  git -C "$d" push -q origin factlyric-out && exit 0
  sleep $((i * 5))
done
exit 1
