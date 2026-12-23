command -v ffmpeg ffprobe || { echo no ffmpeg; exit 1; }
pip install -q -r requirements.txt -r studio/requirements.txt; bash studio/animkit/setup.sh >/dev/null 2>&1; export HYPERFRAMES_BROWSER_PATH=$(command -v google-chrome)
for p in bohemia pennsylvania africa montana; do CQ_WINDOW=23,40 CQ_KNOBS="{\"place\":\"$p\"}" python studio/drops_video.py studio/songs/talk 5 out/s_$p.png --steps 0,.8,1.3,2,2.7,3.4,4.4,5.2,6.1,7.6 2>&1 | tail -2; date +%T; done
bash drops_push.sh | tail -1
for q in alps:talk:23 montana:talk:23 bohemia:talk:23; do IFS=: read p s t <<< "$q"; CQ_WINDOW=$t,40 CQ_KNOBS="{\"place\":\"$p\"}" python studio/drops_video.py studio/songs/$s 5 out/drops_$p.mp4 2>&1 | tail -3; date +%T; bash drops_push.sh | tail -1; done
