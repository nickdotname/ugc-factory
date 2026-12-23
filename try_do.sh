bash studio/animkit/setup.sh; export HYPERFRAMES_BROWSER_PATH=$(command -v google-chrome)
CQ_BLOX_SCALE=0.6 CQ_WINDOW=40,75 CQ_KNOBS='{"story":"complain","light":"day"}' python studio/blox_video.py studio/songs/talk 5 out/whatif_complain.mp4 2>&1 | tail -4; pub "complain, counting gravity"
