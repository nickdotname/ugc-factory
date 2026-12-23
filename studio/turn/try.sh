rm -f out/p2/sun_0{000,096,192,288,384}.mp4 out/p2/slinky_0{384,480,576,672}.mp4
export CQ_TURN_PARTS=out/p2; mk() { export CQ_KNOBS="{\"script\":\"$1\"}"; S="python studio/turn_video.py studio/songs/$2 1"; $S out/$1.mp4 --share 0/2 & $S out/$1.mp4 --share 1/2 & wait; $S out/$1.mp4; }
mk sun myth-of-sisyphus
mk slinky evil-close-quarters
