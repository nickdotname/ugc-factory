#!/bin/bash
# out/ -> the branch hdt-out (nothing is posted). $1: a folder there.
url="https://x-access-token:$T@github.com/$GITHUB_REPOSITORY"; git config --global user.name cq-bot; git config --global user.email "41898282+github-actions[bot]@users.noreply.github.com"
for i in 1 2 3 4 5 6 7 8; do
  rm -rf o; git clone -q --depth 1 --branch hdt-out "$url" o 2>/dev/null || { git init -q -b hdt-out o; git -C o remote add origin "$url"; }
  mkdir -p "o/$1"; cp -r out/. "o/$1/"; git -C o add -A; git -C o commit -qm "hdt $1" || exit 0
  git -C o push -q origin hdt-out && exit 0
  sleep $((RANDOM % 12 + 3))
done; exit 1
