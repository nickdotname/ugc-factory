set -x
time CQ_WINDOW=20,45 CQ_KNOBS='{"palette":"plum","form":"globe","change":"colour"}' python -W ignore studio/freeze_video.py studio/songs/fixation 5 out/freeze_globe.mp4
time CQ_WINDOW=20,45 CQ_KNOBS='{"palette":"coral","form":"doughnut","change":"colour"}' python -W ignore studio/freeze_video.py studio/songs/talk 6 out/freeze_doughnut.mp4
