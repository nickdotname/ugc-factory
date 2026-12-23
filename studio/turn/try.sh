export CQ_TURN_SIZE=720x1280 CQ_TURN_SUB=2
CQ_KNOBS='{"script":"sun"}' python studio/turn_video.py studio/songs/myth-of-sisyphus 1 out/sun_c.png --frames 24.0,28.5,34.4,36.3
CQ_KNOBS='{"script":"slinky"}' python studio/turn_video.py studio/songs/evil-close-quarters 1 out/slinky_c.png --frames 20.0,29.4,30.4,32.8
time CQ_KNOBS='{"script":"slinky"}' python studio/turn_video.py studio/songs/evil-close-quarters 1 out/slinky.mp4 
time CQ_KNOBS='{"script":"sun"}' python studio/turn_video.py studio/songs/myth-of-sisyphus 1 out/sun.mp4
