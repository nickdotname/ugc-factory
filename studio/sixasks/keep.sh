#!/usr/bin/env bash
# keep.sh FROM TO: a folder of results onto branch swarm-prompts-out.
set -u; U="https://x-access-token:$T@github.com/$GITHUB_REPOSITORY"; O="$RUNNER_TEMP/o"
git config --global user.name cq-bot; git config --global user.email "41898282+github-actions[bot]@users.noreply.github.com"
for i in 1 2 3 4 5 6; do
  rm -rf "$O"; git clone -q --depth 1 --branch swarm-prompts-out "$U" "$O" 2>/dev/null || { mkdir -p "$O"; git -C "$O" init -q -b swarm-prompts-out; git -C "$O" remote add origin "$U"; }
  mkdir -p "$O/$2" && cp -r "$1"/. "$O/$2/" && git -C "$O" add -A && { git -C "$O" diff --cached --quiet && [ -n "$(git -C "$O" rev-parse -q --verify HEAD)" ] && exit 0; git -C "$O" commit -qm "$2 [skip ci]"; } && git -C "$O" push -q origin swarm-prompts-out && exit 0
  sleep $((i * 4 + RANDOM % 5))
done; exit 1
