export S=studio/songs/talk
CQ_WINDOW=40,60 CQ_KNOBS='{"hero":"pig","light":"dusk","start":"market","beyond":"giant"}' timeout 1000 python studio/jump_video.py $S 7 out/jump_giant.mp4
CQ_WINDOW=30,50 CQ_KNOBS='{"hero":"chicken","light":"morning","start":"farm","beyond":"gumballs","line":"how high does\nthis game go?"}' timeout 1000 python studio/jump_video.py studio/songs/fixation 11 out/jump_gumballs.mp4
