export CQ_TURN_SIZE=360x640 CQ_TURN_SUB=1
for s in sun slinky; do CQ_KNOBS="{\"script\":\"$s\"}" timeout 900 python studio/turn_video.py studio/songs/talk 1 out/$s.png --frames auto; done
export CQ_TURN_SIZE=720x1280 CQ_TURN_SUB=2
time CQ_KNOBS='{"script":"sun"}' python studio/turn_video.py studio/songs/talk 1 out/sun_b.png --frames 0.3,16.6,23.5,36.0
CQ_KNOBS='{"script":"sun"}' python studio/turn_video.py studio/songs/talk 1 out/sun_c.png --frames 28.2,34.0,35.6,40.2
time CQ_KNOBS='{"script":"slinky"}' python studio/turn_video.py studio/songs/talk 1 out/slinky_b.png --frames 2.6,10.4,20.2,25.0
CQ_KNOBS='{"script":"slinky"}' python studio/turn_video.py studio/songs/talk 1 out/slinky_c.png --frames 27.0,30.6,32.0,33.8
