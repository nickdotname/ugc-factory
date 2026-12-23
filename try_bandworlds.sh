V="python -W ignore studio/bandworlds_video.py"
export CQ_KNOBS='{"opens":"clay","pal":"0","walk":"sway","drop":"late"}'
time CQ_WINDOW=72,88 $V studio/songs/fixation 5 out/fix.png --frames 0,30,64,68,90,124,128,150,184,188,210,244,248,270,304,308,330,362,366,372,390,424,430,475
time CQ_WINDOW=72,88 $V studio/songs/fixation 5 out/fix.mp4
ls -la out
