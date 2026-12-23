bash scripts/apt_install.sh ffmpeg fonts-liberation libsndfile1; sudo apt-get install -y -qq libegl1 libgl1 libgl1-mesa-dri >/dev/null
pip install -q -r requirements.txt -r studio/requirements.txt; bash studio/animkit/setup.sh >/dev/null 2>&1
date +%T; CQ_WINDOW=23,40 CQ_KNOBS='{"place":"alps"}' timeout 1100 python studio/drops_video.py studio/songs/talk 5 out/drops_alps.mp4 2>&1 | tail -5; date +%T; bash drops_push.sh
for p in montana africa pennsylvania bohemia; do CQ_WINDOW=23,40 CQ_KNOBS="{\"place\":\"$p\"}" timeout 120 python studio/drops_video.py studio/songs/talk 5 out/s_$p.png --steps 0,.8,1.1,1.6,2.3,3,4,5.2,6.1,7.6 2>&1 | tail -2; done
