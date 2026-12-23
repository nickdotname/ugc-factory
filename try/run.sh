export CQ_PRESET=medium
r() { S=$SECONDS; CQ_KNOBS="$2" CQ_WINDOW=0.5,60 timeout $3 python studio/doubling_video.py studio/songs/$4 $5 out/$1.mp4 > out/$1.log 2>&1 || tail -5 out/$1.log; echo "$1 $((SECONDS-S)) s" | tee -a out/times.log; }
r doubling_penny '{"question":"penny","look":"noon"}' 2000 full-ride 3
