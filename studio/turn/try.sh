# one film a run, two processes, pieces kept on turn-out
export CQ_TURN_PARTS=out/p1 CQ_KNOBS='{"script":"slinky"}'; S="python studio/turn_video.py studio/songs/evil-close-quarters 1"
$S out/slinky_c.png --frames 20.0,29.4,30.4,32.8
CQ_KNOBS='{"script":"sun"}' python studio/turn_video.py studio/songs/myth-of-sisyphus 1 out/sun_c.png --frames 28.5,34.4,35.6,36.3
$S out/slinky.mp4 --share 0/2 & $S out/slinky.mp4 --share 1/2 & wait
$S out/slinky.mp4
