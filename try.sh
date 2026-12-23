s(){ CQ_KNOBS="$1" CQ_WINDOW=$3 CQ_SCALE=.55 python studio/songcity_video.py studio/songs/$2 $6 out/$4.jpg --frames $5; }
s '{"sky":"night","lap":"left","ask":"track"}' talk 66,86 talk 0,15,30,45,64,100,170,270,330,420,450,480,530,580 3
s '{"sky":"gold","lap":"right","ask":"song"}' hair-of-the-dog 60,80 hair 0,20,40,90,180,260,330,375,400,430,500,560 3
s '{"sky":"snow","lap":"left","ask":"wait"}' prologue 137,157 prol 0,30,90,180,300,400,470,500,540,600,640 3
