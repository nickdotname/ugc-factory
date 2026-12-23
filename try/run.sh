export CQ_PRESET=medium
r() { CQ_KNOBS="$2" CQ_WINDOW=0.5,60 timeout 1800 python studio/doubling_video.py studio/songs/full-ride 3 out/$1.mp4 > out/$1.log 2>&1 || tail -5 out/$1.log; }
SHEET=out/penny_sheet.png COLS=8 Q=.23 timeout 500 python -W ignore try/sheet.py penny.Penny full-ride 0,20,60,110,160,210,250,280,300,312,330,370,410,430,448,460,475,490,520,550,590,630,660,-5 > out/penny_sheet.log 2>&1
r doubling_penny '{"question":"penny","look":"noon"}'
