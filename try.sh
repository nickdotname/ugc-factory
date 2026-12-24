export CQ_KNOBS='{"line":"107.8","route":"grand","hook":0}'
( time python studio/unhear_video.py studio/songs/fixation 3 out/unhear_fixation.mp4 --report ) || true
( time python studio/accel_video.py studio/songs/talk 3 out/accel_talk.mp4 --report ) || true
