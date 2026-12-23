export CQ_PRESET=medium
s() { SHEET=out/$1.png COLS=6 Q=.42 CQ_KNOBS="$4" timeout 900 python try/sheet.py $2 full-ride $3 > out/$1.log 2>&1 || tail -5 out/$1.log; }
r() { CQ_KNOBS="$2" CQ_WINDOW=0.5,60 timeout 2300 python studio/doubling_video.py studio/songs/full-ride 3 out/$1.mp4 > out/$1.log 2>&1 || tail -5 out/$1.log; }
r doubling_pond '{"question":"pond","sky":"rose","lily":"pink"}'
r doubling_dominoes '{"question":"dominoes","look":"clear","side":"left"}'
