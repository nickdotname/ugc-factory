command -v ffmpeg ffprobe || { echo no ffmpeg; exit 1; }
pip install -q -r requirements.txt -r studio/requirements.txt; bash studio/animkit/setup.sh >/dev/null 2>&1; export HYPERFRAMES_BROWSER_PATH=$(command -v google-chrome)
for p in montana bohemia; do CQ_WINDOW=23,40 CQ_KNOBS="{\"place\":\"$p\"}" python studio/drops_video.py studio/songs/talk 5 out/drops_$p.mp4 2>&1 | tail -3; date +%T; bash drops_push.sh | tail -1; done
