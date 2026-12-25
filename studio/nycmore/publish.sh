#!/usr/bin/env bash
# Joins the drawn frames (or keeps the stills) and puts the result on branch nycmore-out.
set -eu
bash scripts/apt_install.sh ffmpeg libsndfile1; pip install -q numpy "opencv-python-headless>=4.8" scipy soundfile pillow pyyaml
mkdir -p out
if [ "$WHAT" = film ]; then
  song=$(python3 -c "import sys; sys.path.insert(0, 'studio'); import nycmore_video as V; print(V.FILMS['$FILM'])")
  CQ_KNOBS="{\"film\":\"$FILM\"}" python3 studio/nycmore_video.py "studio/songs/$song" 1 "out/$FILM.mp4" --join frames
else
  mkdir -p "out/stills/$FILM"
  python3 -c "
import cv2, glob, os
for f in glob.glob('frames/*.png'): cv2.imwrite('out/stills/$FILM/' + os.path.basename(f)[:-4] + '.jpg', cv2.imread(f), [cv2.IMWRITE_JPEG_QUALITY, 90])"
fi
url="https://x-access-token:$T@github.com/$GITHUB_REPOSITORY"; git config --global user.name cq-bot; git config --global user.email "41898282+github-actions[bot]@users.noreply.github.com"
for i in 1 2 3 4 5; do
  rm -rf o; git clone -q --depth 1 --branch nycmore-out "$url" o 2>/dev/null || { git init -q -b nycmore-out o; git -C o remote add origin "$url"; }
  cp -r out/. o/; git -C o add -A; git -C o commit -qm "nycmore $WHAT $FILM" || exit 0
  git -C o push -q origin nycmore-out && exit 0
  sleep $((i * 5))
done
exit 1
