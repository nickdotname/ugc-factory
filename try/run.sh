export CQ_PRESET=medium
r() { S=$SECONDS; CQ_KNOBS="$2" CQ_WINDOW=0.5,60 timeout $3 python studio/doubling_video.py studio/songs/$4 $5 out/$1.mp4 > out/$1.log 2>&1 || tail -5 out/$1.log; echo "$1 $((SECONDS-S)) s" | tee -a out/times.log; }
r doubling_sand '{"question":"sand","look":"paper"}' 1000 full-ride 3
r doubling_blocks '{"question":"blocks","look":"peach","turn":"left"}' 1100 full-ride 3
