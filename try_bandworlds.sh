V="python -W ignore studio/bandworlds_video.py"
time CQ_KNOBS='{"opens":"clay","pal":"0","walk":"sway","drop":"late"}' CQ_WINDOW=72,88 $V studio/songs/fixation 5 out/fix.mp4
time CQ_KNOBS='{"opens":"oil","pal":"1","walk":"orbit","drop":"middle"}' CQ_WINDOW=120,135 $V studio/songs/wont-be-the-same-again 11 out/wbtsa.mp4
ls -la out
