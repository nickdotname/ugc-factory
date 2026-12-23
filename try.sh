s(){ CQ_KNOBS="$1" CQ_WINDOW=$3 CQ_SCALE=.55 python studio/songcity_video.py studio/songs/$2 3 out/$4.jpg --frames $5; }
s '{"sky":"night","lap":"left","ask":"track"}' talk 66,86 talk 0,70,100,140,200,270,330,375,425,470,530
s '{"sky":"gold","lap":"right","ask":"song"}' suspended 76,96 susp 0,40,80,140,200,260,320,360,400,460,530
s '{"sky":"snow","lap":"left","ask":"wait"}' prologue 60,80 prol 0,80,150,220,300,380,440,480,520,580,640
