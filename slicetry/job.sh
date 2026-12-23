export HYPERFRAMES_BROWSER_PATH=$(which google-chrome); nproc; free -m | head -2
G='{"block":"jackson-heights","time":"golden","item":"slice","hook":"noticed"}'
time CQ_KNOBS=$G timeout 1980 python studio/slice_video.py studio/songs/talk 5 out/queens_golden_slice.mp4
