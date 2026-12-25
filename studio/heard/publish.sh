#!/usr/bin/env bash
# Puts what a heard-try run drew on branch heard-out: stills as jpg, a film as one mp4 without sound (heard_video.py adds words and sound).
set -eu
mkdir -p out/stills; bash scripts/apt_install.sh ffmpeg
if [ "$WHAT" = film ]; then ffmpeg -v error -y -framerate 30 -i frames/%05d.png -vf "scale=1080:1920:flags=lanczos" -c:v libx264 -preset slow -crf 12 -pix_fmt yuv420p "out/$FILM-raw.mp4"
elif [ "$WHAT" = stills ]; then for f in frames/*.png; do ffmpeg -v error -y -i "$f" -q:v 2 "out/stills/$FILM-$(basename "$f" .png).jpg"; done; fi
url="https://x-access-token:$T@github.com/$GITHUB_REPOSITORY"; git config --global user.name cq-bot; git config --global user.email "41898282+github-actions[bot]@users.noreply.github.com"
for i in 1 2 3 4 5; do
  rm -rf o; git clone -q --depth 1 --branch heard-out "$url" o 2>/dev/null || { git init -q -b heard-out o; git -C o remote add origin "$url"; }
  cp -r out/. o/; git -C o add -A; git -C o commit -qm "heard $FILM $WHAT" || exit 0
  git -C o push -q origin heard-out && exit 0
  sleep $((i * 5))
done; exit 1
