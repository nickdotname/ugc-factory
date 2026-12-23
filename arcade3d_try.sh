go() { local a=$SECONDS; CQ_WINDOW=$3 CQ_KNOBS="{\"world\":\"$1\",\"look\":\"$4\",\"hook\":\"0\"}" timeout 900 python studio/arcade3d_video.py studio/songs/$2 $5 out/$1.mp4; echo "$1 took $((SECONDS - a)) s"; }
go pause talk 40,60 a 11
go kart full-ride 30,50 a 12
go snow suspended 40,60 a 13
go farm hair-of-the-dog 30,50 a 14
go fish fixation 40,60 a 15
