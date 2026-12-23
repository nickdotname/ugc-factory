export CQ_WINDOW=40,60 S=studio/songs/talk
CQ_KNOBS='{"hero":"frog","light":"day","line":"every jump is\n10x higher"}' timeout 800 python studio/jump_video.py $S 7 out/jump.mp4
CQ_IN_MIN=22 CQ_IN_PART=0/3 CQ_INSIDE=globe,weather,lunch,space timeout 1500 python studio/inside_video.py $S 5 out/p0.mp4
