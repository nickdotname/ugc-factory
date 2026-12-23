V="python -W ignore studio/surround_video.py"
export CQ_WINDOW=40,60
CQ_KNOBS='{"game":"count","look":"postcard","duo":"santa"}' $V studio/songs/full-ride 5 $O/count.png --report --frames 0,50,94,100,130,170,190,215,232,240,290,345,370,390,415,450,500,560,620,690
CQ_KNOBS='{"game":"circle","look":"roadtrip","duo":"elf"}' $V studio/songs/full-ride 6 $O/circle.png --report --frames auto
CQ_KNOBS='{"game":"point","look":"nightswim","duo":"santa"}' $V studio/songs/hair-of-the-dog 7 $O/point.png --report --frames auto
CQ_KNOBS='{"game":"count","look":"sleepless","duo":"elf"}' $V studio/songs/talk 8 $O/talk.png --report --frames auto
time CQ_KNOBS='{"game":"count","look":"postcard","duo":"santa"}' $V studio/songs/full-ride 5 $O/count.mp4
