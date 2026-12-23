# hifi
V="python -W ignore studio/surround_video.py"
export CQ_WINDOW=40,60
time CQ_KNOBS='{"game":"count","look":"postcard","duo":"santa"}' $V studio/songs/full-ride 5 $O/count.mp4 --report
time CQ_KNOBS='{"game":"circle","look":"roadtrip","duo":"elf"}' $V studio/songs/talk 6 $O/circle.mp4 --report
