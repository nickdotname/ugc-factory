nproc
one() { SECONDS=0; CQ_WINDOW=$5 CQ_KNOBS=$4 python -u studio/crowd_video.py studio/songs/$2 $3 out/$1.mp4; echo "$1 took $SECONDS s"; }
one side talk 5 '{"game":"side","joke":"switch","palette":"duo","venue":"hills"}' 40,64
one freeze fixation 6 '{"game":"freeze","joke":"hat","palette":"saffron","venue":"roofs","third":"sun"}' 40,64
