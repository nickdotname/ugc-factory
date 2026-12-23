command -v ffmpeg ffprobe || { echo no ffmpeg; exit 1; }
nproc; pip install -q -r requirements.txt -r studio/requirements.txt; bash studio/animkit/setup.sh >/dev/null 2>&1; export HYPERFRAMES_BROWSER_PATH=$(command -v google-chrome)
B=$RUNNER_TEMP/bench; mkdir -p $B; (cd $B && npm i --silent playwright-core >/dev/null); CQ_KNOBS='{"place":"alps"}' python drops_bench.py $B 2>&1 | tail -20; date +%T
CQ_WINDOW=23,40 CQ_KNOBS='{"place":"alps"}' python studio/drops_video.py studio/songs/talk 5 out/s_alps.png --steps 0,.8,1.3,2,2.7,3.4,4.4,5.2,6.1,7.6 2>&1 | tail -2; date +%T
