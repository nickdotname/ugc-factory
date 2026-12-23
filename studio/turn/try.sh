# both films, two processes, pieces kept on turn-out so that a run that is cut off is carried on by the next
export CQ_TURN_PARTS=out/p2; mk() { export CQ_KNOBS="{\"script\":\"$1\"}"; S="python studio/turn_video.py studio/songs/$2 1"; $S out/$1_c.png --frames $3; $S out/$1.mp4 --share 0/2 & $S out/$1.mp4 --share 1/2 & wait; $S out/$1.mp4; }
mk sun myth-of-sisyphus 24.0,32.6,34.4,35.7
mk slinky evil-close-quarters 20.0,27.8,29.4,33.0
