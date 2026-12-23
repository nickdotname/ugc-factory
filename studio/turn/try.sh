export CQ_TURN_SIZE=360x640 CQ_TURN_SUB=1
CQ_KNOBS='{"script":"slinky"}' python studio/turn_video.py studio/songs/evil-close-quarters 1 out/slinky.png --frames auto
export CQ_TURN_SIZE=720x1280 CQ_TURN_SUB=2
CQ_KNOBS='{"script":"sun"}' python studio/turn_video.py studio/songs/myth-of-sisyphus 1 out/sun_b.png --frames 0,16.6,18.0,24.0
CQ_KNOBS='{"script":"sun"}' python studio/turn_video.py studio/songs/myth-of-sisyphus 1 out/sun_c.png --frames 32.5,34.4,35.5,36.3
CQ_KNOBS='{"script":"slinky"}' python studio/turn_video.py studio/songs/evil-close-quarters 1 out/slinky_b.png --frames 5.2,10.4,18.4,29.4
CQ_KNOBS='{"script":"slinky"}' python studio/turn_video.py studio/songs/evil-close-quarters 1 out/slinky_c.png --frames 30.6,32.0,33.4,34.6
