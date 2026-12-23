nproc
one() { SECONDS=0; CQ_WINDOW=$5 CQ_KNOBS=$4 python -u studio/crowd_video.py studio/songs/$2 $3 out/$1.mp4; echo "$1 took $SECONDS s"; }
one freeze fixation 6 '{"game":"freeze","joke":"hat","palette":"saffron","venue":"roofs","third":"sun"}' 40,64
one wave full-ride 7 '{"game":"wave","joke":"nap","palette":"lagoon","venue":"tents"}' 40,64
