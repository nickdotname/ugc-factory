set -x
time CQ_WINDOW=20,45 CQ_KNOBS='{"palette":"candy","count":4096,"run":"pillars","balls":"gumballs"}' python -W ignore studio/burst_video.py studio/songs/fixation 5 out/burst_fixation.mp4
time CQ_WINDOW=20,45 CQ_KNOBS='{"palette":"lagoon","count":8192,"run":"steps","balls":"baubles"}' python -W ignore studio/burst_video.py studio/songs/talk 8 out/burst_talk.mp4
