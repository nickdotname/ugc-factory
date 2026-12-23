nproc; bash scripts/apt_install.sh ffmpeg fonts-liberation libsndfile1; sudo apt-get install -y -qq libegl1 libgl1 libgl1-mesa-dri >/dev/null
pip install -q -r requirements.txt -r studio/requirements.txt; bash studio/animkit/setup.sh >/dev/null 2>&1
rm -f out/s_*; for p in montana africa pennsylvania bohemia; do CQ_WINDOW=23,40 CQ_KNOBS="{\"place\":\"$p\"}" timeout 150 python studio/drops_video.py studio/songs/talk 5 out/s_$p.png --steps 0,.8,1.3,2,2.7,3.4,4.4,5.2,6.1,7.6 2>&1 | tail -2; date +%T; done
bash drops_push.sh | tail -1
D=$RUNNER_TEMP/alps; python drops_part.py plan alps talk 5 23 $D
for a in 0 118 236 354; do python drops_part.py draw $D $a $((a+118)) | tail -c 700; cp $D/p*.mp4 out/ ; cp $D/plan.json out/alps_plan.json; bash drops_push.sh | tail -1; done
date +%T
