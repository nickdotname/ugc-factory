export CQ_PRESET=medium
s() { SHEET=out/$1.png COLS=6 Q=.42 CQ_KNOBS="$4" timeout 900 python try/sheet.py $2 full-ride $3 > out/$1.log 2>&1 || tail -5 out/$1.log; }
r() { CQ_KNOBS="$2" CQ_WINDOW=0.5,60 timeout 2300 python studio/doubling_video.py studio/songs/full-ride 3 out/$1.mp4 > out/$1.log 2>&1 || tail -5 out/$1.log; }
s blocks_sheet blocks.Blocks 120,150,164,235,250,262,276,300,388,420,500,640 '{"look":"peach","turn":"left"}'
s pond_sheet pond.Pond 0,20,60,110,170,220,270,320,352,368,380,395,410,425,440,470,500,-12 '{"sky":"rose","lily":"pink"}'
s pond_jade pond.Pond 0,170,352,470 '{"sky":"jade","lily":"white"}'
r doubling_pond '{"question":"pond","sky":"rose","lily":"pink"}'
