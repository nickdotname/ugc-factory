rm -f out/p2/sun_0{384,480,576,672,768}.mp4
export CQ_TURN_PARTS=out/p2; mk() { export CQ_KNOBS="{\"script\":\"$1\"}"; S="python studio/turn_video.py studio/songs/$2 1"; $S out/$1.mp4 --share 0/2 & $S out/$1.mp4 --share 1/2 & wait; $S out/$1.mp4; }
mk sun myth-of-sisyphus
mk slinky evil-close-quarters
