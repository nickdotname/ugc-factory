bash scripts/apt_install.sh ffmpeg fonts-liberation libsndfile1; sudo apt-get install -y -qq libegl1 libgl1 libgl1-mesa-dri >/dev/null
pip install -q -r requirements.txt -r studio/requirements.txt; bash studio/animkit/setup.sh >/dev/null 2>&1
date +%T; CQ_WINDOW=23,40 CQ_KNOBS='{"place":"alps"}' timeout 1080 python studio/drops_video.py studio/songs/talk 5 out/drops_alps.mp4 2>&1 | tail -5; date +%T; bash drops_push.sh
