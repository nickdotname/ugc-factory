bash scripts/apt_install.sh ffmpeg fonts-liberation libsndfile1; sudo apt-get install -y -qq libegl1 libgl1 libgl1-mesa-dri >/dev/null
pip install -q -r requirements.txt -r studio/requirements.txt; bash studio/animkit/setup.sh >/dev/null 2>&1
( while sleep 200; do bash drops_push.sh; done ) &
for p in alps montana africa pennsylvania bohemia; do echo "$(date +%T) $p"; CQ_WINDOW=23,40 CQ_KNOBS="{\"place\":\"$p\"}" python studio/drops_video.py studio/songs/talk 5 out/s_$p.png --steps 0,.7,1.6,2.6,3.4,4.3,5.1,6.1,7.2,7.8 2>&1 | tail -4; done
bash drops_push.sh; date +%T; CQ_WINDOW=23,40 CQ_KNOBS='{"place":"alps"}' timeout 1300 python studio/drops_video.py studio/songs/talk 5 out/drops_alps.mp4 2>&1 | tail -5; date +%T; kill %1
